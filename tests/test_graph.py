import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.g = Graph()
        for usuario in (20, 3, 105, 8, 90, 42, 77):
            self.g.agregar_usuario(Node(usuario, f"Usuario {usuario}", "Carrera", 1))
        for arista in (
            Edge(20, 3, 0),
            Edge(20, 105, 7),
            Edge(3, 8, 5),
            Edge(90, 42, 2),
        ):
            self.g.insertar_arista(arista)

    def test_simetria_y_peso_cero(self):
        self.assertTrue(self.g.son_amigos(20, 3))
        self.assertTrue(self.g.son_amigos(3, 20))
        self.assertIs(self.g.adj[20][3], self.g.adj[3][20])
        self.assertEqual(self.g.adj[3][20].interacciones_mes, 0)

    def test_usuario_aislado(self):
        self.assertEqual(self.g.grado(77), 0)
        self.assertEqual(list(self.g.vecinos(77)), [])

    def test_mutaciones_internas(self):
        self.g.insertar_arista(Edge(77, 8, 0))
        self.assertEqual(self.g.grado(77), 1)
        self.assertTrue(self.g.son_amigos(8, 77))
        self.assertEqual(self.g.num_aristas, 5)

        eliminada = self.g.quitar_arista(8, 77)

        self.assertEqual(eliminada, Edge(77, 8, 0))
        self.assertEqual(self.g.grado(77), 0)
        self.assertFalse(self.g.son_amigos(8, 77))
        self.assertEqual(self.g.num_aristas, 4)

    def test_duplicado_inverso(self):
        with self.assertRaises(ValueError):
            self.g.insertar_arista(Edge(3, 20, 10))
        self.assertEqual(self.g.num_aristas, 4)
        self.assertEqual(self.g.adj[20][3].interacciones_mes, 0)


if __name__ == "__main__":
    unittest.main()
