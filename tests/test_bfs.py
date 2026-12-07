import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from operaciones.grados_separacion import grados_separacion
from operaciones.usuarios_a_k_saltos import usuarios_a_k_saltos


class GrafoBFSMixin:
    def crear_grafo(self) -> Graph:
        grafo = Graph()
        for usuario in (10, 25, 40, 70, 99, 200):
            grafo.agregar_usuario(
                Node(usuario, f"Usuario {usuario}", "Carrera", 1)
            )

        for arista in (
            Edge(10, 25, 0),
            Edge(10, 40, 5),
            Edge(25, 70, 2),
            Edge(40, 70, 9),
            Edge(70, 99, 1),
        ):
            grafo.insertar_arista(arista)

        return grafo


class TestGradosSeparacion(GrafoBFSMixin, unittest.TestCase):
    def setUp(self):
        self.g = self.crear_grafo()

    def test_mismo_usuario(self):
        self.assertEqual(grados_separacion(self.g, 10, 10), 0)

    def test_mismo_usuario_aislado(self):
        self.assertEqual(grados_separacion(self.g, 200, 200), 0)

    def test_amistad_directa_con_peso_cero(self):
        self.assertEqual(grados_separacion(self.g, 10, 25), 1)
        self.assertEqual(grados_separacion(self.g, 25, 10), 1)

    def test_camino_de_varios_saltos(self):
        self.assertEqual(grados_separacion(self.g, 10, 99), 3)
        self.assertEqual(grados_separacion(self.g, 25, 40), 2)

    def test_componente_desconectada(self):
        self.assertIsNone(grados_separacion(self.g, 10, 200))
        self.assertIsNone(grados_separacion(self.g, 200, 99))

    def test_usuario_inexistente(self):
        with self.subTest(extremo="origen"):
            with self.assertRaises(ValueError):
                grados_separacion(self.g, 999, 10)
        with self.subTest(extremo="destino"):
            with self.assertRaises(ValueError):
                grados_separacion(self.g, 10, 999)


class TestUsuariosAKSaltos(GrafoBFSMixin, unittest.TestCase):
    def setUp(self):
        self.g = self.crear_grafo()

    def test_cero_saltos(self):
        self.assertEqual(usuarios_a_k_saltos(self.g, 10, 0), [])

    def test_un_salto_en_orden_ascendente(self):
        self.assertEqual(usuarios_a_k_saltos(self.g, 10, 1), [25, 40])

    def test_dos_saltos_sin_repetidos(self):
        self.assertEqual(usuarios_a_k_saltos(self.g, 10, 2), [25, 40, 70])

    def test_k_mayor_que_el_diametro_de_la_componente(self):
        self.assertEqual(usuarios_a_k_saltos(self.g, 10, 20), [25, 40, 70, 99])

    def test_usuario_aislado(self):
        self.assertEqual(usuarios_a_k_saltos(self.g, 200, 5), [])

    def test_k_negativo(self):
        with self.assertRaisesRegex(ValueError, "k debe ser no negativo"):
            usuarios_a_k_saltos(self.g, 10, -1)

    def test_usuario_inexistente(self):
        with self.assertRaises(ValueError):
            usuarios_a_k_saltos(self.g, 999, 2)


if __name__ == "__main__":
    unittest.main()
