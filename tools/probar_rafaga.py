#!/usr/bin/env python3
"""Mide cuan rapido se pueden tomar fotos consecutivas. En la Raspberry.

    python3 tools/probar_rafaga.py                 # el barrido, en la Pi
    python3 tools/probar_rafaga.py --seco          # solo imprime comandos
    python3 tools/probar_rafaga.py --fps 2 5 10 --pares 20

**Por que existe.** La pregunta "cuantos pares por segundo puedo sacar a
4056x3040" no tiene respuesta en ninguna hoja de datos util: depende del modo
del sensor, del codificador MJPEG, de la tarjeta y de la carga. Estimarla
aqui seria inventar. Esto la mide: pide un ritmo, cuenta lo que llega y dice
los dos numeros juntos, porque la diferencia entre lo pedido y lo logrado es
justamente el dato.

Deja las tandas en ``data/captures`` como pares normales. Si solo querias la
medida, borralas despues con el visor de la aplicacion.

``--seco`` no toca la camara y sirve en Windows: imprime los comandos
exactos que se lanzarian, que es lo unico de esto revisable sin la Pi.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from camera.burst_capture import (  # noqa: E402
    AjustesRafaga, RODAJE_SYNC, RafagaEstereo, construir_cmd,
)
from config.camera_config import CameraConfig  # noqa: E402


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fps", type=float, nargs="+", default=[1, 2, 5, 10],
                    help="ritmos a pedir, en fotogramas por segundo")
    ap.add_argument("--pares", type=int, default=15,
                    help="pares que guarda cada tanda")
    ap.add_argument("--calidad", type=int, default=95)
    ap.add_argument("--shutter", type=int, default=0,
                    help="obturador en us. 0 deja el AE suelto, que para "
                         "medir ritmo esta bien y para medir el hilo no")
    ap.add_argument("--ganancia", type=float, default=0.0)
    ap.add_argument("--sin-sync", action="store_true",
                    help="no sincronizar: quita el rodaje y es mas rapido, "
                         "a cambio de que los dos disparos no coincidan")
    ap.add_argument("--borrar", action="store_true",
                    help="borrar las tandas al terminar, si solo quieres la "
                         "medida y no las fotos")
    ap.add_argument("--seco", action="store_true",
                    help="imprimir los comandos y no disparar")
    args = ap.parse_args()

    cfg = CameraConfig()
    sincro = not args.sin_sync

    if args.seco:
        print("Comandos que se lanzarian (el cliente primero):\n")
        for fps in args.fps:
            aj = AjustesRafaga(n_pares=args.pares, fps=fps,
                               calidad=args.calidad, sincronizar=sincro,
                               shutter_us=args.shutter,
                               ganancia=args.ganancia)
            n = args.pares + (RODAJE_SYNC if sincro else 0)
            print(f"--- {fps:g} fps, {n} fotogramas pedidos ---")
            for cam, rol in ((1, "client"), (0, "server")):
                ajustes = cfg.left_camera if cam == 0 else cfg.right_camera
                print(" ".join(construir_cmd(
                    ajustes, cam, f"/tmp/cam{cam}_%05d.jpg", n, aj,
                    rol if sincro else None)))
            for a in aj.avisos():
                print(f"  aviso: {a}")
            print()
        return

    print(f"{'pedido':>8} {'logrado':>9} {'ms/par':>8} {'pares':>6} "
          f"{'segundos':>9}  crudos")
    print("-" * 64)
    filas = []
    for fps in args.fps:
        aj = AjustesRafaga(n_pares=args.pares, fps=fps,
                           calidad=args.calidad, sincronizar=sincro,
                           shutter_us=args.shutter, ganancia=args.ganancia)
        r = RafagaEstereo(cfg).correr(aj)
        if not r.ok:
            print(f"{fps:>7.1f}  FALLO: {r.error}")
            continue
        filas.append((fps, r))
        print(f"{fps:>7.1f}  {r.fps_medido:>8.2f} "
              f"{1000.0 / r.fps_medido:>8.0f} {len(r.pares):>6} "
              f"{r.segundos:>9.1f}  {r.crudos_por_camara}")
        if args.borrar:
            for p in r.pares:
                shutil.rmtree(p, ignore_errors=True)
        time.sleep(1.0)

    if filas:
        mejor = max(filas, key=lambda f: f[1].fps_medido)
        print()
        print(f"techo medido: {mejor[1].fps_medido:.2f} pares/s "
              f"({1000.0 / mejor[1].fps_medido:.0f} ms entre pares), "
              f"pidiendo {mejor[0]:g} fps")
        print("Si el logrado deja de subir cuando el pedido sube, ahi esta "
              "el techo real del sensor mas el codificador.")
        print("Para comparar contra el modo de una foto por proceso: ese "
              "paga el arranque de libcamera-jpeg y el -t 2000 de AE en "
              "CADA disparo.")


if __name__ == "__main__":
    main()
