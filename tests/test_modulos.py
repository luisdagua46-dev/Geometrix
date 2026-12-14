"""Pruebas de integración: importación de módulos, navegación de pantallas, modo demostración y progreso."""
import importlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
_tmp = tempfile.mkdtemp()
os.environ["GEOMETRIX_PROGRESO"] = os.path.join(_tmp, "progreso.json")

import pygame

import geometria as geo
import niveles
from config import *

MODULOS = ["config", "geometria", "transformable", "personaje", "nivel", "niveles", "partida", "camara", "particulas",
           "audio", "utilidades", "interfaz", "demostracion", "motor_juego", "main"]


class Teclas:
    """Sustituto de pygame.key.get_pressed() (con el driver 'dummy' no hay teclado real)."""
    def __init__(self, *activas):
        self.activas = set(activas)

    def __getitem__(self, k):
        return k in self.activas


def tecla(k, unicode=""):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=unicode, mod=0))


class TestImportaciones(unittest.TestCase):
    def test_todos_los_modulos_se_importan(self):
        for m in MODULOS:
            with self.subTest(modulo=m):
                importlib.import_module(m)

    def test_geometria_no_depende_de_pygame(self):
        src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "geometria.py"), encoding="utf-8").read()
        self.assertNotIn("pygame", src)


