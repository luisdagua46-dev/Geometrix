"""
audio.py — Efectos de sonido SINTETIZADOS por código (no hay archivos de audio).

Si el dispositivo de audio no está disponible, todas las funciones siguen
funcionando en silencio: el juego nunca falla por el sonido.
"""
import math
import random
from array import array

import pygame

FRECUENCIA = 22050


def _onda(frec, dur, tipo="seno", vol=0.5, frec_fin=None, ataque=0.005):
    n = int(FRECUENCIA * dur)
    datos = array("h")
    fase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        f = frec if frec_fin is None else frec + (frec_fin - frec) * t
        fase += 2 * math.pi * f / FRECUENCIA
        if tipo == "seno":
            v = math.sin(fase)
        elif tipo == "cuadrada":
            v = 1.0 if math.sin(fase) >= 0 else -1.0
        elif tipo == "ruido":
            v = random.uniform(-1, 1)
        else:  # triangular
            v = 2 / math.pi * math.asin(math.sin(fase))
        env = min(1.0, i / max(1, ataque * FRECUENCIA)) * (1 - t) ** 1.5
        datos.append(int(32767 * vol * v * env))
    return datos


def _unir(*tramos):
    r = array("h")
    for t in tramos:
        r.extend(t)
    return r


def _mezclar(a, b):
    n = max(len(a), len(b))
    r = array("h")
    for i in range(n):
        va = a[i] if i < len(a) else 0
        vb = b[i] if i < len(b) else 0
        r.append(max(-32767, min(32767, va + vb)))
    return r


class Audio:
    def __init__(self):
        self.habilitado = False
        self.sonidos = {}
        self.volumen = 0.6
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(FRECUENCIA, -16, 1, 512)
            self.habilitado = True
            self._crear()
        except Exception:
            self.habilitado = False

    def _crear(self):
        def s(datos):
            return pygame.mixer.Sound(buffer=datos.tobytes())

        arpegio = lambda notas, d=0.09, tipo="triangular", v=0.4: _unir(*[_onda(f, d, tipo, v) for f in notas])
        self.sonidos = {
            "salto": s(_onda(300, 0.16, "cuadrada", 0.25, 640)),
            "aterrizaje": s(_onda(110, 0.09, "ruido", 0.25)),
            "transformacion": s(_mezclar(arpegio([523, 659, 784, 1047], 0.06), _onda(260, 0.24, "seno", 0.2, 520))),
            "bloqueado": s(_unir(_onda(180, 0.09, "cuadrada", 0.25), _onda(140, 0.12, "cuadrada", 0.25))),
            "fragmento": s(arpegio([988, 1319], 0.07, "seno", 0.4)),
            "checkpoint": s(arpegio([523, 784], 0.1, "seno", 0.4)),
            "muerte": s(_mezclar(_onda(400, 0.5, "triangular", 0.4, 60), _onda(90, 0.3, "ruido", 0.2))),
            "victoria": s(arpegio([523, 659, 784, 1047, 1319], 0.11, "triangular", 0.4)),
            "derrota": s(arpegio([392, 330, 262, 196], 0.17, "triangular", 0.4)),
            "menu": s(_onda(660, 0.05, "seno", 0.3)),
            "seleccion": s(arpegio([440, 660], 0.06, "seno", 0.35)),
        }
        for snd in self.sonidos.values():
            snd.set_volume(self.volumen)

    def reproducir(self, nombre):
        if not self.habilitado:
            return
        snd = self.sonidos.get(nombre)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass

    def alternar(self):
        self.volumen = 0.0 if self.volumen > 0 else 0.6
        for snd in self.sonidos.values():
            snd.set_volume(self.volumen)
        return self.volumen > 0
