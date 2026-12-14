"""
transformable.py — Objeto geométrico que se puede transformar con matrices.

Tanto el personaje como las "figuras" manipulables de los niveles heredan de
ObjetoTransformable. La idea central:

    vértices_mundo = T(centro) · FORMA · vértices_base

  * vertices_base : polígono original en coordenadas locales (cartesianas, Y arriba)
  * FORMA         : matriz 3x3 (sólo parte lineal) que acumula rotaciones,
                    reflexiones, escalamientos y cizallamientos aplicados
  * centro        : posición del origen local en el mundo

Toda transformación MUNDIAL M (que puede incluir traslación, rotación respecto
a un punto cualquiera, etc.) se aplica así:
    centro' = M · centro            (se transforma el punto)
    FORMA'  = lineal(M) · FORMA      (se transforma la geometría)
lo cual es equivalente a multiplicar todos los vértices del mundo por M.
Como los vértices SIEMPRE salen de la matriz, la apariencia y las colisiones
nunca pueden desincronizarse.
"""
import geometria as geo


class ObjetoTransformable:
    def __init__(self, vertices_base, centro):
        self.base = tuple((float(x), float(y)) for x, y in vertices_base)
        self._centro = (float(centro[0]), float(centro[1]))
        self._forma = geo.identidad()
        self._cache = None
        self.historial = []          # pila de estados para "deshacer"

    # ---- estado -----------------------------------------------------
    @property
    def centro(self):
        return self._centro

    @centro.setter
    def centro(self, valor):
        self._centro = (float(valor[0]), float(valor[1]))
        self._cache = None

    @property
    def forma(self):
        return self._forma

    @forma.setter
    def forma(self, valor):
        self._forma = valor
        self._cache = None

    def estado(self):
        return (self._centro, self._forma)

    def poner_estado(self, estado):
        self._centro, self._forma = estado
        self._cache = None

    # ---- geometría --------------------------------------------------
    def matriz_modelo(self):
        """T(centro) · FORMA : lleva coordenadas locales a coordenadas del mundo."""
        return geo.componer(geo.matriz_traslacion(*self._centro), self._forma)

    @property
    def vertices(self):
        if self._cache is None:
            self._cache = tuple(geo.transformar_puntos(self.matriz_modelo(), self.base))
        return self._cache

    def vertices_hipoteticos(self, centro, forma):
        modelo = geo.componer(geo.matriz_traslacion(*centro), forma)
        return geo.transformar_puntos(modelo, self.base)

    @property
    def caja(self):
        return geo.caja_delimitadora(self.vertices)

    def dimensiones(self, vertices=None):
        x0, y0, x1, y1 = geo.caja_delimitadora(vertices if vertices is not None else self.vertices)
        return (x1 - x0, y1 - y0)

    # ---- transformaciones -------------------------------------------
    def estado_tras(self, M):
        """Estado (centro, forma) que resultaría de aplicar la matriz mundial M (sin mutar)."""
        centro = geo.aplicar_matriz(M, self._centro)
        forma = geo.componer(geo.parte_lineal(M), self._forma)
        return (centro, forma)

    def aplicar_mundial(self, M):
        self.poner_estado(self.estado_tras(M))

    def reiniciar_forma(self):
        self.forma = geo.identidad()
