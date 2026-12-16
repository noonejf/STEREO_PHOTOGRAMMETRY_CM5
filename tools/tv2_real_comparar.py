"""Pone lado a lado la sesion TV2 del 11 de diciembre y su render en Blender.

Lee los cuadros reales de ``data/captures/stereo_20261211_*_0015``, los EXR
de ``data/captures/stereo_sim_tv2real_*`` que escribe
``SIMULATION/render_tv2_real.py`` y la sonda de lux, y deja en
``SIMULATION/experimentos/tv2_real_11dic/``:

* ``lux_simulado_vs_medido.csv`` y ``.png``: el perfil del fotometro.
* ``comparacion_<posicion>.png`` y ``comparacion_cuatro.png``.
* ``medidas_real_vs_render.csv`` y ``tabla_medidas.md``: poste, ancho y
  brillo del cordon, salida del cuadro. El MISMO codigo mide el cuadro real
  y el render.
* ``vistas/``: copias reducidas de los ocho renders y de los cuadros reales.
* ``exterior_*.png``: las vistas de diagrama con su leyenda.

    venv/Scripts/python tools/tv2_real_comparar.py

Las etiquetas de las figuras van en ingles porque entran a un informe y a
una presentacion en ingles. No recalcula nada de la escena: si un numero no
cuadra, lo que hay que volver a correr es el ajuste o el render.
"""

import csv
import glob
import json
import math
import os
import sys

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "SIMULATION"))
import tv2_real_modelo as M  # noqa: E402

CAPTURAS = os.path.join(ROOT, "data", "captures")
#: La transformacion de pantalla, identica para real y render.
GANANCIA, GAMMA = 3.0, 0.45
#: Estaciones a lo largo del cordon, en metros de profundidad desde el par.
ESTACIONES = [0.3, 0.5, 0.75] + [float(v) for v in range(1, 20)] + [19.5]
ANCHOS_EN = (0.5, 2.0, 5.0, 10.0)