class TestAplicacion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from motor_juego import Juego
        cls.Juego = Juego

    def setUp(self):
        import motor_juego
        self.mj = motor_juego
        self.orig = pygame.key.get_pressed
        pygame.key.get_pressed = lambda: Teclas()
        self.j = self.Juego()

    def tearDown(self):
        pygame.key.get_pressed = self.orig
        self.mj.pygame.key.get_pressed = self.orig

    def avanzar(self, n=30):
        for _ in range(n):
            self.j.paso(1 / 60)

    def test_navegacion_completa_de_menus(self):
        j = self.j
        self.assertEqual(j.nombre_actual, "inicio")
        tecla(pygame.K_RETURN); self.avanzar()
        self.assertEqual(j.nombre_actual, "menu")
        tecla(pygame.K_RETURN); self.avanzar()                  # JUGAR
        self.assertEqual(j.nombre_actual, "seleccion")
        tecla(pygame.K_ESCAPE); self.avanzar()
        self.assertEqual(j.nombre_actual, "menu")
        tecla(pygame.K_DOWN); tecla(pygame.K_RETURN); self.avanzar()     # MODO DEMOSTRACIÓN
        self.assertEqual(j.nombre_actual, "demostracion")
        tecla(pygame.K_ESCAPE); self.avanzar()
        self.assertEqual(j.nombre_actual, "menu")
        tecla(pygame.K_DOWN); tecla(pygame.K_RETURN); self.avanzar()   # CONTROLES (el cursor conserva su posición: 1 -> 2)
        self.assertEqual(j.nombre_actual, "controles")
        tecla(pygame.K_ESCAPE); self.avanzar()
        self.assertEqual(j.nombre_actual, "menu")

    def test_boton_sonido_y_salir(self):
        j = self.j
        j._cambiar("menu")
        m = j.pantallas["menu"].menu
        m.indice = 3
        tecla(pygame.K_RETURN); self.avanzar(2)
        self.assertIn("NO", m.botones[3].etiqueta)
        m.indice = 4
        tecla(pygame.K_RETURN); self.avanzar(2)
        self.assertFalse(j.corriendo)

    def test_iniciar_nivel_briefing_pausa_y_reinicio(self):
        j = self.j
        j.iniciar_nivel(1); self.avanzar()
        self.assertEqual(j.nombre_actual, "juego")
        juego = j.pantallas["juego"]
        self.assertTrue(juego.briefing)
        t0 = j.partida.tiempo
        self.avanzar(10)
        self.assertEqual(j.partida.tiempo, t0)                  # el briefing pausa la lógica
        tecla(pygame.K_RETURN); self.avanzar(5)
        self.assertFalse(juego.briefing)
        self.avanzar(30)
        self.assertGreater(j.partida.tiempo, t0)
        tecla(pygame.K_ESCAPE); self.avanzar(2)
        self.assertEqual(j.nombre_actual, "pausa")
        tecla(pygame.K_ESCAPE); self.avanzar(2)
        self.assertEqual(j.nombre_actual, "juego")
        pygame.key.get_pressed = lambda: Teclas(pygame.K_d)
        self.avanzar(60)
        self.assertGreater(j.partida.personaje.centro[0], 3 * TILE + 100)    # se movió con la tecla D
        pygame.key.get_pressed = lambda: Teclas()
        tecla(pygame.K_r); self.avanzar(30)                     # reiniciar
        self.assertAlmostEqual(j.partida.personaje.centro[0], j.partida.nivel.spawn[0], delta=2)
        self.assertEqual(j.nombre_actual, "juego")

    def test_las_teclas_aplican_transformaciones_en_el_juego(self):
        j = self.j
        j.iniciar_nivel(8, con_briefing=False); self.avanzar(30)
        p = j.partida
        self.avanzar(40)
        w0, h0 = p.personaje.dimensiones()
        tecla(pygame.K_e); self.avanzar(3)                       # rotar +90°
        w1, h1 = p.personaje.dimensiones()
        self.assertAlmostEqual(w1, h0, delta=0.1)
        tecla(pygame.K_u); self.avanzar(3)                       # deshacer
        self.assertAlmostEqual(p.personaje.dimensiones()[0], w0, delta=0.1)
        tecla(pygame.K_t); self.avanzar(3)                       # traslación (vector (3,0))
        self.assertGreater(p.personaje.centro[0], 2.5 * TILE + 2 * TILE)
        tecla(pygame.K_PLUS, "+"); self.avanzar(3)
        self.assertGreater(p.personaje.dimensiones()[1], 52)
        tecla(pygame.K_c); self.avanzar(3)
        self.assertTrue(p.modo_comp)

    def test_victoria_guarda_progreso_y_desbloquea(self):
        j = self.j
        j.progreso = {"desbloqueado": 1, "estrellas": {}, "puntaje": {}}
        j.iniciar_nivel(1, con_briefing=False); self.avanzar(30)
        p = j.partida
        p._ganar()
        self.avanzar(100)
        self.assertEqual(j.nombre_actual, "victoria")
        self.assertEqual(j.progreso["desbloqueado"], 2)
        self.assertTrue(os.path.exists(os.environ["GEOMETRIX_PROGRESO"]))
        import utilidades
        self.assertEqual(utilidades.cargar_progreso()["desbloqueado"], 2)
        self.avanzar(30)                                          # la pantalla de victoria se dibuja sin errores

    def test_derrota_muestra_pantalla(self):
        j = self.j
        j.iniciar_nivel(1, con_briefing=False); self.avanzar(30)
        p = j.partida
        for i in range(3):
            p._morir("prueba")
            if i < 2:
                p.estado = "jugando"          # saltamos la espera de reaparición; la tercera muerte deja 0 vidas
        self.assertEqual(p.estado, "derrota")
        self.avanzar(100)
        self.assertEqual(j.nombre_actual, "derrota")
        self.avanzar(20)

    def test_nivel_bloqueado_no_se_puede_iniciar(self):
        j = self.j
        j.progreso = {"desbloqueado": 1, "estrellas": {}, "puntaje": {}}
        j._cambiar("seleccion")
        j.pantallas["seleccion"].sel = 5
        tecla(pygame.K_RETURN); self.avanzar(30)
        self.assertEqual(j.nombre_actual, "seleccion")

    def test_dibujar_todos_los_niveles_sin_errores(self):
        j = self.j
        for n in range(1, 9):
            j.iniciar_nivel(n, con_briefing=(n % 2 == 0)); self.avanzar(25)
            self.assertEqual(j.nombre_actual, "juego")

    def test_ventana_redimensionable_y_escalado(self):
        j = self.j
        for tam in [(1280, 720), (960, 540), (1920, 1080), (800, 800), (1600, 600)]:
            j.pantalla_real = pygame.display.set_mode(tam, pygame.RESIZABLE)
            self.avanzar(2)
            k, ox, oy = j._escala
            self.assertAlmostEqual(k, min(tam[0] / ANCHO, tam[1] / ALTO), delta=1e-9)
            # el lienzo escalado queda centrado y dentro de la ventana
            self.assertGreaterEqual(ox, 0); self.assertGreaterEqual(oy, 0)
            self.assertLessEqual(ox + ANCHO * k, tam[0] + 1); self.assertLessEqual(oy + ALTO * k, tam[1] + 1)
            # el centro del lienzo lógico corresponde al centro de la ventana real
            c = j._a_logico((tam[0] // 2, tam[1] // 2))
            self.assertAlmostEqual(c[0], ANCHO / 2, delta=2); self.assertAlmostEqual(c[1], ALTO / 2, delta=2)

    def test_el_raton_funciona_con_la_ventana_escalada(self):
        j = self.j
        j.pantalla_real = pygame.display.set_mode((1920, 1080), pygame.RESIZABLE)
        j._cambiar("menu"); self.avanzar(3)
        boton = j.pantallas["menu"].menu.botones[1]            # MODO DEMOSTRACIÓN
        k, ox, oy = j._escala
        real = (int(ox + boton.rect.centerx * k), int(oy + boton.rect.centery * k))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=real, button=1))
        self.avanzar(30)
        self.assertEqual(j.nombre_actual, "demostracion")

    def test_pantalla_completa_alterna(self):
        j = self.j
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11, unicode="", mod=0))
        self.avanzar(3)
        self.assertTrue(j.pantalla_completa)
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11, unicode="", mod=0))
        self.avanzar(3)
        self.assertFalse(j.pantalla_completa)

    def test_sin_audio_el_juego_funciona(self):
        from audio import Audio
        a = Audio.__new__(Audio)
        a.habilitado, a.sonidos, a.volumen = False, {}, 0.6
        a.reproducir("salto")                                     # no lanza excepción
        self.j.audio = a
        self.j.sonido("victoria")


