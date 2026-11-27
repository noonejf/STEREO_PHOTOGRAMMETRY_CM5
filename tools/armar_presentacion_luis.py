#!/usr/bin/env python3
"""Arma la presentacion para la reunion con el estudio TV2.

    python tools/armar_presentacion_luis.py

Escribe ``Documentation/presentacion_luis_tv2.pptx``, 16:9.

**Para quien es.** Luis Domingues, que administra el estudio de la Facultad de
Comunicaciones, no es del equipo y no tiene por que saber de fotogrametria. La
presentacion existe para que en media hora entienda que vamos a montar, cuanto
espacio y cuanta luz hace falta, y que decisiones necesitamos de su lado. Por
eso casi no hay texto y casi todo son imagenes del montaje simulado.

**Rehecha el 27 de noviembre de 2026 con las luminarias reales.** La version
anterior mostraba doce paneles de 1 x 1 m y 24.5 m de cable a 5 m de altura,
que eran una suposicion nuestra. El 23 de noviembre Luis contesto que el TV2
tiene **dos Aputure LS 1200d Pro y cuatro STORM 1200x**, y eso cambio el
montaje entero: cinco proyectores de cono de 45 grados a 6.0 m, 18 m de cable
a 1.5 m del piso y molton negro obligatorio. El plan esta en
``Documentation/plan_sesion_tv2_luminarias.md`` y lo medido en
``SIMULATION/experimentos/estudio_luminarias_reales/RESULTADOS.md``.

**No inventes cifras aqui.** Cada numero de estas laminas sale de uno de esos
dos archivos. Si cambia el montaje, se cambian alli primero.

Las imagenes salen de ``SIMULATION/experimentos/``, que se regeneran con
``render_escenario.py`` y con ``render_studio_iterations.py``. Si una falta, el
guion lo dice y sigue con el resto en vez de reventar.
"""
from __future__ import annotations

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESC = os.path.join(ROOT, "SIMULATION", "experimentos", "escenario")
REAL = os.path.join(ROOT, "SIMULATION", "experimentos",
                    "estudio_luminarias_reales")
VISTAS = os.path.join(REAL, "vistas")
SALIDA = os.path.join(ROOT, "Documentation", "presentacion_luis_tv2.pptx")

FONDO = RGBColor(0x12, 0x14, 0x18)
TINTA = RGBColor(0xEC, 0xEF, 0xF4)
GRIS = RGBColor(0x92, 0x9C, 0xAB)
NARANJA = RGBColor(0xFF, 0x9A, 0x3C)
AZUL = RGBColor(0x4F, 0xA8, 0xFF)

W, H = Inches(13.333), Inches(7.5)


