#!/usr/bin/env python3
"""La elevacion del montaje del TV2, dibujada en vez de renderizada.

    python tools/fig_elevacion_tv2.py
    python tools/fig_elevacion_tv2.py --idioma en      # la del entregable

Reemplaza a ``tv2_elevacion.png``, que sale de
``SIMULATION/render_escenario.py`` y es un render ortografico del mismo
montaje. Aquel no esta mal, es ilegible: los rotulos flotan encima del
dibujo sin flecha que diga a que se refieren, el cuarto gris claro deja
los conos casi sin contraste, y no hay una sola cota, asi que las tres
cifras que de verdad deciden el montaje (6.0 m de altura de la fila, 4.50
m de tiro y 3.73 m de huella) hay que creerselas.

**Una elevacion es un dibujo en dos dimensiones, asi que se dibuja.** El
render no aportaba profundidad porque la camara ya era ortografica.
Dibujandolo entran las cotas, los rotulos caben fuera del dibujo con su
flecha, como en las ilustraciones de ``rotular_ilustraciones_posts.py``, y
la figura se regenera en un segundo en vez de en varios minutos de Cycles.

**La geometria no se escribe aqui.** Las posiciones, las alturas, la fila
de luminarias, su cono y la forma del cable salen de
``SIMULATION/build_tv2_studio.py`` y de ``tools/calculadora_luz.py``, que
son los mismos modulos con los que se renderiza el experimento. Lo unico
que este archivo decide es donde va cada rotulo.

Lo unico exagerado es el cable: mide 1 mm y se dibuja 150 veces mas
gordo, el mismo factor que usa el render, y la figura lo dice.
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
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "SIMULATION"))

import build_tv2_studio as S  # noqa: E402
import calculadora_luz as CL  # noqa: E402
import idioma as I  # noqa: E402

SALIDA = os.path.join(ROOT, "SIMULATION", "experimentos", "escenario")

SPEC = "storm1200x:45:4,ls1200d_pro:45:1"
CORDON_FACTOR = 150.0          # el mismo de render_escenario.py

# Los colores de las ilustraciones de los posts, para que las laminas 2, 3
# y 4 de la presentacion se lean como una sola familia.
ROSA, AZUL = "#FF5CB0", "#007AFF"
TINTA, COTA, GRIS = "#15161A", "#3B3F47", "#8A8D95"
AMBAR, MADERA = "#FFC15E", "#C9B18C"


def cota_h(ax, y0, y1, z, texto, dy=-0.42, tx=None, ha="center"):
    """Una cota horizontal con sus dos orejas. ``texto``, ya traducido.

    ``tx`` saca el numero del centro de la cota, que es donde va por
    defecto y donde a veces ya hay otra cosa.
    """
    ax.annotate("", (y0, z), (y1, z),
                arrowprops=dict(arrowstyle="<|-|>", color=COTA, lw=1.1,
                                shrinkA=0, shrinkB=0, mutation_scale=11))
    for y in (y0, y1):
        ax.plot([y, y], [z - 0.16, z + 0.16], color=COTA, lw=1.0)
    ax.text((y0 + y1) / 2.0 if tx is None else tx, z + dy, texto,
            color=COTA, fontsize=10.5, ha=ha,
            va="top" if dy < 0 else "bottom")


def cota_v(ax, y, z0, z1, texto, dx=0.34):
    """Una cota vertical, con el numero tumbado al lado de la linea.

    ``texto`` llega ya traducido, porque lleva un numero puesto con
    ``format`` y la clave del diccionario es la plantilla, no el
    resultado.
    """
    ax.annotate("", (y, z0), (y, z1),
                arrowprops=dict(arrowstyle="<|-|>", color=COTA, lw=1.1,
                                shrinkA=0, shrinkB=0, mutation_scale=11))
    for z in (z0, z1):
        ax.plot([y - 0.16, y + 0.16], [z, z], color=COTA, lw=1.0)
    ax.text(y + dx, (z0 + z1) / 2.0, texto, color=COTA, fontsize=10.5,
            rotation=90, ha="center", va="center")


def rotulo(ax, texto, destino, donde, color, ha="center", tam=12.5,
           negrita=True, traducir=True):
    """Un rotulo fuera del dibujo y una flecha hasta lo que nombra.

    Es lo que le faltaba al render: alli el texto se posaba encima de la
    escena y habia que adivinar a cual de las cinco cosas que tiene debajo
    se referia.

    ``traducir=False`` es para un rotulo que lleva un numero puesto con
    ``format``: la clave del diccionario tiene que ser la plantilla, asi
    que el texto se traduce fuera y ya llega hecho, como en las cotas.
    """
    ax.annotate(I.t(texto) if traducir else texto,
                xy=destino, xytext=donde, color=color,
                fontsize=tam, ha=ha, va="center",
                fontweight="bold" if negrita else "normal",
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.7,
                                shrinkA=6, shrinkB=3, mutation_scale=13,
                                connectionstyle="arc3,rad=0.0"))


def dibujar(ax, cord_z=1.5, lamp_z=6.0, y0=2.0, y1=20.0):
    """El montaje: piso, molton, fila de luminarias, conos, cable y par."""
    over = lamp_z - cord_z
    unidades = [(CL.LUMINARIAS[m]["haz"][r],
                 "LS" if m.startswith("ls") else "STORM")
                for m, r in CL.unidades_de(SPEC)]
    n = len(unidades)
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]

    # Piso de madera y molton negro de 20 x 3 m encima.
    # El piso llega de borde a borde: cortado a media figura se lee como
    # una linea sin terminar y no como el suelo del cuarto.
    ax.add_patch(Rectangle((-4.2, -0.30), 33.0, 0.30, facecolor=MADERA,
                           edgecolor="none", alpha=0.55, zorder=1))
    ax.plot([-4.2, 28.8], [0, 0], color=TINTA, lw=2.0, zorder=3)
    ax.add_patch(Rectangle((y0 - 1.0, 0.0), (y1 - y0) + 2.0, 0.13,
                           facecolor="#23252B", edgecolor="none", zorder=4))

    # El cono de cada luminaria. El haz va vertical, que es lo medido, asi
    # que el cono cae a plomo y cada luminaria esta encima del tramo que
    # ilumina. Se dibuja un 15 % mas largo que el tiro, como en el render,
    # para que se vea que pasa de largo del cable y acaba en el piso.
    largo = over * 1.15
    for y, (haz, _) in zip(ys, unidades):
        r = largo * math.tan(math.radians(haz / 2.0))
        ax.add_patch(Polygon([(y, lamp_z), (y - r, lamp_z - largo),
                              (y + r, lamp_z - largo)], closed=True,
                             facecolor=AMBAR, alpha=0.22,
                             edgecolor="#E0A030", lw=0.9, zorder=2))

    # El cuerpo de cada proyector. Sin rotulo propio: cual es cual lo
    # dicen los dos rotulos de arriba, y cinco rotulos mas aqui chocaban
    # con la cota de la separacion.
    for y in ys:
        ax.add_patch(Rectangle((y - 0.28, lamp_z - 0.10), 0.56, 0.72,
                               facecolor=TINTA, edgecolor="none", zorder=6))

    # Los mastiles y el cable. El cable es el mismo polilinea que se
    # renderiza, con su onda, no una recta.
    pts = np.asarray(S.cord_points(0.0, cord_z, y0, y1, 512, wave=S.WAVE))
    for y, z in ((y0, pts[0][2]), (y1, pts[-1][2])):
        ax.plot([y, y], [0, z], color="#4A4D55", lw=4.0,
                solid_capstyle="butt", zorder=5)
    ax.plot(pts[:, 1], pts[:, 2], color="#E8761A", lw=3.0,
            solid_capstyle="round", zorder=7)

    # El par estereo, en el extremo cercano y a la altura del cable.
    ax.add_patch(Rectangle((y0 - 0.34, cord_z - 0.17), 0.68, 0.34,
                           facecolor=TINTA, edgecolor="none", zorder=8))
    return ys, pts, over, largo


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--idioma", choices=("es", "en"), default="es")
    ap.add_argument("--dpi", type=int, default=170)
    args = ap.parse_args(argv)
    I.usar(args.idioma)

    fig, ax = plt.subplots(figsize=(12.6, 4.97))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ys, pts, over, largo = dibujar(ax)
    y0, y1, lamp_z, cord_z = 2.0, 20.0, 6.0, 1.5
    huella = 2.0 * over * math.tan(math.radians(45.0 / 2.0))

    # --- las cotas, que son lo que el render no tenia -------------------
    cota_v(ax, 0.75, 0.0, lamp_z, f"{lamp_z:.1f} m")
    cota_v(ax, y1 + 1.15, 0.0, cord_z, f"{cord_z:.1f} m")
    cota_v(ax, ys[2], cord_z, lamp_z,
           I.t("tiro {v} m").format(v=f"{over:.2f}"), dx=-0.38)
    cota_h(ax, ys[2] - huella / 2.0, ys[2] + huella / 2.0, cord_z,
           I.t("huella {v} m").format(v=f"{huella:.2f}"), dy=0.30,
           tx=ys[2] + huella / 2.0 + 0.25, ha="left")
    cota_h(ax, ys[3], ys[4], lamp_z + 1.35,
           I.t("una cada {v} m").format(v=f"{ys[4] - ys[3]:.1f}"), dy=-0.30)
    cota_h(ax, y0, y1, -1.05,
           I.t("{v} m de cable").format(v=f"{y1 - y0:.0f}"))

    # --- los rotulos, fuera del dibujo y con flecha ---------------------
    # La inclinacion de 20 grados es de costado, perpendicular al plano de
    # esta elevacion, asi que el dibujo no cambia: el cono se ve igual. Lo
    # unico que tenia que cambiar es lo que dice el rotulo.
    rotulo(ax, "5 luminarias reales a 6.0 m,\nde costado al cable",
           (ys[0], lamp_z + 0.60), (4.4, 9.05), AZUL)
    rotulo(ax, "la del centro es la LS 1200d Pro,\nun 28 % menos intensa "
               "que las STORM",
           (ys[2], lamp_z + 0.70), (13.9, 8.65), AZUL, tam=11, negrita=False)
    rotulo(ax, "par estereo,\nbase 100 mm", (y0 - 0.40, cord_z),
           (-3.9, 3.30), ROSA, ha="left")
    # En tres lineas y no en dos: a dos, la version espanola se salia
    # del lienzo por medio metro y se cortaba la ultima palabra.
    rotulo(ax, "cable de 1 mm,\ndibujado 150 veces\nmas gordo",
           (pts[430][1], pts[430][2]), (22.4, 4.30), ROSA, ha="left")
    rotulo(ax, "molton negro de 20 x 3 m\nsobre el piso de madera",
           (y1 + 0.70, 0.07), (22.4, -1.70), AZUL, ha="left", tam=11,
           negrita=False)

    ax.text(25.0, 9.25, I.t("el techo del estudio esta a 10 m: fuera del "
                            "dibujo"), color=GRIS, fontsize=10.5, ha="right")
    ax.text(-3.9, -2.72, I.t("Elevacion a escala, del mismo modelo con el "
                             "que se renderiza el experimento. Lo unico "
                             "exagerado es el grosor del cable."),
            color=GRIS, fontsize=10.5, ha="left")

    # Limites fijos y ejes a sangre, sin ``bbox_inches="tight"``: con el
    # recorte automatico la version inglesa salia 1843 px de ancho y la
    # espanola 1945, o sea dos proporciones distintas para la misma
    # figura, y la lamina y el entregable las colocan con el mismo ancho.
    ax.set_xlim(-4.2, 28.8)
    ax.set_ylim(-3.1, 9.9)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, f"tv2_elevacion_plano{I.sufijo()}.png")
    fig.savefig(ruta, dpi=args.dpi, facecolor="white")
    plt.close(fig)
    print("escrito", os.path.relpath(ruta, ROOT))
    I.avisar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
