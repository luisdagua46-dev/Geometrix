"""
niveles.py — Definición de los 8 niveles de GEOMETRIX.

Cada nivel es un diccionario con:
  nombre, concepto, objetivo, instrucciones, condicion_victoria, explicacion,
  permitidas (transformaciones habilitadas), mapa (ASCII), y extras
  (bloques, poligonos, moviles, figuras, ejes, pivote) más una "solucion":
  lista de pasos que un bot ejecuta en las pruebas automáticas para DEMOSTRAR
  que el nivel puede completarse (ver tests/bot.py).

Las coordenadas de los extras están en UNIDADES matemáticas (1 u = 40 px) con
el eje Y hacia ARRIBA y el origen en la esquina inferior izquierda del mapa.
"""
import math

from config import C_AMARILLO, C_MAGENTA, C_VERDE, C_NARANJA, C_VIOLETA, SUPERFICIE

SUP = SUPERFICIE            # altura de la superficie del suelo (unidades)
TODAS = ["traslacion", "rotacion", "reflexion", "escalamiento", "cizallamiento"]


class Constructor:
    """Ayudante para construir mapas ASCII con coordenadas cartesianas (Y arriba)."""

    def __init__(self, ancho, alto=16):
        self.ancho, self.alto = ancho, alto
        self.g = [["."] * ancho for _ in range(alto)]
        self.extra = {"bloques": [], "poligonos": [], "moviles": [], "figuras": []}

    def poner(self, ch, x, y):
        self.g[self.alto - 1 - y][x] = ch

    def rect(self, x0, y0, x1, y1, ch="#"):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                self.poner(ch, x, y)

    def suelo(self, x0, x1):
        self.rect(x0, 0, x1, SUP - 1)

    def mapa(self):
        return ["".join(f) for f in self.g]


def _base(c, **datos):
    d = dict(datos)
    d["mapa"] = c.mapa()
    for k, v in c.extra.items():
        if v:
            d[k] = v
    return d


# ==========================================================================
# NIVEL 1 — Movimiento y vectores
# ==========================================================================
def nivel_1():
    c = Constructor(62)
    c.suelo(0, 11)
    c.suelo(15, 24)
    c.rect(20, 2, 22, 2)                 # escalón 1 (superficie y=3)
    c.rect(23, 2, 24, 3)                 # escalón 2 (superficie y=4)
    c.suelo(25, 34)
    c.poner("^", 28, 2)
    c.poner("^", 29, 2)
    c.poner("C", 32, 2)
    c.suelo(45, 61)
    c.poner("S", 2, 2)
    c.poner("G", 58, 2)
    for x, y in [(6, 3), (13, 5), (21, 4), (27, 6), (40, 4), (52, 3)]:
        c.poner("o", x, y)
    c.extra["moviles"].append(dict(cx=37, cy=1.75, w=3, h=0.5, dx=6, dy=0, vel=2.0, pausa=0.8))
    sol = [
        ("caminar", 11.5), ("saltar", 16.5, True),
        ("caminar", 19.2), ("saltar", 21.0, True),
        ("caminar", 22.5), ("saltar", 23.6, True),
        ("caminar", 26.5), ("saltar", 31.0, True),
        ("caminar", 34.4), ("esperar_movil", 0, 37.0, 0.3), ("saltar", 36.8),
        ("esperar_movil", 0, 43.0, 0.2), ("saltar", 46.0),
        ("caminar", 58.5),
    ]
    return _base(
        c, id=1, nombre="Movimiento y vectores", concepto="Vectores de posición y velocidad",
        objetivo="Llegar al portal META cruzando abismos, escalones, espinas y una plataforma móvil.",
        instrucciones=[
            "Muévete con A / D (o ← / →) y salta con ESPACIO (mantén pulsado para saltar más alto).",
            "Observa en el HUD tu posición P = (x, y) y tu vector velocidad v = (vx, vy).",
            "Recoge los fragmentos dorados y activa el punto de control (bandera).",
        ],
        condicion_victoria="Tocar el portal META antes de quedarte sin vidas.",
        explicacion=[
            "Tu posición es un vector P = (x, y), medido en unidades de 40 px desde el origen del nivel (esquina inferior izquierda).",
            "Tu velocidad es otro vector v = (vx, vy). Al caminar |vx| = 7 u/s; al saltar vy > 0, porque el eje Y crece hacia ARRIBA.",
            "En cada instante la nueva posición es P' = P + v·Δt: una suma de vectores.",
            "La gravedad es un vector constante g = (0, −57,5) u/s² que modifica vy continuamente: v' = v + g·Δt.",
        ],
        permitidas=[], solucion=sol,
    )


