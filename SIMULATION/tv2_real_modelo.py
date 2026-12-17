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
    cordon_diametro_mm=1.0,   # Jose, 17 dic 2026; el cuaderno anoto 1.5,
                              # ninguno de los dos con calibrador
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

#: Bandera negra de cada foco. El tamano lo dio Luis el 17 de diciembre de
#: 2026: paneles de 48 x 48 pulgadas, dos por foco, puestos verticales y
#: desdoblados, o sea 48 x 96 pulgadas, 1.219 x 2.438 m. Se ven asi en las
#: fotos 145 y 168, con la costura a media altura. Antes se habian leido
#: 1.2 m de ancho de las fotos, que es la misma medida.
#:
#: La distancia de 1.7 m al foco se leyo de las fotos 153 y 194 y NO esta
#: medida. Lo que decide cuanta luz llega al cordon no es el alto por si
#: solo sino el alto JUNTO con esa distancia: el rayo que va de la boca al
#: cordon pasa a 2.742 m sobre el piso a 1.7 m del foco, asi que un borde
#: por debajo de eso no toca el cordon y uno por encima lo apaga entero. Con
#: el borde en 2.65 m la bandera no corta nada sobre el cordon y solo
#: ensombrece el piso; con 2.9 m lo tapa y el perfil de lux sale con 2260 lx
#: de error. Se deja en 2.65, el valor adoptado el 16 de diciembre, y el
#: borde inferior sale de restar el pano: 2.65 - 2.438 = 0.212 m.
#: Falta medir en sala la distancia foco-bandera y el alto del pie.
BANDERA = dict(ancho_m=1.219, alto_m=2.438, z0_m=0.212, z1_m=2.65,
               distancia_m=1.7)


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
    """Lista de focos con posicion, punto de apunte e intensidad.

    Cada foco apunta al cordon EN PERPENDICULAR: giro en planta cero, solo
    cabeceado hacia abajo, del foco a 3.35 m al cordon a 1.37 m. Asi se ve
    en la foto 153, con las cinco bocas de frente, y asi lo confirmo Jose el
    16 de diciembre de 2026. Una version anterior ajustaba ademas un
    corrimiento del apunte a lo largo del cordon, de hasta 1.27 m: eso giraba
    los focos hasta 13 grados en planta y no es lo que habia en la sala.
    """
    out = []
    for i, y in enumerate(MEDIDO["foco_y_m"]):
        out.append(dict(
            pos=(MEDIDO["foco_x_m"], y, MEDIDO["foco_z_m"]),
            apunta=(0.0, y, MEDIDO["lente_z_m"]),
            candela=escena["candela"][i]))
    return out


def banderas(escena):
    """Un rectangulo vertical por foco: (centro_xy, medio_ancho_xy, z0, z1).

    Las banderas forman una fila PARALELA a la de focos, cada una delante de
    su foco, entre el foco y el cordon (fotos 153, 168 y 194). No estan
    giradas hacia la camara. Lo que cortan es la parte baja del haz: en las
    fotos 133 y 203 el piso queda negro desde los focos hasta el cordon, y la
    luz llega al cordon por encima del borde superior. Por eso el alto de
    ese borde, ``bandera_z1_m``, es el parametro que decide cuanta luz pasa,
    y es el que se ajusta. ``bandera_dist_m`` es la distancia en x del foco a
    su bandera y ``bandera_lateral_m`` el corrimiento en y del centro.
    """
    out = []
    w = BANDERA["ancho_m"] / 2.0
    z1 = escena.get("bandera_z1_m", [BANDERA["z1_m"]] * 5)
    for i, y in enumerate(MEDIDO["foco_y_m"]):
        cx_ = MEDIDO["foco_x_m"] - escena["bandera_dist_m"][i]
        cy_ = y + escena.get("bandera_lateral_m", [0.0] * 5)[i]
        out.append(dict(centro=(cx_, cy_), medio=(0.0, w),
                        z0=BANDERA["z0_m"], z1=z1[i]))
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
    penumbra (la boca del foco se muestrea como un disco de radio
    ``radio_fuente``). No incluye el reflejo del piso ni rebotes: eso lo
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
        # visibilidad: la boca se muestrea como un disco, en y y en z,
        # porque la sombra que importa es la del borde SUPERIOR de la bandera
        vis = tot = 0
        for j in range(muestras):
            oy = (j / (muestras - 1) - 0.5) * 2.0 * radio_fuente
            for k in range(muestras):
                oz = (k / (muestras - 1) - 0.5) * 2.0 * radio_fuente
                if oy * oy + oz * oz > radio_fuente * radio_fuente * 1.0001:
                    continue
                tot += 1
                src = (p[0], p[1] + oy, p[2] + oz)
                if not any(_tapa(b, src, punto) for b in bs):
                    vis += 1
        partes.append(f["candela"] * m * cos_inc / (r * r) * vis / tot)
    return partes if por_foco else sum(partes)


def perfil_lux(escena, ys=None, por_foco=False, muestras=9):
    """El perfil del fotometro: receptor vertical mirando a +x, a 1.37 m,
    sobre la linea del cordon tenso."""
    ys = list(range(20)) if ys is None else ys
    xt = POSICIONES["tenso"]["x"]
    out = []
    for y in ys:
        # la fila y = 0 se tomo 20 cm por delante de la estructura
        yy = 0.2 if y == 0 else y
        pt = (xt * yy / MEDIDO["poste_y_m"], yy, MEDIDO["lente_z_m"])
        out.append(lux(pt, (1.0, 0.0, 0.0), escena, por_foco=por_foco,
                       muestras=muestras))
    return out


def leer_escena():
    with open(ESCENA_JSON, encoding="utf-8") as fh:
        return json.load(fh)
