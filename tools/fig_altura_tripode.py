#!/usr/bin/env python3
"""Cuanto cuesta bajar la fila de luminarias, para la reunion con el TV2.

    python tools/fig_altura_tripode.py
    python tools/fig_altura_tripode.py --idioma en

El 1 de diciembre de 2026 Luis confirmo que las luminarias **no se pueden
colgar de la parrilla**: van en tripodes. Un tripode de estudio corriente
llega a 3 o 4 m y los de manivela a 6, asi que la altura dejo de ser un
parametro de diseno y paso a ser una pregunta de alquiler. Esta figura la
contesta con un numero en vez de con una opinion.

Tres paneles.

**Arriba a la izquierda, el perfil a lo largo del cable** con la misma fila
de cinco luminarias puesta a cuatro alturas, sobre el cable **del render**,
que tiene onda. Lo que cambia al bajar no es el brillo medio, que de hecho
sube, es la **uniformidad**: el cono tiene una huella proporcional a la
altura sobre el cable, asi que a 6.0 m las cinco huellas se tocan y a 3.0 m
quedan cinco islas con hoyos en medio.

**Abajo a la izquierda, lo mismo con el cable recto.** Esta panel existe
porque el de arriba confunde: sus cinco picos no son iguales y la primera
reaccion es pensar que la fila esta mal puesta. No lo esta. Con el cable
recto los cuatro picos de STORM salen identicos y solo baja el del centro,
que es la LS 1200d Pro. Las dos razones estan medidas:

* la onda del render mueve el cable entre 0.68 y 1.69 m de altura y 0.35 m
  de lado, asi que cada luminaria lo ve a una distancia distinta, y un haz
  de 45 grados es ``cos^8.75``, o sea que salirse 0.35 m del eje ya cuesta
  un 22 %;
* la fila no es homogenea, son 4 STORM 1200x de 178,592 cd y 1 LS 1200d Pro
  de 128,365 cd, y la debil va al centro a proposito.

**A la derecha, la curva que decide.** Cada punto de esa curva es **un
perfil entero de la izquierda reducido a su peor valor**. Mientras el peor
punto quede sobre los 3600 lx de R5 la fila cumple, y por debajo no, por
brillante que sea la mediana. Se dibuja con el cable del render y con el
recto para que se vea que la conclusion no depende de la forma del cable.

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

# Las cuatro alturas de los paneles de la izquierda: el plan, un metro menos,
# dos metros menos, y un tripode corto. Jose las pidio asi para la reunion
# del 4 de diciembre de 2026.
ALTURAS = (
    (6.0, "#1f4e79", 2.6, "-",  "6.0 m, lo que pide el plan"),
    (5.0, "#1f6fb4", 2.0, "-",  "5.0 m, un metro menos"),
    (4.0, "#e08a1e", 1.9, "--", "4.0 m, dos metros menos"),
    (3.0, "#c0392b", 1.7, "-",  "3.0 m, tripode corto"),
)

# Un solo numero de pasos para toda la figura. La primera version usaba 500
# en un panel y 300 en el otro, y los dos acabaron publicando dos peores
# puntos distintos para la misma altura: 1,803 lx contra 2,806 lx a 4.0 m.
# El minimo de una curva con hoyos profundos depende de si el muestreo cae
# dentro del hoyo, asi que el paso no es un detalle de dibujo.
PASOS = 700
_CACHE: dict = {}

# Multiplicador de todos los tamanos de letra. Una figura para un
# informe y una para un proyector no son el mismo objeto: en la
# lamina la figura se coloca al ancho de la diapositiva, asi que el
# tamano en puntos de matplotlib es el tamano en puntos en pantalla.
F = 1.0


def perfil(altura, spec=SPEC5, onda=True):
    """(posiciones, lux, luminarias) con el cable cara a la luminaria."""
    clave = (round(altura, 4), spec, onda)
    if clave not in _CACHE:
        datos, puestas, _c, _t = CL.perfil_inclinado(
            spec, altura, H_CABLE, Y0, Y1, inclinacion_deg=0.0,
            pasos=PASOS, onda=onda)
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


def corte_de(onda):
    """A partir de que altura el peor punto del cable pasa el objetivo."""
    alturas = np.arange(2.6, 7.01, 0.05)
    peores = np.array([perfil(h, onda=onda)[1].min() for h in alturas])
    cumple = peores >= S.E_R5_SLOW_LX
    for i in range(1, len(alturas)):
        if cumple[i] and not cumple[i - 1]:
            x0, x1 = alturas[i - 1], alturas[i]
            y0, y1 = peores[i - 1], peores[i]
            return (alturas, peores,
                    x0 + (S.E_R5_SLOW_LX - y0) * (x1 - x0) / (y1 - y0))
    return alturas, peores, None


def panel_perfil(ax, onda, titulo, con_leyenda=True, con_xlabel=True):
    for altura, color, lw, ls, etq in ALTURAS:
        ys, es, puestas = perfil(altura, onda=onda)
        ax.plot(ys, es, ls, lw=lw, color=color,
                label=I.t("{etq}   |   peor punto {v} lx").format(
                    etq=I.t(etq), v="{:,.0f}".format(es.min())))
        if altura == H_PLAN:
            for _m, _r, ya, _yl in puestas:
                ax.plot([ya], [1.6e5], "v", color=color, ms=7, clip_on=False)
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.3)
    ax.text(21.7, S.E_R5_SLOW_LX * 1.18, I.t("objetivo R5: 3600 lx"),
            fontsize=7.8 * F, color="0.2", ha="right")
    ax.axhline(S.E_IMX477_FLOOR_LX, color="0.45", ls=":", lw=1.3)
    ax.text(21.7, S.E_IMX477_FLOOR_LX * 0.55,
            I.t("piso propio del IMX477: 2320 lx"), fontsize=7.8 * F,
            color="0.45", ha="right")
    ax.set_yscale("log")
    ax.set_ylim(50.0, 2.6e5)
    ax.set_xlim(1.5, 22.0)
    if con_xlabel:
        ax.set_xlabel(I.t("posicion a lo largo del cable "
                          "(m desde la pared de las camaras)"))
    ax.set_ylabel(I.t("iluminancia en el cable,\ncara a la luz (lx)"))
    ax.set_title(I.t(titulo), fontsize=10.5 * F)
    ax.grid(alpha=0.2)
    if con_leyenda:
        ax.legend(fontsize=7.2 * F, loc="lower center", ncol=2, framealpha=0.95)


# Donde cae la etiqueta de cada punto del panel derecho: (dx, dy, alineado)
COLOCA = {6.0: (-9, 10, "right"), 5.0: (0, -19, "center"),
          4.0: (-9, 7, "right"), 3.0: (9, 7, "left")}
# Los de 5.0 y 6.0 van debajo del punto: a la derecha del de 6.0 no cabe
# la etiqueta, y encima choca con el rotulo de la estrella.
COLOCA_LAMINA = {6.0: (0, -27, "center"), 5.0: (0, -27, "center"),
                 4.0: (-12, 1, "right"), 3.0: (14, -5, "left")}


def panel_peor(ax):
    alturas, peores, corte = corte_de(True)
    _a2, peores_rec, corte_rec = corte_de(False)

    if corte is not None:
        ax.axvspan(2.6, corte, color="#c0392b", alpha=0.07)
        ax.axvspan(corte, 7.0, color="#2e8b57", alpha=0.10)
        ax.axvline(corte, color="#2e8b57", lw=1.6)
        ax.text(corte - 0.12, 1.5e4, I.t("NO CUMPLE"), fontsize=9.5 * F,
                color="#a03226", ha="right", va="top", weight="bold")
        ax.text(corte + 0.12, 1.5e4, I.t("CUMPLE"), fontsize=9.5 * F,
                color="#1e6b42", ha="left", va="top", weight="bold")
    # El maximo de esta curva: subir mas alla de el EMPEORA el peor punto,
    # porque la distancia crece mas rapido de lo que mejora la uniformidad.
    # Importa para la reunion: no tiene sentido pedir un tripode mas alto.
    k = int(np.argmax(peores))
    ax.plot([alturas[k]], [peores[k]], "*", color="#1f4e79", ms=15, zorder=6)
    ax.annotate(I.t("mejor altura posible,\n{h} m y {v} lx").format(
                    h="{:.1f}".format(alturas[k]),
                    v="{:,.0f}".format(peores[k])),
                (alturas[k], peores[k]), textcoords="offset points",
                xytext=(4, 26), fontsize=8.0 * F, color="#1f4e79", ha="center")
    ax.plot(alturas, peores, "-", lw=2.4, color="#1f4e79",
            label=I.t("cable del render, con onda"))
    ax.plot(alturas, peores_rec, "--", lw=1.6, color="#8a8a8a",
            label=I.t("cable perfectamente recto"))
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.3)
    ax.axhline(S.E_IMX477_FLOOR_LX, color="0.45", ls=":", lw=1.3)
    for altura, color, _lw, _ls, _etq in ALTURAS:
        _ys, es, _p = perfil(altura)
        ax.plot([altura], [es.min()], "o", color=color, ms=9, zorder=5)
        dx, dy, ha = COLOCA.get(round(altura, 1), (8, 9, "left"))
        ax.annotate("{:,.0f} lx".format(es.min()), (altura, es.min()),
                    textcoords="offset points", xytext=(dx, dy), ha=ha,
                    fontsize=8.4 * F, color=color)
    ax.set_yscale("log")
    ax.set_ylim(80.0, 2.4e4)
    ax.set_xlim(2.6, 7.0)
    ax.set_xticks([3.0, 4.0, 5.0, 6.0, 7.0]
                  + ([round(corte, 1)] if corte else []))
    ax.set_xlabel(I.t("altura de la fila sobre el piso (m)"))
    ax.set_ylabel(I.t("peor punto del cable (lx)"))
    ax.set_title(I.t("La curva que decide: cada punto es un perfil entero\n"
                     "de la izquierda, reducido a su peor valor"),
                 fontsize=10.5 * F)
    ax.grid(alpha=0.2)
    ax.legend(fontsize=7.6 * F, loc="lower right", framealpha=0.95)
    return corte, corte_rec


def lamina(dest):
    """La version para proyectar: dos paneles, pocas palabras, letra grande.

    No reutiliza los paneles del informe y no deberia. Se intento primero
    con un multiplicador de tamano de letra sobre los mismos paneles y
    salio ilegible: la leyenda de cuatro entradas con el peor punto de
    cada una se desborda fuera de sus ejes y se mete en el panel vecino,
    y los dos titulos de dos lineas chocan. Una figura de informe lleva
    todo lo que hay que saber y una de proyector lleva lo que se puede
    leer en diez segundos desde el fondo de una sala, asi que aqui se
    quitan el panel del cable recto, la curva del cable recto, la
    referencia del piso del IMX477 y los lux del peor punto en la
    leyenda, que ya estan rotulados sobre los puntos del panel derecho.

    Se dibuja a 12.1 pulgadas, que es el ancho con el que entra en la
    diapositiva, para que los puntos de matplotlib sean los puntos que se
    leen en la pared.
    """
    # 4.4 de alto, no 5.2: a 5.2 tapaba las vinetas y el pie de la
    # lamina. Y los cuerpos de letra van subidos porque en la
    # diapositiva esto entra a 10.4 pulgadas, no a 12.1, asi que todo
    # se encoge un 14 % al colocarlo.
    fig = plt.figure(figsize=(12.1, 4.4))
    gs = fig.add_gridspec(1, 2, width_ratios=(1.25, 1.0), wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    for altura, color, lw, ls, _etq in ALTURAS:
        ys, es, puestas = perfil(altura)
        ax.plot(ys, es, ls, lw=lw + 0.5, color=color,
                label=I.t("fila a {h} m").format(h="{:.1f}".format(altura)))
        if altura == H_PLAN:
            for _m, _r, ya, _yl in puestas:
                ax.plot([ya], [1.6e5], "v", color=color, ms=9, clip_on=False)
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.6)
    # Con caja blanca detras: en la lamina no hay hueco limpio donde
    # ponerlo, las curvas pasan por encima de la linea en todo el ancho.
    ax.text(10.7, S.E_R5_SLOW_LX * 1.16,
            I.t("lo que necesitamos: 3600 lx"), fontsize=13.5, color="0.2",
            ha="center", va="bottom",
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0,
                      alpha=0.88))
    ax.set_yscale("log")
    ax.set_ylim(80.0, 2.6e5)
    ax.set_xlim(1.5, 22.0)
    ax.set_xlabel(I.t("posicion a lo largo del cable (m)"), fontsize=12)
    ax.set_ylabel(I.t("luz sobre el cable (lx)"), fontsize=12)
    ax.set_title(I.t("Lo que recibe el cable a cada altura"), fontsize=16.5)
    ax.tick_params(labelsize=12.5)
    ax.grid(alpha=0.2)
    ax.legend(fontsize=13.5, loc="lower center", ncol=4, framealpha=0.95,
              columnspacing=1.0, handlelength=1.6)

    ax = fig.add_subplot(gs[0, 1])
    alturas, peores, corte = corte_de(True)
    ax.axvspan(2.6, corte, color="#c0392b", alpha=0.07)
    ax.axvspan(corte, 7.0, color="#2e8b57", alpha=0.10)
    ax.axvline(corte, color="#2e8b57", lw=2.0)
    ax.text(corte - 0.14, 1.7e4, I.t("NO CUMPLE"), fontsize=14.5,
            color="#a03226", ha="right", va="top", weight="bold")
    ax.text(corte + 0.14, 1.7e4, I.t("CUMPLE"), fontsize=14.5,
            color="#1e6b42", ha="left", va="top", weight="bold")
    ax.plot(alturas, peores, "-", lw=3.0, color="#1f4e79")
    ax.axhline(S.E_R5_SLOW_LX, color="0.2", ls="--", lw=1.6)
    k = int(np.argmax(peores))
    ax.plot([alturas[k]], [peores[k]], "*", color="#1f4e79", ms=20, zorder=6)
    ax.annotate(I.t("mejor altura: {h} m").format(
                    h="{:.1f}".format(alturas[k])),
                (alturas[k], peores[k]), textcoords="offset points",
                xytext=(0, 20), fontsize=13.5, color="#1f4e79", ha="center")
    for altura, color, _lw, _ls, _etq in ALTURAS:
        _ys, es, _p = perfil(altura)
        ax.plot([altura], [es.min()], "o", color=color, ms=11, zorder=5)
        dx, dy, ha = COLOCA_LAMINA[round(altura, 1)]
        ax.annotate("{:,.0f} lx".format(es.min()), (altura, es.min()),
                    textcoords="offset points", xytext=(dx, dy), ha=ha,
                    fontsize=13.5, color=color)
    ax.set_yscale("log")
    ax.set_ylim(80.0, 3.2e4)
    ax.set_xlim(2.6, 7.0)
    ax.set_xticks([3.0, 4.0, 5.0, 6.0, 7.0])
    ax.set_xlabel(I.t("altura de la fila sobre el piso (m)"), fontsize=12)
    ax.set_ylabel(I.t("el punto mas oscuro del cable (lx)"), fontsize=12)
    ax.set_title(I.t("El punto mas oscuro decide"), fontsize=16.5)
    ax.tick_params(labelsize=12.5)
    ax.grid(alpha=0.2)

    p = os.path.join(dest, "fig_altura_tripode_lamina{}.png".format(I.sufijo()))
    fig.savefig(p, dpi=190, bbox_inches="tight")
    plt.close(fig)
    print(p)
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

    # Siempre las dos. La presentacion de Luis usa la version de lamina,
    # asi que dejarla detras de una bandera deja la diapositiva sin figura
    # a quien corra el script sin saberlo. Los perfiles van en cache, asi
    # que la segunda figura casi no cuesta.
    lamina(dest)

    fig = plt.figure(figsize=(14.6, 9.0))
    gs = fig.add_gridspec(2, 2, width_ratios=(1.32, 1.0), wspace=0.23,
                          hspace=0.42)
    panel_perfil(fig.add_subplot(gs[0, 0]), True,
                 "El cable del render, que tiene onda: los picos salen "
                 "desparejos", con_xlabel=False)
    panel_perfil(fig.add_subplot(gs[1, 0]), False,
                 "El mismo calculo con el cable recto: los cuatro STORM "
                 "dan lo mismo")
    corte, corte_rec = panel_peor(fig.add_subplot(gs[:, 1]))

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
              "Modelo de fuente puntual con perfil cos^n, sin rebotes de "
              "pared ni perdidas por suciedad: el render de Cycles entrega "
              "un 30 % mas. Si el tripode no sube, la salida es acercarlas: ")
    fig.text(0.5, 0.035, pie + "; ".join(faltan) + ".", ha="center",
             fontsize=8.0 * F, color="0.35", wrap=True)
    fig.suptitle(I.t("Que altura pedirle al tripode: la fila de cinco "
                     "cumple hasta {v} m").format(
                         v="{:.1f}".format(corte) if corte else "?"),
                 fontsize=13.5 * F, y=0.975)

    p = os.path.join(dest, "fig_altura_tripode{}.png".format(I.sufijo()))
    fig.savefig(p, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(p)
    print("  corte con onda {:.2f} m, con cable recto {:.2f} m".format(
        corte or 0.0, corte_rec or 0.0))
    I.avisar()


if __name__ == "__main__":
    main()
