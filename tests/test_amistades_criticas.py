import random
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from unittest.mock import patch

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from main import interfaz
from operaciones.agregar_amistad import agregar_amistad
from operaciones.amistades_criticas import (
    AmistadCritica,
    ComponenteCritica,
    amistades_criticas,
)
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.ranking import inicializar_ranking, ranking


def crear_grafo(usuarios, aristas=()) -> Graph:
    grafo = Graph()
    for u in usuarios:
        grafo.agregar_usuario(Node(u, f"Usuario {u}", "Carrera", 1))
    for a, b, peso in aristas:
        grafo.insertar_arista(Edge(a, b, peso))
    return grafo


def alcanzables(
    grafo: Graph, inicio: int, ignorada: tuple[int, int] | None = None
) -> set[int]:
    visitados = {inicio}
    pendientes = [inicio]
    while pendientes:
        u = pendientes.pop()
        for v, _ in grafo.vecinos(u):
            if v not in visitados and (u, v) != ignorada and (v, u) != ignorada:
                visitados.add(v)
                pendientes.append(v)
    return visitados


def referencia_por_conectividad(grafo: Graph) -> list[ComponenteCritica]:
    componentes = {}
    por_usuario = {}
    for u in sorted(grafo.nodes):
        if u not in por_usuario:
            grupo = alcanzables(grafo, u)
            componente = ComponenteCritica(u, len(grupo), [])
            componentes[u] = componente
            for v in grupo:
                por_usuario[v] = componente

    for arista in grafo.aristas():
        a, b = sorted((arista.usuario_a, arista.usuario_b))
        lado_a = alcanzables(grafo, a, (a, b))
        if b not in lado_a:
            componente = por_usuario[a]
            s = len(lado_a)
            t = componente.num_usuarios - s
            componente.puentes.append(
                AmistadCritica((a, b), arista.interacciones_mes, (s, t), s * t)
            )

    for componente in componentes.values():
        componente.puentes.sort(key=lambda puente: (-puente.impacto, puente.extremos))
    return list(componentes.values())


