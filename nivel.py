"""
nivel.py — Construcción y dibujo de un nivel a partir de su definición (niveles.py).

Todo está en coordenadas CARTESIANAS del mundo (Y arriba). El mapa ASCII se
lee con la fila 0 ARRIBA (como se escribe), pero se convierte al sistema
cartesiano al construir: la fila inferior queda en y = 0.

Caracteres del mapa:
  #  bloque sólido          ^  espina hacia arriba     v  espina hacia abajo
  ~  zona de peligro        S  punto de partida        C  punto de control
  G  meta                   o  fragmento coleccionable .  vacío
"""
import math

import pygame

import geometria as geo
from config import *
from transformable import ObjetoTransformable
from utilidades import fuente, linea_punteada, mezclar, oscurecer, poligono_regular, texto


# ==========================================================================
# Objetos del nivel
# ==========================================================================
class Solido:
    """Polígono convexo sólido (plataforma estática)."""

    def __init__(self, vertices, rect=False):
        self._v = tuple((float(x), float(y)) for x, y in vertices)
        self._caja = geo.caja_delimitadora(self._v)
        self.rect = rect
        self.delta = None

    @property
    def vertices(self):
        return self._v

    @property
    def caja(self):
        return self._caja


class PlataformaMovil(Solido):
    """Plataforma que va y viene entre dos puntos con velocidad constante."""

    def __init__(self, cx, cy, w, h, dx, dy, vel, pausa=0.5):
        self.w, self.h = w, h
        self.a = (cx, cy)
        self.b = (cx + dx, cy + dy)
        self.vel = vel
        self.pausa = pausa
        self.reiniciar()
        super().__init__(self._calcular(), rect=True)
        self.delta = (0.0, 0.0)

    def reiniciar(self):
        self.pos = self.a
        self.hacia_b = True
        self.espera = 0.0
        self.delta = (0.0, 0.0)

    def _calcular(self):
        x, y = self.pos
        return geo.rect_a_poligono(x - self.w / 2, y - self.h / 2, self.w, self.h)

    def actualizar(self, h):
        ant = self.pos
        if self.espera > 0:
            self.espera -= h
            self.delta = (0.0, 0.0)
        else:
            objetivo = self.b if self.hacia_b else self.a
            v = geo.restar(objetivo, self.pos)
            d = geo.norma(v)
            paso = self.vel * h
            if d <= paso:
                self.pos = objetivo
                self.hacia_b = not self.hacia_b
                self.espera = self.pausa
            else:
                u = geo.normalizar(v)
                self.pos = (self.pos[0] + u[0] * paso, self.pos[1] + u[1] * paso)
            self.delta = geo.restar(self.pos, ant)
        self._v = tuple(self._calcular())
        self._caja = geo.caja_delimitadora(self._v)


class FiguraTransformable(ObjetoTransformable):
    """Polígono convexo sólido que el jugador puede transformar (TAB para elegirla)."""

    def __init__(self, ident, nombre, centro, vertices, color):
        super().__init__(vertices, centro)
        self.id = ident
        self.nombre = nombre
        self.color = color
        self.estado_inicial = self.estado()
        self.delta = None
        self.rect = False

    def reiniciar(self):
        self.poner_estado(self.estado_inicial)
        self.historial = []


class Obstaculo:
    """Espina u obstáculo geométrico mortal (hitbox algo más pequeña que el dibujo)."""

    def __init__(self, vertices):
        self.vertices = tuple(vertices)
        self.hitbox = tuple(geo.encoger_poligono(vertices, 0.62))
        self.caja = geo.caja_delimitadora(self.hitbox)


class Zona:
    """Zona rectangular con efecto (peligro, punto de control, meta)."""

    def __init__(self, x, y, w, h):
        self.vertices = tuple(geo.rect_a_poligono(x, y, w, h))
        self.caja = geo.caja_delimitadora(self.vertices)
        self.x, self.y, self.w, self.h = x, y, w, h