# ==========================================================================
# NIVEL 2 — Traslación
# ==========================================================================
def nivel_2():
    c = Constructor(54)
    c.suelo(0, 11)
    c.suelo(19, 53)
    c.rect(26, 2, 26, 8)                 # muro alto (1 de grosor)
    c.rect(35, 2, 40, 7)                 # meseta elevada (superficie y=8)
    c.poner("S", 2, 2)
    c.poner("C", 22, 2)
    c.poner("G", 47, 2)
    for x, y in [(15, 6), (24, 4), (37, 9), (44, 3)]:
        c.poner("o", x, y)
    sol = [
        ("caminar", 11.4), ("vector", 8, 0), ("trasladar",),
        ("caminar", 25.45), ("vector", 3, 0), ("trasladar",),
        ("caminar", 33.5), ("vector", 2, 6), ("trasladar",),
        ("caminar", 41.6), ("caminar", 47.5),
    ]
    return _base(
        c, id=2, nombre="Traslación", concepto="Traslación T(a, b)",
        objetivo="Cruzar un abismo de 7 unidades, un muro de 7 de altura y llegar a una meseta usando vectores de traslación.",
        instrucciones=[
            "J / L cambian la componente x del vector de traslación; K / I cambian la componente y.",
            "Pulsa T para trasladar al personaje: el fantasma muestra el destino (verde = válido, rojo = bloqueado).",
            "El destino debe estar libre: la traslación nunca te deja dentro de un sólido.",
        ],
        condicion_victoria="Tocar el portal META.",
        explicacion=[
            "Trasladar un punto P = (x, y) mediante el vector v = (a, b) da P' = P + v = (x + a, y + b).",
            "En coordenadas homogéneas se usa la matriz T(a,b) = [[1,0,a],[0,1,b],[0,0,1]] y P' = T · (x, y, 1)ᵀ.",
            "Una traslación conserva distancias, ángulos y orientación: sólo cambia la posición.",
            "Con w = 1 un punto se traslada; con w = 0 (vector libre) no: por eso los puntos llevan un 1 al final.",
        ],
        permitidas=["traslacion"], vector_inicial=(3, 0), solucion=sol,
    )


# ==========================================================================
# NIVEL 3 — Rotación
# ==========================================================================
def nivel_3():
    c = Constructor(54)
    c.suelo(0, 26)
    c.suelo(35, 53)
    c.rect(12, 3, 19, 6)                 # techo: túnel de altura 1 u = 40 px
    c.poner("S", 2, 2)
    c.poner("o", 15, 2)
    c.poner("C", 22, 2)
    c.poner("o", 24, 5)
    c.poner("G", 48, 2)
    # Tablón de 7,96 x 0,5 u en posición VERTICAL en medio del abismo (x: 27..35)
    c.extra["figuras"].append(dict(id=1, nombre="Tablón", centro=(31.0, 1.75), color=C_MAGENTA,
                                   vertices=[(-0.25, -3.98), (0.25, -3.98), (0.25, 3.98), (-0.25, 3.98)]))
    sol = [
        ("angulo", 90),
        ("caminar", 10.5), ("rotar", +1), ("caminar", 22.0), ("rotar", -1),
        ("caminar", 25.5), ("objetivo", 1), ("rotar", +1), ("objetivo", 0),
        ("caminar", 36.5), ("caminar", 48.5),
    ]
    return _base(
        c, id=3, nombre="Rotación", concepto="Rotación R(θ) y rotación alrededor de un punto",
        objetivo="Atravesar un túnel bajo girando al personaje y construir un puente girando un tablón.",
        instrucciones=[
            "Q / E giran −θ / +θ el objeto seleccionado; Z cambia el paso del ángulo (15°, 30°, 45°, 90°).",
            "TAB alterna entre el personaje y las figuras del nivel (la seleccionada se resalta).",
            "Un giro nunca te deja dentro de un sólido: si no hay espacio, la acción se rechaza.",
        ],
        condicion_victoria="Tocar el portal META.",
        explicacion=[
            "R(θ) = [[cosθ, −sinθ, 0], [sinθ, cosθ, 0], [0, 0, 1]]; con θ > 0 el giro es antihorario (eje Y hacia arriba).",
            "Para girar alrededor de un punto C ≠ origen: M = T(C) · R(θ) · T(−C). El centro C queda fijo.",
            "La rotación conserva distancias y ángulos (det R = 1), pero cambia las dimensiones del cuadro que contiene a la figura.",
            "Un rectángulo de 36×52 px rotado 90° mide 52×36 px: ya cabe en un túnel de 40 px de alto. Un tablón vertical de 8 u gira 90° y se vuelve un puente.",
        ],
        permitidas=["rotacion"], paso_angulo=90, solucion=sol,
    )


