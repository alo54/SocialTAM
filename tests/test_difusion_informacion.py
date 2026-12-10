import random
import unittest
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
from unittest.mock import patch

from estructuras.edge import Edge
from estructuras.graph import Graph
from estructuras.node import Node
from main import interfaz
from operaciones.agregar_amistad import agregar_amistad
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.difusion_informacion import difusion_informacion, validar_calendario
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.ranking import inicializar_ranking, ranking


def crear_grafo(usuarios, aristas=()) -> Graph:
    grafo = Graph()
    for u in usuarios:
        grafo.agregar_usuario(Node(u, f"Usuario {u}", "Carrera", 1))
    for a, b in aristas:
        grafo.insertar_arista(Edge(a, b, 0))
    return grafo


def optimo_exhaustivo(grafo: Graph, k: int) -> int:
    """Enumera subconjuntos de aristas diarias usando conjuntos de usuarios."""
    usuarios = frozenset(grafo.nodes)
    aristas = tuple((e.usuario_a, e.usuario_b) for e in grafo.aristas())
    for cantidad in range(len(usuarios) + 1):
        estados = {frozenset(iniciales) for iniciales in combinations(usuarios, cantidad)}
        for _ in range(k):
            if usuarios in estados:
                return cantidad
            siguientes = set(estados)
            for informados in estados:
                elegibles = []
                for a, b in aristas:
                    if (a in informados) != (b in informados):
                        elegibles.append((a, b) if a in informados else (b, a))
                maximo = min(len(informados), len(usuarios - informados))
                for t in range(1, maximo + 1):
                    for dia in combinations(elegibles, t):
                        if len({u for par in dia for u in par}) == 2 * t:
                            siguientes.add(informados | {v for _, v in dia})
            estados = siguientes
        if usuarios in estados:
            return cantidad
    raise AssertionError("Informar a todos inicialmente es factible.")


