"""Rotula las ilustraciones de render_ilustraciones_posts.py.

    python tools/rotular_ilustraciones_posts.py <carpeta de los renders>
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "Documentation", "Posts_ISSP", "figures")
ROSA, AZUL, GRIS = (255, 92, 176), (0, 122, 255), (70, 74, 82)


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
    d.multiline_text(xy, s, font=fuente(n), fill=color, anchor=anchor,
                     align="center")


def flecha(d, a, b, color, w=5):
    d.line([tuple(a), tuple(b)], fill=color, width=w)
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    d.polygon([tuple(b)] + [(b[0] - 24 * math.cos(t + s),
                             b[1] - 24 * math.sin(t + s)) for s in (.42, -.42)],
              fill=color)


def lienzo(w, h):
    return Image.new("RGBA", (w, h), (255, 255, 255, 255))


# Post 2: dos trozos del mismo cordon, enderezados y ampliados
im, p = abrir("post2")
out = lienzo(1600, 1180)
out.alpha_composite(im, (0, 520))
fondo = lienzo(*im.size)
fondo.alpha_composite(im)
d = ImageDraw.Draw(out)
for i, cx, col, s in ((22, 400, ROSA, "Patch A"), (378, 1200, AZUL, "Patch B")):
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
texto(d, (800, 310), "Same point?", GRIS, 50)
texto(d, (800, 1125), "Illustration", (150, 150, 155), 28)
out.convert("RGB").save(os.path.join(DST, "fig_post2_patches.png"), optimize=True)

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
texto(d, (ax - 400, ay - 110), "Left camera", ROSA)
flecha(d, (ax - 260, ay - 110), (ax - 25, ay - 30), ROSA)
texto(d, (bx + 420, by - 110), "Right camera", AZUL)
flecha(d, (bx + 270, by - 110), (bx + 25, by - 30), AZUL)
texto(d, (800, 1325), "One curve, seen twice, becomes a shape in 3D", GRIS, 50)
texto(d, (800, 1395), "Illustration", (150, 150, 155), 28)
out.convert("RGB").save(os.path.join(DST, "fig_post3_curve.png"), optimize=True)

# Post 4: la caja oscura abierta
im, p = abrir("post4")
out = lienzo(1600, 1330)
out.alpha_composite(im, (0, 40))
d = ImageDraw.Draw(out)


def pt(k, i=0):
    x, y = p[k][i]
    return x, y + 40


x, y = pt("rig")
texto(d, (x - 430, y - 110), "Stereo rig", ROSA)
flecha(d, (x - 310, y - 110), (x - 130, y + 10), ROSA)
x, y = pt("curva", 70)
texto(d, (180, 1120), "Cord", AZUL)
flecha(d, (235, 1095), (x, y + 8), AZUL)
x, y = pt("lamp")
texto(d, (1390, 190), "Lamp,\nour Sun", AZUL)
flecha(d, (1390, 260), (x + 8, y - 12), AZUL)
texto(d, (800, 1290), "Illustration from our CAD, front panel removed",
      (150, 150, 155), 28)
out.convert("RGB").save(os.path.join(DST, "fig_post4_darkbox.png"), optimize=True)

# Estudio: el render de la portada de la presentacion de Luis, sobre blanco
EXP = os.path.join(ROOT, "SIMULATION", "experimentos")
im = Image.open(os.path.join(EXP, "escenario", "tv2_tres_cuartos.png")).convert("RGB")
out = lienzo(1920, 1330)
out.paste(im, (0, 110))
d = ImageDraw.Draw(out)
texto(d, (960, 55), "Our next test: a whole dark room", GRIS, 60)
for a, b, s, col, t in (
        ((1430, 640), (1130, 470), "Film lights,\npointing straight down", AZUL, (1560, 720)),
        ((300, 720), (500, 890), "Stereo cameras", ROSA, (250, 680)),
        ((1030, 960), (860, 800), "Cable, 18 m", ROSA, (1120, 1010)),
        ((760, 1150), (640, 1010), "Black cloth", AZUL, (830, 1185))):
    x0, y0, x1, y1 = d.multiline_textbbox(t, s, font=fuente(46), anchor="mm", align="center")
    d.rounded_rectangle((x0 - 18, y0 - 12, x1 + 18, y1 + 12), 14, fill=(255, 255, 255))
    flecha(d, a, b, col, 6)
    texto(d, t, s, col)
texto(d, (960, 1260), "Blender simulation. Cable and cameras drawn larger than real.", (120, 120, 125), 34)
out.convert("RGB").save(os.path.join(DST, "fig_post3_studio.png"), optimize=True)
