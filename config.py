"""
config.py — Configuración general de GEOMETRIX.

Aquí viven las constantes de ventana, física, colores, controles y textos
compartidos. Ningún otro módulo debe "hardcodear" estos valores.

CONVENCIÓN DE COORDENADAS (importante, ver README):
  * Todo el mundo del juego (física, colisiones, niveles) usa coordenadas
    CARTESIANAS: el eje X crece hacia la derecha y el eje Y crece hacia ARRIBA,
    igual que en el plano cartesiano de la asignatura.
  * Pygame dibuja con el eje Y hacia ABAJO. La conversión se hace únicamente
    en el momento de dibujar, con geometria.cartesiano_a_pantalla().
  * 1 unidad matemática = TILE píxeles de mundo (40 px).
"""

# --------------------------------------------------------------------------
# Ventana y tiempo
# --------------------------------------------------------------------------
TITULO = "GEOMETRIX"
ANCHO = 1280
ALTO = 720
FPS = 60
DT_MAX = 1.0 / 30.0        # nunca simulamos más de 1/30 s por cuadro
PASO_FISICA = 1.0 / 120.0  # subpaso máximo de la física (evita atravesar objetos)

# --------------------------------------------------------------------------
# Escala del mundo
# --------------------------------------------------------------------------
TILE = 40                  # píxeles de mundo por unidad matemática
SUPERFICIE = 2             # altura (en unidades) de la superficie del suelo estándar

# --------------------------------------------------------------------------
# Física del personaje (px y segundos; el eje Y positivo es HACIA ARRIBA)
# --------------------------------------------------------------------------
GRAVEDAD = 2300.0
GRAVEDAD_EN_SUELO = 600.0       # gravedad reducida mientras se está en contacto con suelo
VEL_MAX = 280.0
ACEL_SUELO = 3000.0
ACEL_AIRE = 1900.0
FRENADO_SUELO = 3400.0
FRENADO_AIRE = 650.0
VEL_SALTO = 780.0
VEL_CAIDA_MAX = 1150.0
CORTE_SALTO = 0.5               # factor al soltar el salto antes de tiempo
TIEMPO_COYOTE = 0.09            # margen para saltar justo tras salir de una plataforma
BUFFER_SALTO = 0.12             # margen para "adelantar" la pulsación de salto
ABISMO_Y = -160.0               # por debajo de esta altura el personaje cae al vacío

# Geometría base del personaje (coordenadas cartesianas locales, centrado en (0, 0)).
# Es un rectángulo 36x52 con la esquina superior derecha recortada: así es
# ASIMÉTRICO y las reflexiones / rotaciones cambian de verdad su geometría.
PERSONAJE_VERTICES = [(-18, -26), (18, -26), (18, 10), (4, 26), (-18, 26)]

# Límites de tamaño para evitar situaciones imposibles
DIM_MIN_PERSONAJE = 14.0
DIM_MAX_PERSONAJE = 130.0
DIM_MAX_FIGURA = 640.0
DESENTERRAR_MAX = 30.0          # empuje máximo permitido al aplicar una transformación

# --------------------------------------------------------------------------
# Transformaciones (pasos configurables)
# --------------------------------------------------------------------------
PASOS_ANGULO = [15, 30, 45, 90]
FACTOR_ESCALA = 1.25
PASO_CIZALLA = 0.25
VECTOR_MAX = 9                   # |componente| máxima del vector de traslación (unidades)
COLA_MAX = 4                     # máximo de pasos en una composición

# --------------------------------------------------------------------------
# Paleta (tecnológica / geométrica)
# --------------------------------------------------------------------------
C_FONDO_ARRIBA = (9, 12, 32)
C_FONDO_ABAJO = (20, 14, 52)
C_CIAN = (0, 229, 255)
C_MAGENTA = (255, 61, 203)
C_AMARILLO = (255, 212, 0)
C_VERDE = (57, 255, 136)
C_ROJO = (255, 71, 87)
C_NARANJA = (255, 140, 40)
C_VIOLETA = (140, 108, 255)
C_BLANCO = (238, 242, 255)
C_GRIS = (130, 140, 175)
C_GRIS_OSC = (52, 60, 98)
C_PANEL = (14, 18, 44)
C_PLATAFORMA = (28, 38, 84)
C_PLATAFORMA_BORDE = (70, 110, 210)

# --------------------------------------------------------------------------
# Controles (se usan en la pantalla de ayuda y en el README)
# --------------------------------------------------------------------------
CONTROLES = [
    ("Movimiento", "A / D  o  ← / →"),
    ("Saltar", "ESPACIO / W / ↑"),
    ("Traslación (aplicar vector)", "T"),
    ("Editar vector de traslación", "J / L (x)   K / I (y)"),
    ("Rotación −/+ (según ángulo)", "Q / E"),
    ("Cambiar paso del ángulo", "Z   (15°, 30°, 45°, 90°)"),
    ("Reflexión eje Y / eje X", "F / G   (Shift: ejes propios)"),
    ("Escalamiento uniforme", "+ / −"),
    ("Escalamiento no uniforme x / y", "1 2 / 3 4"),
    ("Cizallamiento horizontal / vertical", "H / V   (Shift: sentido inverso)"),
    ("Deshacer transformación", "U"),
    ("Cambiar objetivo (personaje/figura)", "TAB"),
    ("Modo composición (si el nivel lo permite)", "C"),
    ("Ejecutar / borrar último paso de la cola", "ENTER / RETROCESO"),
    ("Reiniciar nivel", "R"),
    ("Ayuda del nivel", "F1"),
    ("Pausa", "ESC  o  P"),
    ("Pantalla completa / ventana (redimensionable)", "F11  o  ALT+ENTER"),
]
