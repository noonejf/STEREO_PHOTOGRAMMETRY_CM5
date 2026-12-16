"""Ajusta lo que la sesion TV2 del 11 de diciembre NO midio, contra lo que si.

Escribe ``SIMULATION/experimentos/tv2_real_11dic/escena.json``, que es lo
que ``SIMULATION/render_tv2_real.py`` renderiza. Dos ajustes independientes:

1. **Focos, contra el fotometro.** La sesion midio 20 lecturas de lux sobre
   el cordon tenso, pero no la potencia de los focos, ni su reflector, ni a
   donde apuntaba cada uno. Aqui se buscan la intensidad en el eje de cada
   foco, un cono comun (``spot_size`` y ``spot_blend`` de Blender), el punto
   del cordon al que apunta cada uno y la posicion de la bandera del primer
   foco, de modo que el perfil simulado reproduzca el medido. Se corre en
   cuatro variantes para poder decir que hizo falta: intensidad comun o por
   foco, y con o sin las lecturas de 0, 18 y 19 m dentro del ajuste.

2. **Cordon y par, contra el cuadro izquierdo real.** La holgura del cordon
   en cada posicion no se midio, y la guinada y el cabeceo del par solo se
   conocen "menores a un grado". Se ajustan a la traza del cordon en el
   cuadro izquierdo. La altura del poste queda fija en 1.55 m, que es lo
   medido, y lo que eso no explica se reporta como desacuerdo.

    venv/Scripts/python tools/tv2_real_ajustar.py

El modelo de luz es ``tv2_real_modelo.lux``: directo, sin piso. El render de
sonda mide despues cuanto agrega el piso brillante, y
``tools/tv2_real_comparar.py --reescalar`` corrige la intensidad por ese
factor.
"""

import json
import math
import os
import sys

import cv2
import numpy as np
from scipy.optimize import least_squares

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SIMULATION"))
import tv2_real_modelo as M  # noqa: E402

MED = np.array(M.LUX_MEDIDO, float)

#: Punta del poste en el cuadro izquierdo, marcada a mano sobre un recorte
#: ampliado tres veces. En izq1 e izq2 lo que se ve es el extremo ALTO DEL
#: CORDON ILUMINADO, que puede no ser la punta del poste; en der el cordon
#: no se ve cerca del poste y lo marcado es la punta del pie.
POSTE_PX = {"tenso": (1893, 1548), "izq1": (1584, 1578),
            "izq2": (792, 1607), "der": (3240, 1540)}

#: Donde buscar el cordon en cada cuadro: (col0, col1, fila0, fila1).
ROI = {"tenso": (1880, 4056, 1500, 1700), "izq1": (1570, 4056, 1570, 2200),
       "izq2": (780, 4056, 1600, 2450), "der": (3270, 4056, 1900, 2200)}

#: Puntos del gancho final del cordon tenso, que el umbral no alcanza,
#: leidos del mismo recorte ampliado.
EXTRA = {"tenso": [(1905, 1590), (1945, 1615), (1985, 1625)]}

#: Lo que no sale de ningun ajuste numerico de este archivo. Los tres
#: valores del piso y la exposicion se fijaron comparando un render de
#: prueba con el cuadro real tenso; ver RESULTADOS.md.
APARIENCIA = dict(albedo_sala=0.02, piso_albedo=0.006, piso_rugosidad=0.22,
                  pared_gris_albedo=0.45)


# ------------------------------------------------------------------ focos

def _escena_focos(p, por_foco):
    if por_foco:
        cd, q = list(p[:5] * 1e5), p[5:]
    else:
        cd, q = [p[0] * 1e5] * 5, p[1:]
    d = M.BANDERA["distancia_m"]
    return dict(candela=cd, spot_size_deg=float(q[0]), spot_blend=float(q[1]),
                apunte_dy_m=[float(v) for v in q[2:7]],
                bandera_dist_m=[float(q[7]), d, d, d, d],
                bandera_lateral_m=[float(q[8]), 0.0, 0.0, 0.0, 0.0])


