import unittest
from pathlib import Path
from main import cargar_grafo
from estructuras.edge import Edge


class TestCarga(unittest.TestCase):
    def setUp(self):
        self.g = cargar_grafo(Path(__file__).resolve().parents[1] / "datos_demo")

    def test_ids_y_conteos(self):
        self.assertEqual(set(self.g.nodes), {20, 3, 105, 8, 90, 42, 77})
        self.assertEqual(self.g.num_aristas, 4)
        self.assertEqual(len(list(self.g.aristas())), 4)

    def test_amistad_no_dirigida_con_peso_cero(self):
        self.assertTrue(self.g.son_amigos(20, 3))
        self.assertTrue(self.g.son_amigos(3, 20))
        self.assertIs(self.g.adj[20][3], self.g.adj[3][20])
        self.assertEqual(self.g.adj[3][20].interacciones_mes, 0)

    def test_aislado(self):
        self.assertEqual(self.g.grado(77), 0)
        self.assertEqual(list(self.g.vecinos(77)), [])

    def test_mutaciones_internas(self):
        self.g.insertar_arista(Edge(77, 8, 0))
        self.assertEqual(self.g.grado(77), 1)
        self.g.quitar_arista(8, 77)
        self.assertEqual(self.g.grado(77), 0)
        self.assertEqual(self.g.num_aristas, 4)

    def test_duplicado_inverso(self):
        with self.assertRaises(ValueError):
            self.g.insertar_arista(Edge(3, 20, 10))
        self.assertEqual(self.g.num_aristas, 4)


if __name__ == "__main__":
    unittest.main()