# ==========================================================================
# NIVEL 4 — Reflexión
# ==========================================================================
def nivel_4():
    c = Constructor(64)
    c.suelo(0, 63)
    c.rect(17, 2, 17, 11)                # muro espejo (x: 17..18)
    c.rect(34, 2, 41, 5)                 # saliente (superficie y=6)
    c.rect(50, 6, 58, 6)                 # losa flotante (superficie y=7)
    c.poner("S", 2, 2)
    c.poner("C", 12, 2)
    c.poner("o", 6, 3)
    c.poner("o", 25, 3)
    c.poner("o", 37, 7)
    c.poner("G", 56, 7)
    # Rampa triangular 4x4 que sube hacia la IZQUIERDA (ángulo recto abajo-izquierda): hay que reflejarla
    c.extra["figuras"].append(dict(id=1, nombre="Rampa", centro=(32.0, 4.0), color=C_VERDE,
                                   vertices=[(-2, -2), (2, -2), (-2, 2)]))
    sol = [
        ("caminar", 15.5), ("reflejar", "y", False),
        ("caminar", 28.5), ("objetivo", 1), ("reflejar", "y", True), ("objetivo", 0),
        ("caminar", 33.0), ("saltar", 36.0, True), ("caminar", 41.2), ("caminar", 44.0),
        ("caminar", 54.5), ("reflejar", "x", False), ("caer",), ("caminar", 56.5),
    ]
    return _base(
        c, id=4, nombre="Reflexión", concepto="Reflexión respecto a los ejes X e Y",
        objetivo="Cruzar un muro mediante un eje de simetría, reflejar una rampa y subir a una losa con otro eje.",
        instrucciones=[
            "F refleja respecto al eje Y (vertical); G respecto al eje X (horizontal). Con SHIFT usas los ejes propios del objeto.",
            "Las rectas punteadas del escenario son ejes de simetría: reflejarte respecto a ellas te lleva a su lado opuesto.",
            "Las figuras (TAB) siempre se reflejan respecto a sus propios ejes. La reflexión invierte la forma real del objeto.",
        ],
        condicion_victoria="Tocar el portal META (está sobre la losa alta).",
        explicacion=[
            "Fx = [[1,0,0],[0,−1,0],[0,0,1]]: (x, y) → (x, −y).   Fy = [[−1,0,0],[0,1,0],[0,0,1]]: (x, y) → (−x, y).",
            "Reflejar respecto a la recta vertical x = k: M = T(k,0) · Fy · T(−k,0), de modo que x' = 2k − x. La recta es el eje de simetría.",
            "El determinante de una reflexión es −1: invierte la orientación (la esquina recortada del personaje cambia de lado).",
            "Reflejar dos veces seguidas devuelve la figura original: F · F = I.",
        ],
        permitidas=["reflexion"], ejes=dict(vertical=17.5, horizontal=5.65), solucion=sol,
    )