def srgb_a_lineal(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lineal_a_srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def pantalla(img8):
    """clip(3x)^0.45 sobre el valor de 8 bits. Devuelve uint8."""
    f = np.clip(img8.astype(np.float32) / 255.0 * GANANCIA, 0.0, 1.0) ** GAMMA
    return (f * 255.0 + 0.5).astype(np.uint8)


def fuente(tam):
    for nombre in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def leer_real(pos, lado="left"):
    return cv2.imread(os.path.join(CAPTURAS, M.POSICIONES[pos]["rafaga"],
                                   f"{lado}.jpg"))


def leer_render_lineal(pos, lado="left"):
    ruta = os.path.join(CAPTURAS, f"stereo_sim_tv2real_{pos}", f"{lado}.exr")
    if not os.path.exists(ruta):
        return None
    im = cv2.imread(ruta, cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)
    md = M.MEDIDO
    if im.shape[1] != md["ancho_px"]:
        im = cv2.resize(im, (md["ancho_px"], md["alto_px"]),
                        interpolation=cv2.INTER_LINEAR)
    return im


# ------------------------------------------------------------------ medir

def estaciones_px(pos, escena, lado="left"):
    """Cada estacion del cordon proyectada: (y, col, fila, tangente, ancho)."""
    pts = M.cordon(pos, escena["holgura_m"][pos], n=4000,
                   amarre=tuple(escena["amarre_m"]))
    pr = M.proyectar(pts, lado, escena["guinada_deg"], escena["cabeceo_deg"])
    ys = np.array([p[1] for p in pts])
    out = []
    for y in ESTACIONES:
        i = int(np.argmin(np.abs(ys - y)))
        i0, i1 = max(0, i - 3), min(len(pts) - 1, i + 3)
        c, f, prof = pr[i]
        if not math.isfinite(c):
            continue
        t = np.array([pr[i1][0] - pr[i0][0], pr[i1][1] - pr[i0][1]])
        nt = np.linalg.norm(t)
        t = t / nt if nt > 1e-9 else np.array([1.0, 0.0])
        ancho = M.MEDIDO["fx_px"] * M.MEDIDO["cordon_diametro_mm"] / 1000.0 / prof
        out.append(dict(y=y, col=c, fila=f, tang=t, ancho=ancho, prof=prof))
    return out


def medir(lin, est):
    """Perfil transversal al cordon en una estacion de una imagen lineal BGR.

    Busca el cordon por su color (amarillo: min(R, G) - B) en una ventana a
    cada lado de donde el modelo lo pone, y mide alli el brillo (R + G) / 2
    sobre el fondo local, el ancho a media altura y el corrimiento respecto
    del modelo. Devuelve None en ``col`` si no hay nada sobre el ruido.
    """
    h, w = lin.shape[:2]
    medio = max(45.0, 3.0 * est["ancho"])
    paso = 0.25
    s = np.arange(-medio, medio + paso, paso)
    prom = int(min(12, max(2, round(est["ancho"]))))
    tt = np.arange(-prom, prom + 1)
    t = est["tang"]
    n = np.array([-t[1], t[0]])
    xs = est["col"] + s[None, :] * n[0] + tt[:, None] * t[0]
    ys = est["fila"] + s[None, :] * n[1] + tt[:, None] * t[1]
    dentro = (xs > 1) & (xs < w - 2) & (ys > 1) & (ys < h - 2)
    if dentro.mean() < 0.6:
        return dict(detectado=False, fuera=True)
    muestra = cv2.remap(lin, xs.astype(np.float32), ys.astype(np.float32),
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    perfil = muestra.mean(0)                       # (len(s), 3) BGR
    amar = np.minimum(perfil[:, 2], perfil[:, 1]) - perfil[:, 0]
    lum = (perfil[:, 2] + perfil[:, 1]) / 2.0
    k = int(1.0 / paso)
    nucleo = np.ones(k) / k
    amar_s = np.convolve(amar, nucleo, mode="same")
    i = int(np.argmax(amar_s))
    lejos = np.abs(s - s[i]) > max(12.0, 2.0 * est["ancho"])
    if lejos.sum() < 10:
        return dict(detectado=False, fuera=False)
    fondo = float(np.median(lum[lejos]))
    ruido_a = float(np.std(amar_s[lejos])) + 1e-6
    snr = (amar_s[i] - float(np.median(amar_s[lejos]))) / ruido_a
    pico = float(lum[max(0, i - 1):i + 2].mean() - fondo)
    if snr < 6.0 or pico <= 0.0:
        return dict(detectado=False, fuera=False, snr=float(snr))
    # ancho a media altura alrededor del pico
    mitad = pico / 2.0
    a = i
    while a > 0 and lum[a] - fondo > mitad:
        a -= 1
    b = i
    while b < len(s) - 1 and lum[b] - fondo > mitad:
        b += 1
    fwhm = (b - a) * paso
    centro = (s[a] + s[b]) / 2.0
    dentro_fwhm = lum[a:b + 1] - fondo
    return dict(detectado=True, fuera=False, snr=float(snr),
                col=float(est["col"] + centro * n[0]),
                fila=float(est["fila"] + centro * n[1]),
                corrimiento=float(centro), ancho=float(fwhm), pico=pico,
                medio=float(dentro_fwhm.mean()),
                flujo=float((lum - fondo)[max(0, a - 4):b + 5].sum() * paso))


def salida_del_cuadro(lin, escena, pos):
    """Fila en que el cordon cruza el borde derecho (columnas 4040 a 4054)."""
    w = lin.shape[1]
    franja = lin[:, w - 16:w - 1].mean(1)
    amar = np.minimum(franja[:, 2], franja[:, 1]) - franja[:, 0]
    amar = cv2.GaussianBlur(amar.reshape(-1, 1), (1, 0), 3.0).ravel()
    i = int(np.argmax(amar))
    ruido = float(np.std(amar[:800]))
    if amar[i] < 8.0 * ruido:
        return None
    return i


# ------------------------------------------------------------------ lux

def sonda_lux(sufijo=""):
    ruta = os.path.join(M.SALIDA, f"sonda_lux{sufijo}.exr")
    if not os.path.exists(ruta):
        return None
    im = cv2.imread(ruta, cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float64)
    perfil = im[5:15].mean(axis=(0, 2)) * math.pi * M.LER
    n = len(perfil)
    out = []
    for y in range(20):
        yy = 0.2 if y == 0 else y
        c = int(round(yy / 20.0 * n))
        out.append(float(perfil[max(0, c - 5):c + 6].mean()))
    return out, perfil


def figura_lux(escena):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    med = np.array(M.LUX_MEDIDO, float)
    ana = np.array(M.perfil_lux(escena))
    partes = np.array(M.perfil_lux(escena, por_foco=True))
    s = sonda_lux()
    sonda = np.array(s[0]) if s else np.full(20, np.nan)
    sim = sonda if s else ana

    with open(os.path.join(M.SALIDA, "lux_simulado_vs_medido.csv"), "w",
              newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["y_m", "lux_medido", "lux_simulado_sonda_render",
                     "lux_modelo_analitico_directo", "simulado_menos_medido",
                     "simulado_sobre_medido", "entra_en_rms_1_a_17",
                     "foco1", "foco2", "foco3", "foco4", "foco5"])
        for y in range(20):
            wr.writerow([y, int(med[y]), round(sim[y], 1), round(ana[y], 1),
                         round(sim[y] - med[y], 1),
                         round(sim[y] / med[y], 3), int(1 <= y <= 17)]
                        + [round(v, 1) for v in partes[y]])
    rms = float(np.sqrt(np.mean((sim - med)[1:18] ** 2)))
    rel = float(np.sqrt(np.mean(((sim - med) / med)[1:18] ** 2)))
    sesgo = float(np.mean((sim - med)[1:18]))

    fig, ax = plt.subplots(figsize=(12, 5.6), dpi=200)
    ys = np.arange(20)
    if s:
        yy = np.arange(len(s[1])) / len(s[1]) * 20.0
        ax.plot(yy, s[1], color="#2a6fb0", lw=1.6,
                label="Blender probe render, continuous")
    ax.plot(ys, sim, "o", color="#2a6fb0", ms=6,
            label="Simulated at the reading points")
    ax.plot(ys, med, "s-", color="#111111", ms=6, lw=1.0,
            label="Measured, Sekonic L-858D, 11 Dec 2026")
    for i, y in enumerate(M.MEDIDO["foco_y_m"]):
        ax.axvline(y, color="#c98a00", lw=0.8, ls=":")
        ax.text(y, 4950, f"fixture {i + 1}\n{escena['candela'][i] / 1000:.0f} kcd",
                ha="center", va="top", fontsize=8, color="#8a5f00")
    ax.axvspan(17.5, 19.5, color="#000000", alpha=0.06)
    ax.text(18.5, 600, "dark end\n50 and 5 lx", ha="center", fontsize=8)
    ax.set_xlim(-0.5, 19.5)
    ax.set_ylim(0, 5000)
    ax.set_xticks(ys)
    ax.set_xlabel("Distance along the taut cord from the cameras, y (m)")
    ax.set_ylabel("Illuminance on a vertical receptor facing the fixtures (lx)")
    ax.set_title("TV2 session, 11 Dec 2026: measured illuminance against the "
                 "fitted five-fixture model\n"
                 f"RMS error over y = 1 to 17 m: {rms:.0f} lx "
                 f"({100 * rel:.0f}% relative RMS), mean bias {sesgo:+.0f} lx",
                 fontsize=10)
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(os.path.join(M.SALIDA, "lux_simulado_vs_medido.png"))
    plt.close(fig)
    return dict(rms=rms, rel=rel, sesgo=sesgo, sim=sim.tolist(),
                ana=ana.tolist(), con_sonda=bool(s))


# ------------------------------------------------------------------ figuras

def _panel(img8, ancho, alto):
    return cv2.resize(pantalla(img8), (ancho, alto),
                      interpolation=cv2.INTER_AREA)


def _texto(img_bgr, lineas, tam=26, alto=None):
    """Franja negra con texto, para pegar arriba o abajo de un panel."""
    w = img_bgr.shape[1]
    f = fuente(tam)
    alto = alto or int(tam * 1.5 * len(lineas) + tam * 0.6)
    tira = Image.new("RGB", (w, alto), (16, 16, 16))
    d = ImageDraw.Draw(tira)
    for i, linea in enumerate(lineas):
        d.text((16, int(tam * 0.35 + i * tam * 1.45)), linea,
               fill=(235, 235, 235), font=f)
    return cv2.cvtColor(np.array(tira), cv2.COLOR_RGB2BGR)


def figuras(reales, renders8, k):
    pie = (f"Same display transform on both panels: clip({GANANCIA:.0f} x)^"
           f"{GAMMA}. Render exposure is one scalar for all four positions "
           f"({k:.3f}), set on the taut cord.")
    chicos = {}
    for pos, real in reales.items():
        if renders8.get(pos) is None:
            continue
        a = _panel(real, 1200, 900)
        b = _panel(renders8[pos], 1200, 900)
        ta = _texto(a, [f"REAL, left camera: {M.POSICIONES[pos]['titulo']}",
                        f"burst {M.POSICIONES[pos]['rafaga']}"], 24)
        tb = _texto(b, ["BLENDER, left camera: as-measured scene",
                        "4056 x 3040, fx = 5746 px, pinhole, no sensor noise"],
                    24)
        arriba = np.hstack([ta, tb])
        fig = np.vstack([arriba, np.hstack([a, b]),
                         _texto(np.hstack([a, b]), [pie], 22)])
        cv2.imwrite(os.path.join(M.SALIDA, f"comparacion_{pos}.png"), fig,
                    [cv2.IMWRITE_PNG_COMPRESSION, 9])
        chicos[pos] = (_panel(real, 600, 450), _panel(renders8[pos], 600, 450))
    if len(chicos) == 4:
        cab = np.hstack([_texto(chicos[p][0], [M.POSICIONES[p]["titulo"]], 20)
                         for p in M.POSICIONES])
        fila_r = np.hstack([chicos[p][0] for p in M.POSICIONES])
        fila_s = np.hstack([chicos[p][1] for p in M.POSICIONES])
        t1 = _texto(fila_r, ["Top row: REAL left frames, TV2 studio, "
                             "11 Dec 2026.   Bottom row: BLENDER renders of "
                             "the as-measured scene."], 22)
        fig = np.vstack([t1, cab, fila_r, fila_s, _texto(fila_r, [pie], 20)])
        cv2.imwrite(os.path.join(M.SALIDA, "comparacion_cuatro.png"), fig,
                    [cv2.IMWRITE_PNG_COMPRESSION, 9])


def leyendas_exterior():
    """Pone la leyenda a las vistas de diagrama y rotula la planta."""
    hechas = []
    for crudo in sorted(glob.glob(os.path.join(M.SALIDA,
                                               "exterior_*_crudo.png"))):
        img = Image.open(crudo).convert("RGB")
        w, h = img.size
        d = ImageDraw.Draw(img)
        if "planta" in os.path.basename(crudo):
            esc = h / 27.0                         # px por metro

            def px(x, y):
                return (w / 2 + (x - 2.1) * esc, h / 2 - (y - 9.5) * esc)
            f = fuente(26)
            for pos, col in (("izq1", (120, 200, 255)), ("izq2", (120, 200, 255)),
                             ("der", (120, 200, 255))):
                x = M.POSICIONES[pos]["x"]
                d.line([px(0, 0), px(x, 19.9)], fill=col, width=3)
                d.ellipse([px(x, 19.9)[0] - 8, px(x, 19.9)[1] - 8,
                           px(x, 19.9)[0] + 8, px(x, 19.9)[1] + 8], outline=col,
                          width=3)
                d.text((px(x, 19.9)[0] - 60, px(x, 19.9)[1] - 44),
                       f"x = {x:+.2f} m", fill=col, font=f)
            d.text((px(-0.28, 19.9)[0] - 20, px(0, 19.9)[1] - 80),
                   "post, taut", fill=(255, 190, 90), font=f)
            d.text((px(-2.6, 0.2)), "stereo pair", fill=(235, 235, 235), font=f)
            for i, y in enumerate(M.MEDIDO["foco_y_m"]):
                d.text(px(6.2, y + 0.25), f"fixture {i + 1}, y = {y:.2f} m",
                       fill=(235, 235, 235), font=f)
            d.text(px(-5.1, 10.5), "black wall", fill=(235, 235, 235), font=f)
            d.text(px(0.5, 21.6), "far wall, light grey, 22 m",
                   fill=(40, 40, 40), font=f)
            d.text(px(2.4, 11.0), "flags", fill=(235, 235, 235), font=f)
            d.line([px(-5.0, -3.0), px(0.0, -3.0)], fill=(235, 235, 235), width=3)
            d.text(px(-5.0, -2.9), "5 m", fill=(235, 235, 235), font=f)
        arr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        pie = _texto(arr, [
            "Diagram view of the TV2 set as measured on 11 Dec 2026 (Blender). "
            "Cord drawn 30 x thicker, room brightened with a fill light.",
            "Fixtures, flags, cord, post and stereo pair are at their measured "
            "positions. This is not the lighting of the experiment."], 24)
        final = crudo.replace("_crudo.png", ".png")
        cv2.imwrite(final, np.vstack([arr, pie]),
                    [cv2.IMWRITE_PNG_COMPRESSION, 9])
        os.remove(crudo)
        hechas.append(final)
    return hechas


# ------------------------------------------------------------------ driver

def main():
    escena = M.leer_escena()
    os.makedirs(os.path.join(M.SALIDA, "vistas"), exist_ok=True)

    lux = figura_lux(escena)
    print(f"[lux] RMS 1..17 = {lux['rms']:.0f} lx, relativo "
          f"{100 * lux['rel']:.0f} %, sesgo {lux['sesgo']:+.0f} lx, "
          f"sonda: {lux['con_sonda']}")
    print("[lux] 0, 18, 19 m simulado:", [round(lux['sim'][i]) for i in (0, 18, 19)])

    reales = {pos: leer_real(pos) for pos in M.POSICIONES}
    lin_real = {pos: srgb_a_lineal(im.astype(np.float32) / 255.0)
                for pos, im in reales.items()}
    lin_sim = {pos: leer_render_lineal(pos) for pos in M.POSICIONES}

    # La exposicion del render: UN escalar, la mediana del cociente de brillo
    # del cordon real sobre el del render en las estaciones del cordon tenso.
    k = 1.0
    if lin_sim.get("tenso") is not None:
        coc = []
        for est in estaciones_px("tenso", escena):
            a, b = medir(lin_real["tenso"], est), medir(lin_sim["tenso"], est)
            if a.get("detectado") and b.get("detectado"):
                coc.append(a["medio"] / b["medio"])
        if coc:
            k = float(np.median(coc))
    print(f"[exposicion] k = {k:.4f}")

    renders8 = {}
    for pos in M.POSICIONES:
        for lado in ("left", "right"):
            sim = lin_sim[pos] if lado == "left" else leer_render_lineal(pos, lado)
            real = reales[pos] if lado == "left" else leer_real(pos, lado)
            chico = cv2.resize(pantalla(real), (1014, 760),
                               interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(M.SALIDA, "vistas",
                                     f"{pos}_{lado}_real_gain3_gamma045.jpg"),
                        chico, [cv2.IMWRITE_JPEG_QUALITY, 88])
            if sim is None:
                continue
            img8 = (lineal_a_srgb(sim * k) * 255.0 + 0.5).astype(np.uint8)
            if lado == "left":
                renders8[pos] = img8
            # el cuadro completo, como lo escribiria la camara, junto al EXR
            cv2.imwrite(os.path.join(CAPTURAS, f"stereo_sim_tv2real_{pos}",
                                     f"{lado}.jpg"), img8,
                        [cv2.IMWRITE_JPEG_QUALITY, 95])
            chico = cv2.resize(pantalla(img8), (1014, 760),
                               interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(M.SALIDA, "vistas",
                                     f"{pos}_{lado}_render_gain3_gamma045.jpg"),
                        chico, [cv2.IMWRITE_JPEG_QUALITY, 88])

    figuras(reales, renders8, k)

    # ---- medidas
    filas, resumen = [], {}
    for pos in M.POSICIONES:
        sim = lin_sim[pos]
        sim_k = None if sim is None else np.clip(sim * k, 0.0, 1.0)
        ests = estaciones_px(pos, escena)
        res = dict(real=[], render=[])
        for est in ests:
            a = medir(lin_real[pos], est)
            b = medir(sim_k, est) if sim_k is not None else dict(detectado=False)
            res["real"].append(a)
            res["render"].append(b)

            def v(m, clave, nd=1):
                return round(m[clave], nd) if m.get("detectado") else ""
            filas.append([pos, est["y"], round(est["col"], 1),
                          round(est["fila"], 1), round(est["ancho"], 2),
                          int(bool(a.get("detectado"))), v(a, "col"), v(a, "fila"),
                          v(a, "ancho", 2), v(a, "medio", 4), v(a, "flujo", 4),
                          int(bool(b.get("detectado"))), v(b, "col"), v(b, "fila"),
                          v(b, "ancho", 2), v(b, "medio", 4), v(b, "flujo", 4)])
        pts = M.cordon(pos, escena["holgura_m"][pos], n=3,
                       amarre=tuple(escena["amarre_m"]))
        poste = M.proyectar([pts[-1]], "left", escena["guinada_deg"],
                            escena["cabeceo_deg"])[0]
        sal_real = salida_del_cuadro(lin_real[pos], escena, pos)
        sal_sim = None if sim_k is None else salida_del_cuadro(sim_k, escena, pos)

        def lejos(lista):
            ys = [e["y"] for e, m in zip(ests, lista) if m.get("detectado")]
            return max(ys) if ys else None

        def brillo(lista):
            return [m["medio"] for m in lista if m.get("detectado")]
        resumen[pos] = dict(
            poste_real=escena["poste_px_marcado"][pos],
            poste_render=[round(poste[0], 1), round(poste[1], 1)],
            salida_real=sal_real, salida_render=sal_sim,
            lejos_real=lejos(res["real"]), lejos_render=lejos(res["render"]),
            brillo_real=float(np.mean(brillo(res["real"]))) if brillo(res["real"]) else None,
            brillo_render=float(np.mean(brillo(res["render"]))) if brillo(res["render"]) else None,
            anchos={y: (next((m.get("ancho") for e, m in zip(ests, res["real"])
                              if e["y"] == y and m.get("detectado")), None),
                        next((m.get("ancho") for e, m in zip(ests, res["render"])
                              if e["y"] == y and m.get("detectado")), None),
                        next((e["ancho"] for e in ests if e["y"] == y), None))
                    for y in ANCHOS_EN},
            corrimiento_real=[(e["y"], round(m["corrimiento"], 1))
                              for e, m in zip(ests, res["real"]) if m.get("detectado")],
            corrimiento_render=[(e["y"], round(m["corrimiento"], 1))
                                for e, m in zip(ests, res["render"]) if m.get("detectado")],
            perfil_real=[(e["y"], round(m["medio"], 4))
                         for e, m in zip(ests, res["real"]) if m.get("detectado")],
            perfil_render=[(e["y"], round(m["medio"], 4))
                           for e, m in zip(ests, res["render"]) if m.get("detectado")])

    with open(os.path.join(M.SALIDA, "medidas_real_vs_render.csv"), "w",
              newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["posicion", "y_m", "modelo_col", "modelo_fila",
                     "ancho_geometrico_px", "real_detectado", "real_col",
                     "real_fila", "real_ancho_fwhm_px", "real_brillo_lineal",
                     "real_flujo", "render_detectado", "render_col",
                     "render_fila", "render_ancho_fwhm_px",
                     "render_brillo_lineal", "render_flujo"])
        wr.writerows(filas)

    def n(v, fmt="{:.0f}"):
        return "no se ve" if v is None else fmt.format(v)
    lineas = ["| posicion | magnitud | real | render |", "|---|---|---|---|"]
    for pos, r in resumen.items():
        lineas.append(f"| {pos} | punta del poste, columna y fila | "
                      f"{r['poste_real'][0]}, {r['poste_real'][1]} | "
                      f"{r['poste_render'][0]:.0f}, {r['poste_render'][1]:.0f} |")
        for y, (a, b, g) in r["anchos"].items():
            lineas.append(f"| {pos} | ancho del cordon a {y:g} m, px "
                          f"(geometrico {g:.1f}) | {n(a, '{:.1f}')} | "
                          f"{n(b, '{:.1f}')} |")
        lineas.append(f"| {pos} | brillo medio del cordon, lineal 0 a 1 | "
                      f"{n(r['brillo_real'], '{:.3f}')} | "
                      f"{n(r['brillo_render'], '{:.3f}')} |")
        lineas.append(f"| {pos} | ultima estacion donde se ve el cordon, m | "
                      f"{n(r['lejos_real'], '{:g}')} | "
                      f"{n(r['lejos_render'], '{:g}')} |")
        lineas.append(f"| {pos} | sale por el borde derecho en la fila | "
                      f"{n(r['salida_real'])} | {n(r['salida_render'])} |")
    with open(os.path.join(M.SALIDA, "tabla_medidas.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")
    with open(os.path.join(M.SALIDA, "resumen_medidas.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(exposicion_k=k, lux=lux, posiciones=resumen), fh,
                  indent=1)
    print("\n".join(lineas))
    for pos, r in resumen.items():
        print(pos, "brillo real  ", r["perfil_real"])
        print(pos, "brillo render", r["perfil_render"])
        print(pos, "corr real  ", r["corrimiento_real"])
        print(pos, "corr render", r["corrimiento_render"])

    for f in leyendas_exterior():
        print("[exterior]", f)


if __name__ == "__main__":
    main()
