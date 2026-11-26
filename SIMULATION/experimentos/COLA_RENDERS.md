# Cola de renders

Lo que falta renderizar, en una lista, para que no se renderice mientras se
trabaja. Decision de Jose el 26 de noviembre de 2026: los renders del estudio
tardan unos **4 minutos por angulo con las dos camaras** y dejan la maquina
inservible mientras corren, asi que se apuntan aqui y se lanzan al final del
dia.

Lo corre `tools/correr_cola_renders.ps1`, que **solo renderiza**: deja
carpetas en `data/captures/` y una bitacora en `logs/cola_renders_*.log`, y no
escribe ninguna CSV. Medir es el paso de la mañana siguiente, a mano, porque
una medida mala se publica sola en las tablas del capitulo 5.

## Corrido el 26 de noviembre a las 17:51, y lo que salio

Se lanzo a mano en vez de esperar a las 18:30, porque Jose terminaba su
turno. **56.6 minutos, 14 de los 18 angulos.** Los cuatro que faltan no son
un fallo del render: son **la sala diciendo que no**. Inclinar el haz corre
cada luminaria `tan(angulo) x 4.5 m` a lo largo de la fila, y pasado cierto
angulo la primera o la ultima cae fuera del cuarto, que mide 30 m de largo y
15 m de ancho. `build_projector_row` lo comprueba y levanta `ValueError`
antes de renderizar.

| direccion | maximo que la sala admite | por que |
|-----------|---------------------------|---------|
| haz **lejos** de las camaras, `+y` | **48 grados** | la primera luminaria sale por la pared de las camaras: a 50 cae en y = -0.36 |
| haz **hacia** las camaras, `-y` | **57 grados** | la ultima sale por la pared del fondo: a 60 cae en y = 30.79 |
| haz **de costado**, `+x` | **59 grados** | sale por la pared lateral: a 60 cae en x = -7.79 con las paredes a +-7.50 |

Eso es un resultado de montaje y vale para el dia de la sesion: **mas alla de
esos angulos no hay como apuntar las luminarias en TV2**, independientemente
de lo que diga el contraste. Depende de donde empiece el cable: estos numeros
son para el cable de y = 5 a 23 con la fila 4.5 m encima.

Despues de la corrida se renderizaron los tres angulos mas grandes que si
caben, uno por direccion: 45, 55 y 55. El barrido de `+y` se queda en seis
angulos y no en siete, porque el septimo no existe.

**Un fallo silencioso, ya arreglado.** La cola informo **0 fallos** habiendo
perdido esos tres renders. La causa es que `blender --background --python`
devuelve 0 aunque el script reviente con una excepcion; hay que pasarle
`--python-exit-code 1`, que es lo que `tools/correr_cola_renders.ps1` hace
ahora. Y el error importa mas de lo que parece: un barrido se corta en el
primer angulo imposible, asi que no se pierde un render, se pierde el resto
de la lista. Por eso `+y` perdio 50 y 60 habiendo fallado solo el 50.

## Como se habia programado, para repetirlo

Tres barridos de inclinacion, los tres sobre la **misma sala, el mismo
cable y las mismas cinco luminarias reales**, con la unica diferencia de a
donde apuntan.

| # | barrido | variante | angulos | para que |
|---|---------|----------|---------|----------|
| 1 | el haz viaja **lejos** de las camaras | `TV2HAZLEJOS` | 0 a 60, paso 10 | es la unica direccion que ilumina la cara del cable que la camara ve, y hoy solo esta medida a 40 grados |
| 2 | el haz viaja **hacia** las camaras | `TV2HAZCAM` | 0 a 60, paso 10 | la direccion de todas las variantes de paneles, para que la comparacion sea angulo contra angulo y no solo a 40 |
| 3 | el haz **de costado**, atravesando el cable | `TV2HAZLADO` | 0, 20, 40, 60 | direccion nueva: cae sobre el limbo del cilindro, que es lo que la camara resuelve de cada tramo |

Dos controles que salen gratis de que sean la misma escena:

- A **inclinacion 0** los tres barridos son la misma escena, y tienen que dar
  la misma cifra. Si no la dan, el barrido no esta midiendo la direccion.
- Esa escena a 0 ya existe como `TV2HAZ0`, medida en el test de tres vias, asi
  que hay una tercera cifra con la que cuadrarlos.

**Lo que esto NO es.** El barrido publicado en `tab:tilt` del capitulo 5 corre
sobre la geometria `TV2`, con el cable de y = 2 a 20. Estos tres corren sobre
la del test de tres vias, cable de y = 5 a 23, porque inclinar en `+y` corre
cada luminaria 3.78 m rio arriba y con el cable arrancando en 2.0 la primera
caeria fuera de la sala. Son dos barridos distintos y no se mezclan: el
colector de `tools/medir_cuarto.py` solo recoge `stereo_sim_studioTV2_tilt*`,
asi que estas carpetas **no entran** en `medidas_inclinacion.csv` hasta que
alguien escriba su colector. Eso es a proposito.

## En cola, sin fecha

| # | render | por que no esta programado |
|---|--------|---------------------------|
| 4 | la esfera del sol completa con el **IMX296 y su 6 mm** | item abierto del capitulo 6. Son 112 direcciones, o sea un trabajo de toda la noche, y hace falta una variante `SOL296` que todavia no existe |
| 5 | las direcciones del borde de la esfera por **la pipeline completa** | item abierto del capitulo 6. No es un render, es procesar los que ya hay |
| 6 | el barrido de inclinacion de `TV2` con **`dof` encendido** | solo hace falta si estos renders se usan para entrenar el segmentador: el metro cercano sale nitido y en la realidad seria un borron grande |

## Como se programo

```powershell
schtasks /Create /TN LINKU_cola_renders /SC ONCE /ST 18:30 /F `
  /TR "powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\u_inras\Desktop\PROJECTS\STEREO_PHOTOGRAMMETRY_CM5\tools\correr_cola_renders.ps1"

schtasks /Query  /TN LINKU_cola_renders          # ver si sigue puesta
schtasks /Run    /TN LINKU_cola_renders          # lanzarla ahora
schtasks /Delete /TN LINKU_cola_renders /F       # quitarla
```

Es una tarea `ONCE`, de un solo disparo: hay que volver a crearla cada dia que
se quiera, y eso es deliberado, porque una cola que se dispara sola todas las
noches renderiza lo de ayer.
