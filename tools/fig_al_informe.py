#!/usr/bin/env python3
"""Copia las figuras de los experimentos a Images/ del informe de la sesion.

    python tools/fig_al_informe.py

Las figuras viven donde se generan, en ``SIMULATION/experimentos/``, y el
LaTeX necesita las suyas dentro de su propia carpeta. Esto las copia con el
nombre que usa el documento, y **los diagramas de 1920x1080 los pasa a JPEG**:
en PNG pesan 2 MB cada uno y son renders de Cycles, no graficos de lineas,
asi que el PNG no compra nada y el PDF se iba a 20 MB. Las figuras de
matplotlib se copian tal cual, porque ahi el PNG si gana.

**Las figuras de matplotlib se toman en su version ``_en``**, que es la que
sacan esos scripts con ``--idioma en``: el documento esta escrito en ingles y
una figura con los ejes en espanol dentro de un entregable en ingles es un
defecto que se ve a la primera. Los diagramas de Blender no llevan texto, asi
que sirven los dos idiomas.

Si una figura falta, se dice y se sigue: lo que falta es un render que no se
ha hecho, o una figura que no se ha generado en ingles, y el resto del
documento no depende de ella.
"""
from __future__ import annotations

import os
import shutil

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "SIMULATION", "experimentos")
DEST = os.path.join(ROOT, "Documentation", "LINKU_Experiment_TV2", "Images")

#: origen -> nombre en el documento. Un ``.jpg`` de destino recomprime.
FIGURAS = {
    # SUSPENDIDA el 3 de diciembre de 2026, a proposito, y la figura del
    # capitulo se quedo con el render anterior. Desde ese dia la escena de
    # render_escenario.py pone las luminarias sobre tripodes a un lado del
    # cable, porque un mastil a plomo bajo cada una queda delante de las
    # camaras, y el 4 de diciembre les inclino el haz 20 grados de costado
    # (HAZ_INCLINACION, HAZ_DIRECCION), que es lo que mide
    # medidas_direccion_haz.csv. El capitulo 5 no mide ese montaje: su pie
    # dice "over an 18 m tether" y su tabla de lux, su barrido de
    # inclinacion y sus renders salen de build_tv2_studio.py con la fila en
    # x = 0 y el haz a plomo. Se vuelve a conectar cuando el montaje de
    # costado entre en build_tv2_studio.py y el capitulo se vuelva a medir.
    # "escenario/tv2_tres_cuartos_en.png": "sim_montage_threequarter.jpg",
    # El dibujo de tools/fig_elevacion_tv2.py y no el render
    # ortografico: el pie de la figura 5 es "the 4.5 m spacing
    # against the 4.5 m throw" y el dibujo es el unico de los dos
    # que acota las dos cosas.
    "escenario/tv2_elevacion_plano_en.png": "sim_montage_elevation.jpg",
    # El dibujo de tools/fig_planta_tv2.py, por lo mismo. Ademas el pie
    # de esta es "the cameras look along the tether, not across it", y
    # el dibujo es el unico de los dos que traza lo que entra en cuadro.
    "escenario/tv2_planta_plano_en.png": "sim_montage_plan.jpg",
    "escenario/orbita_esfera.png": "sun_sphere_scene.jpg",
    "estudio_luminarias_reales/fig_cuarto_lux_en.png":
        "sim_lux_profile.png",
    "estudio_luminarias_reales/fig_renders_cuarto_en.png":
        "sim_room_renders.png",
    "estudio_luminarias_reales/fig_renders_haz_en.png":
        "sim_beam_renders.png",
    "sol_esfera/fig_esfera_mapa_en.png": "sun_sphere_map.png",
    "sol_esfera/fig_esfera_perfiles_en.png": "sun_sphere_profiles.png",
    "sol_esfera/fig_renders_polos_en.png": "sun_pole_renders.png",
}
CALIDAD = 92


def main():
    os.makedirs(DEST, exist_ok=True)
    total = 0
    for origen, nombre in FIGURAS.items():
        src = os.path.join(EXP, origen.replace("/", os.sep))
        dst = os.path.join(DEST, nombre)
        if not os.path.exists(src):
            print(f"FALTA  {origen}")
            continue
        if nombre.endswith(".jpg"):
            img = cv2.imread(src, cv2.IMREAD_COLOR)
            cv2.imwrite(dst, img, [int(cv2.IMWRITE_JPEG_QUALITY), CALIDAD])
        else:
            shutil.copy(src, dst)
        total += os.path.getsize(dst)
        print(f"{os.path.getsize(dst) // 1024:5d} kB  {nombre}")
    print(f"{total / 1e6:.1f} MB en {DEST}")


if __name__ == "__main__":
    main()