class Checkpoint(Zona):
    def __init__(self, x, y):
        super().__init__(x + 8, y, TILE - 16, 2 * TILE)
        self.base = (x + TILE / 2, y)
        self.activo = False


class Fragmento:
    def __init__(self, x, y):
        self.centro = (x, y)
        self.vertices = tuple(poligono_regular_cart(x, y, 12))
        self.caja = geo.caja_delimitadora(self.vertices)
        self.recogido = False


def poligono_regular_cart(x, y, r):
    return [(x + r, y), (x, y + r), (x - r, y), (x, y - r)]


# ==========================================================================
# Nivel
# ==========================================================================
class Nivel:
    def __init__(self, definicion):
        self.defn = definicion
        mapa = definicion["mapa"]
        self.filas = len(mapa)
        self.cols = max(len(f) for f in mapa)
        self.ancho = self.cols * TILE
        self.alto = self.filas * TILE
        self.plataformas = []
        self.obstaculos = []
        self.zonas_peligro = []
        self.checkpoints = []
        self.fragmentos = []
        self.meta = None
        self.spawn = (TILE * 2, TILE * (SUPERFICIE + 0.65))
        self.moviles = []
        self.figuras = []
        self.eje_vertical = None
        self.eje_horizontal = None
        self.pivote = None
        self._construir()

    # ------------------------------------------------------------------
    def _construir(self):
        d = self.defn
        mapa = d["mapa"]
        solidos = set()
        for r, fila in enumerate(mapa):
            y = self.filas - 1 - r                 # conversión: fila 0 arriba -> y mayor
            for c, ch in enumerate(fila):
                x0, y0 = c * TILE, y * TILE
                if ch == "#":
                    solidos.add((c, y))
                elif ch == "^":
                    self.obstaculos.append(Obstaculo([(x0 + 2, y0), (x0 + TILE - 2, y0), (x0 + TILE / 2, y0 + 0.72 * TILE)]))
                elif ch == "v":
                    self.obstaculos.append(Obstaculo([(x0 + 2, y0 + TILE), (x0 + TILE - 2, y0 + TILE), (x0 + TILE / 2, y0 + 0.28 * TILE)]))
                elif ch == "~":
                    self.zonas_peligro.append(Zona(x0, y0, TILE, TILE - 6))
                elif ch == "S":
                    self.spawn = (x0 + TILE / 2, y0 + 27.0)
                elif ch == "C":
                    self.checkpoints.append(Checkpoint(x0, y0))
                elif ch == "G":
                    self.meta = Zona(x0 + 4, y0, TILE - 8, 2 * TILE)
                elif ch == "o":
                    self.fragmentos.append(Fragmento(x0 + TILE / 2, y0 + TILE / 2))
        self._fusionar(solidos)

        for x0, y0, x1, y1 in d.get("bloques", []):
            self.plataformas.append(Solido(geo.rect_a_poligono(x0 * TILE, y0 * TILE, (x1 - x0) * TILE, (y1 - y0) * TILE), True))
        for poli in d.get("poligonos", []):
            self.plataformas.append(Solido([(x * TILE, y * TILE) for x, y in poli], False))
        for m in d.get("moviles", []):
            self.moviles.append(PlataformaMovil(m["cx"] * TILE, m["cy"] * TILE, m["w"] * TILE, m["h"] * TILE,
                                                m.get("dx", 0) * TILE, m.get("dy", 0) * TILE, m.get("vel", 2.0) * TILE,
                                                m.get("pausa", 0.5)))
        for f in d.get("figuras", []):
            self.figuras.append(FiguraTransformable(
                f["id"], f.get("nombre", f"Figura {f['id']}"),
                (f["centro"][0] * TILE, f["centro"][1] * TILE),
                [(vx * TILE, vy * TILE) for vx, vy in f["vertices"]],
                f.get("color", C_MAGENTA)))
        ejes = d.get("ejes", {})
        if ejes.get("vertical") is not None:
            self.eje_vertical = ejes["vertical"] * TILE
        if ejes.get("horizontal") is not None:
            self.eje_horizontal = ejes["horizontal"] * TILE
        if d.get("pivote"):
            self.pivote = (d["pivote"][0] * TILE, d["pivote"][1] * TILE)

    def _fusionar(self, solidos):
        """
        Fusiona los bloques '#' en rectángulos grandes (primero tramos horizontales
        y luego apilando tramos idénticos). Así no hay aristas internas entre
        bloques contiguos que causen colisiones "fantasma" al caminar.
        """
        abiertos = {}
        for y in range(self.filas):
            tramos = []
            c = 0
            while c < self.cols:
                if (c, y) in solidos:
                    c0 = c
                    while (c, y) in solidos:
                        c += 1
                    tramos.append((c0, c))
                else:
                    c += 1
            nuevos = {}
            for tr in tramos:
                if tr in abiertos:
                    nuevos[tr] = abiertos.pop(tr)
                    nuevos[tr][1] = y + 1
                else:
                    nuevos[tr] = [y, y + 1]
            for tr, (ya, yb) in abiertos.items():
                self._rect(tr[0], ya, tr[1], yb)
            abiertos = nuevos
        for tr, (ya, yb) in abiertos.items():
            self._rect(tr[0], ya, tr[1], yb)

    def _rect(self, c0, y0, c1, y1):
        self.plataformas.append(Solido(geo.rect_a_poligono(c0 * TILE, y0 * TILE, (c1 - c0) * TILE, (y1 - y0) * TILE), True))

    # ------------------------------------------------------------------
    def solidos(self, excluir=None):
        """Todos los sólidos (estáticos, móviles y figuras) salvo 'excluir'."""
        lista = list(self.plataformas) + list(self.moviles) + list(self.figuras)
        return [s for s in lista if s is not excluir]

    def reiniciar_dinamicos(self):
        for m in self.moviles:
            m.reiniciar()
            m._v = tuple(m._calcular())
            m._caja = geo.caja_delimitadora(m._v)
        for f in self.figuras:
            f.reiniciar()
        for c in self.checkpoints:
            c.activo = False
        for fr in self.fragmentos:
            fr.recogido = False

    def actualizar(self, h):
        for m in self.moviles:
            m.actualizar(h)

    @property
    def limites(self):
        return (-3 * TILE, -2 * TILE, self.ancho + 3 * TILE, self.alto + 3 * TILE)

    # ==================================================================
    # DIBUJO
    # ==================================================================
    def dibujar(self, sup, cam, t, objetivo=None):
        for s in self.plataformas:
            if cam.visible(s.caja):
                self._dibujar_solido(sup, cam, s, C_PLATAFORMA, C_PLATAFORMA_BORDE, C_CIAN)
        self._dibujar_ejes(sup, cam, t)
        for z in self.zonas_peligro:
            if cam.visible(z.caja):
                self._dibujar_lava(sup, cam, z, t)
        for o in self.obstaculos:
            if cam.visible(o.caja):
                self._dibujar_espina(sup, cam, o)
        for c in self.checkpoints:
            if cam.visible(c.caja):
                self._dibujar_checkpoint(sup, cam, c, t)
        if self.meta and cam.visible(self.meta.caja, 200):
            self._dibujar_meta(sup, cam, self.meta, t)
        for fr in self.fragmentos:
            if not fr.recogido and cam.visible(fr.caja):
                self._dibujar_fragmento(sup, cam, fr, t)
        for m in self.moviles:
            if cam.visible(m.caja):
                self._dibujar_solido(sup, cam, m, (50, 30, 80), C_MAGENTA, C_MAGENTA, movil=True, t=t)
        for f in self.figuras:
            if cam.visible(f.caja):
                self._dibujar_figura(sup, cam, f, f is objetivo, t)
        if self.pivote:
            self._dibujar_pivote(sup, cam, t)

    # --- sólidos -------------------------------------------------------
    def _dibujar_solido(self, sup, cam, s, relleno, borde, brillo, movil=False, t=0.0):
        pts = [cam.a_pantalla(v) for v in s.vertices]
        if s.rect:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            r = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)), int(max(ys) - min(ys)))
            pygame.draw.rect(sup, relleno, r)
            vis = r.clip(sup.get_rect())
            if vis.w > 0 and vis.h > 0:
                # retícula alineada al mundo (da sensación de "mundo geométrico")
                col = oscurecer(borde, 0.38)
                x0m, y0m, x1m, y1m = s.caja
                gx = math.ceil(x0m / TILE) * TILE
                while gx < x1m:
                    sx = cam.a_pantalla((gx, 0))[0]
                    if vis.left <= sx <= vis.right:
                        pygame.draw.line(sup, col, (sx, vis.top), (sx, vis.bottom))
                    gx += TILE
                gy = math.ceil(y0m / TILE) * TILE
                while gy < y1m:
                    sy = cam.a_pantalla((0, gy))[1]
                    if vis.top <= sy <= vis.bottom:
                        pygame.draw.line(sup, col, (vis.left, sy), (vis.right, sy))
                    gy += TILE
            pygame.draw.rect(sup, borde, r, 2)
            pygame.draw.line(sup, brillo, (r.left, r.top), (r.right, r.top), 4)
            if movil:
                n = max(1, r.w // 28)
                for i in range(n):
                    cx = r.left + (i + 0.5) * r.w / n
                    pygame.draw.polygon(sup, C_AMARILLO, [(cx - 5, r.centery - 4), (cx + 5, r.centery), (cx - 5, r.centery + 4)], 1)
        else:
            pygame.draw.polygon(sup, relleno, pts)
            pygame.draw.polygon(sup, borde, pts, 2)
            # arista superior destacada
            for i in range(len(pts)):
                a, b = s.vertices[i], s.vertices[(i + 1) % len(pts)]
                if b[0] < a[0] or (b[0] == a[0] and False):   # antihorario: aristas superiores van hacia la izquierda
                    pygame.draw.line(sup, brillo, pts[i], pts[(i + 1) % len(pts)], 3)

    def _dibujar_figura(self, sup, cam, f, seleccionada, t):
        pts = [cam.a_pantalla(v) for v in f.vertices]
        pygame.draw.polygon(sup, oscurecer(f.color, 0.35), pts)
        interior = [cam.a_pantalla(v) for v in geo.encoger_poligono(f.vertices, 0.82)]
        pygame.draw.polygon(sup, oscurecer(f.color, 0.55), interior)
        pygame.draw.polygon(sup, f.color, pts, 3)
        c = cam.a_pantalla(f.centro)
        if seleccionada:
            pulso = 0.5 + 0.5 * math.sin(t * 6)
            pygame.draw.polygon(sup, mezclar(C_BLANCO, f.color, 0.4 * pulso), [cam.a_pantalla(v) for v in geo.encoger_poligono(f.vertices, 1.07)], 2)
        for p in pts:
            pygame.draw.circle(sup, C_BLANCO, (int(p[0]), int(p[1])), 3)
        pygame.draw.circle(sup, C_AMARILLO, (int(c[0]), int(c[1])), 4, 1)
        texto(sup, str(f.id), 22, C_BLANCO, (c[0], c[1] - 18), "center", negrita=True, sombra=True)

    # --- peligros ------------------------------------------------------
    def _dibujar_espina(self, sup, cam, o):
        pts = [cam.a_pantalla(v) for v in o.vertices]
        pygame.draw.polygon(sup, (120, 18, 40), pts)
        pygame.draw.polygon(sup, C_ROJO, pts, 3)
        pygame.draw.line(sup, (255, 170, 170), pts[0] if False else pts[2], ((pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2), 1)

    def _dibujar_lava(self, sup, cam, z, t):
        p0 = cam.a_pantalla((z.x, z.y + z.h))
        r = pygame.Rect(int(p0[0]), int(p0[1]), int(z.w) + 1, int(z.h + 6))
        pygame.draw.rect(sup, (110, 18, 36), r)
        onda = int(3 * math.sin(t * 4 + z.x * 0.05))
        pygame.draw.line(sup, C_NARANJA, (r.left, r.top + onda), (r.right, r.top - onda), 3)
        pygame.draw.line(sup, (255, 90, 60), (r.left, r.top + 8 + onda), (r.right, r.top + 8 - onda), 1)

    # --- objetos de interacción ---------------------------------------
    def _dibujar_checkpoint(self, sup, cam, c, t):
        base = cam.a_pantalla(c.base)
        top = (base[0], base[1] - 2 * TILE + 8)
        col = C_VERDE if c.activo else C_GRIS
        pygame.draw.line(sup, col, base, top, 3)
        ondea = 3 * math.sin(t * 5)
        pygame.draw.polygon(sup, col, [top, (top[0] + 26, top[1] + 9 + ondea), (top[0], top[1] + 20)])
        pygame.draw.circle(sup, col, (int(base[0]), int(base[1])), 5)

    def _dibujar_meta(self, sup, cam, m, t):
        c = cam.a_pantalla((m.x + m.w / 2, m.y + m.h / 2))
        for i, (r, col) in enumerate([(46, C_MAGENTA), (34, C_AMARILLO), (22, C_CIAN)]):
            pts = poligono_regular(c, r, 6, t * (1.2 if i % 2 == 0 else -1.5))
            pygame.draw.polygon(sup, col, pts, 3)
        pygame.draw.circle(sup, C_BLANCO, (int(c[0]), int(c[1])), 5)
        texto(sup, "META", 16, C_AMARILLO, (c[0], c[1] - 62), "center", negrita=True)

    def _dibujar_fragmento(self, sup, cam, fr, t):
        c = cam.a_pantalla((fr.centro[0], fr.centro[1] + 3 * math.sin(t * 3 + fr.centro[0])))
        k = abs(math.cos(t * 2.2 + fr.centro[0]))
        w, h = 11 * max(0.25, k), 13
        pygame.draw.polygon(sup, C_AMARILLO, [(c[0], c[1] - h), (c[0] + w, c[1]), (c[0], c[1] + h), (c[0] - w, c[1])])
        pygame.draw.polygon(sup, C_BLANCO, [(c[0], c[1] - h), (c[0] + w, c[1]), (c[0], c[1] + h), (c[0] - w, c[1])], 1)

    # --- ejes de simetría y pivote ------------------------------------
    def _dibujar_ejes(self, sup, cam, t):
        if self.eje_vertical is not None:
            x = cam.a_pantalla((self.eje_vertical, 0))[0]
            linea_punteada(sup, C_CIAN, (x, 80), (x, ALTO), 2, 14, 8)
            texto(sup, f"eje de simetría  x = {self.eje_vertical / TILE:g}", 15, C_CIAN, (x + 8, 92), negrita=True)
        if self.eje_horizontal is not None:
            y = cam.a_pantalla((0, self.eje_horizontal))[1]
            linea_punteada(sup, C_MAGENTA, (0, y), (ANCHO, y), 2, 14, 8)
            texto(sup, f"eje de simetría  y = {self.eje_horizontal / TILE:g}", 15, C_MAGENTA, (12, y - 22), negrita=True)

    def _dibujar_pivote(self, sup, cam, t):
        c = cam.a_pantalla(self.pivote)
        pulso = 4 * math.sin(t * 4)
        pygame.draw.circle(sup, C_AMARILLO, (int(c[0]), int(c[1])), int(11 + pulso), 2)
        pygame.draw.line(sup, C_AMARILLO, (c[0] - 18, c[1]), (c[0] + 18, c[1]), 2)
        pygame.draw.line(sup, C_AMARILLO, (c[0], c[1] - 18), (c[0], c[1] + 18), 2)
        texto(sup, "O (pivote)", 15, C_AMARILLO, (c[0] + 14, c[1] + 12), negrita=True)
