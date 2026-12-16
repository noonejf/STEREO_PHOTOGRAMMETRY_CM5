"""Geometria y fotometria de la sesion TV2 del 11 de diciembre de 2026.

Este modulo no importa ``bpy``. Lo usan por igual el script de Blender
(``render_tv2_real.py``) y los de analisis (``tools/tv2_real_ajustar.py`` y
``tools/tv2_real_comparar.py``), para que la escena que se renderiza y la
que se ajusta sean la misma por construccion y no dos copias.

Convencion de ejes, la del registro de la sesion: el piso es xy, el cordon
sale de las camaras hacia +y, la fila de focos queda en +x (a la DERECHA
vista desde la camara) y z es hacia arriba. El origen esta en el piso, bajo
el punto medio entre los dos lentes.

Todo lo que esta en ``MEDIDO`` sale de
``Documentation/LINKU_Experiment_TV2/Registro_20261211/``. Lo que se ajusta
(intensidad y apunte de los focos, holgura del cordon, guinada del par) no
vive aqui: lo escribe ``tools/tv2_real_ajustar.py`` en
``SIMULATION/experimentos/tv2_real_11dic/escena.json``.
"""

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SALIDA = os.path.join(HERE, "experimentos", "tv2_real_11dic")
ESCENA_JSON = os.path.join(SALIDA, "escena.json")

MEDIDO = dict(
    # par estereo
    lente_z_m=1.37,
    baseline_mm=150.0,
    fx_px=5746.0,              # focal efectiva de los cuadros de rafaga
    ancho_px=4056, alto_px=3040, pixel_um=1.55,
    f_numero=8.0,
    # cordon
    cordon_diametro_mm=1.5,
    poste_y_m=19.9,
    poste_z_m=1.55,            # "1.5 a 1.6 m", no se midio por posicion
    # focos
    foco_x_m=5.54,
    foco_z_m=3.35,
    foco_y_m=(1.10, 5.10, 8.75, 12.25, 16.95),
    foco_kelvin=5600.0,
    # sala
    pared_izq_x_m=-5.36,
    pared_fondo_y_m=22.0,
    ancho_sala_m=15.0,         # del levantamiento previo del TV2
    fondo_sala_m=30.0,
    alto_sala_m=7.0,           # SUPUESTO, parrilla negra, no entra en nada
)

#: Extremo lejano del cordon en las cuatro posiciones, x a 19.9 m.
POSICIONES = {
    "tenso":  dict(x=-0.28, rafaga="stereo_20261211_153215_0015",
                   titulo="taut, far end at x = -0.28 m"),
    "izq1":   dict(x=-1.35, rafaga="stereo_20261211_160227_0015",
                   titulo="slack, far end at x = -1.35 m"),
    "izq2":   dict(x=-4.12, rafaga="stereo_20261211_160632_0015",
                   titulo="slack, far end at x = -4.12 m"),
    "der":    dict(x=+4.41, rafaga="stereo_20261211_161002_0015",
                   titulo="slack, far end at x = +4.41 m"),
}

#: Lectura del Sekonic, receptor vertical mirando a +x, una por metro.
LUX_MEDIDO = (1300, 2700, 1900, 2200, 3400, 2600, 1400, 1800, 4500, 3000,
              2700, 3400, 3000, 1300, 1100, 2400, 3200, 1800, 50, 5)

#: Bandera negra de cada foco. Las dimensiones se LEYERON de las fotos 145,
#: 153 y 203 (un floppy de 1.2 m abierto hacia abajo), no se midieron.
BANDERA = dict(ancho_m=1.2, z0_m=0.4, z1_m=3.1, distancia_m=1.5)

LER = 132800.0 / 1361.0


# ------------------------------------------------------------------ cordon

def catenaria(p0, p1, largo, n=400):
    """Catenaria de longitud ``largo`` entre dos puntos, en su plano vertical.

    Devuelve ``n`` puntos (x, y, z). Si ``largo`` no supera la cuerda en mas
    de una parte en 1e7 devuelve la recta, que es el limite.
    """
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    d = math.hypot(dx, dy)
    cuerda = math.sqrt(d * d + dz * dz)
    if largo <= cuerda * (1.0 + 1e-7):
        return [(p0[0] + dx * i / (n - 1), p0[1] + dy * i / (n - 1),
                 p0[2] + dz * i / (n - 1)) for i in range(n)]
    # sqrt(L^2 - h^2) = 2 a sinh(d / 2a), se resuelve por biseccion en a.
    objetivo = math.sqrt(largo * largo - dz * dz)
    lo, hi = d / 1400.0, d * 1e6
    for _ in range(200):
        a = math.sqrt(lo * hi)
        arg = d / (2.0 * a)
        val = 2.0 * a * math.sinh(arg) if arg < 700 else float("inf")
        if val > objetivo:
            lo = a
        else:
            hi = a
    a = math.sqrt(lo * hi)
    u0 = d / 2.0 - a * math.atanh(dz / largo)
    base = math.cosh(-u0 / a)
    pts = []
    for i in range(n):
        u = d * i / (n - 1)
        z = p0[2] + a * (math.cosh((u - u0) / a) - base)
        t = u / d
        pts.append((p0[0] + dx * t, p0[1] + dy * t, z))
    return pts


