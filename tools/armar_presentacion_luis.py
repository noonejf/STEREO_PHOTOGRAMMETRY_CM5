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

**Ampliada el 2 de diciembre con el experimento explicado.** El mazo
saltaba de "que es el proyecto" a "cuanto espacio necesito", y Luis se
quedaba sin saber que se mide ni por que es dificil. Las laminas 4 a 9
cubren eso: el equipo, el problema, el trazado, lo ya medido en la caja
oscura, el software y el salto al cuarto grande. Las dos vistas del
montaje, la elevacion de la lamina 3 y la planta de la 10, se **dibujan**
con ``tools/fig_elevacion_tv2.py`` y ``tools/fig_planta_tv2.py``, y no
salen de los renders de ``render_escenario.py``: aquellos no llevan ni una
cota y sus rotulos se posan encima del dibujo sin flecha.

Las imagenes salen de tres sitios. ``SIMULATION/experimentos/`` para la
simulacion del estudio, que se regenera con ``render_escenario.py`` y con
``render_studio_iterations.py``. ``Documentation/Posts_ISSP/figures/`` para
las ilustraciones del experimento, de ``rotular_ilustraciones_posts.py``:
**sus rotulos estan en ingles**, porque se hicieron para los posts del
ISSSP. Y ``data/results/comparacion_trazadores_3escenas.png``, de
``figure_compare_tracers.py --disposicion columnas``, que es la unica de
todas que ya venia en espanol. Si una falta, el guion lo dice y sigue con
el resto en vez de reventar.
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
POSTS = os.path.join(ROOT, "Documentation", "Posts_ISSP", "figures")
RESULTADOS = os.path.join(ROOT, "data", "results")
SALIDA = os.path.join(ROOT, "Documentation", "presentacion_luis_tv2.pptx")

FONDO = RGBColor(0x12, 0x14, 0x18)
TINTA = RGBColor(0xEC, 0xEF, 0xF4)
GRIS = RGBColor(0x92, 0x9C, 0xAB)
NARANJA = RGBColor(0xFF, 0x9A, 0x3C)
AZUL = RGBColor(0x4F, 0xA8, 0xFF)

W, H = Inches(13.333), Inches(7.5)


# Que imagen coloco cada lamina. Se registra aqui en vez de mantener una
# lista aparte porque una lista aparte se desincroniza: las rutas viven
# dentro de construir(), y la unica forma de que la carpeta de la reunion
# lleve exactamente lo que se proyecta es que la anote quien las coloca.
USADAS: list = []
_LAMINA = [0]


def nueva(prs):
    _LAMINA[0] += 1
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
    USADAS.append((_LAMINA[0], ruta))
    return slide.shapes.add_picture(ruta, x, y, **kw)