class TestDifusionInformacion(unittest.TestCase):
    def resolver(self, grafo, k, **opciones):
        resultado = difusion_informacion(grafo, k, **opciones)
        self.assertIsNotNone(resultado.calendario)
        self.assertTrue(validar_calendario(
            grafo, resultado.iniciales, resultado.calendario, resultado.cobertura, k
        ))
        self.assertLessEqual(resultado.cota_duplicacion, resultado.cota_inferior)
        self.assertLessEqual(resultado.cota_inferior, resultado.cantidad_inicial)
        return resultado

    def test_vacio_y_aislado(self):
        for usuarios, esperado in (([], ()), ([90], (90,))):
            grafo = crear_grafo(usuarios)
            with self.subTest(usuarios=usuarios):
                sin_plazo = difusion_informacion(grafo)
                self.assertEqual(sin_plazo.iniciales, esperado)
                self.assertIsNone(sin_plazo.calendario)
                self.assertTrue(sin_plazo.optimalidad_demostrada)
                for k in (0, 3):
                    resultado = self.resolver(grafo, k)
                    self.assertEqual(resultado.iniciales, esperado)
                    self.assertEqual(resultado.cobertura, (len(esperado),))
                    self.assertTrue(resultado.optimalidad_demostrada)

    def test_sin_plazo_mayor_grado_y_desempate_por_id(self):
        grafo = crear_grafo([90, 1, 70, 45, 30, 5], [(90, 30), (30, 70), (45, 5)])
        resultado = difusion_informacion(grafo)
        self.assertEqual(resultado.iniciales, (1, 5, 30))
        self.assertEqual(resultado.cota_inferior, 3)
        self.assertTrue(resultado.optimalidad_demostrada)

    def test_plazo_k_cero_y_negativo(self):
        grafo = crear_grafo([3, 100, 25], [(3, 25)])
        resultado = self.resolver(grafo, 0)
        self.assertEqual(resultado.iniciales, (3, 25, 100))
        self.assertEqual(resultado.calendario, ())
        self.assertTrue(resultado.optimalidad_demostrada)
        with self.assertRaisesRegex(ValueError, "k debe ser no negativo"):
            difusion_informacion(grafo, -1)

    def test_completo_k_tres_alcanza_duplicacion(self):
        grafo = crear_grafo(range(8), combinations(range(8), 2))
        resultado = self.resolver(grafo, 3)
        self.assertEqual(resultado.cantidad_inicial, 1)
        self.assertEqual(resultado.cobertura, (1, 2, 4, 8))
        self.assertTrue(resultado.optimalidad_demostrada)

    def test_cadena_k_uno_y_k_enorme(self):
        usuarios = [5, 15, 40, 72, 90]
        grafo = crear_grafo(usuarios, zip(usuarios, usuarios[1:]))
        resultado = self.resolver(grafo, 1)
        self.assertEqual(resultado.cantidad_inicial, 3)
        self.assertTrue(resultado.optimalidad_demostrada)
        resultado = self.resolver(grafo, 10**100)
        self.assertEqual(resultado.cantidad_inicial, 1)
        self.assertLessEqual(len(resultado.calendario), len(usuarios) - 1)
        self.assertTrue(resultado.optimalidad_demostrada)

    def test_estrella_no_alcanza_cota_de_duplicacion(self):
        grafo = crear_grafo(range(6), ((0, v) for v in range(1, 6)))
        resultado = self.resolver(grafo, 3)
        self.assertEqual(resultado.cota_duplicacion, 1)
        self.assertEqual(resultado.cota_inferior, 3)
        self.assertEqual(resultado.cantidad_inicial, 3)
        self.assertEqual(resultado.metodo, "exacto")
        self.assertTrue(resultado.optimalidad_demostrada)

    def test_ciclo_y_componentes_independientes(self):
        grafo = crear_grafo(
            [1, 2, 3, 4, 6, 7, 8], [(1, 2), (2, 3), (3, 4), (4, 1), (6, 7)]
        )
        resultado = self.resolver(grafo, 2)
        self.assertEqual(resultado.cota_duplicacion, 3)
        self.assertEqual(resultado.cantidad_inicial, 3)
        self.assertIn(8, resultado.iniciales)
        self.assertTrue(resultado.optimalidad_demostrada)

    def test_explora_alternativas_que_fallan_en_sus_heuristicas(self):
        # Informar a 4 antes que a 5 desde 0 hace que la cadena tarde un día más.
        grafo = crear_grafo(range(6), [(0, 4), (0, 5), (1, 3), (2, 4), (3, 5)])
        exacto = self.resolver(grafo, 3)
        heuristico = self.resolver(grafo, 3, limite_exacto=0)
        self.assertEqual(exacto.iniciales, (0,))
        self.assertEqual(exacto.calendario[0], ((0, 5),))
        self.assertTrue(exacto.optimalidad_demostrada)
        self.assertEqual(heuristico.cantidad_inicial, 2)
        self.assertFalse(heuristico.optimalidad_demostrada)

    def test_presupuesto_agotado_devuelve_intervalo(self):
        grafo = crear_grafo(range(6), ((0, v) for v in range(1, 6)))
        for presupuesto in (0, 1, 5):
            with self.subTest(presupuesto=presupuesto):
                resultado = self.resolver(grafo, 3, presupuesto_exacto=presupuesto)
                self.assertEqual((resultado.cota_inferior, resultado.cantidad_inicial), (1, 3))
                self.assertIn("agotado", resultado.metodo)
                self.assertFalse(resultado.optimalidad_demostrada)
        certificado = self.resolver(crear_grafo([1, 3], [(1, 3)]), 1, presupuesto_exacto=0)
        self.assertTrue(certificado.optimalidad_demostrada)

    def test_determinismo_ante_insercion_invertida(self):
        usuarios = [100, 8, 3, 7, 5, 70]
        aristas = [(3, 5), (5, 7), (7, 8), (8, 100)]
        a = crear_grafo(usuarios, aristas)
        b = crear_grafo(reversed(usuarios), [(v, u) for u, v in reversed(aristas)])
        self.assertEqual(difusion_informacion(a), difusion_informacion(b))
        for limite in (0, 12):
            self.assertEqual(
                self.resolver(a, 2, limite_exacto=limite),
                self.resolver(b, 2, limite_exacto=limite),
            )

    def test_presupuesto_compartido_independiente_del_orden_de_componentes(self):
        usuarios = list(range(12))
        aristas = [(0, v) for v in range(1, 6)] + [(6, v) for v in range(7, 12)]
        a = crear_grafo(usuarios, aristas)
        b = crear_grafo(reversed(usuarios), reversed(aristas))
        r = self.resolver(a, 3, presupuesto_exacto=350)
        self.assertIn("exacto + heurístico", r.metodo)
        self.assertGreater(r.cota_inferior, r.cota_duplicacion)
        self.assertFalse(r.optimalidad_demostrada)
        self.assertEqual(r, self.resolver(b, 3, presupuesto_exacto=350))

    def test_mutaciones_y_preservacion_del_grafo_y_los_indices(self):
        grafo = crear_grafo([1, 5, 15], [(1, 5)])
        inicializar_indice_nombres(grafo)
        inicializar_ranking(grafo)
        trie, indice = grafo.indice_nombres, grafo.indice_ranking
        claves = ranking(grafo, 3)
        adyacencias = {u: tuple(grafo.vecinos(u)) for u in grafo.nodes}
        antes = self.resolver(grafo, 2)
        self.assertEqual(antes.cantidad_inicial, 2)
        self.assertEqual({u: tuple(grafo.vecinos(u)) for u in grafo.nodes}, adyacencias)
        self.assertEqual(grafo.num_aristas, 1)
        self.assertIs(grafo.indice_nombres, trie)
        self.assertIs(grafo.indice_ranking, indice)
        self.assertEqual(ranking(grafo, 3), claves)
        self.assertEqual(busqueda_prefijo(grafo, "Usuario"), [1, 5, 15])

        agregar_amistad(grafo, 5, 15, 0)
        self.assertEqual(self.resolver(grafo, 2).cantidad_inicial, 1)
        eliminar_amistad(grafo, 5, 15)
        self.assertEqual(self.resolver(grafo, 2), antes)

    def test_referencia_exhaustiva_y_calidad_de_heuristica(self):
        azar = random.Random(923)
        aristas_posibles = tuple(combinations(range(4), 2))
        casos = [
            (range(4), [par for i, par in enumerate(aristas_posibles) if mascara & (1 << i)])
            for mascara in range(1 << len(aristas_posibles))
        ]
        casos.extend(
            (range(6), [par for par in combinations(range(6), 2) if azar.random() < p])
            for p in (azar.random() for _ in range(25))
        )
        for numero, (usuarios, aristas) in enumerate(casos):
            grafo = crear_grafo(usuarios, aristas)
            for k in (1, 2, 3):
                with self.subTest(caso=numero, k=k):
                    esperado = optimo_exhaustivo(grafo, k)
                    exacto = self.resolver(grafo, k)
                    heuristico = self.resolver(grafo, k, limite_exacto=0)
                    self.assertEqual(exacto.cantidad_inicial, esperado)
                    self.assertTrue(exacto.optimalidad_demostrada)
                    self.assertLessEqual(heuristico.cota_inferior, esperado)
                    self.assertLessEqual(esperado, heuristico.cantidad_inicial)
                    if heuristico.optimalidad_demostrada:
                        self.assertEqual(heuristico.cantidad_inicial, esperado)

    def test_menu_ambas_modalidades_y_detalle_completo(self):
        grafo = crear_grafo([10, 30], [(10, 30)])
        salida = StringIO()
        with (
            patch("builtins.input", side_effect=["12", "a", "12", "B", "1", "s", "0"]),
            redirect_stdout(salida),
        ):
            interfaz(grafo)
        texto = salida.getvalue()
        self.assertIn("12. Difusión estratégica de información", texto)
        self.assertIn("Método: componentes", texto)
        self.assertIn("Día 0: 1 informados.", texto)
        self.assertIn("10 → 30", texto)
        self.assertIn("Optimalidad demostrada: sí", texto)


