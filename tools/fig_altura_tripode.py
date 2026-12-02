#!/usr/bin/env python3
"""Cuanto cuesta bajar la fila de luminarias, para la reunion con el TV2.

    python tools/fig_altura_tripode.py
    python tools/fig_altura_tripode.py --idioma en

El 1 de diciembre de 2026 Luis confirmo que las luminarias **no se pueden
colgar de la parrilla**: van en tripodes. Un tripode de estudio corriente
llega a 3 o 4 m y los de manivela a 6, asi que la altura dejo de ser un
parametro de diseno y paso a ser una pregunta de alquiler. Esta figura la
contesta con un numero en vez de con una opinion.

**Izquierda, el perfil a lo largo del cable** con la misma fila de cinco
luminarias puesta a cuatro alturas. Lo que cambia al bajar no es el brillo
medio, que de hecho sube, es la **uniformidad**: el cono tiene una huella
proporcional a la altura sobre el cable, asi que a 6.0 m las cinco huellas
se tocan y a 3.0 m quedan cinco islas con hoyos en medio.

**Derecha, el peor punto contra la altura de la fila**, que es la unica
curva que decide. Mientras el peor punto quede sobre los 3600 lx de R5 la
fila cumple, y por debajo no, por brillante que sea la mediana.

Las dos referencias horizontales son distintas y conviene no confundirlas:
3600 lx es el objetivo con los tres sensores de R5 a 1 grado por segundo, y
2320 lx es el piso propio del IMX477, que es lo que de verdad no se puede
cruzar.
"""
from __future__ import annotations

import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "SIMULATION"))

import calculadora_luz as CL  # noqa: E402
import idioma as I  # noqa: E402
import build_tv2_studio as S  # noqa: E402

SPEC5 = "storm1200x:45:4,ls1200d_pro:45:1"
Y0, Y1 = 2.0, 20.0        # tramo util del cable, m desde la pared de camaras
H_CABLE = 1.5             # el cable no se mueve en esta figura
H_PLAN = 6.0              # la altura que pide el plan

# Las cuatro alturas del panel izquierdo: el plan, un metro menos, dos metros
# menos, y un tripode corto. Jose las pidio asi para la reunion del 4.
ALTURAS = (
    (6.0, "#1f4e79", 2.6, "-",  "6.0 m, lo que pide el plan"),
    (5.0, "#1f6fb4", 2.0, "-",  "5.0 m, un metro menos"),
    (4.0, "#e08a1e", 1.9, "--", "4.0 m, dos metros menos"),
    (3.0, "#c0392b", 1.7, "-",  "3.0 m, tripode corto"),
)


# Un solo numero de pasos para toda la figura. La primera version usaba 500
# en el panel izquierdo y 300 en el derecho, y los dos paneles acabaron
# publicando dos peores puntos distintos para la misma altura: 1,803 lx
# contra 2,806 lx a 4.0 m. El minimo de una curva con hoyos profundos
# depende de si el muestreo cae dentro del hoyo, asi que el paso no es un
# detalle de dibujo.
PASOS = 700
_CACHE: dict = {}


def perfil(altura, spec=SPEC5):
    """(posiciones, lux, luminarias) con el cable cara a la luminaria."""
    clave = (round(altura, 4), spec)
    if clave not in _CACHE:
        datos, puestas, _c, _t = CL.perfil_inclinado(
            spec, altura, H_CABLE, Y0, Y1, inclinacion_deg=0.0,
            pasos=PASOS, onda=True)
        ys = np.array([a for a, _, _ in datos])
        es = np.array([max(b, 1.0) for _, b, _ in datos])
        _CACHE[clave] = (ys, es, puestas)
    return _CACHE[clave]


def unidades_necesarias(altura, tope=14):
    """Cuantas luminarias hacen falta a esa altura para que el peor punto
    pase el objetivo. Devuelve (None, None) si no se llega dentro del tope."""
    for n in range(5, tope + 1):
        spec = "storm1200x:45:4,ls1200d_pro:45:{}".format(n - 4)
        _ys, es, _p = perfil(altura, spec=spec)
        if es.min() >= S.E_R5_SLOW_LX:
            return n, es.min()
    return None, None


def panel_perfil(ax):
    for altura, color, lw, ls, etq in ALTURAS:
        ys, es, puestas = perfil(altura)
        ax.plot(ys, es, ls, lw=lw, color=color,
                label=I.t("{etq}   |   peor punto {v} lx").format(
                    etq=I.t(etq), v="{:,.0f}".format(es.min())))
        if altura == H_PLAN:
            for _m, _r, ya, _yl in puestas:
                ax.plot([ya], [1.6e5], "v", color=color, ms=8, clip_on=False)
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.3)
    ax.text(21.7, S.E_R5_SLOW_LX * 1.15, I.t("objetivo R5: 3600 lx"),
            fontsize=8.2, color="0.2", ha="right")
    ax.axhline(S.E_IMX477_FLOOR_LX, color="0.45", ls=":", lw=1.3)
    ax.text(21.7, S.E_IMX477_FLOOR_LX * 0.58,
            I.t("piso propio del IMX477: 2320 lx"), fontsize=8.2,
            color="0.45", ha="right")
    ax.set_yscale("log")
    ax.set_ylim(50.0, 2.6e5)
    ax.set_xlim(1.5, 22.0)
    ax.set_xlabel(I.t("posicion a lo largo del cable "
                      "(m desde la pared de las camaras)"))
    ax.set_ylabel(I.t("iluminancia en el cable,\ncara a la luz (lx)"))
    ax.set_title(I.t("Bajar la fila no apaga el cable, lo vuelve desparejo"),
                 fontsize=11)
    ax.grid(alpha=0.2)
    ax.legend(fontsize=8.0, loc="lower center", ncol=2, framealpha=0.95)


