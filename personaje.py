"""
personaje.py — El personaje del jugador: física, colisiones y dibujo.

Física en coordenadas CARTESIANAS (Y positivo = arriba): la gravedad es una
aceleración negativa en Y y el salto una velocidad positiva en Y.

Las colisiones usan el polígono REAL transformado del personaje (ver
transformable.py) y SAT: si el personaje rota, se escala o se deforma, su caja
de colisión cambia exactamente igual que su apariencia.
"""
import math
import pygame

import geometria as geo
from config import *
from transformable import ObjetoTransformable


class Personaje(ObjetoTransformable):
    def __init__(self, centro):
        super().__init__(PERSONAJE_VERTICES, centro)
        self.vel = [0.0, 0.0]
        self.en_suelo = False
        self.suelo = None            # sólido sobre el que se apoya (para plataformas móviles)
        self.orientacion = 1         # +1 mira a la derecha, -1 a la izquierda
        self.t_coyote = 0.0
        self.t_buffer = 0.0
        self.t_anim = 0.0
        self.eventos = []            # ("salto",) ("aterrizaje", velocidad) ...
        self.visible = True

    def reiniciar(self, centro):
        self.centro = centro
        self.forma = geo.identidad()
        self.vel = [0.0, 0.0]
        self.en_suelo = False
        self.suelo = None
        self.historial = []
        self.t_coyote = self.t_buffer = 0.0

    # ------------------------------------------------------------------
    # Entrada de salto
    # ------------------------------------------------------------------
    def pedir_salto(self):
        self.t_buffer = BUFFER_SALTO

    def soltar_salto(self):
        if self.vel[1] > 250:
            self.vel[1] *= CORTE_SALTO

    # ------------------------------------------------------------------
    # Un subpaso de física
    # ------------------------------------------------------------------
    def paso(self, h, eje, solidos):
        """
        h      : paso de tiempo (s)
        eje    : -1, 0 ó +1 (dirección horizontal deseada)
        solidos: lista de objetos con .vertices y .caja
        Devuelve False si el personaje quedó aplastado dentro de un sólido.
        """
        vx, vy = self.vel

        # --- plataforma móvil: el personaje es transportado ---
        if self.suelo is not None and getattr(self.suelo, "delta", None):
            dx, dy = self.suelo.delta
            self.centro = (self.centro[0] + dx, self.centro[1] + dy)

        # --- movimiento horizontal con aceleración / frenado ---
        if eje != 0:
            self.orientacion = eje
            objetivo = eje * VEL_MAX
            acel = ACEL_SUELO if self.en_suelo else ACEL_AIRE
            # girar bruscamente se frena más rápido
            if vx * eje < 0:
                acel += FRENADO_SUELO if self.en_suelo else FRENADO_AIRE
            if vx < objetivo:
                vx = min(objetivo, vx + acel * h)
            elif vx > objetivo:
                vx = max(objetivo, vx - acel * h)
        else:
            fr = (FRENADO_SUELO if self.en_suelo else FRENADO_AIRE) * h
            if abs(vx) <= fr:
                vx = 0.0
            else:
                vx -= math.copysign(fr, vx)

        # --- temporizadores de salto (coyote + buffer) ---
        self.t_coyote = TIEMPO_COYOTE if self.en_suelo else max(0.0, self.t_coyote - h)
        self.t_buffer = max(0.0, self.t_buffer - h)
        if self.t_buffer > 0 and self.t_coyote > 0:
            vy = VEL_SALTO
            self.t_buffer = 0.0
            self.t_coyote = 0.0
            self.en_suelo = False
            self.suelo = None
            self.eventos.append(("salto",))

        # --- gravedad (reducida si ya estamos apoyados para no "resbalar" en rampas) ---
        g = GRAVEDAD_EN_SUELO if (self.en_suelo and vy <= 0) else GRAVEDAD
        vy = max(-VEL_CAIDA_MAX, vy - g * h)
        self.vel = [vx, vy]

        vy_previa = vy
        estaba_en_suelo = self.en_suelo
        self.en_suelo = False
        self.suelo = None

        # --- mover en X y resolver ---
        self.centro = (self.centro[0] + self.vel[0] * h, self.centro[1])
        ok1 = self._resolver(solidos)
        # --- mover en Y y resolver ---
        self.centro = (self.centro[0], self.centro[1] + self.vel[1] * h)
        ok2 = self._resolver(solidos)

        if self.en_suelo and vy_previa < -320 and not estaba_en_suelo:
            self.eventos.append(("aterrizaje", -vy_previa))
        self.t_anim += h
        return ok1 and ok2

    # ------------------------------------------------------------------
    # Resolución de colisiones con SAT
    # ------------------------------------------------------------------
    def _resolver(self, solidos):
        for _ in range(8):
            hubo = False
            verts = self.vertices
            caja = geo.caja_delimitadora(verts)
            for s in solidos:
                if not geo.cajas_se_solapan(caja, s.caja):
                    continue
                mtv = geo.sat_mtv(verts, s.vertices)
                if mtv is None:
                    continue
                nx, ny, d = mtv
                self.centro = (self.centro[0] + nx * d, self.centro[1] + ny * d)
                verts = self.vertices
                caja = geo.caja_delimitadora(verts)
                vn = self.vel[0] * nx + self.vel[1] * ny
                if vn < 0:
                    self.vel[0] -= vn * nx
                    self.vel[1] -= vn * ny
                if ny > 0.6:
                    self.en_suelo = True
                    self.suelo = s
                hubo = True
            if not hubo:
                return True
        return False

    def desenterrar(self, solidos, max_empuje=DESENTERRAR_MAX):
        """
        Saca al personaje de los sólidos con empujes mínimos (MTV) tras una
        transformación. Falla si hace falta mover más de max_empuje píxeles.
        """
        origen = self.centro
        for _ in range(10):
            verts = self.vertices
            caja = geo.caja_delimitadora(verts)
            tocando = False
            for s in solidos:
                if not geo.cajas_se_solapan(caja, s.caja):
                    continue
                mtv = geo.sat_mtv(verts, s.vertices)
                if mtv is None:
                    continue
                nx, ny, d = mtv
                self.centro = (self.centro[0] + nx * (d + 0.01), self.centro[1] + ny * (d + 0.01))
                verts = self.vertices
                caja = geo.caja_delimitadora(verts)
                tocando = True
            if geo.distancia(self.centro, origen) > max_empuje:
                return False
            if not tocando:
                return True
        return not self.solapa(solidos)

    def solapa(self, solidos):
        verts = self.vertices
        caja = geo.caja_delimitadora(verts)
        for s in solidos:
            if geo.cajas_se_solapan(caja, s.caja) and geo.sat_mtv(verts, s.vertices) is not None:
                return True
        return False

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def _visor_local(self):
        f = self.orientacion
        x0, x1 = 3 * f - 9, 3 * f + 9
        return [(x0, 4), (x1, 4), (x1, 16), (x0, 16)]

    def _ojos_locales(self, t):
        f = self.orientacion
        mirada = max(-1.0, min(1.0, self.vel[0] / VEL_MAX)) * 2.0
        parpadeo = (t % 3.4) < 0.12
        alto = 2 if parpadeo else 7
        y0 = 10 - alto / 2.0
        ojos = []
        for dx in (-4, 4):
            cx = 3 * f + dx + mirada
            ojos.append([(cx - 2, y0), (cx + 2, y0), (cx + 2, y0 + alto), (cx - 2, y0 + alto)])
        return ojos

    def dibujar(self, sup, cam, t, color=C_CIAN, fantasma=False):
        if not self.visible:
            return
        pts = [cam.a_pantalla(v) for v in self.vertices]
        modelo = self.matriz_modelo()
        oscuro = (max(0, color[0] // 5), max(0, color[1] // 4), max(0, color[2] // 3) + 20)
        # halo
        halo = [cam.a_pantalla(v) for v in geo.encoger_poligono(self.vertices, 1.18)]
        pygame.draw.polygon(sup, (color[0] // 6, color[1] // 6, color[2] // 5 + 10), halo)
        pygame.draw.polygon(sup, oscuro, pts)
        interior = [cam.a_pantalla(v) for v in geo.encoger_poligono(self.vertices, 0.82)]
        pygame.draw.polygon(sup, (color[0] // 3, color[1] // 3, color[2] // 2), interior)
        pygame.draw.polygon(sup, color, pts, 3)
        # visor y ojos: se transforman con la MISMA matriz que el cuerpo
        visor = [cam.a_pantalla(v) for v in geo.transformar_puntos(modelo, self._visor_local())]
        pygame.draw.polygon(sup, (8, 12, 30), visor)
        pygame.draw.polygon(sup, color, visor, 1)
        for ojo in self._ojos_locales(t):
            o = [cam.a_pantalla(v) for v in geo.transformar_puntos(modelo, ojo)]
            pygame.draw.polygon(sup, C_AMARILLO if not fantasma else C_BLANCO, o)
        # vértices (marca pedagógica)
        for p in pts:
            pygame.draw.circle(sup, C_BLANCO, (int(p[0]), int(p[1])), 3)
