"""
demostracion.py — Modo educativo: laboratorio de transformaciones y comparación de órdenes.

Página 1 (Laboratorio): aplica transformaciones al triángulo A(1,1) B(3,1) C(2,3),
  compara original y transformado, muestra vértices, coordenadas, vectores de
  desplazamiento y matrices.
Página 2 (Orden): compara  T·R  frente a  R·T  con el punto P = (1, 0)
  (rotación de 90° y traslación (2, 0)) y con el triángulo.

TODOS los números salen de geometria.py: no hay resultados escritos "a mano".
"""
import math

import pygame

import geometria as geo
from config import *
from interfaz import Pantalla, velo
from utilidades import flecha, linea_punteada, mezclar, panel, texto, texto_ajustado

TRIANGULO = [(1.0, 1.0), (3.0, 1.0), (2.0, 3.0)]
ETIQUETAS = ["A", "B", "C"]
PUNTO_P = (1.0, 0.0)

ORIGEN = (400, 420)       # píxel de pantalla donde cae el punto cartesiano (0, 0)
ESCALA = 48               # píxeles por unidad


def calcular_comparacion_orden(punto, theta_grados, a, b):
    """
    Devuelve los resultados de aplicar R(θ) y T(a,b) en los dos órdenes, con vectores columna.
      'rotar_y_trasladar'  = T · R · P   (primero R, después T)
      'trasladar_y_rotar'  = R · T · P   (primero T, después R)
    """
    R = geo.matriz_rotacion_grados(theta_grados)
    T = geo.matriz_traslacion(a, b)
    TR = geo.componer(T, R)
    RT = geo.componer(R, T)
    return {
        "R": R, "T": T, "TR": TR, "RT": RT,
        "intermedio_RT": geo.aplicar_matriz(R, punto),            # tras rotar
        "final_TR": geo.aplicar_matriz(TR, punto),
        "intermedio_TR": geo.aplicar_matriz(T, punto),            # tras trasladar
        "final_RT": geo.aplicar_matriz(RT, punto),
        "iguales": geo.matrices_casi_iguales(TR, RT, 1e-9),
    }


