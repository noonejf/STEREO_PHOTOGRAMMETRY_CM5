# TV2 real del 11 de diciembre de 2026, reconstruido en Blender

La sesion se armo en Blender con lo que se midio ese dia, no con el diseno
previo. Aqui esta que se midio, que se ajusto, que coincide y que no.
Fecha de este analisis: 15 y 16 de diciembre de 2026.

## Correccion del 16 de diciembre: focos rectos y banderas iguales

La primera version de esta escena estaba mal en dos cosas, y Jose lo vio en
la vista exterior.

- **Los focos estaban girados.** El ajuste movia el punto del cordon al que
  apuntaba cada foco (+0.51, -0.61, -0.36, -0.78 y -1.27 m) para perseguir
  el perfil de lux. Eso los giraba hasta 13 grados en planta. En la sala
  apuntaban al cordon en perpendicular, solo cabeceados hacia abajo (foto
  153, las cinco bocas de frente).
- **Las banderas estaban giradas hacia la camara**, cada una sobre la linea
  foco a camara. En la sala formaban una fila paralela a la de focos, cada
  una delante del suyo, y eran las cinco del mismo tamano.

Ahora el apunte y las banderas NO se ajustan. Las banderas miden 1.219 m
de ancho y 2.438 m de alto (48 x 96 pulgadas: dos paneles de 48 x 48 por
foco, verticales y desdoblados, dato de Luis del 17 de diciembre de 2026),
con el borde superior en 2.65 m y a 1.7 m del foco. Cortan la parte baja del
haz: por eso en las fotos 133 y 203 el piso esta negro desde los focos
hasta el cordon. La luz llega al cordon por encima del borde.

El precio: el lux encaja peor, 852 lx de RMS contra los 362 lx de antes.
Aquel 362 era en parte artificial, comprado con un montaje que no existio.
Todo lo que sigue son los numeros de la escena corregida.

`como_las_fotos/` tiene la escena vista desde donde se tomaron las fotos
145, 153, 194 y 203 del registro, cada una al lado de su foto
(`--modo fotos`). El punto de vista se estimo a ojo.

## Como reproducirlo

Desde la raiz del repositorio, en Git Bash:

