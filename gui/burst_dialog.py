"""La ventana del modo rafaga: un boton, y mensajes mientras dispara.

La maquinaria esta en :mod:`camera.burst_capture`, que no importa PyQt ni
abre camaras. Aqui solo hay widgets y un hilo, para que lo de abajo se pueda
ejercitar en una maquina sin Raspberry.

Lo que el operador tiene que ver, que es lo que se pidio: que la tanda esta
corriendo y por donde va. No hay barra de progreso de verdad porque
rpicam-vid no publica su contador, asi que el hilo **cuenta ficheros en
disco** y eso es lo que se escribe, par a par. Es menos bonito que una barra
y es cierto, que importa mas.

Al terminar se dice el ritmo **medido**, no uno teorico: cuantos pares, en
cuantos segundos, cuantos milisegundos entre pares. Esa es la respuesta a
"cuan rapido puedo tomar fotos consecutivas", y solo la da la Raspberry.
"""
from __future__ import annotations

import logging
from pathlib import Path

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox, QDialog, QDoubleSpinBox, QFormLayout, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QPushButton, QSpinBox, QTextEdit, QVBoxLayout,
)

from camera.burst_capture import AjustesRafaga, RafagaEstereo
from gui.icons import get_icon
from gui.theme import (
    ACCENT_BLUE, BG_CARD, BG_DEEP, BG_PANEL, BORDER_SUBTLE, TEXT_DIM,
    TEXT_PRIMARY, TEXT_SECONDARY,
)

logger = logging.getLogger(__name__)

GREEN_ON = "#22C55E"
RED_OFF = "#EF4444"
YELLOW_WARN = "#EAB308"


class _HiloRafaga(QThread):
    linea = pyqtSignal(str)
    terminado = pyqtSignal(object)

    def __init__(self, rafaga: RafagaEstereo, aj: AjustesRafaga, parent=None):
        super().__init__(parent)
        self.rafaga, self.aj = rafaga, aj

    def run(self):
        self.terminado.emit(self.rafaga.correr(self.aj, self.linea.emit))


