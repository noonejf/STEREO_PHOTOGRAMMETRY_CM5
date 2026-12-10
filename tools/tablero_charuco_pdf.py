#!/usr/bin/env python3
"""Escribe el tablero ChArUco en PDF A4, a tamano fisico exacto.

    python tools/tablero_charuco_pdf.py
    python tools/tablero_charuco_pdf.py --lado 35.0

**Por que no vale el PNG de la raiz.** ``charuco_board_5x7.png`` sale de
``generate_charuco.py``, que dibuja 2480 x 3508 px pensando en 300 DPI. A esa
densidad el cuadro mide 38.608 mm y el tablero entero 193 x 270 mm, lo que
en A4 deja 8.5 mm de margen: menos de lo que casi ninguna impresora alcanza.
El driver entonces encoge la pagina para que entre, y el cuadro impreso sale
mas chico de lo que dice el archivo. Eso ya paso aqui: el calibrador midio
37.0 mm sobre 38.608 nominales, o sea un 95.8 %, que es justo un "ajustar a
la pagina". El PNG no esta mal dibujado, lo que no tiene es una medida que
sobreviva a la impresora.

**Que hace este guion en vez de eso.** Toma los parametros del tablero de
``config/camera_config.py``, que es donde ya viven, en vez de repetirlos como
hace ``generate_charuco.py``. Coloca el tablero en una A4 a su tamano fisico
real y deja margen de sobra, asi que la impresora no tiene excusa para
escalar. El cuadro impreso mide lo que dice el nombre del archivo.

**Y dice como comprobarlo en el papel.** La regla de control es el tablero
mismo, no una barra aparte: la cabecera imprime cuanto tiene que medir el
tablero entero, 185.0 x 259.0 mm con el cuadro en 37. Eso es mejor que la
barra de 100 mm que llevaba este guion al principio, porque la base es mas
larga: un 1 % de escalado se ve como 2.6 mm en los 259, y solo como 1.0 mm
en los 100. Ademas no ocupa hoja, que a este tamano no sobra. Si la medida
no cuadra, la impresion se escalo: entonces se mide **un cuadro** y ese
numero va a ``charuco_square_size_mm``.

Imprimir sin escalar: en el dialogo de impresion, "Tamano real" o "100 %",
nunca "Ajustar a la pagina" ni "Encoger paginas grandes".
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from config.camera_config import CameraConfig  # noqa: E402

A4_MM = (210.0, 297.0)
MM_POR_PULGADA = 25.4

#: Pixeles por milimetro del raster que se incrusta. Con el lado del cuadro
#: en milimetros enteros esto da celdas de un numero entero de pixeles, que
#: es lo que evita que los bordes del marcador salgan con medio pixel gris.
#: 25 px/mm son 635 DPI: cada bit del marcador 6x6 mide mas de 90 px.
PX_POR_MM = 25

#: Margen minimo que se le exige a la hoja. Por debajo de esto la impresora
#: empieza a escalar por su cuenta, que es el defecto que este guion arregla.
MARGEN_MINIMO_MM = 10.0


def construir_raster(st, lado_mm: float) -> np.ndarray:
    """El tablero en pixeles, sin margen, con celdas de tamano entero."""
    adict = cv2.aruco.getPredefinedDictionary(
        getattr(cv2.aruco, st.charuco_dict_name))
    razon = st.charuco_marker_size_mm / st.charuco_square_size_mm
    if hasattr(cv2.aruco, "CharucoBoard"):
        board = cv2.aruco.CharucoBoard(
            (st.charuco_squares_x, st.charuco_squares_y),
            lado_mm, lado_mm * razon, adict)
    else:
        board = cv2.aruco.CharucoBoard_create(
            st.charuco_squares_x, st.charuco_squares_y,
            lado_mm, lado_mm * razon, adict)
    celda = int(round(lado_mm * PX_POR_MM))
    return board.generateImage(
        (st.charuco_squares_x * celda, st.charuco_squares_y * celda),
        marginSize=0, borderBits=1), celda


def main():
    cfg = CameraConfig()
    st = cfg.stereo
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lado", type=float, default=st.charuco_square_size_mm,
                    help="lado del cuadro en mm (por defecto, el de la "
                         "configuracion)")
    ap.add_argument("--salida", default=None)
    args = ap.parse_args()

    lado = args.lado
    ancho = st.charuco_squares_x * lado
    alto = st.charuco_squares_y * lado
    mx = (A4_MM[0] - ancho) / 2.0
    my_sup = (A4_MM[1] - alto) / 2.0
    if ancho >= A4_MM[0] or alto >= A4_MM[1]:
        raise SystemExit(
            f"el tablero mide {ancho:.1f} x {alto:.1f} mm y no entra en una "
            f"A4 de {A4_MM[0]:.0f} x {A4_MM[1]:.0f}. Usa --lado mas chico.")
    if mx < MARGEN_MINIMO_MM or my_sup < MARGEN_MINIMO_MM:
        # Aviso y no abortar. Esto empezo siendo un error, bajo la idea de
        # que la impresora solo encoge cuando el contenido no cabe. Medido
        # el 10 de diciembre de 2026 sobre dos impresiones de tamanos
        # distintos, la de Jose encoge SIEMPRE lo mismo, un 95.8 %: es
        # "ajustar al area imprimible", que no mira si hacia falta. Contra
        # eso la salida es pedir un tablero mas GRANDE a proposito para que
        # el encogimiento lo deje donde se quiere, que es justo lo que
        # tools/escala_tablero.py --objetivo calcula. Abortar aqui hacia
        # imposible seguir su consejo.
        print(f"aviso: margenes de {mx:.1f} y {my_sup:.1f} mm, por debajo "
              f"de {MARGEN_MINIMO_MM:.0f}.")
        print("  Si tu impresora encoge para ajustar al area imprimible, "
              "esto es a proposito")
        print("  y el tablero saldra mas chico en el papel. Si no, puede "
              "quedar cortado.")
        print("  Mide el tablero impreso de todas formas: es el unico dato "
              "que cuenta.")

    # El tablero se baja respecto del centro para dejar la cabecera en el
    # margen de arriba. Lo que se gana abajo no hace falta, y lo de arriba
    # son tres renglones de 6.5 a 8 pt.
    y0 = my_sup - 5.0

    raster, celda = construir_raster(st, lado)
    salida = args.salida or os.path.join(
        ROOT, f"charuco_{st.charuco_squares_x}x{st.charuco_squares_y}"
              f"_{lado:.0f}mm_A4.pdf")

    fig = plt.figure(figsize=(A4_MM[0] / MM_POR_PULGADA,
                              A4_MM[1] / MM_POR_PULGADA))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, A4_MM[0])
    ax.set_ylim(0, A4_MM[1])
    ax.set_aspect("equal")
    ax.axis("off")

    ax.imshow(raster, cmap="gray", vmin=0, vmax=255, interpolation="none",
              extent=(mx, mx + ancho, y0, y0 + alto), zorder=2)

    # Se probaron marcas de esquina en vectores, para medir entre lineas
    # finas en vez de entre bordes de cuadro negro, y se quitaron el 10 de
    # diciembre de 2026. Resuelven el error chico, la expansion de la tinta,
    # del orden de 0.1 mm en 259; el que manda es el de lectura con regla,
    # 0.5 mm, cinco veces mayor. Y a cambio dejaban sin contestar donde se
    # mide, si entre las puntas de las marcas o entre sus lineas, que son
    # 15 mm de diferencia. El borde del cuadro negro exterior ES la esquina
    # del tablero y no admite dos lecturas.

    marcador = lado * st.charuco_marker_size_mm / st.charuco_square_size_mm
    cx = A4_MM[0] / 2.0
    ax.text(cx, A4_MM[1] - 6.0,
            f"ChArUco {st.charuco_squares_x} x {st.charuco_squares_y}    "
            f"{st.charuco_dict_name}    cuadro {lado:.1f} mm    "
            f"marcador {marcador:.1f} mm",
            ha="center", va="top", fontsize=8)
    ax.text(cx, A4_MM[1] - 11.5,
            "Imprimir al 100 %, sin ajustar a la pagina. Ya impreso, borde "
            f"negro a borde negro, tiene que medir {ancho:.1f} x {alto:.1f} "
            f"mm. Mide tres veces y promedia.",
            ha="center", va="top", fontsize=6.5)
    ax.text(cx, A4_MM[1] - 15.5,
            "Si no mide eso, la impresion se escalo: pasa las dos medidas a "
            "tools/escala_tablero.py y te dice que poner en "
            "charuco_square_size_mm. Pegar sobre tapa rigida y plana.",
            ha="center", va="top", fontsize=6.5)

    with PdfPages(salida) as pdf:
        pdf.savefig(fig)
    plt.close(fig)

    print(f"escrito {os.path.relpath(salida, ROOT)}")
    print(f"  tablero {ancho:.1f} x {alto:.1f} mm, margenes "
          f"{mx:.1f} mm a los lados y {my_sup:.1f} mm arriba")
    print(f"  celda del raster {celda} px, {PX_POR_MM * MM_POR_PULGADA:.0f} DPI")
    print(f"  cuadro {lado:.1f} mm, que es lo que ya dice "
          f"charuco_square_size_mm")


if __name__ == "__main__":
    main()