def ajustar_focos(por_foco, idx, semillas=6, x0=None):
    def res(p):
        return (np.array(M.perfil_lux(_escena_focos(p, por_foco))) - MED)[idx]
    ni = 5 if por_foco else 1
    lo = np.concatenate([[0.2] * ni, [15, 0.05], [-2.5] * 5, [1.0, -1.5]])
    hi = np.concatenate([[5.0] * ni, [120, 1.0], [2.5] * 5, [5.0, 1.5]])
    rng = np.random.default_rng(20261211)
    inicios = [] if x0 is None else [np.clip(np.array(x0, float), lo + 1e-6,
                                             hi - 1e-6)]
    for _ in range(semillas):
        inicios.append(np.concatenate([
            rng.uniform(0.8, 1.6, ni), [rng.uniform(30, 70),
                                        rng.uniform(0.3, 1.0)],
            rng.uniform(-1.5, 0.5, 5), [rng.uniform(1.5, 4.5),
                                        rng.uniform(-0.8, 0.8)]]))
    mejor = None
    for p0 in inicios:
        r = least_squares(res, p0, bounds=(lo, hi), diff_step=1e-2)
        if mejor is None or r.cost < mejor.cost:
            mejor = r
    esc = _escena_focos(mejor.x, por_foco)
    sim = np.array(M.perfil_lux(esc))
    rms = float(np.sqrt(np.mean((sim - MED)[1:18] ** 2)))
    return esc, sim, rms


# ------------------------------------------------------------------ cordon

def traza_real(pos):
    """Centro del cordon en el cuadro izquierdo real, por columnas o filas."""
    x0, x1, y0, y1 = ROI[pos]
    ruta = os.path.join(ROOT, "data", "captures", M.POSICIONES[pos]["rafaga"],
                        "left.jpg")
    im = cv2.imread(ruta).astype(np.float32)
    im = cv2.GaussianBlur(im, (0, 0), 1.2)
    b, g, r = cv2.split(im)
    s = np.minimum(r, g) - b          # amarillo: R y G altos, B bajo
    m = (s > 14).astype(np.uint8)
    m[:y0] = 0
    m[y1:] = 0
    m[:, :x0] = 0
    m[:, x1:] = 0
    nl, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    pts, rgb, peso = [], np.zeros(3), 0.0
    for i in range(1, nl):
        if st[i, 4] < 40:
            continue
        ys, xs = np.nonzero(lab == i)
        w = s[ys, xs]
        # color: solo pixeles sin saturar, porque donde R y G llegan a 255
        # y B no, el cordon parece mas palido de lo que es
        sin_sat = im[ys, xs].max(1) < 200.0
        lin = (im[ys, xs] / 255.0) ** 2.2
        rgb += (lin * (w * sin_sat)[:, None]).sum(0)
        peso += (w * sin_sat).sum()
        if st[i, 2] >= st[i, 3]:
            for c in range(xs.min(), xs.max() + 1, 4):
                k = xs == c
                if k.any():
                    pts.append((c, (ys[k] * w[k]).sum() / w[k].sum()))
        else:
            for f in range(ys.min(), ys.max() + 1, 4):
                k = ys == f
                if k.any():
                    pts.append(((xs[k] * w[k]).sum() / w[k].sum(), f))
    pts += EXTRA.get(pos, [])
    return np.array(pts, float), rgb[::-1] / max(peso, 1e-9)   # RGB


def _polilinea_densa(pos, holgura, guinada, cabeceo, amarre, n=3000):
    pr = np.array(M.proyectar(M.cordon(pos, holgura, n=600, amarre=amarre),
                              "left", guinada, cabeceo))
    ok = np.isfinite(pr[:, 0]) & (pr[:, 2] > 0.12)
    q = pr[ok, :2]
    seg = np.linalg.norm(np.diff(q, axis=0), axis=1)
    t = np.concatenate([[0.0], np.cumsum(seg)])
    tt = np.linspace(0.0, t[-1], n)
    return np.stack([np.interp(tt, t, q[:, 0]), np.interp(tt, t, q[:, 1])], 1)