class BurstDialog(QDialog):
    """Ajustes, boton y registro visible."""

    pares_listos = pyqtSignal(int)

    def __init__(self, camera_config, stereo_camera=None, parent=None):
        super().__init__(parent)
        self.camera_config = camera_config
        self.stereo_camera = stereo_camera
        self.hilo = None

        self.setWindowTitle("Continuous capture")
        self.resize(640, 620)
        self.setStyleSheet(
            f"QDialog {{ background-color: {BG_DEEP}; }}"
            f"QLabel, QCheckBox {{ color: {TEXT_PRIMARY}; }}"
            f"QGroupBox {{ color: {TEXT_SECONDARY}; border: 1px solid "
            f"{BORDER_SUBTLE}; border-radius: 6px; margin-top: 10px;"
            f"padding-top: 10px; }}"
            f"QGroupBox::title {{ left: 10px; subcontrol-origin: margin; }}"
            f"QSpinBox, QDoubleSpinBox {{ background-color: {BG_CARD};"
            f"color: {TEXT_PRIMARY}; border: 1px solid {BORDER_SUBTLE};"
            f"border-radius: 4px; padding: 3px; }}")

        v = QVBoxLayout(self)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(10)

        cab = QLabel(
            "Photo after photo on both cameras at 4056 x 3040, one process "
            "per camera for the whole run.\nrpicam-still has no burst mode, "
            "so this uses the alternative the Raspberry Pi docs give:\n"
            "rpicam-vid --codec mjpeg --segment 1, with --mode forcing the "
            "full sensor read.")
        cab.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 11px;"
            f"background-color: {BG_PANEL}; border-radius: 6px; padding: 8px;")
        cab.setWordWrap(True)
        v.addWidget(cab)

        v.addWidget(self._grupo_tanda())
        v.addWidget(self._grupo_3a())
        self._refrescar_coste()

        self.estado = QLabel("Ready")
        self.estado.setAlignment(Qt.AlignCenter)
        self.estado.setStyleSheet(
            f"background-color: {BG_CARD}; color: {TEXT_SECONDARY};"
            f"padding: 10px; border-radius: 6px; font-size: 15px;"
            f"font-weight: bold; border: 1px solid {BORDER_SUBTLE};")
        v.addWidget(self.estado)

        self.registro = QTextEdit()
        self.registro.setReadOnly(True)
        self.registro.setStyleSheet(
            f"background-color: {BG_PANEL}; color: {TEXT_SECONDARY};"
            f"border: 1px solid {BORDER_SUBTLE}; border-radius: 6px;"
            f"font-family: Consolas, monospace; font-size: 11px;")
        v.addWidget(self.registro, 1)

        h = QHBoxLayout()
        self.btn_disparar = QPushButton("  Start burst")
        self.btn_disparar.setIcon(get_icon("camera", "white", 16))
        self.btn_disparar.setFixedHeight(42)
        self.btn_disparar.setStyleSheet(
            f"QPushButton {{ background-color: {ACCENT_BLUE}; color: white;"
            f"font-weight: bold; font-size: 15px; border-radius: 6px; }}"
            f"QPushButton:hover {{ background-color: #60A5FA; }}"
            f"QPushButton:disabled {{ background-color: {BG_CARD};"
            f"color: {TEXT_DIM}; }}")
        self.btn_disparar.clicked.connect(self.disparar)
        h.addWidget(self.btn_disparar, 2)

        self.btn_parar = QPushButton("  Stop")
        self.btn_parar.setIcon(get_icon("stop", "white", 16))
        self.btn_parar.setFixedHeight(42)
        self.btn_parar.setEnabled(False)
        self.btn_parar.setStyleSheet(
            f"QPushButton {{ background-color: {RED_OFF}; color: white;"
            f"font-weight: bold; border-radius: 6px; }}"
            f"QPushButton:disabled {{ background-color: {BG_CARD};"
            f"color: {TEXT_DIM}; }}")
        self.btn_parar.clicked.connect(self.parar)
        h.addWidget(self.btn_parar, 1)
        v.addLayout(h)

    # -- ajustes ----------------------------------------------------------

    def _grupo_tanda(self) -> QGroupBox:
        g = QGroupBox("The run")
        f = QFormLayout(g)

        self.sp_pares = QSpinBox()
        self.sp_pares.setRange(1, 2000)
        self.sp_pares.setValue(30)
        f.addRow("Pairs to keep", self.sp_pares)

        self.sp_fps = QDoubleSpinBox()
        self.sp_fps.setRange(0.2, 30.0)
        self.sp_fps.setSingleStep(0.5)
        self.sp_fps.setValue(5.0)
        self.sp_fps.setToolTip(
            "Nominal frame rate asked of the sensor. The real ceiling at "
            "4056x3040 depends on the mode and the load; the run reports "
            "what it actually achieved.")
        f.addRow("Frames per second", self.sp_fps)

        self.sp_calidad = QSpinBox()
        self.sp_calidad.setRange(1, 100)
        self.sp_calidad.setValue(95)
        self.sp_calidad.setToolTip(
            "MJPEG quality. rpicam-vid defaults to 50, which loses real "
            "detail on a 1 px wire. Do not go below 90 here.")
        f.addRow("JPEG quality", self.sp_calidad)

        self.chk_sync = QCheckBox(
            "Synchronise the two cameras (--sync server/client)")
        self.chk_sync.setChecked(True)
        self.chk_sync.setToolTip(
            "Frame start times match within tens of microseconds for two "
            "cameras of the same model on the same Pi. Costs a run-in of "
            "about 100 frames before the sync point, which is discarded.")
        f.addRow(self.chk_sync)

        # El rodaje son 100 fotogramas al ritmo pedido, asi que a 2 fps son
        # 50 s de espera. Se recalcula al mover cualquiera de los dos
        # controles, porque enterarse despues de pulsar es tarde.
        self.lbl_coste = QLabel()
        self.lbl_coste.setWordWrap(True)
        self.lbl_coste.setStyleSheet(f"color: {TEXT_DIM}; font-size: 10px;")
        f.addRow(self.lbl_coste)
        for w in (self.sp_fps, self.sp_pares):
            w.valueChanged.connect(self._refrescar_coste)
        self.chk_sync.stateChanged.connect(self._refrescar_coste)
        return g

    def _refrescar_coste(self, *_):
        # ajustes() lee tambien los controles de 3A, que se construyen
        # despues de este grupo. La primera llamada buena la hace __init__
        # cuando ya existe todo.
        if not hasattr(self, "sp_shutter"):
            return
        aj = self.ajustes()
        util = aj.n_pares / aj.fps if aj.fps > 0 else 0.0
        if aj.rodaje_segundos > 0:
            txt = (f"At {aj.fps:g} fps: about {aj.rodaje_segundos:.0f} s of "
                   f"sync run-in, then about {util:.0f} s shooting the "
                   f"{aj.n_pares} pairs that are kept.")
        else:
            txt = (f"At {aj.fps:g} fps: about {util:.0f} s, no run-in. The "
                   f"two cameras free-run, so a pair is not one instant.")
        self.lbl_coste.setText(
            txt + "  These are the rates asked for, not measured; the run "
                  "reports what it actually achieved.")

    def _grupo_3a(self) -> QGroupBox:
        g = QGroupBox("Exposure and white balance")
        f = QFormLayout(g)

        nota = QLabel(
            "Two separate processes cannot share their 3A, and the docs say "
            "so. Left alone, each camera re-decides exposure during the run "
            "and the pair stops being comparable. Zero means auto.")
        nota.setWordWrap(True)
        nota.setStyleSheet(f"color: {YELLOW_WARN}; font-size: 10px;")
        f.addRow(nota)

        self.sp_shutter = QSpinBox()
        self.sp_shutter.setRange(0, 200000)
        self.sp_shutter.setSingleStep(500)
        self.sp_shutter.setValue(0)
        self.sp_shutter.setSuffix(" us")
        f.addRow("Shutter", self.sp_shutter)

        self.sp_gain = QDoubleSpinBox()
        self.sp_gain.setRange(0.0, 32.0)
        self.sp_gain.setSingleStep(0.5)
        self.sp_gain.setValue(0.0)
        f.addRow("Gain", self.sp_gain)

        self.sp_awb_r = QDoubleSpinBox()
        self.sp_awb_r.setRange(0.0, 8.0)
        self.sp_awb_r.setSingleStep(0.1)
        f.addRow("AWB red gain", self.sp_awb_r)

        self.sp_awb_b = QDoubleSpinBox()
        self.sp_awb_b.setRange(0.0, 8.0)
        self.sp_awb_b.setSingleStep(0.1)
        f.addRow("AWB blue gain", self.sp_awb_b)
        return g

    def ajustes(self) -> AjustesRafaga:
        return AjustesRafaga(
            n_pares=self.sp_pares.value(),
            fps=self.sp_fps.value(),
            calidad=self.sp_calidad.value(),
            sincronizar=self.chk_sync.isChecked(),
            shutter_us=self.sp_shutter.value(),
            ganancia=self.sp_gain.value(),
            awb_rojo=self.sp_awb_r.value(),
            awb_azul=self.sp_awb_b.value())

    # -- marcha -----------------------------------------------------------

    def di(self, linea: str, color: str = None):
        self.registro.append(
            f'<span style="color:{color or TEXT_SECONDARY}">{linea}</span>')
        self.registro.verticalScrollBar().setValue(
            self.registro.verticalScrollBar().maximum())
        if linea.startswith("par ") or linea.startswith("sincronizando"):
            self.estado.setText(linea)

    def disparar(self):
        aj = self.ajustes()
        self.registro.clear()
        self.btn_disparar.setEnabled(False)
        self.btn_parar.setEnabled(True)
        self._pintar_estado("Starting...", YELLOW_WARN)

        izq = getattr(self.stereo_camera, "left_camera_id", 0)
        der = getattr(self.stereo_camera, "right_camera_id", 1)
        rafaga = RafagaEstereo(self.camera_config, izq, der,
                               Path("data/captures"))
        self.rafaga = rafaga
        self.hilo = _HiloRafaga(rafaga, aj, self)
        self.hilo.linea.connect(
            lambda s: self.di(s, YELLOW_WARN if s.startswith("aviso") else None))
        self.hilo.terminado.connect(self._fin)
        self.hilo.start()

    def parar(self):
        if getattr(self, "rafaga", None) is not None:
            self.di("stopping...", YELLOW_WARN)
            self.rafaga.parar()
        self.btn_parar.setEnabled(False)

    def _pintar_estado(self, texto: str, color: str):
        self.estado.setText(texto)
        self.estado.setStyleSheet(
            f"background-color: {BG_CARD}; color: {color}; padding: 10px;"
            f"border-radius: 6px; font-size: 15px; font-weight: bold;"
            f"border: 1px solid {color};")

    def _fin(self, res):
        self.btn_disparar.setEnabled(True)
        self.btn_parar.setEnabled(False)
        if res.ok:
            self._pintar_estado(res.resumen(), GREEN_ON)
            self.di(res.resumen(), GREEN_ON)
            self.di(f"saved in data/captures, one folder per pair: "
                    f"{res.pares[0].name} ... {res.pares[-1].name}")
            self.pares_listos.emit(len(res.pares))
        else:
            self._pintar_estado("Burst failed", RED_OFF)
            self.di(res.resumen(), RED_OFF)

    def closeEvent(self, e):
        if self.hilo is not None and self.hilo.isRunning():
            self.parar()
            self.hilo.wait(8000)
        super().closeEvent(e)
