#!/usr/bin/env python3
"""
Simulation page: look at what the simulation rendered, and at where it was
rendered from.

This page replaces a published HTML artifact. The artifact worked, but it
lived in a claude.ai account and the project cannot depend on one: the
measurements belong to the repository and the deliverables, and the thing
that lets an operator walk through them belongs to the application the
operator already opens. Nothing here computes anything new. Every number
comes from a CSV that a measuring script wrote and that is versioned beside
the experiment:

    SIMULATION/experimentos/sol_esfera/medidas.csv
    SIMULATION/experimentos/estudio_luminarias_reales/medidas_familia.csv

So the page is a reader, never a second implementation of the measurement.
If a figure here disagrees with the deliverable, the CSV is wrong or stale,
and the fix is to re-run ``tools/medir_esfera.py`` and not to patch this
file.

**Why the orbit diagram is drawn and not just the sphere of dots.** The
first version of this viewer showed a flat disc of markers, and the honest
report from the first person to use it was that it was disorienting: a dot
on a disc does not say where the sun is, because it does not say where
anything else is. A direction only means something next to the cord it
lights and the cameras that look at it. So the diagram draws the scene:
the cord with the shape it actually has in the render, the stereo pair at
the near end with its image frame, the world axes, and the sphere of
directions around all of it. Dragging turns the **view**, never the sun.
The sun is chosen by clicking a marker or by the grid below, and both say
so on screen, because a control that silently does two things is the
reason the first one was confusing.

**The images are a display copy.** Gamma ``0.42`` is applied before any
resize, the same curve and the same order as ``tools/armar_esfera_web.py``
and ``tools/fig_renders.py``. The render is correctly exposed and the cord
still sits a few tens of levels above a near-black background, which is
plenty for the sensor and nothing for a screen. The curve is monotone so
it invents no pixel and swaps no two, but the copy stops being
proportional to light: no measurement comes out of what is displayed here.
"""

from __future__ import annotations

import csv
import math
import os
from typing import Dict, List, Optional, Tuple

import numpy as np

from PyQt5.QtCore import QPoint, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import (
    QBrush, QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap,
    QPolygonF,
)
from PyQt5.QtWidgets import (
    QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSizePolicy, QTabWidget, QVBoxLayout, QWidget,
)

from utils.logger import get_logger

logger = get_logger(__name__)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BG_DEEP = "#0F172A"
BG_PANEL = "#1E293B"
BG_CARD = "#273548"
ACCENT_CYAN = "#22D3EE"
ACCENT_AMBER = "#F59E0B"
TEXT_PRIMARY = "#E2E8F0"
TEXT_SECONDARY = "#94A3B8"
TEXT_DIM = "#64748B"
BORDER_SUBTLE = "#334155"

#: La misma curva de realce que usan las figuras y el visor web, y por la
#: misma razon. Se aplica ANTES de encoger, nunca al reves: encoger primero
#: reparte un cordon de 1.7 px entre tres vecinos y lo borra.
GAMMA = 0.42

#: Arrastrar y hacer clic son dos cosas. Por debajo de este umbral, en
#: pixeles, el gesto fue un clic y selecciona; por encima giro la vista.
UMBRAL_ARRASTRE = 4

#: El yaw da la vuelta entera: la vista puede ponerse detras del par y
#: mirarlo desde el otro lado, como cualquier visor de CAD.
#:
#: Estuvo recortado a 4..176 grados por una razon que ya no se sostiene. El
#: vector "derecha de la pantalla" es ``(f_y, -f_x, 0)`` normalizado, asi
#: que su componente en X vale ``sin(yaw)`` y cambia de signo al cruzar los
#: 180: desde atras, las dos camaras se ven al reves que desde adelante.
#: Eso no es un error de dibujo, es lo que pasa al rodear un objeto, y
#: taparlo costaba media esfera de movimiento. Lo que queda en su lugar son
#: dos avisos que no mienten en ninguna orientacion: la pareja se dibuja
#: como una sola caja ``L+R`` cuando la vista no separa a las camaras lo
#: suficiente (``SEPARACION_MINIMA``), y el pie de la figura dice cuando se
#: esta mirando desde atras.
#:
#: La inclinacion si sigue acotada, pero por una razon tecnica y no de
#: criterio: el vector hacia arriba se construye con un producto vectorial
#: contra el eje Z del mundo, que degenera en los polos exactos.
PITCH_LIMITE = 89.0

#: Cuanto tiene que separar la vista a las dos camaras, en fraccion de la
#: base, para que valga la pena decir cual es cual. Es ``sin(yaw)``, asi que
#: 0.5 son las vistas entre 30 y 150 grados de yaw. Fuera de ahi se dibuja
#: una sola caja ``L+R``.
SEPARACION_MINIMA = 0.5

#: **El diagrama se dibuja en espejo sobre el eje X.** Lo pidio Jose el 25 de
#: noviembre de 2026 y es una decision suya sobre como quiere leer la figura,
#: no una correccion: se le midio en contra dos veces y las dos dieron que el
#: reparto original era el correcto.
#:
#: * El signo de la disparidad. En el par de azimut 0, ``x_izq - x_der`` sale
#:   POSITIVO en 3 de 3 filas muestreadas, y las profundidades implicadas son
#:   13.1 m y 20.6 m sobre un cable de 24.5 m. Con las imagenes cambiadas la
#:   disparidad seria negativa y la profundidad tambien.
#: * La iluminacion. A azimut 90 el sol esta en -x y la camara izquierda, que
#:   esta en x = -50 mm, ve 27479 px de cordon iluminado contra 2478 de la
#:   derecha; a azimut 270 se invierte exacto, 1351 contra 63186; a 0 y a 180
#:   quedan parejas.
#:
#: Asi que el espejo es una preferencia de lectura y **el diagrama queda
#: invertido respecto de los renders y del capitulo 6 del informe**, que no
#: se tocan. La figura lo dice en pantalla para que nadie compare las dos
#: cosas y concluya que los renders estan mal.
#:
#: Se aplica en un solo sitio, ``_proyectar``, asi que arrastra a todo lo que
#: dibuja el widget: el cordon, el par estereo, la esfera, los 82 marcadores
#: y el rayo del sol. Poner ``False`` devuelve la figura a la orientacion
#: medida, y es un cambio de una linea.
ESPEJO_X = True


# ─────────────────────────────────────────────────────── la escena medida

#: Geometria de la variante SOL, copiada de ``SIMULATION/build_tv2_studio.py``
#: y de la entrada ``"SOL"`` de ``render_studio_iterations.VARIANTES``. Esta
#: duplicada a proposito y en un solo lugar: el diagrama tiene que poder
#: dibujarse en la CM5, donde no hay Blender y por tanto no se puede importar
#: el modulo que construye la escena. Si cambia la variante, cambia esto.
ESCENA = dict(
    cord_y0=2.0, cord_y1=26.5, cord_x=0.0, cord_z=5.0,
    cam_y=2.0, baseline_mm=100.0, focal_mm=8.0,
    wave_x=(0.0, 0.35), wave_z=(-0.55, 0.30, 0.20),
)


def _suma_modos(t: float, amplitudes) -> float:
    """``sum(a_k sin(k pi t))``, igual que ``build_tv2_studio._mode_sum``."""
    return sum(a * math.sin((k + 1) * math.pi * t)
               for k, a in enumerate(amplitudes) if a)


def puntos_del_cable(segmentos: int = 80) -> List[Tuple[float, float, float]]:
    """El cordon tal como se renderizo, con origen en el par estereo.

    En coordenadas del diagrama: X a la derecha de la imagen, Y a lo largo
    del cable alejandose de las camaras, Z arriba. El origen es el punto
    medio de la base estereo, que es donde esta el extremo cercano del
    cable.
    """
    largo = ESCENA["cord_y1"] - ESCENA["cord_y0"]
    pts = []
    for i in range(segmentos):
        t = i / (segmentos - 1)
        pts.append((_suma_modos(t, ESCENA["wave_x"]),
                    t * largo,
                    _suma_modos(t, ESCENA["wave_z"])))
    return pts


def direccion_del_sol(azimut_deg: float, inclinacion_deg: float):
    """Hacia donde VIAJA la luz, con el convenio de ``build_sun``.

    ``(cos t sin o, -sin t, -cos t cos o)``. A 0 y 0 el haz baja desde
    arriba, perpendicular al cable; a 90 de azimut llega del lado -x; a 180
    de abajo. La inclinacion lo tumba a lo largo del propio cable:
    positiva, el sol esta del lado del extremo lejano.
    """
    o = math.radians(azimut_deg)
    t = math.radians(inclinacion_deg)
    return (math.cos(t) * math.sin(o), -math.sin(t), -math.cos(t) * math.cos(o))


# ───────────────────────────────────────────────────────── lectura de datos

class Direccion:
    """Una direccion del sol, con lo que se midio en ella."""

    __slots__ = ("azimut", "inclinacion", "carpeta", "contraste",
                 "contraste_lejos", "ciego_pct", "ciego_desde", "ciego_hasta")

    def __init__(self, fila: dict):
        self.azimut = float(fila["azimut_deg"])
        self.inclinacion = float(fila["inclinacion_deg"])
        self.carpeta = fila["carpeta"]
        self.contraste = float(fila["contraste"])
        self.contraste_lejos = float(fila["contraste_lejos"])
        self.ciego_pct = float(fila["ciego_pct"])
        self.ciego_desde = float(fila["ciego_desde_m"])
        self.ciego_hasta = float(fila["ciego_hasta_m"])

    @property
    def clave(self):
        return (self.azimut, self.inclinacion)


#: Las esferas medidas, en el orden del selector. Cada una es un experimento
#: completo de 112 direcciones sobre la MISMA escena, cambiando solo la
#: camara: el cable, el cordon, el sol y las muestras son identicos, asi que
#: la diferencia entre las dos es el sensor y su lente y nada mas.
#:
#: El rotulo dice el sensor porque es la pregunta que contestan juntas, que
#: es si el global shutter sirve. La respuesta esta medida y es que con el
#: 6 mm no: el cordon mide 0.58 px a 3 m contra 1.72 del IMX477.
ESFERAS = (
    ("IMX477, 8 mm (rolling)", "sol_esfera"),
    ("IMX296, 6 mm (global shutter)", "sol_esfera_imx296"),
)


def leer_esfera(experimento: str = "sol_esfera") -> List[Direccion]:
    """Las direcciones medidas, de la CSV que escribe ``medir_esfera.py``."""
    ruta = os.path.join(ROOT, "SIMULATION", "experimentos", experimento,
                        "medidas.csv")
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        return [Direccion(fila) for fila in csv.DictReader(f)]


def leer_familia() -> List[dict]:
    """Las variantes del estudio, de ``medidas_familia.csv``."""
    ruta = os.path.join(ROOT, "SIMULATION", "experimentos",
                        "estudio_luminarias_reales", "medidas_familia.csv")
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Par:
    """De donde salen las dos imagenes de un caso, y si ya vienen realzadas.

    Hay dos sitios y el orden importa. ``data/captures`` tiene el render
    crudo a resolucion completa, que es lo mejor que se puede mirar, y
    **no esta versionado**: en un clon limpio, o en la Raspberry, no
    existe. Al lado de cada experimento hay una copia chica que si se
    versiona, la que escribe ``tools/armar_vistas_simulacion.py``.

    ``ya_realzada`` existe para no aplicar la gamma dos veces. La copia
    chica se graba ya realzada, porque es para mirar; el render crudo no.
    Realzar lo ya realzado da un cordon que parece el doble de brillante
    de lo que es, y eso en una pagina que existe para juzgar contraste no
    es un detalle cosmetico.
    """

    __slots__ = ("izquierda", "derecha", "ya_realzada")

    def __init__(self, izquierda, derecha, ya_realzada):
        self.izquierda = izquierda
        self.derecha = derecha
        self.ya_realzada = ya_realzada


