"""Pruebas del núcleo matemático (geometria.py). Ejecutar: python -m unittest discover tests"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import geometria as g

TOL = 1e-9


class Base(unittest.TestCase):
    def assertPunto(self, p, q, tol=1e-9):
        self.assertAlmostEqual(p[0], q[0], delta=tol, msg=f"{p} != {q}")
        self.assertAlmostEqual(p[1], q[1], delta=tol, msg=f"{p} != {q}")


class TestVectores(Base):
    def test_suma_resta(self):
        self.assertEqual(g.sumar((1, 2), (3, -4)), (4, -2))
        self.assertEqual(g.restar((1, 2), (3, -4)), (-2, 6))

    def test_producto_punto_y_cruz(self):
        self.assertEqual(g.producto_punto((1, 2), (3, 4)), 11)
        self.assertEqual(g.producto_cruz_2d((1, 0), (0, 1)), 1)

    def test_norma_normalizar(self):
        self.assertAlmostEqual(g.norma((3, 4)), 5)
        self.assertPunto(g.normalizar((0, 5)), (0, 1))
        self.assertEqual(g.normalizar((0, 0)), (0.0, 0.0))


class TestMatrices(Base):
    def test_traslacion_modifica_segun_su_vector(self):
        self.assertPunto(g.aplicar_matriz(g.matriz_traslacion(2, -3), (1, 1)), (3, -2))

    def test_traslacion_forma_exacta(self):
        self.assertEqual(g.matriz_traslacion(2, 3), ((1, 0, 2), (0, 1, 3), (0, 0, 1)))

    def test_rotacion_90_grados(self):
        R = g.matriz_rotacion_grados(90)
        self.assertPunto(g.aplicar_matriz(R, (1, 0)), (0, 1))
        self.assertPunto(g.aplicar_matriz(R, (0, 1)), (-1, 0))
        self.assertPunto(g.aplicar_matriz(R, (2, 3)), (-3, 2))

    def test_rotacion_180_y_360(self):
        self.assertPunto(g.aplicar_matriz(g.matriz_rotacion_grados(180), (1, 2)), (-1, -2))
        self.assertPunto(g.aplicar_matriz(g.matriz_rotacion_grados(360), (1, 2)), (1, 2))

    def test_rotacion_conserva_normas(self):
        R = g.matriz_rotacion_grados(37)
        p = (3, 4)
        self.assertAlmostEqual(g.norma(g.aplicar_matriz(R, p)), 5)
        self.assertAlmostEqual(g.determinante_lineal(R), 1.0)

    def test_reflexion_eje_x_cambia_signo_de_y(self):
        self.assertPunto(g.aplicar_matriz(g.matriz_reflexion_x(), (3, 5)), (3, -5))

    def test_reflexion_eje_y_cambia_signo_de_x(self):
        self.assertPunto(g.aplicar_matriz(g.matriz_reflexion_y(), (3, 5)), (-3, 5))

    def test_reflexion_tiene_determinante_negativo(self):
        self.assertAlmostEqual(g.determinante_lineal(g.matriz_reflexion_x()), -1.0)
        self.assertAlmostEqual(g.determinante_lineal(g.matriz_reflexion_y()), -1.0)

    def test_escalamiento_uniforme_y_no_uniforme(self):
        self.assertPunto(g.aplicar_matriz(g.matriz_escalamiento(2), (1, 3)), (2, 6))
        self.assertPunto(g.aplicar_matriz(g.matriz_escalamiento(2, 0.5), (1, 4)), (2, 2))

    def test_escalamiento_modifica_area(self):
        tri = [(1, 1), (3, 1), (2, 3)]
        t2 = g.transformar_puntos(g.matriz_escalamiento(2, 3), tri)
        self.assertAlmostEqual(abs(g.area_con_signo(t2)), 6 * abs(g.area_con_signo(tri)))

    def test_cizallamiento(self):
        H = g.matriz_cizallamiento(0.5, 0)
        self.assertPunto(g.aplicar_matriz(H, (1, 2)), (2, 2))      # x' = x + kx*y
        H2 = g.matriz_cizallamiento(0, 2)
        self.assertPunto(g.aplicar_matriz(H2, (3, 1)), (3, 7))     # y' = ky*x + y

    def test_cizallamiento_simple_conserva_area(self):
        """Con kx (o ky) solo, det = 1: el área se conserva."""
        tri = [(1, 1), (3, 1), (2, 3)]
        for H in (g.matriz_cizallamiento(0.75, 0), g.matriz_cizallamiento(0, 0.5)):
            t2 = g.transformar_puntos(H, tri)
            self.assertAlmostEqual(abs(g.area_con_signo(t2)), abs(g.area_con_signo(tri)))

    def test_cizallamiento_combinado_factor_de_area(self):
        """En general det(H) = 1 - kx*ky y el área se multiplica por |det|."""
        tri = [(1, 1), (3, 1), (2, 3)]
        H = g.matriz_cizallamiento(0.75, 0.25)
        self.assertAlmostEqual(g.determinante_lineal(H), 1 - 0.75 * 0.25)
        t2 = g.transformar_puntos(H, tri)
        self.assertAlmostEqual(abs(g.area_con_signo(t2)), (1 - 0.1875) * abs(g.area_con_signo(tri)))

    def test_inversa(self):
        M = g.componer(g.matriz_traslacion(2, 1), g.matriz_rotacion_grados(30), g.matriz_escalamiento(2, 3))
        self.assertTrue(g.matrices_casi_iguales(g.componer(M, g.inversa(M)), g.identidad()))
        with self.assertRaises(ValueError):
            g.inversa(g.matriz_escalamiento(0, 1))


class TestHomogeneas(Base):
    def test_ida_y_vuelta(self):
        v = g.a_homogeneas((2, 5))
        self.assertEqual(v, ((2,), (5,), (1.0,)))
        self.assertEqual(g.de_homogeneas(v), (2, 5))

    def test_normaliza_por_w(self):
        self.assertPunto(g.de_homogeneas(((4,), (6,), (2,))), (2, 3))

    def test_w_cero_lanza_error(self):
        with self.assertRaises(ValueError):
            g.de_homogeneas(((1,), (1,), (0,)))

    def test_traslacion_necesita_w_1(self):
        # Un VECTOR libre (w = 0) no se traslada; un PUNTO (w = 1) sí.
        T = g.matriz_traslacion(5, 5)
        vec = g.multiplicar_matrices(T, ((1,), (2,), (0,)))
        self.assertEqual((vec[0][0], vec[1][0]), (1, 2))
        pto = g.multiplicar_matrices(T, ((1,), (2,), (1,)))
        self.assertEqual((pto[0][0], pto[1][0]), (6, 7))


class TestComposicion(Base):
    def test_orden_de_aplicacion(self):
        """componer(A, B) aplica B primero."""
        R, T = g.matriz_rotacion_grados(90), g.matriz_traslacion(2, 0)
        M = g.componer(T, R)                     # T · R : primero R
        self.assertPunto(g.aplicar_matriz(M, (1, 0)), g.aplicar_matriz(T, g.aplicar_matriz(R, (1, 0))))

    def test_ejemplo_del_enunciado(self):
        """T(2,0)·R(90°)·P = (2,1)   y   R(90°)·T(2,0)·P = (0,3)  con P=(1,0)."""
        P = (1, 0)
        R, T = g.matriz_rotacion_grados(90), g.matriz_traslacion(2, 0)
        self.assertPunto(g.aplicar_matriz(g.componer(T, R), P), (2, 1))
        self.assertPunto(g.aplicar_matriz(g.componer(R, T), P), (0, 3))

    def test_no_conmutatividad(self):
        R, T = g.matriz_rotacion_grados(90), g.matriz_traslacion(2, 0)
        self.assertFalse(g.matrices_casi_iguales(g.componer(T, R), g.componer(R, T)))

    def test_conmutan_rotaciones_del_mismo_centro(self):
        A, B = g.matriz_rotacion_grados(20), g.matriz_rotacion_grados(55)
        self.assertTrue(g.matrices_casi_iguales(g.componer(A, B), g.componer(B, A)))

    def test_asociatividad(self):
        A, B, C = g.matriz_rotacion_grados(10), g.matriz_traslacion(1, 2), g.matriz_escalamiento(2, 3)
        self.assertTrue(g.matrices_casi_iguales(g.componer(g.componer(A, B), C), g.componer(A, g.componer(B, C))))

    def test_alrededor_de_un_punto(self):
        c = (2, 1)
        M = g.rotacion_alrededor(90, c)
        self.assertPunto(g.aplicar_matriz(M, c), c)                  # el centro es fijo
        self.assertPunto(g.aplicar_matriz(M, (3, 1)), (2, 2))
        M2 = g.alrededor_de(g.matriz_rotacion_grados(90), c)
        self.assertTrue(g.matrices_casi_iguales(M, M2))

    def test_escalamiento_alrededor(self):
        M = g.escalamiento_alrededor(2, 2, (1, 1))
        self.assertPunto(g.aplicar_matriz(M, (1, 1)), (1, 1))
        self.assertPunto(g.aplicar_matriz(M, (2, 2)), (3, 3))

    def test_reflexion_respecto_a_rectas(self):
        self.assertPunto(g.aplicar_matriz(g.reflexion_vertical_en(3), (1, 4)), (5, 4))
        self.assertPunto(g.aplicar_matriz(g.reflexion_horizontal_en(2), (1, 5)), (1, -1))

    def test_reflexion_doble_es_identidad(self):
        F = g.reflexion_vertical_en(3)
        self.assertTrue(g.matrices_casi_iguales(g.componer(F, F), g.identidad()))


class TestTrianguloDemo(Base):
    TRI = [(1, 1), (3, 1), (2, 3)]

    def test_triangulo_trasladado(self):
        t = g.transformar_puntos(g.matriz_traslacion(2, -1), self.TRI)
        for p, q in zip(t, [(3, 0), (5, 0), (4, 2)]):
            self.assertPunto(p, q)

    def test_triangulo_rotado_90(self):
        t = g.transformar_puntos(g.matriz_rotacion_grados(90), self.TRI)
        for p, q in zip(t, [(-1, 1), (-1, 3), (-3, 2)]):
            self.assertPunto(p, q)

    def test_triangulo_reflejado(self):
        t = g.transformar_puntos(g.matriz_reflexion_y(), self.TRI)
        for p, q in zip(t, [(-1, 1), (-3, 1), (-2, 3)]):
            self.assertPunto(p, q)

    def test_triangulo_escalado(self):
        t = g.transformar_puntos(g.matriz_escalamiento(2, 2), self.TRI)
        for p, q in zip(t, [(2, 2), (6, 2), (4, 6)]):
            self.assertPunto(p, q)


class TestCoordenadas(Base):
    def test_cartesiano_pantalla_ida_vuelta(self):
        o = (100, 600)
        p = (3.5, 2.0)
        s = g.cartesiano_a_pantalla(p, o, 40)
        self.assertPunto(s, (240, 520))                      # el eje Y se invierte
        self.assertPunto(g.pantalla_a_cartesiano(s, o, 40), p)

    def test_matriz_de_conversion_equivale(self):
        o, e = (100, 600), 40
        M = g.matriz_cartesiano_a_pantalla(o, e)
        self.assertPunto(g.aplicar_matriz(M, (3.5, 2.0)), g.cartesiano_a_pantalla((3.5, 2.0), o, e))

    def test_arriba_en_cartesiano_es_menor_y_en_pantalla(self):
        o = (0, 500)
        self.assertLess(g.cartesiano_a_pantalla((0, 10), o)[1], g.cartesiano_a_pantalla((0, 0), o)[1])


class TestPoligonos(Base):
    def test_area_y_centroide(self):
        sq = g.rect_a_poligono(0, 0, 4, 2)
        self.assertAlmostEqual(g.area_con_signo(sq), 8)
        self.assertPunto(g.centroide(sq), (2, 1))

    def test_sat_separados_y_solapados(self):
        a = g.rect_a_poligono(0, 0, 2, 2)
        self.assertIsNone(g.sat_mtv(a, g.rect_a_poligono(3, 0, 2, 2)))
        self.assertIsNone(g.sat_mtv(a, g.rect_a_poligono(2, 0, 2, 2)))       # sólo se tocan
        nx, ny, d = g.sat_mtv(a, g.rect_a_poligono(1.5, 0, 2, 2))
        self.assertAlmostEqual(d, 0.5)
        self.assertAlmostEqual(abs(nx), 1.0)
        self.assertLess(nx, 0)                      # 'a' debe moverse a la izquierda

    def test_sat_rotado(self):
        a = g.transformar_puntos(g.rotacion_alrededor(45, (0, 0)), g.rect_a_poligono(-1, -1, 2, 2))
        b = g.rect_a_poligono(1.3, -1, 2, 2)        # un cuadrado rotado 45° llega hasta x = √2 ≈ 1.414
        self.assertIsNotNone(g.sat_mtv(a, b))
        c = g.rect_a_poligono(1.5, -1, 2, 2)
        self.assertIsNone(g.sat_mtv(a, c))

    def test_mtv_separa_realmente(self):
        a = g.rect_a_poligono(0, 0, 2, 2)
        b = g.rect_a_poligono(1.5, 1.2, 2, 2)
        nx, ny, d = g.sat_mtv(a, b)
        a2 = [(x + nx * d, y + ny * d) for x, y in a]
        self.assertIsNone(g.sat_mtv(a2, b))

    def test_punto_en_poligono(self):
        tri = [(0, 0), (4, 0), (2, 3)]
        self.assertTrue(g.punto_en_poligono((2, 1), tri))
        self.assertFalse(g.punto_en_poligono((0, 3), tri))


class TestFormato(unittest.TestCase):
    def test_formato_matriz(self):
        filas = g.formatear_matriz(g.matriz_traslacion(2, 0))
        self.assertEqual(len(filas), 3)
        self.assertIn("2", filas[0])

    def test_formato_punto(self):
        self.assertEqual(g.formatear_punto((2.0, 1.2345)), "(2, 1.23)")
        self.assertEqual(g.formatear_punto((1e-12, -0.0)), "(0, 0)")


if __name__ == "__main__":
    unittest.main()
