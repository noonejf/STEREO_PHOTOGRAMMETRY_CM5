# TV2 real del 11 de diciembre de 2026, reconstruido en Blender

La sesion se armo en Blender con lo que se midio ese dia, no con el diseno
previo. Aqui esta que se midio, que se ajusto, que coincide y que no.
Fecha de este analisis: 15 y 16 de diciembre de 2026.

## Como reproducirlo

Desde la raiz del repositorio, en Git Bash:

```bash
B="/c/Program Files/Blender Foundation/Blender 5.0/blender.exe"
export PYTHONIOENCODING=utf-8

# 1. Ajuste de focos, cordon y par. Escribe escena.json. Unos 4 minutos.
venv/Scripts/python tools/tv2_real_ajustar.py
#    (con --solo-cordon reusa el ajuste de focos ya guardado)

# 2. Sonda de lux, 512 muestras, 8 segundos.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo sonda --samples 512

# 3. Pares estereo de las cuatro posiciones, 64 muestras, 55 minutos en CPU.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo estereo --samples 64

# 4. Tres vistas exteriores de diagrama, 96 muestras, 8 minutos.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo exterior --samples 96

# 5. Figuras, CSV y tabla. Un minuto.
venv/Scripts/python tools/tv2_real_comparar.py
```

Archivos de codigo: `SIMULATION/tv2_real_modelo.py` (geometria y
fotometria, sin bpy), `SIMULATION/render_tv2_real.py`,
`tools/tv2_real_ajustar.py`, `tools/tv2_real_comparar.py`. No se toco
ninguna variante existente de `render_studio_iterations.py`.

Los EXR completos quedan en `data/captures/stereo_sim_tv2real_<posicion>/`
(26 MB cada uno, mas un JPG de 8 bits). En esta carpeta quedan las copias
reducidas (`vistas/`), las figuras y los numeros. La carpeta pesa 21 MB.

## Render

- 4056 x 3040, resolucion completa, las dos camaras, las cuatro posiciones.
- Cycles en CPU (la GPU de esta maquina no responde), 64 muestras, con
  denoise, 4 rebotes.
- 406 a 414 segundos por imagen. 3281 segundos los ocho.
- Camara estenopeica: fx = 5746 px, sin distorsion, sin desenfoque, sin
  ruido de sensor.
- Salida EXR lineal. La exposicion se aplica despues: un solo escalar para
  las cuatro posiciones, k = 0.395, fijado sobre el cordon tenso.

## Que es medido y que es ajustado

Medido en la sesion y usado tal cual:

- Par a 1.37 m, base 150 mm, fx 5746 px.
- Cordon de 1.5 mm. Poste a 19.9 m, punta a 1.55 m (el registro dice 1.5 a
  1.6). Extremo lejano en x = -0.28, -1.35, -4.12 y +4.41 m.
- Cinco focos a x = +5.54 m, z = 3.35 m, y = 1.10, 5.10, 8.75, 12.25 y
  16.95 m.
- Pared izquierda a 5.36 m. Pared del fondo a 22 m.
- Las 20 lecturas de lux.

Ajustado, porque no se midio:

| que | valor | contra que se ajusto |
|---|---|---|
| intensidad en el eje, focos 1 a 5 | 91, 118, 144, 128, 121 kcd | las 20 lecturas de lux |
| cono del foco (SPOT de Blender) | 39.0 grados de campo, blend 1.0, 27.5 grados a media potencia | idem |
| a donde apunta cada foco, corrimiento en y | +0.51, -0.61, -0.36, -0.78, -1.27 m | idem |
| bandera del foco 1 | a 3.10 m del foco, 0.58 m al costado | idem |
| guinada del par | -0.74 grados | columna del poste en las 4 posiciones |
| cabeceo del par | +0.74 grados | fila del poste en tenso y derecha |
| nudo del cordon | 46 mm detras del plano de los lentes, 2 mm al costado, 1 mm abajo | traza del cordon |
| holgura del cordon | 0.7, 18, 32 y 32 mm sobre la cuerda recta | traza del cordon |
| albedo difuso del piso | 0.006 | charco de luz del cuadro real |
| exposicion del render | k = 0.395 | brillo del cordon tenso |

El cabeceo ajustado, 0.74 grados, coincide con los 0.7 a 0.8 grados que el
registro saco del plano del piso por otro camino. El nudo 46 mm detras de
los lentes coincide con la foto 125.

Supuesto, sin dato: alto de la sala 7 m, bandera de 1.2 m de ancho entre
0.4 y 3.1 m de alto (leido de las fotos), banderas 2 a 5 a 1.5 m de su
foco sobre la linea foco a camara, paredes grises con albedo 0.45, cordon
mate, luz blanca.

### La base estereo: 150 mm contra 137.8 mm

El render usa **150 mm**. Fue deliberado: es el valor dado como medido para
la sesion. La calibracion activa (`calibration_data.json`, 10 de
diciembre) da 137.8 mm, y la previa del mismo dia 148.9 mm. No se cambio.
La base de una calibracion sale acoplada a la focal, y esa calibracion se
hizo con fotos sueltas, que no comparten geometria con la rafaga.

