"""Rotula las ilustraciones de render_ilustraciones_posts.py.

    python tools/rotular_ilustraciones_posts.py <carpeta de los renders>
    python tools/rotular_ilustraciones_posts.py <carpeta> --idioma en

**El texto vive en espanol y una sola vez.** Estas figuras nacieron con los
rotulos en ingles quemados en el pixel, para los posts del ISSSP, y de ahi
pasaron a la presentacion del estudio TV2, que es en espanol y para alguien
que no es del equipo. Mantener dos copias del guion se desincroniza sola,
asi que ahora el texto es espanol en el codigo y ``tools/idioma.py`` lo
traduce al vuelo, igual que fig_cuarto, fig_esfera y fig_renders. Con
``--idioma en`` las figuras salen en ingles y con ``_en`` pegado al nombre,
que es lo que cita ``Documentation/posts_issp.md``.

Al terminar llama a ``idioma.avisar()``: imprime lo que se pidio traducir y
no estaba, que es lo unico que impide que una frase cambie aqui y su
traduccion se quede con la version vieja.
"""
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import idioma as I  # noqa: E402

DST = os.path.join(ROOT, "Documentation", "Posts_ISSP", "figures")
ROSA, AZUL, GRIS = (255, 92, 176), (0, 122, 255), (70, 74, 82)