def cordon(posicion, holgura_m, poste_z=None, n=400, amarre=(0.0, 0.0, 0.0)):
    """El cordon de una posicion: del amarre entre los lentes al poste.

    ``holgura_m`` es cuanto mas largo que la cuerda recta es el cordon. No se
    midio en la sesion: es el unico parametro de forma y se ajusta contra el
    cuadro real en ``tools/tv2_real_ajustar.py``.

    ``amarre`` es el corrimiento del nudo respecto del punto medio entre los
    dos lentes, en metros. El registro dice "entre los lentes, en su plano";
    la foto 125 lo muestra unos centimetros detras del frente de los lentes
    y mas cerca de uno que del otro, y a 20 cm de la camara un centimetro
    son casi 300 px, asi que tambien se ajusta.
    """
    p0 = (amarre[0], amarre[1], MEDIDO["lente_z_m"] + amarre[2])
    p1 = (POSICIONES[posicion]["x"], MEDIDO["poste_y_m"],
          MEDIDO["poste_z_m"] if poste_z is None else poste_z)
    cuerda = math.dist(p0, p1)
    return catenaria(p0, p1, cuerda + holgura_m, n)


# ------------------------------------------------------------------ camara

def proyectar(pts, lado="left", guinada_deg=0.0, cabeceo_deg=0.0):
    """Proyeccion estenopeica a pixeles del cuadro de 4056 x 3040.

    Guinada positiva gira el par hacia -x (a la izquierda), cabeceo positivo
    lo levanta. El par gira alrededor del punto medio entre lentes. Devuelve
    una lista de (columna, fila, profundidad_m); profundidad <= 0 es detras.
    """
    fx = MEDIDO["fx_px"]
    cx = MEDIDO["ancho_px"] / 2.0
    cy = MEDIDO["alto_px"] / 2.0
    s = -1.0 if lado == "left" else 1.0
    half = MEDIDO["baseline_mm"] / 2000.0
    g, p = math.radians(guinada_deg), math.radians(cabeceo_deg)
    cg, sg, cp, sp = math.cos(g), math.sin(g), math.cos(p), math.sin(p)
    # ejes de la camara en el mundo
    der = (cg, sg, 0.0)
    fwd = (-sg * cp, cg * cp, sp)
    arr = (sg * sp, -cg * sp, cp)
    c = (s * half * der[0], s * half * der[1], MEDIDO["lente_z_m"])
    out = []
    for x, y, z in pts:
        v = (x - c[0], y - c[1], z - c[2])
        prof = v[0] * fwd[0] + v[1] * fwd[1] + v[2] * fwd[2]
        if prof <= 1e-6:
            out.append((float("nan"), float("nan"), prof))
            continue
        a = v[0] * der[0] + v[1] * der[1] + v[2] * der[2]
        b = v[0] * arr[0] + v[1] * arr[1] + v[2] * arr[2]
        out.append((cx + fx * a / prof, cy - fx * b / prof, prof))
    return out


# ------------------------------------------------------------------ focos

def spot_mascara(cos_ang, spot_size_deg, blend):
    """La mascara de un SPOT de Cycles: smoothstep entre el borde y el nucleo.

    Es la formula de ``spot_attenuation`` de Cycles, escrita aqui para poder
    ajustar sin renderizar. El render de sonda la verifica despues.
    """
    ch = math.cos(math.radians(spot_size_deg) / 2.0)
    if cos_ang <= ch:
        return 0.0
    if blend <= 1e-9:
        return 1.0
    t = (cos_ang - ch) / ((1.0 - ch) * blend)
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def angulo_media_potencia(spot_size_deg, blend):
    """Angulo total en que la mascara vale 0.5, el "beam angle" de ficha."""
    ch = math.cos(math.radians(spot_size_deg) / 2.0)
    c = ch + 0.5 * (1.0 - ch) * blend
    return 2.0 * math.degrees(math.acos(min(1.0, c)))


def focos(escena):
    """Lista de focos con posicion, punto de apunte e intensidad."""
    out = []
    for i, y in enumerate(MEDIDO["foco_y_m"]):
        out.append(dict(
            pos=(MEDIDO["foco_x_m"], y, MEDIDO["foco_z_m"]),
            apunta=(0.0, y + escena["apunte_dy_m"][i], MEDIDO["lente_z_m"]),
            candela=escena["candela"][i]))
    return out