def _si_esta(ruta):
    return ruta if ruta and os.path.exists(ruta) else None


def par_crudo(carpeta: str) -> Optional[Par]:
    base = os.path.join(ROOT, "data", "captures", carpeta)
    izq = _si_esta(os.path.join(base, "left.jpg"))
    if not izq:
        return None
    return Par(izq, _si_esta(os.path.join(base, "right.jpg")), False)


def par_esfera(d: "Direccion", experimento: str = "sol_esfera") -> Par:
    crudo = par_crudo(d.carpeta)
    if crudo:
        return crudo
    base = os.path.join(ROOT, "SIMULATION", "experimentos", experimento,
                        "vistas", f"az{d.azimut:05.1f}_inc{d.inclinacion:+06.1f}")
    # Las 82 direcciones tienen las dos camaras. Si una faltara, ``_si_esta``
    # devuelve None y el panel esconde ese lado en vez de dejar un hueco.
    return Par(_si_esta(f"{base}.jpg"), _si_esta(f"{base}_right.jpg"), True)


def leer_inclinacion() -> List[dict]:
    """El barrido de inclinacion de las luminarias, ordenado por angulo.

    Es la tercera CSV del experimento del estudio, la que escribe
    ``tools/medir_cuarto.py --csv-dir``, y la que alimenta la tabla del
    capitulo 5. Aqui no se recalcula nada, igual que en las otras dos.
    """
    ruta = os.path.join(ROOT, "SIMULATION", "experimentos",
                        "estudio_luminarias_reales", "medidas_inclinacion.csv")
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    return sorted(filas, key=lambda r: float(r["inclinacion_deg"]))


