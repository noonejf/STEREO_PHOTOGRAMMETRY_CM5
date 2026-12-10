"""Visor de la biblioteca de capturas: mirar todo y borrar lo que no sirve.

**No es parte del pipeline.** Es una herramienta que se abre cuando se
quiera, mira ``data/captures`` entera y deja descartar pares. El pipeline no
la llama ni depende de ella.

Por que hace falta: una rafaga deja decenas de pares de golpe y la mayoria no
van a servir. Hasta ahora la unica forma de saber cual era cual era abrir el
explorador de ficheros y cargar JPEG de 4056x3040 de uno en uno.

**Las miniaturas se decodifican a 1/8, no se reducen despues.**
``cv2.IMREAD_REDUCED_COLOR_8`` le pide al decodificador JPEG que saque la
imagen ya pequena, 507x380 desde 4056x3040, sin montar nunca los 12 Mpx en
memoria. Decodificar entero y luego llamar a ``resize`` cuesta del orden de
veinte veces mas y con 466 pares eso es la diferencia entre util e inservible.
El hilo de carga emite cada miniatura en cuanto la tiene, asi que la rejilla
se llena a la vista en vez de congelarse hasta el final.

**Borrar pide confirmacion y dice cuanto.** El dialogo nombra el numero de
pares y los megabytes, porque borrar 60 carpetas de 4056x3040 no se deshace.
Ademas se borra la carpeta entera del par, no los JPEG sueltos: una carpeta
a medias es justo lo que la pagina de Procesamiento no sabe leer.

Las sesiones **incompletas** (sin ``left.jpg``, sin ``right.jpg``, o vacias)
salen marcadas y tienen su propio filtro, porque son las primeras que uno
quiere limpiar: en el archivo actual hay 481 carpetas y 466 con imagen.
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import List, Optional

import cv2
from PyQt5.QtCore import QSize, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QCheckBox, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from gui.icons import get_icon
from gui.theme import (
    ACCENT_BLUE, BG_CARD, BG_DEEP, BG_PANEL, BORDER_SUBTLE, TEXT_DIM,
    TEXT_PRIMARY, TEXT_SECONDARY,
)

logger = logging.getLogger(__name__)

GREEN_ON = "#22C55E"
RED_OFF = "#EF4444"
YELLOW_WARN = "#EAB308"

#: Ancho de la miniatura en la rejilla, en pixeles de pantalla.
ANCHO_MINIATURA = 232
#: Columnas de la rejilla. Con 232 px entran cuatro en una ventana de 1100.
COLUMNAS = 4


def _sesiones(raiz: Path) -> List[Path]:
    if not raiz.exists():
        return []
    return sorted((d for d in raiz.iterdir() if d.is_dir()
                   and not d.name.startswith(".")),
                  key=lambda d: d.name, reverse=True)


def _imagenes(sesion: Path):
    """(izquierda, derecha), cualquiera puede ser None."""
    def busca(*nombres):
        for n in nombres:
            p = sesion / n
            if p.exists():
                return p
        return None
    return busca("left.jpg", "left.png"), busca("right.jpg", "right.png")


def _peso(sesion: Path) -> int:
    return sum(f.stat().st_size for f in sesion.rglob("*") if f.is_file())


class _CargadorMiniaturas(QThread):
    """Decodifica a 1/8 en segundo plano y entrega segun van saliendo."""

    lista = pyqtSignal(int, QImage)
    avance = pyqtSignal(int, int)

    def __init__(self, rutas: List[Optional[Path]], parent=None):
        super().__init__(parent)
        self.rutas = rutas
        self._parar = False

    def detener(self):
        self._parar = True

    def run(self):
        total = len(self.rutas)
        for i, ruta in enumerate(self.rutas):
            if self._parar:
                return
            self.avance.emit(i + 1, total)
            if ruta is None:
                continue
            try:
                # 1/8 directo en el decodificador: nunca se monta la imagen
                # de 12 Mpx en memoria.
                img = cv2.imread(str(ruta), cv2.IMREAD_REDUCED_COLOR_8)
                if img is None:
                    continue
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                h, w = img.shape[:2]
                # copy() porque QImage no se queda con el buffer de numpy y
                # el array muere al salir de la iteracion.
                self.lista.emit(i, QImage(img.data, w, h, 3 * w,
                                          QImage.Format_RGB888).copy())
            except Exception:                              # noqa: BLE001
                logger.exception("miniatura fallida: %s", ruta)


class _Tarjeta(QFrame):
    """Un par en la rejilla: miniatura, nombre y casilla."""

    def __init__(self, sesion: Path, completa: bool, al_cambiar=None,
                 parent=None):
        super().__init__(parent)
        self.sesion = sesion
        self.completa = completa
        self._al_cambiar = al_cambiar
        self.setFixedWidth(ANCHO_MINIATURA + 16)
        self._pintar(False)

        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(4)

        self.lbl_img = QLabel("cargando...")
        self.lbl_img.setAlignment(Qt.AlignCenter)
        self.lbl_img.setFixedHeight(int(ANCHO_MINIATURA * 3 / 4))
        self.lbl_img.setStyleSheet(
            f"background-color: {BG_DEEP}; color: {TEXT_DIM};"
            f"border-radius: 4px; font-size: 11px;")
        v.addWidget(self.lbl_img)

        fila = QHBoxLayout()
        self.casilla = QCheckBox()
        self.casilla.stateChanged.connect(self._cambio)
        fila.addWidget(self.casilla)
        # El nombre se recorta por la izquierda y no por la derecha: lo que
        # distingue dos capturas de la misma tanda es la cola, no el prefijo
        # sim_studio_ o stereo_ que comparten todas.
        txt = sesion.name.replace("stereo_", "")
        if not completa:
            txt += "  (incomplete)"
        lbl = QLabel()
        lbl.setFixedWidth(ANCHO_MINIATURA - 24)
        lbl.setText(lbl.fontMetrics().elidedText(
            txt, Qt.ElideLeft, lbl.width()))
        lbl.setToolTip(str(sesion))
        lbl.setStyleSheet(
            f"color: {TEXT_SECONDARY if completa else YELLOW_WARN};"
            f"font-size: 11px; background: transparent;")
        fila.addWidget(lbl, 1)
        v.addLayout(fila)

    @property
    def marcada(self) -> bool:
        return self.casilla.isChecked()

    def _cambio(self, _):
        self._pintar(self.marcada)
        if self._al_cambiar:
            self._al_cambiar()

    def _pintar(self, marcada: bool):
        borde = RED_OFF if marcada else BORDER_SUBTLE
        self.setStyleSheet(
            f"QFrame {{ background-color: {BG_CARD}; border-radius: 6px;"
            f"border: 2px solid {borde}; }}")

    def poner(self, img: QImage):
        self.lbl_img.setPixmap(QPixmap.fromImage(img).scaled(
            QSize(ANCHO_MINIATURA, int(ANCHO_MINIATURA * 3 / 4)),
            Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def mouseDoubleClickEvent(self, _):
        self.casilla.toggle()


class CaptureBrowser(QDialog):
    """La ventana entera."""

    def __init__(self, raiz: Path = Path("data/captures"), parent=None):
        super().__init__(parent)
        self.raiz = Path(raiz)
        self.tarjetas: List[_Tarjeta] = []
        self.cargador: Optional[_CargadorMiniaturas] = None

        self.setWindowTitle("Capture library")
        self.setModal(False)
        self.resize(1120, 760)
        self.setStyleSheet(
            f"QDialog {{ background-color: {BG_DEEP}; }}"
            f"QLabel {{ color: {TEXT_PRIMARY}; }}"
            f"QCheckBox {{ color: {TEXT_SECONDARY}; }}")

        raiz_v = QVBoxLayout(self)
        raiz_v.setContentsMargins(14, 14, 14, 14)
        raiz_v.setSpacing(10)
        raiz_v.addWidget(self._barra())

        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setStyleSheet(
            f"QScrollArea {{ background-color: {BG_PANEL}; border-radius: 8px;"
            f"border: 1px solid {BORDER_SUBTLE}; }}")
        self.lienzo = QWidget()
        self.rejilla = QGridLayout(self.lienzo)
        self.rejilla.setContentsMargins(12, 12, 12, 12)
        self.rejilla.setSpacing(10)
        self.rejilla.setAlignment(Qt.AlignTop)
        self.area.setWidget(self.lienzo)
        raiz_v.addWidget(self.area, 1)

        raiz_v.addWidget(self._pie())
        self.recargar()

    # -- construccion -----------------------------------------------------

    def _barra(self) -> QWidget:
        w = QFrame()
        w.setStyleSheet(f"QFrame {{ background-color: {BG_PANEL};"
                        f"border-radius: 8px; }}")
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 10, 12, 10)

        self.lbl_cuenta = QLabel("...")
        self.lbl_cuenta.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 14px; font-weight: bold;"
            f"background: transparent;")
        h.addWidget(self.lbl_cuenta)
        h.addStretch()

        self.chk_solo_malas = QCheckBox("Only incomplete")
        self.chk_solo_malas.setToolTip(
            "Sessions with no left.jpg or no right.jpg. The processing page "
            "cannot open these, so they are the first thing to clean out.")
        self.chk_solo_malas.stateChanged.connect(lambda _: self.recargar())
        h.addWidget(self.chk_solo_malas)

        for texto, fn in (("Select all", lambda: self._marcar(True)),
                          ("Select none", lambda: self._marcar(False))):
            b = QPushButton(texto)
            b.setFixedHeight(28)
            b.setStyleSheet(
                f"QPushButton {{ background-color: {BG_CARD};"
                f"color: {TEXT_PRIMARY}; border-radius: 5px; padding: 0 12px; }}"
                f"QPushButton:hover {{ background-color: #3B4B60; }}")
            b.clicked.connect(fn)
            h.addWidget(b)
        return w

    def _pie(self) -> QWidget:
        w = QFrame()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)

        self.barra = QProgressBar()
        self.barra.setFixedHeight(18)
        self.barra.setVisible(False)
        h.addWidget(self.barra, 1)

        self.btn_borrar = QPushButton("  Delete selected")
        self.btn_borrar.setIcon(get_icon("cross", "white", 16))
        self.btn_borrar.setFixedHeight(36)
        self.btn_borrar.setStyleSheet(
            f"QPushButton {{ background-color: {RED_OFF}; color: white;"
            f"font-weight: bold; border-radius: 6px; padding: 0 18px; }}"
            f"QPushButton:hover {{ background-color: #F87171; }}"
            f"QPushButton:disabled {{ background-color: {BG_CARD};"
            f"color: {TEXT_DIM}; }}")
        self.btn_borrar.clicked.connect(self.borrar_marcadas)
        h.addWidget(self.btn_borrar)

        b = QPushButton("  Close")
        b.setIcon(get_icon("check", TEXT_PRIMARY, 16))
        b.setFixedHeight(36)
        b.setStyleSheet(
            f"QPushButton {{ background-color: {BG_CARD}; color: {TEXT_PRIMARY};"
            f"border-radius: 6px; padding: 0 18px; }}")
        b.clicked.connect(self.close)
        h.addWidget(b)
        return w

    # -- contenido --------------------------------------------------------

    def recargar(self):
        if self.cargador is not None:
            self.cargador.detener()
            self.cargador.wait(2000)
            self.cargador = None
        while self.rejilla.count():
            it = self.rejilla.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.tarjetas = []

        todas = _sesiones(self.raiz)
        rutas: List[Optional[Path]] = []
        mostradas = 0
        for s in todas:
            izq, der = _imagenes(s)
            completa = izq is not None and der is not None
            if self.chk_solo_malas.isChecked() and completa:
                continue
            t = _Tarjeta(s, completa, self._refrescar_boton)
            if not completa:
                t.lbl_img.setText("no image" if izq is None and der is None
                                  else "incomplete pair")
            self.rejilla.addWidget(t, mostradas // COLUMNAS,
                                   mostradas % COLUMNAS)
            self.tarjetas.append(t)
            rutas.append(izq)
            mostradas += 1

        incompletas = sum(1 for s in todas if None in _imagenes(s))
        self.lbl_cuenta.setText(
            f"{len(todas)} capture sessions, {incompletas} incomplete"
            + (f"   showing {mostradas}" if mostradas != len(todas) else ""))
        self._refrescar_boton()

        if rutas:
            self.barra.setVisible(True)
            self.cargador = _CargadorMiniaturas(rutas, self)
            self.cargador.lista.connect(self._poner)
            self.cargador.avance.connect(self._avance)
            self.cargador.start()

    def _poner(self, i: int, img: QImage):
        if 0 <= i < len(self.tarjetas):
            self.tarjetas[i].poner(img)

    def _avance(self, hechas: int, total: int):
        self.barra.setMaximum(total)
        self.barra.setValue(hechas)
        if hechas >= total:
            self.barra.setVisible(False)

    def _marcar(self, valor: bool):
        for t in self.tarjetas:
            t.casilla.setChecked(valor)
        self._refrescar_boton()

    def _refrescar_boton(self):
        n = sum(1 for t in self.tarjetas if t.marcada)
        self.btn_borrar.setEnabled(n > 0)
        self.btn_borrar.setText(f"  Delete selected ({n})" if n
                                else "  Delete selected")

    # -- borrado ----------------------------------------------------------

    def borrar_marcadas(self):
        elegidas = [t.sesion for t in self.tarjetas if t.marcada]
        if not elegidas:
            return
        megas = sum(_peso(s) for s in elegidas) / 1e6
        muestra = "\n".join(f"  {s.name}" for s in elegidas[:8])
        if len(elegidas) > 8:
            muestra += f"\n  ... and {len(elegidas) - 8} more"

        c = QMessageBox(self)
        c.setIcon(QMessageBox.Warning)
        c.setWindowTitle("Delete capture sessions")
        c.setText(f"Delete {len(elegidas)} capture session"
                  f"{'s' if len(elegidas) > 1 else ''}?")
        c.setInformativeText(
            f"{megas:.0f} MB will be freed. This cannot be undone.\n\n"
            f"{muestra}")
        c.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
        c.setDefaultButton(QMessageBox.Cancel)
        if c.exec_() != QMessageBox.Yes:
            return

        borradas, fallos = 0, []
        for s in elegidas:
            try:
                shutil.rmtree(s)
                borradas += 1
            except OSError as exc:
                fallos.append(f"{s.name}: {exc}")
        logger.info("visor de capturas: borradas %d sesiones, %.0f MB",
                    borradas, megas)
        if fallos:
            QMessageBox.warning(
                self, "Some sessions were not deleted",
                f"Deleted {borradas} of {len(elegidas)}.\n\n"
                + "\n".join(fallos[:10]))
        self.recargar()

    def closeEvent(self, e):
        if self.cargador is not None:
            self.cargador.detener()
            self.cargador.wait(2000)
        super().closeEvent(e)
