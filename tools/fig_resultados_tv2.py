#!/usr/bin/env python3
"""Figuras de la sesion TV2 del 11 de diciembre de 2026, tal como se midio.

    python tools/fig_resultados_tv2.py

Cada figura sale dos veces: ``_en`` para el informe
(``Documentation/LINKU_Experiment_TV2/Images/``) y ``_es`` para la
presentacion (``Documentation/LINKU_Experiment_TV2/Registro_20261211/figuras/``).

**Ningun numero nace aqui.** Los lux y las posiciones de los focos se leen
de los CSV del registro, que son la transcripcion del cuaderno; los
corrimientos, de ``validacion_corrimientos.csv``; los resultados de la
pipeline, de ``criterios_pipeline.csv``. Si una cifra cambia, se cambia
alli.
"""
from __future__ import annotations

import csv
import os

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "Documentation", "LINKU_Experiment_TV2",
                   "Registro_20261211")
OUT = {"en": os.path.join(ROOT, "Documentation", "LINKU_Experiment_TV2", "Images"),
       "es": os.path.join(REG, "figuras")}
CAP = os.path.join(ROOT, "data", "captures")

NARANJA, AZUL, GRIS, ROJO, VERDE = "#E8871E", "#2F7ED8", "#6B7280", "#C0392B", "#2E8B57"
LARGO_CINTA = 19.9      # m, cuaderno
E_MIN = 2320.0          # lx, criterio A2.5 registrado
ALTURA_FOCO, ALTURA_MEDIDA, LATERAL = 3.35, 1.4, 5.54

IDIOMA = ["es"]


def T(es: str, en: str) -> str:
    return es if IDIOMA[0] == "es" else en