def leer_direccion_haz() -> Dict[str, List[dict]]:
    """Los tres barridos de direccion, agrupados por variante.

    Es la cuarta CSV del experimento, la que escribe
    ``tools/medir_cuarto.py --csv-dir`` desde el 27 de noviembre de 2026.
    Separan **inclinar** de **hacia donde**, que la tabla del capitulo 5 no
    separa porque inclina siempre en la misma direccion.
    """
    ruta = os.path.join(ROOT, "SIMULATION", "experimentos",
                        "estudio_luminarias_reales",
                        "medidas_direccion_haz.csv")
    if not os.path.exists(ruta):
        return {}
    grupos: Dict[str, List[dict]] = {}
    with open(ruta, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            grupos.setdefault(fila["variante"], []).append(fila)
    for filas in grupos.values():
        filas.sort(key=lambda r: float(r["inclinacion_deg"]))
    return grupos


#: Los barridos que la pestana ofrece, en orden, con el rotulo y el tramo de
#: cable sobre el que corren.
#:
#: **Los dos tramos son distintos y no se mezclan.** El publicado en el
#: capitulo 5 corre sobre la geometria TV2, cable de y = 2 a 20. Los tres de
#: direccion corren con el cable corrido a y = 5 a 23, porque inclinar en
#: `+y` corre cada luminaria 3.78 m rio arriba y con el cable arrancando en
#: 2.0 la primera caeria fuera de la sala. Por eso el diagrama recibe el
#: tramo y no lo supone.
BARRIDOS = (
    ("Published sweep, towards the cameras", None, 2.0, 20.0),
    ("Direction: away from the cameras", "TV2HAZLEJOS", 5.0, 23.0),
    ("Direction: towards the cameras", "TV2HAZCAM", 5.0, 23.0),
    ("Direction: sideways, across the cord", "TV2HAZLADO", 5.0, 23.0),
)


def par_inclinacion(grados: float, carpeta: str,
                    variante: Optional[str] = None) -> Par:
    """El par de un angulo. ``variante`` nombra el barrido de direccion.

    Sin ``variante`` es el barrido publicado, cuyas copias chicas se llaman
    por el angulo a secas. Los tres de direccion comparten los mismos
    angulos, asi que **tienen que llevar la variante en el nombre** o se
    pisan entre ellos y la pestana enseña el cuadro de otro barrido sin
    decirlo.
    """
    crudo = par_crudo(carpeta)
    if crudo:
        return crudo
    base = os.path.join(ROOT, "SIMULATION", "experimentos",
                        "estudio_luminarias_reales", "vistas")
    nombre = (f"tilt{grados:05.1f}" if not variante
              else f"{variante}_tilt{grados:05.1f}")
    return Par(_si_esta(os.path.join(base, f"{nombre}_left.jpg")),
               _si_esta(os.path.join(base, f"{nombre}_right.jpg")), True)


def par_estudio(variante: str, carpeta: str) -> Par:
    crudo = par_crudo(carpeta)
    if crudo:
        return crudo
    base = os.path.join(ROOT, "SIMULATION", "experimentos",
                        "estudio_luminarias_reales", "vistas")
    return Par(_si_esta(os.path.join(base, f"{variante}_left.jpg")),
               _si_esta(os.path.join(base, f"{variante}_right.jpg")), True)


def cargar(ruta: str, realzar: bool, ancho_max: int = 1400) -> Optional[QPixmap]:
    """Lee, realza con gamma y RECIEN DESPUES encoge. Ese orden importa."""
    import cv2
    img = cv2.imread(ruta, cv2.IMREAD_COLOR)
    if img is None:
        return None
    if realzar:
        tabla = np.clip(((np.arange(256) / 255.0) ** GAMMA) * 255.0,
                        0, 255).astype(np.uint8)
        img = cv2.LUT(img, tabla)
    if img.shape[1] > ancho_max:
        alto = int(round(img.shape[0] * ancho_max / img.shape[1]))
        img = cv2.resize(img, (ancho_max, alto), interpolation=cv2.INTER_AREA)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w, _ = img.shape
    qim = QImage(img.data, w, h, 3 * w, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(qim)


# ───────────────────────────────────────────────────────────── color escalas

def _mezcla(c1, c2, t):
    return QColor(int(c1[0] + (c2[0] - c1[0]) * t),
                  int(c1[1] + (c2[1] - c1[1]) * t),
                  int(c1[2] + (c2[2] - c1[2]) * t))


def color_metrica(valor: float, lo: float, hi: float, invertir: bool) -> QColor:
    """Azul frio para lo malo, ambar para lo bueno. Invertido si procede.

    Dos escalas y no una sola de arcoiris: el ojo ordena bien claro contra
    oscuro y mal rojo contra verde, y ademas una parte de los operadores no
    distingue esos dos.
    """
    if hi <= lo:
        t = 0.5
    else:
        t = (valor - lo) / (hi - lo)
    t = max(0.0, min(1.0, t))
    if invertir:
        t = 1.0 - t
    return _mezcla((30, 58, 95), (251, 191, 36), t)


# ───────────────────────────────────────────────────────── el diagrama 3D

class VistaOrbital(QWidget):
    """La escena en 3D: cable, par estereo, ejes y la esfera de direcciones.

    Proyeccion en perspectiva debil, que es lo que hace un visor de CAD: con
    la camara lejos y el foco largo las paralelas siguen pareciendo
    paralelas y la figura no se deforma al girarla, que es justamente lo que
    marea en una perspectiva corta.
    """

    seleccionada = pyqtSignal(float, float)
    #: Se emite en cuanto el usuario gira a mano, para que el boton de la
    #: vista con nombre deje de decir que seguimos en ella.
    vista_libre = pyqtSignal()

    #: Las vistas con nombre, ``(yaw, pitch)`` en grados.
    #:
    #: Las cuatro estan elegidas con dos reglas, y las dos se escogieron
    #: despues de mirar las alternativas dibujadas. El cable se aleja hacia
    #: la **derecha** de la pantalla en las tres vistas donde se ve de
    #: lado, porque leerlo al reves obliga a invertir mentalmente cada
    #: medida que habla de "el extremo lejano". Y el ojo esta **encima** de
    #: la escena salvo cuando mira de frente: con ``pitch`` positivo el ojo
    #: queda debajo del cable y la planta sale vista desde el suelo, que es
    #: correcto y nadie lo espera.
    #:
    #: ``yaw`` 90 con ``pitch`` 0 es exactamente el encuadre de las
    #: camaras: la derecha de la pantalla es +X y arriba es +Z, los mismos
    #: dos ejes del render.
    VISTAS = {
        "3/4": (122.0, -24.0),
        "From the cameras": (90.0, 0.0),
        "Top": (90.0, -86.0),
        "Side": (180.0, 0.0),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 340)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self.setCursor(Qt.OpenHandCursor)

        self.direcciones: List[Direccion] = []
        self.metrica = "contraste"
        self.sel: Optional[Tuple[float, float]] = None
        self._hover: Optional[Tuple[float, float]] = None

        self.yaw, self.pitch = self.VISTAS["3/4"]
        self.zoom = 1.0
        self._arrastrando = False
        self._movido = False
        self._p0 = QPoint()
        self._proyectados: List[Tuple[float, float, float, Direccion]] = []

        largo = ESCENA["cord_y1"] - ESCENA["cord_y0"]
        self._centro = (0.0, largo / 2.0, 0.0)
        self._radio = largo * 0.62
        self._cable = puntos_del_cable()

    # ── datos ────────────────────────────────────────────────────────────

    def set_datos(self, direcciones, metrica, seleccion):
        self.direcciones = direcciones
        self.metrica = metrica
        self.sel = seleccion
        self.update()

    def vista(self, nombre):
        if nombre in self.VISTAS:
            self.yaw, self.pitch = self.VISTAS[nombre]
            self.zoom = 1.0
            self.update()

    # ── proyeccion ───────────────────────────────────────────────────────

    def _camara(self):
        y = math.radians(self.yaw)
        p = math.radians(max(-PITCH_LIMITE, min(PITCH_LIMITE, self.pitch)))
        f = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))
        rx, ry = f[1], -f[0]
        n = math.hypot(rx, ry) or 1.0
        r = (rx / n, ry / n, 0.0)
        u = (r[1] * f[2] - r[2] * f[1],
             r[2] * f[0] - r[0] * f[2],
             r[0] * f[1] - r[1] * f[0])
        dist = self._radio * 3.4
        ojo = tuple(self._centro[i] - f[i] * dist for i in range(3))
        foco = 1.25 * min(self.width(), self.height()) * self.zoom
        return f, r, u, ojo, foco

    def _proyectar(self, p, cam):
        f, r, u, ojo, foco = cam
        if ESPEJO_X:
            p = (-p[0], p[1], p[2])
        v = (p[0] - ojo[0], p[1] - ojo[1], p[2] - ojo[2])
        dz = v[0] * f[0] + v[1] * f[1] + v[2] * f[2]
        if dz < 0.2:
            return None
        k = foco / dz
        return (self.width() / 2.0 + k * (v[0] * r[0] + v[1] * r[1] + v[2] * r[2]),
                self.height() / 2.0 - k * (v[0] * u[0] + v[1] * u[1] + v[2] * u[2]),
                dz)

    def _linea(self, pintor, a, b, cam):
        pa, pb = self._proyectar(a, cam), self._proyectar(b, cam)
        if pa and pb:
            pintor.drawLine(int(pa[0]), int(pa[1]), int(pb[0]), int(pb[1]))

    # ── dibujo ───────────────────────────────────────────────────────────

    def paintEvent(self, _ev):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing, True)
        pintor.fillRect(self.rect(), QColor("#0B1120"))
        cam = self._camara()

        self._esfera(pintor, cam)
        self._ejes(pintor, cam)
        self._cordon(pintor, cam)
        self._camaras(pintor, cam)
        self._marcadores(pintor, cam)
        self._rayo(pintor, cam)
        self._gizmo(pintor, cam)
        self._pie(pintor)
        pintor.end()

    def _esfera(self, pintor, cam):
        """Paralelos y meridianos. Los de atras, mas tenues."""
        f, _, _, ojo, _ = cam
        cx, cy, cz = self._centro
        dc = sum((self._centro[i] - ojo[i]) * f[i] for i in range(3))

        def pto(az, inc):
            d = direccion_del_sol(az, inc)
            return (cx - self._radio * d[0], cy - self._radio * d[1],
                    cz - self._radio * d[2])

        def traza(puntos):
            for a, b in zip(puntos, puntos[1:]):
                pa, pb = self._proyectar(a, cam), self._proyectar(b, cam)
                if not (pa and pb):
                    continue
                atras = (pa[2] + pb[2]) / 2.0 > dc
                pintor.setPen(QPen(QColor(51, 65, 85, 70 if atras else 150),
                                   1.0))
                pintor.drawLine(int(pa[0]), int(pa[1]), int(pb[0]), int(pb[1]))

        for inc in (-60.0, -30.0, 0.0, 30.0, 60.0):
            traza([pto(a, inc) for a in range(0, 361, 6)])
        for az in (0.0, 45.0, 90.0, 135.0):
            traza([pto(az, t) for t in range(-90, 91, 4)]
                  + [pto(az + 180.0, t) for t in range(90, -91, -4)])

    #: Los tres ejes del mundo, con lo que significan **en la imagen**. Es la
    #: unica traduccion que hace falta para leer un render: +Z sale arriba,
    #: +X a la derecha, +Y se aleja por el cable.
    #: El rotulo de X dice "de la foto" porque con ``ESPEJO_X`` la flecha
    #: se dibuja hacia el otro lado: lo que no cambia es que +X es la
    #: derecha del cuadro que graba la camara.
    EJES = (((1.0, 0.0, 0.0), "+X image right", "#F87171"),
            ((0.0, 1.0, 0.0), "+Y along cord", "#4ADE80"),
            ((0.0, 0.0, 1.0), "+Z up", "#60A5FA"))

    def _ejes(self, pintor, cam):
        """Una triada corta en el origen, sin rotulos.

        Los rotulos van en el gizmo de la esquina y no aqui. Estuvieron
        aqui primero y se pisaban entre ellos y con las camaras, que estan
        en el mismo punto: tres textos de 20 caracteres saliendo del mismo
        pixel no se leen en ninguna orientacion de la vista.
        """
        largo = self._radio * 0.22
        o = self._proyectar((0, 0, 0), cam)
        if not o:
            return
        for u, _rotulo, color in self.EJES:
            q = self._proyectar(tuple(c * largo for c in u), cam)
            if not q:
                continue
            pintor.setPen(QPen(QColor(color), 1.5))
            pintor.drawLine(int(o[0]), int(o[1]), int(q[0]), int(q[1]))

    def _gizmo(self, pintor, cam):
        """La brujula del visor, en la esquina y a tamano fijo.

        Gira con la vista pero no se aleja ni se encoge con el zoom, que es
        lo que hace util a la de un CAD: siempre esta, siempre se lee, y
        contesta de un vistazo la pregunta por la que esta pagina existe,
        cual lado de la imagen es arriba.
        """
        f, r, u, _ojo, _foco = cam
        cx, cy, largo = self.width() - 44, self.height() - 46, 17.0
        fuente = QFont()
        fuente.setPointSize(7)
        pintor.setFont(fuente)
        pintor.setPen(QPen(QColor(51, 65, 85, 140), 1.0))
        pintor.setBrush(QBrush(QColor(11, 17, 32, 225)))
        pintor.drawEllipse(QRectF(cx - 28, cy - 28, 56, 56))
        pintor.setBrush(Qt.NoBrush)
        for v, rotulo, color in self.EJES:
            if ESPEJO_X:
                v = (-v[0], v[1], v[2])
            sx = largo * (v[0] * r[0] + v[1] * r[1] + v[2] * r[2])
            sy = -largo * (v[0] * u[0] + v[1] * u[1] + v[2] * u[2])
            delante = (v[0] * f[0] + v[1] * f[1] + v[2] * f[2]) < 0.0
            c = QColor(color)
            c.setAlpha(255 if delante else 110)
            pintor.setPen(QPen(c, 1.6))
            pintor.drawLine(int(cx), int(cy), int(cx + sx), int(cy + sy))
            tx = min(max(2, int(cx + sx * 2.0) - 8 * len(rotulo) // 2),
                     self.width() - 7 * len(rotulo) - 3)
            ty = min(self.height() - 26, int(cy + sy * 2.0) + 3)
            pintor.drawText(tx, ty, rotulo)

    def _cordon(self, pintor, cam):
        """El cable con la forma que tiene en el render, no una recta."""
        camino = QPainterPath()
        primero = True
        for p in self._cable:
            q = self._proyectar(p, cam)
            if not q:
                continue
            if primero:
                camino.moveTo(q[0], q[1])
                primero = False
            else:
                camino.lineTo(q[0], q[1])
        pintor.setPen(QPen(QColor("#E2E8F0"), 2.2))
        pintor.drawPath(camino)
        lejos = self._proyectar(self._cable[-1], cam)
        if lejos:
            fuente = QFont()
            fuente.setPointSize(7)
            pintor.setFont(fuente)
            pintor.setPen(QPen(QColor(TEXT_SECONDARY)))
            largo = ESCENA["cord_y1"] - ESCENA["cord_y0"]
            texto = f"far end, {largo:.1f} m"
            x = min(int(lejos[0]) + 5, self.width() - 7 * len(texto) - 4)
            pintor.drawText(x, int(lejos[1]), texto)

    def _camaras(self, pintor, cam):
        """El par estereo, con la base exagerada para que se vea.

        La base real son 100 mm sobre un cable de 24.5 m: a escala es medio
        pixel. Se dibuja 60 veces mas grande y el rotulo lo dice, porque la
        pregunta que la figura tiene que contestar es cual camara esta a
        que lado, no cuanto miden.

        Las dos cajas se dibujan como cuadrados **en pantalla**, alrededor
        del punto proyectado y con el lado escalado por la distancia. Armar
        el cuadrado en el mundo con los ejes x-z lo dejaba de canto en la
        planta, como una raya con la letra encima; armarlo con los vectores
        de pantalla lo arreglaba hasta que ``ESPEJO_X`` reflejo cada vertice
        por separado y los convirtio en rombos. En pantalla no le pasa
        ninguna de las dos cosas.
        """
        f, r, u = cam[0], cam[1], cam[2]
        escala = 60.0
        media = (ESCENA["baseline_mm"] / 1000.0) / 2.0 * escala
        cuerpo = 1.30

        # La base estereo corre a lo largo de X, asi que lo que separa a las
        # dos camaras en pantalla es ``r[0]``, que vale exactamente
        # ``sin(yaw)``. Por debajo de SEPARACION_MINIMA las dos cajas caen a
        # pocos pixeles una de otra y cual sale a la izquierda ya no lo
        # decide la geometria estereo sino la perspectiva, porque la mas
        # cercana al ojo se proyecta un poco mas afuera. Dibujar una L y una
        # R ahi es afirmar un orden que no existe, y es lo que hace pensar
        # que las etiquetas estan cambiadas. Cuando no se puede afirmar, se
        # dibuja una sola caja.
        #
        # El criterio anterior miraba ``f[0]``, que mezcla la inclinacion:
        # con la vista bajada 35 grados y el cable casi de perfil no
        # saltaba, y ahi es justamente donde el orden no significa nada.
        if abs(r[0]) < SEPARACION_MINIMA:
            caras = ((0.0, "L+R"),)
        else:
            caras = ((-1.0, "L"), (+1.0, "R"))
        for signo, nombre in caras:
            centro = (signo * media, -cuerpo, 0.0)
            c = self._proyectar(centro, cam)
            if not c:
                continue
            lado = max(9.0, cam[4] * cuerpo / c[2])
            pintor.setPen(QPen(QColor(ACCENT_CYAN), 1.4))
            pintor.setBrush(QBrush(QColor(34, 211, 238, 55)))
            pintor.drawRect(QRectF(c[0] - lado / 2, c[1] - lado / 2,
                                   lado, lado))
            pintor.setBrush(Qt.NoBrush)
            fuente = QFont()
            fuente.setPointSize(7)
            fuente.setBold(True)
            pintor.setFont(fuente)
            pintor.setPen(QPen(QColor(ACCENT_CYAN)))
            pintor.drawText(int(c[0]) - 4 * len(nombre), int(c[1]) + 3,
                            nombre)

        # El cuadro de la imagen, un metro delante del par. Es la pieza que
        # ata el diagrama al render: lo que cae dentro de este rectangulo
        # es lo que sale en la foto, y su borde de arriba es el de arriba.
        d = 6.0
        ancho = d * (6.287 / 2.0) / ESCENA["focal_mm"]
        alto = d * (4.712 / 2.0) / ESCENA["focal_mm"]
        marco = [(-ancho, d, -alto), (ancho, d, -alto),
                 (ancho, d, alto), (-ancho, d, alto)]
        poli = QPolygonF()
        for v in marco:
            q = self._proyectar(v, cam)
            if not q:
                return
            poli.append(QPoint(int(q[0]), int(q[1])))
        pintor.setPen(QPen(QColor(100, 116, 139, 190), 1.0, Qt.DashLine))
        pintor.drawPolygon(poli)
        arriba = self._proyectar((0, d, alto), cam)
        if arriba:
            fuente = QFont()
            fuente.setPointSize(7)
            pintor.setFont(fuente)
            pintor.setPen(QPen(QColor(TEXT_DIM)))
            pintor.drawText(int(arriba[0]) - 46, int(arriba[1]) - 4,
                            "top of frame")

    def _marcadores(self, pintor, cam):
        """Las direcciones medidas. De atras hacia adelante."""
        if not self.direcciones:
            return
        vals = [self._valor(d) for d in self.direcciones]
        lo, hi = min(vals), max(vals)
        invertir = self.metrica == "ciego_pct"
        cx, cy, cz = self._centro

        self._proyectados = []
        for d in self.direcciones:
            u = direccion_del_sol(d.azimut, d.inclinacion)
            p = (cx - self._radio * u[0], cy - self._radio * u[1],
                 cz - self._radio * u[2])
            q = self._proyectar(p, cam)
            if q:
                self._proyectados.append((q[0], q[1], q[2], d))
        self._proyectados.sort(key=lambda t: -t[2])

        for sx, sy, _dz, d in self._proyectados:
            es_sel = self.sel == d.clave
            es_hover = self._hover == d.clave
            r = 7.0 if es_sel else (5.5 if es_hover else 4.0)
            pintor.setBrush(QBrush(color_metrica(
                self._valor(d), lo, hi, invertir)))
            pintor.setPen(QPen(QColor("#F8FAFC" if es_sel else "#0B1120"),
                               2.0 if es_sel else 1.0))
            pintor.drawEllipse(QRectF(sx - r, sy - r, 2 * r, 2 * r))

    def _rayo(self, pintor, cam):
        """La flecha del sol elegido hasta el centro del cable."""
        if not self.sel:
            return
        u = direccion_del_sol(*self.sel)
        cx, cy, cz = self._centro
        origen = (cx - self._radio * 1.18 * u[0],
                  cy - self._radio * 1.18 * u[1],
                  cz - self._radio * 1.18 * u[2])
        a = self._proyectar(origen, cam)
        b = self._proyectar(self._centro, cam)
        if not (a and b):
            return
        pintor.setPen(QPen(QColor(245, 158, 11, 210), 1.6, Qt.DashLine))
        pintor.drawLine(int(a[0]), int(a[1]), int(b[0]), int(b[1]))
        pintor.setPen(QPen(QColor(ACCENT_AMBER), 1.4))
        pintor.setBrush(QBrush(QColor(251, 191, 36)))
        pintor.drawEllipse(QRectF(a[0] - 7, a[1] - 7, 14, 14))
        pintor.setBrush(Qt.NoBrush)
        fuente = QFont()
        fuente.setPointSize(7)
        fuente.setBold(True)
        pintor.setFont(fuente)
        pintor.setPen(QPen(QColor(ACCENT_AMBER)))
        if a[0] > self.width() - 34:
            pintor.drawText(int(a[0]) - 32, int(a[1]) + 3, "sun")
        else:
            pintor.drawText(int(a[0]) + 10, int(a[1]) + 3, "sun")

    def _pie(self, pintor):
        fuente = QFont()
        fuente.setPointSize(7)
        pintor.setFont(fuente)
        pintor.setPen(QPen(QColor(TEXT_DIM)))
        pintor.drawText(
            8, self.height() - 20,
            "Drag to turn THE VIEW. Pick the sun by clicking a marker or a "
            "cell of the grid below.")
        espejo = "X axis MIRRORED. " if ESPEJO_X else ""
        detras = math.sin(math.radians(self.yaw)) < 0.0
        pintor.drawText(
            8, self.height() - 8,
            espejo + ("Looking at the pair FROM BEHIND: L and R come out on "
                      "the other side." if detras else
                      "Looking at the pair from the front."))

    def _valor(self, d: Direccion) -> float:
        return getattr(d, self.metrica)

    # ── interaccion ──────────────────────────────────────────────────────

    def _cercano(self, pos) -> Optional[Direccion]:
        mejor, mejor_d2 = None, 15.0 ** 2
        for sx, sy, _dz, d in reversed(self._proyectados):
            d2 = (sx - pos.x()) ** 2 + (sy - pos.y()) ** 2
            if d2 < mejor_d2:
                mejor, mejor_d2 = d, d2
        return mejor

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._arrastrando = True
            self._movido = False
            self._p0 = ev.pos()

    def mouseMoveEvent(self, ev):
        if not self._arrastrando:
            prev = self._hover
            cerca = self._cercano(ev.pos())
            self._hover = cerca.clave if cerca else None
            if cerca:
                self.setToolTip(
                    f"azimuth {cerca.azimut:.1f}, inclination "
                    f"{cerca.inclinacion:+.1f}\ncontrast {cerca.contraste:.1f}"
                    f"   blind {cerca.ciego_pct:.1f} %")
            else:
                self.setToolTip("")
            if prev != self._hover:
                self.update()
            return
        if not self._movido:
            if (abs(ev.x() - self._p0.x()) + abs(ev.y() - self._p0.y())
                    < UMBRAL_ARRASTRE):
                return
            self._movido = True
            self.setCursor(Qt.ClosedHandCursor)
            self.vista_libre.emit()
        self.yaw = (self.yaw + (ev.x() - self._p0.x()) * 0.45) % 360.0
        self.pitch = max(-PITCH_LIMITE,
                         min(PITCH_LIMITE,
                             self.pitch + (ev.y() - self._p0.y()) * 0.35))
        self._p0 = ev.pos()
        self.update()

    def mouseReleaseEvent(self, ev):
        if ev.button() != Qt.LeftButton:
            return
        self.setCursor(Qt.OpenHandCursor)
        if self._arrastrando and not self._movido:
            cerca = self._cercano(ev.pos())
            if cerca:
                self.seleccionada.emit(cerca.azimut, cerca.inclinacion)
        self._arrastrando = False
        self._movido = False

    def wheelEvent(self, ev):
        self.zoom *= 1.0015 ** ev.angleDelta().y()
        self.zoom = max(0.45, min(3.0, self.zoom))
        self.update()


# ───────────────────────────────────────────────────────────── la rejilla

class RejillaEsfera(QWidget):
    """Azimut por inclinacion, como mapa de calor y como selector.

    El diagrama sirve para entender donde esta el sol; para elegir una
    direccion exacta sirve mal, porque un punto de 4 px sobre una esfera que
    gira no es un boton. Esta rejilla es el boton: cada celda es una
    direccion, el color es la misma metrica y las flechas del teclado se
    mueven por ella.
    """

    seleccionada = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(150)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.direcciones: List[Direccion] = []
        self.metrica = "contraste"
        self.sel: Optional[Tuple[float, float]] = None
        self._azimutes: List[float] = []
        self._inclinaciones: List[float] = []
        self._mapa: Dict[Tuple[float, float], Direccion] = {}

    def set_datos(self, direcciones, metrica, seleccion):
        self.direcciones = direcciones
        self.metrica = metrica
        self.sel = seleccion
        self._azimutes = sorted({d.azimut for d in direcciones})
        self._inclinaciones = sorted({d.inclinacion for d in direcciones},
                                     reverse=True)
        self._mapa = {d.clave: d for d in direcciones}
        self.update()

    def _celdas(self):
        if not self._azimutes or not self._inclinaciones:
            return None
        izq, arriba, abajo = 46, 16, 20
        w = (self.width() - izq - 8) / len(self._azimutes)
        h = (self.height() - arriba - abajo) / len(self._inclinaciones)
        return izq, arriba, w, h

    def paintEvent(self, _ev):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing, False)
        pintor.fillRect(self.rect(), QColor(BG_PANEL))
        geo = self._celdas()
        if not geo:
            return
        izq, arriba, w, h = geo
        vals = [getattr(d, self.metrica) for d in self.direcciones]
        lo, hi = min(vals), max(vals)
        invertir = self.metrica == "ciego_pct"
        fuente = QFont()
        fuente.setPointSize(7)
        pintor.setFont(fuente)

        for fila, inc in enumerate(self._inclinaciones):
            y = arriba + fila * h
            pintor.setPen(QPen(QColor(TEXT_SECONDARY)))
            pintor.drawText(2, int(y + h / 2 + 3), f"{inc:+.0f}")
            for col, az in enumerate(self._azimutes):
                d = self._mapa.get((az, inc))
                x = izq + col * w
                celda = QRectF(x, y, w - 1, h - 1)
                if d is None:
                    pintor.fillRect(celda, QColor(15, 23, 42))
                    continue
                pintor.fillRect(celda, color_metrica(
                    getattr(d, self.metrica), lo, hi, invertir))
                if self.sel == d.clave:
                    pintor.setPen(QPen(QColor("#F8FAFC"), 2.0))
                    pintor.drawRect(celda)

        pintor.setPen(QPen(QColor(TEXT_SECONDARY)))
        for col, az in enumerate(self._azimutes):
            if az % 45.0 == 0.0:
                pintor.drawText(int(izq + col * w), self.height() - 6,
                                f"{az:.0f}")
        pintor.setPen(QPen(QColor(TEXT_DIM)))
        pintor.drawText(2, 10, "inclination / azimuth, degrees")
        pintor.end()

    def mousePressEvent(self, ev):
        geo = self._celdas()
        if not geo:
            return
        izq, arriba, w, h = geo
        col = int((ev.x() - izq) // w)
        fila = int((ev.y() - arriba) // h)
        if 0 <= col < len(self._azimutes) and 0 <= fila < len(self._inclinaciones):
            clave = (self._azimutes[col], self._inclinaciones[fila])
            if clave in self._mapa:
                self.setFocus()
                self.seleccionada.emit(*clave)

    def keyPressEvent(self, ev):
        if not self.sel or not self._azimutes:
            return super().keyPressEvent(ev)
        az, inc = self.sel
        try:
            col = self._azimutes.index(az)
            fila = self._inclinaciones.index(inc)
        except ValueError:
            return super().keyPressEvent(ev)
        if ev.key() == Qt.Key_Left:
            col = (col - 1) % len(self._azimutes)
        elif ev.key() == Qt.Key_Right:
            col = (col + 1) % len(self._azimutes)
        elif ev.key() == Qt.Key_Up:
            fila = max(0, fila - 1)
        elif ev.key() == Qt.Key_Down:
            fila = min(len(self._inclinaciones) - 1, fila + 1)
        else:
            return super().keyPressEvent(ev)
        clave = (self._azimutes[col], self._inclinaciones[fila])
        if clave in self._mapa:
            self.seleccionada.emit(*clave)


class Leyenda(QWidget):
    """La barra de color con sus dos extremos rotulados.

    Sin ella el mapa de calor es decorativo: un ambar mas claro que otro no
    dice nada hasta que se sabe entre que dos numeros va la escala, y esos
    dos numeros cambian con la metrica elegida.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(26)
        self._lo, self._hi, self._unidad = 0.0, 1.0, ""
        self._invertir = False

    def set_rango(self, lo, hi, unidad, invertir):
        self._lo, self._hi, self._unidad = lo, hi, unidad
        self._invertir = invertir
        self.update()

    def paintEvent(self, _ev):
        pintor = QPainter(self)
        barra = QRectF(0, 0, self.width(), 10)
        for i in range(int(barra.width())):
            t = i / max(1.0, barra.width() - 1)
            pintor.setPen(QPen(color_metrica(
                self._lo + t * (self._hi - self._lo),
                self._lo, self._hi, self._invertir), 1))
            pintor.drawLine(i, 0, i, 9)
        fuente = QFont()
        fuente.setPointSize(7)
        pintor.setFont(fuente)
        pintor.setPen(QPen(QColor(TEXT_SECONDARY)))
        pintor.drawText(0, 23, f"{self._lo:.1f} {self._unidad}")
        texto = f"{self._hi:.1f} {self._unidad}"
        pintor.drawText(self.width() - 7 * len(texto) - 2, 23, texto)
        pintor.end()


# ──────────────────────────────────────────────────────── panel de imagen

class PanelRender(QWidget):
    """Una o dos imagenes, escaladas a la caja, con su pie.

    Dos y no una cuando el render tiene las dos camaras: la izquierda y la
    derecha lado a lado son la unica forma de ver que la base estereo cruza
    el cable en vez de correr a lo largo de el. **La mayoria de las
    direcciones de la esfera se renderizaron solo con la izquierda**, para
    que el barrido de 82 cupiera en una noche, asi que el panel dice cual
    es el caso en vez de dejar un hueco.
    """

    #: Que camara es cada panel. **El panel de la izquierda es SIEMPRE
    #: ``left.jpg``**, que es Cam_L, la que esta en x = -50 mm. No depende de
    #: como este girado el diagrama, y hace falta decirlo porque el diagrama
    #: se puede girar hasta poner la R a la izquierda.
    ROTULOS = ("Left   ·   Cam_L, x = -50 mm",
               "Right   ·   Cam_R, x = +50 mm")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_DEEP};")
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        fila = QHBoxLayout()
        fila.setSpacing(6)
        self.lbl_izq = QLabel()
        self.lbl_der = QLabel()
        self.cab_izq = QLabel(self.ROTULOS[0])
        self.cab_der = QLabel(self.ROTULOS[1])
        self.col_izq = QWidget()
        self.col_der = QWidget()
        for col, cab, lbl in ((self.col_izq, self.cab_izq, self.lbl_izq),
                              (self.col_der, self.cab_der, self.lbl_der)):
            cab.setAlignment(Qt.AlignCenter)
            cab.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 11px; font-weight: bold;"
                f"letter-spacing: 0.4px; background-color: {BG_PANEL};"
                f"border: 1px solid {BORDER_SUBTLE}; padding: 3px;")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(f"background-color: #000; border: 1px solid "
                              f"{BORDER_SUBTLE};")
            # Sin esto el QLabel pide del layout el tamano de su pixmap, el
            # primero en recibir imagen se queda con el ancho y el otro sale
            # como una tira. El pixmap no debe mandar en el reparto.
            lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
            lbl.setMinimumSize(1, 1)
            # **El que manda el reescalado es la etiqueta, no el panel.**
            # Con `Ignored` en las dos direcciones la etiqueta mide 1 px
            # hasta que el layout la coloca, y eso pasa cuando su pestana
            # se muestra por primera vez, despues del `resizeEvent` del
            # panel. Escuchando solo al panel, las pestanas que no son la
            # primera se quedaban con un pixmap de 1x1 escalado a pantalla
            # completa, o sea un rectangulo negro, hasta que alguien
            # redimensionaba la ventana. Medido el 27 de noviembre de 2026
            # en las tres pestanas de Simulation: la primera bien, las
            # otras dos en 1x1.
            lbl.installEventFilter(self)
            cv = QVBoxLayout(col)
            cv.setContentsMargins(0, 0, 0, 0)
            cv.setSpacing(3)
            cv.addWidget(cab)
            cv.addWidget(lbl, 1)
            fila.addWidget(col, 1)
        v.addLayout(fila, 1)
        self.pie = QLabel()
        self.pie.setWordWrap(True)
        self.pie.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 11px; background: transparent;")
        v.addWidget(self.pie)
        self._pix = (None, None)
        self._cache: Dict[tuple, QPixmap] = {}
        self._reescalando = False

    def eventFilter(self, obj, ev):
        """Reescala cuando la etiqueta cambia de tamano o se muestra.

        El guardia de reentrada no es decorativo: poner un pixmap puede
        volver a disparar un Resize de la propia etiqueta, y sin el las
        dos llamadas se persiguen.
        """
        if (obj in (self.lbl_izq, self.lbl_der)
                and ev.type() in (ev.Resize, ev.Show)
                and not self._reescalando):
            self._reescalando = True
            try:
                self._reescalar()
            finally:
                self._reescalando = False
        return super().eventFilter(obj, ev)

    def _leer(self, ruta, realzar):
        clave = (ruta, realzar)
        if clave not in self._cache:
            if len(self._cache) > 12:
                self._cache.clear()
            self._cache[clave] = cargar(ruta, realzar)
        return self._cache[clave]

    def mostrar(self, par: Par, pie_extra: str = ""):
        realzar = not par.ya_realzada
        self._pix = (self._leer(par.izquierda, realzar) if par.izquierda
                     else None,
                     self._leer(par.derecha, realzar) if par.derecha else None)
        fuente = ("versioned small copy" if par.ya_realzada
                  else "raw render from data/captures")
        if par.derecha:
            nota = f"Left and right camera, {fuente}, gamma 0.42."
        elif par.izquierda:
            nota = (f"Left camera only: this case was rendered with a single "
                    f"camera. {fuente.capitalize()}, gamma 0.42.")
        else:
            nota = ("No image for this case, neither the raw render nor the "
                    "small copy. Regenerate it with: python "
                    "tools/armar_vistas_simulacion.py")
        self.pie.setText(nota + ("  " + pie_extra if pie_extra else ""))
        self.col_der.setVisible(bool(par.derecha))
        self._reescalar()

    def _reescalar(self):
        for lbl, pix in ((self.lbl_izq, self._pix[0]),
                         (self.lbl_der, self._pix[1])):
            if pix is None:
                lbl.setText("no image")
                lbl.setStyleSheet(
                    f"background-color: #000; border: 1px solid "
                    f"{BORDER_SUBTLE}; color: {TEXT_DIM}; font-size: 11px;")
                lbl.setPixmap(QPixmap())
                continue
            lbl.setText("")
            lbl.setPixmap(pix.scaled(max(1, lbl.width() - 2),
                                     max(1, lbl.height() - 2),
                                     Qt.KeepAspectRatio,
                                     Qt.SmoothTransformation))

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._reescalar()


def _cifra(texto: str, decimales: int = 1) -> str:
    """El numero, o ``---`` si no lo hay.

    ``medidas_familia.csv`` trae un ``nan`` legitimo: en la vista de
    costado el cordon no tiene fondo oscuro detras, porque lo que hay
    detras es la pared del cuarto, asi que el contraste sobre fondo oscuro
    no esta definido. Imprimir ``nan`` hace pensar en un error de calculo.
    """
    try:
        v = float(texto)
    except (TypeError, ValueError):
        return "---"
    return "---" if v != v else f"{v:.{decimales}f}"


def _tarjeta(titulo: str) -> Tuple[QFrame, QLabel]:
    """Una cifra grande con su rotulo. Devuelve el marco y el QLabel del dato."""
    marco = QFrame()
    marco.setStyleSheet(
        f"QFrame {{ background-color: {BG_CARD}; border: 1px solid "
        f"{BORDER_SUBTLE}; border-radius: 6px; }}")
    v = QVBoxLayout(marco)
    v.setContentsMargins(10, 7, 10, 7)
    v.setSpacing(1)
    valor = QLabel("--")
    valor.setStyleSheet(
        f"color: {TEXT_PRIMARY}; font-size: 19px; font-weight: bold;"
        f"background: transparent; border: none;")
    rotulo = QLabel(titulo)
    rotulo.setStyleSheet(
        f"color: {TEXT_DIM}; font-size: 10px; letter-spacing: 0.5px;"
        f"background: transparent; border: none;")
    v.addWidget(valor)
    v.addWidget(rotulo)
    return marco, valor


# ───────────────────────────────────────────────────── pestana de la esfera

class PaginaEsfera(QWidget):
    """Las 82 direcciones del sol: el diagrama, la rejilla y el render."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_DEEP};")
        self.experimento = ESFERAS[0][1]
        self.direcciones = leer_esfera(self.experimento)
        self.metrica = "contraste"
        self.sel: Optional[Tuple[float, float]] = None

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(12, 12, 12, 12)
        raiz.setSpacing(12)

        izquierda = QWidget()
        izquierda.setMaximumWidth(430)
        col = QVBoxLayout(izquierda)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(8)

        self.vista = VistaOrbital()
        self.vista.seleccionada.connect(self.seleccionar)
        self.vista.vista_libre.connect(self._vista_libre)
        col.addWidget(self.vista, 3)

        botones = QHBoxLayout()
        botones.setSpacing(4)
        self._grupo = QButtonGroup(self)
        for i, nombre in enumerate(VistaOrbital.VISTAS):
            b = QPushButton(nombre)
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.setStyleSheet(self._qss_boton())
            b.clicked.connect(lambda _c, n=nombre: self.vista.vista(n))
            self._grupo.addButton(b)
            botones.addWidget(b)
        col.addLayout(botones)

        # El selector de camara va ANTES del de metrica porque cambia el
        # experimento entero y no como se colorea uno: las dos esferas son
        # la misma escena con otra camara, asi que lo primero que hay que
        # saber al leer una cifra es de cual de las dos es.
        cam_fila = QHBoxLayout()
        lbl_cam = QLabel("Camera")
        lbl_cam.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.combo_camara = QComboBox()
        for rotulo, carpeta in ESFERAS:
            self.combo_camara.addItem(rotulo, carpeta)
        self.combo_camara.setStyleSheet(self._qss_combo())
        self.combo_camara.currentIndexChanged.connect(self._cambio_camara)
        cam_fila.addWidget(lbl_cam)
        cam_fila.addWidget(self.combo_camara, 1)
        col.addLayout(cam_fila)

        sel_fila = QHBoxLayout()
        lbl = QLabel("Colour by")
        lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.combo = QComboBox()
        self.combo.addItem("Cord contrast", "contraste")
        self.combo.addItem("Blind cord (%)", "ciego_pct")
        self.combo.addItem("Contrast beyond 18 m", "contraste_lejos")
        self.combo.setStyleSheet(self._qss_combo())
        self.combo.currentIndexChanged.connect(self._cambio_metrica)
        sel_fila.addWidget(lbl)
        sel_fila.addWidget(self.combo, 1)
        col.addLayout(sel_fila)

        self.leyenda = Leyenda()
        col.addWidget(self.leyenda)

        self.rejilla = RejillaEsfera()
        self.rejilla.seleccionada.connect(self.seleccionar)
        col.addWidget(self.rejilla, 2)

        self.nota = QLabel(
            "Each cell is one rendered sun direction: a column is an azimuth, "
            "a row is an inclination, and the colour is whichever figure is "
            "chosen above. The grid is complete: 16 azimuths by 7 "
            "inclinations, 112 directions, each with both cameras.\n\n"
            "Contrast is the cord's peak above its local background on a "
            "perpendicular cut, in 8-bit levels, averaged over the cord "
            "beyond 5 m only: the cord starts at the lens plane, and its "
            "first metres carry some 1400 levels against 60 at 20 m, so "
            "including them would measure distance and not light. Blind cord "
            "is counted over the whole cord instead, because there the "
            "question is what fraction cannot be segmented at all, and under "
            "5 levels there is nothing left to segment.\n\n"
            "The camera selector swaps the whole experiment, not the "
            "colouring: both spheres are the same scene, the same cord and "
            "the same 24 samples, with only the sensor and its lens "
            "changed, so the difference between them is the camera. The "
            "global shutter answer is measured and it is no at 6 mm: the "
            "cord is 0.58 px wide at 3 m against the IMX477's 1.72.\n\n"
            "Read from medidas.csv under SIMULATION/experimentos/, "
            "sol_esfera for the IMX477 and sol_esfera_imx296 for the global "
            "shutter. Nothing is recomputed here.")
        self.nota.setWordWrap(True)
        self.nota.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 10px; background: transparent;")
        col.addWidget(self.nota)
        raiz.addWidget(izquierda, 0)

        derecha = QWidget()
        dv = QVBoxLayout(derecha)
        dv.setContentsMargins(0, 0, 0, 0)
        dv.setSpacing(8)
        self.titulo = QLabel("Pick a direction")
        self.titulo.setStyleSheet(
            f"color: {ACCENT_CYAN}; font-size: 16px; font-weight: bold;")
        dv.addWidget(self.titulo)

        tarjetas = QHBoxLayout()
        tarjetas.setSpacing(8)
        self._valores = {}
        for clave, rotulo in (("contraste", "CONTRAST"),
                              ("ciego_pct", "BLIND CORD"),
                              ("contraste_lejos", "BEYOND 18 M"),
                              ("tramo", "BLIND STRETCH")):
            marco, valor = _tarjeta(rotulo)
            self._valores[clave] = valor
            tarjetas.addWidget(marco)
        dv.addLayout(tarjetas)

        self.panel = PanelRender()
        dv.addWidget(self.panel, 1)

        # La pregunta que esta pantalla provoca la primera vez que se mira, y
        # que no se contesta sola. Va escrita y no en un tooltip.
        self.aviso = QLabel(
            "Why the two frames do not look alike near the edges, and why "
            "that is not the sun: the cord starts AT the midpoint of the "
            "stereo baseline, and its first metre passes 11 cm from each "
            "lens, where a 1 mm cord is 50 px wide and saturates. At 11 cm, "
            "100 mm of baseline is half the parallax, so each camera sees "
            "that stretch somewhere else in the frame. From the centre "
            "outwards, which is the cord beyond 5 m, the two agree: 70.5 "
            "against 80.9 levels of mean in the central 600 px crop. "
            "Contrast is averaged from 5 m out, so no figure above uses that "
            "first metre.")
        self.aviso.setWordWrap(True)
        self.aviso.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 10px; background: transparent;"
            f"border-top: 1px solid {BORDER_SUBTLE}; padding-top: 5px;")
        dv.addWidget(self.aviso)
        raiz.addWidget(derecha, 1)

        if self.direcciones:
            inicial = min(self.direcciones,
                          key=lambda d: (abs(d.inclinacion), abs(d.azimut)))
            self.seleccionar(inicial.azimut, inicial.inclinacion)
        else:
            self.titulo.setText("No sphere measurements")
            self.nota.setText(
                "SIMULATION/experimentos/sol_esfera/medidas.csv is missing. "
                "Generate it with: python tools/medir_esfera.py --csv "
                "SIMULATION/experimentos/sol_esfera/medidas.csv")

    def _vista_libre(self):
        """Girar a mano apaga el boton de la vista con nombre.

        No es cosmetico. Un boton que sigue diciendo "3/4" sobre una vista
        que ya no lo es hace que la L y la R del diagrama parezcan
        intercambiadas respecto de los dos paneles, y eso manda a buscar un
        error en el nombre de los archivos que no existe.
        """
        if self._grupo.checkedButton() is None:
            return
        self._grupo.setExclusive(False)
        for b in self._grupo.buttons():
            b.setChecked(False)
        self._grupo.setExclusive(True)

    @staticmethod
    def _qss_boton():
        return (f"QPushButton {{ background-color: {BG_CARD};"
                f"color: {TEXT_SECONDARY}; border: 1px solid {BORDER_SUBTLE};"
                f"border-radius: 4px; padding: 4px 6px; font-size: 11px; }}"
                f"QPushButton:checked {{ border-color: {ACCENT_CYAN};"
                f"color: {ACCENT_CYAN}; }}")

    @staticmethod
    def _qss_combo():
        return (f"QComboBox {{ background-color: {BG_CARD};"
                f"color: {TEXT_PRIMARY}; border: 1px solid {BORDER_SUBTLE};"
                f"border-radius: 4px; padding: 4px 8px; font-size: 12px; }}")

    def _cambio_metrica(self, _i):
        self.metrica = self.combo.currentData()
        self._refrescar()

    def _cambio_camara(self, _i):
        """Cambia de esfera y conserva la direccion que estaba elegida.

        Las dos rejillas son la misma, 16 azimutes por 7 inclinaciones, asi
        que la direccion sobrevive al cambio y se puede comparar el mismo
        angulo en las dos camaras sin volver a buscarlo. Si la nueva esfera
        no tuviera esa direccion, se cae a la mas centrada.
        """
        self.experimento = self.combo_camara.currentData()
        self.direcciones = leer_esfera(self.experimento)
        if not self.direcciones:
            self.sel = None
            self._refrescar()
            self.titulo.setText("Not measured for this camera")
            self.panel.mostrar(Par(None, None, True))
            for v in self._valores.values():
                v.setText("---")
            return
        antes = self.sel
        if antes is None or not any(d.clave == antes
                                    for d in self.direcciones):
            antes = min(self.direcciones,
                        key=lambda d: (abs(d.inclinacion),
                                       abs(d.azimut))).clave
        self.seleccionar(*antes)

    def seleccionar(self, azimut: float, inclinacion: float):
        self.sel = (azimut, inclinacion)
        self._refrescar()
        d = next((x for x in self.direcciones if x.clave == self.sel), None)
        if d is None:
            return
        self.titulo.setText(
            f"Azimuth {d.azimut:.1f}, inclination {d.inclinacion:+.1f} degrees")
        self._valores["contraste"].setText(f"{d.contraste:.1f}")
        self._valores["ciego_pct"].setText(f"{d.ciego_pct:.1f} %")
        self._valores["contraste_lejos"].setText(f"{d.contraste_lejos:.1f}")
        if d.ciego_pct > 0.0:
            self._valores["tramo"].setText(
                f"{d.ciego_desde:.1f} to {d.ciego_hasta:.1f} m")
        else:
            self._valores["tramo"].setText("---")
        self.panel.mostrar(par_esfera(d, self.experimento),
                           f"Capture {d.carpeta}.")

    #: Como se rotula cada metrica en la leyenda, y si mas es peor.
    UNIDAD = {"contraste": ("levels", False),
              "ciego_pct": ("% blind", True),
              "contraste_lejos": ("levels", False)}

    def _refrescar(self):
        self.vista.set_datos(self.direcciones, self.metrica, self.sel)
        self.rejilla.set_datos(self.direcciones, self.metrica, self.sel)
        if self.direcciones:
            vals = [getattr(d, self.metrica) for d in self.direcciones]
            unidad, invertir = self.UNIDAD[self.metrica]
            self.leyenda.set_rango(min(vals), max(vals), unidad, invertir)