class PantallaDemostracion(Pantalla):
    PARAMS = [("a", "a (traslación x)", 0.5, -6, 6), ("b", "b (traslación y)", 0.5, -6, 6),
              ("theta", "θ (grados)", 15, -360, 360), ("sx", "sx", 0.25, -4, 4), ("sy", "sy", 0.25, -4, 4),
              ("kx", "kx (cizalla)", 0.25, -3, 3), ("ky", "ky (cizalla)", 0.25, -3, 3)]

    def __init__(self, app):
        super().__init__(app)
        self.reiniciar()

    def al_entrar(self):
        super().al_entrar()
        self.reiniciar()

    def reiniciar(self):
        self.valores = {"a": 2.0, "b": 0.0, "theta": 90.0, "sx": 2.0, "sy": 1.0, "kx": 0.5, "ky": 0.0}
        self.ops = []                 # [(etiqueta, matriz)]
        self.sel = 0
        self.pagina = 0
        self.ver_vectores = True
        self.ver_coords = True
        self.ver_matrices = True
        self.alrededor_centro = False
        self.aviso = ""

    # ------------------------------------------------------------------
    @property
    def matriz_total(self):
        """M = Mn · … · M1 (la primera operación aplicada es la de la derecha)."""
        return geo.componer(*[m for _, m in reversed(self.ops)]) if self.ops else geo.identidad()

    @property
    def triangulo_transformado(self):
        return geo.transformar_puntos(self.matriz_total, TRIANGULO)

    def aplicar(self, clave):
        v = self.valores
        if clave == "T":
            M, et = geo.matriz_traslacion(v["a"], v["b"]), f"T({v['a']:g},{v['b']:g})"
        elif clave == "R":
            M, et = geo.matriz_rotacion_grados(v["theta"]), f"R({v['theta']:g}°)"
        elif clave == "Fx":
            M, et = geo.matriz_reflexion_x(), "Fx"
        elif clave == "Fy":
            M, et = geo.matriz_reflexion_y(), "Fy"
        elif clave == "S":
            M, et = geo.matriz_escalamiento(v["sx"], v["sy"]), f"S({v['sx']:g},{v['sy']:g})"
        else:
            M, et = geo.matriz_cizallamiento(v["kx"], v["ky"]), f"H({v['kx']:g},{v['ky']:g})"
        if self.alrededor_centro and clave != "T":
            c = geo.centroide(self.triangulo_transformado)
            M = geo.alrededor_de(M, c)
            et += f"@({c[0]:.1f},{c[1]:.1f})"
        if len(self.ops) >= 8:
            self.aviso = "Máximo 8 operaciones: pulsa U para deshacer o R para reiniciar"
            return
        self.ops.append((et, M))
        self.app.sonido("transformacion")
        self.aviso = ""

    # ------------------------------------------------------------------
    def eventos(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        k = ev.key
        if k == pygame.K_ESCAPE:
            self.app.ir_a("menu")
        elif k in (pygame.K_TAB, pygame.K_o):
            self.pagina = 1 - self.pagina
            self.app.sonido("menu")
        elif k == pygame.K_UP:
            self.sel = (self.sel - 1) % len(self.PARAMS)
        elif k == pygame.K_DOWN:
            self.sel = (self.sel + 1) % len(self.PARAMS)
        elif k in (pygame.K_LEFT, pygame.K_RIGHT):
            clave, _, paso, lo, hi = self.PARAMS[self.sel]
            d = 1 if k == pygame.K_RIGHT else -1
            self.valores[clave] = round(max(lo, min(hi, self.valores[clave] + d * paso)), 4)
        elif self.pagina == 0:
            if k == pygame.K_1: self.aplicar("T")
            elif k == pygame.K_2: self.aplicar("R")
            elif k == pygame.K_3: self.aplicar("Fx")
            elif k == pygame.K_4: self.aplicar("Fy")
            elif k == pygame.K_5: self.aplicar("S")
            elif k == pygame.K_6: self.aplicar("H")
            elif k == pygame.K_u and self.ops: self.ops.pop()
            elif k == pygame.K_v: self.ver_vectores = not self.ver_vectores
            elif k == pygame.K_c: self.ver_coords = not self.ver_coords
            elif k == pygame.K_m: self.ver_matrices = not self.ver_matrices
            elif k == pygame.K_b: self.alrededor_centro = not self.alrededor_centro
        if k == pygame.K_r:
            self.reiniciar_conservando_pagina()

    def reiniciar_conservando_pagina(self):
        pag = self.pagina
        self.reiniciar()
        self.pagina = pag
        self.app.sonido("menu")

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def _p(self, p):
        return geo.cartesiano_a_pantalla(p, ORIGEN, ESCALA)

    def _cuadricula(self, sup):
        area = pygame.Rect(20, 70, 760, ALTO - 100)
        pygame.draw.rect(sup, (10, 14, 36), area, border_radius=10)
        clip = sup.get_clip()
        sup.set_clip(area)
        for u in range(-12, 13):
            col = C_PLATAFORMA_BORDE if u == 0 else mezclar(C_FONDO_ARRIBA, C_PLATAFORMA_BORDE, 0.35)
            x = ORIGEN[0] + u * ESCALA
            y = ORIGEN[1] - u * ESCALA
            pygame.draw.line(sup, col, (x, area.top), (x, area.bottom), 2 if u == 0 else 1)
            pygame.draw.line(sup, col, (area.left, y), (area.right, y), 2 if u == 0 else 1)
            if u != 0 and area.left < x < area.right:
                texto(sup, str(u), 13, C_GRIS, (x, ORIGEN[1] + 4), "midtop")
            if u != 0 and area.top < y < area.bottom:
                texto(sup, str(u), 13, C_GRIS, (ORIGEN[0] - 5, y), "midright")
        texto(sup, "x", 18, C_CIAN, (area.right - 14, ORIGEN[1] - 14), "center", negrita=True)
        texto(sup, "y", 18, C_CIAN, (ORIGEN[0] + 12, area.top + 12), "center", negrita=True)
        sup.set_clip(clip)
        return area

    def _poligono(self, sup, pts, color, etiquetas, sufijo="", relleno=True, punteado=False, debajo=False):
        ps = [self._p(p) for p in pts]
        if relleno:
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            pygame.draw.polygon(ov, (*color, 55), ps)
            sup.blit(ov, (0, 0))
        if punteado:
            for i in range(len(ps)):
                linea_punteada(sup, color, ps[i], ps[(i + 1) % len(ps)], 2, 9, 6)
        else:
            pygame.draw.polygon(sup, color, ps, 3)
        for i, (p, s) in enumerate(zip(pts, ps)):
            pygame.draw.circle(sup, C_BLANCO, (int(s[0]), int(s[1])), 5)
            pygame.draw.circle(sup, color, (int(s[0]), int(s[1])), 5, 2)
            txt = etiquetas[i] + sufijo
            if self.ver_coords:
                txt += geo.formatear_punto(p, 2)
            texto(sup, txt, 15, color, (s[0] + 8, s[1] + (6 if debajo else -20)), negrita=True)

    def dibujar(self, sup):
        self.app.fondo.dibujar(sup)
        texto(sup, "MODO DEMOSTRACIÓN GEOMÉTRICA", 30, C_BLANCO, (30, 20), negrita=True)
        texto(sup, "[TAB] " + ("Laboratorio" if self.pagina == 0 else "Orden de composición"), 18, C_AMARILLO, (ANCHO - 30, 28), "topright", negrita=True)
        area = self._cuadricula(sup)
        clip = sup.get_clip()
        sup.set_clip(area)
        if self.pagina == 0:
            self._dibujar_laboratorio(sup)
        else:
            self._dibujar_orden(sup)
        sup.set_clip(clip)
        self._panel_derecho(sup)
        texto(sup, "ESC menú · R reiniciar · ↑↓ elegir parámetro · ←→ cambiarlo", 15, C_GRIS, (30, ALTO - 24))

    # --- Página 1 -------------------------------------------------------
    def _dibujar_laboratorio(self, sup):
        orig = TRIANGULO
        trans = self.triangulo_transformado
        self._poligono(sup, orig, C_GRIS, ETIQUETAS, "", True, True)
        if self.ver_vectores and self.ops:
            for p, q in zip(orig, trans):
                if geo.distancia(p, q) > 1e-6:
                    flecha(sup, C_MAGENTA, self._p(p), self._p(q), 2, 9)
        self._poligono(sup, trans, C_CIAN, ETIQUETAS, "'", debajo=True)

    # --- Página 2 -------------------------------------------------------
    def _dibujar_orden(self, sup):
        v = self.valores
        c = calcular_comparacion_orden(PUNTO_P, v["theta"], v["a"], v["b"])
        t1 = geo.transformar_puntos(c["TR"], TRIANGULO)
        t2 = geo.transformar_puntos(c["RT"], TRIANGULO)
        ps = [self._p(p) for p in TRIANGULO]
        for i in range(3):
            linea_punteada(sup, C_GRIS, ps[i], ps[(i + 1) % 3], 2, 9, 6)
        for pts, col in ((t1, C_VERDE), (t2, C_NARANJA)):
            pp = [self._p(p) for p in pts]
            ov = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            pygame.draw.polygon(ov, (*col, 45), pp)
            sup.blit(ov, (0, 0))
            pygame.draw.polygon(sup, col, pp, 3)
        P = self._p(PUNTO_P)
        for pts, col, inter, fin in ((None, C_VERDE, c["intermedio_RT"], c["final_TR"]),
                                      (None, C_NARANJA, c["intermedio_TR"], c["final_RT"])):
            linea_punteada(sup, col, P, self._p(inter), 2, 8, 5)
            flecha(sup, col, self._p(inter), self._p(fin), 3, 11)
            pygame.draw.circle(sup, col, (int(self._p(inter)[0]), int(self._p(inter)[1])), 5, 2)
            pygame.draw.circle(sup, col, (int(self._p(fin)[0]), int(self._p(fin)[1])), 7)
        pygame.draw.circle(sup, C_BLANCO, (int(P[0]), int(P[1])), 7)
        texto(sup, "P" + geo.formatear_punto(PUNTO_P), 16, C_BLANCO, (P[0] - 6, P[1] + 12), "topright", negrita=True)
        f1, f2 = self._p(c["final_TR"]), self._p(c["final_RT"])
        texto(sup, "T·R·P = " + geo.formatear_punto(c["final_TR"]), 16, C_VERDE, (f1[0] + 10, f1[1] - 24), negrita=True)
        texto(sup, "R·T·P = " + geo.formatear_punto(c["final_RT"]), 16, C_NARANJA, (f2[0] + 10, f2[1] - 24), negrita=True)

    # --- Panel derecho --------------------------------------------------
    def _panel_derecho(self, sup):
        x0 = 800
        panel(sup, (x0, 70, ANCHO - x0 - 20, ALTO - 100), alfa=235)
        xi, y = x0 + 16, 82
        texto(sup, "Parámetros", 18, C_AMARILLO, (xi, y), negrita=True)
        y += 24
        activos = self.PARAMS if self.pagina == 0 else self.PARAMS[:3]
        for i, (clave, nombre, *_r) in enumerate(self.PARAMS):
            if self.pagina == 1 and i > 2:
                break
            sel = i == self.sel
            if self.pagina == 1 and self.sel > 2:
                sel = False
            col = C_CIAN if sel else C_GRIS
            texto(sup, ("▶ " if sel else "  ") + f"{nombre:<18}{self.valores[clave]:>7g}", 15, col, (xi, y), mono=True)
            y += 19
        y += 6
        if self.pagina == 0:
            self._panel_lab(sup, xi, y)
        else:
            self._panel_orden(sup, xi, y)

    def _panel_lab(self, sup, xi, y):
        texto(sup, "1 T   2 R   3 Fx   4 Fy   5 S   6 H", 15, C_AMARILLO, (xi, y), mono=True, negrita=True)
        y += 19
        texto(sup, f"U deshacer · V vectores · C coord. · M matrices", 13, C_GRIS, (xi, y), mono=True)
        y += 17
        texto(sup, f"B: transformar alrededor del centroide: {'SÍ' if self.alrededor_centro else 'NO'}", 13, C_GRIS, (xi, y), mono=True)
        y += 24
        texto(sup, "Operaciones (1ª = derecha):", 15, C_MAGENTA, (xi, y), negrita=True)
        y += 19
        if self.ops:
            texto_ajustado(sup, " → ".join(e for e, _ in self.ops), 14, C_BLANCO, xi, y, 440 - 32, 1.1, mono=True)
            y += 38
        else:
            texto(sup, "(ninguna: figura original)", 14, C_GRIS, (xi, y), mono=True)
            y += 22
        if self.ver_matrices:
            texto(sup, "M = Mₙ · … · M₁", 15, C_VERDE, (xi, y), negrita=True)
            y += 20
            for fila in geo.formatear_matriz(geo.limpiar(self.matriz_total), 3):
                texto(sup, fila, 15, C_VERDE, (xi, y), mono=True)
                y += 18
            y += 4
            texto(sup, f"det M = {geo.determinante_lineal(self.matriz_total):.3f}  (factor de área)", 14, C_GRIS, (xi, y), mono=True)
            y += 24
        texto(sup, "Vértices  original → transformado", 15, C_CIAN, (xi, y), negrita=True)
        y += 20
        for e, p, q in zip(ETIQUETAS, TRIANGULO, self.triangulo_transformado):
            texto(sup, f"{e}{geo.formatear_punto(p)} → {e}'{geo.formatear_punto(q, 2)}", 14, C_BLANCO, (xi, y), mono=True)
            y += 18
        a0 = abs(geo.area_con_signo(TRIANGULO))
        a1 = abs(geo.area_con_signo(self.triangulo_transformado))
        texto(sup, f"Área: {a0:g} → {a1:.3g}", 14, C_GRIS, (xi, y + 4), mono=True)
        if self.aviso:
            texto_ajustado(sup, self.aviso, 14, C_ROJO, xi, y + 28, 400 - 32, 1.1)

    def _panel_orden(self, sup, xi, y):
        v = self.valores
        c = calcular_comparacion_orden(PUNTO_P, v["theta"], v["a"], v["b"])
        texto(sup, f"P = {geo.formatear_punto(PUNTO_P)}   R = R({v['theta']:g}°)   T = T({v['a']:g},{v['b']:g})", 14, C_BLANCO, (xi, y), mono=True)
        y += 26
        for titulo, clave, col, fin, interm in (("Rotar y luego trasladar:  T · R", "TR", C_VERDE, c["final_TR"], c["intermedio_RT"]),
                                                  ("Trasladar y luego rotar:  R · T", "RT", C_NARANJA, c["final_RT"], c["intermedio_TR"])):
            texto(sup, titulo, 15, col, (xi, y), negrita=True)
            y += 20
            for fila in geo.formatear_matriz(geo.limpiar(c[clave]), 2):
                texto(sup, fila, 14, col, (xi, y), mono=True)
                y += 16
            texto(sup, f"intermedio {geo.formatear_punto(interm)} → final {geo.formatear_punto(fin)}", 14, col, (xi, y + 2), mono=True)
            y += 30
        if c["iguales"]:
            texto(sup, "Con estos valores T·R = R·T (conmutan)", 15, C_AMARILLO, (xi, y), negrita=True)
        else:
            texto(sup, "T·R  ≠  R·T : el orden importa", 17, C_AMARILLO, (xi, y), negrita=True)
        y += 28
        texto_ajustado(sup, "La rotación es respecto al origen (punto fijo). Si primero trasladas, el punto queda más lejos del centro de giro y, "
                            "al rotar, describe un círculo mayor. Por eso las posiciones finales difieren.", 14, C_GRIS, xi, y, 400 - 32, 1.12)
