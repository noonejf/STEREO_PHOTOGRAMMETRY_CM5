# La esfera del sol con el global shutter

Medido el 27 de noviembre de 2026. Es la **misma esfera** de
`../sol_esfera/RESULTADOS.md`, 16 azimutes por 7 inclinaciones, 112
direcciones con las dos camaras, cambiando una sola cosa: la camara.

| | sol_esfera | sol_esfera_imx296 |
|---|---|---|
| sensor | IMX477, 12.3 MP, rolling | **IMX296, 1.6 MP, global shutter** |
| lente | 8 mm | **6 mm** |
| cordon a 3 m | 1.72 px | **0.58 px** |
| variante | `SOL` | `SOL296W` |

Todo lo demas es identico: el cable ondulado de 24.5 m, el par estereo de
100 mm, el objeto Sun, 24 muestras, resolucion completa de cada sensor. Por
eso la diferencia entre las dos tablas **es la camara y nada mas**.

Cierra el item abierto del capitulo 6 que pedia la esfera completa con el
IMX296. Estaba apuntado como trabajo de toda la noche y no lo es: a 1.6 MP
una direccion con las dos camaras tarda **17 segundos**, asi que las 96
direcciones que faltaban salieron en 27 minutos. La fila de inclinacion
cero ya existia, del anillo de azimut, y no se volvio a renderizar.

## El resultado

**Pierde la mitad del contraste y no gana ni una direccion limpia.**

| | IMX477, 8 mm | IMX296, 6 mm |
|---|---:|---:|
| contraste en la direccion central, az 0 inc 0 | 55.0 | **22.4** |
| contraste medio de las 112 | 51.7 a 0.6 segun inclinacion | 24.3 a 0.4 |
| direcciones con el cable entero | 3 de 16 a inclinacion 0 | **0 de 112** |
| cable ciego medio, inclinacion 0 | 18.3 % | **28.7 %** |

La forma del mapa es la misma, y eso importa: el azimut sigue decidiendo
cuanto cable se ve y la inclinacion cuan brillante es, con el mismo pico
alrededor de 90 grados de azimut y el mismo colapso en los polos. O sea
**el global shutter no cambia que direcciones sirven, solo empeora todas**.
Coincide con lo medido en el anillo, 24.3 contra 50.0, y con lo medido en
el cuarto, 44.4 contra 91.1.

La causa no es el ruido ni el obturador, es el muestreo: 0.58 px de cordon
a 3 m esta bajo un pixel, asi que el cable no llena ninguno y su pico se
reparte entre vecinos.

## Lo que esto NO dice

No dice que el IMX296 no sirva, dice que **no sirve con el 6 mm**. La
variante `SOL296`, el mismo sensor con el telefoto de 16 mm, da 1.57 px de
cordon, que es el mismo regimen que el IMX477 con su 8 mm. Medida sobre el
anillo de azimut sigue al IMX477 dentro del 6 %. Lo que esa configuracion
cambia es el encuadre, porque el medio campo horizontal baja a 8.9 grados,
y eso no esta medido sobre la esfera.

**Hay una contradiccion pendiente sobre cual es la configuracion del
proyecto.** El comentario de `SOL296W` en
`SIMULATION/render_studio_iterations.py` dice que el 6 mm es la elegida y
que el 16 mm no es opcion; `CLAUDE.md` dice lo contrario, que el telefoto
es la unica configuracion en la que el global shutter funciona. Las dos no
pueden ser ciertas y esta medicion apoya la segunda. Hay que decidirlo y
dejarlo en un solo sitio.

## Como reproducir

```bash
blender --background --python-exit-code 1 \
        --python SIMULATION/render_studio_iterations.py -- \
        --variant SOL296W --samples 24 --scale 100 --both \
        --sun-orbit=0,22.5,45,67.5,90,112.5,135,157.5,180,202.5,225,247.5,270,292.5,315,337.5 \
        --sun-tilt=-89,-60,-30,30,60,89

python tools/medir_esfera.py --variant SOL296W \
       --csv SIMULATION/experimentos/sol_esfera_imx296/medidas.csv
python tools/armar_vistas_simulacion.py --solo esfera296
```

`--python-exit-code 1` no es opcional: sin el Blender devuelve 0 aunque el
script reviente, y un barrido se corta en el primer fallo.

## Archivos

| | |
|---|---|
| `medidas.csv` | las 112 direcciones, con la captura de cada una |
| `vistas/` | las 224 copias chicas versionadas, 5.4 MB, gamma 0.42 ya aplicada |

**Para mirarlo sin leer la CSV:** la pagina Simulation de `main.py`,
pestana *Sun: the sphere*, selector **Camera**. Cambiar de camara conserva
la direccion elegida, asi que se comparan las dos en el mismo angulo.
