import random
import unittest

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from estructuras.skip_list import SkipList
from operaciones.agregar_amistad import agregar_amistad
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.cadena_mas_solida import cadena_mas_solida
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.grados_separacion import grados_separacion
from operaciones.ranking import inicializar_ranking, ranking
from operaciones.red_troncal import red_troncal
from operaciones.sugerencias_amistad import sugerencias_amistad
from operaciones.usuarios_a_k_saltos import usuarios_a_k_saltos


USUARIOS = (40, 5, 90, 300, 700, 1000)
ARISTAS = (
    Edge(5, 40, 0),
    Edge(5, 90, 8),
    Edge(40, 300, 3),
)


def crear_grafo(
    usuarios: tuple[int, ...] = USUARIOS,
    aristas: tuple[Edge, ...] = ARISTAS,
) -> Graph:
    grafo = Graph()
    for usuario_id in usuarios:
        grafo.agregar_usuario(
            Node(usuario_id, f"Usuario {usuario_id}", "Carrera", 1)
        )
    for arista in aristas:
        grafo.insertar_arista(arista)
    inicializar_indice_nombres(grafo)
    inicializar_ranking(grafo)
    return grafo


def referencia_ranking(grafo: Graph) -> list[tuple[int, int]]:
    return sorted(
        ((usuario_id, grafo.grado(usuario_id)) for usuario_id in grafo.nodes),
        key=lambda par: (-par[1], par[0]),
    )


def aristas_normalizadas(grafo: Graph) -> set[tuple[int, int, int]]:
    return {
        (
            min(arista.usuario_a, arista.usuario_b),
            max(arista.usuario_a, arista.usuario_b),
            arista.interacciones_mes,
        )
        for arista in grafo.aristas()
    }


def estado(grafo: Graph) -> tuple:
    return (
        aristas_normalizadas(grafo),
        grafo.num_aristas,
        ranking(grafo, len(grafo.nodes) + 1),
        id(grafo.indice_ranking),
        id(grafo.indice_nombres),
    )


def nodos_por_clave(indice: SkipList) -> dict[tuple[int, int], object]:
    resultado = {}
    actual = indice.cabeza.siguientes[0]
    while actual is not None:
        resultado[actual.clave] = actual
        actual = actual.siguientes[0]
    return resultado


def comprobar_consistencia(grafo: Graph) -> None:
    esperado = referencia_ranking(grafo)
    assert ranking(grafo, len(grafo.nodes) + 10) == esperado
    assert len(grafo.indice_ranking) == len(grafo.nodes)
    for usuario_id, grado in esperado:
        assert grafo.indice_ranking.buscar((-grado, usuario_id))
    assert sum(grafo.grado(u) for u in grafo.nodes) == 2 * grafo.num_aristas


class SkipListQueFalla(SkipList):
    def __init__(self) -> None:
        super().__init__(semilla=31)
        self.llave_que_falla: tuple[int, int] | None = None

    def insertar(self, clave: tuple[int, int]) -> bool:
        if clave == self.llave_que_falla:
            return False
        return super().insertar(clave)


class TestAgregarAmistad(unittest.TestCase):
    def test_agrega_valida_y_actualiza_ranking(self):
        grafo = crear_grafo()
        indice = grafo.indice_ranking
        trie = grafo.indice_nombres

        agregar_amistad(grafo, 40, 90, 6)

        self.assertTrue(grafo.son_amigos(40, 90))
        self.assertTrue(grafo.son_amigos(90, 40))
        self.assertEqual(grafo.adj[40][90].interacciones_mes, 6)
        self.assertEqual(grafo.num_aristas, 4)
        self.assertEqual(
            ranking(grafo, 10),
            [(40, 3), (5, 2), (90, 2), (300, 1), (700, 0), (1000, 0)],
        )
        self.assertIs(grafo.indice_ranking, indice)
        self.assertIs(grafo.indice_nombres, trie)

    def test_agrega_peso_cero_ids_no_consecutivos(self):
        grafo = crear_grafo()

        agregar_amistad(grafo, 700, 1000, 0)

        self.assertEqual(grafo.adj[700][1000].interacciones_mes, 0)
        self.assertEqual(grafo.grado(700), 1)
        self.assertEqual(grafo.grado(1000), 1)
        comprobar_consistencia(grafo)

    def test_operaciones_invalidas_no_cambian_estructuras(self):
        casos = (
            ("duplicada", (5, 40, 2), ValueError),
            ("autoamistad", (40, 40, 2), ValueError),
            ("peso negativo", (40, 90, -1), ValueError),
            ("usuario a inexistente", (999, 90, 1), ValueError),
            ("usuario b inexistente", (40, 999, 1), ValueError),
        )
        for nombre, argumentos, error in casos:
            with self.subTest(caso=nombre):
                grafo = crear_grafo()
                antes = estado(grafo)
                with self.assertRaises(error):
                    agregar_amistad(grafo, *argumentos)
                self.assertEqual(estado(grafo), antes)


class TestEliminarAmistad(unittest.TestCase):
    def test_elimina_valida_y_ultima_amistad(self):
        grafo = crear_grafo()
        eliminar_amistad(grafo, 40, 300)

        self.assertFalse(grafo.son_amigos(40, 300))
        self.assertFalse(grafo.son_amigos(300, 40))
        self.assertEqual(grafo.grado(300), 0)
        self.assertEqual(grafo.num_aristas, 2)
        self.assertIn((300, 0), ranking(grafo, 10))
        comprobar_consistencia(grafo)

    def test_eliminacion_invalida_no_cambia_estructuras(self):
        casos = (
            ("amistad inexistente", (90, 300)),
            ("usuario a inexistente", (999, 90)),
            ("usuario b inexistente", (40, 999)),
        )
        for nombre, argumentos in casos:
            with self.subTest(caso=nombre):
                grafo = crear_grafo()
                antes = estado(grafo)
                with self.assertRaises(ValueError):
                    eliminar_amistad(grafo, *argumentos)
                self.assertEqual(estado(grafo), antes)