# ==========================================================================
# NIVEL 5 — Escalamiento
# ==========================================================================
def nivel_5():
    c = Constructor(46)
    c.suelo(0, 45)
    c.poner("S", 2, 2)
    c.poner("C", 26, 2)
    c.poner("o", 16, 2)
    c.poner("o", 32, 4)
    c.poner("G", 38, 8)                  # portal flotante: sólo se alcanza creciendo
    c.extra["bloques"].append((12, SUP + 0.75, 22, 7))      # techo: rendija de 30 px de alto
    sol = [
        ("caminar", 10.5), ("escalar", 1.0, 0.8), ("escalar", 1.0, 0.8), ("escalar", 1.0, 0.8),
        ("caminar", 24.0),
        ("escalar", 1.0, 1.25), ("escalar", 1.0, 1.25), ("escalar", 1.0, 1.25),
        ("caminar", 38.5),
        ("escalar", 1.25, 1.25), ("escalar", 1.25, 1.25), ("escalar", 1.25, 1.25), ("escalar", 1.25, 1.25),
        ("saltar_arriba",),
    ]
    return _base(
        c, id=5, nombre="Escalamiento", concepto="Escalamiento uniforme y no uniforme S(sx, sy)",
        objetivo="Reducirte para pasar por una rendija y crecer para alcanzar un portal flotante.",
        instrucciones=[
            "+ / − escalan de forma uniforme (×1,25 / ÷1,25). Las teclas 1 / 2 cambian sólo sx y 3 / 4 sólo sy (no uniforme).",
            "El tamaño tiene límites: no puedes volverte demasiado pequeño ni tan grande que atravieses el suelo.",
            "Al crecer, tu colisión crece igual que tu dibujo; la rendija sólo admite una altura menor a 30 px.",
        ],
        condicion_victoria="Tocar el portal META flotante (requiere ser grande y saltar).",
        explicacion=[
            "S(sx, sy) = [[sx,0,0],[0,sy,0],[0,0,1]]. Si sx = sy el escalamiento es uniforme y conserva la forma; si no, deforma.",
            "Escalar respecto al centro C: M = T(C) · S(sx,sy) · T(−C), así el objeto crece o decrece sin desplazar su centro.",
            "El área se multiplica por |det S| = |sx·sy|. Si sx < 0 o sy < 0 el escalamiento incluye una reflexión.",
            "Con sy = 0,8³ ≈ 0,51 el alto pasa de 52 px a ≈ 26,6 px y cabe en la rendija; con s = 1,25⁴ ≈ 2,44 el personaje alcanza el portal.",
        ],
        permitidas=["escalamiento"], solucion=sol,
    )


