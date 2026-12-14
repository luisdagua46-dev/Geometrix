"""particulas.py — Sistema sencillo de partículas (posiciones en coordenadas del mundo, Y arriba)."""
import math
import random

import pygame


class Particula:
    __slots__ = ("x", "y", "vx", "vy", "vida", "vida0", "color", "tam", "g", "forma")

    def __init__(self, x, y, vx, vy, vida, color, tam, g, forma):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.vida = self.vida0 = vida
        self.color, self.tam, self.g, self.forma = color, tam, g, forma


class SistemaParticulas:
    def __init__(self, maximo=600):
        self.lista = []
        self.maximo = maximo

    def emitir(self, pos, n, color, vel=(40, 220), vida=(0.3, 0.8), tam=(2, 5), gravedad=-700.0,
               angulo=(0, 360), forma="cuadrado"):
        for _ in range(n):
            if len(self.lista) >= self.maximo:
                break
            a = math.radians(random.uniform(*angulo))
            v = random.uniform(*vel)
            vi = random.uniform(*vida)
            self.lista.append(Particula(pos[0], pos[1], v * math.cos(a), v * math.sin(a), vi, color,
                                        random.uniform(*tam), gravedad, forma))

    def polvo(self, pos, color=(150, 170, 230)):
        self.emitir(pos, 6, color, vel=(20, 90), vida=(0.2, 0.45), tam=(2, 4), gravedad=-100, angulo=(20, 160))

    def chispas(self, pos, color):
        self.emitir(pos, 18, color, vel=(80, 320), vida=(0.3, 0.8), tam=(2, 5))

    def explosion(self, pos, color):
        self.emitir(pos, 40, color, vel=(100, 520), vida=(0.4, 1.0), tam=(3, 7), forma="triangulo")

    def confeti(self, pos, colores):
        for c in colores:
            self.emitir(pos, 14, c, vel=(150, 620), vida=(0.8, 1.7), tam=(3, 7), gravedad=-500, angulo=(40, 140),
                        forma="triangulo")

    def actualizar(self, dt):
        vivas = []
        for p in self.lista:
            p.vida -= dt
            if p.vida <= 0:
                continue
            p.vy += p.g * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            vivas.append(p)
        self.lista = vivas

    def dibujar(self, sup, cam):
        for p in self.lista:
            k = p.vida / p.vida0
            r = max(1, int(p.tam * (0.4 + 0.6 * k)))
            c = tuple(int(v * (0.25 + 0.75 * k)) for v in p.color)
            sx, sy = cam.a_pantalla((p.x, p.y))
            if p.forma == "triangulo":
                pygame.draw.polygon(sup, c, [(sx, sy - r), (sx - r, sy + r), (sx + r, sy + r)])
            else:
                pygame.draw.rect(sup, c, (sx - r, sy - r, 2 * r, 2 * r))
