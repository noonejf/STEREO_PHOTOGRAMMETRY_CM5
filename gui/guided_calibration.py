#!/usr/bin/env python3
"""
Interfaz del flujo de calibracion guiado.

Conecta camera/guided_session.py con la pagina de calibracion. La logica de
decision no vive aqui: aqui vive el hilo que la ejecuta fuera de la UI y los
widgets que muestran su estado.

Tres cosas gobiernan el diseno:

1. El operador sostiene el tablero lejos de la pantalla. Todo lo que necesita
   leer mientras calibra va en texto grande, con color, y en una sola linea.
   El detalle numerico va aparte, para revisarlo despues.

2. La deteccion ChArUco y el reajuste de la calibracion son caros y crecen con
   el numero de vistas. Corren en GuidedAnalysisWorker, nunca en el hilo de la
   interfaz, y sobre una copia reducida del preview. La UI no se bloquea.

3. El preview y la captura a resolucion completa compiten por la camara: hay
   que detener uno para hacer la otra. Por eso el guiado analiza el preview
   pero la foto que entra a la calibracion es un par a resolucion completa.
   Es la division que describe el capitulo 4 del entregable de calibracion.
"""

from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np

from PyQt5.QtCore import QMutex, QThread, QWaitCondition, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget,
)

from camera.calibration_guidance import GateAThresholds
from camera.pose_guidance import (pick_schedule_index, pose_match,
                                  project_board_outline,
                                  scheduled_target_pose, stereo_counterpart)
from camera.guided_session import DEFAULT_MIN_PER_BIN, GuidedCalibrationSession

# Paleta, igual que el resto de la aplicacion
BG_PANEL = "#1E293B"
BG_CARD = "#273548"
TEXT_PRIMARY = "#E2E8F0"
TEXT_SECONDARY = "#94A3B8"
TEXT_DIM = "#64748B"
BORDER_SUBTLE = "#334155"
GREEN_ON = "#22C55E"
RED_OFF = "#EF4444"
YELLOW_WARN = "#EAB308"
ACCENT_CYAN = "#22D3EE"
ACCENT_BLUE = "#3B82F6"

#: Ancho al que se reduce el preview para detectar. El preview nativo es
#: 1920x1440; detectar ahi cuesta demasiado para un bucle interactivo, y el
#: angulo de inclinacion, que es lo que decide, no necesita esa resolucion.
DETECT_WIDTH = 960


def build_guided_board(camera_config):
    """Construir el tablero ChArUco desde la configuracion del proyecto.

    Devuelve (board, detector, dictionary). ``detector`` es None en OpenCV
    antiguo, donde hay que usar la ruta de interpolateCornersCharuco.
    """
    st = camera_config.stereo
    adict = cv2.aruco.getPredefinedDictionary(
        getattr(cv2.aruco, st.charuco_dict_name))
    sq = st.charuco_square_size_mm / 1000.0
    mk = st.charuco_marker_size_mm / 1000.0

    # Se pregunta por CharucoDetector y no por CharucoBoard: OpenCV 4.6, el
    # de apt en Raspberry Pi OS, ya tiene la clase CharucoBoard y todavia no
    # el detector, asi que la otra pregunta elegia la ruta nueva y reventaba.
    if hasattr(cv2.aruco, "CharucoDetector"):
        board = cv2.aruco.CharucoBoard(
            (st.charuco_squares_x, st.charuco_squares_y), sq, mk, adict)
        return board, cv2.aruco.CharucoDetector(board), adict

    board = cv2.aruco.CharucoBoard_create(
        st.charuco_squares_x, st.charuco_squares_y, sq, mk, adict)
    return board, None, adict


def detect_charuco(gray, board, detector, adict):
    """Devolver (corners, ids) o (None, None)."""
    if detector is not None:
        corners, ids, _, _ = detector.detectBoard(gray)
        if corners is None or len(corners) == 0:
            return None, None
        return corners, ids

    params = cv2.aruco.DetectorParameters_create()
    mc, mids, _ = cv2.aruco.detectMarkers(gray, adict, parameters=params)
    if mids is None or len(mids) == 0:
        return None, None
    _, cc, ci = cv2.aruco.interpolateCornersCharuco(mc, mids, gray, board)
    if cc is None or len(cc) == 0:
        return None, None
    return cc, ci


