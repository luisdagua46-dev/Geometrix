"""utilidades.py — Fuentes, texto, primitivas de dibujo y persistencia del progreso."""
import json
import math
import os

import pygame

from config import *

# --------------------------------------------------------------------------
# Fuentes
# --------------------------------------------------------------------------
_FUENTES = {}
_SIMBOLOS = "θ·≠→°ñá"


def _soporta(f):
    try:
        return all(m and m[0] is not None for m in (f.metrics(c) for c in _SIMBOLOS))
    except Exception:
        return False


def fuente(tamano, negrita=False, mono=False):
    """Fuente en caché. Prefiere tipografías del sistema que soporten símbolos matemáticos."""
    clave = (tamano, negrita, mono)
    if clave in _FUENTES:
        return _FUENTES[clave]
    f = None
    nombres = (
        "dejavusansmono,consolas,couriernew,menlo,liberationmono,monospace"
        if mono
        else "segoeui,helveticaneue,inter,opensans,dejavusans,arial,liberationsans"
    )
    try:
        ruta = pygame.font.match_font(nombres, bold=negrita)
        if ruta:
            cand = pygame.font.Font(ruta, tamano)
            if _soporta(cand):
                f = cand
    except Exception:
        f = None
    if f is None:
        f = pygame.font.Font(None, int(tamano * 1.18))
        if negrita:
            f.set_bold(True)
    _FUENTES[clave] = f
    return f


_CACHE_TEXTO = {}


def _render(s, tam, color, negrita, mono):
    clave = (s, tam, color, negrita, mono)
    sup = _CACHE_TEXTO.get(clave)
    if sup is None:
        if len(_CACHE_TEXTO) > 900:
            _CACHE_TEXTO.clear()
        sup = fuente(tam, negrita, mono).render(s, True, color)
        _CACHE_TEXTO[clave] = sup
    return sup


def texto(sup, s, tam, color, pos, ancla="topleft", negrita=False, mono=False, sombra=False):
    """Dibuja texto y devuelve su rect."""
    img = _render(s, tam, color, negrita, mono)
    r = img.get_rect()
    setattr(r, ancla, pos)
    if sombra:
        sup.blit(_render(s, tam, (0, 0, 0), negrita, mono), (r.x + 2, r.y + 2))
    sup.blit(img, r)
    return r


def texto_ajustado(sup, s, tam, color, x, y, ancho, interlineado=1.25, negrita=False, mono=False):
    """Texto con salto de línea automático; devuelve la y final."""
    f = fuente(tam, negrita, mono)
    alto = int(f.get_linesize() * interlineado / 1.0)
    for parrafo in s.split("\n"):
        palabras = parrafo.split(" ")
        linea = ""
        for p in palabras:
            prueba = (linea + " " + p).strip()
            if f.size(prueba)[0] <= ancho:
                linea = prueba
            else:
                texto(sup, linea, tam, color, (x, y), negrita=negrita, mono=mono)
                y += alto
                linea = p
        texto(sup, linea, tam, color, (x, y), negrita=negrita, mono=mono)
        y += alto
    return y


# --------------------------------------------------------------------------
# Color y primitivas
# --------------------------------------------------------------------------
def mezclar(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a + (b - a) * t) for a, b in zip(c1[:3], c2[:3]))


def oscurecer(c, f):
    return tuple(int(v * f) for v in c[:3])


def linea_punteada(sup, color, a, b, ancho=1, largo=10, hueco=7):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    if d < 1:
        return
    ux, uy = dx / d, dy / d
    pos = 0.0
    while pos < d:
        fin = min(pos + largo, d)
        pygame.draw.line(sup, color, (a[0] + ux * pos, a[1] + uy * pos), (a[0] + ux * fin, a[1] + uy * fin), ancho)
        pos += largo + hueco


def flecha(sup, color, a, b, ancho=2, punta=10):
    pygame.draw.line(sup, color, a, b, ancho)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for da in (math.radians(155), -math.radians(155)):
        p = (b[0] + punta * math.cos(ang + da), b[1] + punta * math.sin(ang + da))
        pygame.draw.line(sup, color, b, p, ancho)


def poligono_regular(centro, radio, lados, rot=0.0):
    return [
        (centro[0] + radio * math.cos(rot + 2 * math.pi * i / lados),
         centro[1] + radio * math.sin(rot + 2 * math.pi * i / lados))
        for i in range(lados)
    ]


def panel(sup, rect, color=C_PANEL, borde=C_PLATAFORMA_BORDE, alfa=215, radio=12, grosor=2):
    """Panel semitransparente con borde."""
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alfa), s.get_rect(), border_radius=radio)
    pygame.draw.rect(s, (*borde, 255), s.get_rect(), grosor, border_radius=radio)
    sup.blit(s, rect.topleft)


def degradado_vertical(tamano, arriba, abajo):
    w, h = tamano
    s = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(s, mezclar(arriba, abajo, y / max(1, h - 1)), (0, y), (w, y))
    return s


# --------------------------------------------------------------------------
# Progreso guardado
# --------------------------------------------------------------------------
def ruta_progreso():
    return os.environ.get(
        "GEOMETRIX_PROGRESO", os.path.join(os.path.dirname(os.path.abspath(__file__)), "progreso.json")
    )


def cargar_progreso():
    base = {"desbloqueado": 1, "estrellas": {}, "puntaje": {}}
    try:
        with open(ruta_progreso(), "r", encoding="utf-8") as f:
            datos = json.load(f)
        base.update({k: datos[k] for k in base if k in datos})
    except Exception:
        pass
    return base


def guardar_progreso(prog):
    try:
        with open(ruta_progreso(), "w", encoding="utf-8") as f:
            json.dump(prog, f, indent=2)
    except Exception:
        pass          # el juego funciona aunque no se pueda escribir