def recorte_arriba(pic, frac):
    """Tapa una banda superior de la imagen sin deformarla.

    Hace falta porque las ilustraciones de ``Documentation/Posts_ISSP``
    traen su propio titulo en ingles quemado en el pixel, y en una lamina
    que ya tiene titulo en espanol eso se lee como un error. Recortar por
    ``crop_top`` deja el marco del mismo alto, asi que hay que bajar el
    alto en la misma fraccion o la figura sale estirada.
    """
    if pic is None:
        return pic
    pic.crop_top = frac
    pic.height = int(round(pic.height * (1.0 - frac)))
    return pic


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
    USADAS.clear()
    _LAMINA[0] = 0
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # --------------------------------------------------------- 1. portada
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
          "PUCP / APSCO\nDiciembre de 2026", tam=13, color=GRIS)
    # Sin pie. Jose lo quito a mano en PowerPoint el 29 de noviembre y
    # regenerar la presentacion lo devolvia; se quita aqui para que la
    # edicion sobreviva a la siguiente corrida.

    # ---------------------------------------------- 2. que es el proyecto
    s = nueva(prs)
    titulo(s, "Que es, en una frase",
           "Dos satelites unidos por un cable, y una camara que mide ese "
           "cable sin tocarlo")
    # En rejilla de dos por dos. La elevacion se fue a su propia lamina,
    # y con el hueco que dejo una sola columna ocupaba media lamina y una
    # de ancho entero daba renglones de mas de cien caracteres.
    REJILLA = (
        ("Medimos un cable de 1 mm", " tendido en el vacio, en tres "
         "dimensiones, con dos camaras separadas 100 mm."),
        ("Antes de volar hay que probarlo", " en tierra, y hace falta un "
         "espacio largo, oscuro y con luz controlada. De ahi el estudio."),
        ("El resultado no es una foto", ", son numeros: largo del cable, "
         "cuanto se curva, a que distancia esta cada tramo."),
        ("Ya esta simulado con SUS luminarias", ". Rehicimos la simulacion "
         "con las cuatro STORM 1200x y la LS 1200d Pro en cuanto nos paso "
         "los modelos."),
    )
    for i, item in enumerate(REJILLA):
        vinetas(s, Inches(0.62 + 6.33 * (i % 2)), Inches(2.25 + 2.45 * (i // 2)),
                Inches(5.75), [item], tam=19)
    pie(s, "La sesion es una tarde en su estudio, con el cuarto a oscuras.")

    # -------------------------------------------- 3. el montaje de perfil
    # La elevacion sale de tools/fig_elevacion_tv2.py y no del render
    # ortografico tv2_elevacion.png, que es el mismo montaje pero con los
    # rotulos posados encima del dibujo, sin flechas y sin una sola cota.
    # Necesita la lamina entera: a media lamina su letra cae a 6 pt.
    s = nueva(prs)
    titulo(s, "El montaje, visto de perfil",
           "A escala, con las tres cifras que deciden el dia de la sesion")
    imagen(s, os.path.join(ESC, "tv2_elevacion_plano.png"),
           Inches(0.62), Inches(1.78), ancho=Inches(12.1))
    pie(s, "Las luminarias van a 6.0 m, que es la altura a la que su cono "
           "de 45 grados cubre el tramo que le toca. El cable va a 1.5 m "
           "del piso para poder tenderlo a mano, sin andamio.")

    # -------------------------------------------------- 4. el instrumento
    # Las seis laminas que siguen son el experimento explicado, y no
    # estaban: el mazo saltaba de "que es" a "cuanto espacio necesito".
    # Las ilustraciones salen de Documentation/Posts_ISSP/figures, que se
    # hicieron para los posts del ISSSP, y por eso sus rotulos estan en
    # ingles. Se regeneran con tools/rotular_ilustraciones_posts.py.
    s = nueva(prs)
    titulo(s, "Con que se mide",
           "Dos camaras iguales en una sola pieza rigida")
    # Bajada a 2.75: la figura es muy apaisada y arriba dejaba un hueco
    # de pulgada y media bajo la imagen con la columna de texto llena.
    imagen(s, os.path.join(POSTS, "fig_post1_rig.png"),
           Inches(0.62), Inches(2.55), ancho=Inches(7.5))
    vinetas(s, Inches(8.25), Inches(2.2), Inches(4.45), [
        ("Dos camaras de 12 megapixeles", ", con lentes de 8 mm, las dos "
         "mirando al mismo sitio."),
        ("Separadas 100 mm", ". Esa separacion es la que da la "
         "profundidad: cada camara ve el cable desde un punto distinto y "
         "la diferencia entre las dos imagenes es la distancia."),
        ("La pieza es rigida a proposito", ". Si una camara se mueve "
         "respecto de la otra despues de calibrar, la medida se mueve con "
         "ella."),
        ("Detras va una Raspberry Pi", " que dispara las dos a la vez y "
         "guarda el par."),
    ], tam=14, salto=Pt(9))
    pie(s, "Soporte impreso en 3D, el mismo que se lleva al estudio.")

    # ---------------------------------------------- 5. por que es dificil
    s = nueva(prs)
    titulo(s, "Por que un cable es dificil de medir",
           "Dos trozos del mismo cable son identicos, asi que la vision "
           "estereo de siempre no sabe cual es cual")
    imagen(s, os.path.join(POSTS, "fig_post2_problem_solution.png"),
           Inches(0.62), Inches(1.95), ancho=Inches(12.1))
    pie(s, "Izquierda: dos parches del mismo cordon, ampliados. La "
           "receta normal busca puntos parecidos, y aqui todo se parece. "
           "Derecha: lo que hacemos en vez de eso, trazar la curva entera "
           "en cada camara y emparejarla punto a punto.")

    # ------------------------------------------------ 6. como se resuelve
    s = nueva(prs)
    titulo(s, "El cable se traza entero, no se busca punto por punto",
           "Tres imagenes nuestras, cada una trazada por dos algoritmos "
           "nuestros, contra la forma verdadera")
    imagen(s, os.path.join(RESULTADOS, "comparacion_trazadores_3escenas.png"),
           Inches(0.45), Inches(1.72), alto=Inches(5.05))
    vinetas(s, Inches(7.72), Inches(1.95), Inches(5.1), [
        ("Arriba el metodo viejo, abajo el de ahora.", " La misma imagen "
         "para los dos."),
        ("Azul grueso: el cable de verdad.", " Linea fina: por donde creyo "
         "ir el algoritmo."),
        ("Tres formas a proposito dificiles.", " Un muelle, un nudo y una "
         "marana. En el nudo el metodo viejo se pierde en el primer cruce "
         "y solo cubre el 39 % del cable."),
        ("El de ahora cubre el 100 % en las tres.", " Resuelve los cruces "
         "antes de empezar a caminar, en vez de decidir sobre la marcha."),
        ("El cable del estudio es el caso facil.", " Va tenso y no se cruza "
         "consigo mismo, y ahi los dos aciertan. Lo dificil se prueba aqui "
         "para que lo de alla no sorprenda."),
    ], tam=13, salto=Pt(9))
    pie(s, "Escenas generadas por nosotros, con la forma verdadera conocida, "
           "que es lo que permite puntuar. Son 60 escenas asi las que miden "
           "cada cambio del software antes de que toque una foto real.")

    # ---------------------------------------------- 7. lo que ya se midio
    s = nueva(prs)
    titulo(s, "Lo que ya se midio",
           "Una caja oscura de mesa, con una lampara haciendo de Sol")
    imagen(s, os.path.join(POSTS, "fig_post4_darkbox.png"),
           Inches(0.62), Inches(2.0), alto=Inches(3.9))
    imagen(s, os.path.join(POSTS, "fig_post1_pair.jpg"),
           Inches(5.75), Inches(2.55), ancho=Inches(7.0))
    rotulo(s, Inches(0.62), Inches(6.0), Inches(4.7),
           "La caja, sin el panel de delante")
    rotulo(s, Inches(5.75), Inches(5.35), Inches(7.0),
           "Un par real: la misma cuerda desde las dos camaras",
           color=NARANJA)
    pie(s, "La cuerda sale corrida de una imagen a la otra, y ese corrimiento "
           "es la distancia. La caja da oscuridad pero no da 18 m, y por eso "
           "hace falta el estudio.")

    # ----------------------------------------------------- 8. el software
    s = nueva(prs)
    titulo(s, "El software ya esta hecho",
           "Calibracion, deteccion del cable, trazado y medida, todo en una "
           "sola aplicacion")
    imagen(s, os.path.join(POSTS, "fig_gui_sphere.png"),
           Inches(0.62), Inches(1.95), ancho=Inches(8.6))
    vinetas(s, Inches(9.45), Inches(2.1), Inches(3.3), [
        ("Esta es la pantalla de simulacion", ", que solo lee lo ya medido."),
        ("A la derecha, el par", " que ven las dos camaras con el Sol en "
         "una direccion concreta."),
        ("Sobre cable tenso simulado", " el error de largo fue 9.4 % y "
         "9.1 %, dentro del 10 % que nos pusimos."),
        ("Lo que falta son datos reales", " a 18 m. Eso es exactamente lo "
         "que da la sesion."),
    ], tam=13, salto=Pt(10))
    pie(s, "Captura de la aplicacion. Las cifras salen de los CSV de la "
           "simulacion, que estan versionados.")

    # --------------------------------------------- 9. el salto al estudio
    s = nueva(prs)
    titulo(s, "Por eso hace falta un cuarto oscuro entero",
           "La misma idea de la caja, a escala real")
    recorte_arriba(
        imagen(s, os.path.join(POSTS, "fig_post3_studio.png"),
               Inches(0.62), Inches(1.9), ancho=Inches(7.65)),
        0.075)
    vinetas(s, Inches(8.6), Inches(2.1), Inches(4.1), [
        ("18 m de cable", ", que es lo que no cabe en una caja."),
        ("Las dos camaras en un extremo", ", quietas, mirando a lo largo "
         "del cable."),
        # No "rectas hacia abajo": la ilustracion de al lado es el render
        # del 4 de diciembre, con las cinco a un lado y el haz inclinado
        # 20 grados de costado, y la lamina 13 dice por que.
        ("Cinco luminarias a un lado", ", inclinadas hacia el cable."),
        ("El piso de madera hay que taparlo", ". Es lo que mas estorba, y "
         "mas adelante esta medido."),
    ], tam=14, salto=Pt(10))
    pie(s, "Ilustracion del montaje. El cable y las camaras estan dibujados "
           "mas grandes que en la realidad.")

    # ------------------------------------------- 10. el montaje en planta
    # La planta sale de tools/fig_planta_tv2.py, por lo mismo que la
    # elevacion de la lamina 3. El render tv2_planta.png decia "15 m de
    # ancho" en una esquina donde no se ve ninguna pared, porque la
    # camara ortografica recortaba antes de llegar a ellas.
    s = nueva(prs)
    titulo(s, "El montaje", "Lo que ocuparia el estudio durante la sesion")
    imagen(s, os.path.join(ESC, "tv2_planta_plano.png"),
           Inches(0.50), Inches(1.80), ancho=Inches(7.8))
    vinetas(s, Inches(8.62), Inches(1.9), Inches(4.3), [
        ("18 m de cable", " tendido a lo largo del estudio"),
        ("A 1.5 m del piso", ", asi se monta a mano y sin andamio"),
        ("5 luminarias sobre tripodes", ", una cada 4.5 m y a 4.7 m de "
         "alto como minimo"),
        ("2 camaras", " juntas, en un extremo del cable"),
        ("Molton negro en el piso", ", unos 20 x 3 m bajo el cable"),
        ("3 a 4 horas", " de ocupacion, montaje y desmontaje incluidos"),
        ("Oscuridad", ": el resto del estudio sin luz durante la medicion"),
    ], tam=15, salto=Pt(8))
    pie(s, "Planta a escala. Los circulos son la huella de cada cono de 45 "
           "grados sobre el cable. Las dos rayas rosadas son lo que entra "
           "en la foto: a 21 m de las camaras, el ancho entero del estudio.")

    # -------------------------------------------- 11. lo que ve la camara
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

    # -------------------------------------- 12. la altura de los tripodes
    # Antes decia "por que la fila va a 6 m y no justo encima del cable" y
    # mostraba fig_cuarto_lux.png, cuya cuarta curva era un control absurdo
    # a 0.5 m del cable. Luis confirmo el 1 de diciembre que no hay parrilla
    # y van tripodes, asi que la pregunta dejo de ser academica y la lamina
    # ahora contesta la que de verdad se va a negociar el viernes.
    s = nueva(prs)
    titulo(s, "Que altura necesitan los tripodes",
           "Lo que decide no es la potencia, es si las huellas de los conos "
           "se tocan")
    # La figura completa del informe, no la version simplificada. Jose la
    # pidio asi el 2 de diciembre y la explica el mismo, de modo que la
    # lamina le cede todo el espacio y se queda sin vinetas: las tres que
    # habia repetian en texto lo que la figura ya rotula. Por alto y no
    # por ancho, que al ancho completo se sale de la diapositiva.
    imagen(s, os.path.join(REAL, "fig_altura_tripode.png"),
           Inches(2.33), Inches(1.52), alto=Inches(5.25))
    pie(s, "4.7 m es el minimo y 5.6 m el optimo; mas alto empeora. Modelo "
           "de fuente puntual con las candelas de la ficha de cada "
           "luminaria, asi que es la cota pesimista: el render de Cycles "
           "entrega un 30 % mas. Los cinco picos no son iguales por la onda "
           "del cable y porque la del centro es la LS 1200d Pro, que da el "
           "71.8 % de una STORM.")

    # ----------------------------------------- 13. las luminarias apuntan
    # Rehecha el 4 de diciembre de 2026. Decia "apuntan rectas hacia
    # abajo" y mostraba el barrido de inclinacion de la variante TV2, que
    # inclina a lo largo del cable. Esa conclusion era correcta para las
    # dos direcciones medidas entonces, y la tercera, de costado, la
    # contradice: a 20 grados da MAS contraste que el vertical. Las tres
    # imagenes son ahora el mismo angulo en las tres direcciones, que es
    # la comparacion que decide, y salen de medidas_direccion_haz.csv.
    s = nueva(prs)
    titulo(s, "Las luminarias apuntan de costado, no a lo largo del cable",
           "La instruccion de montaje que no es obvia: lo que cuesta no es "
           "inclinar, es hacia donde")
    ancho = Inches(3.9)
    for i, (archivo, rot) in enumerate([
            ("TV2HAZLEJOS_tilt040.0_left.jpg",
             "A lo largo, lejos: 72.8"),
            ("TV2HAZCAM_tilt040.0_left.jpg",
             "A lo largo, hacia las camaras: 76.1"),
            ("TV2HAZLADO_tilt040.0_left.jpg",
             "De costado: 89.9")]):
        x = Inches(0.62 + i * 4.04)
        imagen(s, os.path.join(VISTAS, archivo), x, Inches(1.95), ancho=ancho)
        rotulo(s, x, Inches(4.86), ancho, rot,
               color=NARANJA if i == 2 else TINTA)
    # Seis renglones a 13 pt entran justos entre el rotulo y el pie, que
    # esta clavado en 6.92: con el bloque en 5.45 la tercera vineta se le
    # montaba encima. Si se alarga una vineta, hay que acortar otra.
    vinetas(s, Inches(0.62), Inches(5.30), Inches(12.1), [
        ("Las tres imagenes son el mismo angulo, 40 grados, y la misma "
         "potencia.", " Lo unico que cambia es a donde mira el haz. El "
         "numero es el contraste del cable; con el haz recto hacia abajo "
         "son 90.7, asi que de costado empata y las otras dos pierden "
         "el 16 y el 20 %."),
        ("De costado es mejor porque ilumina el canto del cable.",
         " La camara mira a lo largo del cable, asi que de cada tramo ve "
         "el borde y no la cara de arriba. A 20 grados de costado el "
         "contraste sube a 94.4, por encima del haz vertical."),
        ("Y ninguna boca de luminaria entra al cuadro.",
         " Ni a 55 grados. Hacia las camaras si entran: son los puntos "
         "blancos de la imagen del medio."),
    ], tam=13, salto=Pt(5))
    pie(s, "Barrido de las tres direcciones, misma escena y misma potencia, "
           "con el cable de 5 a 23 m para que las tres quepan en la sala: "
           "sirve para comparar direcciones entre si. Las cinco luminarias "
           "van del mismo lado, a 1.64 m del cable, apuntandolo.")

    # -------------------------------------------------------- 14. el piso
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

    # ------------------------------------------ 15. la agenda del viernes
    # Reescrita tras la respuesta de Luis del 1 de diciembre. Lo que decia
    # antes contradecia esa respuesta en dos puntos: daba la fecha del 11
    # por proponer cuando ya quedo, y afirmaba "hay parrilla, asi que no
    # llevamos tripodes", que es justo al reves.
    s = nueva(prs)
    titulo(s, "Lo que queremos cerrar hoy",
           "Cuatro puntos abiertos, y lo que ya quedo resuelto por correo")
    vinetas(s, Inches(0.62), Inches(2.0), Inches(6.0), [
        ("1. La altura de los tripodes.", " Necesitamos 4.7 m como minimo "
         "y 5.6 m idealmente. Si no suben tanto, hacen falta 6 luminarias "
         "en vez de 5."),
        ("2. El molton.", " Necesitamos cubrir el piso de madera, unos "
         "20 x 3 m. Lo tiene el estudio o lo llevamos nosotros?"),
        ("3. El kit de reflectores de las STORM.", " Las STORM traen solo "
         "el de 45 grados en la caja. Tienen tambien los de 15 y 30?"),
        ("4. Tarifas y horas.", " Cuanto cuesta el estudio y cuanto el "
         "servicio del JP, para armar el requerimiento con el area "
         "administrativa."),
    ], tam=15, salto=Pt(11))
    vinetas(s, Inches(7.1), Inches(2.0), Inches(5.8), [
        ("Las luminarias, desde su correo del 23.", " 4 STORM 1200x y 1 LS "
         "1200d Pro. Con las fichas verificamos lo que faltaba: ninguna de "
         "las dos parpadea a nuestros tiempos de exposicion, y la energia "
         "alcanza de sobra, son 7.6 kW."),
        # Referenciada por titulo y no por posicion. Decia "la lamina
        # anterior" y la anterior es la del piso: el mazo creció por el
        # medio y la referencia se quedo apuntando a otra cosa.
        ("El montaje, desde su correo del 1.", " Van sobre tripodes, no "
         "colgadas de la parrilla. La simulacion ya esta rehecha para eso: "
         "la portada y la lamina Que altura necesitan los tripodes."),
        ("El pago.", " Por la plataforma Argos, con los chartfields que nos "
         "pase. El servicio de los JP va aparte."),
        ("La fecha.", " Viernes 11 de diciembre, tres o cuatro horas."),
        # El pedido al tecnico tiene que decir lo mismo que la lamina
        # Las luminarias apuntan de costado, que es la que lo argumenta.
        ("Lo unico que pedimos al tecnico ese dia.", " Las cuatro STORM en "
         "modo High-Speed y a 5600 K, para igualar a la LS, que es de "
         "temperatura fija. Sin difusores ni softbox, las cinco del mismo "
         "lado del cable y apuntandolo de costado, unos 20 grados."),
    ], tam=13, salto=Pt(9))

    # ------------------------------------------------------ 16. el cierre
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

    # El anexo que habia aqui mostraba fig_altura_tripode.png para
    # contestar por que los cinco picos no son iguales. Esa figura es
    # ahora la lamina 11, asi que el anexo repetia la imagen entera.

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    prs.save(SALIDA)
    return SALIDA


CARPETA = os.path.join(ROOT, "Documentation", "reunion_tv2_4dic")


def carpeta_de_reunion(destino=CARPETA):
    """Una carpeta con todo lo que hace falta llevar a la reunion.

    El PDF no se genera aqui: lo exporta PowerPoint por COM y vive en la
    carpeta desde antes. Esto copia la presentacion y **las imagenes que
    de verdad se proyectan**, numeradas por lamina, para poder abrir una
    sola si el proyector falla o si alguien la pide por correo.

    Las imagenes van a ``FIGURES/`` y se borra lo que haya antes, porque
    renumerar las laminas deja copias viejas con el nombre que ya no
    corresponde. Jose movio las imagenes a esa subcarpeta a mano el 2 de
    diciembre; esto respeta esa organizacion en vez de volver a llenarle
    la raiz.
    """
    import shutil

    # Se vacia el contenido en vez de borrar la carpeta: en Windows, con
    # el Explorador abierto ahi, os.rmdir de la carpeta misma falla con
    # acceso denegado aunque sus archivos si se dejen borrar.
    figuras = os.path.join(destino, "FIGURES")
    os.makedirs(figuras, exist_ok=True)
    for viejo in os.listdir(figuras):
        ruta = os.path.join(figuras, viejo)
        if os.path.isfile(ruta):
            os.remove(ruta)
    copiados = [("presentacion_luis_tv2.pptx", SALIDA)]
    shutil.copy2(SALIDA, os.path.join(destino, copiados[0][0]))
    for lam, ruta in USADAS:
        nombre = f"lamina{lam:02d}_{os.path.basename(ruta)}"
        shutil.copy2(ruta, os.path.join(figuras, nombre))
        copiados.append((f"FIGURES/{nombre}", ruta))

    indice = [
        "# Reunion con el TV2, viernes 4 de diciembre de 2026",
        "",
        "Copias para llevar. **Nada de esto se edita aqui**: todo se",
        "regenera con `python tools/armar_presentacion_luis.py --carpeta`,",
        "la figura de la altura con `python tools/fig_altura_tripode.py` y",
        "la comparacion de trazadores con `python",
        "tools/figure_compare_tracers.py data/results/"
        "comparacion_trazadores_3escenas.png --disposicion columnas`. Si",
        "hay que cambiar algo, se cambia en el generador y se vuelve a",
        "correr.",
        "",
        "`FIGURES/` se borra y se reescribe entera en cada corrida.",
        "",
        "| archivo | de donde sale |",
        "| --- | --- |",
        "| `presentacion_luis_tv2.pdf` | exportado de la presentacion con "
        "PowerPoint |",
    ]
    for nombre, ruta in copiados:
        rel = os.path.relpath(ruta, ROOT).replace("\\", "/")
        indice.append(f"| `{nombre}` | `{rel}` |")
    indice.append("")
    with open(os.path.join(destino, "INDICE.md"), "w",
              encoding="utf-8") as fh:
        fh.write(os.linesep.join(indice))
    return destino, len(copiados)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--carpeta", action="store_true",
                    help="ademas, copiar todo a Documentation/reunion_tv2_4dic")
    args = ap.parse_args()

    ruta = construir()
    print(f"escrito {ruta}  ({os.path.getsize(ruta) / 1e6:.1f} MB)")
    for lam, img in USADAS:
        print(f"  lamina {lam:2d}  {os.path.relpath(img, ROOT)}")
    if args.carpeta:
        destino, n = carpeta_de_reunion()
        print(f"copiados {n} archivos a {os.path.relpath(destino, ROOT)}")