class TestConsistenciaModificaciones(unittest.TestCase):
    def test_solo_cambian_nodos_afectados_y_no_se_reconstruyen_indices(self):
        grafo = crear_grafo()
        indice = grafo.indice_ranking
        trie = grafo.indice_nombres
        nodos_antes = nodos_por_clave(indice)

        agregar_amistad(grafo, 40, 90, 4)

        nodos_despues = nodos_por_clave(indice)
        for clave, nodo in nodos_antes.items():
            if clave[1] not in {40, 90}:
                self.assertIs(nodos_despues[clave], nodo)
        self.assertIs(grafo.indice_ranking, indice)
        self.assertIs(grafo.indice_nombres, trie)

    def test_recupera_grafo_y_ranking_si_falla_actualizacion(self):
        for operacion, argumentos, llave_fallida in (
            (agregar_amistad, (40, 90, 4), (-3, 40)),
            (eliminar_amistad, (40, 300), (-1, 40)),
        ):
            with self.subTest(operacion=operacion.__name__):
                grafo = crear_grafo()
                indice_fallido = SkipListQueFalla()
                for usuario_id, grado in referencia_ranking(grafo):
                    indice_fallido.insertar((-grado, usuario_id))
                grafo.indice_ranking = indice_fallido
                indice_fallido.llave_que_falla = llave_fallida
                antes = estado(grafo)

                with self.assertRaises(RuntimeError):
                    operacion(grafo, *argumentos)

                self.assertEqual(estado(grafo), antes)
                comprobar_consistencia(grafo)

    def test_detecta_indice_no_inicializado_o_inconsistente_antes_de_cambiar(self):
        grafo = crear_grafo()
        grafo.indice_ranking = None
        aristas_antes = aristas_normalizadas(grafo)
        with self.assertRaisesRegex(ValueError, "índice de ranking"):
            agregar_amistad(grafo, 40, 90, 1)
        self.assertEqual(aristas_normalizadas(grafo), aristas_antes)

        grafo = crear_grafo()
        grafo.indice_ranking.eliminar((-2, 40))
        aristas_antes = aristas_normalizadas(grafo)
        with self.assertRaisesRegex(RuntimeError, "llave anterior"):
            eliminar_amistad(grafo, 40, 300)
        self.assertEqual(aristas_normalizadas(grafo), aristas_antes)

    def test_secuencias_repetidas(self):
        grafo = crear_grafo()
        inicial = estado(grafo)

        for _ in range(20):
            agregar_amistad(grafo, 700, 1000, 0)
            comprobar_consistencia(grafo)
            eliminar_amistad(grafo, 700, 1000)
            comprobar_consistencia(grafo)

        self.assertEqual(estado(grafo), inicial)

    def test_secuencia_aleatoria_reproducible(self):
        usuarios = tuple(range(10, 22))
        grafo = crear_grafo(usuarios, ())
        aleatorio = random.Random(2027)

        for _ in range(400):
            a, b = aleatorio.sample(usuarios, 2)
            if grafo.son_amigos(a, b):
                eliminar_amistad(grafo, a, b)
            else:
                agregar_amistad(grafo, a, b, aleatorio.randint(0, 20))
            comprobar_consistencia(grafo)

    def test_funcionalidades_anteriores_reflejan_cambios(self):
        grafo = Graph()
        for usuario_id, nombre in (
            (1, "Alicia"),
            (2, "Bruno"),
            (3, "Carla"),
            (4, "Diana"),
            (5, "Elena"),
        ):
            grafo.agregar_usuario(Node(usuario_id, nombre, "Carrera", 1))
        for arista in (Edge(1, 2, 1), Edge(2, 3, 4), Edge(3, 4, 2)):
            grafo.insertar_arista(arista)
        inicializar_indice_nombres(grafo)
        inicializar_ranking(grafo)

        agregar_amistad(grafo, 1, 3, 10)

        self.assertEqual(grados_separacion(grafo, 1, 3), 1)
        self.assertEqual(cadena_mas_solida(grafo, 1, 4)[1], [1, 3, 4])
        self.assertEqual(red_troncal(grafo)[1], 16)
        self.assertEqual(sugerencias_amistad(grafo, 1), [(4, 1)])
        self.assertEqual(busqueda_prefijo(grafo, "ali"), [1])
        self.assertEqual(
            ranking(grafo, 10), [(3, 3), (1, 2), (2, 2), (4, 1), (5, 0)]
        )

        eliminar_amistad(grafo, 2, 3)

        self.assertEqual(grados_separacion(grafo, 2, 4), 3)
        self.assertEqual(usuarios_a_k_saltos(grafo, 2, 2), [1, 3])
        self.assertEqual(cadena_mas_solida(grafo, 1, 4)[1], [1, 3, 4])
        self.assertEqual(red_troncal(grafo)[1], 13)
        self.assertEqual(sugerencias_amistad(grafo, 2), [(3, 1)])
        self.assertEqual(busqueda_prefijo(grafo, "CAR"), [3])
        self.assertEqual(
            ranking(grafo, 10), [(1, 2), (3, 2), (2, 1), (4, 1), (5, 0)]
        )


if __name__ == "__main__":
    unittest.main()