# ==========================================================================
# NIVEL 6 — Cizallamiento
# ==========================================================================
def nivel_6():
    c = Constructor(62)
    c.suelo(0, 52)
    # (A) Rampa por cizallamiento: tablón de 14 x 0.5 u flotando a 4 u de altura. Con ky = 0.5 su extremo izquierdo
    #     baja hasta el suelo y el derecho sube hasta el saliente (y = 9.5).
    c.extra["figuras"].append(dict(id=1, nombre="Tablón", centro=(12.0, 5.75), color=C_NARANJA,
                                   vertices=[(-7, -0.25), (7, -0.25), (7, 0.25), (-7, 0.25)]))
    c.extra["bloques"].append((19, SUP, 27, 9.5))
    c.poner("S", 2, 2)
    c.poner("o", 12, 8)
    c.poner("^", 31, 2)
    c.poner("^", 32, 2)
    c.poner("C", 34, 2)
    # (B) Canal diagonal de 45° y 0,8 u de ancho perpendicular: sólo cabe un personaje cizallado con kx = 1
    a = 38.0
    dv = 0.8 * math.sqrt(2)
    c.extra["poligonos"].append([(a, SUP), (a + 6, SUP + 6), (a + 6, SUP)])                      # suelo inclinado
    c.extra["poligonos"].append([(a + 3, SUP + 3 + dv), (a + 6, SUP + 6 + dv), (a + 6, 14), (a + 3, 14)])  # techo
    c.rect(44, 2, 53, 7)                                                                         # meseta (superficie y=8)
    c.poner("G", 50, 8)
    c.poner("o", 47, 9)
    sol = [
        ("caminar", 4.0), ("objetivo", 1), ("cizallar", 0.0, 0.25), ("cizallar", 0.0, 0.25), ("objetivo", 0),
        ("saltar", 6.0, True), ("caminar", 18.8), ("caminar", 23.0),
        ("caminar", 29.0), ("saltar", 33.5, True), ("caminar", 36.0),
        ("cizallar", 0.25, 0.0), ("cizallar", 0.25, 0.0), ("cizallar", 0.25, 0.0), ("cizallar", 0.25, 0.0),
        ("caminar", 50.5),
    ]
    return _base(
        c, id=6, nombre="Cizallamiento", concepto="Cizallamiento (deformación) H(kx, ky)",
        objetivo="Convertir un tablón en rampa con un cizallamiento vertical y deformarte para pasar por un canal diagonal.",
        instrucciones=[
            "H aplica cizallamiento horizontal (kx = +0,25; con SHIFT −0,25). V aplica cizallamiento vertical (ky).",
            "El cizallamiento mantiene las bases y desliza las capas: un rectángulo se vuelve paralelogramo.",
            "TAB elige entre el personaje y el tablón; U deshace la última deformación (matriz inversa).",
        ],
        condicion_victoria="Tocar el portal META en la meseta alta.",
        explicacion=[
            "H = [[1, kx, 0], [ky, 1, 0], [0, 0, 1]]:  x' = x + kx·y   e   y' = ky·x + y.",
            "Con ky = 0,5 un tablón horizontal de 14 u se inclina: su extremo derecho sube 3,5 u y el izquierdo baja 3,5 u → ¡una rampa!",
            "det H = 1 − kx·ky. Con un solo parámetro det = 1: el área se conserva aunque la forma cambie.",
            "Con kx = 1 los lados verticales del personaje se inclinan 45°, paralelos al canal diagonal: su ancho perpendicular baja de ≈ 62 px a ≈ 25 px.",
        ],
        permitidas=["cizallamiento"], solucion=sol,
    )


# ==========================================================================
# NIVEL 7 — Composición de transformaciones
# ==========================================================================
def nivel_7():
    c = Constructor(36)
    c.suelo(0, 35)
    c.rect(12, 5, 33, 5)                 # losa elevada (superficie y=6)
    for x in (9, 10, 11):                # trampa del orden incorrecto
        c.poner("^", x, 2)
    c.poner("S", 14, 2)
    c.poner("G", 30, 6)
    c.poner("o", 20, 7)
    c.poner("o", 26, 7)
    sol = [
        ("angulo", 90), ("vector", 4, 0),
        ("rotar", +1), ("trasladar",), ("ejecutar",),
        ("caminar", 30.5),
    ]
    return _base(
        c, id=7, nombre="Composición de transformaciones", concepto="Composición M = Mₙ·…·M₂·M₁ y no conmutatividad",
        objetivo="Llegar a la losa elevada eligiendo el ORDEN correcto de dos transformaciones respecto al pivote O.",
        instrucciones=[
            "En este nivel todo se hace en modo composición: cada tecla AÑADE un paso a la cola (máx. 4).",
            "R(θ) gira alrededor del pivote fijo O (punto amarillo). T traslada con el vector (J/L/K/I). Z cambia el ángulo.",
            "ENTER ejecuta la cola; RETROCESO borra el último paso. El fantasma y el panel muestran el resultado de ambos órdenes.",
        ],
        condicion_victoria="Tocar el portal META sobre la losa elevada.",
        explicacion=[
            "Con vectores columna, M = M₂ · M₁ significa «primero M₁, después M₂». En general A · B ≠ B · A.",
            "Con P = (1, 0): T(2,0)·R(90°)·P = (2, 1)  pero  R(90°)·T(2,0)·P = (0, 3). El orden cambia la posición final.",
            "Aquí, respecto a O, «girar 90° y luego trasladar (4,0)» te sube a la losa; «trasladar y luego girar» te lleva sobre las espinas.",
            "Rotación y traslación no conmutan porque la rotación es respecto a un punto FIJO (O): al trasladar primero, el radio de giro cambia.",
        ],
        permitidas=["traslacion", "rotacion", "reflexion", "escalamiento", "cizallamiento"],
        composicion="forzada", pivote=(10.5, SUP + 0.65), vector_inicial=(4, 0), paso_angulo=90, solucion=sol,
    )


