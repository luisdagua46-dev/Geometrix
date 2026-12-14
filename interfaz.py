"""
interfaz.py — Menús, HUD, panel de transformaciones y pantallas de GEOMETRIX.

Las pantallas siguen un contrato simple (duck typing):
    al_entrar(), eventos(ev), actualizar(dt), dibujar(sup)
y reciben la aplicación ('app', ver motor_juego.py) para pedir cambios de
estado: app.ir_a("menu"), app.iniciar_nivel(3), etc. Este módulo no importa
motor_juego, evitando dependencias circulares.
"""
import math
import random

import pygame

import geometria as geo
from config import *
from niveles import NUM_NIVELES, obtener_nivel
from utilidades import (degradado_vertical, flecha, fuente, linea_punteada, mezclar, oscurecer, panel,
                        poligono_regular, texto, texto_ajustado)

ANCHO_PANEL = 290
ANCHO_JUEGO = ANCHO - ANCHO_PANEL


# ==========================================================================
# Fondo animado y transiciones
# ==========================================================================
class FondoGeometrico:
    def __init__(self, semilla=7):
        rnd = random.Random(semilla)
        self.base = degradado_vertical((ANCHO, ALTO), C_FONDO_ARRIBA, C_FONDO_ABAJO)
        paleta = [C_CIAN, C_MAGENTA, C_VIOLETA, C_AMARILLO]
        self.formas = []
        for _ in range(26):
            self.formas.append({
                "x": rnd.uniform(0, ANCHO), "y": rnd.uniform(0, ALTO), "r": rnd.uniform(18, 70),
                "lados": rnd.choice([3, 3, 4, 4, 5, 6]), "rot": rnd.uniform(0, 6.28),
                "vrot": rnd.uniform(-0.5, 0.5), "vx": rnd.uniform(-12, 12), "prof": rnd.uniform(0.2, 1.0),
                "color": mezclar(rnd.choice(paleta), C_FONDO_ABAJO, 0.78),
            })
        self.t = 0.0

    def actualizar(self, dt):
        self.t += dt
        for f in self.formas:
            f["rot"] += f["vrot"] * dt
            f["x"] = (f["x"] + f["vx"] * dt) % (ANCHO + 160)

    def dibujar(self, sup, cam_x=0.0, cam_y=0.0):
        sup.blit(self.base, (0, 0))
        # retícula con paralaje
        col = mezclar(C_FONDO_ARRIBA, C_PLATAFORMA_BORDE, 0.16)
        paso = 80
        ox = (-cam_x * 0.15) % paso
        oy = (cam_y * 0.15) % paso
        for x in range(-paso, ANCHO + paso, paso):
            pygame.draw.line(sup, col, (x + ox, 0), (x + ox, ALTO))
        for y in range(-paso, ALTO + paso, paso):
            pygame.draw.line(sup, col, (0, y + oy), (ANCHO, y + oy))
        for f in self.formas:
            px = (f["x"] - cam_x * 0.08 * f["prof"]) % (ANCHO + 160) - 80
            py = f["y"] + cam_y * 0.06 * f["prof"]
            pts = poligono_regular((px, py), f["r"] * f["prof"], f["lados"], f["rot"])
            pygame.draw.polygon(sup, f["color"], pts, 2)


class Transicion:
    """Fundido a negro entre pantallas: sale, ejecuta el callback y vuelve a entrar."""

    def __init__(self):
        self.fase = None
        self.t = 0.0
        self.dur = 0.22
        self.callback = None
        self.velo = pygame.Surface((ANCHO, ALTO))
        self.velo.fill((4, 6, 16))

    @property
    def activa(self):
        return self.fase is not None

    def iniciar(self, callback):
        if self.fase is not None:
            return
        self.fase, self.t, self.callback = "salida", 0.0, callback

    def actualizar(self, dt):
        if self.fase is None:
            return
        self.t += dt
        if self.t >= self.dur:
            if self.fase == "salida":
                if self.callback:
                    self.callback()
                self.fase, self.t = "entrada", 0.0
            else:
                self.fase = None

    def dibujar(self, sup):
        if self.fase is None:
            return
        k = min(1.0, self.t / self.dur)
        a = k if self.fase == "salida" else 1.0 - k
        self.velo.set_alpha(int(255 * a))
        sup.blit(self.velo, (0, 0))