class TestAmistadesCriticas(unittest.TestCase):
    def test_grafo_vacio(self):
        self.assertEqual(amistades_criticas(Graph()), [])

    def test_usuario_aislado(self):
        self.assertEqual(
            amistades_criticas(crear_grafo([80])),
            [ComponenteCritica(80, 1, [])],
        )

    def test_dos_usuarios_con_peso_cero(self):
        grafo = crear_grafo([90, 7], [(90, 7, 0)])
        self.assertEqual(
            amistades_criticas(grafo),
            [ComponenteCritica(7, 2, [AmistadCritica((7, 90), 0, (1, 1), 1)])],
        )

    def test_cadena_impacto_tamanos_y_desempate(self):
        grafo = crear_grafo(
            [90, 41, 20, 3], [(3, 20, 1), (20, 41, 0), (41, 90, 9)]
        )
        esperados = [
            AmistadCritica((20, 41), 0, (2, 2), 4),
            AmistadCritica((3, 20), 1, (1, 3), 3),
            AmistadCritica((41, 90), 9, (3, 1), 3),
        ]
        self.assertEqual(
            amistades_criticas(grafo), [ComponenteCritica(3, 4, esperados)]
        )

    def test_estrella_tamanos_por_extremo(self):
        grafo = crear_grafo([40, 4, 90, 23], [(40, 90, 7), (40, 23, 8), (40, 4, 3)])
        esperados = [
            AmistadCritica((4, 40), 3, (1, 3), 3),
            AmistadCritica((23, 40), 8, (1, 3), 3),
            AmistadCritica((40, 90), 7, (3, 1), 3),
        ]
        self.assertEqual(
            amistades_criticas(grafo), [ComponenteCritica(4, 4, esperados)]
        )

    def test_ciclo_sin_puentes(self):
        grafo = crear_grafo([30, 10, 20], [(10, 20, 1), (20, 30, 2), (30, 10, 0)])
        self.assertEqual(amistades_criticas(grafo), [ComponenteCritica(10, 3, [])])

    def test_dos_ciclos_unidos_por_un_puente(self):
        grafo = crear_grafo(
            [70, 9, 14, 50, 60, 100],
            [(9, 14, 1), (14, 50, 1), (50, 9, 1), (70, 60, 2),
             (60, 100, 2), (100, 70, 2), (60, 50, 8)],
        )
        self.assertEqual(
            amistades_criticas(grafo),
            [ComponenteCritica(9, 6, [AmistadCritica((50, 60), 8, (3, 3), 9)])],
        )

    def test_componentes_ordenadas_e_independencia_de_insercion(self):
        usuarios = [80, 12, 45, 900, 100, 17]
        aristas = [(80, 45, 2), (45, 12, 0), (12, 80, 7), (900, 100, 2)]
        esperado = [
            ComponenteCritica(12, 3, []),
            ComponenteCritica(17, 1, []),
            ComponenteCritica(100, 2, [AmistadCritica((100, 900), 2, (1, 1), 1)]),
        ]
        self.assertEqual(amistades_criticas(crear_grafo(usuarios, aristas)), esperado)
        invertidas = [(b, a, peso) for a, b, peso in reversed(aristas)]
        self.assertEqual(
            amistades_criticas(crear_grafo(reversed(usuarios), invertidas)), esperado
        )

    def test_cadena_mayor_a_3000(self):
        usuarios = range(0, 6402, 2)
        grafo = crear_grafo(usuarios, ((u, u + 2, 0) for u in usuarios[:-1]))

        componente, = amistades_criticas(grafo)

        self.assertEqual(componente.num_usuarios, 3201)
        self.assertEqual(len(componente.puentes), 3200)
        self.assertEqual(
            componente.puentes[:2],
            [
                AmistadCritica((3198, 3200), 0, (1600, 1601), 1600 * 1601),
                AmistadCritica((3200, 3202), 0, (1601, 1600), 1600 * 1601),
            ],
        )

    def test_agregar_y_eliminar_cambia_los_puentes(self):
        grafo = crear_grafo([10, 40, 80], [(10, 40, 2), (40, 80, 1)])
        inicializar_ranking(grafo)
        inicial = amistades_criticas(grafo)
        self.assertEqual([p.extremos for p in inicial[0].puentes], [(10, 40), (40, 80)])

        agregar_amistad(grafo, 80, 10, 0)
        self.assertEqual(amistades_criticas(grafo), [ComponenteCritica(10, 3, [])])

        eliminar_amistad(grafo, 10, 80)
        self.assertEqual(amistades_criticas(grafo), inicial)

    def test_no_modifica_grafo_ni_indices(self):
        grafo = crear_grafo([30, 70, 100], [(70, 30, 4)])
        inicializar_indice_nombres(grafo)
        inicializar_ranking(grafo)
        nodos = deepcopy(grafo.nodes)
        adyacencias = {u: list(grafo.vecinos(u)) for u in grafo.nodes}
        trie, indice = grafo.indice_nombres, grafo.indice_ranking
        nombres_antes = busqueda_prefijo(grafo, "")
        ranking_antes = ranking(grafo, len(grafo.nodes))

        amistades_criticas(grafo)

        self.assertEqual(grafo.nodes, nodos)
        self.assertEqual(grafo.num_aristas, 1)
        self.assertEqual({u: list(grafo.vecinos(u)) for u in grafo.nodes}, adyacencias)
        for u, vecinos in adyacencias.items():
            for v, arista in vecinos:
                self.assertIs(grafo.adj[u][v], arista)
        self.assertIs(grafo.indice_nombres, trie)
        self.assertIs(grafo.indice_ranking, indice)
        self.assertEqual(busqueda_prefijo(grafo, ""), nombres_antes)
        self.assertEqual(ranking(grafo, len(grafo.nodes)), ranking_antes)

    def test_referencia_en_100_grafos_aleatorios_reproducibles(self):
        azar = random.Random(3411)
        for caso in range(100):
            usuarios = azar.sample(range(-100, 500), azar.randint(0, 12))
            densidad = azar.random()
            aristas = [
                (a, b, azar.randint(0, 9))
                for i, a in enumerate(usuarios)
                for b in usuarios[i + 1:]
                if azar.random() < densidad
            ]
            azar.shuffle(usuarios)
            azar.shuffle(aristas)
            grafo = crear_grafo(usuarios, aristas)
            with self.subTest(caso=caso):
                self.assertEqual(
                    amistades_criticas(grafo), referencia_por_conectividad(grafo)
                )

    def test_opcion_11_muestra_componentes_y_resultados(self):
        grafo = crear_grafo([5, 20, 90], [(20, 5, 0)])
        salida = StringIO()
        with patch("builtins.input", side_effect=["11", "0"]), redirect_stdout(salida):
            interfaz(grafo)
        resultado = salida.getvalue()
        self.assertIn("11. Amistades críticas por componente conexa", resultado)
        self.assertIn("Tiempo de ejecución:", resultado)
        self.assertIn("Componente 5 | Usuarios: 2 | Amistades críticas: 1", resultado)
        self.assertIn("5-20 (0 interacciones/mes): tamaños de grupos: 1 y 1", resultado)
        self.assertIn("pares desconectados: 1", resultado)
        self.assertIn("Componente 90 | Usuarios: 1 | Amistades críticas: 0", resultado)


if __name__ == "__main__":
    unittest.main()