class TestValidadorCalendario(unittest.TestCase):
    def test_acepta_transmisiones_simultaneas_validas(self):
        grafo = crear_grafo(range(4), [(0, 1), (0, 2), (1, 3)])
        self.assertTrue(validar_calendario(grafo, [0], [[(0, 1)], [(0, 2), (1, 3)]], [1, 2, 4], 3))

    def test_rechaza_calendarios_invalidos(self):
        grafo = crear_grafo(range(4), [(0, 1), (0, 2), (1, 3)])
        casos = (
            ("semilla repetida", [0, 0], [], [2], 2),
            ("semilla desconocida", [0, 4], [], [2], 2),
            ("destino desconocido", [0], [[(0, 4)]], [1, 2], 1),
            ("origen desconocido", [0], [[(4, 1)]], [1, 2], 1),
            ("sin amistad", [0, 1, 2], [[(0, 3)]], [3, 4], 1),
            ("origen recién informado", [0, 2], [[(0, 1), (1, 3)]], [2, 4], 1),
            ("origen repetido", [0, 3], [[(0, 1), (0, 2)]], [2, 4], 1),
            ("destino duplicado", [0, 2, 3], [[(0, 1), (3, 1)]], [3, 4], 1),
            ("destino ya informado", [0, 1, 2, 3], [[(0, 1)]], [4, 4], 1),
            ("fuera de plazo", [0], [[(0, 1)], [(0, 2), (1, 3)]], [1, 2, 4], 1),
            ("cobertura incompleta", [0], [[(0, 1)]], [1, 2], 2),
            ("cobertura incorrecta", [0], [[(0, 1)], [(0, 2), (1, 3)]], [1, 3, 4], 2),
            ("cobertura ausente", [0, 1, 2, 3], [], [], 0),
            ("plazo negativo", [0, 1, 2, 3], [], [4], -1),
        )
        for nombre, iniciales, calendario, cobertura, k in casos:
            with self.subTest(caso=nombre):
                self.assertFalse(validar_calendario(grafo, iniciales, calendario, cobertura, k))


if __name__ == "__main__":
    unittest.main()