# Donde cae la etiqueta de cada punto del panel derecho: (dx, dy, alineado)
COLOCA = {6.0: (-9, 10, "right"), 5.0: (0, -19, "center"),
          4.0: (-9, 7, "right"), 3.0: (9, 7, "left")}


def panel_peor(ax):
    alturas = np.arange(2.6, 6.61, 0.1)
    peores = np.array([perfil(h)[1].min() for h in alturas])

    # donde cruza el objetivo, interpolando entre las dos muestras vecinas
    cumple = peores >= S.E_R5_SLOW_LX
    corte = None
    for i in range(1, len(alturas)):
        if cumple[i] and not cumple[i - 1]:
            x0, x1 = alturas[i - 1], alturas[i]
            y0, y1 = peores[i - 1], peores[i]
            corte = x0 + (S.E_R5_SLOW_LX - y0) * (x1 - x0) / (y1 - y0)
            break

    if corte is not None:
        ax.axvspan(corte, 6.7, color="#2e8b57", alpha=0.10)
        ax.axvline(corte, color="#2e8b57", lw=1.4)
        ax.text(corte + 0.11, 110,
                I.t("desde {v} m la fila de cinco cumple").format(
                    v="{:.1f}".format(corte)),
                fontsize=8.6, color="#1e6b42", rotation=90, va="bottom")
    ax.plot(alturas, peores, "-", lw=2.4, color="#1f4e79")
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.3)
    ax.axhline(S.E_IMX477_FLOOR_LX, color="0.45", ls=":", lw=1.3)
    for altura, color, _lw, _ls, _etq in ALTURAS:
        _ys, es, _p = perfil(altura)
        ax.plot([altura], [es.min()], "o", color=color, ms=8, zorder=5)
        # Cada etiqueta en un lado distinto. Puestas todas a la derecha,
        # la de 6.0 m se salia del lienzo, las de 5.0 y 6.0 se pisaban
        # entre si y la de 4.0 chocaba con el rotulo verde del corte.
        dx, dy, ha = COLOCA.get(round(altura, 1), (8, 9, "left"))
        ax.annotate("{:,.0f} lx".format(es.min()), (altura, es.min()),
                    textcoords="offset points", xytext=(dx, dy), ha=ha,
                    fontsize=8.4, color=color)
    ax.set_yscale("log")
    ax.set_ylim(80.0, 2.0e4)
    ax.set_xlim(2.6, 6.7)
    ax.set_xlabel(I.t("altura de la fila sobre el piso (m)"))
    ax.set_ylabel(I.t("peor punto del cable (lx)"))
    ax.set_title(I.t("La curva que decide: el peor punto, no el promedio"),
                 fontsize=11)
    ax.grid(alpha=0.2)
    return corte


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=os.path.join(
        "SIMULATION", "experimentos", "estudio_luminarias_reales"))
    ap.add_argument("--idioma", default="es", choices=("es", "en"))
    args = ap.parse_args()
    I.usar(args.idioma)
    dest = os.path.join(ROOT, args.dest)
    os.makedirs(dest, exist_ok=True)

    fig = plt.figure(figsize=(13.2, 5.6))
    gs = fig.add_gridspec(1, 2, width_ratios=(1.45, 1.0), wspace=0.26)
    panel_perfil(fig.add_subplot(gs[0, 0]))
    corte = panel_peor(fig.add_subplot(gs[0, 1]))

    # Lo que hay que pedir si el tripode no sube: mas unidades, mas juntas
    faltan = []
    for altura in (4.0, 3.5, 3.0):
        n, _peor = unidades_necesarias(altura)
        if n is not None:
            faltan.append(I.t("a {h} m harian falta {n} luminarias, una cada "
                              "{s} m").format(
                                  h="{:.1f}".format(altura), n=n,
                                  s="{:.1f}".format((Y1 - Y0) / (n - 1))))
    pie = I.t("Las cinco luminarias del estudio, 4 STORM 1200x y 1 LS 1200d "
              "Pro, haz vertical, cable a 1.5 m y 18 m de tramo util. "
              "Modelo de fuente puntual con perfil cos^n,\nsin rebotes de "
              "pared ni perdidas por suciedad: el render de Cycles entrega "
              "un 30 % mas. Si el tripode no sube, la salida es acercarlas: ")
    fig.text(0.5, -0.04, pie + "; ".join(faltan) + ".", ha="center",
             fontsize=8.0, color="0.35")
    fig.suptitle(I.t("Que altura pedirle al tripode: la fila de cinco "
                     "cumple hasta {v} m").format(
                         v="{:.1f}".format(corte) if corte else "?"),
                 fontsize=13)

    p = os.path.join(dest, "fig_altura_tripode{}.png".format(I.sufijo()))
    fig.savefig(p, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(p)
    I.avisar()


if __name__ == "__main__":
    main()
