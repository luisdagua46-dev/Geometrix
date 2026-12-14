"""Pruebas de física, colisiones, transformaciones y niveles (sin ventana)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import geometria as geo
import niveles
from bot import Bot, Fallo, resolver
from config import *
from partida import Entrada, Partida

TODAS = ["traslacion", "rotacion", "reflexion", "escalamiento", "cizallamiento"]


def nivel_vacio(extra=None, filas=12, ancho=40, permitidas=TODAS):
    """Suelo plano con el personaje en x=2 (unidades)."""
    g = [["."] * ancho for _ in range(filas)]
    for x in range(ancho):
        for y in range(SUPERFICIE):
            g[filas - 1 - y][x] = "#"
    g[filas - 1 - SUPERFICIE][2] = "S"
    d = {"id": 99, "nombre": "prueba", "mapa": ["".join(f) for f in g], "permitidas": permitidas}
    d.update(extra or {})
    return d


def correr(p, segundos, **kw):
    for _ in range(int(segundos * 60)):
        p.actualizar(1 / 60, Entrada(**kw))


class TestFisica(unittest.TestCase):
    def test_el_personaje_cae_y_se_apoya_en_el_suelo(self):
        p = Partida(nivel_vacio())
        correr(p, 1)
        self.assertTrue(p.personaje.en_suelo)
        self.assertAlmostEqual(p.personaje.centro[1], SUPERFICIE * TILE + 26, delta=0.5)   # base del personaje = superficie

    def test_movimiento_horizontal_y_velocidad_maxima(self):
        p = Partida(nivel_vacio())
        correr(p, 0.5)
        x0 = p.personaje.centro[0]
        correr(p, 1.0, derecha=True)
        self.assertGreater(p.personaje.centro[0], x0 + 200)
        self.assertAlmostEqual(p.personaje.vel[0], VEL_MAX, delta=1)

    def test_salto_altura_razonable_y_aterriza(self):
        p = Partida(nivel_vacio())
        correr(p, 0.5)
        y0 = p.personaje.centro[1]
        p.actualizar(1 / 60, Entrada(salto_pulsado=True))
        ymax = y0
        for _ in range(90):
            p.actualizar(1 / 60, Entrada())
            ymax = max(ymax, p.personaje.centro[1])
        self.assertTrue(3.0 * TILE < ymax - y0 < 3.5 * TILE)
        self.assertTrue(p.personaje.en_suelo)

    def test_salto_variable(self):
        alturas = []
        for soltar in (False, True):
            p = Partida(nivel_vacio())
            correr(p, 0.5)
            y0 = p.personaje.centro[1]
            p.actualizar(1 / 60, Entrada(salto_pulsado=True))
            ymax = y0
            for i in range(60):
                p.actualizar(1 / 60, Entrada(salto_soltado=(soltar and i == 3)))
                ymax = max(ymax, p.personaje.centro[1])
            alturas.append(ymax - y0)
        self.assertLess(alturas[1], alturas[0] * 0.6)

    def test_independencia_de_los_fps(self):
        xs = []
        for fps in (30, 60, 144):
            p = Partida(nivel_vacio())
            for _ in range(fps):
                p.actualizar(1 / fps, Entrada())
            for _ in range(fps):
                p.actualizar(1 / fps, Entrada(derecha=True))
            xs.append(p.personaje.centro[0])
        self.assertLess(max(xs) - min(xs), 3.0)

    def test_pared_detiene_al_personaje(self):
        d = nivel_vacio()
        d["bloques"] = [(10, SUPERFICIE, 11, 8)]
        p = Partida(d)
        correr(p, 5, derecha=True)
        self.assertLess(p.personaje.vertices[1][0], 10 * TILE + 0.1)       # no atraviesa el muro
        self.assertAlmostEqual(p.personaje.vel[0], 0, delta=1)

    def test_techo_corta_el_salto(self):
        d = nivel_vacio()
        d["bloques"] = [(0, SUPERFICIE + 2, 40, SUPERFICIE + 3)]
        p = Partida(d)
        correr(p, 0.5)
        p.actualizar(1 / 60, Entrada(salto_pulsado=True))
        for _ in range(60):
            p.actualizar(1 / 60, Entrada())
            self.assertLessEqual(max(v[1] for v in p.personaje.vertices), (SUPERFICIE + 2) * TILE + 0.1)

    def test_no_atraviesa_a_gran_velocidad(self):
        d = nivel_vacio(filas=40)
        p = Partida(d)
        p.personaje.centro = (3 * TILE, 30 * TILE)
        correr(p, 3)
        self.assertTrue(p.personaje.en_suelo)
        self.assertGreater(p.personaje.centro[1], SUPERFICIE * TILE)

    def test_plataforma_movil_transporta(self):
        d = nivel_vacio()
        d["moviles"] = [dict(cx=6, cy=SUPERFICIE + 1.25, w=3, h=0.5, dx=6, dy=0, vel=2.0, pausa=0.2)]
        p = Partida(d)
        p.personaje.centro = (6 * TILE, (SUPERFICIE + 1.5 + 0.65) * TILE + 2)
        correr(p, 1.5)
        self.assertGreater(p.personaje.centro[0], 6 * TILE + 60)      # fue transportado
        self.assertTrue(p.personaje.en_suelo)


class TestPeligros(unittest.TestCase):
    def test_espina_mata_y_reaparece(self):
        d = nivel_vacio()
        m = d["mapa"]
        fila = len(m) - 1 - SUPERFICIE
        m[fila] = m[fila][:4] + "^" + m[fila][5:]
        p = Partida(d)
        for _ in range(180):                       # camina hasta morir y entonces suelta las teclas
            p.actualizar(1 / 60, Entrada(derecha=(p.estado == "jugando" and p.vidas == 3)))
        self.assertEqual(p.vidas, 2)
        correr(p, 1.5)
        self.assertEqual(p.estado, "jugando")
        self.assertAlmostEqual(p.personaje.centro[0], 2.5 * TILE, delta=1)

    def test_caer_al_vacio_y_derrota_sin_vidas(self):
        d = nivel_vacio()
        d["mapa"] = [f.replace("#", ".") for f in d["mapa"]]
        p = Partida(d)
        for _ in range(3):
            correr(p, 3)
        self.assertEqual(p.estado, "derrota")
        self.assertEqual(p.vidas, 0)

    def test_checkpoint_guarda_posicion(self):
        d = nivel_vacio()
        m = d["mapa"]
        fila = len(m) - 1 - SUPERFICIE
        m[fila] = m[fila][:6] + "C" + m[fila][7:10] + "^" + m[fila][11:]
        p = Partida(d)
        for _ in range(60 * 5):
            p.actualizar(1 / 60, Entrada(derecha=(p.estado == "jugando" and p.vidas == 3)))
        correr(p, 2)
        self.assertGreater(p.personaje.centro[0], 6 * TILE)       # reapareció en la bandera, no en el inicio
        self.assertEqual(p.vidas, 2)

    def test_meta_da_victoria(self):
        d = nivel_vacio()
        m = d["mapa"]
        fila = len(m) - 1 - SUPERFICIE
        m[fila] = m[fila][:8] + "G" + m[fila][9:]
        p = Partida(d)
        correr(p, 3, derecha=True)
        self.assertEqual(p.estado, "victoria")
        self.assertGreaterEqual(p.estrellas, 1)

    def test_fragmentos(self):
        d = nivel_vacio()
        m = d["mapa"]
        fila = len(m) - 1 - SUPERFICIE
        m[fila] = m[fila][:5] + "o" + m[fila][6:]
        p = Partida(d)
        correr(p, 2, derecha=True)
        self.assertEqual(p.fragmentos, 1)


class TestTransformaciones(unittest.TestCase):
    def setUp(self):
        self.p = Partida(nivel_vacio())
        correr(self.p, 0.5)

    def test_traslacion_modifica_centro_segun_su_vector(self):
        c0 = self.p.personaje.centro
        self.p.poner_vector(3, 2)
        self.assertTrue(self.p.trasladar())
        c1 = self.p.personaje.centro
        self.assertAlmostEqual(c1[0] - c0[0], 3 * TILE, delta=0.5)
        self.assertAlmostEqual(c1[1] - c0[1], 2 * TILE, delta=0.5)

    def test_rotacion_actualiza_vertices_y_colision(self):
        pj = self.p.personaje
        w0, h0 = pj.dimensiones()
        self.p.poner_paso_angulo(90)
        self.assertTrue(self.p.rotar(+1))
        w1, h1 = pj.dimensiones()
        self.assertAlmostEqual(w1, h0, delta=0.01)       # 36x52 -> 52x36
        self.assertAlmostEqual(h1, w0, delta=0.01)
        self.assertAlmostEqual(geo.angulo_de_matriz(pj.forma), 90, delta=1e-6)

    def test_vertices_salen_de_la_matriz_modelo(self):
        pj = self.p.personaje
        self.p.poner_paso_angulo(45)
        self.p.rotar(1)
        self.p.escalar(1.25, 1.0)
        esperados = geo.transformar_puntos(pj.matriz_modelo(), pj.base)
        for a, b in zip(pj.vertices, esperados):
            self.assertAlmostEqual(a[0], b[0], delta=1e-9)
            self.assertAlmostEqual(a[1], b[1], delta=1e-9)

    def test_reflexion_cambia_la_geometria_real(self):
        pj = self.p.personaje
        antes = geo.formatear_punto
        verts_rel = lambda: [(v[0] - pj.centro[0], v[1] - pj.centro[1]) for v in pj.vertices]
        v0 = verts_rel()
        self.assertTrue(self.p.reflejar("y", True))
        v1 = verts_rel()
        self.assertNotEqual([tuple(round(c, 6) for c in v) for v in v0], [tuple(round(c, 6) for c in v) for v in v1])
        for (x0, y0), (x1, y1) in zip(v0, v1):
            self.assertAlmostEqual(x1, -x0, delta=1e-6)       # cambia el signo de x
            self.assertAlmostEqual(y1, y0, delta=1e-6)

    def test_escalamiento_cambia_dimensiones(self):
        pj = self.p.personaje
        w0, h0 = pj.dimensiones()
        self.assertTrue(self.p.escalar(1.25, 1.0))
        w1, h1 = pj.dimensiones()
        self.assertAlmostEqual(w1, 1.25 * w0, delta=1e-6)
        self.assertAlmostEqual(h1, h0, delta=1e-6)
        self.assertTrue(self.p.escalar(1.25, 1.25))
        w2, h2 = pj.dimensiones()
        self.assertAlmostEqual(h2, 1.25 * h0, delta=1e-6)

    def test_cizallamiento_deforma(self):
        pj = self.p.personaje
        self.assertTrue(self.p.cizallar(0.5, 0.0))
        self.assertAlmostEqual(pj.forma[0][1], 0.5, delta=1e-9)
        w, h = pj.dimensiones()
        esperado = geo.transformar_puntos(geo.matriz_cizallamiento(0.5, 0.0), pj.base)
        self.assertAlmostEqual(w, geo.caja_delimitadora(esperado)[2] - geo.caja_delimitadora(esperado)[0], delta=1e-6)
        self.assertGreater(w, 36 + 10)                        # el ancho crece por la inclinación (esquina recortada incluida)
        self.assertAlmostEqual(h, 52, delta=1e-6)             # las bases horizontales no cambian de altura

    def test_deshacer_restaura_el_estado(self):
        pj = self.p.personaje
        c0, f0 = pj.estado()
        self.p.rotar(1)
        self.p.escalar(1.25, 1.25)
        self.assertTrue(self.p.deshacer())
        self.assertTrue(self.p.deshacer())
        c1, f1 = pj.estado()
        self.assertTrue(geo.matrices_casi_iguales(f0, f1, 1e-9))
        self.assertAlmostEqual(c1[0], c0[0], delta=0.5)

    def test_transformacion_no_permitida_se_rechaza(self):
        p = Partida(nivel_vacio(permitidas=["traslacion"]))
        self.assertFalse(p.rotar(1))
        self.assertTrue(geo.matrices_casi_iguales(p.personaje.forma, geo.identidad()))

    def test_no_se_puede_trasladar_dentro_de_un_solido(self):
        d = nivel_vacio()
        d["bloques"] = [(10, SUPERFICIE, 12, 8)]
        p = Partida(d)
        correr(p, 0.5)
        p.poner_vector(8, 0)                                  # destino en el centro del bloque
        c0 = p.personaje.centro
        self.assertFalse(p.trasladar())
        self.assertEqual(p.personaje.centro, c0)

    def test_escalar_hasta_el_limite_se_rechaza(self):
        for _ in range(30):
            self.p.escalar(1.25, 1.25)
        _, h = self.p.personaje.dimensiones()
        self.assertLessEqual(h, DIM_MAX_PERSONAJE)

    def test_rotar_bajo_un_techo_bajo_se_rechaza_si_no_cabe(self):
        d = nivel_vacio()
        d["bloques"] = [(0, SUPERFICIE + 0.75, 40, 8)]        # techo a 30 px del suelo
        p = Partida(d)
        # el personaje (52 px) ni siquiera cabe: la partida lo coloca encima del suelo, atravesando el techo -> se desentierra o rechaza
        p.personaje.centro = (2 * TILE, SUPERFICIE * TILE + 26)
        c0 = p.personaje.estado()
        ok = p.rotar(1)
        verts = p.personaje.vertices
        self.assertFalse(p.personaje.solapa(p.nivel.solidos()) and ok)

    def test_figura_no_puede_chocar_con_el_personaje(self):
        d = nivel_vacio()
        d["figuras"] = [dict(id=1, nombre="barra", centro=(8, SUPERFICIE + 1.5), vertices=[(-0.25, -1.5), (0.25, -1.5), (0.25, 1.5), (-0.25, 1.5)])]
        p = Partida(d)
        correr(p, 0.5)
        p.personaje.centro = (8 * TILE + 24, SUPERFICIE * TILE + 26)    # junto a la barra
        p.objetivo_idx = 1
        p.poner_paso_angulo(90)
        self.assertFalse(p.rotar(1))                                     # girada chocaría con el personaje

    def test_figura_se_transforma_con_matrices(self):
        d = nivel_vacio()
        d["figuras"] = [dict(id=1, nombre="barra", centro=(20, SUPERFICIE + 4), vertices=[(-0.25, -2), (0.25, -2), (0.25, 2), (-0.25, 2)])]
        p = Partida(d)
        p.objetivo_idx = 1
        p.poner_paso_angulo(90)
        self.assertTrue(p.rotar(1))
        w, h = p.objetivo.dimensiones()
        self.assertAlmostEqual(w, 4 * TILE, delta=1e-6)
        self.assertAlmostEqual(h, 0.5 * TILE, delta=1e-6)

    def test_reflexion_respecto_a_un_eje_del_nivel(self):
        d = nivel_vacio(extra={"ejes": {"vertical": 6.0}})
        p = Partida(d)
        correr(p, 0.5)
        x0 = p.personaje.centro[0]
        self.assertTrue(p.reflejar("y", False))
        self.assertAlmostEqual(p.personaje.centro[0], 2 * 6.0 * TILE - x0, delta=1.0)     # x' = 2k - x


class TestComposicion(unittest.TestCase):
    def nivel(self):
        return nivel_vacio(extra={"composicion": "forzada", "pivote": (10.5, SUPERFICIE + 0.65), "vector_inicial": (4, 0)})

    def test_el_orden_de_la_cola_importa(self):
        resultados = []
        for orden in ("RT", "TR"):
            p = Partida(self.nivel())
            p.personaje.centro = (14.5 * TILE, (SUPERFICIE + 0.65) * TILE)
            p.poner_paso_angulo(90)
            p.poner_vector(4, 0)
            if orden == "RT":
                p.rotar(1); p.trasladar()        # primero rotar, luego trasladar
            else:
                p.trasladar(); p.rotar(1)
            resultados.append(geo.aplicar_matriz(p.matriz_cola(), p.personaje.centro))
        a, b = resultados
        self.assertGreater(geo.distancia(a, b), TILE)
        # R90 respecto a O=(10.5, y): (4,0) -> (0,4) y T(4,0): (4,4)   |   T primero: (8,0) -> (0,8)
        self.assertAlmostEqual(a[0] / TILE, 14.5, delta=1e-6)
        self.assertAlmostEqual(a[1] / TILE, SUPERFICIE + 0.65 + 4, delta=1e-6)
        self.assertAlmostEqual(b[0] / TILE, 10.5, delta=1e-6)
        self.assertAlmostEqual(b[1] / TILE, SUPERFICIE + 0.65 + 8, delta=1e-6)

    def test_matriz_de_la_cola_respeta_el_orden(self):
        p = Partida(self.nivel())
        p.poner_paso_angulo(90); p.poner_vector(4, 0)
        p.rotar(1); p.trasladar()
        M1, M2 = p.cola[0]["matriz"], p.cola[1]["matriz"]
        self.assertTrue(geo.matrices_casi_iguales(p.matriz_cola(), geo.componer(M2, M1)))
        self.assertFalse(geo.matrices_casi_iguales(p.matriz_cola(), p.matriz_cola(True), 1e-6))

    def test_info_cola_compara_ordenes(self):
        p = Partida(self.nivel())
        p.poner_paso_angulo(90); p.poner_vector(4, 0)
        p.rotar(1); p.trasladar()
        info = p.info_cola()
        self.assertTrue(info["difieren"])

    def test_ejecutar_cola_aplica_y_vacia(self):
        p = Partida(self.nivel())
        correr(p, 0.5)
        p.poner_vector(2, 0)
        p.trasladar()
        c0 = p.personaje.centro
        self.assertTrue(p.ejecutar_cola())
        self.assertEqual(p.cola, [])
        self.assertAlmostEqual(p.personaje.centro[0] - c0[0], 2 * TILE, delta=0.5)

    def test_cola_maxima(self):
        p = Partida(self.nivel())
        for _ in range(COLA_MAX + 2):
            p.trasladar()
        self.assertEqual(len(p.cola), COLA_MAX)


class TestNiveles(unittest.TestCase):
    def test_los_8_niveles_existen_con_textos_completos(self):
        self.assertEqual(niveles.NUM_NIVELES, 8)
        for i in range(1, 9):
            d = niveles.obtener_nivel(i)
            for clave in ("nombre", "objetivo", "instrucciones", "condicion_victoria", "explicacion", "mapa", "solucion", "concepto"):
                self.assertTrue(d.get(clave), f"nivel {i} sin {clave}")

    def test_cada_nivel_tiene_inicio_y_meta(self):
        for i in range(1, 9):
            p = Partida(niveles.obtener_nivel(i))
            self.assertIsNotNone(p.nivel.meta, i)

    def test_todos_los_niveles_se_pueden_completar(self):
        for i in range(1, 9):
            with self.subTest(nivel=i):
                p, _ = resolver(niveles.obtener_nivel(i))
                self.assertEqual(p.estado, "victoria", f"nivel {i}")
                self.assertEqual(p.muertes, 0)

    def test_las_transformaciones_son_necesarias_no_se_puede_saltar_el_puzzle(self):
        """Sin los pasos de transformación, la solución del bot FALLA en los niveles 2-8."""
        for i in range(2, 9):
            with self.subTest(nivel=i):
                d = niveles.obtener_nivel(i)
                d["solucion"] = [s for s in d["solucion"] if s[0] not in
                                 ("trasladar", "rotar", "reflejar", "escalar", "cizallar", "ejecutar")]
                try:
                    p, _ = resolver(d)
                    self.assertNotEqual(p.estado, "victoria", f"el nivel {i} se completa sin transformar")
                except Fallo:
                    pass          # fallar (caer, morir, no llegar) es lo esperado

    def test_nivel_6_el_canal_diagonal_exige_cizallamiento(self):
        d = niveles.obtener_nivel(6)
        d["solucion"] = [s for s in d["solucion"] if not (s[0] == "cizallar" and s[1] == 0.25)]
        try:
            p, _ = resolver(d)
            self.assertNotEqual(p.estado, "victoria")
        except Fallo:
            pass

    def test_determinismo(self):
        a, _ = resolver(niveles.obtener_nivel(4))
        b, _ = resolver(niveles.obtener_nivel(4))
        self.assertEqual(a.personaje.centro, b.personaje.centro)


if __name__ == "__main__":
    unittest.main()