# ==========================================================================
# NIVEL 8 — Desafío geométrico final
# ==========================================================================
def nivel_8():
    c = Constructor(96)
    c.suelo(0, 25)                       # Sección 1: túnel bajo (rotación)
    c.rect(10, 3, 19, 8)
    c.poner("S", 2, 2)
    c.poner("o", 14, 2)
    c.poner("C", 22, 2)
    c.suelo(34, 53)                      # Sección 2: abismo de 8 u (traslación)  / Sección 3: muro espejo (reflexión)
    c.rect(45, 2, 45, 11)
    c.poner("C", 37, 2)
    c.suelo(54, 66)                      # Sección 4: rendija (escalamiento no uniforme)
    c.extra["bloques"].append((55, SUP + 0.75, 64, 8))
    c.poner("o", 60, 2)
    c.poner("C", 50, 2)
    c.suelo(67, 95)                      # Sección 5: composición
    c.rect(73, 5, 93, 5)
    for x in (69, 70):
        c.poner("^", x, 2)
    c.poner("C", 66, 2)
    c.poner("G", 90, 6)
    c.poner("o", 80, 7)
    sol = [
        # 1) túnel: rotación
        ("angulo", 90), ("caminar", 8.5), ("rotar", +1), ("caminar", 21.0), ("rotar", -1),
        # 2) abismo de 8 u: traslación
        ("caminar", 25.5), ("vector", 9, 0), ("trasladar",),
        # 3) muro espejo: reflexión respecto a x = 45.5
        ("caminar", 43.5), ("reflejar", "y", False),
        # 4) rendija: escalamiento no uniforme (sy)
        ("caminar", 54.5), ("escalar", 1.0, 0.8), ("escalar", 1.0, 0.8), ("escalar", 1.0, 0.8),
        ("caminar", 65.0), ("escalar", 1.0, 1.25), ("escalar", 1.0, 1.25), ("escalar", 1.0, 1.25),
        # 5) composición: girar 90° respecto a O y trasladar (4,0)
        ("caminar", 67.6), ("saltar", 72.0), ("caminar", 74.5), ("comp", True), ("vector", 4, 0), ("rotar", +1), ("trasladar",), ("ejecutar",),
        ("caminar", 90.5),
    ]
    return _base(
        c, id=8, nombre="Desafío geométrico", concepto="Integración de todas las transformaciones",
        objetivo="Superar cinco pruebas seguidas que exigen rotar, trasladar, reflejar, escalar y componer transformaciones.",
        instrucciones=[
            "Todas las transformaciones están disponibles. Pulsa C para pasar al modo composición (pivote fijo O) y volver al modo directo.",
            "Las rutas: túnel (rotar), abismo (trasladar), muro espejo (reflejar), rendija (escalar) y losa alta (componer).",
            "Si te quedas atascado, U deshace transformaciones y R reinicia el nivel. Usa los puntos de control.",
        ],
        condicion_victoria="Tocar el portal META al final del recorrido.",
        explicacion=[
            "Cada obstáculo corresponde a una matriz distinta: R(θ), T(a,b), Fy, S(sx,sy) y la composición T · R.",
            "Todas son transformaciones afines: llevan rectas en rectas y conservan el paralelismo; sólo R y T conservan además las distancias (isometrías).",
            "Las matrices se combinan multiplicándolas: M = Mₙ · … · M₁. Aplicar la inversa M⁻¹ deshace la transformación (tecla U).",
            "Fíjate en el panel: muestra la matriz de cada operación, las coordenadas inicial y final, y la matriz de forma acumulada del objeto.",
        ],
        permitidas=list(TODAS), composicion="libre", pivote=(70.5, SUP + 0.65),
        ejes=dict(vertical=45.5), vector_inicial=(3, 0), paso_angulo=90, solucion=sol,
    )


FABRICAS = [nivel_1, nivel_2, nivel_3, nivel_4, nivel_5, nivel_6, nivel_7, nivel_8]
NUM_NIVELES = len(FABRICAS)


def obtener_nivel(numero):
    """numero: 1..NUM_NIVELES. Devuelve una definición NUEVA (diccionario independiente)."""
    return FABRICAS[numero - 1]()