Efecto si la real fuera 137.8: en la imagen izquierda la columna del cordon
cambia 35 px a 1 m y 1.8 px en el poste. El ajuste del nudo absorbe parte.
En el par, toda disparidad del render queda 8.9 por ciento mayor que la
real. Quien triangule estos renders debe usar 150 mm. Falta medir la base
con regla sobre el prototipo.

## Lux: simulado contra medido

Figura `lux_simulado_vs_medido.png`, datos `lux_simulado_vs_medido.csv`.
El simulado es el render de sonda: una tira blanca vertical mirando a +x,
con piso y rebotes incluidos. El modelo analitico directo coincide con la
sonda dentro de 1 por ciento, o sea que el piso brillante del render casi
no suma luz al receptor.

- **RMS de 1 a 17 m: 362 lx, 12.9 por ciento relativo. Sesgo medio -8 lx.**
- Con una sola intensidad comun para los cinco focos (120 kcd) el RMS sube
  a 526 lx. Por eso se adopto una intensidad por foco.
- Donde mas falla: 8 m (3700 contra 4500, -800), 9 m (3661 contra 3000,
  +661), 5 m (+503), 2 m (+444), 4 m (-411). El medido tiene picos mas
  angostos que el cono ajustado. Un solo cono comun no los reproduce.
- 0 m: 1219 contra 1300.
- **18 y 19 m: 2 lx simulados contra 50 y 5 medidos.** El extremo oscuro se
  reproduce, pero no es una prediccion independiente: esas lecturas
  entraron en el ajuste adoptado. Lo fuerza el apunte del foco 5, 1.27 m
  hacia las camaras, mas el borde del cono.
- Prueba de si la geometria sola lo impone: en una corrida exploratoria de
  40 arranques ajustando solo 1 a 17 m, el mejor ajuste (RMS 211 lx por
  foco, 389 lx comun) dejaba 2058 y 1827 lx en 18 y 19 m. O sea que **la
  geometria medida no obliga a que el final quede oscuro**. Hace falta que
  el foco 5 apuntara hacia las camaras o que algo lo tapara. Esa corrida no
  la regenera el script, que usa 6 arranques y cae en otro minimo (359 lx,
  con el final oscuro).
- El ajuste tiene 14 parametros para 20 lecturas. Reproduce el perfil, no
  demuestra la causa de cada pico.
- La intensidad ajustada, 91 a 144 kcd, es del orden de los 128 kcd que
  `tools/calculadora_luz.py` cita para el LS 1200d Pro con reflector de 45
  grados. No se verifico contra la ficha en este trabajo.

## Imagen izquierda: real contra render

Figuras `comparacion_<posicion>.png` y `comparacion_cuatro.png`. Numeros
completos en `medidas_real_vs_render.csv` (23 estaciones por posicion) y
`tabla_medidas.md`. El mismo codigo mide el cuadro real y el render.

| posicion | magnitud | real | render |
|---|---|---|---|
| tenso | punta del poste, columna y fila | 1893, 1548 | 1894, 1542 |
| tenso | ancho del cordon a 0.5, 2, 5, 10 m, px | 4.2, 4.0, 4.0, 4.2 | 2.0, 1.8, 1.8, 1.8 |
| tenso | brillo medio del cordon, lineal | 0.051 | 0.055 |
| tenso | sale por el borde derecho, fila | 1631 | 1635 |
| izq1 | punta del poste (real: tope del cordon visible) | 1584, 1578 | 1585, 1542 |
| izq1 | ancho a 0.5, 2, 5, 10 m, px | 4.2, 4.2, 4.0, 3.8 | 1.8, 2.0, 1.8, 1.8 |
| izq1 | brillo medio del cordon | 0.074 | 0.161 |
| izq1 | sale por el borde derecho, fila | 2081 | 2072 |
| izq2 | punta del poste (real: tope del cordon visible) | 792, 1607 | 782, 1542 |
| izq2 | ancho a 0.5, 2, 5, 10 m, px | 4.8, 4.8, 4.0, 4.0 | 2.0, 1.8, 2.0, 1.8 |
| izq2 | brillo medio del cordon | 0.053 | 0.151 |
| izq2 | sale por el borde derecho, fila | 2357 | 2323 |
| der | punta del poste | 3240, 1540 | 3245, 1542 |
| der | ancho a 2 y 5 m, px | 4.0, 5.2 | 1.8, 1.8 |
| der | cordon iluminado hasta | 6 m | 9 m |
| der | sale por el borde derecho, fila | 2141 | 2138 |

La punta del poste del render es la proyeccion analitica, con la misma
camara que el render. La real se marco a mano sobre un recorte ampliado.
La columna coincide por construccion: la guinada se ajusto con ella.

## Lo que coincide

- Columna del poste: 1, 1, 10 y 5 px de diferencia, con una sola guinada.
- Fila del poste en tenso y derecha: 6 y 2 px.
- Forma del cordon. El cordon corrido no va por el piso. Es una catenaria
  con el punto mas bajo a 1.08 m (izq1) y 0.96 m (izq2 y derecha). Parece
  caer del poste y correr bajo porque se lo mira casi de punta: de 2 a
  19.9 m todo cabe en 200 px junto al poste.
