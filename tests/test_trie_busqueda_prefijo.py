import unittest

from estructuras.graph import Graph
from estructuras.node import Node
from estructuras.trie import Trie
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres


NOMBRES = (
    (105, "Ana"),
    (901, "Ana"),
    (7, "Ana María López"),
    (42, "ANA"),
    (300, "Ángela Ruiz"),
    (99, "ángel Pérez"),
    (500, "José Luis"),
    (12, "Josefina Díaz"),
    (800, "María José"),
)


def crear_trie(nombres=NOMBRES) -> Trie:
    trie = Trie()
    for usuario_id, nombre in nombres:
        trie.insertar(nombre, usuario_id)
    return trie


def crear_grafo(nombres=NOMBRES) -> Graph:
    grafo = Graph()
    for usuario_id, nombre in nombres:
        grafo.agregar_usuario(Node(usuario_id, nombre, "Carrera", 1))
    return grafo


def referencia_lineal(grafo: Graph, prefijo: str) -> list[int]:
    normalizado = prefijo.casefold()
    return sorted(
        usuario.id
        for usuario in grafo.nodes.values()
        if usuario.nombre.casefold().startswith(normalizado)
    )


class TestTrie(unittest.TestCase):
    def test_trie_vacio(self):
        trie = Trie()

        self.assertEqual(trie.buscar_prefijo("ana"), [])
        self.assertEqual(trie.buscar_prefijo(""), [])

    def test_prefijos_longitudes_caso_y_nombres_compuestos(self):
        trie = crear_trie()

        self.assertEqual(trie.buscar_prefijo("ANA"), [7, 42, 105, 901])
        self.assertEqual(trie.buscar_prefijo("ana m"), [7])
        self.assertEqual(trie.buscar_prefijo("José Luis"), [500])
        self.assertEqual(trie.buscar_prefijo("m"), [800])

    def test_acentos_se_conservan(self):
        trie = crear_trie()

        self.assertEqual(trie.buscar_prefijo("ÁNG"), [99, 300])
        self.assertEqual(trie.buscar_prefijo("ang"), [])
        self.assertEqual(trie.buscar_prefijo("jose"), [12])
        self.assertEqual(trie.buscar_prefijo("josé"), [500])

    def test_nombre_completo_tambien_es_prefijo_y_nombres_identicos(self):
        trie = crear_trie()

        self.assertEqual(trie.buscar_prefijo("ana"), [7, 42, 105, 901])
        self.assertEqual(trie.buscar_prefijo("ana "), [7])

    def test_prefijo_inexistente_y_vacio(self):
        trie = crear_trie()

        self.assertEqual(trie.buscar_prefijo("zzz"), [])
        self.assertEqual(trie.buscar_prefijo(""), sorted(id for id, _ in NOMBRES))

    def test_independencia_del_orden_de_insercion(self):
        normal = crear_trie()
        invertido = crear_trie(tuple(reversed(NOMBRES)))

        for prefijo in ("", "a", "ana", "áng", "jos", "maría"):
            with self.subTest(prefijo=prefijo):
                self.assertEqual(
                    normal.buscar_prefijo(prefijo),
                    invertido.buscar_prefijo(prefijo),
                )


class TestBusquedaPrefijo(unittest.TestCase):
    def setUp(self):
        self.grafo = crear_grafo()
        inicializar_indice_nombres(self.grafo)

    def test_prefijo_de_tres_letras_y_ids_no_consecutivos(self):
        self.assertEqual(busqueda_prefijo(self.grafo, "ana"), [7, 42, 105, 901])

    def test_reutiliza_el_mismo_indice(self):
        indice_original = self.grafo.indice_nombres

        busqueda_prefijo(self.grafo, "a")
        busqueda_prefijo(self.grafo, "jos")
        busqueda_prefijo(self.grafo, "")

        self.assertIs(self.grafo.indice_nombres, indice_original)

    def test_nombres_originales_no_se_modifican(self):
        nombres_originales = {
            usuario.id: usuario.nombre for usuario in self.grafo.nodes.values()
        }

        busqueda_prefijo(self.grafo, "ÁNG")

        self.assertEqual(
            {usuario.id: usuario.nombre for usuario in self.grafo.nodes.values()},
            nombres_originales,
        )

    def test_indice_no_inicializado(self):
        grafo = crear_grafo()

        with self.assertRaisesRegex(ValueError, "índice de nombres"):
            busqueda_prefijo(grafo, "ana")

    def test_coincide_con_referencia_lineal(self):
        for prefijo in ("", "a", "ANA", "ana ", "áng", "ang", "jos", "zzz"):
            with self.subTest(prefijo=prefijo):
                self.assertEqual(
                    busqueda_prefijo(self.grafo, prefijo),
                    referencia_lineal(self.grafo, prefijo),
                )


if __name__ == "__main__":
    unittest.main()
