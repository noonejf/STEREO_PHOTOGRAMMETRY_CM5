# Posts for the ISSP, the camera payload

Tres posts en el registro del que publico Alvaro sobre el star tracker:
alrededor de 150 palabras, lenguaje llano, una idea por post y un gancho al
siguiente. Ingles, sin guiones largos, con un solo resultado, de simulacion, en el post 3.

Las figuras son ilustraciones: `tools/render_ilustraciones_posts.py` las
renderiza del CAD y `tools/rotular_ilustraciones_posts.py` las rotula.
`Posts_ISSP/pdf/Posts_ISSP.pdf` es la version ANTERIOR, de cinco posts, y no
se copia de ahi.

**Los rotulos llevan `_en` desde el 2 de diciembre de 2026.** Las mismas
ilustraciones se usan ahora en la presentacion del estudio TV2, que es en
espanol, asi que el texto vive una sola vez y en espanol dentro del
rotulador y `tools/idioma.py` lo traduce con `--idioma en`. Estos posts
citan las `_en`. La del post 1 era hasta esa fecha un recorte de la Figure
5.5 del D5, con los rotulos pegados dentro de la figura del entregable y
por tanto imposibles de traducir; ahora es un render propio, `post1`.

**Lo que estos posts dejan fuera a proposito:** la calibracion, la separacion
entre satelites, el nombre del estudio, marcas, precios y la fecha de la sesion.
El error de longitud del post 3 sale de `SIMULATION/CASOS_COMPARACION.md`, casos
6 y 7, escena de doce paneles y cable tenso; el 42 % de contraste sale de
`estudio_luminarias_reales/RESULTADOS.md`. Las dos cosas son simulacion.

---

## Post 1, que es el instrumento

Hi everyone! Meet our stereo camera instrument, one of the three in our payload.

How do you measure a thin cable in space without touching it?

A cable joining two satellites can be straight, slack, curved or tangled. GNSS
can tell you how far apart the satellites are, but not what the cable between
them is doing. Our instrument is designed to recover that missing shape.

It looks at the cable with two cameras, side by side. Each sees it from a
slightly different place, and that small difference is what lets us compute
depth and rebuild the cable as a curve in 3D.

Our lab prototype uses two 12 MP cameras with 8 mm lenses, a Raspberry Pi
Compute Module 5, and a rigid 3D-printed support. Rigid matters: if one camera
shifts relative to the other after calibration, so does the measurement.

What would you want to know about a cable in orbit: its length, its shape, or
how it moves?

Next: why a plain cable is so hard for stereo vision.

#ISSSP2026 #CubeSat #StereoVision #SpaceScience

Imagen: `Posts_ISSP/figures/fig_post1_rig_en.png`.

## Post 2, el problema y la idea

Hi everyone! A small challenge: look at patches A and B. Which part of the cable
does each one come from?

Hard to say, and that is our problem.

Stereo vision needs to find *the same point* in both images. A building makes
that easy: corners, windows, texture. A plain cable looks the same everywhere.
When we gave standard photogrammetry software only the isolated cable, it
produced no 3D model at all.

So we stopped matching points and started matching the whole curve.

We separate the cable from the background in both images, find its two ends and
trace the path between them. Then we walk along both curves together, pair them
by how far along we are, and compute depth at each step.

There is a catch: both cameras must see the same two ends. If one is hidden, the
result can be wrong without any obvious sign. Detecting that is work ahead.

What comes out is not a dense 3D model, but a description of the cable: its
length, how straight it is, how it bends.

How does your team check a result that looks right but might not be?

#ISSSP2026 #CubeSat #StereoVision #ComputerVision

Imagen: `Posts_ISSP/figures/fig_post2_problem_solution_en.png`.

## Post 3, el cuarto grande

Hi everyone! How do you test a space camera without going to space? We started
with a small dark box. Our next step is a whole room.

The plan: 18 metres of thin cable in a dark studio, our two cameras at one end,
and five film lights above it playing the Sun.

That session is still ahead, so we built the room in Blender first, with the
lights the studio actually has. It already changed our plan. We used to tilt the
lights towards the cameras. In simulation, pointing them straight down works
better: tilting by 60 degrees costs 42% of the cable's contrast.

We also ran our software on a simulated taut cable, in an earlier version of
the studio and in orbit. The length error was 9.4% in one and 9.1% in the other,
inside our 10% target. On that test, the room stands in for orbit very well.

It is encouraging, but it is still simulation: no sensor noise, perfect
calibration. And wavy cables are not there yet, with larger errors.

The room will tell us how much of this survives reality. What would you test
first?

#ISSSP2026 #CubeSat #Blender #SpaceScience

Imagen: `Posts_ISSP/figures/fig_post3_studio_en.png`.
