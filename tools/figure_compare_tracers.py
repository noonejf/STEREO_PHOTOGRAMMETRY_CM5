"""Side-by-side figure: the same mask traced by each tracer, against the truth.

    python3 tools/figure_compare_tracers.py out.png --seeds 50017 50023 50001

The drawing order is the point of this file. An earlier version put the
true centreline in a grey close to the mask's own grey, which made it
invisible, and the figure then looked like an argument about which
coloured line was prettier. Here the truth is drawn **thick and underneath**
and the traced path **thin and on top**, so what is read directly off the
image is the one thing that matters: which parts of the true cable the
tracer missed. Anything blue left showing is cable the tracer did not
cover; any colour off the blue is cable it invented.

The endpoints are drawn twice, hollow for the true ends and filled for the
ones the detector found, because a tracer handed the wrong seed is being
blamed for someone else's mistake.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import sys
from pathlib import Path

import cv2
import numpy as np

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import synthetic  # noqa: F401,E402
from synthetic import generate  # noqa: E402
from synthetic.evaluate import path_agreement, parametric_agreement  # noqa: E402
from processing.endpoint_detector import EndpointDetector  # noqa: E402
from processing.smart_wire_tracker import SmartWireTracker  # noqa: E402
from processing import graph_tracer as grt  # noqa: E402

PANEL_W, PANEL_H = 560, 560
TRUTH = (210, 130, 40)        # azul, el camino verdadero
SMART = (60, 140, 255)
GRAPH = (90, 240, 90)

# Cabecera del panel y tamano de letra. Son variables y no constantes
# porque --disposicion columnas los agranda: la misma figura en filas mide
# 1123x1828, y metida a lo alto de una lamina 16:9 la letra sale a 5 pt.
CABECERA = 60
LINEAS = (24, 46)             # linea base de cada renglon de la cabecera
F_TITULO = 0.62
F_CIFRAS = (0.48,)            # un tamano por renglon de cifras
GROSOR = (1,)


def panel(mask, gt, path, det, true_ends, colour, title, scores, radius):
    h, w = mask.shape[:2]
    img = np.zeros((h, w, 3), np.uint8)
    img[mask > 127] = (46, 46, 46)
    pts = np.round(np.asarray(gt, float)).astype(int)
    pts[:, 0] = np.clip(pts[:, 0], 0, w - 1)
    pts[:, 1] = np.clip(pts[:, 1], 0, h - 1)
    thick = max(5, int(round(2.0 * radius)))
    cv2.polylines(img, [pts.reshape(-1, 1, 2)], False, TRUTH, thick)
    if path:
        # Coloured by progress along the trace, dark at the start and
        # bright at the end, because a flat colour cannot show the thing
        # that matters here. Two traces that cover the same cable look
        # identical when drawn in one colour, and one of them can be
        # walking the cable in a scrambled order, which scores a perfect
        # F1 and makes stage 5 pair the point at i% of the left path with
        # the wrong point on the right. With the gradient, a trace in
        # order flows smoothly from dark to bright along the cord, and a
        # scrambled one shows bright next to dark.
        pa = np.asarray(path, np.int32)
        n = len(pa)
        for i in range(n - 1):
            t = i / max(n - 2, 1)
            c = tuple(int(40 + (v - 40) * (0.25 + 0.75 * t)) for v in colour)
            cv2.line(img, tuple(pa[i]), tuple(pa[i + 1]), c, 2)
    for e in true_ends:
        cv2.circle(img, (int(e[0]), int(e[1])), 11, (255, 255, 255), 2)
    for e in det:
        cv2.circle(img, (int(e[0]), int(e[1])), 6, (0, 220, 255), -1)

    ys, xs = np.nonzero(mask > 127)
    pad = 26
    crop = img[max(0, ys.min() - pad):ys.max() + pad,
               max(0, xs.min() - pad):xs.max() + pad]
    ch, cw = crop.shape[:2]
    s = min(PANEL_W / cw, (PANEL_H - CABECERA) / ch)
    crop = cv2.resize(crop, (int(cw * s), int(ch * s)),
                      interpolation=cv2.INTER_AREA)
    out = np.zeros((PANEL_H, PANEL_W, 3), np.uint8)
    oy = CABECERA + ((PANEL_H - CABECERA) - crop.shape[0]) // 2
    ox = (PANEL_W - crop.shape[1]) // 2
    out[oy:oy + crop.shape[0], ox:ox + crop.shape[1]] = crop
    cv2.putText(out, title, (12, LINEAS[0]),
                cv2.FONT_HERSHEY_SIMPLEX, F_TITULO, colour, 2)
    for i, (linea, f, g) in enumerate(zip(scores, F_CIFRAS, GROSOR)):
        cv2.putText(out, linea, (12, LINEAS[1 + i]),
                    cv2.FONT_HERSHEY_SIMPLEX, f, (235, 235, 235), g)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--seeds", type=int, nargs="+",
                    default=[50017, 50023, 50001])
    ap.add_argument("--size", type=int, nargs=2, default=(960, 720))
    ap.add_argument("--disposicion", choices=("filas", "columnas"),
                    default="filas",
                    help="filas: una escena por fila, retrato, para leer en "
                         "pantalla. columnas: una escena por columna, "
                         "apaisada y con la letra mas grande, para una "
                         "lamina 16:9")
    args = ap.parse_args(argv)

    global CABECERA, LINEAS, F_TITULO, F_CIFRAS, GROSOR
    ancha = args.disposicion == "columnas"
    if ancha:
        # Proyectado, un panel mide dos pulgadas y media de ancho, asi que
        # la cifra que se lee de lejos tiene que ocupar su buena parte. Va
        # sola en su renglon y grande; el orden y el F1 debajo y pequenos.
        CABECERA, LINEAS = 150, (34, 84, 128)
        F_TITULO, F_CIFRAS, GROSOR = 1.05, (1.45, 0.82), (3, 2)

    rows = []
    for seed in args.seeds:
        mask, xy, meta, _ = generate.make_path_scene(seed, tuple(args.size))
        h, w = mask.shape[:2]
        r = float(meta.get("base_radius_px", 6.0))
        true_ends = [np.asarray(xy[0], float), np.asarray(xy[-1], float)]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            a, b = EndpointDetector(mask, side="left").detect_endpoints(
                "skeleton", save_debug=False)
            trk = SmartWireTracker(mask, a, b)
            trk.track_wire(max_iterations=3000)
        gp, _ = grt.trace(mask, a, b, wire_radius=r)

        A, B = np.asarray(a, float), np.asarray(b, float)
        e_err = min(np.linalg.norm(A - true_ends[0]) + np.linalg.norm(B - true_ends[1]),
                    np.linalg.norm(A - true_ends[1]) + np.linalg.norm(B - true_ends[0])) / 2

        s_a = path_agreement(trk.path, xy, (w, h), r)
        g_a = path_agreement(gp or [], xy, (w, h), r)
        s_p = parametric_agreement(trk.path, xy, (w, h), r)
        g_p = parametric_agreement(gp or [], xy, (w, h), r)

        def fmt(d, q):
            if ancha:
                return (f"cubre {100*d['recall']:.0f}%",
                        f"en orden {100*q['order']:.0f}%   F1 "
                        f"{100*d['f1']:.0f}")
            return (f"cubre {100*d['recall']:.0f}%   EN ORDEN "
                    f"{100*q['order']:.0f}%   F1 {100*d['f1']:.1f}",)
        left = panel(mask, xy, trk.path, [a, b], true_ends, SMART,
                     "SmartWireTracker", fmt(s_a, s_p), r)
        right = panel(mask, xy, gp, [a, b], true_ends, GRAPH,
                      "graph_tracer", fmt(g_a, g_p), r)
        if ancha:
            # El rotulo de la escena tiene que caber en un panel y no en
            # dos, asi que aqui va sin el numero de semilla.
            tag = np.zeros((52, PANEL_W, 3), np.uint8)
            cv2.putText(tag, f"{meta['shape']}   extremos a {e_err:.0f} px",
                        (12, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.95,
                        (255, 255, 255), 2)
            sep = np.full((4, PANEL_W, 3), 40, np.uint8)
            rows.append(np.vstack([tag, left, sep, right]))
        else:
            sep = np.full((PANEL_H, 3, 3), 40, np.uint8)
            band = np.hstack([left, sep, right])
            tag = np.zeros((30, band.shape[1], 3), np.uint8)
            cv2.putText(tag, f"{meta['shape']}  seed {seed}   "
                             f"error de los extremos detectados: {e_err:.0f} px",
                        (12, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (255, 255, 255), 1)
            rows.append(np.vstack([tag, band]))
        print(f"{meta['shape']:<9} seed {seed}  ends {e_err:5.1f} px  "
              f"smart F1 {100*s_a['f1']:5.1f} orden {100*s_p['order']:5.1f}  "
              f"grafo F1 {100*g_a['f1']:5.1f} orden {100*g_p['order']:5.1f}",
              flush=True)

    if ancha:
        sep = np.full((rows[0].shape[0], 6, 3), 20, np.uint8)
        cuerpo = rows[0]
        for r_ in rows[1:]:
            cuerpo = np.hstack([cuerpo, sep, r_])
        legend = np.zeros((66, cuerpo.shape[1], 3), np.uint8)
        for i, linea in enumerate(
                ("azul grueso = el cable de verdad      linea fina = por "
                 "donde fue el algoritmo, OSCURA donde empieza y CLARA "
                 "donde acaba",
                 "circulo = extremo real      punto = extremo que encontro "
                 "el detector")):
            cv2.putText(legend, linea, (12, 26 + 30 * i),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.58, (200, 200, 200), 1)
        fig = np.vstack([cuerpo, np.full((8, cuerpo.shape[1], 3), 20,
                                         np.uint8), legend])
    else:
        legend = np.zeros((34, rows[0].shape[1], 3), np.uint8)
        cv2.putText(legend, "azul grueso = hilo verdadero    linea fina = lo trazado, "
                            "OSCURO donde empieza y CLARO donde acaba    "
                            "circulo = extremo real    punto = extremo detectado",
                    (12, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (200, 200, 200), 1)
        gap = np.full((8, rows[0].shape[1], 3), 20, np.uint8)
        fig = legend
        for r_ in rows:
            fig = np.vstack([fig, gap, r_])
    cv2.imwrite(args.out, fig)
    print("escrito", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
