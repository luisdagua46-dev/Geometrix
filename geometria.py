"""
geometria.py — Núcleo matemático de GEOMETRIX.

Este módulo NO depende de Pygame: sólo usa la biblioteca estándar. Contiene
todas las operaciones de Geometría Vectorial y Analítica que utiliza el juego.

CONVENCIONES (se respetan en TODO el proyecto):
  * Los puntos y vectores se representan como vectores COLUMNA. En coordenadas
    homogéneas un punto (x, y) es el vector columna (x, y, 1)^T.
  * Una transformación se aplica multiplicando por la IZQUIERDA:  p' = M · p.
  * En una composición  M = M3 · M2 · M1  la primera operación en aplicarse es
    la de la DERECHA (M1). La función componer(M3, M2, M1) respeta ese orden.
  * Los ángulos positivos giran en sentido ANTIHORARIO en el plano cartesiano
    (eje Y hacia arriba).
  * Pygame tiene el eje Y hacia abajo; por eso hay funciones explícitas de
    conversión cartesiano <-> pantalla. Nunca se mezclan ambos sistemas.
"""
import math

EPS = 1e-9


# ==========================================================================
# 1. VECTORES
# ==========================================================================
def sumar(u, v):
    """u + v"""
    return (u[0] + v[0], u[1] + v[1])


def restar(u, v):
    """u - v"""
    return (u[0] - v[0], u[1] - v[1])


def multiplicar_escalar(k, v):
    """k·v"""
    return (k * v[0], k * v[1])


def producto_punto(u, v):
    """u · v = ux·vx + uy·vy"""
    return u[0] * v[0] + u[1] * v[1]


def producto_cruz_2d(u, v):
    """Componente z de u × v (área con signo del paralelogramo)."""
    return u[0] * v[1] - u[1] * v[0]


def norma(v):
    """||v||"""
    return math.hypot(v[0], v[1])


def normalizar(v):
    """Vector unitario en la dirección de v (o (0,0) si v es nulo)."""
    n = norma(v)
    if n < EPS:
        return (0.0, 0.0)
    return (v[0] / n, v[1] / n)


def perpendicular(v):
    """Vector perpendicular a v (rotación de +90°): (-vy, vx)."""
    return (-v[1], v[0])


def distancia(p, q):
    """Distancia euclidiana entre dos puntos."""
    return norma(restar(p, q))


def angulo_de(v):
    """Ángulo de v respecto al eje X positivo, en grados (-180, 180]."""
    return math.degrees(math.atan2(v[1], v[0]))


# ==========================================================================
# 2. MATRICES 3x3 EN COORDENADAS HOMOGÉNEAS
# ==========================================================================
def identidad():
    """Matriz identidad 3x3."""
    return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def multiplicar_matrices(A, B):
    """Producto matricial A·B (dimensiones compatibles cualesquiera)."""
    filas, cols, inter = len(A), len(B[0]), len(B)
    return tuple(
        tuple(sum(A[i][k] * B[k][j] for k in range(inter)) for j in range(cols))
        for i in range(filas)
    )


def componer(*matrices):
    """
    Composición  componer(A, B, C) = A · B · C.
    Con vectores columna la operación C se aplica PRIMERO y A al FINAL.
    """
    resultado = identidad()
    for M in matrices:
        resultado = multiplicar_matrices(resultado, M)
    return resultado


def a_homogeneas(p):
    """(x, y) -> vector columna (x, y, 1)^T (lista de filas de 1 elemento)."""
    return ((p[0],), (p[1],), (1.0,))


def de_homogeneas(v):
    """Vector columna (x, y, w)^T -> punto cartesiano (x/w, y/w)."""
    w = v[2][0]
    if abs(w) < EPS:
        raise ValueError("Punto en el infinito (w = 0)")
    return (v[0][0] / w, v[1][0] / w)


def aplicar_matriz(M, p):
    """p' = M · (x, y, 1)^T, devuelto como punto (x', y')."""
    return de_homogeneas(multiplicar_matrices(M, a_homogeneas(p)))


def transformar_puntos(M, puntos):
    """Aplica M a una lista de puntos."""
    return [aplicar_matriz(M, p) for p in puntos]


def parte_lineal(M):
    """Copia de M sin la componente de traslación (útil para 'formas')."""
    return ((M[0][0], M[0][1], 0.0), (M[1][0], M[1][1], 0.0), (0.0, 0.0, 1.0))


def determinante_lineal(M):
    """Determinante de la submatriz 2x2 (factor de área con signo)."""
    return M[0][0] * M[1][1] - M[0][1] * M[1][0]


