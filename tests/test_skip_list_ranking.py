import random
import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from estructuras.skip_list import SkipList
from operaciones.ranking import inicializar_ranking, ranking


def claves_del_nivel(skip_list: SkipList, nivel: int) -> list[tuple[int, int]]:
    claves = []
    actual = skip_list.cabeza.siguientes[nivel]
    while actual is not None:
        claves.append(actual.clave)
        actual = actual.siguientes[nivel]
    return claves


def crear_grafo(
    usuarios: tuple[int, ...] = (50, 10, 90, 300, 700, 1000),
    aristas: tuple[Edge, ...] = (
        Edge(10, 50, 0),
        Edge(10, 90, 4),
        Edge(10, 300, 5),
        Edge(50, 90, 7),
    ),
) -> Graph:
    grafo = Graph()
    for usuario_id in usuarios:
        grafo.agregar_usuario(
            Node(usuario_id, f"Usuario {usuario_id}", "Carrera", 1)
        )
    for arista in aristas:
        grafo.insertar_arista(arista)
    return grafo


def referencia_ranking(grafo: Graph, k: int) -> list[tuple[int, int]]:
    return sorted(
        ((usuario_id, grafo.grado(usuario_id)) for usuario_id in grafo.nodes),
        key=lambda par: (-par[1], par[0]),
    )[:k]


class GrafoConConteo(Graph):
    def __init__(self) -> None:
        super().__init__()
        self.consultas_grado = 0

    def grado(self, u: int) -> int:
        self.consultas_grado += 1
        return super().grado(u)


class TestSkipList(unittest.TestCase):
    def test_estructura_vacia_e_insercion_inicial(self):
        indice = SkipList(semilla=1)

        self.assertEqual(len(indice), 0)
        self.assertFalse(indice.buscar((-2, 10)))
        self.assertFalse(indice.eliminar((-2, 10)))
        self.assertEqual(indice.primeros(5), [])
        with self.assertRaisesRegex(ValueError, "k debe ser no negativo"):
            indice.primeros(-1)

        self.assertTrue(indice.insertar((-2, 10)))
        self.assertTrue(indice.buscar((-2, 10)))
        self.assertEqual(indice.primeros(1), [(-2, 10)])

    def test_orden_de_insercion_y_llaves_duplicadas(self):
        claves = ((-3, 40), (-1, 5), (-3, 10), (0, 90), (-2, 7))
        normal = SkipList(semilla=4)
        invertida = SkipList(semilla=4)

        for clave in claves:
            self.assertTrue(normal.insertar(clave))
        for clave in reversed(claves):
            self.assertTrue(invertida.insertar(clave))

        self.assertFalse(normal.insertar((-3, 40)))
        self.assertEqual(len(normal), len(claves))
        self.assertEqual(normal.primeros(20), sorted(claves))
        self.assertEqual(invertida.primeros(20), sorted(claves))

    def test_elimina_primero_ultimo_intermedio_e_inexistente(self):
        indice = SkipList(semilla=8)
        claves = [(-5, 1), (-4, 2), (-3, 3), (-2, 4), (-1, 5)]
        for clave in claves:
            indice.insertar(clave)

        self.assertTrue(indice.eliminar((-5, 1)))
        self.assertTrue(indice.eliminar((-1, 5)))
        self.assertTrue(indice.eliminar((-3, 3)))
        self.assertFalse(indice.eliminar((-9, 99)))
        self.assertEqual(indice.primeros(10), [(-4, 2), (-2, 4)])

    def test_consistencia_de_niveles(self):
        indice = SkipList(semilla=17)
        claves = [(valor, valor + 100) for valor in range(-30, 10)]
        for clave in reversed(claves):
            indice.insertar(clave)

        nivel_cero = claves_del_nivel(indice, 0)
        self.assertEqual(nivel_cero, sorted(claves))
        self.assertGreater(indice.nivel_actual, 0)

        conjunto_base = set(nivel_cero)
        for nivel in range(indice.nivel_actual + 1):
            claves_nivel = claves_del_nivel(indice, nivel)
            self.assertEqual(claves_nivel, sorted(claves_nivel))
            self.assertTrue(set(claves_nivel).issubset(conjunto_base))

    def test_actualizacion_mediante_eliminar_e_insertar(self):
        indice = SkipList(semilla=21)
        indice.insertar((-2, 80))
        indice.insertar((-1, 30))

        self.assertTrue(indice.eliminar((-2, 80)))
        self.assertTrue(indice.insertar((-3, 80)))

        self.assertFalse(indice.buscar((-2, 80)))
        self.assertTrue(indice.buscar((-3, 80)))
        self.assertEqual(indice.primeros(2), [(-3, 80), (-1, 30)])

    def test_operaciones_aleatorias_reproducibles_con_referencia(self):
        acciones = random.Random(2026)
        indice = SkipList(semilla=2026)
        referencia: set[tuple[int, int]] = set()

        for _ in range(500):
            clave = (acciones.randint(-20, 5), acciones.randint(1, 80))
            operacion = acciones.choice(("insertar", "eliminar", "buscar"))

            if operacion == "insertar":
                self.assertEqual(indice.insertar(clave), clave not in referencia)
                referencia.add(clave)
            elif operacion == "eliminar":
                self.assertEqual(indice.eliminar(clave), clave in referencia)
                referencia.discard(clave)
            else:
                self.assertEqual(indice.buscar(clave), clave in referencia)

            self.assertEqual(indice.primeros(15), sorted(referencia)[:15])

        self.assertEqual(indice.primeros(10_000), sorted(referencia))
        self.assertEqual(len(indice), len(referencia))

    def test_semilla_reproduce_los_niveles(self):
        primero = SkipList(semilla=123)
        segundo = SkipList(semilla=123)
        claves = [(valor, valor) for valor in range(30)]

        for clave in claves:
            primero.insertar(clave)
            segundo.insertar(clave)

        self.assertEqual(primero.nivel_actual, segundo.nivel_actual)
        for nivel in range(primero.nivel_actual + 1):
            self.assertEqual(
                claves_del_nivel(primero, nivel),
                claves_del_nivel(segundo, nivel),
            )