# ──────────────────────────────────────────────────── pestana del estudio

class PaginaEstudio(QWidget):
    """La familia de variantes del TV2, con su render y sus cifras."""

    #: Que cambia cada variante, en una linea. **Los codigos de la CSV no se
    #: muestran solos.** Son los nombres internos del generador y no dicen
    #: nada a quien no escribio el generador: con once botones diciendo
    #: TV2MADERA o TV2HAZLEJOS la lista no es una lista de montajes, es una
    #: lista de siglas. El codigo se sigue viendo, pero detras del nombre.
    #: La fuente de estos nombres es el capitulo 5 del informe, para que la
    #: pantalla y el entregable llamen igual a lo mismo.
    NOMBRES = {
        "TV2RECTO": "Beam straight down, molton floor",
        "TV2": "Beam tilted 40 deg towards the cameras",
        "TV2MADERA": "Bare wood floor, no molton",
        "TV2SEIS": "Six fixtures, 20 m tether",
        "TV2PANEL": "Twelve 1x1 m panels instead of the cones",
        "TV2TENSO": "Taut tether, no wave",
        "TV2COSTADO": "Side view, beam tilted 40 deg",
        "TV2COSTADO0": "Side view, beam straight down",
        "TV2296": "IMX296 global shutter with the 6 mm",
        "TV2HAZ0": "Aiming test: beam straight down",
        "TV2HAZCAM": "Aiming test: beam 40 deg towards the cameras",
        "TV2HAZLEJOS": "Aiming test: beam 40 deg away from the cameras",
    }

    COLUMNAS = (("variante", "Variant"), ("luminarias", "Fixtures"),
                ("kw", "kW"), ("contraste_fondo_oscuro", "Contrast"),
                ("fondo_medio", "Mean background"), ("piso", "Floor"),
                ("inclinacion_deg", "Inclination"), ("sensor", "Sensor"),
                ("focal_mm", "Focal mm"))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_DEEP};")
        self.filas = leer_familia()
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(12, 12, 12, 12)
        raiz.setSpacing(12)

        izq = QWidget()
        izq.setMaximumWidth(430)
        col = QVBoxLayout(izq)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(6)
        tit = QLabel("The rendered variants")
        tit.setStyleSheet(
            f"color: {ACCENT_CYAN}; font-size: 14px; font-weight: bold;")
        col.addWidget(tit)

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setStyleSheet(f"background-color: {BG_DEEP}; border: none;")
        interior = QWidget()
        lista = QVBoxLayout(interior)
        lista.setContentsMargins(0, 0, 0, 0)
        lista.setSpacing(4)
        self._botones = []
        for fila in self.filas:
            codigo = fila["variante"]
            b = QPushButton(
                f"{self.NOMBRES.get(codigo, codigo)}\n"
                f"{codigo}   ·   contrast "
                f"{_cifra(fila['contraste_fondo_oscuro'])}")
            b.setCheckable(True)
            b.setStyleSheet(PaginaEsfera._qss_boton())
            b.clicked.connect(lambda _c, f=fila: self.elegir(f))
            lista.addWidget(b)
            self._botones.append((b, fila))
        lista.addStretch()
        area.setWidget(interior)
        col.addWidget(area, 1)

        self.nota = QLabel(
            "Read from SIMULATION/experimentos/estudio_luminarias_reales/"
            "medidas_familia.csv, the same table as chapter 5 of the session "
            "report. Contrast against a dark background, in 8-bit levels.")
        self.nota.setWordWrap(True)
        self.nota.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 10px; background: transparent;")
        col.addWidget(self.nota)
        raiz.addWidget(izq, 0)

        der = QWidget()
        dv = QVBoxLayout(der)
        dv.setContentsMargins(0, 0, 0, 0)
        dv.setSpacing(8)
        self.titulo = QLabel("Pick a variant")
        self.titulo.setStyleSheet(
            f"color: {ACCENT_CYAN}; font-size: 16px; font-weight: bold;")
        dv.addWidget(self.titulo)
        self.detalle = QLabel()
        self.detalle.setWordWrap(True)
        self.detalle.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px;")
        dv.addWidget(self.detalle)
        self.panel = PanelRender()
        dv.addWidget(self.panel, 1)
        raiz.addWidget(der, 1)

        if self.filas:
            self._botones[0][0].setChecked(True)
            self.elegir(self.filas[0])
        else:
            self.titulo.setText("No studio measurements")

    def elegir(self, fila):
        for b, f in self._botones:
            b.setChecked(f is fila)
        codigo = fila["variante"]
        self.titulo.setText(self.NOMBRES.get(codigo, codigo))
        partes = [f"Variant: {codigo}"] + [
            f"{rotulo}: {fila.get(clave, '---')}"
            for clave, rotulo in self.COLUMNAS[1:]]
        self.detalle.setText("   ·   ".join(partes))
        self.panel.mostrar(par_estudio(fila["variante"], fila["captura"]),
                           f"Capture {fila['captura']}.")



