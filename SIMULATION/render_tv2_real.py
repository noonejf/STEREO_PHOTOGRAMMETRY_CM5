"""La sesion TV2 del 11 de diciembre de 2026, reconstruida con lo MEDIDO.

No es el diseno previo a la sesion (``render_studio_iterations.py``, variantes
TV2*), es lo que hubo ese dia: cinco focos sobre pies a 3.35 m, a un costado
del cordon, cada uno con su bandera negra; piso de loseta negra brillante;
par estereo a 1.37 m con base de 150 mm; cordon de 1.5 mm amarrado entre los
lentes y a un poste a 19.9 m, en cuatro posiciones del extremo lejano.

    blender --background --python-exit-code 1 \
            --python SIMULATION/render_tv2_real.py -- --modo sonda
    blender --background --python-exit-code 1 \
            --python SIMULATION/render_tv2_real.py -- --modo estereo
    blender --background --python-exit-code 1 \
            --python SIMULATION/render_tv2_real.py -- --modo exterior

Los numeros medidos viven en ``tv2_real_modelo.py`` y los ajustados
(intensidad, apunte, holgura del cordon, guinada del par) en
``experimentos/tv2_real_11dic/escena.json``, que escribe
``tools/tv2_real_ajustar.py``. Este archivo no decide ninguno.

Modos:

* ``sonda``: quita el cordon y pone en su lugar una tira blanca lambertiana
  vertical mirando a +x, que es el receptor del fotometro. Una camara
  ortografica la mira de frente y el EXR lineal da la iluminancia metro a
  metro, con el reflejo del piso y los rebotes incluidos.
* ``estereo``: los pares izquierda/derecha de las cuatro posiciones, EXR
  lineal a la resolucion del sensor, con la focal de los cuadros de rafaga.
* ``exterior``: vistas de diagrama. El cordon se engorda y la sala se
  aclara, y por eso el nombre del archivo lo dice.

Reusa ``build_tv2_studio`` para la sala, el par estereo y la conversion de
candelas a watts de un SPOT, que alli esta medida y no supuesta.
"""

import argparse
import json
import math
import os
import sys
import time

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_tv2_studio as S  # noqa: E402
import tv2_real_modelo as M  # noqa: E402

#: Cuanto se engorda el cordon en las vistas de diagrama.
CORDON_FACTOR_DIAGRAMA = 30.0

#: Radio de la boca del reflector. LEIDO de las fotos, no medido.
RADIO_BOCA_M = 0.15


# ------------------------------------------------------------ materiales

def _principled(nombre, rgb, rugosidad=1.0, especular=0.0, emision=0.0):
    mat = bpy.data.materials.new(nombre)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rugosidad
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = especular
    elif "Specular" in b.inputs:
        b.inputs["Specular"].default_value = especular
    if emision > 0.0:
        for clave in ("Emission Color", "Emission"):
            if clave in b.inputs:
                b.inputs[clave].default_value = (1.0, 1.0, 1.0, 1.0)
                break
        b.inputs["Emission Strength"].default_value = emision
    return mat


def _cilindro(nombre, p0, p1, radio, mat, sombra=True):
    v = Vector(p1) - Vector(p0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radio,
                                        depth=v.length)
    obj = bpy.context.active_object
    obj.name = nombre
    obj.location = (Vector(p0) + Vector(p1)) / 2.0
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = v.to_track_quat("Z", "Y")
    obj.data.materials.append(mat)
    obj.visible_shadow = sombra
    return obj


def _pie(nombre, x, y, alto, mat, radio_patas=0.55, cuello=0.6, grosor=0.018):
    """Un pie de estudio: columna y tres patas. Esquematico."""
    _cilindro(f"{nombre}_col", (x, y, 0.0), (x, y, alto), grosor, mat)
    for k in range(3):
        a = 2.0 * math.pi * k / 3.0 + math.pi / 6.0
        _cilindro(f"{nombre}_pata{k}", (x, y, cuello),
                  (x + radio_patas * math.cos(a),
                   y + radio_patas * math.sin(a), 0.0), grosor * 0.8, mat)


