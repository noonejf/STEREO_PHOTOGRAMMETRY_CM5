"""Ilustraciones de los posts ISSP: CAD negro sobre blanco.

Abre Simulation_DarkBox_2.blend, que trae el CAD del soporte y de la caja, y
no lo guarda. Las camaras y los lentes no estan en ese CAD: son cajas y
cilindros esquematicos. Son ilustraciones, no fotos ni resultados.

    blender -b SIMULATION/Simulation_DarkBox_2.blend --python-exit-code 1 \
            --python tools/render_ilustraciones_posts.py -- <carpeta>
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene
RIG = ("ADAPTADOR", "SOPORTE")
CAMS = [Vector((0, -0.05, 2.990)), Vector((0, 0.05, 2.990))]


def material(nombre, color, rough=0.5):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


NEGRO = material("pla", (0.018, 0.018, 0.02), 0.45)
METAL = material("lente", (0.03, 0.03, 0.035), 0.22)
CUERDA = material("cuerda", (0.03, 0.03, 0.033), 0.5)
CLARA = material("clara", (0.85, 0.78, 0.6), 0.6)
COBRE = material("flex", (0.55, 0.2, 0.06), 0.4)
MDF = material("mdf", (0.07, 0.07, 0.075), 0.7)

for o in list(SC.objects):
    if o.type in ("LIGHT", "CURVE", "CAMERA"):
        bpy.data.objects.remove(o)


def padre(o):
    return o.parent.name if o.parent else ""


rig = [o for o in SC.objects if o.type == "MESH" and padre(o).startswith(RIG)]
caja = [o for o in SC.objects if o.type == "MESH" and o not in rig]
for grupo, mat in ((rig, NEGRO), (caja, MDF)):
    for o in grupo:
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.hide_render = False

camaras = []
for c in CAMS:
    for r, z0, z1 in ((0.0165, 2.988, 3.006), (0.0140, 3.006, 3.011),
                      (0.0165, 3.011, 3.030), (0.0145, 3.030, 3.062)):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=96, radius=r, depth=z1 - z0,
            location=(c.x, c.y, (z0 + z1) / 2))
        o = bpy.context.object
        o.data.materials.append(METAL)
        camaras.append(o)
    for dims, z, mat in (((0.038, 0.038, 0.016), 3.066, NEGRO),
                         ((0.002, 0.016, 0.075), 3.105, COBRE)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x, c.y, z))
        o = bpy.context.object
        o.scale = dims
        o.data.materials.append(mat)
        camaras.append(o)


def curva(puntos, radio, nombre):
    d = bpy.data.curves.new(nombre, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = radio
    d.bevel_resolution = 8
    s = d.splines.new("POLY")
    s.points.add(len(puntos) - 1)
    for p, q in zip(s.points, puntos):
        p.co = (*q, 1)
    o = bpy.data.objects.new(nombre, d)
    d.materials.append(CUERDA)
    SC.collection.objects.link(o)
    return o


N = 400
COLGADA = []
for i in range(N):
    t = i / (N - 1)
    COLGADA.append(Vector((0.10 * math.sin(2.4 * math.pi * t),
                           -0.21 + 0.42 * t,
                           2.66 + 0.075 * math.sin(2 * math.pi * t + 0.5))))
PLANA = [Vector((0.0, -0.62 + 1.24 * i / (N - 1),
                 0.10 * math.sin(2 * math.pi * i / (N - 1))))
         for i in range(N)]
c_colgada = curva(COLGADA, 0.0022, "colgada")
c_plana = curva(PLANA, 0.011, "plana")
bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.035, radius2=0.018,
                                depth=0.06, location=(-0.05, 0.30, 2.86),
                                rotation=(0.6, 0, 0))
lampara = bpy.context.object
lampara.data.materials.append(material("foco", (0.5, 0.5, 0.52), 0.4))

SC.render.engine = "CYCLES"
SC.cycles.device = "CPU"
SC.cycles.samples = 48
SC.cycles.use_denoising = True
SC.render.film_transparent = True
SC.view_settings.view_transform = "Standard"
SC.render.image_settings.file_format = "PNG"
SC.render.image_settings.color_mode = "RGBA"
w = bpy.data.worlds.new("blanco")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.40
SC.world = w


def area(loc, hacia, energia, tam):
    d = bpy.data.lights.new("area", "AREA")
    d.energy = energia
    d.size = tam
    o = bpy.data.objects.new("area", d)
    o.location = loc
    o.rotation_euler = (Vector(hacia) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    SC.collection.objects.link(o)


def render(nombre, visibles, pos, mira, orto, res, puntos):
    for o in rig + caja + camaras + [c_colgada, c_plana, lampara]:
        o.hide_render = o not in visibles
    d = bpy.data.cameras.new(nombre)
    d.type = "ORTHO"
    d.ortho_scale = orto
    cam = bpy.data.objects.new(nombre, d)
    cam.location = pos
    cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    SC.collection.objects.link(cam)
    SC.camera = cam
    SC.render.resolution_x, SC.render.resolution_y = res
    SC.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    fuera = {}
    for k, ps in puntos.items():
        fuera[k] = []
        for p in ps:
            v = world_to_camera_view(SC, cam, Vector(p))
            fuera[k].append([v.x * res[0], (1 - v.y) * res[1]])
    with open(os.path.join(OUT, nombre + ".json"), "w") as f:
        json.dump(fuera, f)
    SC.render.filepath = os.path.join(OUT, nombre + ".png")
    bpy.ops.render.render(write_still=True)


area((1.3, 0, 2.7), (0, 0, 2.65), 6, 0.6)
area((1.2, -0.6, 3.8), (0, 0, 2.9), 14, 0.8)
area((1.0, 0.8, 3.0), (0, 0, 2.9), 5, 0.8)
area((1.5, 0, 0.6), (0, 0, 0), 16, 1.0)

# El soporte visto de frente. Faltaba: fig_post1_rig.png existia en
# Documentation/Posts_ISSP/figures sin guion que la rehiciera, asi que no
# habia forma de volver a rotularla en otro idioma.
render("post1", rig + camaras, (-3, 0, 3.062), (0, 0, 3.062), 0.26,
       (900, 640),
       {"cam": [(0, -0.05, 3.072), (0, 0.05, 3.072)],
        "lente": [(0, -0.05, 3.020), (0, 0.05, 3.020)]})
render("post2", [c_plana], (3, 0, 0), (0, 0, 0), 1.40, (1600, 640),
       {"curva": PLANA})
render("post3", rig + camaras + [c_colgada], (1.5, -0.35, 3.10),
       (0, 0, 2.875), 0.76, (1600, 1300), {"cams": CAMS, "curva": COLGADA})
# la pared del frente se quita para ver dentro
frente = [o for o in caja if min((o.matrix_world @ Vector(b)).x
                                 for b in o.bound_box) > 0.25]
c_colgada.data.materials.clear()
c_colgada.data.materials.append(CLARA)
c_colgada.data.bevel_depth = 0.004
render("post4", [o for o in caja if o not in frente] + rig + camaras
       + [c_colgada, lampara], (2.2, -0.7, 3.35), (0, 0, 2.77), 1.30,
       (1600, 1250), {"rig": [(0, 0.05, 3.07)], "curva": COLGADA,
                      "lamp": [lampara.location]})
print("QUITADAS", [o.name for o in frente])