# ──────────────────────────────────── pestana del barrido de inclinacion

class VistaFila(QWidget):
    """El cuarto en corte, con la fila de luminarias al angulo elegido.

    Es el equivalente del diagrama orbital para la otra pregunta. Alla lo
    que se mueve es el sol alrededor de un cable; aqui lo que se mueve son
    las cinco luminarias, que es lo que el tecnico del estudio toca el dia
    de la sesion.

    **Dibuja la escena, no un icono.** Las medidas son las que
    ``build_projector_row`` usa para construirla: el cuarto de 30 x 15 x 10
    m, el cable a 1.5 m, la fila 4.5 m encima, cinco conos de 45 grados de
    haz que Blender abre al **angulo de campo**, 75 grados, porque el de la
    ficha es el de medio pico.

    Lo que el diagrama existe para enseñar, y que la cifra sola no enseña,
    es que **inclinar es apuntar**: la luminaria no gira sobre si misma, se
    corre ``4.5 * tan(angulo)`` a lo largo de la fila para que su eje siga
    cayendo en el mismo tramo de cable. De ahi sale el limite de montaje,
    que no es fotometrico: pasado cierto angulo la primera o la ultima se
    sale del cuarto y no hay donde colgarla.

    Dos vistas, y cual sirve depende de hacia donde se incline. En `+y` y
    `-y` la inclinacion cae en el plano del corte lateral; en `+x` sale de
    el, y entonces la que la muestra es la planta. El widget elige sola y
    lo dice, en vez de dibujar cinco conos rectos sobre un rotulo que dice
    55 grados.
    """

    #: Las medidas de la escena, de ``build_tv2_studio``. Si alguna cambia
    #: alli, cambia aqui: este widget dibuja, no calcula geometria nueva.
    CUARTO_LARGO = 30.0
    CUARTO_ANCHO = 15.0
    CUARTO_ALTO = 10.0
    CORD_Z = 1.5
    SOBRE_CABLE = 4.5
    #: Los dos angulos del mismo reflector, y hacen falta los dos. El de la
    #: ficha, 45 grados, es el de **medio pico**, y es el que da la huella
    #: de 3.73 m que lleva escrita la figura del entregable. El de campo,
    #: 5/3 del anterior, es hasta donde llega el 10 % y es el que Blender
    #: abre: dibujar solo uno deja la huella al doble o el haz sin cola.
    HAZ_DEG = 45.0
    HAZ_CAMPO_DEG = 75.0
    UNIDADES = 5

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(250)
        self.grados = 0.0
        self.direccion = "-y"
        self.y0 = 2.0
        self.y1 = 20.0
        self.forzada = None
        self.setStyleSheet("background: transparent;")

    def set_fila(self, grados, direccion, y0, y1):
        self.grados = float(grados)
        self.direccion = direccion or "-y"
        self.y0, self.y1 = float(y0), float(y1)
        self.update()

    def vista(self, nombre):
        """``"Side"``, ``"Top"`` o ``None`` para que elija ella."""
        self.forzada = nombre
        self.update()

    def _plano(self):
        """``"Side"`` mira el corte y-z; ``"Top"`` mira la planta y-x."""
        if self.forzada:
            return self.forzada
        return "Top" if self.direccion in ("+x", "-x") else "Side"

    def _corrimiento(self):
        """Los metros que cada luminaria se corre, con su signo en pantalla.

        El signo sale de ``build_projector_row``: ``+y`` resta y ``-y``
        suma, porque lo que se conserva es donde aterriza el eje.
        """
        s = self.SOBRE_CABLE * math.tan(math.radians(self.grados))
        return {"+y": -s, "-y": +s, "+x": -s, "-x": +s}.get(self.direccion, 0.0)

    def _hasta_la_pared(self, y, v, dy, dv):
        """Avanza desde ``(y, v)`` en direccion ``(dy, dv)`` hasta el cuarto.

        El corte lateral es el rectangulo de 30 m por 10 m, asi que basta
        el menor de los cuatro parametros positivos. Devuelve el punto de
        impacto en metros.
        """
        t = float("inf")
        for comp, d, lo, hi in ((y, dy, 0.0, self.CUARTO_LARGO),
                                (v, dv, 0.0, self.CUARTO_ALTO)):
            if abs(d) < 1e-9:
                continue
            for borde in (lo, hi):
                s = (borde - comp) / d
                if 1e-9 < s < t:
                    t = s
        if not math.isfinite(t):
            t = 1.0
        return y + dy * t, v + dv * t

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor(BG_PANEL))

        plano = self._plano()
        margen_x, margen_sup, margen_inf = 46, 26, 30
        util_w = max(10, w - 2 * margen_x)
        util_h = max(10, h - margen_sup - margen_inf)
        # El eje largo es siempre el del cuarto, los 30 m; el corto es la
        # altura en el corte y el ancho en la planta. Una sola escala para
        # los dos, porque un diagrama que estira un eje miente sobre el
        # angulo, que es justo lo que se viene a leer.
        corto = self.CUARTO_ALTO if plano == "Side" else self.CUARTO_ANCHO
        # **El eje corto no empieza en cero en los dos planos.** En el corte
        # la altura va de 0 a 10; en planta el ancho va de -7.5 a +7.5, con
        # el cable en el medio. Dar por hecho el primero dibujaba media
        # planta por debajo del widget.
        v_lo = 0.0 if plano == "Side" else -corto / 2.0
        k = min(util_w / self.CUARTO_LARGO, util_h / corto)
        x0 = margen_x + (util_w - k * self.CUARTO_LARGO) / 2.0
        y_base = margen_sup + (util_h + k * corto) / 2.0

        def pt(y_m, v_m):
            """``y_m`` a lo largo del cuarto, ``v_m`` alto o lado."""
            return (x0 + k * y_m, y_base - k * (v_m - v_lo))

        # el cuarto
        p.setPen(QPen(QColor(BORDER_SUBTLE), 1))
        p.setBrush(Qt.NoBrush)
        if plano == "Side":
            ax, ay = pt(0.0, 0.0)
            bx, by = pt(self.CUARTO_LARGO, self.CUARTO_ALTO)
        else:
            ax, ay = pt(0.0, -self.CUARTO_ANCHO / 2.0)
            bx, by = pt(self.CUARTO_LARGO, self.CUARTO_ANCHO / 2.0)
        p.drawRect(QRectF(ax, by, bx - ax, ay - by))

        f = QFont()
        f.setPointSize(7)
        p.setFont(f)
        p.setPen(QColor(TEXT_DIM))
        p.drawText(QPoint(int(ax) + 3, int(ay) - 4),
                   "floor" if plano == "Side" else "room, 15 m wide")

        # el molton y el cable
        cord_v = self.CORD_Z if plano == "Side" else 0.0
        if plano == "Side":
            mx0, my0 = pt(self.y0 - 1.0, 0.0)
            mx1, _ = pt(self.y1 + 1.0, 0.0)
            p.setPen(QPen(QColor("#111827"), 3))
            p.drawLine(int(mx0), int(my0), int(mx1), int(my0))

        p.setPen(QPen(QColor(ACCENT_AMBER), 2))
        ruta = QPainterPath()
        for i in range(61):
            t = i / 60.0
            y = self.y0 + (self.y1 - self.y0) * t
            # La misma onda que lleva el render, WAVE en build_tv2_studio,
            # dibujada a escala para que el cable no sea una recta que la
            # escena no tiene.
            if plano == "Side":
                v = cord_v + (-0.55 * math.sin(math.pi * t)
                              + 0.30 * math.sin(2 * math.pi * t)
                              + 0.20 * math.sin(3 * math.pi * t))
            else:
                v = 0.35 * math.sin(2 * math.pi * t)
            px, py = pt(y, v)
            ruta.lineTo(px, py) if i else ruta.moveTo(px, py)
        p.drawPath(ruta)

        # el par estereo, en el extremo cercano
        cx, cy = pt(self.y0 - 2.0, cord_v)
        p.setPen(QPen(QColor(ACCENT_CYAN), 1))
        p.setBrush(QBrush(QColor(ACCENT_CYAN)))
        p.drawRect(QRectF(cx - 5, cy - 4, 10, 8))
        p.setBrush(Qt.NoBrush)
        p.setPen(QColor(ACCENT_CYAN))
        p.drawText(QPoint(int(cx) - 16, int(cy) + 18), "cameras")

        # Las cinco luminarias. El corrimiento es a lo largo de la fila en
        # `+-y` y de lado en `+-x`, asi que cada plano ve uno de los dos.
        corr = self._corrimiento()
        a_lo_largo = corr if self.direccion in ("+y", "-y") else 0.0
        de_lado = corr if self.direccion in ("+x", "-x") else 0.0
        lz = self.CORD_Z + self.SOBRE_CABLE
        medio = math.radians(self.HAZ_CAMPO_DEG / 2.0)
        medio_haz = math.radians(self.HAZ_DEG / 2.0)
        en_plano = ((plano == "Side" and self.direccion in ("+y", "-y"))
                    or (plano == "Top" and self.direccion in ("+x", "-x")))
        inclina = math.radians(self.grados) if en_plano else 0.0
        tiro = self.SOBRE_CABLE / max(0.2, math.cos(math.radians(self.grados)))
        radio_campo = tiro * math.tan(medio)
        radio_haz = tiro * math.tan(medio_haz)
        fuera = False
        for i in range(self.UNIDADES):
            objetivo = self.y0 + (self.y1 - self.y0) * i / (self.UNIDADES - 1)
            yl = objetivo + a_lo_largo
            if not 0.0 < yl < self.CUARTO_LARGO:
                fuera = True
            if abs(de_lado) > self.CUARTO_ANCHO / 2.0:
                fuera = True

            if plano == "Side":
                lx, ly = pt(yl, lz)
            else:
                lx, ly = pt(yl, de_lado)
            p.setPen(QPen(QColor(TEXT_SECONDARY), 1))
            p.setBrush(QBrush(QColor(TEXT_SECONDARY)))
            p.drawRect(QRectF(lx - 3, ly - 3, 6, 6))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(245, 158, 11, 70), 1))

            if plano == "Side":
                # El cono en corte, relleno y **recortado contra el
                # cuarto**. Dibujarlo como dos rayos de largo fijo mentia
                # en los angulos grandes: con 75 grados de campo y 55 de
                # inclinacion una generatriz pasa de la horizontal, y un
                # rayo suelto apuntando al techo se lee como un error de
                # dibujo cuando es lo que de verdad pasa, que esa mitad
                # del haz se va a la pared del fondo.
                for semi, alfa in ((medio, 22), (medio_haz, 46)):
                    cono = QPolygonF()
                    cono.append(QPoint(int(lx), int(ly)))
                    pasos = 9
                    for j in range(pasos + 1):
                        ang = inclina - semi + 2 * semi * j / pasos
                        ey_m, ev_m = self._hasta_la_pared(
                            yl, lz, -math.sin(ang), -math.cos(ang))
                        ex, ey = pt(ey_m, ev_m)
                        cono.append(QPoint(int(ex), int(ey)))
                    p.setBrush(QBrush(QColor(245, 158, 11, alfa)))
                    p.setPen(QPen(QColor(245, 158, 11, 55), 1))
                    p.drawPolygon(cono)
                p.setBrush(Qt.NoBrush)
                # el eje, que es lo que aterriza en el cable
                p.setPen(QPen(QColor(245, 158, 11, 150), 1, Qt.DashLine))
                axy = pt(objetivo, self.CORD_Z)
                p.drawLine(int(lx), int(ly), int(axy[0]), int(axy[1]))
            else:
                # En planta el cono baja fuera del plano, asi que lo que se
                # dibuja es su HUELLA sobre el cable, que es lo que de
                # verdad decide si la fila cubre o deja hueco. Dos
                # circulos: el del haz de la ficha, 3.73 m a tiro recto,
                # y el del campo, hasta donde queda el 10 %.
                hx, hy = pt(objetivo, 0.0)
                for r, alfa in ((radio_campo, 22), (radio_haz, 46)):
                    p.setBrush(QBrush(QColor(245, 158, 11, alfa)))
                    p.setPen(QPen(QColor(245, 158, 11, 55), 1))
                    p.drawEllipse(QRectF(hx - k * r, hy - k * r,
                                         2 * k * r, 2 * k * r))
                p.setBrush(Qt.NoBrush)
                if abs(de_lado) > 1e-6:
                    p.setPen(QPen(QColor(245, 158, 11, 150), 1, Qt.DashLine))
                    p.drawLine(int(lx), int(ly), int(hx), int(hy))

        # El cable, otra vez y encima. Los conos van rellenos y el cable es
        # del mismo ambar, asi que dibujado debajo se pierde justo donde
        # importa, que es dentro de la huella.
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(ACCENT_AMBER), 2))
        p.drawPath(ruta)

        # el pie
        p.setPen(QColor(TEXT_DIM))
        g = self.grados
        nombre = {"+y": "away from the cameras", "-y": "towards the cameras",
                  "+x": "sideways", "-x": "sideways"}.get(self.direccion, "")
        if abs(g) < 1e-6:
            pie = "Straight down. Each fixture sits over the stretch it lights."
        elif ((plano == "Side" and self.direccion[1] == "x")
              or (plano == "Top" and self.direccion[1] == "y")):
            pie = (f"Tilted {g:.0f} deg {nombre}, which is out of this "
                   f"plane. Switch the view to see it.")
        else:
            pie = (f"Tilted {g:.0f} deg {nombre}: each one shifts "
                   f"{abs(corr):.2f} m so its axis still lands on the cord.")
        if fuera:
            pie += "  One falls outside the room."
        p.drawText(QPoint(int(x0), int(h - 8)), pie)