```bash
B="/c/Program Files/Blender Foundation/Blender 5.0/blender.exe"
export PYTHONIOENCODING=utf-8

# 1. Ajuste de focos, cordon y par. Escribe escena.json. Unos 6 minutos.
venv/Scripts/python tools/tv2_real_ajustar.py
#    (con --solo-cordon reusa el ajuste de focos ya guardado)

# 2. Sonda de lux, 512 muestras, 8 segundos.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo sonda --samples 512

# 3. Pares estereo de las cuatro posiciones, 64 muestras, 55 minutos en CPU.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo estereo --samples 64

# 4. Tres vistas exteriores de diagrama, 96 muestras, 8 minutos.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo exterior --samples 96

# 4b. La escena desde donde se tomaron cuatro fotos del registro, 4 minutos.
"$B" --background --python-exit-code 1 --python SIMULATION/render_tv2_real.py -- --modo fotos --samples 48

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
- Cordon de 1.0 mm (Jose, 17 dic 2026; el cuaderno anoto 1.5 y nadie le
  puso calibrador). Poste a 19.9 m, punta a 1.55 m (el registro dice 1.5 a
  1.6). Extremo lejano en x = -0.28, -1.35, -4.12 y +4.41 m.
- Cinco focos a x = +5.54 m, z = 3.35 m, y = 1.10, 5.10, 8.75, 12.25 y
  16.95 m.
- Pared izquierda a 5.36 m. Pared del fondo a 22 m.
- Las 20 lecturas de lux.

Ajustado, porque no se midio:

| que | valor | contra que se ajusto |
|---|---|---|
| intensidad en el eje, focos 1 a 5 | 87, 103, 132, 93, 78 kcd | las 20 lecturas de lux |
| cono del foco (SPOT de Blender) | 50.0 grados de campo (el tope del ajuste), blend 1.0, 35.2 grados a media potencia | idem |
| guinada del par | -0.74 grados | columna del poste en las 4 posiciones |
| cabeceo del par | +0.74 grados | fila del poste en tenso y derecha |
| nudo del cordon | 46 mm detras del plano de los lentes, 2 mm al costado, 1 mm abajo | traza del cordon |
| holgura del cordon | 0.7, 18, 32 y 32 mm sobre la cuerda recta | traza del cordon |
| albedo difuso del piso | 0.006 | charco de luz del cuadro real |
| exposicion del render | k = 0.430 | brillo del cordon tenso |

El cabeceo ajustado, 0.74 grados, coincide con los 0.7 a 0.8 grados que el
registro saco del plano del piso por otro camino. El nudo 46 mm detras de
los lentes coincide con la foto 125.

Leido de las fotos, no medido con cinta: los focos apuntan en perpendicular
al cordon; las cinco banderas son iguales, en una fila paralela a la de
focos, a 1.7 m de su foco, con el borde superior en 2.65 m. El tamano si
esta dado: 1.219 x 2.438 m (Luis, 17 de diciembre de 2026), y coincide con
el 1.2 m de ancho que se habia leido de las fotos 145 y 168, donde se ve la
costura a media altura.

**El borde superior es un interruptor, no una perilla**, y es lo unico que
decide la luz sobre el cordon. A 1.7 m del foco el rayo de la boca al
cordon pasa a 2.742 m. Muestreando 195 rayos foco-cordon sobre el cordon
tenso: con el borde en 2.65 o en 2.742 m no se tapa NINGUNO, o sea la
bandera solo ensombrece el piso; con 2.80 m se tapan 71 de 195, justo los
de enfrente de cada foco, y el perfil cae de unos 2500 a unos 530 lx. Como
el pano mide 2.438 m, ese umbral equivale a que el pie de la bandera quede
a 0.31 m del piso. Ni esa altura ni los 1.7 m estan medidos.

Supuesto, sin dato: alto de la sala 7 m, paredes grises con albedo 0.45,
cordon mate, luz blanca.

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

- **RMS de 1 a 17 m: 852 lx, 34 por ciento de la media. Sesgo medio
  -157 lx.**
- Donde mas falla: 15 m (862 contra 2400, -1538), 16 m (-1381), 8 m (3279
  contra 4500, -1221), 7 m (+1176), 6 m (+1085), 4 m (-1068).
- **18 y 19 m: 1741 y 694 lx simulados contra 50 y 5 medidos.** El final
  oscuro NO se reproduce. El foco 5 esta en 16.95 m y un haz recto no cae
  de 1800 a 50 lx en un metro. Algo lo tapaba hacia el fondo y el registro
  no dice que.
- **Los picos medidos estan corridos.** Caen en 4, 8, 11 y 16 m, cerca de
  1 m del lado de la camara respecto de los focos anotados en 5.10, 8.75,
  12.25 y 16.95 m. Un foco encendido solo tiene su maximo exactamente en su
  propio metro (el foco 3, en 8.75 m, da el maximo en 8.75 m, con 3.5 m de
  ancho a media altura), y ninguna eleccion de intensidades lo mueve: el
  modelo solo puede agregar maximos donde dos charcos se traslapan. O sea
  las dos cintas no midieron contra el mismo cero.
  El ajuste viejo lo explicaba girando los focos.
- **Un metro de corrimiento explica casi la mitad del error.** El lux es
  lineal en la candela de cada foco, asi que para una geometria dada las
  cinco intensidades se resuelven exacto por minimos cuadrados no negativos
  y solo se barre la geometria. Barriendo un corrimiento rigido de las
  marcas de lux: 803 lx sin corrimiento, 442 lx con 1.25 m hacia un lado y
  592 lx con 1.00 m hacia el otro. Los datos NO dicen para que lado, porque
  el signo depende de si la bandera corta el cordon, que es el interruptor
  sin medir de arriba.
- El cono queda en el tope del ajuste, 50 grados de campo. Libre se abre a
  79 grados e ilumina la pared del fondo, que en los cuadros reales esta a
  oscuras.
- Otras variantes probadas: un borde de bandera por foco, libre, da 856 lx
  y bordes de 2.31 a 2.96 m. Hacer las banderas iguales no cuesta nada.
- El ajuste tiene 7 parametros para 20 lecturas.
- La intensidad ajustada, 78 a 132 kcd, es del orden de los 128 kcd que
  `tools/calculadora_luz.py` cita para el LS 1200d Pro con reflector de 45
  grados. No se verifico contra la ficha en este trabajo.

## Imagen izquierda: real contra render

Figuras `comparacion_<posicion>.png` y `comparacion_cuatro.png`. Numeros
completos en `medidas_real_vs_render.csv` (23 estaciones por posicion) y
`tabla_medidas.md`. El mismo codigo mide el cuadro real y el render.

| posicion | magnitud | real | render |
|---|---|---|---|
| tenso | punta del poste, columna y fila | 1893, 1548 | 1894, 1542 |
| tenso | ancho del cordon a 0.5, 2.0, 5.0, 10.0 m, px (geometrico 11.5, 2.9, 1.1, 0.6) | 4.0, 4.0, 4.0, 4.2 | 1.8, 1.8, 1.8, 1.8 |
| tenso | brillo medio del cordon, lineal | 0.051 | 0.038 |
| tenso | sale por el borde derecho, fila | 1631 | 1642 |
| izq1 | punta del poste (real: tope del cordon visible) | 1584, 1578 | 1585, 1542 |
| izq1 | ancho del cordon a 0.5, 2.0, 5.0, 10.0 m, px (geometrico 11.6, 2.9, 1.2, 0.6) | 4.5, 4.2, 4.0, 3.8 | 1.8, 2.0, 1.8, 1.8 |
| izq1 | brillo medio del cordon, lineal | 0.074 | 0.116 |
| izq1 | sale por el borde derecho, fila | 2081 | 2080 |
| izq2 | punta del poste (real: tope del cordon visible) | 792, 1607 | 782, 1542 |
| izq2 | ancho del cordon a 0.5, 2.0, 5.0, 10.0 m, px (geometrico 11.6, 2.9, 1.2, 0.6) | 4.5, 4.8, 4.0, 4.0 | 1.8, 1.8, 1.8, 1.8 |
| izq2 | brillo medio del cordon, lineal | 0.052 | 0.141 |
| izq2 | sale por el borde derecho, fila | 2357 | 2335 |
| der | punta del poste | 3240, 1540 | 3245, 1542 |
| der | ancho del cordon a 0.5, 2.0, 5.0, 10.0 m, px (geometrico 11.5, 2.9, 1.1, 0.6) | no se ve, 4.0, 5.2, no se ve | no se ve, 2.2, 1.5, 1.8 |
| der | brillo medio del cordon, lineal | 0.151 | 0.013 |
| der | sale por el borde derecho, fila | 2141 | 2140 |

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
- El piso negro entre los focos y el cordon, y el foco 5 a la vista arriba
  a la derecha.
- Desde donde se tomaron las fotos 145, 153, 194 y 203, focos y banderas
  quedan donde estan en la sala (`como_las_fotos/`).
- **El cordon se ve como una linea fina en la camara izquierda y como una
  banda ancha en la derecha, en la realidad y en el render.** Los focos
  estan a la derecha: la camara izquierda mira el lado en sombra y solo ve
  el filo iluminado. En el par tenso, a 0.5 m: izquierda 4.2 px real y 2.0
  render; derecha 11.0 px real y 14.8 render, contra 17.3 px geometricos.
  A 1 m en la derecha: 7.5 real, 7.8 render. Brillo en la derecha: 0.87
  real, 0.88 render. Esto se comprobo solo en el par tenso y con la
  escena anterior a la correccion: no se volvio a medir.

## Lo que no coincide, y la causa probable

1. **Ancho del cordon en la izquierda: 4 px real contra 1.8 a 2 px
   render, a toda distancia.** El render es un cilindro mate y nitido: el
   filo iluminado queda en el ancho del filtro de pixel. El real es un
   trenzado con pelusa, translucido, visto con un lente a f/8 sin enfoque
   conocido y comprimido en JPEG. El render no tiene desenfoque. El ancho
   real de 4 px no depende de la distancia, lo que apunta a la optica y no
   al cordon.
2. **Brillo del cordon fuera del tenso.** La exposicion se fijo en el
   tenso. En izq1 e izq2 el render da 1.5 y 2.2 veces mas (0.110 y 0.117
   contra 0.074 y 0.053). En la derecha da catorce veces MENOS (0.011
   contra 0.151): el cordon corrido a la derecha queda mas cerca de los
   focos y mas bajo, y el modelo lo deja a la sombra de las banderas
   mientras el real estaba iluminado. Lo decide el alto del borde de la
   bandera, que se conoce a 0.15 m.
3. **Charcos de luz del piso.** En el real son brillantes, empiezan cerca
   del cordon y tienen el borde festoneado. En el render son cunas tenues.
4. **Perfil de brillo a lo largo del cordon tenso.** No se volvio a
   analizar con la escena corregida; los datos estan en el CSV.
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
9. **Banderas.** Las del render estan a plomo y son un rectangulo. En la
   foto 153 las banderas 2 y 3 estan ladeadas y todas llevan una falda de
   tela hasta casi el piso.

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