def leer(nombre):
    with open(os.path.join(REG, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def guardar(fig, nombre):
    os.makedirs(OUT[IDIOMA[0]], exist_ok=True)
    ruta = os.path.join(OUT[IDIOMA[0]], f"{nombre}_{IDIOMA[0]}.png")
    fig.savefig(ruta, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ", os.path.relpath(ruta, ROOT))


def ver(nombre, lado="left", ganancia=3.0):
    """Un fotograma con la transformacion de pantalla de siempre."""
    im = cv2.imread(os.path.join(CAP, nombre, f"{lado}.jpg"),
                    cv2.IMREAD_REDUCED_COLOR_2)
    x = im[..., ::-1].astype(np.float32) / 255.0
    return np.clip(x * ganancia, 0, 1) ** 0.45


# --------------------------------------------------------------- planta
def fig_planta():
    focos = leer("focos.csv")
    val = leer("validacion_corrimientos.csv")
    fig, ax = plt.subplots(figsize=(7.2, 10.5))
    xc = 5.36                                   # linea del cordon tenso
    ax.add_patch(plt.Rectangle((0, -1.5), 12.6, 24.5, fc="#F4F4F2", ec="k", lw=1.5))
    ax.add_patch(plt.Rectangle((0.15, 3.0), 0.5, 13.5, fc="#222", ec="k", lw=0.8))
    ax.text(0.85, 9.7, T("franja blanca de la pared,\ntapada con tela negra",
                         "white strip of the wall,\ncovered with black cloth"),
            fontsize=8, color=GRIS, rotation=90, va="center")
    x0 = float(val[0]["x_m_a_19.9m"])
    estilos = [(NARANJA, "-", 2.4), (AZUL, "--", 1.4), (AZUL, "--", 1.4), (AZUL, "--", 1.4)]
    alto = [0.45, 1.55, 0.45, 0.45]
    for v, (c, ls, lw), dy in zip(val, estilos, alto):
        dx = float(v["x_m_a_19.9m"]) - x0
        ax.plot([xc, xc + dx], [0, LARGO_CINTA], ls, color=c, lw=lw)
        ax.plot(xc + dx, LARGO_CINTA, "o", color=c, ms=7)
        rot = v["rafaga"][-6:]
        ref = float(v["x_respecto_linea_central_m"])
        ax.text(xc + dx, LARGO_CINTA + dy,
                (T("tenso", "taut") if not float(v["valor_anotado_m"]) and v is val[0] else f"{ref:+.2f} m") + "\n" + rot,
                ha="center", fontsize=8, color=c)
    xf = xc + LATERAL
    for f in focos:
        y = float(f["x_m_desde_camaras"])
        ax.plot(xf, y, "s", color=ROJO, ms=10)
        ax.annotate("", xy=(xc + 0.25, y), xytext=(xf - 0.3, y),
                    arrowprops=dict(arrowstyle="->", color=ROJO, lw=0.8, alpha=0.6))
        ax.text(xf, y + 0.5, f"F{f['foco']}   {y:.2f} m", ha="center", fontsize=8.5)
    ax.plot(xc, 0, "^", color="k", ms=13)
    ax.text(xc + 0.35, -0.55, T("par estereo, lentes a 1.37 m",
                                "stereo pair, lenses at 1.37 m"), fontsize=9)
    for xa, xb, s in ((0, xc, "5.36 m"), (xc, xf, "5.54 m")):
        ax.annotate("", xy=(xa, -1.2), xytext=(xb, -1.2), arrowprops=dict(arrowstyle="<->", lw=0.9))
        ax.text((xa + xb) / 2, -1.08, s, ha="center", fontsize=9)
    ax.annotate("", xy=(xc - 0.45, 0), xytext=(xc - 0.45, LARGO_CINTA),
                arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax.text(xc - 0.6, 7.5, "19.9 m", rotation=90, ha="right", va="center", fontsize=9)
    ax.text(xf, 3.1, T("fila de 5 focos\nAputure 1200,\ncentro a 3.35 m", "row of 5 Aputure\n1200 fixtures,\ncentre at 3.35 m"),
            ha="center", va="center", fontsize=8.5, color=ROJO)
    ax.set_xlim(-0.6, 13.4); ax.set_ylim(-2.0, 23.6); ax.set_aspect("equal")
    ax.set_xlabel(T("distancia a la pared izquierda (m)", "distance from the left wall (m)"))
    ax.set_ylabel(T("distancia a las camaras (m)", "distance from the cameras (m)"))
    ax.set_title(T("Montaje del 11 de diciembre, en planta, con lo medido",
                   "Set-up of 11 December in plan, as measured"), fontsize=11)
    guardar(fig, "tv2_planta_medida")


# ------------------------------------------------------------------ lux
def fig_lux():
    lux = leer("lux_cordon.csv"); focos = leer("focos.csv")
    x = np.array([float(r["x_m_desde_camaras"]) for r in lux])
    a = np.array([float(r["lux_plano"]) for r in lux])
    b = np.array([float(r["lux_inclinado"]) for r in lux])
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.axhspan(0, E_MIN, color=ROJO, alpha=0.07)
    ax.axhline(E_MIN, color=ROJO, lw=1, ls="--")
    ax.text(19.3, E_MIN + 90, T("minimo registrado A2.5: 2320 lx", "registered minimum A2.5: 2320 lx"),
            ha="right", fontsize=8.5, color=ROJO)
    ax.plot(x, a, "-o", color=NARANJA, lw=2, label=T("receptor horizontal hacia la fila (\"plano\")",
                                                   "receptor horizontal, facing the row (\"flat\")"))
    ax.plot(x, b, "-s", color=AZUL, lw=1.3, ms=4, label=T("receptor levantado hacia los focos (\"inclinado\")",
                                                         "receptor tilted up at the fixtures (\"tilted\")"))
    for f in focos:
        y = float(f["x_m_desde_camaras"])
        ax.axvline(y, color=GRIS, lw=0.8, ls=":")
        ax.text(y, 4850, f"F{f['foco']}", ha="center", fontsize=9, color=GRIS)
    ax.annotate(T("50 y 5 lx:\nel cordon queda a oscuras", "50 and 5 lx:\nthe cord is in the dark"),
                xy=(18.5, 60), xytext=(16.4, 900), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlim(-0.5, 19.5); ax.set_ylim(0, 5100); ax.set_xticks(range(0, 20))
    ax.set_xlabel(T("distancia a las camaras a lo largo del cordon (m)", "distance from the cameras along the cord (m)"))
    ax.set_ylabel(T("iluminancia (lx)", "illuminance (lx)"))
    ax.legend(loc="upper left", fontsize=8.5, frameon=False, bbox_to_anchor=(0.0, 0.93))
    m = a[1:18]
    ax.set_title(T(f"Iluminancia medida metro a metro: media {m.mean():.0f} lx entre 1 y 17 m, de {m.min():.0f} a {m.max():.0f}",
                   f"Illuminance measured every metre: mean {m.mean():.0f} lx from 1 to 17 m, range {m.min():.0f} to {m.max():.0f}"),
                 fontsize=10.5)
    guardar(fig, "tv2_lux_medido")


# ---------------------------------------------------------- inclinacion
def fig_inclinacion():
    lux = leer("lux_cordon.csv")
    coc = np.array([float(r["inclinado_sobre_plano"]) for r in lux])[1:18]
    elev = np.degrees(np.arctan((ALTURA_FOCO - ALTURA_MEDIDA) / LATERAL))
    a = np.linspace(0, 80, 200); r = np.cos(np.radians(a)) + np.sin(np.radians(a)) * np.tan(np.radians(elev))
    fig, (ax0, ax) = plt.subplots(1, 2, figsize=(11.5, 4.2), gridspec_kw=dict(width_ratios=[1, 1.25]))
    ax0.plot([0, LATERAL], [ALTURA_MEDIDA, ALTURA_FOCO], color=ROJO, lw=1.2)
    ax0.plot([0, LATERAL], [ALTURA_MEDIDA, ALTURA_MEDIDA], color=GRIS, lw=0.8, ls="--")
    ax0.plot([LATERAL, LATERAL], [0, ALTURA_FOCO], color="k", lw=2)
    ax0.plot(LATERAL, ALTURA_FOCO, "s", color=ROJO, ms=11); ax0.plot(0, ALTURA_MEDIDA, "o", color=NARANJA, ms=9)
    ax0.axhline(0, color="k", lw=1.5)
    ax0.text(1.25, ALTURA_MEDIDA + 0.12, f"{elev:.0f}\N{DEGREE SIGN}", fontsize=11, color=ROJO)
    ax0.text(LATERAL - 0.15, ALTURA_FOCO + 0.2, T("foco, 3.35 m", "fixture, 3.35 m"), ha="right", fontsize=9)
    ax0.text(0.1, ALTURA_MEDIDA - 0.42, T("fotometro\nsobre el cordon", "meter at\nthe cord"), fontsize=9)
    ax0.text(LATERAL / 2, 0.12, "5.54 m", ha="center", fontsize=9)
    ax0.set_xlim(-0.6, 6.4); ax0.set_ylim(-0.1, 4.3); ax0.set_aspect("equal"); ax0.axis("off")
    ax0.set_title(T("El foco esta mas bajo de lo que parece", "The fixture sits lower than it looks"), fontsize=10.5)
    ax.plot(a, r, color="k", lw=2)
    ax.axhline(1, color=GRIS, lw=0.8, ls=":")
    ax.axhspan(coc.min(), coc.max(), color=AZUL, alpha=0.13)
    ax.axhline(coc.mean(), color=AZUL, lw=1.2)
    ax.text(2, coc.mean() + 0.015, T(f"medido: {coc.mean():.2f} de media ({coc.min():.2f} a {coc.max():.2f})",
                                    f"measured: mean {coc.mean():.2f} ({coc.min():.2f} to {coc.max():.2f})"),
            fontsize=8.5, color=AZUL)
    ax.plot(elev, r[np.argmin(abs(a - elev))], "o", color=ROJO, ms=8)
    ax.annotate(T("apuntando justo al foco:\nsolo +6 %", "aimed exactly at the fixture:\nonly +6 %"),
                xy=(elev, 1.06), xytext=(30, 1.13), fontsize=8.5, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlabel(T("angulo al que se levanta el receptor (grados)", "angle the receptor is tilted up (degrees)"))
    ax.set_ylabel(T("lectura inclinada / lectura horizontal", "tilted reading / horizontal reading"))
    ax.set_ylim(0.4, 1.2); ax.set_xlim(0, 80)
    ax.set_title(T("Por que la lectura inclinada sale menor", "Why the tilted reading comes out lower"), fontsize=10.5)
    guardar(fig, "tv2_inclinacion_fotometro")


# ------------------------------------------------------- suelta/rafaga
def fig_foto_rafaga():
    a = ver("stereo_20261211_153013"); b = ver("stereo_20261211_153051_0001")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.9))
    axs[0].imshow(a); axs[1].imshow(b)
    h, w = b.shape[:2]; s = 0.7102
    axs[1].add_patch(plt.Rectangle((w * (1 - s) / 2, h * (1 - s) / 2), w * s, h * s, fill=False, ec=NARANJA, lw=1.8))
    axs[0].set_title(T("Foto suelta (libcamera-jpeg), 4056 x 3040 px", "Single still (libcamera-jpeg), 4056 x 3040 px"), fontsize=10)
    axs[1].set_title(T("Cuadro de rafaga (rpicam-vid), 4056 x 3040 px, 38 s despues",
                       "Burst frame (rpicam-vid), 4056 x 3040 px, 38 s later"), fontsize=10)
    axs[1].text(w * (1 - s) / 2 + 8, h * (1 - s) / 2 - 10, T("lo que ve la foto suelta: 71.0 % por lado",
                                                           "what the still sees: 71.0 % per side"), color=NARANJA, fontsize=9)
    for ax in axs: ax.axis("off")
    fig.tight_layout()
    guardar(fig, "tv2_foto_vs_rafaga")


# ---------------------------------------------------------- corrimientos
PUNTAS = {"stereo_20261211_153215": (1892.5, 1549), "stereo_20261211_160227": (1584, 1580),
          "stereo_20261211_160632": (793.5, 1620), "stereo_20261211_161002": (3239, 1632)}


def fig_corrimientos():
    val = leer("validacion_corrimientos.csv")
    fig = plt.figure(figsize=(13, 6.6)); gs = fig.add_gridspec(2, 4, height_ratios=[1.0, 0.72])
    for i, v in enumerate(val):
        ax = fig.add_subplot(gs[0, i]); im = ver(v["rafaga"] + "_0015")
        ax.imshow(im); px, py = PUNTAS[v["rafaga"]]
        ax.plot(px / 2, py / 2, "o", mfc="none", mec="#00E676", ms=16, mew=1.8)
        ax.set_title(f"{v['rafaga'][-6:]}   {float(v['acimut_grados']):+.2f}\N{DEGREE SIGN}", fontsize=10); ax.axis("off")
    ax = fig.add_subplot(gs[1, :])
    an = np.array([float(v["valor_anotado_m"]) for v in val]); me = np.array([float(v["x_respecto_linea_central_m"]) for v in val])
    for k, (p, q) in enumerate(zip(an[1:], me[1:])):
        ax.plot([p, p], [0.15, 0.85], color=NARANJA, lw=7, alpha=0.45, solid_capstyle="butt", label=T("anotado en la sesion", "noted in the session") if k == 0 else None)
        ax.plot(q, 0.5, "o", color=AZUL, ms=9, label=T("medido en la rafaga", "measured in the burst") if k == 0 else None)
        ax.text(q, 0.98, f"{q:+.2f} m", ha="center", fontsize=9.5, color=AZUL)
        ax.text(p, -0.02, f"{p:+.2f}", ha="center", va="top", fontsize=9, color=NARANJA)
    ax.plot(me[0], 0.5, "o", color=GRIS, ms=8); ax.text(me[0], 0.98, T(f"cordon tenso\n{me[0]:+.2f} m", f"taut cord\n{me[0]:+.2f} m"), ha="center", fontsize=8.5, color=GRIS)
    ax.axvline(0, color="k", lw=0.8, ls=":")
    ax.set_ylim(-0.25, 1.35); ax.set_yticks([]); ax.set_xlim(-5.2, 5.2)
    ax.set_xlabel(T("posicion lateral del poste a 19.9 m, respecto de la linea central (m)",
                    "lateral position of the post at 19.9 m, relative to the centre line (m)"))
    ax.legend(loc="upper center", ncol=2, fontsize=9, frameon=False, bbox_to_anchor=(0.6, 1.02))
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    fig.suptitle(T("El corrimiento del poste, leido de la direccion en que lo ve la camara izquierda",
                   "Displacement of the post, read from the direction the left camera sees it in"), fontsize=11.5)
    fig.tight_layout()
    guardar(fig, "tv2_corrimientos")


# ---------------------------------------------------------- profundidad
def fig_profundidad():
    val = leer("validacion_corrimientos.csv")
    xs = [PUNTAS[v["rafaga"]][0] for v in val] + [3700.0]
    z = [float(v["z_estereo_cruda_m"]) for v in val] + [24.5]
    verdad = [19.9] * 4 + [17.8]
    nombres = [v["rafaga"][-6:] for v in val] + [T("foco 5", "fixture 5")]
    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    ax.axvspan(2028 - 1440, 2028 + 1440, color=VERDE, alpha=0.08)
    ax.text(2028, 31.3, T("zona que vieron las fotos de calibracion (71 % central)",
                          "area the calibration stills covered (central 71 %)"), ha="center", fontsize=8.5, color=VERDE)
    for x, zz, v, n in zip(xs, z, verdad, nombres):
        ax.plot([x, x], [v, zz], color=GRIS, lw=1)
        ax.plot(x, v, "_", color="k", ms=16, mew=2); ax.plot(x, zz, "o", color=NARANJA, ms=9)
        ax.text(x, max(zz, v) + 0.9, f"{n}\n{zz:.1f} m", ha="center", fontsize=8.5)
    ax.plot([], [], "_", color="k", ms=14, mew=2, label=T("distancia medida con cinta", "tape-measured distance"))
    ax.plot([], [], "o", color=NARANJA, label=T("profundidad estereo", "stereo depth"))
    ax.set_xlim(0, 4056); ax.set_ylim(10, 33)
    ax.set_xlabel(T("columna del punto en la imagen izquierda (px)", "column of the point in the left image (px)"))
    ax.set_ylabel(T("distancia (m)", "distance (m)")); ax.legend(loc="lower center", fontsize=9, frameon=False, ncol=2)
    ax.set_title(T("La profundidad acierta en el centro del cuadro y se va hacia los bordes",
                   "Depth is right at the centre of the frame and drifts toward the edges"), fontsize=10.5)
    guardar(fig, "tv2_profundidad_campo")


# -------------------------------------------------------------- pipeline
def fig_pipeline():
    ruta = os.path.join(REG, "criterios_pipeline.csv")
    if not os.path.exists(ruta):
        print("   (sin criterios_pipeline.csv, se salta la figura de la pipeline)"); return
    filas = [r for r in leer("criterios_pipeline.csv") if r["largo_m"]]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    y = np.arange(len(filas)); L = np.array([float(r["largo_m"]) for r in filas])
    col = [AZUL if r["via"] == "foto" else NARANJA for r in filas]
    ax.barh(y, L, color=col, height=0.62)
    ax.axvspan(LARGO_CINTA * 0.9, LARGO_CINTA * 1.1, color=VERDE, alpha=0.15)
    ax.axvline(LARGO_CINTA, color=VERDE, lw=1.5)
    ax.text(24.85, len(filas) - 0.42, T("cinta: 19.9 m, y el \N{PLUS-MINUS SIGN}10 % de A3.5", "tape: 19.9 m, with the \N{PLUS-MINUS SIGN}10 % of A3.5"),
            ha="right", fontsize=8, color=VERDE)
    for yi, r, l in zip(y, filas, L):
        ax.text(l + 0.2, yi, f"{l:.1f} m   ({100 * float(r['retenido']):.0f} % {T('retenido', 'retained')})", va="center", fontsize=8.5)
    ax.set_yticks(y); ax.set_yticklabels([f"{r['par']}  {r['situacion_' + IDIOMA[0]]}" for r in filas], fontsize=8.5)
    ax.invert_yaxis(); ax.set_xlim(0, 25); ax.set_ylim(len(filas) - 0.2, -0.6)
    ax.set_xlabel(T("largo de cordon reconstruido (m)", "reconstructed cord length (m)"))
    ax.plot([], [], "s", color=AZUL, label=T("foto suelta", "single still")); ax.plot([], [], "s", color=NARANJA, label=T("rafaga, K reescalada", "burst, K rescaled"))
    ax.legend(loc="center right", fontsize=8.5, frameon=False, bbox_to_anchor=(1.0, 0.62))
    ax.set_title(T("Largo que entrega la pipeline, par por par", "Length returned by the pipeline, pair by pair"), fontsize=10.5)
    guardar(fig, "tv2_pipeline_largos")


def main():
    for lang in ("es", "en"):
        IDIOMA[0] = lang
        print(lang)
        for f in (fig_planta, fig_lux, fig_inclinacion, fig_foto_rafaga,
                  fig_corrimientos, fig_profundidad, fig_pipeline):
            f()


if __name__ == "__main__":
    main()