def _plano(nombre, esquinas, mat):
    """Un cuadrilatero por sus cuatro esquinas, de dos caras."""
    mesh = bpy.data.meshes.new(nombre)
    mesh.from_pydata([tuple(e) for e in esquinas], [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(nombre, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


# ------------------------------------------------------------ escena

def construir(posicion, escena, diagrama=False, sonda=False):
    """Arma la escena de una posicion del cordon. Devuelve un dict de datos."""
    md = M.MEDIDO
    S._clear()
    S._build_world(stars=False)

    # --- sala. La caja de build_room va centrada en x y arranca en y = 0;
    # aqui la pared izquierda esta a 5.36 m del cordon y la del fondo a 22 m
    # de las camaras, asi que se construye y se corre.
    ancho, fondo, alto = md["ancho_sala_m"], md["fondo_sala_m"], md["alto_sala_m"]
    x_izq = md["pared_izq_x_m"]
    x_der = x_izq + ancho
    y_fondo = md["pared_fondo_y_m"]
    y_atras = y_fondo - fondo
    albedo_guardado = S.ROOM_ALBEDO
    S.ROOM_ALBEDO = 0.25 if diagrama else escena["albedo_sala"]
    sala = S.build_room(fondo, ancho, alto)
    S.ROOM_ALBEDO = albedo_guardado
    sala.location = ((x_izq + x_der) / 2.0, y_atras, 0.0)

    # Piso de loseta negra BRILLANTE. Es lo que el diseno previo no tenia:
    # alli era mate con albedo 0.02. Aqui lleva especular y poca rugosidad,
    # asi que refleja los focos y los charcos de luz se ven.
    piso_alb = 0.10 if diagrama else escena["piso_albedo"]
    piso = _plano("Piso", [(x_izq, y_atras, 0.002), (x_der, y_atras, 0.002),
                           (x_der, y_fondo, 0.002), (x_izq, y_fondo, 0.002)],
                  _principled("LosetaNegra", (piso_alb,) * 3,
                              rugosidad=escena["piso_rugosidad"],
                              especular=0.5))
    # Paredes gris claro: la del fondo y la de detras de los focos, hasta la
    # franja negra de arriba. Altura y albedo LEIDOS de las fotos 145 y 194.
    gris = _principled("ParedGris", (escena["pared_gris_albedo"],) * 3)
    e = 0.01
    _plano("ParedFondo", [(x_izq, y_fondo - e, 0.0), (x_der, y_fondo - e, 0.0),
                          (x_der, y_fondo - e, 4.0), (x_izq, y_fondo - e, 4.0)],
           gris)
    _plano("ParedDerecha", [(x_der - e, y_atras, 0.0), (x_der - e, y_fondo, 0.0),
                            (x_der - e, y_fondo, 4.0), (x_der - e, y_atras, 4.0)],
           gris)

    metal = _principled("Metal", (0.45, 0.45, 0.47), rugosidad=0.35,
                        especular=0.5)
    negro = _principled("Negro", (0.03, 0.03, 0.03))

    # --- cordon
    hol = escena["holgura_m"][posicion]
    pts = M.cordon(posicion, hol, n=800, amarre=tuple(escena["amarre_m"]))
    if sonda:
        # La tira del fotometro: vertical, mirando a +x, sobre el cordon
        # tenso, 20 cm de alto centrada a la altura de los lentes.
        xt = M.POSICIONES["tenso"]["x"]
        z0, z1 = md["lente_z_m"] - 0.10, md["lente_z_m"] + 0.10
        blanco = _principled("SondaBlanca", (1.0, 1.0, 1.0))
        _plano("Sonda", [(0.0, 0.0, z0), (xt * 20.0 / md["poste_y_m"], 20.0, z0),
                         (xt * 20.0 / md["poste_y_m"], 20.0, z1), (0.0, 0.0, z1)],
               blanco)
    else:
        curva = bpy.data.curves.new("CordonCurva", type="CURVE")
        curva.dimensions = "3D"
        sp = curva.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (px, py, pz) in enumerate(pts):
            sp.points[i].co = (px, py, pz, 1.0)
        radio = md["cordon_diametro_mm"] / 2000.0
        curva.bevel_depth = radio * (CORDON_FACTOR_DIAGRAMA if diagrama else 1.0)
        curva.bevel_resolution = 4
        cord = bpy.data.objects.new("Cordon", curva)
        bpy.context.collection.objects.link(cord)
        cord.data.materials.append(
            _principled("Dyneema", tuple(escena["cordon_rgb"])))

    # --- poste del extremo lejano
    xp = M.POSICIONES[posicion]["x"]
    _pie("Poste", xp, md["poste_y_m"], md["poste_z_m"], metal,
         radio_patas=0.45, cuello=0.5)

    # --- focos, cada uno con su pie y su bandera
    foco_cuerpo = _principled("FocoCuerpo", (0.02, 0.02, 0.02))
    for i, f in enumerate(M.focos(escena)):
        pos, apunta = Vector(f["pos"]), Vector(f["apunta"])
        eje = (apunta - pos).normalized()
        data = bpy.data.lights.new(f"Foco_{i + 1}", type="SPOT")
        data.energy = S.candela_to_watts_spot(f["candela"])
        data.spot_size = math.radians(escena["spot_size_deg"])
        data.spot_blend = escena["spot_blend"]
        data.shadow_soft_size = RADIO_BOCA_M
        obj = bpy.data.objects.new(data.name, data)
        obj.location = pos
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = eje.to_track_quat("-Z", "Y")
        bpy.context.collection.objects.link(obj)

        # La boca: un disco emisor que SOLO ve la camara. La luz la pone el
        # SPOT; el disco existe para que el lente vea un foco encendido
        # donde la bandera no lo tapa, como en el cuadro real.
        lum = f["candela"] / (math.pi * RADIO_BOCA_M ** 2) / S.LER
        bpy.ops.mesh.primitive_circle_add(vertices=32, radius=RADIO_BOCA_M,
                                          fill_type="NGON")
        boca = bpy.context.active_object
        boca.name = f"Boca_{i + 1}"
        boca.location = pos + eje * 0.02
        boca.rotation_mode = "QUATERNION"
        boca.rotation_quaternion = eje.to_track_quat("Z", "Y")
        boca.data.materials.append(
            _principled(f"BocaEmisora_{i + 1}", (0.0, 0.0, 0.0),
                        emision=(3.0 if diagrama else lum)))
        for attr in ("visible_diffuse", "visible_glossy",
                     "visible_transmission", "visible_shadow"):
            setattr(boca, attr, False)
        # cuerpo del foco, detras de la boca, sin sombra para no tapar nada
        _cilindro(f"FocoCuerpo_{i + 1}", pos - eje * 0.45, pos - eje * 0.01,
                  RADIO_BOCA_M * 1.05, foco_cuerpo, sombra=False)
        _pie(f"PieFoco_{i + 1}", pos.x + 0.25, pos.y, pos.z - 0.1, metal)

    for i, b in enumerate(M.banderas(escena)):
        cx_, cy_ = b["centro"]
        mx, my = b["medio"]
        _plano(f"Bandera_{i + 1}",
               [(cx_ - mx, cy_ - my, b["z0"]), (cx_ + mx, cy_ + my, b["z0"]),
                (cx_ + mx, cy_ + my, b["z1"]), (cx_ - mx, cy_ - my, b["z1"])],
               negro)
        # el pie de la bandera, corrido 10 cm hacia el foco
        _pie(f"PieBandera_{i + 1}", cx_ + 0.08, cy_ + 0.03, b["z1"], metal,
             radio_patas=0.4, cuello=0.35, grosor=0.012)

    # --- par estereo. build_stereo_pair lo pone mirando a +y; despues se le
    # da la guinada y el cabeceo ajustados, girando sobre el punto medio.
    focal_mm = md["fx_px"] * md["pixel_um"] * 1e-3
    cams = S.build_stereo_pair(focal_mm, md["baseline_mm"], md["lente_z_m"],
                               "axis", 0.0, 10.0, 0.0)
    g = math.radians(escena["guinada_deg"])
    p = math.radians(escena["cabeceo_deg"])
    half = md["baseline_mm"] / 2000.0
    for cam, s in zip(cams, (-1.0, 1.0)):
        cam.data.sensor_width = md["ancho_px"] * md["pixel_um"] * 1e-3
        cam.data.clip_start = 0.02
        cam.location = (s * half * math.cos(g), s * half * math.sin(g),
                        md["lente_z_m"])
        cam.rotation_euler = Euler((math.radians(90.0) + p, 0.0, g), "XYZ")

    if diagrama:
        # El prototipo, a la vista: una caja verde como la de las fotos, y
        # su pie. Y una luz de relleno, que NO es la del experimento.
        verde = _principled("Prototipo", (0.05, 0.45, 0.20), rugosidad=0.5)
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        caja = bpy.context.active_object
        caja.name = "Prototipo"
        caja.scale = (0.32, 0.22, 0.22)
        caja.location = (0.0, -0.12, md["lente_z_m"])
        caja.data.materials.append(verde)
        _pie("PiePrototipo", 0.0, -0.12, md["lente_z_m"] - 0.11, metal)
        relleno = bpy.data.lights.new("RellenoDiagrama", type="AREA")
        relleno.shape = "RECTANGLE"
        relleno.size, relleno.size_y = 13.0, 26.0
        relleno.energy = 9000.0
        ro = bpy.data.objects.new("RellenoDiagrama", relleno)
        ro.location = ((x_izq + x_der) / 2.0, (y_atras + y_fondo) / 2.0 + 3.0,
                       alto - 0.2)
        bpy.context.collection.objects.link(ro)
        ro.visible_camera = False

    return dict(pts=pts, x_izq=x_izq, x_der=x_der, y_fondo=y_fondo,
                y_atras=y_atras, focal_mm=focal_mm)


def _cycles(samples, ancho, alto, denoise=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        sc.cycles.device = "CPU"
    except Exception:
        pass
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = denoise
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.sample_clamp_indirect = 10.0
    sc.render.resolution_x = ancho
    sc.render.resolution_y = alto
    sc.render.resolution_percentage = 100
    return sc


def _salida_exr(sc):
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "16"
    sc.render.image_settings.exr_codec = "ZIP"


# ------------------------------------------------------------ modos

def modo_sonda(escena, samples, sufijo=""):
    construir("tenso", escena, sonda=True)
    md = M.MEDIDO
    xt = M.POSICIONES["tenso"]["x"]
    data = bpy.data.cameras.new("CamSonda")
    data.type = "ORTHO"
    data.ortho_scale = 20.0
    data.clip_start = 0.01
    data.clip_end = 5.0
    cam = bpy.data.objects.new("CamSonda", data)
    # 30 cm delante de la tira, del lado de los focos, mirando a -x. Tan
    # cerca para que ninguna bandera pueda quedar entre la camara y la tira.
    cam.location = (0.30 + xt * 10.0 / md["poste_y_m"], 10.0, md["lente_z_m"])
    cam.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(90.0)),
                               "XYZ")
    bpy.context.collection.objects.link(cam)
    # 1 cm por pixel: 2000 x 20, la tira mide 20 cm de alto.
    sc = _cycles(samples, 2000, 20, denoise=False)
    sc.cycles.sample_clamp_indirect = 0.0
    _salida_exr(sc)
    sc.render.image_settings.color_depth = "32"
    sc.camera = cam
    os.makedirs(M.SALIDA, exist_ok=True)
    ruta = os.path.join(M.SALIDA, f"sonda_lux{sufijo}.exr")
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    print(f"[sonda] {ruta}", flush=True)


def modo_estereo(escena, posiciones, lados, samples, escala):
    md = M.MEDIDO
    ancho = int(round(md["ancho_px"] * escala))
    alto = int(round(md["alto_px"] * escala))
    for pos in posiciones:
        info = construir(pos, escena)
        sc = _cycles(samples, ancho, alto)
        _salida_exr(sc)
        carpeta = os.path.join(ROOT, "data", "captures",
                               f"stereo_sim_tv2real_{pos}")
        os.makedirs(carpeta, exist_ok=True)
        tiempos = {}
        for lado in lados:
            sc.camera = bpy.data.objects["Cam_L" if lado == "left" else "Cam_R"]
            sc.render.filepath = os.path.join(carpeta, f"{lado}.exr")
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            tiempos[lado] = round(time.time() - t0, 1)
            print(f"[estereo] {pos} {lado} {tiempos[lado]} s", flush=True)
        meta = dict(
            capture_name=os.path.basename(carpeta),
            source="blender_simulation",
            script="SIMULATION/render_tv2_real.py",
            posicion=pos, extremo_lejano_x_m=M.POSICIONES[pos]["x"],
            rafaga_real=M.POSICIONES[pos]["rafaga"],
            medido=md, escena=escena,
            focal_mm=round(info["focal_mm"], 4),
            resolucion=[alto, ancho], escala=escala, samples=samples,
            view_transform="Standard, EXR lineal, sin exposicion",
            segundos=tiempos)
        ruta_meta = os.path.join(carpeta, "metadata.json")
        previo = {}
        if os.path.exists(ruta_meta):
            try:
                with open(ruta_meta, encoding="utf-8") as fh:
                    previo = json.load(fh).get("segundos", {})
            except Exception:
                previo = {}
        previo.update(tiempos)
        meta["segundos"] = previo
        with open(ruta_meta, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=2)


def _camara_vista(nombre, loc, mirando_a, lente=22.0, orto=None):
    data = bpy.data.cameras.new(nombre)
    if orto:
        data.type = "ORTHO"
        data.ortho_scale = orto
    else:
        data.lens = lente
        data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 200.0
    obj = bpy.data.objects.new(nombre, data)
    obj.location = loc
    v = Vector(mirando_a) - Vector(loc)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = v.to_track_quat("-Z", "Y")
    bpy.context.collection.objects.link(obj)
    return obj


def modo_exterior(escena, samples, posicion="tenso"):
    construir(posicion, escena, diagrama=True)
    md = M.MEDIDO
    vistas = {
        # como la foto 194: desde detras de las camaras, en alto
        "desde_camaras": ((-2.6, -5.5, 4.6), (1.6, 9.0, 0.9), 20.0, None),
        # desde el fondo, del lado de la pared negra, mirando a los focos
        "desde_el_fondo": ((-4.6, 21.0, 4.8), (2.2, 8.0, 1.0), 20.0, None),
        # planta, con el norte del dibujo hacia +y girado: x a la derecha
        "planta": ((2.1, 9.5, 6.6), (2.1, 9.5, 0.0), None, 27.0),
    }
    sc = _cycles(samples, 2400, 1350)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -1.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    os.makedirs(M.SALIDA, exist_ok=True)
    for nombre, (loc, mira, lente, orto) in vistas.items():
        cam = _camara_vista(f"Vista_{nombre}", loc, mira,
                            lente=lente or 22.0, orto=orto)
        if orto:
            # planta: +y de la sala hacia arriba de la imagen
            cam.rotation_mode = "XYZ"
            cam.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            sc.render.resolution_x, sc.render.resolution_y = 1500, 2400
        else:
            sc.render.resolution_x, sc.render.resolution_y = 2400, 1350
        sc.camera = cam
        ruta = os.path.join(
            M.SALIDA,
            f"exterior_{nombre}_cordon_x{int(CORDON_FACTOR_DIAGRAMA)}"
            f"_sala_aclarada_crudo.png")
        sc.render.filepath = ruta
        bpy.ops.render.render(write_still=True)
        print(f"[exterior] {ruta}", flush=True)


#: Puntos de vista de cuatro fotos del registro (fotos/NNN_*.jpg), estimados
#: a ojo: (donde estaba el fotografo, a donde miraba, lente equivalente mm).
VISTAS_FOTOS = {
    "145": ((6.6, -1.6, 1.6), (3.6, 10.0, 2.3), 24.0),
    "153": ((-2.6, -1.6, 1.55), (4.6, 7.0, 1.9), 24.0),
    "194": ((2.6, -4.8, 3.7), (0.6, 9.0, 0.2), 24.0),
    "203": ((-3.4, -1.8, 1.6), (1.5, 10.0, 1.4), 24.0),
}


def modo_fotos(escena, samples, posicion="tenso"):
    """La escena vista desde donde se tomaron cuatro fotos del registro,
    para comparar a ojo la posicion de focos y banderas contra la sala."""
    construir(posicion, escena, diagrama=True)
    sc = _cycles(samples, 1600, 1200)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = -1.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    salida = os.path.join(M.SALIDA, "como_las_fotos")
    os.makedirs(salida, exist_ok=True)
    for nombre, (loc, mira, lente) in VISTAS_FOTOS.items():
        sc.camera = _camara_vista(f"Foto_{nombre}", loc, mira, lente=lente)
        sc.render.filepath = os.path.join(salida, f"render_{nombre}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[fotos] {sc.render.filepath}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=("sonda", "estereo", "exterior",
                                       "blend", "fotos"), required=True)
    ap.add_argument("--posiciones", default="tenso,izq1,izq2,der")
    ap.add_argument("--lados", default="left,right")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--escala", type=float, default=1.0)
    ap.add_argument("--escena", default=M.ESCENA_JSON)
    ap.add_argument("--sufijo", default="")
    args = ap.parse_args(argv)

    with open(args.escena, encoding="utf-8") as fh:
        escena = json.load(fh)
    t0 = time.time()
    if args.modo == "sonda":
        modo_sonda(escena, max(args.samples, 256), args.sufijo)
    elif args.modo == "estereo":
        modo_estereo(escena, args.posiciones.split(","),
                     args.lados.split(","), args.samples, args.escala)
    elif args.modo == "exterior":
        modo_exterior(escena, args.samples)
    elif args.modo == "fotos":
        modo_fotos(escena, args.samples)
    else:
        construir(args.posiciones.split(",")[0], escena)
        ruta = os.path.join(HERE, "escenas", "TV2_real_11dic.blend")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=ruta)
        print(f"[blend] {ruta}", flush=True)
    print(f"[tv2_real] {args.modo} listo en {time.time() - t0:.0f} s",
          flush=True)


if __name__ == "__main__":
    main()