# ── Hilo de analisis ─────────────────────────────────────────────────────────

class GuidedAnalysisWorker(QThread):
    """
    Corre la deteccion fuera del hilo de interfaz. Hace dos trabajos.

    Sobre el preview, solo GUIA: dice si las dos camaras ven el tablero, que
    inclinacion tiene y hacia donde moverlo para acercarse al contorno. No
    decide nada ni guarda nada. Recibe fotogramas por :meth:`offer`, que
    nunca bloquea: si el hilo esta ocupado, el fotograma nuevo reemplaza al
    pendiente.

    Sobre la foto ya tomada, JUZGA: :meth:`judge_still` recibe el par a
    resolucion completa que el reloj acaba de disparar y responde si sirve.
    La primera version disparaba ella misma cuando el preview le parecia
    bueno, y en la Raspberry eso dio 2 fotos en 10 minutos: habia que
    cuadrar el contorno y estar quieto en el mismo fotograma. Ahora la foto
    sale por reloj pase lo que pase y lo unico que se le pregunta es si el
    tablero se lee en las dos.
    """

    analysis = pyqtSignal(dict)
    still_judged = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, camera_config, target_views: int,
                 min_per_bin: int = DEFAULT_MIN_PER_BIN, parent=None):
        super().__init__(parent)
        self.camera_config = camera_config
        self.target_views = int(target_views)
        self.min_per_bin = int(min_per_bin)
        # Baseline del rig, para situar el objetivo en la camara derecha.
        try:
            cal = getattr(camera_config, 'calibration_data', None) or {}
            self.baseline_m = float(cal.get('baseline_meters') or 0.1)
        except Exception:
            self.baseline_m = 0.1

        self._mutex = QMutex()
        self._wait = QWaitCondition()
        self._pending: Optional[Tuple[np.ndarray, np.ndarray]] = None
        self._still: Optional[Tuple[str, str]] = None
        self._running = True
        self._paused = False

        self.board, self.detector, self.adict = build_guided_board(camera_config)
        self.session: Optional[GuidedCalibrationSession] = None

    # -- API desde el hilo de interfaz ------------------------------------

    def offer(self, gray_left: np.ndarray, gray_right: np.ndarray) -> None:
        """Ofrecer un par de fotogramas. Reemplaza cualquier par pendiente."""
        self._mutex.lock()
        self._pending = (gray_left, gray_right)
        self._mutex.unlock()
        self._wait.wakeAll()

    def judge_still(self, left_path: str, right_path: str) -> None:
        """Pedir el veredicto sobre el par recien tomado. Corre aunque este
        en pausa: la pausa es para el preview, no para esto."""
        self._mutex.lock()
        self._still = (str(left_path), str(right_path))
        self._mutex.unlock()
        self._wait.wakeAll()

    def set_paused(self, paused: bool) -> None:
        """Pausar la guia mientras se toma la foto a resolucion completa."""
        self._mutex.lock()
        self._paused = bool(paused)
        self._pending = None
        self._mutex.unlock()

    def stop(self) -> None:
        self._mutex.lock()
        self._running = False
        self._mutex.unlock()
        self._wait.wakeAll()
        self.wait(3000)

    # -- Bucle del hilo ---------------------------------------------------

    def run(self) -> None:
        while True:
            self._mutex.lock()
            while (self._running and self._still is None
                   and (self._pending is None or self._paused)):
                self._wait.wait(self._mutex, 200)
            if not self._running:
                self._mutex.unlock()
                return
            still, self._still = self._still, None
            pair = None
            if still is None:
                pair, self._pending = self._pending, None
            self._mutex.unlock()

            try:
                if still is not None:
                    self._judge(*still)
                elif pair is not None:
                    self._process(*pair)
            except Exception as exc:                      # noqa: BLE001
                self.failed.emit(str(exc))
                if still is not None:
                    # Sin respuesta la pagina se quedaria esperando el
                    # veredicto para siempre.
                    self.still_judged.emit({
                        "ok": False, "status": "error",
                        "message": f"could not read the photo: {exc}",
                        "tilt_deg": None,
                        "status_obj": (self.session.status()
                                       if self.session else None)})

    def _ensure_session(self, w: int, h: int) -> None:
        if self.session is not None:
            return
        self.session = GuidedCalibrationSession(
            self.board, (w, h),
            target_views=self.target_views,
            # La foto se toma con el preview detenido: no hay fotograma
            # anterior contra el que medir movimiento. Y el papel blanco
            # bien expuesto pasa de 250 con facilidad, asi que el limite de
            # saturacion pensado para el preview rechazaria fotos buenas.
            thresholds=GateAThresholds(enable_stability=False,
                                       max_clipped_fraction=0.25),
            min_per_bin=self.min_per_bin,
            # Reajustar en cada vista haria crecer el costo hasta
            # bloquear el ritmo; cada tres da realimentacion suficiente.
            refit_every=3,
            compute_max_ere=True,
            reject_duplicates=False,
        )

    def _target_overlays(self, st, current_pts):
        """
        Where the board should go next, in both cameras.

        Returns the two polygons plus a match score. The right-hand polygon is
        the same physical pose seen from the other camera, so the operator can
        satisfy both at once: a pose that only lines up in one view is of no
        use to a stereo calibration.
        """
        empty = {"target_left": None, "target_right": None,
                 "target_reason": "", "match": 0.0, "match_hint": ""}
        try:
            K = self.session._provisional_K()
            d = (self.session._d if self.session._d is not None
                 else np.zeros(5))

            counts = [(lo, hi, st.bin_counts.get(label, 0))
                      for lo, hi, label in self.session.tilt_bins]
            idx = pick_schedule_index(st.accepted, counts,
                                      self.session.min_per_bin)
            tp = scheduled_target_pose(
                self.session.board, K, self.session.image_size, idx,
                baseline_m=self.baseline_m)

            left = project_board_outline(self.session.board, tp.rvec, tp.tvec, K, d)
            rv, tv = stereo_counterpart(tp.rvec, tp.tvec,
                                        baseline_m=self.baseline_m)
            right = project_board_outline(self.session.board, rv, tv, K, d)

            score, hint = (0.0, "show the board")
            if current_pts is not None and len(current_pts) >= 4:
                score, hint = pose_match(current_pts, left,
                                         self.session.image_size)
            return {"target_left": left, "target_right": right,
                    "target_reason": tp.reason, "target_tilt": tp.tilt_deg,
                    "match": score, "match_hint": hint}
        except Exception as exc:                          # noqa: BLE001
            self.failed.emit(f"target pose: {exc}")
            return empty

    def _detect_pair(self, gray_l, gray_r):
        """(corners_l, ids_l, seen_right). Derecha solo si hay izquierda."""
        corners_l, ids_l = detect_charuco(gray_l, self.board, self.detector, self.adict)
        seen_right = False
        if corners_l is not None:
            corners_r, _ = detect_charuco(gray_r, self.board, self.detector, self.adict)
            seen_right = corners_r is not None and len(corners_r) >= 6
        return corners_l, ids_l, seen_right

    def _process(self, gray_l: np.ndarray, gray_r: np.ndarray) -> None:
        """Guia sobre el preview. No guarda nada."""
        h, w = gray_l.shape[:2]
        self._ensure_session(w, h)
        st = self.session.status()

        corners_l, ids_l, seen_right = self._detect_pair(gray_l, gray_r)

        if corners_l is None or not seen_right:
            self.analysis.emit({
                **self._target_overlays(st, None),
                "status": "no_board",
                "message": ("board not visible" if corners_l is None
                            else "the right camera cannot see it"),
                "tilt_deg": None,
                "corners": None,
                "min_match": self.session.min_match,
                "status_obj": st,
            })
            return

        pts = np.asarray(corners_l, np.float32).reshape(-1, 2)
        pose = self.session._estimate_pose(corners_l, ids_l)
        payload = {
            "status": "live",
            "message": "",
            "tilt_deg": None if pose is None else pose.tilt_deg,
            "corners": pts,
            "min_match": self.session.min_match,
            "status_obj": st,
        }
        payload.update(self._target_overlays(st, pts))
        self.analysis.emit(payload)

    @staticmethod
    def _read_still(path: str) -> np.ndarray:
        """La foto en gris y al ancho de deteccion. Se decodifica ya
        reducida a un cuarto, que en la Raspberry es varias veces mas
        rapido que abrir los 12 MP para encogerlos despues."""
        img = cv2.imread(path, cv2.IMREAD_REDUCED_GRAYSCALE_4)
        if img is None or img.shape[1] < DETECT_WIDTH // 2:
            img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise IOError(f"unreadable image {path}")
        h, w = img.shape[:2]
        if w != DETECT_WIDTH:
            s = DETECT_WIDTH / float(w)
            img = cv2.resize(img, (DETECT_WIDTH, int(round(h * s))),
                             interpolation=cv2.INTER_AREA)
        return img

    def _judge(self, left_path: str, right_path: str) -> None:
        """Veredicto sobre el par a resolucion completa recien tomado."""
        gray_l = self._read_still(left_path)
        gray_r = self._read_still(right_path)
        h, w = gray_l.shape[:2]
        self._ensure_session(w, h)

        corners_l, ids_l, seen_right = self._detect_pair(gray_l, gray_r)

        if corners_l is None or not seen_right:
            st = self.session.status()
            self.still_judged.emit({
                "ok": False, "status": "no_board",
                "message": ("the board is not readable in the left photo"
                            if corners_l is None else
                            "the board is not readable in the right photo"),
                "tilt_deg": None, "status_obj": st})
            return

        res = self.session.submit(gray_l, corners_l, ids_l)
        self.still_judged.emit({
            "ok": res.accepted, "status": res.status, "message": res.message,
            "tilt_deg": None if res.pose is None else res.pose.tilt_deg,
            "status_obj": self.session.status()})