# ==========================================================================
# Widgets
# ==========================================================================
class Boton:
    def __init__(self, etiqueta, accion, rect):
        self.etiqueta, self.accion, self.rect = etiqueta, accion, pygame.Rect(rect)

    def dibujar(self, sup, seleccionado, t):
        r = self.rect
        if seleccionado:
            r = r.inflate(10 + int(3 * math.sin(t * 6)), 4)
        fondo = mezclar(C_PANEL, C_CIAN, 0.28 if seleccionado else 0.0)
        pygame.draw.rect(sup, fondo, r, border_radius=10)
        pygame.draw.rect(sup, C_CIAN if seleccionado else C_PLATAFORMA_BORDE, r, 3 if seleccionado else 2, border_radius=10)
        texto(sup, self.etiqueta, 26, C_BLANCO if seleccionado else C_GRIS, r.center, "center", negrita=True)


class Menu:
    """Lista vertical de botones navegable con teclado y ratón."""

    def __init__(self, app, opciones, y0=300, ancho=380, alto=52, sep=14):
        self.app, self.indice = app, 0
        self.botones = []
        for i, (et, acc) in enumerate(opciones):
            self.botones.append(Boton(et, acc, ((ANCHO - ancho) // 2, y0 + i * (alto + sep), ancho, alto)))

    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_UP, pygame.K_w):
                self.indice = (self.indice - 1) % len(self.botones)
                self.app.sonido("menu")
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.indice = (self.indice + 1) % len(self.botones)
                self.app.sonido("menu")
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.app.sonido("seleccion")
                self.botones[self.indice].accion()
                return True
        elif ev.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.botones):
                if b.rect.collidepoint(ev.pos) and i != self.indice:
                    self.indice = i
                    self.app.sonido("menu")
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, b in enumerate(self.botones):
                if b.rect.collidepoint(ev.pos):
                    self.indice = i
                    self.app.sonido("seleccion")
                    b.accion()
                    return True
        return False

    def dibujar(self, sup, t):
        for i, b in enumerate(self.botones):
            b.dibujar(sup, i == self.indice, t)


def titulo_logo(sup, t, y=150, tam=96):
    """Título GEOMETRIX con un logotipo de polígonos giratorios."""
    cx = ANCHO // 2
    for i, (r, col) in enumerate([(70, C_MAGENTA), (52, C_AMARILLO), (34, C_CIAN)]):
        pts = poligono_regular((cx - 400 if False else cx, y - 78), r, 3 + i, t * (0.7 + 0.4 * i) * (1 if i % 2 == 0 else -1))
        pygame.draw.polygon(sup, col, pts, 3)
    texto(sup, "GEOMETRIX", tam, C_CIAN, (cx + 4, y + 62), "center", negrita=True)
    texto(sup, "GEOMETRIX", tam, C_BLANCO, (cx, y + 58), "center", negrita=True)
    texto(sup, "Plataformas 2D con transformaciones geométricas", 22, C_GRIS, (cx, y + 118), "center")


def velo(sup, alfa=170):
    s = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
    s.fill((4, 6, 18, alfa))
    sup.blit(s, (0, 0))


# ==========================================================================
# Pantallas de menú
# ==========================================================================
class Pantalla:
    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def al_entrar(self):
        self.t = 0.0

    def eventos(self, ev):
        pass

    def actualizar(self, dt):
        self.t += dt

    def dibujar(self, sup):
        pass


class PantallaInicio(Pantalla):
    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key != pygame.K_ESCAPE or (ev.type == pygame.MOUSEBUTTONDOWN):
            self.app.sonido("seleccion")
            self.app.ir_a("menu")
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.salir()

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        titulo_logo(sup, self.t, 230, 110)
        if int(self.t * 2) % 2 == 0:
            texto(sup, "Pulsa cualquier tecla para comenzar", 28, C_AMARILLO, (ANCHO // 2, 520), "center", negrita=True)
        texto(sup, "Geometría Vectorial y Analítica · Universidad Nacional de Colombia", 18, C_GRIS, (ANCHO // 2, ALTO - 40), "center")


class PantallaMenu(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.menu = Menu(app, [
            ("JUGAR", lambda: app.ir_a("seleccion")),
            ("MODO DEMOSTRACIÓN", lambda: app.ir_a("demostracion")),
            ("CONTROLES E INSTRUCCIONES", lambda: app.ir_a("controles")),
            ("SONIDO: SÍ", self._sonido),
            ("SALIR", app.salir),
        ], y0=300)

    def _sonido(self):
        on = self.app.audio.alternar()
        self.menu.botones[3].etiqueta = "SONIDO: " + ("SÍ" if on else "NO")

    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.app.ir_a("inicio")
        else:
            self.menu.eventos(ev)

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        titulo_logo(sup, self.t, 110, 80)
        self.menu.dibujar(sup, self.t)
        texto(sup, "↑ ↓ para moverte · ENTER para elegir", 18, C_GRIS, (ANCHO // 2, ALTO - 36), "center")


class PantallaSeleccion(Pantalla):
    COLS = 4

    def __init__(self, app):
        super().__init__(app)
        self.sel = 0
        self.tarjetas = []
        ancho, alto, sep = 270, 190, 24
        x0 = (ANCHO - (self.COLS * ancho + (self.COLS - 1) * sep)) // 2
        for i in range(NUM_NIVELES):
            c, f = i % self.COLS, i // self.COLS
            self.tarjetas.append(pygame.Rect(x0 + c * (ancho + sep), 190 + f * (alto + sep), ancho, alto))
        self.meta = [obtener_nivel(i + 1) for i in range(NUM_NIVELES)]

    def al_entrar(self):
        super().al_entrar()
        self.sel = min(self.sel, max(0, self.app.progreso["desbloqueado"] - 1))

    def _entrar(self, i):
        if i + 1 <= self.app.progreso["desbloqueado"]:
            self.app.sonido("seleccion")
            self.app.iniciar_nivel(i + 1)
        else:
            self.app.sonido("bloqueado")

    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.app.ir_a("menu")
            elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                self.sel = (self.sel + 1) % NUM_NIVELES; self.app.sonido("menu")
            elif ev.key in (pygame.K_LEFT, pygame.K_a):
                self.sel = (self.sel - 1) % NUM_NIVELES; self.app.sonido("menu")
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + self.COLS) % NUM_NIVELES; self.app.sonido("menu")
            elif ev.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - self.COLS) % NUM_NIVELES; self.app.sonido("menu")
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._entrar(self.sel)
            elif ev.key == pygame.K_u:           # modo demostración: desbloquea todos los niveles
                self.app.progreso["desbloqueado"] = NUM_NIVELES
                self.app.sonido("transformacion")
        elif ev.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self.tarjetas):
                if r.collidepoint(ev.pos):
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, r in enumerate(self.tarjetas):
                if r.collidepoint(ev.pos):
                    self.sel = i
                    self._entrar(i)

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        texto(sup, "SELECCIÓN DE NIVEL", 48, C_BLANCO, (ANCHO // 2, 90), "center", negrita=True)
        texto(sup, "Cada nivel enseña una transformación geométrica", 20, C_GRIS, (ANCHO // 2, 138), "center")
        prog = self.app.progreso
        for i, r in enumerate(self.tarjetas):
            libre = i + 1 <= prog["desbloqueado"]
            elegido = i == self.sel
            rr = r.inflate(12, 12) if elegido else r
            pygame.draw.rect(sup, C_PANEL if libre else (12, 14, 30), rr, border_radius=14)
            pygame.draw.rect(sup, C_CIAN if elegido else (C_PLATAFORMA_BORDE if libre else C_GRIS_OSC), rr, 3 if elegido else 2, border_radius=14)
            d = self.meta[i]
            texto(sup, str(i + 1), 60, C_AMARILLO if libre else C_GRIS_OSC, (rr.x + 18, rr.y + 6), negrita=True)
            texto_ajustado(sup, d["nombre"], 20, C_BLANCO if libre else C_GRIS_OSC, rr.x + 66, rr.y + 14, rr.w - 78, 1.05, negrita=True)
            if libre:
                texto_ajustado(sup, d["concepto"], 16, C_GRIS, rr.x + 18, rr.y + 88, rr.w - 36, 1.15)
                est = prog["estrellas"].get(str(i + 1), 0)
                for k in range(3):
                    col = C_AMARILLO if k < est else C_GRIS_OSC
                    pygame.draw.polygon(sup, col, poligono_regular((rr.x + 30 + k * 34, rr.bottom - 26), 13, 5, -math.pi / 2), 0 if k < est else 2)
            else:
                texto(sup, "BLOQUEADO", 18, C_GRIS_OSC, (rr.centerx, rr.bottom - 42), "center", negrita=True)
        texto(sup, "← → ↑ ↓ elegir · ENTER jugar · U desbloquear todos · ESC volver", 18, C_GRIS, (ANCHO // 2, ALTO - 36), "center")


class PantallaControles(Pantalla):
    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.app.volver()
        elif ev.type == pygame.MOUSEBUTTONDOWN:
            self.app.volver()

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        texto(sup, "CONTROLES E INSTRUCCIONES", 44, C_BLANCO, (ANCHO // 2, 56), "center", negrita=True)
        panel(sup, (90, 90, ANCHO - 180, 475))
        y = 102
        for accion, tecla in CONTROLES:
            texto(sup, accion, 20, C_GRIS, (120, y))
            texto(sup, tecla, 20, C_CIAN, (ANCHO - 120, y), "topright", negrita=True)
            y += 25
        texto_ajustado(sup, "Las transformaciones son herramientas: cada obstáculo se resuelve con una matriz. "
                            "Las coordenadas del mundo usan el eje Y hacia ARRIBA (1 unidad = 40 px).",
                       18, C_AMARILLO, 120, 585, ANCHO - 240, 1.2)
        texto(sup, "ESC / ENTER para volver", 18, C_GRIS, (ANCHO // 2, ALTO - 30), "center")


class PantallaPausa(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.menu = Menu(app, [
            ("CONTINUAR", app.reanudar),
            ("REINICIAR NIVEL", app.reiniciar_nivel),
            ("AYUDA DEL NIVEL", app.ver_briefing),
            ("CONTROLES", lambda: app.ir_a("controles", recordar=True)),
            ("MENÚ PRINCIPAL", lambda: app.ir_a("menu")),
        ], y0=250)

    def eventos(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p):
            self.app.reanudar()
        else:
            self.menu.eventos(ev)

    def dibujar(self, sup):
        self.app.pantallas["juego"].dibujar(sup)
        velo(sup, 175)
        texto(sup, "PAUSA", 72, C_BLANCO, (ANCHO // 2, 150), "center", negrita=True)
        self.menu.dibujar(sup, self.t)


class PantallaVictoria(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.menu = None

    def al_entrar(self):
        super().al_entrar()
        opciones = []
        if self.app.nivel_actual < NUM_NIVELES:
            opciones.append(("SIGUIENTE NIVEL", lambda: self.app.iniciar_nivel(self.app.nivel_actual + 1)))
        opciones += [("REPETIR NIVEL", self.app.reiniciar_nivel), ("SELECCIÓN DE NIVEL", lambda: self.app.ir_a("seleccion")),
                     ("MENÚ PRINCIPAL", lambda: self.app.ir_a("menu"))]
        self.menu = Menu(self.app, opciones, y0=430, ancho=360, alto=46, sep=10)

    def eventos(self, ev):
        self.menu.eventos(ev)

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        p = self.app.partida
        texto(sup, "¡NIVEL COMPLETADO!" if p.defn["id"] < NUM_NIVELES else "¡FELICIDADES! ¡JUEGO COMPLETADO!", 52, C_VERDE,
              (ANCHO // 2, 70), "center", negrita=True)
        texto(sup, f"{p.defn['id']}. {p.defn['nombre']}", 28, C_BLANCO, (ANCHO // 2, 120), "center")
        for k in range(3):
            lleno = k < p.estrellas and self.t > 0.3 + 0.25 * k
            r = 34 + (6 * math.sin(self.t * 6) if lleno else 0)
            pygame.draw.polygon(sup, C_AMARILLO if lleno else C_GRIS_OSC,
                                poligono_regular((ANCHO // 2 - 90 + k * 90, 195), r, 5, -math.pi / 2), 0 if lleno else 3)
        panel(sup, (ANCHO // 2 - 330, 255, 660, 150))
        m, s = divmod(int(p.tiempo), 60)
        texto(sup, f"Tiempo: {m:02d}:{s:02d}      Fragmentos: {p.fragmentos}/{p.total_fragmentos}      Caídas: {p.muertes}", 22, C_BLANCO,
              (ANCHO // 2, 285), "center")
        texto(sup, f"Puntaje: {p.puntaje}", 30, C_AMARILLO, (ANCHO // 2, 325), "center", negrita=True)
        texto(sup, "Concepto dominado: " + p.defn["concepto"], 20, C_CIAN, (ANCHO // 2, 372), "center")
        self.menu.dibujar(sup, self.t)


class PantallaDerrota(Pantalla):
    def al_entrar(self):
        super().al_entrar()
        self.menu = Menu(self.app, [("REINTENTAR", self.app.reiniciar_nivel), ("SELECCIÓN DE NIVEL", lambda: self.app.ir_a("seleccion")),
                                    ("MENÚ PRINCIPAL", lambda: self.app.ir_a("menu"))], y0=380)

    def eventos(self, ev):
        self.menu.eventos(ev)

    def dibujar(self, sup):
        self.app.pantallas["juego"].dibujar(sup)
        velo(sup, 200)
        texto(sup, "SIN VIDAS", 80, C_ROJO, (ANCHO // 2, 160), "center", negrita=True)
        texto(sup, "Revisa la explicación del nivel: cada obstáculo tiene una transformación que lo resuelve.", 20, C_GRIS,
              (ANCHO // 2, 250), "center")
        self.menu.dibujar(sup, self.t)


# ==========================================================================
# Información de nivel (briefing / ayuda)
# ==========================================================================
def dibujar_briefing(sup, defn, t, inicio=True):
    velo(sup, 205)
    r = pygame.Rect(120, 50, ANCHO - 240, ALTO - 100)
    panel(sup, r, alfa=240)
    texto(sup, f"NIVEL {defn['id']}: {defn['nombre'].upper()}", 36, C_CIAN, (r.centerx, r.y + 36), "center", negrita=True)
    y = r.y + 80
    texto(sup, "OBJETIVO", 17, C_AMARILLO, (r.x + 30, y), negrita=True)
    y = texto_ajustado(sup, defn["objetivo"], 19, C_BLANCO, r.x + 30, y + 22, r.w - 60)
    texto(sup, "INSTRUCCIONES", 17, C_AMARILLO, (r.x + 30, y + 6), negrita=True)
    y += 28
    for linea in defn["instrucciones"]:
        y = texto_ajustado(sup, "• " + linea, 18, C_BLANCO, r.x + 36, y, r.w - 72, 1.18)
    texto(sup, "CONDICIÓN DE VICTORIA", 17, C_AMARILLO, (r.x + 30, y + 6), negrita=True)
    y = texto_ajustado(sup, defn["condicion_victoria"], 18, C_BLANCO, r.x + 30, y + 28, r.w - 60)
    texto(sup, "EXPLICACIÓN MATEMÁTICA", 17, C_MAGENTA, (r.x + 30, y + 8), negrita=True)
    y += 32
    for linea in defn["explicacion"]:
        y = texto_ajustado(sup, "▸ " + linea, 17, C_GRIS, r.x + 36, y, r.w - 72, 1.15)
    if int(t * 2) % 2 == 0:
        texto(sup, "ENTER / ESPACIO para " + ("comenzar" if inicio else "continuar"), 22, C_VERDE, (r.centerx, r.bottom - 26), "center", negrita=True)


# ==========================================================================
# HUD y panel de transformaciones
# ==========================================================================
def _corazon(sup, c, r, color):
    pts = [(c[0], c[1] + r), (c[0] - r, c[1] - r * 0.1), (c[0] - r * 0.5, c[1] - r * 0.8), (c[0], c[1] - r * 0.3),
           (c[0] + r * 0.5, c[1] - r * 0.8), (c[0] + r, c[1] - r * 0.1)]
    pygame.draw.polygon(sup, color, pts)


def dibujar_hud(sup, partida, t):
    d = partida.defn
    panel(sup, (8, 8, ANCHO_JUEGO - 16, 50), alfa=185, radio=10)
    texto(sup, f"{d['id']}. {d['nombre']}", 20, C_CIAN, (20, 33), "midleft", negrita=True)
    for i in range(partida.VIDAS):
        _corazon(sup, (420 + i * 28, 33), 10, C_ROJO if i < partida.vidas else C_GRIS_OSC)
    pygame.draw.polygon(sup, C_AMARILLO, [(530, 22), (541, 33), (530, 44), (519, 33)])
    texto(sup, f"{partida.fragmentos}/{partida.total_fragmentos}", 20, C_BLANCO, (550, 33), "midleft", negrita=True)
    m, s = divmod(int(partida.tiempo), 60)
    texto(sup, f"{m:02d}:{s:02d}", 20, C_BLANCO, (615, 33), "midleft", negrita=True)
    p = partida.personaje
    px, py = geo.pixeles_a_unidades(p.centro, TILE)
    vx, vy = geo.pixeles_a_unidades(p.vel, TILE)
    texto(sup, f"P = ({px:5.2f}, {py:5.2f})", 17, C_VERDE, (700, 22), "midleft", mono=True)
    texto(sup, f"v = ({vx:5.2f}, {vy:5.2f}) u/s", 17, C_AMARILLO, (700, 44), "midleft", mono=True)
    # mensaje temporal
    if partida.t_mensaje > 0 and partida.mensaje:
        col = {"error": C_ROJO, "ok": C_VERDE}.get(partida.tipo_mensaje, C_BLANCO)
        r = texto(sup, partida.mensaje, 20, col, (ANCHO_JUEGO // 2, ALTO - 38), "center", negrita=True)
        panel(sup, r.inflate(28, 14), alfa=170, borde=col, radio=8, grosor=1)
        texto(sup, partida.mensaje, 20, col, (ANCHO_JUEGO // 2, ALTO - 38), "center", negrita=True)
    texto(sup, "F1 ayuda · ESC pausa", 14, C_GRIS, (ANCHO_JUEGO - 16, ALTO - 14), "bottomright")


def dibujar_vectores(sup, partida, cam):
    """Vector velocidad (amarillo) y vector de traslación (cian) sobre el mundo."""
    p = partida.personaje
    if not p.visible:
        return
    c = p.centro
    if abs(p.vel[0]) + abs(p.vel[1]) > 30:
        fin = (c[0] + p.vel[0] * 0.28, c[1] + p.vel[1] * 0.28)
        flecha(sup, C_AMARILLO, cam.a_pantalla(c), cam.a_pantalla(fin), 2, 9)
    prev = partida.vista_previa()
    if prev:
        col = C_CIAN if prev["valido"] else C_ROJO
        o, d = cam.a_pantalla(prev["origen"]), cam.a_pantalla(prev["destino"])
        if geo.distancia(o, d) > 6:
            linea_punteada(sup, col, o, d, 2, 10, 6)
            flecha(sup, col, geo.sumar(d, geo.multiplicar_escalar(-0.01, geo.restar(d, o))), d, 2, 11)
        pts = [cam.a_pantalla(v) for v in prev["vertices"]]
        ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        pygame.draw.polygon(ov, (*col, 60), pts)
        pygame.draw.polygon(ov, (*col, 230), pts, 2)
        sup.blit(ov, (0, 0))
        if partida.cola or (not partida.modo_comp):
            texto(sup, geo.formatear_punto(geo.pixeles_a_unidades(prev["destino"], TILE), 2), 15, col, (d[0] + 10, d[1] - 34), negrita=True, mono=True)


NOMBRES_TRANSF = [
    ("traslacion", "T", "Traslación"),
    ("rotacion", "Q/E", "Rotación"),
    ("reflexion", "F/G", "Reflexión"),
    ("escalamiento", "+/−", "Escalamiento"),
    ("cizallamiento", "H/V", "Cizallamiento"),
]


def dibujar_panel(sup, partida, t):
    x0 = ANCHO_JUEGO
    panel(sup, (x0, 0, ANCHO_PANEL, ALTO), radio=0, alfa=235, grosor=2)
    xi = x0 + 14
    texto(sup, "TRANSFORMACIONES", 20, C_AMARILLO, (x0 + ANCHO_PANEL // 2, 18), "center", negrita=True)
    texto(sup, "Objetivo:", 15, C_GRIS, (xi, 42))
    texto(sup, partida.nombre_objetivo + "  (TAB)", 16, C_MAGENTA if partida.objetivo_idx else C_CIAN, (xi + 66, 41), negrita=True)
    modo = "Composición" if partida.modo_comp else "Directo"
    texto(sup, "Modo:", 15, C_GRIS, (xi, 62))
    extra = "" if partida.composicion == "forzada" else ("  (C)" if partida.composicion else "")
    texto(sup, modo + extra, 16, C_VERDE if partida.modo_comp else C_BLANCO, (xi + 66, 61), negrita=True)
    texto(sup, f"Vector v = ({partida.vector[0]:g}, {partida.vector[1]:g})  [JL/KI]", 15, C_CIAN, (xi, 84), mono=True)
    texto(sup, f"Ángulo θ = {partida.paso_angulo}°  [Z]", 15, C_CIAN, (xi, 104), mono=True)
    y = 130
    for clave, tecla, nombre in NOMBRES_TRANSF:
        ok = clave in partida.permitidas
        col = C_BLANCO if ok else C_GRIS_OSC
        pygame.draw.rect(sup, C_PLATAFORMA_BORDE if ok else C_GRIS_OSC, (xi, y, 52, 20), 1, border_radius=4)
        texto(sup, tecla, 14, C_AMARILLO if ok else C_GRIS_OSC, (xi + 26, y + 10), "center", negrita=True)
        texto(sup, nombre + ("" if ok else "  (bloqueada)"), 15, col, (xi + 62, y + 10), "midleft")
        y += 24
    y += 6
    pygame.draw.line(sup, C_PLATAFORMA_BORDE, (xi, y), (x0 + ANCHO_PANEL - 14, y))
    y += 6
    # ---- última transformación ----
    u = partida.ultima
    texto(sup, "Última transformación", 15, C_AMARILLO, (xi, y), negrita=True)
    y += 20
    if u:
        texto(sup, f"{u['nombre']}  {u['etiqueta'] if not u['pasos'] else ''}", 15, C_BLANCO, (xi, y), negrita=True)
        y += 18
        for fila in geo.formatear_matriz(u["matriz"], 2):
            texto(sup, fila, 14, C_VERDE, (xi, y), mono=True)
            y += 16
        texto(sup, "antes   " + geo.formatear_punto(u["antes"]), 14, C_GRIS, (xi, y + 2), mono=True)
        texto(sup, "después " + geo.formatear_punto(u["despues"]), 14, C_GRIS, (xi, y + 20), mono=True)
        y += 42
        if u["pasos"]:
            texto_ajustado(sup, " → ".join(u["pasos"]), 14, C_CIAN, xi, y, ANCHO_PANEL - 28, 1.1, mono=True)
            y += 20
    else:
        texto(sup, "(aún ninguna)", 14, C_GRIS_OSC, (xi, y))
        y += 22
    y += 4
    pygame.draw.line(sup, C_PLATAFORMA_BORDE, (xi, y), (x0 + ANCHO_PANEL - 14, y))
    y += 6
    obj = partida.objetivo
    texto(sup, "Matriz de forma acumulada", 15, C_AMARILLO, (xi, y), negrita=True)
    y += 20
    for fila in geo.formatear_matriz(geo.limpiar(obj.forma), 2):
        texto(sup, fila, 14, C_VIOLETA, (xi, y), mono=True)
        y += 16
    cx, cy = geo.pixeles_a_unidades(obj.centro, TILE)
    texto(sup, f"θ acumulado ≈ {geo.angulo_de_matriz(obj.forma):.0f}°   det = {geo.determinante_lineal(obj.forma):.2f}", 13, C_GRIS, (xi, y + 2), mono=True)
    y += 26
    # ---- composición ----
    if partida.modo_comp:
        pygame.draw.line(sup, C_PLATAFORMA_BORDE, (xi, y), (x0 + ANCHO_PANEL - 14, y))
        y += 6
        texto(sup, "COLA (M = Mₙ·…·M₁)", 15, C_MAGENTA, (xi, y), negrita=True)
        y += 20
        if not partida.cola:
            texto_ajustado(sup, "Añade pasos con las teclas de transformación. ENTER ejecuta, RETROCESO borra.", 14, C_GRIS, xi, y, ANCHO_PANEL - 28, 1.1)
        else:
            for i, c in enumerate(partida.cola):
                texto(sup, f"{i + 1}. {c['etiqueta']}", 15, C_BLANCO, (xi, y), mono=True)
                y += 17
            info = partida.info_cola()
            for fila in geo.formatear_matriz(geo.limpiar(info["M"]), 2):
                texto(sup, fila, 13, C_VERDE, (xi, y + 2), mono=True)
                y += 15
            y += 6
            texto(sup, "Este orden  → " + geo.formatear_punto(info["destino"]), 14, C_VERDE, (xi, y), mono=True)
            texto(sup, "Orden inverso → " + geo.formatear_punto(info["destino_invertido"]), 14, C_NARANJA, (xi, y + 17), mono=True)
            texto(sup, "A·B ≠ B·A" if info["difieren"] else "A·B = B·A (aquí)", 15, C_AMARILLO if info["difieren"] else C_GRIS, (xi, y + 36), negrita=True)