def inversa(M):
    """Inversa de una transformación afín (última fila 0 0 1)."""
    det = determinante_lineal(M)
    if abs(det) < EPS:
        raise ValueError("La matriz no es invertible")
    a, b, c = M[0]
    d, e, f = M[1]
    ia, ib = e / det, -b / det
    ic, id_ = -d / det, a / det
    tx = -(ia * c + ib * f)
    ty = -(ic * c + id_ * f)
    return ((ia, ib, tx), (ic, id_, ty), (0.0, 0.0, 1.0))


def limpiar(M, eps=1e-10):
    """Redondea a 0 los valores numéricamente despreciables (para mostrar)."""
    return tuple(tuple(0.0 if abs(x) < eps else x for x in fila) for fila in M)


def matrices_casi_iguales(A, B, tol=1e-9):
    return all(abs(A[i][j] - B[i][j]) <= tol for i in range(3) for j in range(3))


# ==========================================================================
# 3. TRANSFORMACIONES FUNDAMENTALES
# ==========================================================================
def matriz_traslacion(a, b):
    """T(a,b) = [[1,0,a],[0,1,b],[0,0,1]]"""
    return ((1.0, 0.0, float(a)), (0.0, 1.0, float(b)), (0.0, 0.0, 1.0))


def matriz_rotacion(theta):
    """R(θ) = [[cosθ,-sinθ,0],[sinθ,cosθ,0],[0,0,1]]  (θ en radianes, antihorario)."""
    c, s = math.cos(theta), math.sin(theta)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def matriz_rotacion_grados(grados):
    return matriz_rotacion(math.radians(grados))


def matriz_escalamiento(sx, sy=None):
    """S(sx,sy) = [[sx,0,0],[0,sy,0],[0,0,1]]. Si sy es None el escalamiento es uniforme."""
    if sy is None:
        sy = sx
    return ((float(sx), 0.0, 0.0), (0.0, float(sy), 0.0), (0.0, 0.0, 1.0))


def matriz_reflexion_x():
    """Reflexión respecto al eje X: (x, y) -> (x, -y)."""
    return ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))


def matriz_reflexion_y():
    """Reflexión respecto al eje Y: (x, y) -> (-x, y)."""
    return ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def matriz_cizallamiento(kx, ky):
    """H = [[1,kx,0],[ky,1,0],[0,0,1]]:  x' = x + kx·y ;  y' = ky·x + y."""
    return ((1.0, float(kx), 0.0), (float(ky), 1.0, 0.0), (0.0, 0.0, 1.0))


# ==========================================================================
# 4. TRANSFORMACIONES ALREDEDOR DE UN PUNTO
# ==========================================================================
def alrededor_de(M, centro):
    """M_c = T(cx,cy) · M · T(-cx,-cy): aplica M tomando 'centro' como origen."""
    cx, cy = centro
    return componer(matriz_traslacion(cx, cy), M, matriz_traslacion(-cx, -cy))


def rotacion_alrededor(grados, centro):
    return alrededor_de(matriz_rotacion_grados(grados), centro)


def escalamiento_alrededor(sx, sy, centro):
    return alrededor_de(matriz_escalamiento(sx, sy), centro)


def cizallamiento_alrededor(kx, ky, centro):
    return alrededor_de(matriz_cizallamiento(kx, ky), centro)


def reflexion_vertical_en(x0):
    """Reflexión respecto a la recta vertical x = x0 (paralela al eje Y)."""
    return alrededor_de(matriz_reflexion_y(), (x0, 0.0))


def reflexion_horizontal_en(y0):
    """Reflexión respecto a la recta horizontal y = y0 (paralela al eje X)."""
    return alrededor_de(matriz_reflexion_x(), (0.0, y0))


# ==========================================================================
# 5. CONVERSIÓN ENTRE SISTEMAS DE COORDENADAS
# ==========================================================================
def cartesiano_a_pantalla(p, origen_pantalla, escala=1.0):
    """
    Punto cartesiano (Y arriba) -> píxel de pantalla (Y abajo).
    origen_pantalla = píxel donde cae el punto cartesiano (0, 0).
    """
    return (origen_pantalla[0] + p[0] * escala, origen_pantalla[1] - p[1] * escala)


def pantalla_a_cartesiano(p, origen_pantalla, escala=1.0):
    """Inversa de cartesiano_a_pantalla."""
    return ((p[0] - origen_pantalla[0]) / escala, (origen_pantalla[1] - p[1]) / escala)