class PaginaInclinacion(QWidget):
    """A que angulo se apuntan las luminarias, y como se ve el cable.

    Existe porque las otras dos pestanas contestan preguntas de diseno y
    esta contesta una de **operacion**: en el estudio la luminaria cuelga
    de una barra y el tecnico la apunta a mano, asi que el angulo no es un
    parametro que se elige una vez sino algo que se mueve el dia de la
    sesion. Lo que hace falta antes de ese dia es haber visto el cuadro a
    cada angulo, no solo la cifra.

    La cifra igual esta, y sale de ``medidas_inclinacion.csv``, que es la
    misma tabla del capitulo 5. Esta pagina no recalcula nada.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_DEEP};")
        self._por_variante = leer_direccion_haz()
        self._publicado = leer_inclinacion()
        self.barrido = BARRIDOS[0]
        self.filas = self._filas_de(self.barrido)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(12, 12, 12, 12)
        raiz.setSpacing(8)

        cab = QHBoxLayout()
        cab.setSpacing(8)
        tit = QLabel("Beam tilt")
        tit.setStyleSheet(
            f"color: {ACCENT_CYAN}; font-size: 14px; font-weight: bold;")
        cab.addWidget(tit)
        self.combo_barrido = QComboBox()
        for rotulo, variante, y0, y1 in BARRIDOS:
            if variante is None or variante in self._por_variante:
                self.combo_barrido.addItem(rotulo, (rotulo, variante, y0, y1))
        self.combo_barrido.setStyleSheet(PaginaEsfera._qss_combo())
        self.combo_barrido.currentIndexChanged.connect(self._cambio_barrido)
        cab.addWidget(self.combo_barrido, 1)
        cab.addStretch()
        self._cab = cab
        self._grupo = QButtonGroup(self)
        self._botones = []
        self._poner_botones()
        raiz.addLayout(cab)

        vf = QHBoxLayout()
        vf.setSpacing(6)
        self.vista = VistaFila()
        vf.addWidget(self.vista, 1)
        col_v = QVBoxLayout()
        col_v.setSpacing(4)
        self._grupo_vista = QButtonGroup(self)
        for nombre in ("Auto", "Side", "Top"):
            b = QPushButton(nombre)
            b.setCheckable(True)
            b.setChecked(nombre == "Auto")
            b.setStyleSheet(PaginaEsfera._qss_boton())
            b.clicked.connect(
                lambda _c, n=nombre: self.vista.vista(
                    None if n == "Auto" else n))
            self._grupo_vista.addButton(b)
            col_v.addWidget(b)
        col_v.addStretch()
        vf.addLayout(col_v)
        raiz.addLayout(vf, 2)

        self.titulo = QLabel("Pick a tilt")
        self.titulo.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold;")
        raiz.addWidget(self.titulo)

        tarjetas = QHBoxLayout()
        tarjetas.setSpacing(8)
        self._valores = {}
        for clave, rotulo in (("contraste", "CORD CONTRAST"),
                              ("contra_vertical", "AGAINST VERTICAL"),
                              ("luminarias_en_cuadro", "FIXTURES IN SHOT"),
                              ("fondo_medio", "MEAN FRAME")):
            marco, valor = _tarjeta(rotulo)
            self._valores[clave] = valor
            tarjetas.addWidget(marco)
        raiz.addLayout(tarjetas)

        self.panel = PanelRender()
        raiz.addWidget(self.panel, 3)

        self.nota = QLabel(
            "The five fixtures hang from the same bar at the same height and "
            "draw the same 7.64 kW at every angle: what changes is only where "
            "they are aimed. Contrast is the cord's peak above its local "
            "background, in 8-bit levels, averaged beyond 5 m, and it is read "
            "from medidas_inclinacion.csv, the table of chapter 5, and from "
            "medidas_direccion_haz.csv for the three direction sweeps.\n\n"
            "Tilting costs contrast and it is not a shortage of light: the "
            "worst lit point on the cord actually rises slightly when the "
            "beam is tilted, because an oblique cone stretches its footprint "
            "along the tether. The light that tilting adds lands on the face "
            "of the cylinder the camera cannot see.\n\n"
            "FIXTURES IN SHOT counts the blown blobs in the left frame, which "
            "in this scene can only be the mouth of a projector: the molton "
            "floor is albedo 0.04 and the cord is sub-pixel. How large the "
            "blown area looks here is not a prediction, because the render "
            "goes through AgX while a sensor clips harder; whether the mouth "
            "is in shot is.\n\n"
            "The sweep selector separates tilting from which way. The "
            "published sweep is the one in chapter 5, tilted towards the "
            "cameras over the cord at y = 2 to 20. The three direction "
            "sweeps run on the three-way-test geometry, cord at y = 5 to 23, "
            "because tilting away from the cameras shifts every fixture "
            "3.78 m upstream and the first would leave the room. At zero "
            "they are the same scene and measure the same 110.6, which is "
            "the control that says the sweeps are measuring direction.\n\n"
            "Sideways is the cheap direction. At 40 degrees it holds 98.5 "
            "against 86.0 away from the cameras and 89.5 towards them, and "
            "at 55 degrees it still puts no fixture mouth in shot, while "
            "tilting towards the cameras puts two in at 40 and four at 50. "
            "What stops it is the room and not the contrast: at 55 degrees "
            "each fixture sits 6.43 m off the row, with the side walls at "
            "7.50 m.\n\n"
            "The diagram is the scene and not an icon, to the same "
            "measurements build_projector_row uses. Tilting is AIMING: the "
            "fixture does not spin in place, it shifts 4.5 * tan(angle) "
            "along the row so its axis still lands on the same stretch of "
            "cord, which is the dashed line. The two shades of each cone "
            "are the datasheet's 45 degree beam, the half-peak angle that "
            "gives the 3.73 m footprint, and the 75 degree field angle "
            "Blender opens, which is where the reflector is down to a "
            "tenth.\n\n"
            "The frames carry gamma 0.42 so the cord is visible on screen; no "
            "figure comes from the enhanced copies.")
        self.nota.setWordWrap(True)
        self.nota.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 10px; background: transparent;"
            f"border-top: 1px solid {BORDER_SUBTLE}; padding-top: 5px;")
        raiz.addWidget(self.nota)

        if self.filas:
            self._botones[0][0].setChecked(True)
            self.elegir(self.filas[0])
        else:
            self.titulo.setText("No tilt sweep measured")
            self.nota.setText(
                "medidas_inclinacion.csv is missing. Generate it with: "
                "python tools/medir_cuarto.py --csv-dir "
                "SIMULATION/experimentos/estudio_luminarias_reales")

    def _filas_de(self, barrido) -> List[dict]:
        _rot, variante, _y0, _y1 = barrido
        return (self._publicado if variante is None
                else self._por_variante.get(variante, []))

    def _poner_botones(self):
        """Un boton por angulo del barrido elegido.

        Los barridos no tienen los mismos angulos: la sala admite 48, 57 y
        59 grados segun hacia donde se incline, asi que cada uno llega
        hasta donde pudo renderizarse. Por eso los botones se rehacen en
        vez de ocultarse.
        """
        # ``setParent(None)`` y no ``deleteLater``: el borrado diferido deja
        # el boton en el layout hasta que el bucle de eventos pase, asi que
        # al cambiar de un barrido de siete angulos a uno de cuatro
        # quedaban los sobrantes del anterior mezclados con los nuevos.
        for b, _f in self._botones:
            self._grupo.removeButton(b)
            b.setParent(None)
        self._botones = []
        for fila in self.filas:
            g = float(fila["inclinacion_deg"])
            b = QPushButton(f"{g:.0f} deg")
            b.setCheckable(True)
            b.setMinimumWidth(66)
            b.setStyleSheet(PaginaEsfera._qss_boton())
            b.clicked.connect(lambda _c, f=fila: self.elegir(f))
            self._grupo.addButton(b)
            self._botones.append((b, fila))
            self._cab.addWidget(b)

    def _cambio_barrido(self, _i):
        datos = self.combo_barrido.currentData()
        if not datos:
            return
        self.barrido = datos
        self.filas = self._filas_de(datos)
        self._poner_botones()
        if self.filas:
            self._botones[0][0].setChecked(True)
            self.elegir(self.filas[0])

    #: El contraste a cero grados, que es contra lo que se compara el resto.
    def _vertical(self) -> Optional[float]:
        for f in self.filas:
            if abs(float(f["inclinacion_deg"])) < 1e-6:
                try:
                    return float(f["contraste"])
                except (TypeError, ValueError):
                    return None
        return None

    #: Como se lee cada direccion en el titulo.
    HACIA = {"+y": "away from the cameras", "-y": "towards the cameras",
             "+x": "sideways, across the cord",
             "-x": "sideways, across the cord"}

    def elegir(self, fila):
        for b, f in self._botones:
            b.setChecked(f is fila)
        g = float(fila["inclinacion_deg"])
        _rot, variante, y0, y1 = self.barrido
        direccion = fila.get("direccion_haz") or "-y"
        self.vista.set_fila(g, direccion, y0, y1)
        self.titulo.setText(
            "Beam straight down" if abs(g) < 1e-6 else
            f"Beam tilted {g:.0f} deg "
            f"{self.HACIA.get(direccion, direccion)}")
        self._valores["contraste"].setText(_cifra(fila.get("contraste")))
        self._valores["luminarias_en_cuadro"].setText(
            _cifra(fila.get("luminarias_en_cuadro"), 0))
        self._valores["fondo_medio"].setText(
            _cifra(fila.get("fondo_medio"), 2))
        base = self._vertical()
        try:
            c = float(fila["contraste"])
        except (TypeError, ValueError):
            c = None
        if base and c is not None and abs(g) > 1e-6:
            self._valores["contra_vertical"].setText(
                f"{100.0 * (c - base) / base:+.0f} %")
        else:
            self._valores["contra_vertical"].setText("---")
        self.panel.mostrar(par_inclinacion(g, fila["captura"], variante),
                           f"Capture {fila['captura']}.")


# ───────────────────────────────────────────────────────────── la pagina

class SimulationPage(QWidget):
    """Lo que la simulacion midio, leido desde el repositorio.

    Dos pestanas porque son dos preguntas distintas. La esfera acota la
    condicion orbital: donde puede estar el sol y que le pasa a la medida
    en cada sitio. El estudio es el sustituto que se puede montar en el
    TV2, y lo que se compara es si la condicion del sustituto cae dentro
    de la envolvente de la otra.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_DEEP};")
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        cabecera = QLabel(
            "  Simulation: what was measured on the Cycles renders. The "
            "figures come from the versioned CSVs and are not recomputed "
            "here.")
        cabecera.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 11px; padding: 8px 12px;"
            f"background-color: {BG_PANEL}; border-bottom: 1px solid "
            f"{BORDER_SUBTLE};")
        v.addWidget(cabecera)

        pestanas = QTabWidget()
        pestanas.setStyleSheet(
            f"QTabWidget::pane {{ border: none; background: {BG_DEEP}; }}"
            f"QTabBar::tab {{ background: {BG_PANEL}; color: {TEXT_SECONDARY};"
            f"padding: 7px 18px; min-width: 130px;"
            f"border: 1px solid {BORDER_SUBTLE};"
            f"border-bottom: none; font-size: 12px; }}"
            f"QTabBar::tab:selected {{ background: {BG_DEEP};"
            f"color: {ACCENT_CYAN}; }}")
        try:
            pestanas.addTab(PaginaEsfera(self), "Sun: the sphere")
            pestanas.addTab(PaginaEstudio(self), "TV2 studio")
            pestanas.addTab(PaginaInclinacion(self), "Beam tilt")
            logger.info("Simulation page loaded")
        except Exception as exc:                              # noqa: BLE001
            logger.warning("Simulation page unavailable: %s", exc)
            aviso = QLabel(f"The simulation page could not be loaded.\n\n{exc}")
            aviso.setWordWrap(True)
            aviso.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 13px; padding: 40px;")
            pestanas.addTab(aviso, "Simulation")
        v.addWidget(pestanas, 1)
