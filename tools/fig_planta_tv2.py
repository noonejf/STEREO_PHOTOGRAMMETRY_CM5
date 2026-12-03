#!/usr/bin/env python3
"""La planta del montaje del TV2, dibujada en vez de renderizada.

    python tools/fig_planta_tv2.py
    python tools/fig_planta_tv2.py --idioma en      # la del entregable

La companera de ``tools/fig_elevacion_tv2.py``, y por el mismo motivo:
``tv2_planta.png``, que sale de ``SIMULATION/render_escenario.py``, tiene
el defecto que tenia la elevacion. Los rotulos flotan sin flecha, no hay
una sola cota, y el peor de los dos: dice **15 m de ancho** en una esquina
donde no se ve ninguna pared, porque la camara ortografica recorta a 26 m
y las paredes laterales nunca entraron en cuadro.

**Lo que una planta contesta y la elevacion no puede.** Cuanto del estudio
ocupamos a lo ancho, que son 3 m de molton de los 15 que hay, y cuanto de
ese ancho entra en la imagen, que es otra cosa: el lente de 8 mm abre 42.9
grados, asi que al final del cable el cuadro mide 14.1 m y a 21.1 m del
par las dos paredes laterales ya estan dentro de la foto. Esa es la cifra
que decide cuanto del resto del estudio hay que apagar o tapar.

**El fondo del estudio no se dibuja cerrado.** El largo esta sin confirmar,
de 26 a 30 m segun ``Documentation/plan_sesion_tv2_luminarias.md``, asi que
el cuarto se corta a rayas y la figura lo dice. ``ROOM["depth_m"]`` vale 30
porque la simulacion necesita un numero, no porque se haya medido.

**La geometria no se escribe aqui.** El ancho del cuarto, el cable con su
onda lateral, la fila de luminarias y su cono salen de
``SIMULATION/build_tv2_studio.py`` y de ``tools/calculadora_luz.py``; el
campo de vision, de ``build_tv2_studio.hfov_deg`` con el sensor y el lente
de ``SENSOR`` y ``OPTICS``. Lo unico que decide este archivo es donde va
cada rotulo.

Las cotas, los colores y los rotulos con flecha se importan de
``fig_elevacion_tv2``: las dos figuras van juntas en la presentacion y en
el capitulo 5, y tienen que leerse como una sola familia, asi que comparten
el codigo que las dibuja en vez de copiarlo.

**La figura mide en pulgadas lo que mide en la lamina**, 7.8, para que un
rotulo de 12 pt aqui sean 12 pt proyectados. Con el ancho de la elevacion
esta vista saldria con la letra a la mitad, porque una planta de 15 m de
ancho es mucho mas alta que una elevacion y la lamina la coloca mas chica.
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "SIMULATION"))

import build_tv2_studio as S  # noqa: E402
import calculadora_luz as CL  # noqa: E402
import idioma as I  # noqa: E402
from fig_elevacion_tv2 import (AMBAR, AZUL, GRIS, MADERA, ROSA,  # noqa: E402
                               SPEC, TINTA, cota_h, cota_v, rotulo)

SALIDA = os.path.join(ROOT, "SIMULATION", "experimentos", "escenario")

Y_CORTE = 26.4      # donde se corta el dibujo del cuarto, que sigue


def dibujar(ax, cord_z=1.5, lamp_z=6.0, y0=2.0, y1=20.0):
    """El montaje visto desde arriba. Devuelve lo que las cotas necesitan.

    El eje horizontal es ``y``, a lo largo del cable, igual que en la
    elevacion, para que las dos figuras se recorran en el mismo sentido.
    El vertical es ``x``, a lo ancho del estudio.
    """
    over = lamp_z - cord_z
    hw = S.ROOM["width_m"] / 2.0
    haces = [CL.LUMINARIAS[m]["haz"][r] for m, r in CL.unidades_de(SPEC)]
    n = len(haces)
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]

    # El piso de madera, que aqui es el cuarto entero y no una banda, con
    # sus dos paredes laterales y la de detras de las camaras. Al fondo
    # se corta a rayas: el largo del estudio esta por confirmar.
    ax.add_patch(Rectangle((0.0, -hw), Y_CORTE + 0.6, 2 * hw,
                           facecolor=MADERA, edgecolor="none", alpha=0.30,
                           zorder=1))
    for x in (-hw, hw):
        ax.plot([0.0, Y_CORTE], [x, x], color=TINTA, lw=2.4, zorder=6)
        ax.plot([Y_CORTE, Y_CORTE + 0.9], [x, x], color=TINTA, lw=2.4,
                ls=(0, (2, 2.6)), zorder=6)
    ax.plot([0.0, 0.0], [-hw, hw], color=TINTA, lw=2.4, zorder=6)

    # El molton: 3 m de ancho, un metro de sobra por cada extremo.
    ax.add_patch(Rectangle((y0 - 1.0, -1.5), (y1 - y0) + 2.0, 3.0,
                           facecolor="#23252B", edgecolor="none", zorder=2))

    # La huella de cada cono sobre el cable. En planta es un circulo, y lo
    # que se ve es que no llegan a tocarse: 3.73 m de huella cada 4.5 m de
    # separacion deja 0.77 m entre una y la siguiente.
    r = over * math.tan(math.radians(haces[0] / 2.0))
    for y in ys:
        ax.add_patch(Circle((y, 0.0), r, facecolor=AMBAR, alpha=0.30,
                            edgecolor="#E0A030", lw=1.0, zorder=3))
        ax.plot([y], [0.0], marker="s", ms=5, color=TINTA, zorder=7)

    # Lo que entra en cuadro: el campo horizontal del lente de 8 mm desde
    # el par estereo, hasta donde topa con cada pared. A rayas y sin
    # relleno, porque abarca casi todo el piso y relleno no dejaria sitio
    # a ningun rotulo.
    semi = math.tan(math.radians(S.hfov_deg(S.OPTICS["focal_mm"]) / 2.0))
    y_pared = y0 + hw / semi
    for s in (-1, 1):
        ax.plot([y0, y_pared], [0.0, s * hw], color=ROSA, lw=1.5,
                ls=(0, (7, 5)), zorder=5)

    # El cable, con su onda lateral de 0.35 m, que es la razon de que esta
    # vista no sea una linea recta.
    pts = np.asarray(S.cord_points(0.0, cord_z, y0, y1, 512, wave=S.WAVE))
    ax.plot(pts[:, 1], pts[:, 0], color="#E8761A", lw=2.4,
            solid_capstyle="round", zorder=8)
    for y, x in ((y0, pts[0][0]), (y1, pts[-1][0])):
        ax.plot([y], [x], marker="o", ms=7, color="#4A4D55", zorder=9)

    # El par estereo. Los 100 mm de base no se verian a esta escala.
    ax.add_patch(Rectangle((y0 - 0.17, -0.34), 0.34, 0.68, facecolor=TINTA,
                           edgecolor="none", zorder=9))
    return ys, pts, r, semi, y_pared


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--idioma", choices=("es", "en"), default="es")
    ap.add_argument("--dpi", type=int, default=260)
    args = ap.parse_args(argv)
    I.usar(args.idioma)

    fig, ax = plt.subplots(figsize=(7.8, 4.676))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ys, pts, r, semi, y_pared = dibujar(ax)
    y0, y1, hw = 2.0, 20.0, S.ROOM["width_m"] / 2.0
    cuadro = 2.0 * (y1 - y0) * semi

    # --- las cotas, que es lo que el render no tenia --------------------
    # Las dos del cono van por fuera de la franja y no encima: el molton
    # es casi negro y el numero de la cota, que es gris oscuro, desaparece
    # dentro de el.
    cota_v(ax, 24.6, -hw, hw, f"{2 * hw:.0f} m", dx=0.70)
    cota_v(ax, 22.5, -1.5, 1.5, "3 m", dx=0.70)
    cota_h(ax, ys[3] - r, ys[3] + r, 2.35,
           I.t("huella {v} m").format(v=f"{2 * r:.2f}"), dy=0.30)
    cota_h(ax, ys[2], ys[3], -2.35,
           I.t("una cada {v} m").format(v=f"{ys[3] - ys[2]:.1f}"))
    cota_h(ax, y0, y1, -6.55,
           I.t("{v} m de cable").format(v=f"{y1 - y0:.0f}"), dy=0.30)

    # --- los rotulos, con flecha a lo que nombran -----------------------
    rotulo(ax, "5 luminarias, una\nencima de cada tramo",
           (ys[1], r * 0.94), (0.5, 6.15), AZUL, ha="left", tam=11.5)
    rotulo(ax, "par estereo", (y0, -0.45), (0.3, -3.05), ROSA, ha="left")
    rotulo(ax, I.t("lo que entra en cuadro:\n{v} m de ancho al final del "
                   "cable").format(v=f"{cuadro:.1f}"),
           (9.0, -(9.0 - y0) * semi), (0.5, -4.75), ROSA, tam=11.5,
           ha="left", negrita=False, traducir=False)
    rotulo(ax, "molton negro,\n20 x 3 m", (19.2, -1.5), (22.1, -4.10),
           AZUL, ha="left", tam=11.5, negrita=False)

    ax.text(Y_CORTE + 1.0, 9.30,
            I.t("las dos lineas negras son las paredes del estudio;\n"
                "el fondo, entre 26 y 30 m, esta por confirmar"),
            color=GRIS, fontsize=10.5, ha="right", va="top",
            linespacing=1.35)
    ax.text(-4.4, -8.05,
            I.t("Planta a escala, del mismo modelo con el que se renderiza "
                "el experimento. El cable va dibujado\nmas gordo de lo que "
                "es, y se curva 0.35 m de lado, que es la onda que tiene en "
                "el render."),
            color=GRIS, fontsize=10.5, ha="left", va="top", linespacing=1.35)

    # Limites fijos, por lo mismo que en la elevacion: con el recorte
    # automatico las dos versiones de idioma salen con proporciones
    # distintas, y la lamina y el capitulo las colocan con el mismo ancho.
    ax.set_xlim(-4.6, 27.6)
    ax.set_ylim(-9.7, 9.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, f"tv2_planta_plano{I.sufijo()}.png")
    fig.savefig(ruta, dpi=args.dpi, facecolor="white")
    plt.close(fig)
    print("escrito", os.path.relpath(ruta, ROOT))
    I.avisar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
