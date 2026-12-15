"""
Elegir, de una rafaga larga con el tablero, los pares que sirven para calibrar.

La calibracion se hacia con fotos sueltas y se media con rafagas, y las dos
vias no dan la misma geometria (ver CLAUDE.md, "A burst frame and a single
photo do not share a geometry"). Calibrar con una rafaga quita ese problema de
raiz: el tablero se fotografia por la misma via que el cordon.

Una rafaga de calibracion son cientos de pares, casi todos inutiles: el
tablero viajando de una pose a la siguiente. Este script los recorre y se
queda con unos pocos, en cuatro pasos:

1. **Detecta** el tablero en las dos camaras de cada par.
2. **Descarta los movidos.** El IMX477 lee fila por fila, asi que un tablero
   en movimiento sale deformado ademas de borroso, y eso sesga la calibracion
   sin avisar. Un par se da por quieto cuando sus esquinas se mueven menos de
   ``--max-mov`` pixeles respecto del par anterior Y del siguiente.
3. **Agrupa las paradas.** Los pares quietos consecutivos son la misma pose;
   de cada parada se queda solo el mas nitido.
4. **Reparte.** De las paradas elige ``--n`` por muestreo del punto mas
   lejano sobre inclinacion, direccion de la inclinacion, posicion en el
   cuadro, giro y distancia, que es lo contrario de quedarse con las N
   primeras: cada par nuevo es el mas distinto de los que ya estan.

Escribe una carpeta de sesion con el formato de siempre
(``left_000.jpg``, ``right_000.jpg``) mas ``seleccion.csv``, y no calibra ni
toca la calibracion activa.

Uso:
    python tools/elegir_rafaga_calibracion.py stereo_20261216_101500
    python tools/elegir_rafaga_calibracion.py stereo_A stereo_B --n 40
    python tools/elegir_rafaga_calibracion.py stereo_A --seco     # solo el informe
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from camera.calibration_guidance import (  # noqa: E402
    analyze_pose, board_corners, tenengrad)
from camera.guided_session import DEFAULT_TILT_BINS  # noqa: E402
from tools.analyze_calibration_sessions import (  # noqa: E402
    build_board, detect, guess_intrinsics)

#: La deteccion se hace a media resolucion: cuatro veces mas rapida, y aqui
#: solo decide que pares se copian. El calibrador vuelve a detectar a
#: resolucion completa sobre los elegidos.
ESCALA = 0.5


def _analizar(ruta: Path, board, adict, obj: np.ndarray) -> Optional[Dict]:
    """Una imagen: esquinas (en pixeles de la foto completa), nitidez y pose."""
    gris = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
    if gris is None:
        return None
    alto, ancho = gris.shape
    chico = cv2.resize(gris, None, fx=ESCALA, fy=ESCALA,
                       interpolation=cv2.INTER_AREA)
    # Un detector por llamada: CharucoDetector no es seguro entre hilos.
    detector = (cv2.aruco.CharucoDetector(board)
                if hasattr(cv2.aruco, "CharucoDetector") else None)
    esq, ids = detect(chico, board, detector, adict)
    if ids is None or len(ids) < 6:
        return {"n": 0, "tam": (ancho, alto)}
    pts = esq.reshape(-1, 2).astype(np.float64)
    ids = ids.ravel()
    x0, y0 = np.floor(pts.min(0)).astype(int)
    x1, y1 = np.ceil(pts.max(0)).astype(int)
    roi = chico[max(y0, 0):y1, max(x0, 0):x1]
    K = guess_intrinsics(chico.shape[1], chico.shape[0])
    ok, rvec, tvec = cv2.solvePnP(obj[ids], pts, K, None)
    if not ok:
        return {"n": 0, "tam": (ancho, alto)}
    pose = analyze_pose(rvec, tvec)
    R, _ = cv2.Rodrigues(rvec)
    normal = R[:, 2] * (-1.0 if R[2, 2] > 0 else 1.0)   # hacia la camara
    return {
        "n": int(len(ids)), "ids": ids, "pts": pts / ESCALA,
        "tam": (ancho, alto),
        "nitidez": tenengrad(roi),
        "quemado": float(np.mean(roi >= 250)) if roi.size else 0.0,
        "tilt": pose.tilt_deg, "giro": pose.inplane_deg,
        "dist": pose.distance_mm, "normal": normal,   # el tablero va en metros
        "centro": pts.mean(0) / np.array(chico.shape[::-1], float),
    }


def _movimiento(a: Dict, b: Dict) -> Optional[float]:
    """Mediana del desplazamiento de las esquinas comunes, en px de foto."""
    if not a or not b or a["n"] == 0 or b["n"] == 0:
        return None
    _, ia, ib = np.intersect1d(a["ids"], b["ids"], return_indices=True)
    if len(ia) < 4:
        return None
    return float(np.median(np.linalg.norm(a["pts"][ia] - b["pts"][ib], axis=1)))


def _rasgos(p: Dict) -> np.ndarray:
    """El vector sobre el que se reparte. Cada termino va escalado para que
    'muy distinto' valga del orden de 1 en todos."""
    n = p["L"]["normal"]
    giro = np.radians(2.0 * p["L"]["giro"])        # el giro es modulo 180
    return np.array([
        n[0] / 0.5, n[1] / 0.5,                    # inclinacion y hacia donde
        (p["L"]["centro"][0] - 0.5) / 0.3,         # posicion en el cuadro
        (p["L"]["centro"][1] - 0.5) / 0.3,
        np.log(p["L"]["dist"]) / 0.4,              # distancia, en razon
        0.4 * np.cos(giro), 0.4 * np.sin(giro),
    ])


def _repartir(cands: List[Dict], n: int) -> List[Dict]:
    """Muestreo del punto mas lejano, sembrado con el par mas nitido."""
    if len(cands) <= n:
        return list(cands)
    F = np.array([_rasgos(c) for c in cands])
    elegido = [int(np.argmax([c["nitidez"] for c in cands]))]
    d = np.linalg.norm(F - F[elegido[0]], axis=1)
    while len(elegido) < n:
        i = int(np.argmax(d))
        elegido.append(i)
        d = np.minimum(d, np.linalg.norm(F - F[i], axis=1))
    return [cands[i] for i in sorted(elegido)]


def _rejilla(cands: List[Dict], lado: str) -> str:
    """Donde cayeron las esquinas, en una rejilla 3x3 del cuadro."""
    g = np.zeros((3, 3), int)
    for c in cands:
        w, h = c[lado]["tam"]
        ix = np.clip((c[lado]["pts"][:, 0] / w * 3).astype(int), 0, 2)
        iy = np.clip((c[lado]["pts"][:, 1] / h * 3).astype(int), 0, 2)
        np.add.at(g, (iy, ix), 1)
    return "\n".join("      " + " ".join(f"{v:5d}" for v in fila) for fila in g)


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rafagas", nargs="+",
                    help="prefijo de cada tanda, sin el _0001 final")
    ap.add_argument("--capturas", default=str(ROOT / "data" / "captures"))
    ap.add_argument("--salida", default=None,
                    help="carpeta de sesion; por defecto "
                         "data/calibration/calibration_<fecha>_rafaga")
    ap.add_argument("--n", type=int, default=40, help="pares a conservar")
    ap.add_argument("--max-mov", type=float, default=2.0,
                    help="px de foto completa entre pares vecinos")
    ap.add_argument("--min-esquinas", type=int, default=12,
                    help="esquinas comunes a las dos camaras, de 24")
    ap.add_argument("--hilos", type=int, default=6)
    ap.add_argument("--seco", action="store_true",
                    help="informa y no copia nada")
    a = ap.parse_args()

    board, _, adict = build_board()
    obj = board_corners(board).astype(np.float64)
    cap = Path(a.capturas)

    pares: List[Dict] = []
    for pref in a.rafagas:
        carpetas = sorted(p for p in cap.glob(pref + "_*")
                          if p.is_dir() and (p / "left.jpg").exists()
                          and (p / "right.jpg").exists())
        if not carpetas:
            print(f"sin pares para {pref} en {cap}")
        for k, c in enumerate(carpetas):
            pares.append({"tanda": pref, "k": k, "dir": c})
    if not pares:
        return 1

    t0 = time.time()
    print(f"{len(pares)} pares, detectando el tablero a "
          f"{ESCALA:g}x con {a.hilos} hilos...")
    with ThreadPoolExecutor(a.hilos) as ex:
        L = list(ex.map(lambda p: _analizar(p["dir"] / "left.jpg", board, adict, obj), pares))
        R = list(ex.map(lambda p: _analizar(p["dir"] / "right.jpg", board, adict, obj), pares))
    for p, l, r in zip(pares, L, R):
        p["L"], p["R"] = l, r
    print(f"   {time.time() - t0:.0f} s")

    # --- por que se cae cada par
    cuenta: Dict[str, int] = {}
    for i, p in enumerate(pares):
        l, r = p["L"], p["R"]
        motivo = None
        if not l or not r or l["n"] == 0 or r["n"] == 0:
            motivo = "sin tablero en alguna camara"
        else:
            comunes = len(np.intersect1d(l["ids"], r["ids"]))
            p["comunes"] = comunes
            p["nitidez"] = min(l["nitidez"], r["nitidez"])
            vecinos = [q for q in (pares[i - 1] if i else None,
                                   pares[i + 1] if i + 1 < len(pares) else None)
                       if q is not None and q["tanda"] == p["tanda"]]
            movs = [m for q in vecinos for s in "LR"
                    for m in [_movimiento(p[s], q[s])] if m is not None]
            # Sin ningun vecino con tablero no se puede afirmar que este quieto.
            p["mov"] = max(movs) if movs else None
            if comunes < a.min_esquinas:
                motivo = f"menos de {a.min_esquinas} esquinas comunes"
            elif max(l["quemado"], r["quemado"]) > 0.02:
                motivo = "tablero quemado"
            elif p["mov"] is None:
                motivo = "sin vecino para medir el movimiento"
            elif p["mov"] > a.max_mov:
                motivo = "en movimiento"
        p["motivo"] = motivo
        cuenta[motivo or "quieto y legible"] = cuenta.get(motivo or "quieto y legible", 0) + 1

    print("\nPor que se queda o se cae cada par:")
    for k, v in sorted(cuenta.items(), key=lambda kv: -kv[1]):
        print(f"   {v:5d}  {k}")

    # --- paradas: tramos consecutivos de pares quietos
    paradas: List[List[Dict]] = []
    for i, p in enumerate(pares):
        if p["motivo"]:
            continue
        ant = pares[i - 1] if i else None
        if (paradas and ant is not None and ant["motivo"] is None
                and ant["tanda"] == p["tanda"]):
            paradas[-1].append(p)
        else:
            paradas.append([p])
    cands = [max(g, key=lambda q: q["nitidez"]) for g in paradas]
    for c, g in zip(cands, paradas):
        c["parada"] = len(g)
    print(f"\n{len(paradas)} paradas (poses en las que el tablero estuvo quieto)")
    if not cands:
        print("Ningun par sirve. Si el tablero aparece pero todo sale 'en "
              "movimiento', hay que parar uno o dos segundos en cada pose.")
        return 1

    sel = _repartir(cands, a.n)
    print(f"{len(sel)} pares elegidos de {len(cands)} candidatos\n")

    # --- que cubre la seleccion
    tilts = np.array([c["L"]["tilt"] for c in sel])
    print("Inclinacion del tablero:")
    flojo = False
    for lo, hi, nombre in DEFAULT_TILT_BINS:
        k = int(((tilts >= lo) & (tilts < hi)).sum())
        aviso = "" if k >= 3 else "   <-- faltan, se piden 3"
        flojo |= k < 3
        print(f"   {lo:4.0f} a {hi:2.0f} grados: {k:3d}  ({nombre}){aviso}")
    fuera = int((tilts >= DEFAULT_TILT_BINS[-1][1]).sum())
    if fuera:
        print(f"   mas de {DEFAULT_TILT_BINS[-1][1]:.0f} grados: {fuera:3d}")
    dist = np.array([c["L"]["dist"] for c in sel])
    print(f"Distancia aproximada: {dist.min():.2f} a {dist.max():.2f} m")
    for lado, nombre in (("L", "izquierda"), ("R", "derecha")):
        print(f"Esquinas por zona del cuadro, camara {nombre}:")
        print(_rejilla(sel, lado))
    if flojo:
        print("\nAVISO: con el tablero casi de frente la focal no se puede "
              "recuperar. Faltan poses inclinadas; conviene otra tanda.")

    if a.seco:
        return 0

    salida = Path(a.salida) if a.salida else (
        ROOT / "data" / "calibration"
        / f"calibration_{time.strftime('%Y%m%d_%H%M%S')}_rafaga")
    if salida.exists() and any(salida.iterdir()):
        print(f"\n{salida} ya existe y no esta vacia; no se escribe nada.")
        return 1
    salida.mkdir(parents=True, exist_ok=True)
    with open(salida / "seleccion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["indice", "origen", "esquinas_comunes", "tilt_grados",
                    "giro_grados", "distancia_m", "mov_px", "nitidez",
                    "pares_en_la_parada"])
        for i, c in enumerate(sel):
            shutil.copy2(c["dir"] / "left.jpg", salida / f"left_{i:03d}.jpg")
            shutil.copy2(c["dir"] / "right.jpg", salida / f"right_{i:03d}.jpg")
            w.writerow([i, c["dir"].name, c["comunes"],
                        f"{c['L']['tilt']:.1f}", f"{c['L']['giro']:.1f}",
                        f"{c['L']['dist']:.2f}", f"{c['mov']:.2f}",
                        f"{c['nitidez']:.0f}", c["parada"]])
    print(f"\nSesion escrita en {salida}")
    print("No se calibro nada y la calibracion activa no se toco.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