class TestRanking(unittest.TestCase):
    def test_grados_empates_aislados_ids_y_peso_cero(self):
        grafo = crear_grafo()
        inicializar_ranking(grafo)

        self.assertEqual(
            ranking(grafo, 10),
            [(10, 3), (50, 2), (90, 2), (300, 1), (700, 0), (1000, 0)],
        )

    def test_valores_de_k(self):
        grafo = crear_grafo()
        inicializar_ranking(grafo)

        self.assertEqual(ranking(grafo, 0), [])
        self.assertEqual(len(ranking(grafo, 100)), len(grafo.nodes))
        with self.assertRaisesRegex(ValueError, "k debe ser no negativo"):
            ranking(grafo, -1)

    def test_grafo_vacio(self):
        grafo = Graph()
        inicializar_ranking(grafo)

        self.assertEqual(ranking(grafo, 10), [])

    def test_reutiliza_indice_y_no_recalcula_grados(self):
        grafo = GrafoConConteo()
        for usuario_id in (40, 5, 800):
            grafo.agregar_usuario(
                Node(usuario_id, f"Usuario {usuario_id}", "Carrera", 1)
            )
        grafo.insertar_arista(Edge(40, 5, 1))
        inicializar_ranking(grafo)
        indice_original = grafo.indice_ranking
        grafo.consultas_grado = 0

        ranking(grafo, 1)
        ranking(grafo, 20)
        ranking(grafo, 0)

        self.assertIs(grafo.indice_ranking, indice_original)
        self.assertEqual(grafo.consultas_grado, 0)

    def test_independencia_del_orden_de_insercion(self):
        usuarios = (50, 10, 90, 300, 700, 1000)
        aristas = (
            Edge(10, 50, 0),
            Edge(10, 90, 4),
            Edge(10, 300, 5),
            Edge(50, 90, 7),
        )
        normal = crear_grafo(usuarios, aristas)
        invertido = crear_grafo(tuple(reversed(usuarios)), tuple(reversed(aristas)))
        inicializar_ranking(normal)
        inicializar_ranking(invertido)

        self.assertEqual(ranking(normal, 20), ranking(invertido, 20))

    def test_coincide_con_referencia_ordenada(self):
        grafo = crear_grafo()
        inicializar_ranking(grafo)

        for k in (0, 1, 3, len(grafo.nodes), 100):
            with self.subTest(k=k):
                self.assertEqual(ranking(grafo, k), referencia_ranking(grafo, k))

    def test_indice_no_inicializado(self):
        with self.assertRaisesRegex(ValueError, "índice de ranking"):
            ranking(crear_grafo(), 3)


if __name__ == "__main__":
    unittest.main()