ap = argparse.ArgumentParser(description=__doc__,
                             formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("carpeta", help="donde dejo los PNG y los JSON el render")
ap.add_argument("--idioma", choices=("es", "en"), default="es")
args = ap.parse_args()
SRC = args.carpeta
I.usar(args.idioma)


def fuente(n):
    for f in ("seguisb.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default(n)


def abrir(n):
    with open(os.path.join(SRC, n + ".json")) as f:
        return (Image.open(os.path.join(SRC, n + ".png")).convert("RGBA"),
                json.load(f))


def texto(d, xy, s, color, n=46, anchor="mm"):
    d.multiline_text(xy, I.t(s), font=fuente(n), fill=color, anchor=anchor,
                     align="center")


def flecha(d, a, b, color, w=5):
    d.line([tuple(a), tuple(b)], fill=color, width=w)
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    d.polygon([tuple(b)] + [(b[0] - 24 * math.cos(t + s),
                             b[1] - 24 * math.sin(t + s)) for s in (.42, -.42)],
              fill=color)


def lienzo(w, h):
    return Image.new("RGBA", (w, h), (255, 255, 255, 255))


def guardar(img, nombre):
    ruta = os.path.join(DST, f"{nombre}{I.sufijo()}.png")
    img.convert("RGB").save(ruta, optimize=True)
    print(f"  {os.path.basename(ruta)}  {img.size[0]}x{img.size[1]}")
    return ruta


# Post 1: el soporte de frente, las dos camaras y los dos lentes
# El render viene de 900x640 y se pega sobre un lienzo mas ancho, porque
# los rotulos van fuera de la pieza y dentro no cabe ninguno.
im, p = abrir("post1")
DX, DY = 400, 70
out = lienzo(1700, 780)
out.alpha_composite(im, (DX, DY))
d = ImageDraw.Draw(out)
# El lado se decide por donde cae el punto en la imagen y no por el orden
# del JSON, que depende de desde que lado mire la camara del render.
for (cx, cy), (lx, ly) in zip(p["cam"], p["lente"]):
    cx, cy, lx, ly = cx + DX, cy + DY, lx + DX, ly + DY
    lado = +1 if cx > out.size[0] / 2 else -1
    n = 2 if lado > 0 else 1
    x_txt = 1505 if lado > 0 else 195
    texto(d, (x_txt, cy - 60), f"Camara {n}", ROSA)
    flecha(d, (x_txt - 125 * lado, cy - 45), (cx + 85 * lado, cy + 5), ROSA)
    texto(d, (x_txt, ly + 70), f"Lente camara {n}\n(8 mm)", AZUL)
    flecha(d, (x_txt - 150 * lado, ly + 55), (lx + 70 * lado, ly + 5), AZUL)
texto(d, (850, 745), "Ilustracion a partir del CAD", (150, 150, 155), 28)
guardar(out, "fig_post1_rig")

# Post 2: dos trozos del mismo cordon, enderezados y ampliados
im, p = abrir("post2")
out = lienzo(1600, 1180)
out.alpha_composite(im, (0, 520))
fondo = lienzo(*im.size)
fondo.alpha_composite(im)
d = ImageDraw.Draw(out)
for i, cx, col, s in ((22, 400, ROSA, "Parche A"), (378, 1200, AZUL, "Parche B")):
    x, y = p["curva"][i]
    x0, y0 = p["curva"][i - 4]
    x1, y1 = p["curva"][i + 4]
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    r = fondo.rotate(ang, center=(x, y), resample=Image.BICUBIC,
                     fillcolor=(255, 255, 255, 255))
    q = r.crop((int(x - 44), int(y - 44), int(x + 44), int(y + 44)))
    q = q.resize((400, 400), Image.LANCZOS)
    m = Image.new("L", (400, 400), 0)
    ImageDraw.Draw(m).ellipse((4, 4, 396, 396), fill=255)
    out.paste(q, (cx - 200, 110), m)
    d.ellipse((cx - 200, 110, cx + 200, 510), outline=col, width=8)
    texto(d, (cx, 60), s, col, 54)
    Y = y + 520
    d.ellipse((x - 44, Y - 44, x + 44, Y + 44), outline=col, width=6)
    d.line([(cx, 510), (x, Y - 44)], fill=col, width=5)
texto(d, (800, 310), "El mismo punto?", GRIS, 50)
texto(d, (800, 1125), "Ilustracion", (150, 150, 155), 28)
parches = out.copy()
guardar(out, "fig_post2_patches")

# Post 3: los rayos de las dos camaras se cruzan sobre la curva
im, p = abrir("post3")
out = lienzo(1600, 1430)
rayos = Image.new("RGBA", out.size, (0, 0, 0, 0))
dr = ImageDraw.Draw(rayos)
PTS = [p["curva"][i] for i in (4, 80, 160, 240, 320, 395)]
for c, col in zip(p["cams"], (ROSA, AZUL)):
    for q in PTS:
        dr.line([tuple(c), tuple(q)], fill=(*col, 175), width=4)
out.alpha_composite(rayos)
out.alpha_composite(im)
d = ImageDraw.Draw(out)
for x, y in PTS:
    d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=(255, 255, 255),
              outline=GRIS, width=6)
(ax, ay), (bx, by) = p["cams"]
# Anclados por el borde que mira a la camara, no por el centro: en
# espanol los dos rotulos son mas largos y, centrados a una distancia
# fija, la flecha arrancaba de dentro de la palabra.
texto(d, (ax - 180, ay - 110), "Camara izquierda", ROSA, anchor="rm")
flecha(d, (ax - 165, ay - 100), (ax - 25, ay - 30), ROSA)
texto(d, (bx + 180, by - 110), "Camara derecha", AZUL, anchor="lm")
flecha(d, (bx + 165, by - 100), (bx + 25, by - 30), AZUL)
texto(d, (800, 1325), "Una curva, vista dos veces, es una forma en 3D",
      GRIS, 50)
texto(d, (800, 1395), "Ilustracion", (150, 150, 155), 28)
curva_fig = out.copy()
guardar(out, "fig_post3_curve")

# Las dos de arriba, una al lado de la otra: el problema y la idea en una
# sola imagen. La armaba un guion suelto que nunca entro al repositorio, y
# es la que usa la lamina 4 de la presentacion del TV2.
alto = parches.size[1]
ancho_c = round(curva_fig.size[0] * alto / curva_fig.size[1])
par = lienzo(parches.size[0] + 40 + ancho_c, alto)
par.alpha_composite(parches, (0, 0))
par.alpha_composite(curva_fig.resize((ancho_c, alto), Image.LANCZOS),
                    (parches.size[0] + 40, 0))
guardar(par, "fig_post2_problem_solution")

# Post 4: la caja oscura abierta
im, p = abrir("post4")
out = lienzo(1600, 1330)
out.alpha_composite(im, (0, 40))
d = ImageDraw.Draw(out)


def pt(k, i=0):
    x, y = p[k][i]
    return x, y + 40


x, y = pt("rig")
# La flecha arranca donde acaba el rotulo, medido, y no a una distancia
# fija: "Soporte estereo" es mas ancho que "Stereo rig" y la flecha fija
# le salia de dentro de la palabra.
texto(d, (x - 430, y - 110), "Soporte estereo", ROSA)
borde = d.multiline_textbbox((x - 430, y - 110), I.t("Soporte estereo"),
                             font=fuente(46), anchor="mm")[2]
flecha(d, (borde + 22, y - 100), (x - 130, y + 10), ROSA)
x, y = pt("curva", 70)
texto(d, (180, 1120), "Cuerda", AZUL)
flecha(d, (235, 1095), (x, y + 8), AZUL)
x, y = pt("lamp")
texto(d, (1390, 190), "Lampara,\nnuestro Sol", AZUL)
flecha(d, (1390, 260), (x + 8, y - 12), AZUL)
texto(d, (800, 1290), "Ilustracion del CAD, sin el panel de delante",
      (150, 150, 155), 28)
guardar(out, "fig_post4_darkbox")

# Estudio: el render de la portada de la presentacion de Luis, sobre blanco
EXP = os.path.join(ROOT, "SIMULATION", "experimentos")
im = Image.open(os.path.join(EXP, "escenario", "tv2_tres_cuartos.png")).convert("RGB")
out = lienzo(1920, 1330)
out.paste(im, (0, 110))
d = ImageDraw.Draw(out)
texto(d, (960, 55), "Nuestra siguiente prueba: un cuarto oscuro entero",
      GRIS, 60)
# Las puntas de flecha van medidas sobre el render, no a ojo: el 3 de
# diciembre de 2026 las luminarias se corrieron 1.0 m a un lado para que
# su tripode no quede delante de las camaras, y las dos que senalaban a
# la fila y a la tela acabaron apuntando al piso vacio. Se localizan con
# los pixeles mas brillantes de la mitad de arriba (las cabezas) y los
# mas oscuros (el molton).
for a, b, s, col, t in (
        ((1430, 640), (1070, 400),
         "Luminarias sobre tripodes,\napuntando rectas hacia abajo",
         AZUL, (1560, 720)),
        ((300, 720), (500, 890), "Camaras estereo", ROSA, (250, 680)),
        ((1030, 960), (860, 800), "Cable, 18 m", ROSA, (1120, 1010)),
        ((760, 1150), (850, 925), "Tela negra", AZUL, (830, 1185))):
    x0, y0, x1, y1 = d.multiline_textbbox(t, I.t(s), font=fuente(46),
                                          anchor="mm", align="center")
    d.rounded_rectangle((x0 - 18, y0 - 12, x1 + 18, y1 + 12), 14, fill=(255, 255, 255))
    flecha(d, a, b, col, 6)
    texto(d, t, s, col)
texto(d, (960, 1260),
      "Simulacion en Blender. El cable y las camaras, dibujados mas "
      "grandes que en la realidad.", (120, 120, 125), 34)
guardar(out, "fig_post3_studio")

I.avisar()
