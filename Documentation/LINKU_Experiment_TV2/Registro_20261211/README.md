# Registro de la sesion TV2 del 11 de diciembre de 2026

Fuente: `Fotos_David.zip`, 214 fotos y 4 videos tomados con un Pixel durante
la sesion, mas tres fotos del cuaderno tomadas el 15 de diciembre. El zip
completo pesa 868 MB y no se versiona. Aqui queda lo que hace falta para
reconstruir el montaje: 29 fotos reducidas a 1600 px (`fotos/`, con
`indice.csv`), las tres paginas del cuaderno (`cuaderno/`) y su
transcripcion en dos CSV. Los nombres del Pixel llevan la hora en UTC.

Lo que sigue separa lo ANOTADO en el cuaderno, lo LEIDO de las fotos y lo
DERIVADO despues. Las dudas de lectura estan al final.

## Anotado: pagina 1, plano de la sala

- Cordon: Dyneema de 1.5 mm, rosado. Jose lo corrigio a 1.0 mm el 17 de
  diciembre de 2026; ninguno de los dos valores sale de un calibrador.
- Largo de la linea del cordon, de camara a poste: 19.9 m.
- De la pared izquierda a la linea del cordon: 5.36 m.
- De la pared izquierda a la fila de focos: 10.9 m. La fila queda entonces
  a 10.9 - 5.36 = 5.54 m del cordon (DERIVADO).
- Cinco focos en fila, paralela al cordon. Separaciones anotadas, desde el
  extremo de las camaras: 1.1 m, 4 m, 3.65 m, 3.5 m, 4.7 m. Posiciones a lo
  largo del cordon (DERIVADO, `focos.csv`): 1.10, 5.10, 8.75, 12.25 y
  16.95 m.
- Cabecera de la pagina: "Solicitar fotometro, 3200 lux, temp".

## Anotado: pagina 2, iluminancia a lo largo del cordon

- Fotometro Sekonic L-858D-U. Temperatura de color 5600 K. Objetivo
  3200 lux con diafragma 8.
- "Segun fotometro (bulbo metido); bulbo fuera, 400 lux menos."
- Una lectura por metro, x = 0 en las camaras. Dos columnas: "plano" e
  "inclinado". Tabla completa en `lux_cordon.csv`.
- Entre 1 y 17 m la columna plano promedia 2494 lux, con minimo 1100
  (14 m) y maximo 4500 (8 m). A 18 m hay 50 lux y a 19 m hay 5: los dos
  ultimos metros del cordon quedaron sin luz.

## Anotado: pagina 3, desplazamientos del extremo lejano

Aclarado por Jose el 15 de diciembre. Las rafagas se tomaron en tres
posiciones del cordon, vistas desde la camara: primero recto hacia
adelante, despues con el extremo lejano corrido a la izquierda, y al final
corrido a la derecha.

- "Desplazamiento 1.8 m, izq": el corrimiento a la izquierda. **El valor
  correcto es 1.5 m.** El cuaderno dice 1.8 por un error al escribir,
  corregido por Jose el 15 de diciembre.
- "14 x 30.5 cm": el corrimiento a la derecha, 14 losetas del piso de
  30.5 cm, 4.27 m, contados desde el centro.

Son la unica verdad de terreno lateral de la sesion. Con el poste a
19.9 m, 1.5 m a la izquierda son 4.3 grados y 4.27 m a la derecha son
12.1 grados.

## Derivado: validacion de los corrimientos con las rafagas

Hecho el 15 de diciembre sobre el par 15 de cuatro rafagas, marcando a
mano la punta del poste en las dos camaras y rectificando con la
calibracion del 10 de diciembre reescalada por 0.7102
(`validacion_corrimientos.csv`).

Solo con la DIRECCION del poste en la camara izquierda, suponiendo que se
movio de lado sin acercarse (Z = 19.9 m):

| rafaga | acimut | x a 19.9 m | respecto de la linea central | anotado |
|---|---|---|---|---|
| 153215, recto y tenso | -0.60 grados | -0.28 m | -0.43 m | 0 |
| 160227 | -3.68 | -1.35 m | -1.50 m | 1.5 m izq. |
| 160632 | -11.49 | -4.12 m | -4.27 m | 14 losetas |
| 161002 | +12.69 | +4.41 m | +4.27 m | 14 losetas |

Las rafagas contienen TRES posiciones corridas, no dos: 1.5 m a la
izquierda, y 14 losetas a cada lado. La linea central se ajusto como el
punto medio de las dos posiciones lejanas, x = +0.145 m, y es el unico
parametro libre: con el, la semiseparacion sale 4.265 m contra 4.27
anotados, y la tercera posicion, que no entro en el ajuste, cae a 1.50 m
contra 1.5. El cordon tenso del principio estaba 0.43 m a la izquierda de
esa linea.

La PROFUNDIDAD estereo acierta en el centro del cuadro y falla fuera de
el: 19.7 m para el poste recto, contra 19.9 medidos con cinta, pero 15.5 m
y 29.2 m en las dos posiciones lejanas, que no pueden ser porque el poste
solo se corrio de lado. El mismo patron se ve en el quinto foco, al borde
derecho: 24 a 25 m contra 17.8. La calibracion se hizo con fotos sueltas,
que solo ven el 71 por ciento central del campo de la rafaga, asi que
fuera de esa zona la distorsion esta extrapolada. Es un argumento mas para
calibrar con rafaga.

## Leido de las fotos

- Focos sobre pies, con reflector y bandera negra delante de cada uno.
  Balastos fotografiados: Aputure LS 1200d Pro (etiquetas 1 y 3) y Aputure
  STORM 1200x (etiquetas 3 y 4). Las pantallas no muestran la potencia.
