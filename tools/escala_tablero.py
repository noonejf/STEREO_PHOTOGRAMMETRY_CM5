#!/usr/bin/env python3
"""De lo que mide el tablero impreso al valor de charuco_square_size_mm.

    python tools/escala_tablero.py --ancho 177.6 --alto 247.6
    python tools/escala_tablero.py --alto 247.6 --aplicar
    python tools/escala_tablero.py --ancho 177.6 --alto 247.6 --objetivo 37

**Por que no basta con medir un cuadro.** ``charuco_square_size_mm`` es la
escala del mundo: un x % de error ahi es un x % en **cada** distancia que
devuelve el sistema. Midiendo un cuadro, el error de lectura entra entero;
midiendo el tablero de punta a punta entra dividido entre 7. Con la misma
regla y el mismo pulso, +-0.5 mm son 1.41 % midiendo un cuadro y 0.20 %
midiendo el alto: sobre un cable de 18 m, 254 mm contra 36 mm. Por eso el
PDF imprime cuanto tiene que medir el tablero entero y no cuanto mide un
cuadro, y por eso este guion prefiere ``--alto`` sobre ``--ancho`` cuando
discrepan, aunque use los dos.

**Y por que tambien mide la impresora.** Con el nominal del fichero y lo
medido en el papel sale el factor de escala del driver. Si ese factor sale
igual en dos impresiones de tamanos distintos, el driver esta haciendo
"ajustar al area imprimible", que encoge la hoja **siempre**, no solo cuando
el contenido no cabe. Eso cambia el consejo: no sirve de nada hacer el
tablero mas pequeno, hay que apagar el escalado en el dialogo de impresion,
o pedirle al PDF un lado mayor para que el encogimiento lo deje donde se
quiere (``--objetivo``).

``--aplicar`` escribe el valor en ``config/camera_settings.json``, que es el
que lee la aplicacion, y dice antes que habia.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AJUSTES = os.path.join(ROOT, "config", "camera_settings.json")

#: Largo de cable del experimento TV2, para traducir el error de escala a
#: milimetros que se entienden.
CABLE_MM = 18000.0


def ajuste(ancho, alto, nx, ny):
    """Lado del cuadro por minimos cuadrados sobre las medidas que haya.

    Pesa cada medida por su numero de cuadros, que es lo correcto: el alto
    lleva 7 y el ancho 5, asi que el alto aporta mas y debe aportar mas.
    """
    num = den = 0.0
    if ancho:
        num += nx * ancho
        den += nx * nx
    if alto:
        num += ny * alto
        den += ny * ny
    return num / den if den else None


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ancho", type=float, default=None,
                    help="ancho del tablero impreso, en mm (5 cuadros)")
    ap.add_argument("--alto", type=float, default=None,
                    help="alto del tablero impreso, en mm (7 cuadros). "
                         "Es la medida buena: 7 cuadros en vez de 5")
    ap.add_argument("--cuadro", type=float, default=None,
                    help="un cuadro suelto, en mm. Solo para comparar: no "
                         "se usa en el ajuste, porque es 7 veces peor")
    ap.add_argument("--nominal", type=float, default=37.0,
                    help="lado que dice el fichero que se imprimio")
    ap.add_argument("--error", type=float, default=0.5,
                    help="error de lectura que te concedes, en mm")
    ap.add_argument("--objetivo", type=float, default=None,
                    help="lado real que quieres conseguir: imprime el "
                         "--lado que hay que pedirle al PDF para que, con "
                         "el escalado medido, acabe ahi")
    ap.add_argument("--nx", type=int, default=5)
    ap.add_argument("--ny", type=int, default=7)
    ap.add_argument("--aplicar", action="store_true",
                    help="escribir el resultado en config/camera_settings.json")
    args = ap.parse_args()

    if not args.ancho and not args.alto:
        ap.error("hace falta --ancho, --alto o los dos")

    s = ajuste(args.ancho, args.alto, args.nx, args.ny)
    print(f"lado del cuadro: {s:.3f} mm")

    if args.ancho and args.alto:
        sx, sy = args.ancho / args.nx, args.alto / args.ny
        dif = abs(sx - sy) / s * 100
        print(f"  por el ancho {sx:.3f} mm, por el alto {sy:.3f} mm, "
              f"discrepan {dif:.2f} %")
        if dif > 0.3:
            print(f"  OJO: {dif:.2f} % de diferencia entre los dos ejes. O es")
            print("  error de lectura, o la impresora escala distinto en X "
                  "que en Y.")
            print("  Lo segundo seria un tablero que no es cuadrado, y eso "
                  "ninguna")
            print("  calibracion lo absorbe: ChArUco supone cuadrados "
                  "cuadrados.")
            print("  Para saberlo: mide las dos otra vez, tres veces cada "
                  "una.")
    if args.cuadro:
        print(f"  el cuadro suelto que mediste, {args.cuadro:.2f} mm, "
              f"difiere {abs(args.cuadro - s) / s * 100:.2f} % del ajuste")

    rel = (args.error / max(args.ny if args.alto else args.nx, 1)) / s
    print(f"\nincertidumbre con +-{args.error} mm de lectura: {rel * 100:.2f} %"
          f" de escala, {rel * CABLE_MM:.0f} mm sobre un cable de 18 m")
    solo = args.error / s
    print(f"  (midiendo UN cuadro con el mismo pulso seria {solo * 100:.2f} %"
          f", {solo * CABLE_MM:.0f} mm: por eso se mide el tablero entero)")

    escala = s / args.nominal
    print(f"\nla impresora: nominal {args.nominal:.3f} -> {s:.3f}, "
          f"escala {escala:.4f} ({(escala - 1) * 100:+.1f} %)")
    if abs(escala - 1) > 0.005:
        print("  Imprime 'Tamano real' o 'Escala 100 %', NO 'Ajustar a la "
              "pagina'.")
        print(f"  Si el driver no obedece, el escalado es constante y se "
              f"puede compensar.")
    if args.objetivo:
        print(f"\npara que salga {args.objetivo:.1f} mm reales con esta "
              f"impresora:")
        w = args.nx * args.objetivo / escala
        h = args.ny * args.objetivo / escala
        print(f"  python tools/tablero_charuco_pdf.py "
              f"--lado {args.objetivo / escala:.2f}")
        print(f"  el PDF llevara el tablero a {w:.1f} x {h:.1f} mm, y al "
              f"encogerlo tu impresora")
        print(f"  quedara en {args.nx * args.objetivo:.1f} x "
              f"{args.ny * args.objetivo:.1f} mm sobre el papel.")
        print(f"  Comprueba igual que ha salido asi, y vuelve aqui si no: "
              f"esto depende de que")
        print(f"  el driver siga escalando lo mismo, que es una suposicion "
              f"con dos medidas detras.")

    if args.aplicar:
        with open(AJUSTES, encoding="utf-8") as f:
            datos = json.load(f)
        viejo = datos.setdefault("stereo", {}).get("charuco_square_size_mm")
        datos["stereo"]["charuco_square_size_mm"] = round(s, 3)
        datos["stereo"]["charuco_marker_size_mm"] = round(s * 0.8, 3)
        with open(AJUSTES, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=2, ensure_ascii=False)
        print(f"\nescrito en config/camera_settings.json")
        print(f"  charuco_square_size_mm: {viejo} -> {round(s, 3)}")
        print(f"  charuco_marker_size_mm: -> {round(s * 0.8, 3)}")
        print("  Esto cambia la escala de TODO lo que se mida a partir de "
              "ahora.")
        print("  Hay que recalibrar: una calibracion vieja lleva dentro el "
              "valor con el que se hizo.")
    else:
        print(f"\npara fijarlo: anade --aplicar "
              f"(escribe {round(s, 3)} en config/camera_settings.json)")


if __name__ == "__main__":
    main()
