"""camara.py — Cámara que sigue al personaje y convierte mundo (Y arriba) a pantalla (Y abajo)."""
import math
import random

import geometria as geo
from config import ALTO, ANCHO


class Camara:
    def __init__(self, ancho_vista=ANCHO, alto_vista=ALTO):
        self.vw = ancho_vista          # parte de la ventana donde se ve el mundo
        self.vh = alto_vista
        self.x = 0.0                   # esquina INFERIOR izquierda de la vista, en coords del mundo
        self.y = 0.0
        self.sacudida = 0.0
        self.t_sacudida = 0.0
        self._sx = self._sy = 0.0

    # --- conversión de coordenadas (usa geometria.py) ---
    @property
    def origen_pantalla(self):
        """Píxel de pantalla donde cae el punto cartesiano (0, 0) del mundo."""
        return (-self.x + self._sx, ALTO + self.y + self._sy)

    def a_pantalla(self, p):
        return geo.cartesiano_a_pantalla(p, self.origen_pantalla)

    def a_mundo(self, p):
        return geo.pantalla_a_cartesiano(p, self.origen_pantalla)

    def visible(self, caja, margen=60):
        return not (caja[2] < self.x - margen or caja[0] > self.x + self.vw + margen
                    or caja[3] < self.y - margen or caja[1] > self.y + self.vh + margen)

    # --- seguimiento ---
    def _objetivo(self, objetivo, limites):
        tx = objetivo[0] - self.vw * 0.5
        ty = objetivo[1] - self.vh * 0.42
        minx, miny, maxx, maxy = limites
        if maxx - minx <= self.vw:
            tx = (minx + maxx - self.vw) / 2
        else:
            tx = max(minx, min(tx, maxx - self.vw))
        if maxy - miny <= self.vh:
            ty = (miny + maxy - self.vh) / 2
        else:
            ty = max(miny, min(ty, maxy - self.vh))
        return tx, ty

    def centrar(self, objetivo, limites):
        self.x, self.y = self._objetivo(objetivo, limites)

    def seguir(self, objetivo, dt, limites):
        tx, ty = self._objetivo(objetivo, limites)
        k = 1.0 - math.exp(-7.0 * dt)
        self.x += (tx - self.x) * k
        self.y += (ty - self.y) * k
        if self.t_sacudida > 0:
            self.t_sacudida -= dt
            a = self.sacudida * max(0.0, self.t_sacudida / 0.3)
            self._sx, self._sy = random.uniform(-a, a), random.uniform(-a, a)
        else:
            self._sx = self._sy = 0.0

    def sacudir(self, intensidad=8.0, duracion=0.3):
        self.sacudida = intensidad
        self.t_sacudida = duracion