# ── Widgets ──────────────────────────────────────────────────────────────────

class BinChips(QWidget):
    """The four tilt ranges, each with how many views it has."""

    def __init__(self, tilt_bins, min_per_bin: int, parent=None):
        super().__init__(parent)
        self.min_per_bin = min_per_bin
        self._chips = {}

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        for lo, hi, label in tilt_bins:
            chip = QFrame()
            chip.setMinimumHeight(54)
            v = QVBoxLayout(chip)
            v.setContentsMargins(6, 5, 6, 5)
            v.setSpacing(1)

            rng = QLabel(f"{lo:.0f}-{hi:.0f}°")
            rng.setAlignment(Qt.AlignCenter)
            rng.setStyleSheet(
                f"color:{TEXT_SECONDARY}; font-size:11px; background:transparent;")

            cnt = QLabel(f"0/{min_per_bin}")
            cnt.setAlignment(Qt.AlignCenter)
            cnt.setStyleSheet(
                f"color:{TEXT_PRIMARY}; font-size:17px; font-weight:bold;"
                f"background:transparent;")

            v.addWidget(rng)
            v.addWidget(cnt)
            lay.addWidget(chip)
            self._chips[label] = (chip, cnt, lo, hi)

        self._paint()

    def update_counts(self, bin_counts, active_label: Optional[str] = None):
        for label, (chip, cnt, lo, hi) in self._chips.items():
            n = bin_counts.get(label, 0)
            cnt.setText(f"{n}/{self.min_per_bin}")
        self._paint(bin_counts, active_label)

    def _paint(self, bin_counts=None, active_label=None):
        for label, (chip, cnt, lo, hi) in self._chips.items():
            n = 0 if bin_counts is None else bin_counts.get(label, 0)
            done = n >= self.min_per_bin
            if label == active_label:
                border, bg = ACCENT_CYAN, "#0E3A44"
            elif done:
                border, bg = GREEN_ON, "#0B2E18"
            else:
                border, bg = BORDER_SUBTLE, BG_CARD
            chip.setStyleSheet(
                f"QFrame {{ background-color:{bg}; border:2px solid {border};"
                f"border-radius:6px; }}")
            cnt.setStyleSheet(
                f"color:{GREEN_ON if done else TEXT_PRIMARY}; font-size:17px;"
                f"font-weight:bold; background:transparent;")


