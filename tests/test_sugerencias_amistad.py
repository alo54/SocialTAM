import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from operaciones.sugerencias_amistad import sugerencias_amistad


def crear_grafo(usuarios: tuple[int, ...], aristas: tuple[Edge, ...]) -> Graph:
    grafo = Graph()
    for usuario in usuarios:
        grafo.agregar_usuario(Node(usuario, f"Usuario {usuario}", "Carrera", 1))
    for arista in aristas:
        grafo.insertar_arista(arista)
    return grafo


def sugerencias_por_interseccion(grafo: Graph, usuario: int) -> list[tuple[int, int]]:
    """Referencia independiente que revisa todos los usuarios del grafo."""
    grafo.validar_usuario(usuario)
    amigos = set(grafo.adj[usuario])
    resultado = []

    for candidato in grafo.nodes:
        if candidato == usuario or candidato in amigos:
            continue
        cantidad = len(amigos & set(grafo.adj[candidato]))
        if cantidad > 0:
            resultado.append((candidato, cantidad))

    return sorted(resultado, key=lambda par: (-par[1], par[0]))


def grafo_principal(aristas_invertidas: bool = False) -> Graph:
    aristas = (
        Edge(100, 10, 8),
        Edge(100, 30, 0),
        Edge(100, 70, 5),
        Edge(10, 200, 0),
        Edge(10, 300, 4),
        Edge(10, 400, 2),
        Edge(30, 50, 6),
        Edge(30, 300, 1),
        Edge(30, 400, 9),
        Edge(70, 400, 3),
        Edge(10, 30, 7),
        Edge(300, 400, 2),
        Edge(900, 1200, 11),
    )
    if aristas_invertidas:
        aristas = tuple(reversed(aristas))
    return crear_grafo(
        (100, 10, 30, 70, 50, 200, 300, 400, 900, 1200, 5000),
        aristas,
    )


class TestSugerenciasAmistad(unittest.TestCase):
    def test_conteos_orden_exclusiones_ciclos_y_peso_cero(self):
        grafo = grafo_principal()

        resultado = sugerencias_amistad(grafo, 100)

        self.assertEqual(resultado, [(400, 3), (300, 2), (50, 1), (200, 1)])
        ids = {usuario for usuario, _ in resultado}
        self.assertNotIn(100, ids)
        self.assertTrue(ids.isdisjoint({10, 30, 70}))

    def test_independencia_del_orden_de_insercion(self):
        normal = grafo_principal()
        invertido = grafo_principal(aristas_invertidas=True)

        self.assertEqual(
            sugerencias_amistad(normal, 100),
            sugerencias_amistad(invertido, 100),
        )

    def test_usuario_aislado_y_ausencia_de_sugerencias(self):
        grafo = crear_grafo(
            (5, 20, 80, 300),
            (Edge(5, 20, 0), Edge(5, 80, 4), Edge(20, 80, 2)),
        )

        with self.subTest(caso="aislado"):
            self.assertEqual(sugerencias_amistad(grafo, 300), [])
        with self.subTest(caso="todos ya son amigos"):
            self.assertEqual(sugerencias_amistad(grafo, 5), [])

    def test_usuario_inexistente(self):
        grafo = crear_grafo((10,), ())

        with self.assertRaisesRegex(ValueError, "No existe el usuario 999"):
            sugerencias_amistad(grafo, 999)

    def test_consulta_no_modifica_el_grafo(self):
        grafo = grafo_principal()
        nodos_antes = dict(grafo.nodes)
        adyacencias_antes = {
            usuario: dict(vecinos) for usuario, vecinos in grafo.adj.items()
        }
        aristas_antes = list(grafo.aristas())
        cantidad_antes = grafo.num_aristas

        sugerencias_amistad(grafo, 100)

        self.assertEqual(grafo.nodes, nodos_antes)
        self.assertEqual(grafo.adj, adyacencias_antes)
        self.assertEqual(list(grafo.aristas()), aristas_antes)
        self.assertEqual(grafo.num_aristas, cantidad_antes)

    def test_coincide_con_referencia_por_interseccion(self):
        grafo = grafo_principal()

        for usuario in grafo.nodes:
            with self.subTest(usuario=usuario):
                self.assertEqual(
                    sugerencias_amistad(grafo, usuario),
                    sugerencias_por_interseccion(grafo, usuario),
                )


if __name__ == "__main__":
    unittest.main()