- Salida del cuadro: 4, 9 y 3 px en tenso, izq1 y derecha.
- Los charcos de luz festoneados del piso a la izquierda, y el foco 5 a la
  vista arriba a la derecha.
- **El cordon se ve como una linea fina en la camara izquierda y como una
  banda ancha en la derecha, en la realidad y en el render.** Los focos
  estan a la derecha: la camara izquierda mira el lado en sombra y solo ve
  el filo iluminado. En el par tenso, a 0.5 m: izquierda 4.2 px real y 2.0
  render; derecha 11.0 px real y 14.8 render, contra 17.3 px geometricos.
  A 1 m en la derecha: 7.5 real, 7.8 render. Brillo en la derecha: 0.87
  real, 0.88 render. Esto se comprobo solo en el par tenso.

## Lo que no coincide, y la causa probable

1. **Ancho del cordon en la izquierda: 4 px real contra 1.8 a 2 px
   render, a toda distancia.** El render es un cilindro mate y nitido: el
   filo iluminado queda en el ancho del filtro de pixel. El real es un
   trenzado con pelusa, translucido, visto con un lente a f/8 sin enfoque
   conocido y comprimido en JPEG. El render no tiene desenfoque. El ancho
   real de 4 px no depende de la distancia, lo que apunta a la optica y no
   al cordon.
2. **Brillo del cordon en izq1 e izq2: el render da 2 a 3 veces mas.**
   Real 0.074 y 0.053, render 0.161 y 0.151. La exposicion se fijo en el
   tenso, donde la izquierda solo ve el filo. Al bajar el cordon 30 a
   40 cm, el render le ilumina mas cara visible que la realidad. Causas
   posibles: el cono real es mas angosto en vertical que el ajustado, o
   el apunte vertical no era al cordon tenso. El apunte vertical no se
   midio.
3. **Perfil de brillo a lo largo del cordon tenso.** En el real baja con
   la distancia (0.10 a 0.5 m, 0.02 a 17 m). En el render sube (0.04 a
   1 m, 0.14 a 16 m). Los maximos locales si coinciden en 5, 8 a 9 y
   16 m. Causa probable: lejos el cordon mide menos de un pixel y el real
   reparte esa luz en 4 px. La comparacion justa seria por flujo
   integrado, que esta en el CSV y no se analizo.
4. **Posicion derecha: el cordon real se apaga a 6 m, el del render sigue
   hasta 9 m** y recien de 10 m en adelante queda oscuro. Misma causa que
   el punto 2: el borde inferior del haz real esta mas arriba o es mas
   duro que el del SPOT ajustado.
5. **Fila del tope del cordon en izq1 e izq2: 36 y 65 px mas abajo en el
   real.** Son 0.12 y 0.22 m a 19.9 m. El render tiene el poste a 1.55 m
   en las cuatro posiciones. O el poste quedo mas bajo en esas dos, o lo
   marcado no es la punta sino donde el cordon deja de recibir luz. Un
   giro de la camara no lo explica: tenso y derecha coinciden.
6. **Salida del cuadro en izq2: 34 px.** Y el cordon real corre 7 a 17 px
   al costado del modelo en toda esa posicion, 3 a 13 px en tenso. La
   catenaria de un parametro, la distorsion del lente que el render no
   tiene y la posicion exacta del nudo se reparten ese error.
7. **Pared del fondo y piso.** En el render la pared gris del fondo se ve
   y en el real no. El piso del render es un espejo liso con charcos mas
   brillantes. El real tiene losetas, juntas y rayones. El albedo de la
   pared (0.45) es supuesto, y la mancha de luz sobre la pared izquierda
   la devuelve al fondo. En la sala esa pared tenia tela negra.
8. **Lo que el render no tiene:** la tela del costado izquierdo, la
   parrilla del techo, escaleras, carrito, la persona de izq1, el ruido
   rojizo del sensor. El render muestra escalones de tono en las zonas
   oscuras: es el denoise a 64 muestras mas los 8 bits.
9. **Banderas.** En el real se ven tres bocas de foco, dos de canto. En
   el render solo la del foco 5. La posicion de las banderas 2 a 5 es una
   regla, no una medida.

## Sin hacer o sin comprobar

- Las medidas de la tabla son de la camara izquierda. La derecha se
  renderizo en las cuatro posiciones y se midio solo en el par tenso y en
  una prueba de izq2, donde el modelo no encuentra el cordon real.
- No se midio la punta del poste en la imagen del render. Se usa la
  proyeccion analitica.
- "Ultima estacion donde se ve el cordon" en `tabla_medidas.md` da 19.5 m
  para el render porque no tiene ruido y detecta un cordon de brillo
  0.0004. Lo que vale es el brillo: en el tenso el render cae de 0.109 a
  17 m a 0.006 a 18 m y 0.0004 a 19 m; el real da 0.022 y 0.007 y despues
  nada.
- En la vista de planta las banderas no se ven, porque son verticales.
  Solo se ven sus pies.
- No se hizo commit.
