"""
motor_juego.py — Aplicación principal: bucle, máquina de estados y pantalla de juego.

Estados (pantallas): inicio, menu, seleccion, controles, juego, pausa, victoria,
derrota, demostracion. El bucle usa delta-time (dt acotado) y separa
actualización (lógica) de renderizado.
"""
import pygame

from audio import Audio
from camara import Camara
from config import *
from interfaz import (ANCHO_JUEGO, FondoGeometrico, Pantalla, PantallaControles, PantallaDerrota, PantallaInicio,
                      PantallaMenu, PantallaPausa, PantallaSeleccion, PantallaVictoria, Transicion, dibujar_briefing,
                      dibujar_hud, dibujar_panel, dibujar_vectores)
from demostracion import PantallaDemostracion
from niveles import NUM_NIVELES, obtener_nivel
from particulas import SistemaParticulas
from partida import Entrada, Partida
from utilidades import cargar_progreso, guardar_progreso

TECLAS_IZQ = (pygame.K_a, pygame.K_LEFT)
TECLAS_DER = (pygame.K_d, pygame.K_RIGHT)
TECLAS_SALTO = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)


class PantallaJuego(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.cam = Camara(ANCHO_JUEGO, ALTO)
        self.particulas = SistemaParticulas()
        self.briefing = False
        self._salto_pulsado = False
        self._salto_soltado = False

    def preparar(self, con_briefing=True):
        p = self.app.partida
        self.particulas = SistemaParticulas()
        self.briefing = con_briefing
        self._salto_pulsado = self._salto_soltado = False
        self.cam.centrar(p.personaje.centro, p.nivel.limites)

    # ------------------------------------------------------------------
    # Entrada
    # ------------------------------------------------------------------
    def eventos(self, ev):
        p = self.app.partida
        if ev.type == pygame.KEYUP:
            if ev.key in TECLAS_SALTO and not any(pygame.key.get_pressed()[k] for k in TECLAS_SALTO):
                self._salto_soltado = True
            return
        if ev.type != pygame.KEYDOWN:
            return
        k = ev.key
        if self.briefing:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.briefing = False
                self.app.sonido("seleccion")
            elif k == pygame.K_ESCAPE:
                self.briefing = False
            return
        mods = pygame.key.get_mods()
        shift = bool(mods & pygame.KMOD_SHIFT)
        if k == pygame.K_ESCAPE or k == pygame.K_p:
            self.app.pausar()
        elif k == pygame.K_r:
            self.app.reiniciar_nivel()
        elif k == pygame.K_F1:
            self.briefing = True
        elif k in TECLAS_SALTO:
            self._salto_pulsado = True
        elif k == pygame.K_t:
            p.trasladar()
        elif k == pygame.K_j:
            p.ajustar_vector(-1, 0)
        elif k == pygame.K_l:
            p.ajustar_vector(1, 0)
        elif k == pygame.K_i:
            p.ajustar_vector(0, 1)
        elif k == pygame.K_k:
            p.ajustar_vector(0, -1)
        elif k == pygame.K_q:
            p.rotar(-1)
        elif k == pygame.K_e:
            p.rotar(+1)
        elif k == pygame.K_z:
            p.ciclar_paso_angulo()
        elif k == pygame.K_f:
            p.reflejar("y", shift)
        elif k == pygame.K_g:
            p.reflejar("x", shift)
        elif k in (pygame.K_PLUS, pygame.K_KP_PLUS) or ev.unicode == "+":
            p.escalar(FACTOR_ESCALA, FACTOR_ESCALA)
        elif k in (pygame.K_MINUS, pygame.K_KP_MINUS) or ev.unicode == "-":
            p.escalar(1 / FACTOR_ESCALA, 1 / FACTOR_ESCALA)
        elif k == pygame.K_1:
            p.escalar(1 / FACTOR_ESCALA, 1.0)
        elif k == pygame.K_2:
            p.escalar(FACTOR_ESCALA, 1.0)
        elif k == pygame.K_3:
            p.escalar(1.0, 1 / FACTOR_ESCALA)
        elif k == pygame.K_4:
            p.escalar(1.0, FACTOR_ESCALA)
        elif k == pygame.K_h:
            p.cizallar(-PASO_CIZALLA if shift else PASO_CIZALLA, 0.0)
        elif k == pygame.K_v:
            p.cizallar(0.0, -PASO_CIZALLA if shift else PASO_CIZALLA)
        elif k == pygame.K_u:
            p.deshacer()
        elif k == pygame.K_TAB:
            p.ciclar_objetivo()
        elif k == pygame.K_c:
            p.alternar_composicion()
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            p.ejecutar_cola()
        elif k == pygame.K_BACKSPACE:
            p.borrar_ultimo_paso()

    # ------------------------------------------------------------------
    # Lógica
    # ------------------------------------------------------------------
    def actualizar(self, dt):
        super().actualizar(dt)
        p = self.app.partida
        if self.briefing:
            return
        teclas = pygame.key.get_pressed()
        entrada = Entrada(
            izquierda=any(teclas[k] for k in TECLAS_IZQ),
            derecha=any(teclas[k] for k in TECLAS_DER),
            salto_pulsado=self._salto_pulsado,
            salto_soltado=self._salto_soltado,
        )
        self._salto_pulsado = self._salto_soltado = False
        p.actualizar(dt, entrada)
        self._procesar_eventos(p)
        self.cam.seguir(p.personaje.centro, dt, p.nivel.limites)
        self.particulas.actualizar(dt)
        self.app.fondo.actualizar(dt)
        if p.estado == "victoria" and p.t_fin > 1.4:
            self.app.terminar_nivel(True)
        elif p.estado == "derrota" and p.t_fin > 1.2:
            self.app.terminar_nivel(False)

    def _procesar_eventos(self, p):
        pj = p.personaje
        for ev in p.eventos:
            n = ev[0]
            if n == "salto":
                self.app.sonido("salto")
                self.particulas.polvo((pj.centro[0], pj.centro[1] - 24))
            elif n == "aterrizaje":
                self.app.sonido("aterrizaje")
                self.particulas.polvo((pj.centro[0], pj.centro[1] - 24))
                if ev[1] > 700:
                    self.cam.sacudir(4, 0.15)
            elif n == "transformacion":
                self.app.sonido("transformacion")
                self.particulas.chispas(ev[1], C_CIAN)
            elif n == "bloqueado":
                self.app.sonido("bloqueado")
            elif n == "fragmento":
                self.app.sonido("fragmento")
                self.particulas.chispas(ev[1], C_AMARILLO)
            elif n == "checkpoint":
                self.app.sonido("checkpoint")
                self.particulas.chispas((ev[1][0], ev[1][1] + 40), C_VERDE)
            elif n == "muerte":
                self.app.sonido("muerte")
                self.particulas.explosion(ev[1], C_ROJO)
                self.particulas.explosion(ev[1], C_CIAN)
                self.cam.sacudir(10, 0.3)
            elif n == "victoria":
                self.app.sonido("victoria")
                self.particulas.confeti(pj.centro, [C_AMARILLO, C_MAGENTA, C_CIAN, C_VERDE])
            elif n == "derrota":
                self.app.sonido("derrota")
            elif n == "menu":
                self.app.sonido("menu")
        p.eventos = []

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def dibujar(self, sup):
        p = self.app.partida
        cam = self.cam
        self.app.fondo.dibujar(sup, cam.x, cam.y)
        sup.set_clip(pygame.Rect(0, 0, ANCHO_JUEGO, ALTO))
        p.nivel.dibujar(sup, cam, self.t, p.objetivo if p.objetivo_idx else None)
        if p.estado != "victoria":
            dibujar_vectores(sup, p, cam)
        p.personaje.dibujar(sup, cam, self.t)
        self.particulas.dibujar(sup, cam)
        sup.set_clip(None)
        dibujar_hud(sup, p, self.t)
        dibujar_panel(sup, p, self.t)
        if self.briefing:
            dibujar_briefing(sup, p.defn, self.t, inicio=(p.tiempo == 0.0))


# ==========================================================================
# Aplicación
# ==========================================================================
class Juego:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITULO)
        # Ventana real redimensionable + lienzo LÓGICO de ANCHO x ALTO donde se dibuja todo.
        self.pantalla_completa = False
        self._tam_ventana = self._tamano_inicial()
        self.pantalla_real = pygame.display.set_mode(self._tam_ventana, pygame.RESIZABLE)
        self.ventana = pygame.Surface((ANCHO, ALTO)).convert()
        self._escala = (1.0, 0, 0)          # (factor, desplazamiento x, desplazamiento y) de la última presentación
        self.reloj = pygame.time.Clock()
        self.audio = Audio()
        self.progreso = cargar_progreso()
        self.fondo = FondoGeometrico()
        self.transicion = Transicion()
        self.partida = None
        self.nivel_actual = 1
        self.corriendo = True
        self.retorno = "menu"
        self.pantallas = {
            "inicio": PantallaInicio(self), "menu": PantallaMenu(self), "seleccion": PantallaSeleccion(self),
            "controles": PantallaControles(self), "juego": PantallaJuego(self), "pausa": PantallaPausa(self),
            "victoria": PantallaVictoria(self), "derrota": PantallaDerrota(self), "demostracion": PantallaDemostracion(self),
        }
        self.nombre_actual = "inicio"
        self.actual = self.pantallas["inicio"]
        self.actual.al_entrar()

    # ---- ventana adaptativa ---------------------------------------------
    @staticmethod
    def _tamano_inicial():
        """Mayor ventana 16:9 que cabe en ~90 % del escritorio (mínimo 960x540)."""
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:
            return (ANCHO, ALTO)
        k = min(0.9 * dw / ANCHO, 0.9 * dh / ALTO, 1.5)
        k = max(k, 960 / ANCHO)
        return (int(ANCHO * k), int(ALTO * k))

    def alternar_pantalla_completa(self):
        self.pantalla_completa = not self.pantalla_completa
        if self.pantalla_completa:
            self._tam_ventana = self.pantalla_real.get_size()
            self.pantalla_real = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.pantalla_real = pygame.display.set_mode(self._tam_ventana, pygame.RESIZABLE)

    def _presentar(self):
        """Escala el lienzo lógico a la ventana conservando la proporción (barras negras si hace falta)."""
        w, h = self.pantalla_real.get_size()
        k = min(w / ANCHO, h / ALTO)
        tw, th = max(1, int(ANCHO * k)), max(1, int(ALTO * k))
        ox, oy = (w - tw) // 2, (h - th) // 2
        self._escala = (k, ox, oy)
        if (tw, th) != (w, h):
            self.pantalla_real.fill((0, 0, 0))
        if (tw, th) == (ANCHO, ALTO):
            self.pantalla_real.blit(self.ventana, (ox, oy))
        else:
            self.pantalla_real.blit(pygame.transform.smoothscale(self.ventana, (tw, th)), (ox, oy))
        pygame.display.flip()

    def _a_logico(self, pos):
        """Posición del ratón en la ventana real -> coordenadas del lienzo lógico."""
        k, ox, oy = self._escala
        return (int((pos[0] - ox) / k), int((pos[1] - oy) / k))

    # ---- servicios ------------------------------------------------------
    def sonido(self, nombre):
        self.audio.reproducir(nombre)

    def salir(self):
        self.corriendo = False

    # ---- navegación -----------------------------------------------------
    def _cambiar(self, nombre):
        self.nombre_actual = nombre
        self.actual = self.pantallas[nombre]
        self.actual.al_entrar()

    def ir_a(self, nombre, recordar=False):
        if recordar:
            self.retorno = self.nombre_actual
        elif nombre == "controles":
            self.retorno = "menu"
        self.transicion.iniciar(lambda: self._cambiar(nombre))

    def volver(self):
        destino = self.retorno or "menu"
        self.retorno = "menu"
        self.transicion.iniciar(lambda: self._cambiar(destino))

    def iniciar_nivel(self, numero, con_briefing=True):
        def hacer():
            self.nivel_actual = numero
            self.partida = Partida(obtener_nivel(numero))
            self.pantallas["juego"].preparar(con_briefing)
            self._cambiar("juego")
        self.transicion.iniciar(hacer)

    def reiniciar_nivel(self):
        self.iniciar_nivel(self.nivel_actual, con_briefing=False)

    def pausar(self):
        self._cambiar("pausa")

    def reanudar(self):
        self.nombre_actual = "juego"
        self.actual = self.pantallas["juego"]

    def ver_briefing(self):
        self.pantallas["juego"].briefing = True
        self.reanudar()

    def terminar_nivel(self, victoria):
        p = self.partida
        if victoria:
            n = p.defn["id"]
            prog = self.progreso
            prog["estrellas"][str(n)] = max(prog["estrellas"].get(str(n), 0), p.estrellas)
            prog["puntaje"][str(n)] = max(prog["puntaje"].get(str(n), 0), p.puntaje)
            if n < NUM_NIVELES:
                prog["desbloqueado"] = max(prog["desbloqueado"], n + 1)
            guardar_progreso(prog)
        self._cambiar("victoria" if victoria else "derrota")

    # ---- bucle ----------------------------------------------------------
    def paso(self, dt):
        """Un cuadro completo: eventos, lógica y dibujo."""
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.corriendo = False
            elif ev.type == pygame.KEYDOWN and (ev.key == pygame.K_F11 or (ev.key == pygame.K_RETURN and ev.mod & pygame.KMOD_ALT)):
                self.alternar_pantalla_completa()
            elif not self.transicion.activa:
                if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                    datos = dict(ev.dict)
                    datos["pos"] = self._a_logico(ev.pos)
                    ev = pygame.event.Event(ev.type, datos)
                self.actual.eventos(ev)
        self.actual.actualizar(dt)
        if self.nombre_actual != "juego":
            self.fondo.actualizar(dt)
        self.transicion.actualizar(dt)
        self.actual.dibujar(self.ventana)
        self.transicion.dibujar(self.ventana)
        self._presentar()

    def ejecutar(self, max_cuadros=None):
        cuadros = 0
        while self.corriendo:
            dt = min(self.reloj.tick(FPS) / 1000.0, DT_MAX)
            self.paso(dt)
            cuadros += 1
            if max_cuadros is not None and cuadros >= max_cuadros:
                break
        pygame.quit()
