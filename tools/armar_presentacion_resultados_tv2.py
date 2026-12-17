#!/usr/bin/env python3
"""Arma la presentacion de resultados de la sesion TV2 del 11 de diciembre.

    python tools/armar_presentacion_resultados_tv2.py

Escribe ``Documentation/presentacion_resultados_tv2.pptx``, 16:9.

**Para quien es.** El equipo del proyecto, los profesores que estuvieron en el
estudio y Luis: gente que conoce el montaje pero no la pipeline. Cuenta que se
hizo, que se midio, que salio y que cambia la proxima vez. El detalle contra
los criterios registrados esta en el capitulo 10 de
``Documentation/LINKU_Experiment_TV2``; aqui va lo mismo con menos letra.

**No inventes cifras aqui.** Cada numero sale de
``Documentation/LINKU_Experiment_TV2/Registro_20261211/`` (cuaderno
transcrito, ``validacion_corrimientos.csv``, ``criterios_pipeline.csv``) o de
``SIMULATION/experimentos/tv2_real_11dic/``. Si cambia una medida, se cambia
alli y se regeneran las figuras con ``tools/fig_resultados_tv2.py``.

Los ayudantes de dibujo son los de ``armar_presentacion_luis.py``, para que
las dos presentaciones se vean iguales. Una imagen que falta se anota en la
lamina y el guion sigue.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from armar_presentacion_luis import (  # noqa: E402
    AZUL, GRIS, NARANJA, TINTA, H, W, imagen, nueva, pie, rotulo, texto,
    titulo, vinetas)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "Documentation", "LINKU_Experiment_TV2",
                   "Registro_20261211")
FIG = os.path.join(REG, "figuras")
FOTOS = os.path.join(REG, "fotos")
CUAD = os.path.join(REG, "cuaderno")
SIM = os.path.join(ROOT, "SIMULATION", "experimentos", "tv2_real_11dic")
SALIDA = os.path.join(ROOT, "Documentation", "presentacion_resultados_tv2.pptx")

I = Inches


def fig(nombre):
    return os.path.join(FIG, nombre)


def foto(prefijo):
    for f in sorted(os.listdir(FOTOS)):
        if f.startswith(prefijo):
            return os.path.join(FOTOS, f)
    return os.path.join(FOTOS, prefijo)


def cifra(s, x, y, numero, leyenda, color=NARANJA, w=2.9):
    texto(s, I(x), I(y), I(w), I(0.9), numero, tam=40, negrita=True, color=color)
    texto(s, I(x), I(y + 0.95), I(w), I(1.0), leyenda, tam=14, color=GRIS)


def tabla(s, x, y, anchos, filas, tam=13, alto=0.42, cabecera=True):
    """Tabla de texto suelto: columnas alineadas, sin marco."""
    for i, fila in enumerate(filas):
        cx = x
        for j, celda in enumerate(fila):
            es_cab = cabecera and i == 0
            color = GRIS if es_cab else (NARANJA if j == 0 else TINTA)
            texto(s, I(cx), I(y + i * alto), I(anchos[j]), I(alto), celda,
                  tam=tam - 1 if es_cab else tam, color=color,
                  negrita=(j == 0 and not es_cab))
            cx += anchos[j]


def construir():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # ------------------------------------------------------------ 1 portada
    s = nueva(prs)
    imagen(s, foto("194_"), I(6.2), I(1.25), ancho=I(6.6))
    texto(s, I(0.7), I(1.5), I(5.2), I(0.5), "PROYECTO LINKU", tam=14,
          color=NARANJA, negrita=True)
    texto(s, I(0.7), I(2.0), I(5.3), I(2.2),
          "La sesion en el estudio TV2:\nque hicimos y\nque conseguimos",
          tam=32, negrita=True)
    texto(s, I(0.7), I(4.75), I(5.0), I(1.0),
          "Resultados del 11 de diciembre de 2026,\ncontra los criterios "
          "que dejamos escritos antes", tam=16, color=GRIS)
    texto(s, I(0.7), I(6.1), I(5.0), I(0.8), "PUCP / APSCO\n15 de diciembre de 2026",
          tam=13, color=GRIS)

    # ------------------------------------------------------- 2 en una lamina
    s = nueva(prs)
    titulo(s, "En una lamina",
           "La sesion no pasa los criterios registrados, y dejo medido casi "
           "todo lo que faltaba medir")
    cifra(s, 0.7, 1.9, "484", "pares estereo a 4056 x 3040,\nen 29 tandas")
    cifra(s, 3.8, 1.9, "19.9 m", "de cordon tendido, con un\nvalor de lux por metro")
    cifra(s, 6.9, 1.9, "0.1 %", "de diferencia entre los\ncorrimientos del cuaderno\ny los que ven las camaras",
          color=AZUL)
    cifra(s, 10.0, 1.9, "15.8 m", "de cordon reconstruido en la\nmejor corrida, 79 % de la cinta")
    vinetas(s, I(0.7), I(4.35), I(12.0), [
        ("No pasa por la calibracion. ", "Las fotos sueltas con que se calibro "
         "y las rafagas con que se capturo no ven el mismo campo. La distancia "
         "sale bien al centro de la imagen y mal hacia los bordes."),
        ("No pasa por la luz. ", "Cinco charcos con huecos entre ellos: de 1100 "
         "a 4500 lux a lo largo del cordon, y los ultimos 2 m a oscuras."),
        ("La pipeline si llego al final. ", "Una corrida completa, con nube de "
         "puntos exportada y sus escalares. Traza el cordon visible en 5 de 8 pares."),
        ("Sabemos que cambiar. ", "Calibrar con rafaga, cerrar los huecos de "
         "luz, ver los dos extremos del cordon y fijar el fotometro en un pie."),
    ], tam=16)

    # ---------------------------------------------------- 3 que se buscaba
    s = nueva(prs)
    titulo(s, "Que fuimos a buscar",
           "Medir en metros un cordon de 1.0 mm, a 20 m, iluminado desde un "
           "solo lado como lo iluminaria el Sol")
    imagen(s, foto("157_"), I(7.1), I(1.85), ancho=I(5.6))
    vinetas(s, I(0.7), I(1.95), I(6.0), [
        ("A1, calibracion. ", "Que las camaras conviertan pixeles en metros "
         "con error conocido."),
        ("A2, luz. ", "Una sola direccion, pareja a lo largo del cordon y con "
         "al menos 2320 lux en el."),
        ("A3, pipeline. ", "Que la aplicacion, sin tocarla, encuentre el "
         "cordon, lo trace y entregue su largo."),
        ("A4, registro. ", "Que quede escrito lo necesario para repetir la "
         "sesion y para reconstruirla en Blender."),
    ], tam=17)
    texto(s, I(0.7), I(5.55), I(6.0), I(1.2),
          "Los umbrales se escribieron antes de la sesion (capitulo 2 del "
          "informe) y no se movieron al analizar.", tam=14, color=GRIS)

    # ------------------------------------------------------------ 4 montaje
    s = nueva(prs)
    titulo(s, "El montaje del dia",
           "Cordon Dyneema rosado de 1.0 mm, de las camaras a un poste movil; "
           "cinco Aputure 1200 en fila a su derecha")
    for k, (pref, leyenda) in enumerate((
            ("125_", "El prototipo, con el cordon amarrado"),
            ("145_", "La fila de focos con banderas negras"),
            ("133_", "El cordon iluminado y el piso brillante"))):
        x = 0.62 + k * 4.1
        imagen(s, foto(pref), I(x), I(1.9), ancho=I(3.9))
        rotulo(s, I(x), I(4.95), I(3.9), leyenda)
    vinetas(s, I(0.7), I(5.6), I(12.0), [
        ("Se probaron marcos difusores y se quitaron; ", "quedaron las banderas. "
         "Una franja blanca de la pared izquierda se tapo con tela negra."),
    ], tam=15)

    # ------------------------------------------------------------- 5 planta
    s = nueva(prs)
    titulo(s, "Donde estaba cada cosa",
           "Del cuaderno de la sesion, pasado a limpio")
    imagen(s, fig("tv2_planta_medida_es.png"), I(0.7), I(1.75), alto=I(5.1))
    imagen(s, os.path.join(CUAD, "1_plano_sala.jpg"), I(4.0), I(1.75), alto=I(5.1))
    vinetas(s, I(8.2), I(1.85), I(4.6), [
        ("19.9 m ", "de las camaras al poste, con cinta."),
        ("5.36 m ", "de la pared izquierda al cordon."),
        ("5.54 m ", "del cordon a la fila de focos."),
        ("Cinco focos ", "a 1.10, 5.10, 8.75, 12.25 y 16.95 m de las camaras."),
        ("Lentes a 1.37 m ", "del piso (sacado de las capturas)."),
        ("El poste se movio: ", "1.5 m a la izquierda, y despues 4.27 m a cada "
         "lado del centro, 14 losetas de 30.5 cm."),
    ], tam=15)
    pie(s, "Registro_20261211/cuaderno, focos.csv y lux_cordon.csv")

    # -------------------------------------------------------------- 6 altura
    s = nueva(prs)
    titulo(s, "La altura de los focos, que no se midio",
           "Se saco despues, de las mismas capturas")
    imagen(s, foto("168_"), I(8.6), I(1.85), alto=I(4.9))
    cifra(s, 0.7, 1.9, "3.35 m", "al centro de la lampara", w=5)
    vinetas(s, I(0.7), I(3.5), I(6.2), [
        ("El quinto foco aparece ", "6.3 a 6.4 grados sobre el horizonte de la "
         "camara y 16.6 a 17.8 grados a la derecha. El plano predice 18.1."),
        ("A 17.83 m de distancia en planta, ", "eso son 3.34 a 3.37 m de altura."),
        ("No depende de la profundidad estereo, ", "solo de la direccion y de "
         "la distancia anotada. Moviendo esa distancia entre 17.0 y 18.5 m la "
         "altura queda entre 3.24 y 3.44 m."),
    ], tam=16)

    # ----------------------------------------------------------------- 7 lux
    s = nueva(prs)
    titulo(s, "La luz a lo largo del cordon",
           "Sekonic L-858D-U en modo lux, una lectura por metro")
    imagen(s, fig("tv2_lux_medido_es.png"), I(0.6), I(1.75), ancho=I(8.4))
    vinetas(s, I(9.3), I(1.85), I(3.6), [
        ("2494 lux ", "de promedio entre 1 y 17 m."),
        ("1100 a 4500 lux: ", "uniformidad de 60.7 %, contra el 5 % pedido."),
        ("7 de 17 puntos ", "bajo el piso de 2320 lux."),
        ("50 y 5 lux ", "en los ultimos 2 m: el poste quedo fuera de la luz."),
    ], tam=15)
    texto(s, I(0.7), I(5.9), I(12), I(0.9),
          "Son cinco charcos de luz con huecos entre ellos. Donde hay hueco, "
          "la mascara del cordon se parte, y eso es lo que despues rompe el trazado.",
          tam=15, color=GRIS)

    # ---------------------------------------------------------- 8 inclinado
    s = nueva(prs)
    titulo(s, "Por que apuntando al foco dio menos",
           "La lectura inclinada salio menor en los 20 puntos, tipicamente 0.76 "
           "de la vertical")
    imagen(s, fig("tv2_inclinacion_fotometro_es.png"), I(0.6), I(1.8), ancho=I(7.6))
    vinetas(s, I(8.5), I(1.85), I(4.4), [
        ("El foco esta bajo: ", "a 3.35 m, visto desde 5.54 m, queda solo 19 "
         "grados sobre la horizontal."),
        ("Apuntarle exacto ", "ganaba apenas 6 %."),
        ("Pasados 38 grados ", "de inclinacion ya se pierde. 0.76 equivale a "
         "unos 63 grados."),
        ("El piso brillante ", "suma a la lectura vertical y casi nada a la inclinada."),
    ], tam=15)
    texto(s, I(0.7), I(5.75), I(12), I(1.0),
          "El angulo de inclinacion no se anoto, asi que los 63 grados son una "
          "inferencia. La serie que sirve es la vertical. El instrumento no "
          "fallo: falto una orientacion fija.", tam=15, color=GRIS)

    # ------------------------------------------------------------ 9 capturas
    s = nueva(prs)
    titulo(s, "Lo que se capturo",
           "14 fotos sueltas, 14 rafagas de 30 pares y una de 50")
    imagen(s, fig("tv2_hoja_capturas.jpg"), I(0.7), I(1.7), alto=I(5.2))
    vinetas(s, I(5.8), I(1.85), I(7.0), [
        ("Cordon tenso y quieto. ", "El caso de referencia."),
        ("Cordon con comba. ", "Flojo, quieto."),
        ("Poste corrido. ", "1.5 m a la izquierda, 4.27 m a la izquierda y "
         "4.27 m a la derecha."),
        ("Cordon en movimiento. ", "Balanceado a mano, con las camaras quietas."),
        ("No se llego a capturar: ", "las camaras en movimiento, ni un extremo "
         "tapado a proposito en una sola camara."),
        ("Exposicion automatica ", "en las dos camaras, sin registrar."),
    ], tam=15)
    pie(s, "Un cuadro por tanda, camara izquierda")

    # ------------------------------------------------------ 10 foto vs rafaga
    s = nueva(prs)
    titulo(s, "El hallazgo: foto suelta y rafaga no ven lo mismo",
           "Mismo tamano de archivo, distinto campo")
    imagen(s, fig("tv2_foto_vs_rafaga_es.png"), I(0.6), I(1.75), ancho=I(8.6))
    vinetas(s, I(9.45), I(1.85), I(3.5), [
        ("0.7102: ", "la foto suelta muestra solo el 71 % central de lo que "
         "muestra la rafaga."),
        ("La calibracion ", "se hizo con fotos sueltas; casi todo el "
         "experimento, con rafagas."),
        ("Sin corregir, ", "el cordon sale a 42 a 49 m."),
        ("Corregida, ", "la focal da 8.9 mm, que si es el lente de 8 mm."),
    ], tam=14)
    texto(s, I(0.7), I(5.75), I(12), I(0.9),
          "Por que un comando recorta y el otro no, todavia no se sabe: hay "
          "que leerlo en la Raspberry. Mientras tanto, la calibracion solo "
          "vale para fotos tomadas igual que las del tablero.", tam=15, color=GRIS)

    # --------------------------------------------------------- 11 corrimientos
    s = nueva(prs)
    titulo(s, "Validacion: los corrimientos del poste",
           "Lo unico de la sesion que se puede comparar contra una cinta sin "
           "pasar por la profundidad")
    imagen(s, fig("tv2_corrimientos_es.png"), I(0.6), I(1.75), ancho=I(7.9))
    tabla(s, 8.75, 1.9, (1.9, 1.3, 1.3), [
        ("Posicion", "Camaras", "Cuaderno"),
        ("Izq. cerca", "-1.50 m", "-1.50 m"),
        ("Izq. lejos", "-4.27 m", "-4.27 m"),
        ("Der. lejos", "+4.27 m", "+4.27 m"),
    ], tam=15)
    vinetas(s, I(8.75), I(3.85), I(4.1), [
        ("8.53 m contra 8.54 m ", "entre las dos posiciones lejanas."),
        ("La prueba real es la tercera: ", "el centro se ajusto con las dos "
         "lejanas, y la de 1.5 m, que no entro en el ajuste, cae en 1.50."),
    ], tam=14)
    texto(s, I(0.7), I(5.9), I(12), I(0.9),
          "Confirma la escala angular de las camaras y el factor 0.7102. "
          "Supone que el poste se movio de costado, siempre a 19.9 m. No dice "
          "nada de la profundidad.", tam=15, color=GRIS)

    # --------------------------------------------------------- 12 profundidad
    s = nueva(prs)
    titulo(s, "La distancia: bien al centro, mal a los bordes",
           "El mismo poste, a unos 20 m, segun donde cae en la imagen")
    imagen(s, fig("tv2_profundidad_campo_es.png"), I(0.6), I(1.8), ancho=I(7.6))
    vinetas(s, I(8.5), I(1.85), I(4.4), [
        ("Al centro: 19.7 m ", "contra 19.9 m de cinta. 1 % de diferencia."),
        ("Al borde izquierdo: 15.5 m. ", ""),
        ("Al borde derecho: 29.2 m. ", ""),
        ("El quinto foco, ", "a 17.8 m por el plano, sale a 24 o 25 m."),
    ], tam=15)
    texto(s, I(0.7), I(5.75), I(12), I(1.0),
          "La causa es la lamina anterior: el tablero de calibracion solo "
          "cubrio el 71 % central, y fuera de ahi la distorsion esta "
          "extrapolada. La direccion es confiable en toda la imagen; la "
          "distancia, solo cerca del centro.", tam=15, color=GRIS)

    # ------------------------------------------------------------ 13 pipeline
    s = nueva(prs)
    titulo(s, "La pipeline, par por par",
           "La aplicacion sin modificar, sobre ocho pares")
    imagen(s, fig("tv2_pipeline_largos_es.png"), I(0.6), I(1.75), ancho=I(8.6))
    vinetas(s, I(9.45), I(1.85), I(3.5), [
        ("5 de 8 ", "con el cordon visible trazado entero en las dos camaras."),
        ("3 de 8 ", "se quedan en un pedazo: la mascara se partio en un hueco de luz."),
        ("100 % ", "de las muestras sobrevive los filtros en todos."),
        ("Ninguno llega a 19.9 m. ", "El mejor quieto da 15.8 m."),
    ], tam=14)
    texto(s, I(0.7), I(5.6), I(12), I(1.2),
          "El largo corto no es un error de medida limpio. Se juntan tres "
          "cosas que estos datos no separan: el extremo cercano sale del "
          "cuadro, los ultimos 2 m no tienen luz, y la distancia esta sesgada "
          "fuera del centro.", tam=15, color=GRIS)

    # ------------------------------------------------------ 14 corrida completa
    s = nueva(prs)
    titulo(s, "Una corrida completa, de la foto a la nube",
           "Par 153013, cordon tenso: mascara, extremos, trazado, emparejado, 3D")
    imagen(s, fig("tv2_pipeline_153013.jpg"), I(0.6), I(1.8), ancho=I(8.0))
    rotulo(s, I(0.6), I(4.85), I(8.0),
           "Camara izquierda y derecha, con el camino trazado encima", color=GRIS)
    tabla(s, 9.0, 1.9, (2.3, 1.9), [
        ("Escalar", "Valor"),
        ("Largo", "15.80 m"),
        ("Rectitud", "1.000"),
        ("Profundidad", "0.28 a 15.16 m"),
        ("Puntos 3D", "1772"),
        ("Retenido", "100 %"),
        ("Diametro", "no medido"),
    ], tam=15)
    texto(s, I(0.7), I(5.6), I(12), I(1.2),
          "La nube queda en data/results/tv2_20261211_153013_cable.ply. La "
          "rectitud da 1.000 tambien en los pares con comba: a esta distancia "
          "esa metrica no distingue, y no hay que leerla como un logro.",
          tam=15, color=GRIS)

    # ------------------------------------------------ 15, 16 Blender vs realidad
    laminas_blender(prs)

    # ----------------------------------------------------------- 17 criterios
    s = nueva(prs)
    titulo(s, "Contra los criterios que dejamos escritos",
           "Veredicto segun la definicion registrada: no pasa, porque A1 no se cumple")
    tabla(s, 0.7, 1.8, (1.0, 5.6, 4.1, 1.6), [
        ("", "Que pedia", "Que salio", ""),
        ("A1.2", "Incertidumbre de la focal bajo 0.3 %", "0.23 %", "cumple"),
        ("A1.4", "Punto principal a menos de 5 % del centro", "5.5 % y 5.7 %", "no"),
        ("A1.5", "Calibrar y capturar en el mismo modo", "campos distintos (0.71)", "no"),
        ("A2.4", "Uniformidad de la luz dentro de 5 %", "60.7 %", "no"),
        ("A2.5", "Al menos 2320 lux en el cordon", "minimo 1100; 7 de 17 debajo", "no"),
        ("A3.1", "Mascara de una sola pieza, 80 % de pares", "1 de 8, ya limpia", "no"),
        ("A3.3", "Trazado automatico completo, 50 %", "5 de 8", "cumple"),
        ("A3.4", "90 % de muestras retenidas", "100 % en 8 de 8", "cumple"),
        ("A3.5", "Largo dentro de 10 % de la cinta", "sin par con el cordon entero", "no evaluable"),
        ("A3.7", "Una corrida completa con nube exportada", "si, par 153013", "cumple"),
    ], tam=14, alto=0.4)
    texto(s, I(0.7), I(6.3), I(12), I(0.6),
          "Sin medir: luz parasita, colimacion, estabilidad, parpadeo y "
          "temperatura de color. Las marcas de los anillos no se registraron.",
          tam=13, color=GRIS)

    # ----------------------------------------------------------- 18 luxometro
    s = nueva(prs)
    titulo(s, "El luxometro que necesitamos",
           "El Sekonic mide bien en lux; lo que falto fue como se sostuvo")
    imagen(s, fig("fotometro_recorte.jpg"), I(0.7), I(1.85), alto=I(4.3))
    rotulo(s, I(0.5), I(6.2), I(3.6), "El Sekonic L-858D-U de la sesion", color=GRIS)
    vinetas(s, I(4.4), I(1.85), I(8.4), [
        ("1. Un pie y un angulo fijo. ", "El fotometro montado a la altura "
         "del cordon, receptor mirando a la fila de focos, con el angulo "
         "anotado. Es lo que mas mejora la medida y no cuesta nada."),
        ("2. Un luxometro de clase declarada. ", "Por ejemplo el Konica "
         "Minolta T-10A: clase B de DIN 5032-7, respuesta de coseno dentro "
         "de 3 %, linealidad de 2 %. El Sekonic es un fotometro de "
         "exposicion: repite a 0.1 EV, que son unos 7 %, y no esta "
         "clasificado como luxometro."),
        ("3. Medir lo que ve la camara. ", "La luminancia del cordon desde "
         "la posicion de la camara, con un medidor puntual de 1 grado. Es "
         "el dato que la comparacion con Blender necesita de verdad."),
        ("Lo que no importa: ", "el diafragma f/8 puesto en el Sekonic. En "
         "modo lux la lectura es absoluta y ese ajuste no interviene."),
    ], tam=15)
    pie(s, "Fuentes: sekonic.com (L-858D-U), sensing.konicaminolta.us (T-10A). "
        "El modo puntual del L-858D falta verificarlo en su manual.")

    # ------------------------------------------------------- 19 proxima sesion
    s = nueva(prs)
    titulo(s, "Que cambia la proxima sesion",
           "En el orden en que cada cosa bloquea el veredicto")
    vinetas(s, I(0.7), I(1.85), I(12.0), [
        ("1. Calibrar con el mismo comando con que se captura. ", "Una rafaga "
         "larga con el tablero, llevandolo hasta los bordes del cuadro. La "
         "herramienta que elige los pares ya existe."),
        ("2. Marcar los anillos de foco y diafragma ", "y fotografiar las marcas, antes y despues."),
        ("3. Cerrar los huecos de luz. ", "Mas traslape entre haces o difusion "
         "que se quede puesta, y un foco para los ultimos 2 m."),
        ("4. Los dos extremos del cordon dentro del cuadro, ", "con una marca "
         "visible en cada uno. Sin eso el largo no se puede comparar con la cinta."),
        ("5. El fotometro en un pie, ", "con la orientacion anotada."),
        ("6. Exposicion, ganancia y balance fijos ", "y escritos."),
        ("7. Capturar lo que falto: ", "camaras en movimiento y un extremo tapado."),
    ], tam=16)

    # -------------------------------------------------------------- 20 dudas
    s = nueva(prs)
    titulo(s, "Lo que todavia no sabemos",
           "Preguntas abiertas, para quien estuvo en la sala")
    vinetas(s, I(0.7), I(1.9), I(12.0), [
        ("La linea A200S00 del cuaderno. ", "Nadie recuerda que anota."),
        ("Cual de los dos comandos recorta el sensor, ", "y por que. Se lee en "
         "la Raspberry en diez minutos."),
        ("Si el poste se movio solo de costado. ", "La validacion de los "
         "corrimientos lo supone."),
        ("A que potencia estaban los focos. ", "Las pantallas de los balastos "
         "no lo muestran en las fotos."),
        ("Si se toco el foco de los lentes ", "entre la calibracion del 10 y "
         "la sesion del 11."),
        ("La separacion real entre lentes. ", "La calibracion dice 137.8 mm y "
         "el render uso 150 mm. Falta medirla con regla en el prototipo."),
    ], tam=17)

    prs.save(SALIDA)
    print(f"{len(prs.slides._sldIdLst)} laminas -> {SALIDA}")


def laminas_blender(prs):
    """Blender contra la realidad. Lee lo que dejo SIMULATION/tv2_real_11dic."""
    sim = lambda n: os.path.join(SIM, n)  # noqa: E731

    s = nueva(prs)
    titulo(s, "Blender, rehecho con lo que medimos",
           "Focos rectos al cordon y cinco banderas iguales delante de ellos, "
           "como en la sala")
    imagen(s, sim(os.path.join("como_las_fotos", "foto_153_contra_render.jpg")),
           I(2.37), I(1.7), ancho=I(8.6))
    vinetas(s, I(0.7), I(5.25), I(11.9), [
        ("Medido: ", "posicion y altura de los focos, distancias, poste, cordon."),
        ("Leido de las fotos: ", "focos en perpendicular al cordon; banderas "
         "a 1.7 m del foco, con el borde a 2.65 m. Cortan la parte baja del "
         "haz y dejan el piso negro hasta el cordon."),
        ("Medido despues (Luis, 17 dic): ", "las banderas son paneles de 48 x "
         "48 pulgadas, dos por foco, verticales y desdoblados: 1.22 x 2.44 m. "
         "El ancho coincide con lo leido; lo que sigue sin medirse es a que "
         "altura del piso colgaban."),
        ("Ajustado: ", "intensidad de cada foco, angulo del haz, holgura del "
         "cordon y una sola exposicion."),
    ], tam=12, salto=Pt(3))
    pie(s, "Una primera version giraba los focos hasta 13 grados para calzar "
        "el lux. No era el montaje real y se retiro.")

    s = nueva(prs)
    titulo(s, "El lux: con los focos rectos no calza",
           "852 lux de error entre 1 y 17 m, el 34 % de la media")
    imagen(s, sim("lux_simulado_vs_medido.png"), I(0.6), I(1.8), ancho=I(6.6))
    rotulo(s, I(0.6), I(5.0), I(6.6),
           "Lux medido contra el modelo de cinco focos", color=GRIS)
    vinetas(s, I(7.6), I(1.8), I(5.2), [
        ("Focos de 78 a 132 kcd, ", "haz de 35 grados a media potencia. "
         "Ajustado, no medido."),
        ("El final oscuro no sale. ", "Medimos 50 y 5 lux a 18 y 19 m; el "
         "modelo da 1741 y 694. Un foco recto en 16.95 m no se corta asi en "
         "un metro: algo lo tapaba hacia el fondo."),
        ("Los picos estan corridos. ", "Medidos en 4, 8, 11 y 16 m; los focos "
         "anotados en 5.10, 8.75, 12.25 y 16.95 m. Un foco solo tiene su "
         "maximo exactamente en su propio metro, asi que la simulacion no "
         "puede correr un pico: las dos cintas no midieron lo mismo."),
        ("Un metro de corrimiento explica la mitad del error. ", "Barrido: "
         "803 lux sin corrimiento, 442 a 592 con un metro. El signo depende "
         "de si la bandera corta el cordon, asi que hay que volver a medir."),
    ], tam=12, salto=Pt(5))
    pie(s, "Con los focos girados el error bajaba a 362 lux, pero ese montaje "
        "no existio.")

    s = nueva(prs)
    titulo(s, "Realidad contra Blender, las cuatro posiciones",
           "Arriba las capturas reales de la camara izquierda; abajo el render de la misma escena")
    imagen(s, sim("comparacion_cuatro.png"), I(0.95), I(1.65), alto=I(4.95))
    pie(s, "La misma transformacion de pantalla en las dos filas. Los rotulos de la figura estan en ingles.")

    s = nueva(prs)
    titulo(s, "Que se parece y que no",
           "Blender pone los focos, las banderas y el cordon donde estan en la foto; la luz todavia no")
    imagen(s, sim("comparacion_tenso.png"), I(0.6), I(1.75), ancho=I(7.4))
    vinetas(s, I(8.3), I(1.8), I(4.6), [
        ("Se parece: ", "la linea del cordon. Sale del cuadro a 11 px de la "
         "fila real cuando esta tenso, y a 22 px en el peor caso."),
        ("Se parece: ", "el piso negro entre los focos y el cordon."),
        ("No se parece: ", "el ancho. Con el cordon de 1.0 mm la geometria "
         "pide 1.1 px a 5 m: la foto da 4 px y el render 1.8."),
        ("No se parece: ", "el brillo del cordon. Corrido a la izquierda, 1.6 "
         "a 2.7 veces mayor en el render; a la derecha, 12 veces menor."),
        ("No se parece: ", "los charcos de luz del piso, brillantes y "
         "festoneados en la foto, tenues en el render."),
        ("No se parece: ", "el fondo. La pared gris del render no se ve en la sala real."),
    ], tam=13, salto=Pt(6))
    texto(s, I(0.7), I(5.15), I(7.3), I(1.8),
          "La simulacion sirve para decidir donde va cada cosa. Todavia no "
          "predice cuanta luz llega al cordon ni como se vera la mascara. "
          "El borde de la bandera es un interruptor, no una perilla: por "
          "debajo de 2.74 m no tapa ni un rayo al cordon y por encima tapa el "
          "36 % de ellos, justo los de enfrente de cada foco.", tam=13,
          color=GRIS)


if __name__ == "__main__":
    construir()
