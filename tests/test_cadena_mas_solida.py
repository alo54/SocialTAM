import math
import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from operaciones.cadena_mas_solida import cadena_mas_solida


class GrafoConConteo(Graph):
    def __init__(self) -> None:
        super().__init__()
        self.consultas_vecinos: dict[int, int] = {}

    def vecinos(self, u: int):
        self.consultas_vecinos[u] = self.consultas_vecinos.get(u, 0) + 1
        return super().vecinos(u)


def crear_grafo(
    usuarios: tuple[int, ...],
    aristas: tuple[Edge, ...],
    clase_grafo: type[Graph] = Graph,
) -> Graph:
    grafo = clase_grafo()
    for usuario in usuarios:
        grafo.agregar_usuario(Node(usuario, f"Usuario {usuario}", "Carrera", 1))
    for arista in aristas:
        grafo.insertar_arista(arista)
    return grafo


def costo_de_cadena(grafo: Graph, cadena: list[int]) -> float:
    return sum(
        1.0 / (1 + grafo.adj[a][b].interacciones_mes)
        for a, b in zip(cadena, cadena[1:])
    )


def costo_minimo_exhaustivo(grafo: Graph, origen: int, destino: int) -> float | None:
    """Referencia independiente: enumera todos los caminos simples."""
    mejor = None
    pendientes = [(origen, frozenset({origen}), 0.0)]

    while pendientes:
        actual, visitados, costo = pendientes.pop()
        if actual == destino:
            mejor = costo if mejor is None else min(mejor, costo)
            continue

        for vecino, amistad in grafo.vecinos(actual):
            if vecino not in visitados:
                pendientes.append(
                    (
                        vecino,
                        visitados | {vecino},
                        costo + 1.0 / (1 + amistad.interacciones_mes),
                    )
                )

    return mejor


class TestCadenaMasSolida(unittest.TestCase):
    def test_camino_largo_puede_ser_mas_solido(self):
        grafo = crear_grafo(
            (10, 25, 40, 99),
            (
                Edge(10, 99, 1),
                Edge(10, 25, 9),
                Edge(25, 40, 9),
                Edge(40, 99, 9),
            ),
        )

        solidez, cadena = cadena_mas_solida(grafo, 10, 99)

        self.assertEqual(cadena, [10, 25, 40, 99])
        self.assertAlmostEqual(solidez, 10 / 3)

    def test_amistad_con_cero_interacciones(self):
        grafo = crear_grafo((7, 80), (Edge(7, 80, 0),))

        self.assertEqual(cadena_mas_solida(grafo, 7, 80), (1.0, [7, 80]))

    def test_ciclo_no_repite_usuarios(self):
        grafo = crear_grafo(
            (5, 20, 60, 110),
            (
                Edge(5, 20, 4),
                Edge(20, 60, 4),
                Edge(60, 5, 0),
                Edge(60, 110, 4),
            ),
        )

        solidez, cadena = cadena_mas_solida(grafo, 5, 110)

        self.assertEqual(cadena, [5, 20, 60, 110])
        self.assertAlmostEqual(solidez, 5 / 3)
        self.assertEqual(len(cadena), len(set(cadena)))

    def test_descarta_entrada_obsoleta_del_heap(self):
        grafo = crear_grafo(
            (10, 20, 30, 90),
            (
                Edge(10, 20, 1),
                Edge(10, 30, 9),
                Edge(30, 20, 9),
                Edge(20, 90, 0),
            ),
            GrafoConConteo,
        )

        solidez, cadena = cadena_mas_solida(grafo, 10, 90)

        self.assertEqual(cadena, [10, 30, 20, 90])
        self.assertAlmostEqual(solidez, 5 / 6)
        self.assertEqual(grafo.consultas_vecinos[20], 1)

    def test_empate_determinista_independiente_del_orden(self):
        aristas = (
            Edge(50, 30, 3),
            Edge(30, 90, 3),
            Edge(50, 20, 3),
            Edge(20, 90, 3),
        )
        normal = crear_grafo((50, 30, 90, 20), aristas)
        invertido = crear_grafo((20, 90, 30, 50), tuple(reversed(aristas)))

        esperado = (2.0, [50, 20, 90])
        self.assertEqual(cadena_mas_solida(normal, 50, 90), esperado)
        self.assertEqual(cadena_mas_solida(invertido, 50, 90), esperado)

    def test_componentes_desconectadas_y_usuario_aislado(self):
        grafo = crear_grafo(
            (2, 40, 300, 900, 1200),
            (Edge(2, 40, 8), Edge(300, 900, 8)),
        )

        self.assertIsNone(cadena_mas_solida(grafo, 2, 900))
        self.assertIsNone(cadena_mas_solida(grafo, 2, 1200))

    def test_origen_igual_a_destino(self):
        grafo = crear_grafo((17,), ())

        solidez, cadena = cadena_mas_solida(grafo, 17, 17)

        self.assertTrue(math.isinf(solidez))
        self.assertEqual(cadena, [17])

    def test_valida_ambos_usuarios(self):
        grafo = crear_grafo((10, 20), (Edge(10, 20, 1),))

        with self.subTest(extremo="origen"):
            with self.assertRaisesRegex(ValueError, "No existe el usuario 999"):
                cadena_mas_solida(grafo, 999, 20)
        with self.subTest(extremo="destino"):
            with self.assertRaisesRegex(ValueError, "No existe el usuario 999"):
                cadena_mas_solida(grafo, 10, 999)

    def test_coincide_con_referencia_exhaustiva(self):
        grafo = crear_grafo(
            (3, 14, 27, 50, 88, 101),
            (
                Edge(3, 14, 0),
                Edge(3, 27, 5),
                Edge(14, 27, 8),
                Edge(14, 50, 2),
                Edge(27, 50, 1),
                Edge(27, 88, 6),
                Edge(50, 88, 3),
                Edge(88, 101, 4),
                Edge(14, 101, 0),
            ),
        )

        for origen in grafo.nodes:
            for destino in grafo.nodes:
                if origen == destino:
                    continue
                with self.subTest(origen=origen, destino=destino):
                    referencia = costo_minimo_exhaustivo(grafo, origen, destino)
                    resultado = cadena_mas_solida(grafo, origen, destino)
                    self.assertIsNotNone(resultado)
                    solidez, cadena = resultado
                    self.assertEqual(cadena[0], origen)
                    self.assertEqual(cadena[-1], destino)
                    self.assertAlmostEqual(costo_de_cadena(grafo, cadena), referencia)
                    self.assertAlmostEqual(solidez, 1.0 / referencia)


if __name__ == "__main__":
    unittest.main()
