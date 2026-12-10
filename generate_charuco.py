"""Dibuja charuco_board_5x7.png.

PARA IMPRIMIR NO USES ESTE: usa ``tools/tablero_charuco_pdf.py``. Lo que
sale de aqui son 2480 x 3508 px pensados para 300 DPI, que dan un cuadro de
38.608 mm y un tablero de 193 x 270 mm. En A4 eso deja 8.5 mm de margen,
menos de lo que alcanza casi ninguna impresora, asi que el driver encoge la
hoja y el cuadro impreso ya no mide lo que dice el archivo. Aqui paso: el
calibrador leyo 37.0 sobre 38.608 nominales, el 95.8 %. El PNG sigue
sirviendo para mirarlo en pantalla y para la documentacion.
"""
import cv2
import numpy as np
from cv2 import aruco
import os

def create_charuco_board():
    # Configuración del tablero
    # Usamos DICT_6X6_250 porque es estándar y robusto
    aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_6X6_250)
    
    # Dimensiones físicas (Ajustar según necesidad)
    # X=5, Y=7 cuadrados cabe bien en una hoja A4
    SQUARES_X = 5
    SQUARES_Y = 7
    
    # Tamaño en píxeles para la imagen de alta resolución
    # ~300 DPI para A4
    IMG_WIDTH = 2480 
    IMG_HEIGHT = 3508
    
    # Crear el tablero
    # squareLength=1, markerLength=0.8 (proporción, no importa la unidad absoluta aquí)
    board = aruco.CharucoBoard((SQUARES_X, SQUARES_Y), 1.0, 0.8, aruco_dict)
    
    # Dibujar la imagen
    img = board.generateImage((IMG_WIDTH, IMG_HEIGHT), marginSize=100, borderBits=1)
    
    # Guardar como imagen PNG de alta calidad
    output_filename = "charuco_board_5x7.png"
    cv2.imwrite(output_filename, img)
    print(f"✅ Imagen del tablero guardada como: {output_filename}")
    
    # Intentar convertir a PDF (Opcional, requiere librerías extra, mejor nos quedamos con PNG para imprimir)
    print("\n⚠️  Para IMPRIMIR usa tools/tablero_charuco_pdf.py, no este PNG.")
    print("   Este PNG mide 193 x 270 mm a 300 DPI y no entra en A4 sin que")
    print("   la impresora lo encoja. El PDF va a tamaño físico exacto y")
    print("   dice en la hoja cuánto tiene que medir el tablero impreso.")

if __name__ == "__main__":
    try:
        create_charuco_board()
    except AttributeError:
        print("❌ Error: No se encontró el módulo 'aruco'.")
        print("Asegúrate de tener instalado 'opencv-contrib-python':")
        print("pip install opencv-contrib-python")
