import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from operaciones.red_troncal import red_troncal


def crear_grafo(usuarios: tuple[int, ...], aristas: tuple[Edge, ...]) -> Graph:
    grafo = Graph()
    for usuario in usuarios:
        grafo.agregar_usuario(Node(usuario, f"Usuario {usuario}", "Carrera", 1))
    for arista in aristas:
        grafo.insertar_arista(arista)
    return grafo


def clave_arista(arista: Edge) -> tuple[int, int, int]:
    return (
        min(arista.usuario_a, arista.usuario_b),
        max(arista.usuario_a, arista.usuario_b),
        arista.interacciones_mes,
    )


def kruskal_referencia(grafo: Graph) -> tuple[list[Edge], int]:
    """Referencia independiente para el bosque de expansión máximo."""
    padre = {usuario: usuario for usuario in grafo.nodes}
    tamano = {usuario: 1 for usuario in grafo.nodes}

    def representante(usuario: int) -> int:
        while usuario != padre[usuario]:
            padre[usuario] = padre[padre[usuario]]
            usuario = padre[usuario]
        return usuario

    def unir(a: int, b: int) -> bool:
        raiz_a = representante(a)
        raiz_b = representante(b)
        if raiz_a == raiz_b:
            return False
        if tamano[raiz_a] < tamano[raiz_b]:
            raiz_a, raiz_b = raiz_b, raiz_a
        padre[raiz_b] = raiz_a
        tamano[raiz_a] += tamano[raiz_b]
        return True

    elegidas = []
    for arista in sorted(
        grafo.aristas(),
        key=lambda e: (
            -e.interacciones_mes,
            min(e.usuario_a, e.usuario_b),
            max(e.usuario_a, e.usuario_b),
        ),
    ):
        if unir(arista.usuario_a, arista.usuario_b):
            elegidas.append(arista)

    return elegidas, sum(arista.interacciones_mes for arista in elegidas)


def componentes(
    usuarios: set[int], aristas: list[Edge] | tuple[Edge, ...]
) -> set[frozenset[int]]:
    adyacencias = {usuario: set() for usuario in usuarios}
    for arista in aristas:
        adyacencias[arista.usuario_a].add(arista.usuario_b)
        adyacencias[arista.usuario_b].add(arista.usuario_a)

    pendientes = set(usuarios)
    resultado = set()
    while pendientes:
        inicio = min(pendientes)
        componente = {inicio}
        pila = [inicio]
        pendientes.remove(inicio)
        while pila:
            actual = pila.pop()
            for vecino in adyacencias[actual]:
                if vecino in pendientes:
                    pendientes.remove(vecino)
                    componente.add(vecino)
                    pila.append(vecino)
        resultado.add(frozenset(componente))
    return resultado


def tiene_ciclo(usuarios: set[int], aristas: list[Edge]) -> bool:
    padre = {usuario: usuario for usuario in usuarios}

    def representante(usuario: int) -> int:
        while usuario != padre[usuario]:
            usuario = padre[usuario]
        return usuario

    for arista in aristas:
        raiz_a = representante(arista.usuario_a)
        raiz_b = representante(arista.usuario_b)
        if raiz_a == raiz_b:
            return True
        padre[raiz_b] = raiz_a
    return False