class GuidedStatusPanel(QWidget):
    """
    Lo que el operador mira mientras calibra.

    Arriba la orden, en grande y con color, legible desde donde se sostiene el
    tablero. Abajo el detalle, para revisarlo al terminar.
    """

    def __init__(self, tilt_bins, min_per_bin: int, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        # Orden principal
        self.banner = QLabel("Ready to start")
        self.banner.setAlignment(Qt.AlignCenter)
        self.banner.setWordWrap(True)
        self.banner.setMinimumHeight(92)
        lay.addWidget(self.banner)

        # Inclinacion actual y lo que falta
        row = QHBoxLayout()
        row.setSpacing(8)

        self.tilt_label = QLabel("--°")
        self.tilt_label.setAlignment(Qt.AlignCenter)
        self.tilt_label.setMinimumWidth(110)
        self.tilt_label.setStyleSheet(
            f"background-color:{BG_CARD}; color:{ACCENT_CYAN};"
            f"border:1px solid {BORDER_SUBTLE}; border-radius:6px;"
            f"font-size:30px; font-weight:bold; padding:4px;")
        row.addWidget(self.tilt_label)

        self.hint_label = QLabel(
            "The tilt range still missing appears here while you calibrate.")
        self.hint_label.setWordWrap(True)
        self.hint_label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.hint_label.setStyleSheet(
            f"background-color:{BG_CARD}; color:{TEXT_PRIMARY};"
            f"border:1px solid {BORDER_SUBTLE}; border-radius:6px;"
            f"font-size:14px; padding:8px;")
        row.addWidget(self.hint_label, 1)
        lay.addLayout(row)

        # Cobertura por rango
        lay.addWidget(self._section("Tilt coverage"))
        self.chips = BinChips(tilt_bins, min_per_bin)
        lay.addWidget(self.chips)

        # Progreso
        lay.addWidget(self._section("Calibration progress"))
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFormat("%p%")
        self.progress.setMinimumHeight(22)
        self.progress.setStyleSheet(
            f"QProgressBar {{ background-color:{BG_CARD}; color:{TEXT_PRIMARY};"
            f"border:1px solid {BORDER_SUBTLE}; border-radius:5px;"
            f"text-align:center; font-weight:bold; }}"
            f"QProgressBar::chunk {{ background-color:{ACCENT_BLUE};"
            f"border-radius:4px; }}")
        lay.addWidget(self.progress)

        note = QLabel("Not a photo count: it measures pose coverage and how far the "
                      "parameters have settled.")
        note.setWordWrap(True)
        note.setStyleSheet(
            f"color:{TEXT_DIM}; font-size:11px; background:transparent;")
        lay.addWidget(note)

        # Metricas
        lay.addWidget(self._section("Session data"))
        # Dos columnas de pares: la misma informacion en la mitad de alto,
        # que es lo que permite que los botones principales quepan sin
        # desplazar en pantallas de 720 px.
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(3)
        self._metrics = {}
        rows = [
            ("kept", "Views kept"),
            ("fx", "fx uncertainty"),
            ("seen", "Frames seen"),
            ("ere", "Max ERE"),
            ("spread", "Tilt spread"),
            ("worst", "Least determined"),
        ]
        for i, (key, title) in enumerate(rows):
            r, c = divmod(i, 2)
            k = QLabel(title)
            k.setStyleSheet(
                f"color:{TEXT_SECONDARY}; font-size:11px; background:transparent;")
            v = QLabel("--")
            v.setStyleSheet(
                f"color:{TEXT_PRIMARY}; font-size:12px; font-weight:bold;"
                f"background:transparent;")
            grid.addWidget(k, r, c * 2)
            grid.addWidget(v, r, c * 2 + 1, alignment=Qt.AlignRight)
            self._metrics[key] = v
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        lay.addLayout(grid)

        self.set_banner("Ready to start", "Press Start guided calibration", "idle")

    @staticmethod
    def _section(text: str) -> QLabel:
        lab = QLabel(text.upper())
        lab.setStyleSheet(
            f"color:{TEXT_DIM}; font-size:10px; font-weight:bold;"
            f"letter-spacing:1px; background:transparent; margin-top:4px;")
        return lab

    def set_banner(self, title: str, subtitle: str = "", kind: str = "idle"):
        palette = {
            "idle":    (TEXT_SECONDARY, BG_CARD),
            "search":  (YELLOW_WARN, "#3A2E08"),
            "reject":  (RED_OFF, "#450A0A"),
            "pose":    (ACCENT_CYAN, "#0E3A44"),
            "hold":    (GREEN_ON, "#052E16"),
            "capture": (ACCENT_BLUE, "#1E3A5F"),
            "done":    (GREEN_ON, "#052E16"),
        }
        color, bg = palette.get(kind, palette["idle"])
        sub = f"<br><span style='font-size:15px; font-weight:normal'>{subtitle}</span>" if subtitle else ""
        self.banner.setText(
            f"<span style='font-size:30px; font-weight:bold'>{title}</span>{sub}")
        self.banner.setStyleSheet(
            f"background-color:{bg}; color:{color}; border:2px solid {color};"
            f"border-radius:8px; padding:10px;")

    def set_tilt(self, tilt_deg: Optional[float], active_bin: Optional[str] = None):
        if tilt_deg is None:
            self.tilt_label.setText("--°")
            self.tilt_label.setStyleSheet(
                f"background-color:{BG_CARD}; color:{TEXT_DIM};"
                f"border:1px solid {BORDER_SUBTLE}; border-radius:6px;"
                f"font-size:30px; font-weight:bold; padding:4px;")
        else:
            self.tilt_label.setText(f"{tilt_deg:.0f}°")
            self.tilt_label.setStyleSheet(
                f"background-color:{BG_CARD}; color:{ACCENT_CYAN};"
                f"border:1px solid {ACCENT_CYAN}; border-radius:6px;"
                f"font-size:30px; font-weight:bold; padding:4px;")

    def update_status(self, st, active_bin: Optional[str] = None,
                      hint_text: Optional[str] = None):
        """Refrescar todo lo que viene de un SessionStatus.

        ``hint_text`` permite a la pagina pasar la instruccion ya traducida,
        porque la sesion la genera en ingles.
        """
        self.chips.update_counts(st.bin_counts, active_bin)
        self.progress.setValue(int(round(100 * st.overall_progress())))
        self.hint_label.setText(hint_text if hint_text is not None else st.hint)

        self._metrics["kept"].setText(f"{st.accepted} / {st.target}")
        self._metrics["seen"].setText(str(st.seen))

        unc = st.uncertainty
        if unc is None:
            self._metrics["fx"].setText("need more views to fit")
            self._metrics["worst"].setText("--")
        else:
            fx = unc.values.get("fx", 0.0)
            sfx = unc.sigmas.get("fx", 0.0)
            rel = (100.0 * sfx / fx) if fx else 0.0
            colour = GREEN_ON if rel < 0.3 else (YELLOW_WARN if rel < 1.0 else RED_OFF)
            self._metrics["fx"].setText(f"{rel:.2f} %")
            self._metrics["fx"].setStyleSheet(
                f"color:{colour}; font-size:12px; font-weight:bold;"
                f"background:transparent;")
            worst, iod = unc.max_iod()
            self._metrics["worst"].setText(f"{worst} (IOD {iod:.2f})")

        self._metrics["ere"].setText(
            "--" if st.max_ere_px is None else f"{st.max_ere_px:.2f} px")

    def set_spread(self, spread_deg: float):
        self._metrics["spread"].setText(f"{spread_deg:.0f}°")