def nueva(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    fondo = s.background.fill
    fondo.solid()
    fondo.fore_color.rgb = FONDO
    return s


def texto(slide, x, y, w, h, cadena, tam=18, color=TINTA, negrita=False,
          alineado=PP_ALIGN.LEFT, interlineado=1.18):
    caja = slide.shapes.add_textbox(x, y, w, h)
    tf = caja.text_frame
    tf.word_wrap = True
    for i, linea in enumerate(cadena.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = alineado
        p.line_spacing = interlineado
        r = p.add_run()
        r.text = linea
        r.font.size = Pt(tam)
        r.font.color.rgb = color
        r.font.bold = negrita
        r.font.name = "Segoe UI"
    return caja


def vinetas(slide, x, y, w, items, tam=17, color=TINTA, salto=Pt(10)):
    caja = slide.shapes.add_textbox(x, y, w, Inches(0.5))
    tf = caja.text_frame
    tf.word_wrap = True
    for i, (fuerte, resto) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = salto
        p.line_spacing = 1.15
        r = p.add_run()
        r.text = fuerte
        r.font.size = Pt(tam)
        r.font.bold = True
        r.font.color.rgb = NARANJA
        r.font.name = "Segoe UI"
        if resto:
            r2 = p.add_run()
            r2.text = resto
            r2.font.size = Pt(tam)
            r2.font.color.rgb = color
            r2.font.name = "Segoe UI"
    return caja


def imagen(slide, ruta, x, y, ancho=None, alto=None):
    """Coloca una imagen si existe, y si no deja dicho que falta."""
    if not os.path.exists(ruta):
        texto(slide, x, y, Inches(5), Inches(0.6),
              f"[falta {os.path.basename(ruta)}]", tam=12, color=GRIS)
        print(f"  AVISO: falta {ruta}")
        return None
    kw = {}
    if ancho is not None:
        kw["width"] = ancho
    if alto is not None:
        kw["height"] = alto
    return slide.shapes.add_picture(ruta, x, y, **kw)


def rotulo(slide, x, y, w, cadena, color=TINTA):
    """Titulillo centrado bajo una imagen de una tira."""
    texto(slide, x, y, w, Inches(0.45), cadena, tam=14, color=color,
          alineado=PP_ALIGN.CENTER)


def pie(slide, cadena):
    texto(slide, Inches(0.62), Inches(6.92), Inches(12.1), Inches(0.4),
          cadena, tam=11, color=GRIS)


def titulo(slide, cadena, sub=None):
    texto(slide, Inches(0.62), Inches(0.42), Inches(12.1), Inches(0.8),
          cadena, tam=30, negrita=True)
    if sub:
        texto(slide, Inches(0.62), Inches(1.12), Inches(12.1), Inches(0.5),
              sub, tam=15, color=GRIS)


def construir():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # ---------------------------------------------------------- 1. portada
    s = nueva(prs)
    imagen(s, os.path.join(ESC, "tv2_tres_cuartos.png"),
           Inches(5.95), Inches(1.6), ancho=Inches(7.1))
    texto(s, Inches(0.7), Inches(1.6), Inches(5.0), Inches(0.5),
          "PROYECTO LINKU", tam=14, color=NARANJA, negrita=True)
    texto(s, Inches(0.7), Inches(2.1), Inches(5.0), Inches(2.0),
          "Medicion de un cable\nen tres dimensiones", tam=32, negrita=True)
    texto(s, Inches(0.7), Inches(3.9), Inches(4.8), Inches(1.4),
          "Que queremos montar en el estudio,\ny que necesitamos de ustedes",
          tam=17, color=GRIS)
    texto(s, Inches(0.7), Inches(5.6), Inches(5.0), Inches(1.2),
          "PUCP / APSCO\nNoviembre de 2026", tam=13, color=GRIS)
    pie(s, "El montaje simulado en Blender, ya con las cinco luminarias que "
           "usted nos confirmo el 23 de noviembre. El cable va dibujado mas "
           "grueso para que se vea.")

    # ------------------------------------------------- 2. que es el proyecto
    s = nueva(prs)
    titulo(s, "Que es, en una frase",
           "Dos satelites unidos por un cable, y una camara que mide ese "
           "cable sin tocarlo")
    vinetas(s, Inches(0.62), Inches(1.95), Inches(5.4), [
        ("Medimos un cable de 1 mm", " tendido en el vacio, en tres "
         "dimensiones, con dos camaras separadas 100 mm."),
        ("El resultado no es una foto", ", son numeros: largo del cable, "
         "cuanto se curva, a que distancia esta cada tramo."),
        ("Antes de volar hay que probarlo", " en tierra, y hace falta un "
         "espacio largo, oscuro y con luz controlada. De ahi el estudio."),
        ("Ya esta simulado con SUS luminarias", ". Rehicimos la simulacion "
         "con las cuatro STORM 1200x y la LS 1200d Pro en cuanto nos paso "
         "los modelos."),
    ], tam=16)
    imagen(s, os.path.join(ESC, "tv2_elevacion.png"),
           Inches(6.3), Inches(2.1), ancho=Inches(6.6))
    pie(s, "Vista de perfil del estudio simulado. Alturas y distancias "
           "reales; el grosor del cable, no.")

    # ------------------------------------------------------- 3. el montaje
    s = nueva(prs)
    titulo(s, "El montaje", "Lo que ocuparia el estudio durante la sesion")
    imagen(s, os.path.join(ESC, "tv2_planta.png"),
           Inches(0.62), Inches(1.75), ancho=Inches(8.1))
    vinetas(s, Inches(9.0), Inches(1.9), Inches(3.9), [
        ("18 m de cable", " tendido a lo largo del estudio"),
        ("A 1.5 m del piso", ", asi se monta a mano y sin andamio"),
        ("5 luminarias a 6.0 m", ", una cada 4.5 m: las 4 STORM 1200x y "
         "1 LS 1200d Pro, colgadas de la parrilla"),
        ("2 camaras", " juntas, en un extremo del cable"),
        ("Molton negro en el piso", ", unos 20 x 3 m bajo el cable"),
        ("3 a 4 horas", " de ocupacion, montaje y desmontaje incluidos"),
        ("Oscuridad", ": el resto del estudio sin luz durante la medicion"),
    ], tam=15, salto=Pt(8))
    pie(s, "Vista en planta. Los circulos son la huella de cada cono de 45 "
           "grados sobre el cable: por eso van una cada 4.5 m y no mas "
           "separadas.")

    # --------------------------------------------- 4. lo que ve la camara
    s = nueva(prs)
    titulo(s, "Lo que ve la camara",
           "Un hilo muy fino sobre fondo negro, y el piso iluminado detras")
    imagen(s, os.path.join(VISTAS, "TV2RECTO_left.jpg"),
           Inches(0.62), Inches(1.75), ancho=Inches(6.8))
    vinetas(s, Inches(7.7), Inches(2.0), Inches(5.2), [
        ("El cable ocupa 1 o 2 pixeles", " de ancho en la imagen. Es el hilo "
         "claro que cruza el cuadro."),
        ("Por eso la luz decide todo", ". Si el cable no resalta contra el "
         "fondo, no hay nada que medir."),
        ("Las manchas de abajo son el piso", ", una por luminaria. Ese fondo "
         "es lo que el molton negro tiene que bajar."),
        ("La imagen esta aclarada", " para esta lamina. El archivo original "
         "es mas oscuro, y asi esta bien: la camara lo ve de sobra."),
    ], tam=15, salto=Pt(9))
    pie(s, "Render de la simulacion con las cinco luminarias reales, camara "
           "izquierda, 4056 x 3040, reducido y aclarado con gamma 0.42.")

    # ------------------------------------ 5. por que la fila va tan arriba
    s = nueva(prs)
    titulo(s, "Por que la fila va a 6 m y no justo encima del cable",
           "No es cuestion de potencia, es si las huellas de los conos se "
           "tocan")
    imagen(s, os.path.join(REAL, "fig_cuarto_lux.png"),
           Inches(0.62), Inches(1.95), ancho=Inches(8.6))
    vinetas(s, Inches(9.45), Inches(2.0), Inches(3.45), [
        ("Un cono de 45 grados a 0.5 m", " del cable ilumina un circulo de "
         "medio metro y deja el resto negro: es la curva roja, con picos de "
         "cien mil lux y valles de uno."),
        ("A 6.0 m las huellas se solapan", " y el peor punto del cable "
         "queda en 4 400 lux, que es el 123 % de lo que necesitamos."),
        ("Por eso el cable baja a 1.5 m", ", para que quepan los 4.5 m de "
         "separacion bajo una parrilla de 10 m."),
    ], tam=14, salto=Pt(9))
    pie(s, "Modelo de fuente puntual con las candelas de la ficha de cada "
           "luminaria. El render de Cycles entrega un 30 % mas, asi que esta "
           "curva es la cota pesimista.")

    # ------------------------------------------ 6. las luminarias apuntan
    s = nueva(prs)
    titulo(s, "Las luminarias apuntan rectas hacia abajo",
           "Es la unica instruccion de montaje que no es obvia, y esta "
           "medida")
    ancho = Inches(3.9)
    for i, (archivo, rot) in enumerate([
            ("tilt000.0_left.jpg", "Vertical, contraste 112.9"),
            ("tilt030.0_left.jpg", "Inclinado 30, pierde 13 %"),
            ("tilt050.0_left.jpg", "Inclinado 50, pierde 28 %")]):
        x = Inches(0.62 + i * 4.04)
        imagen(s, os.path.join(VISTAS, archivo), x, Inches(1.95), ancho=ancho)
        rotulo(s, x, Inches(4.95), ancho, rot,
               color=NARANJA if i == 0 else TINTA)
    vinetas(s, Inches(0.62), Inches(5.5), Inches(12.1), [
        ("Cada luminaria va justo encima del tramo que ilumina.",
         " Inclinar el haz cuesta entre el 3 y el 42 % del contraste del "
         "cable segun el angulo, y no compra luz: la pone en una cara del "
         "cable que la camara no mira."),
        ("Pasado 30 grados empiezan a entrar bocas de luminaria al cuadro.",
         " Son los puntos blancos de la tercera imagen, y donde cae uno la "
         "medicion de ese tramo se pierde."),
    ], tam=14, salto=Pt(6))
    pie(s, "Barrido completo de 0 a 60 grados, misma escena y misma "
           "potencia. El conteo de bocas se hace sobre el render completo: en "
           "estas copias reducidas solo se ven las mas brillantes.")

    # ----------------------------------------------------------- 7. el piso
    s = nueva(prs)
    titulo(s, "El piso de madera es el problema, no la pared",
           "La misma escena, lo unico que cambia es que hay tela negra o no")
    ancho = Inches(5.9)
    imagen(s, os.path.join(VISTAS, "TV2_left.jpg"),
           Inches(0.62), Inches(1.9), ancho=ancho)
    imagen(s, os.path.join(VISTAS, "TV2MADERA_left.jpg"),
           Inches(6.82), Inches(1.9), ancho=ancho)
    rotulo(s, Inches(0.62), Inches(6.3), ancho,
           "Con molton negro: fondo medio 17.5 niveles", color=NARANJA)
    rotulo(s, Inches(6.82), Inches(6.3), ancho,
           "Madera desnuda: fondo medio 50.2 niveles")
    pie(s, "El fondo se triplica. No es que el cable se vea menos, es que "
           "hay el triple de fondo claro que descartar antes de llegar a el. "
           "Por eso pedimos cubrir el piso: unos 20 x 3 m bajo el cable. El "
           "par con y sin tela se renderizo con el haz inclinado 40 grados, "
           "de ahi la boca de luminaria que se ve arriba en las dos.")

    # ------------------------------------------------- 8. lo que pedimos
    s = nueva(prs)
    titulo(s, "Lo que necesitamos definir con ustedes",
           "Son cuatro cosas, y con media hora alcanza")
    vinetas(s, Inches(0.62), Inches(2.0), Inches(6.0), [
        ("1. La fecha.", " Proponemos el viernes 11 de diciembre, tres o "
         "cuatro horas. Es el unico dia que el equipo tiene libre completo."),
        ("2. El molton.", " Necesitamos cubrir el piso de madera, unos "
         "20 x 3 m. Lo tiene el estudio o lo llevamos nosotros?"),
        ("3. El kit de reflectores de las STORM.", " Las STORM traen solo el "
         "de 45 grados en la caja. Tienen tambien los de 15 y 30?"),
        ("4. El tramite y la operacion.", " Que documento presentamos, a "
         "quien y quien autoriza, y con que tecnico del estudio se coordina "
         "el manejo de las luces."),
    ], tam=16, salto=Pt(12))
    vinetas(s, Inches(7.1), Inches(2.0), Inches(5.8), [
        ("Lo que ya quedo resuelto con su respuesta del 23.",
         " Marca y modelo los tenemos, y con las fichas verificamos lo que "
         "nos faltaba: ninguna de las dos parpadea a nuestros tiempos de "
         "exposicion. Hay parrilla, asi que no llevamos tripodes. Y la "
         "energia alcanza de sobra, son 7.6 kW."),
        ("Lo unico que pedimos al tecnico el dia de la sesion.",
         " Las cuatro STORM en modo High-Speed y a 5600 K, para igualar a la "
         "LS, que es de temperatura fija. Sin difusores ni softbox, y las "
         "cinco apuntando rectas hacia abajo."),
    ], tam=14, salto=Pt(12))

    # -------------------------------------------------------- 9. el cierre
    s = nueva(prs)
    imagen(s, os.path.join(ESC, "orbita_anillo.png"),
           Inches(6.4), Inches(1.5), ancho=Inches(6.6))
    texto(s, Inches(0.7), Inches(2.0), Inches(5.3), Inches(1.4),
          "Lo que el estudio\nnos permite probar", tam=30, negrita=True)
    texto(s, Inches(0.7), Inches(3.5), Inches(5.3), Inches(2.0),
          "El cable en orbita recibe la luz del Sol desde una direccion que "
          "cambia todo el tiempo. En el estudio podemos reproducir ese "
          "barrido con las luminarias y comprobar, antes de volar, en que "
          "posiciones la medicion se sostiene.",
          tam=16, color=GRIS)
    texto(s, Inches(0.7), Inches(5.9), Inches(5.3), Inches(0.8),
          "Gracias. Quedamos atentos a la fecha.", tam=18,
          color=NARANJA, negrita=True)
    pie(s, "Diagrama del caso orbital: el cable, las dos camaras en un "
           "extremo, y las dieciseis posiciones del Sol que se simularon.")

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    prs.save(SALIDA)
    return SALIDA


if __name__ == "__main__":
    ruta = construir()
    print(f"escrito {ruta}  ({os.path.getsize(ruta) / 1e6:.1f} MB)")