- Hubo al menos dos configuraciones de luz: con marcos difusores (fotos 093
  y 096) y con reflector desnudo y bandera (145 en adelante).

## Derivado: altura de los focos

No se midio en la sesion. Se obtuvo de dos rafagas del propio par estereo
(`stereo_20261211_153051_0001` y `160227_0015`), donde el foco mas lejano
entra por el borde derecho del cuadro:

- El piso, ajustado como plano sobre unos 500 puntos entre 5 y 15 m, deja
  la camara a 1.37 m de altura, con 0.7 a 0.8 grados de cabeceo.
- El foco se ve a 6.3 a 6.4 grados sobre el horizonte del piso y a 16.6 a
  17.8 grados del eje optico. El plano del cuaderno predice 18.1 grados
  para el quinto foco, asi que es ese y el extremo de abajo del dibujo es
  el de las camaras.
- Con su distancia en planta segun el cuaderno, 17.83 m, la altura sale
  3.34 a 3.37 m. De 17.0 a 18.5 m de distancia el resultado va de 3.24 a
  3.44 m.

La distancia NO se tomo de la triangulacion, que a ese alcance da 24 a
25 m: es el mismo error de profundidad lejana que ya se conocia de la
calibracion del 10 de diciembre. Solo se usa la direccion, que no depende
de el. La altura es la del quinto foco; que los otros cuatro esten a la
misma es una suposicion.

## La lectura inclinada sale menor que la plana

Como se midio (Jose, 15 de diciembre): piso en el plano xy, cordon a lo
largo de y, fila de focos hacia +x. Fotometro de pie, con el bulbo metido
(foto del instrumento en mano de ese dia). "Plano": el receptor apunta a
+x, horizontal, de frente a la fila. "Inclinado": el receptor se levanta
en el plano xz, hacia donde estan los focos. La fila x = 0 se tomo 20 cm
por delante de la estructura, que es desde donde ven las camaras.

El cociente inclinado / plano va de 0.92 a 0.96 en los tres primeros
metros y de 0.63 a 0.86 en el resto, 0.76 de media.

Con el foco a 3.35 m, el fotometro a unos 1.4 m y la fila a 5.54 m, el
foco mas cercano esta a solo 19 grados sobre la horizontal. Para un
receptor plano levantado un angulo a, la lectura respecto de la horizontal
vale cos(a) + sen(a) tan(19):

| a (grados) | inclinado / plano |
|---|---|
| 19 (justo al foco) | 1.06 |
| 30 | 1.04 |
| 45 | 0.96 |
| 60 | 0.81 |
| 65 | 0.74 |

O sea: apuntar exactamente al foco solo podia ganar un 6 por ciento, y
pasarse de unos 38 grados ya pierde. Un 0.76 corresponde a unos 63 grados
de inclinacion, mucho mas que la elevacion real del foco. Los focos
vecinos no cambian el signo: estan mas lejos y por tanto mas bajos.

Hay un segundo efecto en el mismo sentido: el piso es negro brillante y
refleja los focos. El receptor horizontal ve el foco y su reflejo, 19
grados arriba y 19 abajo; al levantarlo, el reflejo se pierde. No esta
cuantificado.

Conclusion practica: la columna "plano" es la buena. Queda como mucho un
6 por ciento por debajo de la iluminancia de frente al foco mas cercano, e
incluye el reflejo del piso, que el cordon tambien recibe. La columna
"inclinado" no mide una magnitud definida porque el angulo no se anoto.

Sobre el instrumento: en modo lux el diafragma ajustado en el fotometro no
interviene, la lectura es absoluta. La repetibilidad declarada del
L-858D es 0.1 EV, cerca de 7 por ciento. Lo que limito esta tabla fue el
protocolo (orientacion a mano, lecturas redondeadas a 100 lux) mas que el
aparato.

## Dudas de lectura

1. Segunda linea de la pagina 1: se lee "A200S00" o parecido. Sin
   descifrar; Jose tampoco la reconoce.
2. Los digitos corregidos de las filas x = 1 (2700) y x = 2 (1900) estan
   confirmados por Jose.
3. El rectangulo largo junto a la pared izquierda del plano es la franja
   blanca de la sala, que se tapo con tela negra.
4. Corrimiento a la izquierda: el 1.8 m del cuaderno es un error, son
   1.5 m.
5. Corrimiento a la derecha: 4.27 m desde el centro.

## Derivado: la pipeline sobre ocho pares

`criterios_pipeline.csv` tiene una fila por par analizado (una foto suelta y
el par 15 de siete rafagas): piezas de la mascara antes y despues de limpiar,
candidatos a extremo, si el camino lo dio el trazador de grafo, puntos del
camino, largo, fraccion retenida y rectitud. Se corrio la aplicacion sin
modificar, con la calibracion del 10 de diciembre tal cual para la foto y
reescalada por 0.7102 para las rafagas.

Lo que sale: 5 de 8 pares con el cordon visible trazado entero en las dos
camaras, largos de 12.4 a 16.8 m contra 19.9 m de cinta, y tres pares en que
una mascara se partio y el trazado se quedo en un pedazo. Ningun par tiene
los dos extremos del cordon a la vista, asi que el largo no es comparable
con la cinta. La nube del par 153013 se exporto a
`data/results/tv2_20261211_153013_cable.ply` (ignorado por git).

La lectura contra los criterios registrados esta en el capitulo 10 del
informe. Las figuras de `figuras/` salen de `tools/fig_resultados_tv2.py`.