def ajustar_cordon(trazas):
    """Guinada, cabeceo, amarre (3) y una holgura por posicion.

    La guinada y el cabeceo los fija el campo lejano: la columna del poste
    en las cuatro posiciones y su fila en las dos donde lo marcado es la
    punta del poste. Por eso esos residuos no llevan perdida robusta. La
    traza del cordon decide la holgura y el amarre.
    """
    nombres = list(M.POSICIONES)

    def res(p):
        g, c, amarre = p[0], p[1], tuple(p[2:5])
        out = []
        for i, pos in enumerate(nombres):
            hol = math.exp(p[5 + i])
            q = _polilinea_densa(pos, hol, g, c, amarre)
            o = trazas[pos]
            sub = o[::max(1, len(o) // 150)]
            d = np.linalg.norm(sub[:, None, :] - q[None, :, :], axis=2).min(1)
            # perdida robusta a mano (Huber, 6 px) solo sobre la traza
            d = np.where(d < 6.0, d, np.sqrt(np.maximum(12.0 * d - 36.0, 0.0)))
            out.append(d / math.sqrt(len(sub)) * 3.0)
            pp = M.proyectar([M.cordon(pos, hol, n=3, amarre=amarre)[-1]],
                             "left", g, c)[0]
            out.append([(pp[0] - POSTE_PX[pos][0]) * 1.0])
            if pos in ("tenso", "der"):
                out.append([(pp[1] - POSTE_PX[pos][1]) * 1.0])
        return np.concatenate([np.atleast_1d(v) for v in out])

    p0 = [-0.74, 0.75, 0.0, -0.03, 0.0] + [math.log(0.004), math.log(0.02),
                                           math.log(0.03), math.log(0.03)]
    lo = [-3, -3, -0.07, -0.10, -0.05] + [math.log(1e-4)] * 4
    hi = [3, 3, 0.07, 0.03, 0.05] + [math.log(1.0)] * 4
    r = least_squares(res, p0, bounds=(lo, hi), diff_step=1e-3)
    return (float(r.x[0]), float(r.x[1]), [float(v) for v in r.x[2:5]],
            {pos: float(math.exp(r.x[5 + i])) for i, pos in enumerate(nombres)})


# ------------------------------------------------------------------ driver

def main():
    os.makedirs(M.SALIDA, exist_ok=True)

    # Punto de partida conocido del ajuste por foco con las 20 lecturas, para
    # que el script no dependa de cuarenta arranques al azar cada vez.
    x0 = [0.906, 1.183, 1.442, 1.281, 1.209, 38.95, 1.0, 0.509, -0.615,
          -0.363, -0.779, -1.274, 3.101, 0.583]
    todos = list(range(20))
    iluminados = list(range(1, 18))
    variantes = {}
    solo_cordon = "--solo-cordon" in sys.argv
    if solo_cordon:
        with open(os.path.join(M.SALIDA, "ajuste_focos_variantes.json"),
                  encoding="utf-8") as fh:
            variantes = json.load(fh)
    for nombre, por_foco, idx, ini in () if solo_cordon else (
            ("comun_1a17", False, iluminados, None),
            ("comun_0a19", False, todos, None),
            ("por_foco_1a17", True, iluminados, None),
            ("por_foco_0a19", True, todos, x0)):
        esc, sim, rms = ajustar_focos(por_foco, idx, x0=ini)
        variantes[nombre] = dict(escena=esc, sim=[float(v) for v in sim],
                                 rms_1a17=rms)
        print(f"[focos] {nombre:14s} RMS 1..17 = {rms:5.0f} lx   "
              f"18 m: {sim[18]:5.0f}  19 m: {sim[19]:5.0f}   "
              f"cd = {[round(c / 1000) for c in esc['candela']]} k", flush=True)

    adoptada = "por_foco_0a19"
    escena = dict(variantes[adoptada]["escena"])
    escena["haz_media_potencia_deg"] = M.angulo_media_potencia(
        escena["spot_size_deg"], escena["spot_blend"])

    trazas, rgbs = {}, []
    for pos in M.POSICIONES:
        trazas[pos], rgb = traza_real(pos)
        rgbs.append(rgb)
        print(f"[cordon] {pos}: {len(trazas[pos])} puntos de traza", flush=True)
    g, c, amarre, hol = ajustar_cordon(trazas)
    print(f"[cordon] guinada {g:+.3f} grados, cabeceo {c:+.3f} grados, "
          f"amarre {[round(v * 1000, 1) for v in amarre]} mm", flush=True)
    for pos, h in hol.items():
        pts = M.cordon(pos, h, amarre=amarre)
        zmin = min(p[2] for p in pts)
        pp = M.proyectar([pts[-1]], "left", g, c)[0]
        print(f"[cordon] {pos}: holgura {h * 1000:.1f} mm, punto mas bajo "
              f"{zmin:.2f} m, poste en ({pp[0]:.0f}, {pp[1]:.0f}) contra "
              f"{POSTE_PX[pos]} marcado", flush=True)

    # color del cordon: la cromaticidad media de la traza real, con el canal
    # mayor en 0.60. El nivel absoluto lo absorbe la exposicion.
    rgb = np.mean(rgbs[:3], axis=0)
    rgb = rgb / rgb.max() * 0.60
    escena.update(guinada_deg=g, cabeceo_deg=c, holgura_m=hol,
                  amarre_m=amarre,
                  cordon_rgb=[float(v) for v in rgb], **APARIENCIA)
    escena["factor_piso_aplicado"] = 1.0
    escena["poste_px_marcado"] = POSTE_PX
    escena["variante_focos"] = adoptada

    with open(M.ESCENA_JSON, "w", encoding="utf-8") as fh:
        json.dump(escena, fh, indent=2)
    with open(os.path.join(M.SALIDA, "ajuste_focos_variantes.json"), "w",
              encoding="utf-8") as fh:
        json.dump(variantes, fh, indent=2)
    print(f"[ajuste] {M.ESCENA_JSON}")


if __name__ == "__main__":
    main()