def matriz_cartesiano_a_pantalla(origen_pantalla, escala=1.0):
    """La misma conversión como matriz homogénea: T(ox,oy) · S(e,-e)."""
    return componer(
        matriz_traslacion(origen_pantalla[0], origen_pantalla[1]),
        matriz_escalamiento(escala, -escala),
    )


def pixeles_a_unidades(p, tile):
    """Coordenadas de mundo (px) -> unidades matemáticas."""
    return (p[0] / tile, p[1] / tile)


def unidades_a_pixeles(p, tile):
    return (p[0] * tile, p[1] * tile)


# ==========================================================================
# 6. POLÍGONOS Y COLISIONES (SAT)
# ==========================================================================
def rect_a_poligono(x, y, w, h):
    """Rectángulo (esquina inferior izquierda, ancho, alto) -> vértices antihorarios."""
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def area_con_signo(vertices):
    """Fórmula del área de Gauss (shoelace). Positiva si el polígono es antihorario."""
    s = 0.0
    n = len(vertices)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def centroide(vertices):
    """Centroide de área del polígono (cae al promedio si el área es nula)."""
    a = area_con_signo(vertices)
    n = len(vertices)
    if abs(a) < EPS:
        return (sum(v[0] for v in vertices) / n, sum(v[1] for v in vertices) / n)
    cx = cy = 0.0
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        c = x1 * y2 - x2 * y1
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    return (cx / (6 * a), cy / (6 * a))


def caja_delimitadora(vertices):
    """(min_x, min_y, max_x, max_y)"""
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    return (min(xs), min(ys), max(xs), max(ys))


def cajas_se_solapan(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _promedio(vertices):
    n = len(vertices)
    return (sum(v[0] for v in vertices) / n, sum(v[1] for v in vertices) / n)


def _normales(vertices):
    """Normales unitarias de cada arista (ejes de separación candidatos)."""
    ejes = []
    n = len(vertices)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        L = math.hypot(ex, ey)
        if L < EPS:
            continue
        ejes.append((-ey / L, ex / L))
    return ejes


def _proyectar(vertices, eje):
    ex, ey = eje
    ps = [v[0] * ex + v[1] * ey for v in vertices]
    return min(ps), max(ps)


def sat_mtv(a, b):
    """
    Teorema del Eje Separador (SAT) para polígonos CONVEXOS.
    Devuelve None si no hay intersección; si la hay devuelve (nx, ny, profundidad):
    el vector mínimo de traslación (MTV) que, aplicado a 'a' como n·profundidad,
    lo separa de 'b'. La normal apunta de b hacia a.
    """
    menor = float("inf")
    mejor = None
    for eje in _normales(a) + _normales(b):
        amin, amax = _proyectar(a, eje)
        bmin, bmax = _proyectar(b, eje)
        solape = min(amax, bmax) - max(amin, bmin)
        if solape <= EPS:
            return None           # hay un eje separador: no se intersectan
        if solape < menor:
            menor = solape
            mejor = eje
    ca, cb = _promedio(a), _promedio(b)
    if producto_punto(mejor, restar(ca, cb)) < 0:
        mejor = (-mejor[0], -mejor[1])
    return (mejor[0], mejor[1], menor)


def poligonos_se_intersectan(a, b):
    return sat_mtv(a, b) is not None


def punto_en_poligono(p, vertices):
    """Prueba de pertenencia por conteo de cruces (ray casting)."""
    x, y = p
    dentro = False
    n = len(vertices)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi:
                dentro = not dentro
    return dentro


def encoger_poligono(vertices, factor):
    """Escala el polígono alrededor de su centroide (hitbox más tolerante)."""
    c = centroide(vertices)
    return transformar_puntos(escalamiento_alrededor(factor, factor, c), vertices)


# ==========================================================================
# 7. FORMATO DE TEXTO (para paneles y consola)
# ==========================================================================
def _fmt(x, dec):
    if abs(x) < 0.5 * 10 ** (-dec):
        x = 0.0
    s = f"{x:.{dec}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def formatear_matriz(M, decimales=2):
    """Lista de 3 cadenas, una por fila, con columnas alineadas."""
    celdas = [[_fmt(x, decimales) for x in fila] for fila in M]
    ancho = max(len(c) for fila in celdas for c in fila)
    return ["[ " + "  ".join(c.rjust(ancho) for c in fila) + " ]" for fila in celdas]


def formatear_punto(p, decimales=2):
    return f"({_fmt(p[0], decimales)}, {_fmt(p[1], decimales)})"


def angulo_de_matriz(M):
    """Ángulo (grados) de la parte lineal: atan2(M[1][0], M[0][0])."""
    return math.degrees(math.atan2(M[1][0], M[0][0]))