class TestDemostracion(unittest.TestCase):
    def test_ejemplo_del_enunciado_con_el_motor_geometrico(self):
        from demostracion import PUNTO_P, calcular_comparacion_orden
        c = calcular_comparacion_orden(PUNTO_P, 90, 2, 0)
        self.assertAlmostEqual(c["final_TR"][0], 2, delta=1e-9)
        self.assertAlmostEqual(c["final_TR"][1], 1, delta=1e-9)
        self.assertAlmostEqual(c["final_RT"][0], 0, delta=1e-9)
        self.assertAlmostEqual(c["final_RT"][1], 3, delta=1e-9)
        self.assertFalse(c["iguales"])

    def test_conmutan_cuando_corresponde(self):
        from demostracion import PUNTO_P, calcular_comparacion_orden
        c = calcular_comparacion_orden(PUNTO_P, 0, 2, 0)          # rotación nula: T·R = R·T
        self.assertTrue(c["iguales"])

    def test_laboratorio_triangulo(self):
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        from motor_juego import Juego
        j = Juego()
        d = j.pantallas["demostracion"]
        d.reiniciar()
        self.assertEqual(d.triangulo_transformado, [(1.0, 1.0), (3.0, 1.0), (2.0, 3.0)])      # sin operaciones: figura original
        d.aplicar("T")                                            # T(2,0)
        for p, q in zip(d.triangulo_transformado, [(3, 1), (5, 1), (4, 3)]):
            self.assertAlmostEqual(p[0], q[0], delta=1e-9); self.assertAlmostEqual(p[1], q[1], delta=1e-9)
        d.reiniciar()
        d.valores["theta"] = 90
        d.aplicar("R")
        for p, q in zip(d.triangulo_transformado, [(-1, 1), (-1, 3), (-3, 2)]):
            self.assertAlmostEqual(p[0], q[0], delta=1e-9); self.assertAlmostEqual(p[1], q[1], delta=1e-9)
        d.aplicar("T")                                            # R luego T: composición en el orden correcto
        for p, q in zip(d.triangulo_transformado, [(1, 1), (1, 3), (-1, 2)]):
            self.assertAlmostEqual(p[0], q[0], delta=1e-9); self.assertAlmostEqual(p[1], q[1], delta=1e-9)
        d.ops.pop()
        d.aplicar("Fy")
        d.aplicar("Fx")
        d.aplicar("S"); d.aplicar("H")
        self.assertEqual(len(d.ops), 5)
        d.reiniciar()
        self.assertEqual(d.ops, [])
        pygame.quit()


class TestBriefings(unittest.TestCase):
    def test_los_8_niveles_dibujan_su_ayuda(self):
        pygame.init()
        pygame.display.set_mode((ANCHO, ALTO))
        import interfaz
        s = pygame.Surface((ANCHO, ALTO))
        for i in range(1, 9):
            interfaz.dibujar_briefing(s, niveles.obtener_nivel(i), 0.0)


if __name__ == "__main__":
    unittest.main()