class TestRedTroncal(unittest.TestCase):
    def test_grafo_conexo_con_ciclos_y_maximo_conocido(self):
        grafo = crear_grafo(
            (10, 30, 70, 100),
            (
                Edge(10, 30, 8),
                Edge(10, 70, 4),
                Edge(30, 70, 7),
                Edge(30, 100, 3),
                Edge(70, 100, 6),
                Edge(10, 100, 1),
            ),
        )

        aristas, peso = red_troncal(grafo)

        self.assertEqual(
            {clave_arista(arista) for arista in aristas},
            {(10, 30, 8), (30, 70, 7), (70, 100, 6)},
        )
        self.assertEqual(peso, 21)
        self.assertFalse(tiene_ciclo(set(grafo.nodes), aristas))

    def test_desconectado_aislado_y_peso_cero(self):
        grafo = crear_grafo(
            (2, 20, 50, 200, 900, 1000),
            (
                Edge(2, 20, 5),
                Edge(20, 50, 4),
                Edge(2, 50, 1),
                Edge(200, 900, 0),
            ),
        )

        aristas, peso = red_troncal(grafo)

        self.assertEqual(peso, 9)
        self.assertIn((200, 900, 0), {clave_arista(a) for a in aristas})
        self.assertEqual(
            componentes(set(grafo.nodes), aristas),
            componentes(set(grafo.nodes), tuple(grafo.aristas())),
        )
        numero_componentes = len(componentes(set(grafo.nodes), aristas))
        self.assertEqual(len(aristas), len(grafo.nodes) - numero_componentes)

    def test_grafo_vacio(self):
        self.assertEqual(red_troncal(Graph()), ([], 0))

    def test_solo_usuarios_aislados(self):
        grafo = crear_grafo((4, 80, 300), ())

        aristas, peso = red_troncal(grafo)

        self.assertEqual((aristas, peso), ([], 0))
        self.assertEqual(len(aristas), len(grafo.nodes) - 3)

    def test_empates_deterministas_e_independencia_del_orden(self):
        aristas = (
            Edge(50, 10, 5),
            Edge(90, 50, 5),
            Edge(30, 90, 5),
            Edge(10, 30, 5),
            Edge(50, 30, 5),
            Edge(10, 90, 5),
        )
        normal = crear_grafo((50, 10, 90, 30), aristas)
        invertido = crear_grafo((30, 90, 10, 50), tuple(reversed(aristas)))

        resultado_normal = red_troncal(normal)
        resultado_invertido = red_troncal(invertido)

        claves_normal = [clave_arista(a) for a in resultado_normal[0]]
        claves_invertido = [clave_arista(a) for a in resultado_invertido[0]]
        self.assertEqual(claves_normal, claves_invertido)
        self.assertEqual(claves_normal, [(10, 30, 5), (10, 50, 5), (10, 90, 5)])
        self.assertEqual(resultado_normal[1], 15)

    def test_preserva_las_aristas_y_sus_pesos_originales(self):
        aristas_originales = (Edge(7, 40, 12), Edge(40, 300, 0))
        grafo = crear_grafo((7, 40, 300), aristas_originales)

        elegidas, peso = red_troncal(grafo)

        self.assertEqual(elegidas, list(aristas_originales))
        self.assertIs(elegidas[0], aristas_originales[0])
        self.assertIs(elegidas[1], aristas_originales[1])
        self.assertEqual(peso, 12)

    def test_coincide_con_kruskal_independiente(self):
        grafos = (
            crear_grafo(
                (1, 9, 25, 60, 140),
                (
                    Edge(1, 9, 3),
                    Edge(1, 25, 11),
                    Edge(9, 25, 8),
                    Edge(9, 60, 6),
                    Edge(25, 60, 2),
                    Edge(25, 140, 9),
                    Edge(60, 140, 7),
                ),
            ),
            crear_grafo(
                (3, 17, 44, 101, 500, 900),
                (
                    Edge(3, 17, 0),
                    Edge(17, 44, 4),
                    Edge(3, 44, 4),
                    Edge(101, 500, 2),
                ),
            ),
        )

        for grafo in grafos:
            with self.subTest(usuarios=tuple(grafo.nodes)):
                prim_aristas, prim_peso = red_troncal(grafo)
                kruskal_aristas, kruskal_peso = kruskal_referencia(grafo)
                self.assertEqual(prim_peso, kruskal_peso)
                self.assertEqual(len(prim_aristas), len(kruskal_aristas))
                self.assertFalse(tiene_ciclo(set(grafo.nodes), prim_aristas))
                self.assertEqual(
                    componentes(set(grafo.nodes), prim_aristas),
                    componentes(set(grafo.nodes), tuple(grafo.aristas())),
                )


if __name__ == "__main__":
    unittest.main()