def banderas(escena):
    """Un rectangulo vertical por foco: (centro_xy, medio_ancho_xy, z0, z1).

    Cada bandera se para sobre la linea foco a camara, perpendicular a ella,
    que es lo que hace falta para que el lente no vea la boca del foco. La
    distancia al foco es ``BANDERA['distancia_m']`` salvo la del primero, que
    en las fotos 153 y 203 esta mucho mas cerca de la camara que de su foco y
    es un parametro del ajuste.
    """
    out = []
    w = BANDERA["ancho_m"] / 2.0
    for i, y in enumerate(MEDIDO["foco_y_m"]):
        fx_, fy_ = MEDIDO["foco_x_m"], y
        n = math.hypot(fx_, fy_)
        ux, uy = -fx_ / n, -fy_ / n          # del foco hacia la camara
        d = escena["bandera_dist_m"][i]
        lat = escena.get("bandera_lateral_m", [0.0] * 5)[i]
        px, py = -uy, ux                      # perpendicular en planta
        cx_, cy_ = fx_ + ux * d + px * lat, fy_ + uy * d + py * lat
        out.append(dict(centro=(cx_, cy_), medio=(px * w, py * w),
                        z0=BANDERA["z0_m"], z1=BANDERA["z1_m"]))
    return out


def _tapa(bandera, a, b):
    """True si el segmento a-b (3D) cruza el rectangulo de la bandera."""
    cx_, cy_ = bandera["centro"]
    mx, my = bandera["medio"]
    # plano vertical que contiene la bandera: normal n = (my, -mx)
    nx, ny = my, -mx
    da = (a[0] - cx_) * nx + (a[1] - cy_) * ny
    db = (b[0] - cx_) * nx + (b[1] - cy_) * ny
    if da * db >= 0.0:
        return False
    t = da / (da - db)
    x = a[0] + t * (b[0] - a[0])
    y = a[1] + t * (b[1] - a[1])
    z = a[2] + t * (b[2] - a[2])
    if not bandera["z0"] <= z <= bandera["z1"]:
        return False
    m2 = mx * mx + my * my
    s = ((x - cx_) * mx + (y - cy_) * my) / m2
    return -1.0 <= s <= 1.0


def lux(punto, normal, escena, radio_fuente=0.15, muestras=9,
        por_foco=False):
    """Iluminancia directa en ``punto`` sobre un receptor de normal dada.

    Fuente puntual con la mascara del spot, sombra de las banderas con
    penumbra (la boca del foco se muestrea como un segmento de
    ``2 * radio_fuente``). No incluye el reflejo del piso ni rebotes: eso lo
    agrega el render de sonda.
    """
    fl = focos(escena)
    bs = banderas(escena)
    partes = []
    for f in fl:
        p = f["pos"]
        ax = [f["apunta"][k] - p[k] for k in range(3)]
        na = math.sqrt(sum(c * c for c in ax))
        ax = [c / na for c in ax]
        v = [punto[k] - p[k] for k in range(3)]
        r = math.sqrt(sum(c * c for c in v))
        cos_ang = sum(v[k] * ax[k] for k in range(3)) / r
        m = spot_mascara(cos_ang, escena["spot_size_deg"],
                         escena["spot_blend"])
        cos_inc = -sum(v[k] * normal[k] for k in range(3)) / r
        if m <= 0.0 or cos_inc <= 0.0:
            partes.append(0.0)
            continue
        # visibilidad: la boca se muestrea a lo largo de y
        vis = 0
        for j in range(muestras):
            o = (j / (muestras - 1) - 0.5) * 2.0 * radio_fuente
            src = (p[0], p[1] + o, p[2])
            if not any(_tapa(b, src, punto) for b in bs):
                vis += 1
        partes.append(f["candela"] * m * cos_inc / (r * r) * vis / muestras)
    return partes if por_foco else sum(partes)


def perfil_lux(escena, ys=None, por_foco=False):
    """El perfil del fotometro: receptor vertical mirando a +x, a 1.37 m,
    sobre la linea del cordon tenso."""
    ys = list(range(20)) if ys is None else ys
    xt = POSICIONES["tenso"]["x"]
    out = []
    for y in ys:
        # la fila y = 0 se tomo 20 cm por delante de la estructura
        yy = 0.2 if y == 0 else y
        pt = (xt * yy / MEDIDO["poste_y_m"], yy, MEDIDO["lente_z_m"])
        out.append(lux(pt, (1.0, 0.0, 0.0), escena, por_foco=por_foco))
    return out


def leer_escena():
    with open(ESCENA_JSON, encoding="utf-8") as fh:
        return json.load(fh)
