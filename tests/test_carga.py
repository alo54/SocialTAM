import csv
import tempfile
import unittest
from pathlib import Path

from main import cargar_grafo


FIXTURE_VALIDO = Path(__file__).resolve().parent / "fixtures" / "carga_valida"
USUARIOS_VALIDOS = [
    ["20", "Ana Torres", "Computación", "4"],
    ["3", "Bruno Díaz", "Actuaría", "2"],
    ["105", "Carla Ruiz", "Matemáticas Aplicadas", "6"],
    ["8", "Diego León", "Derecho", "3"],
    ["90", "Elena Mora", "Ciencia de Datos", "5"],
    ["42", "Fernando Gil", "Economía", "7"],
    ["77", "Gloria Paz", "Relaciones Internacionales", "1"],
]
AMISTADES_VALIDAS = [
    ["20", "3", "0"],
    ["20", "105", "7"],
    ["3", "8", "5"],
    ["90", "42", "2"],
]


def escribir_csv(ruta: Path, encabezado: list[str], filas: list[list[str]]) -> None:
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(encabezado)
        escritor.writerows(filas)


def escribir_dataset(
    carpeta: Path,
    usuarios: list[list[str]] | None = None,
    amistades: list[list[str]] | None = None,
    encabezado_usuarios: list[str] | None = None,
    encabezado_amistades: list[str] | None = None,
) -> None:
    escribir_csv(
        carpeta / "usuarios.csv",
        encabezado_usuarios or ["id", "nombre", "carrera", "semestre"],
        USUARIOS_VALIDOS if usuarios is None else usuarios,
    )
    escribir_csv(
        carpeta / "amistades.csv",
        encabezado_amistades
        or ["usuario_a", "usuario_b", "interacciones_mes"],
        AMISTADES_VALIDAS if amistades is None else amistades,
    )


def aristas_normalizadas(grafo) -> dict[tuple[int, int], int]:
    return {
        tuple(sorted((arista.usuario_a, arista.usuario_b))): arista.interacciones_mes
        for arista in grafo.aristas()
    }


class TestCargaValida(unittest.TestCase):
    def setUp(self):
        self.g = cargar_grafo(FIXTURE_VALIDO)

    def test_ids_no_consecutivos_y_conteos(self):
        self.assertEqual(set(self.g.nodes), {20, 3, 105, 8, 90, 42, 77})
        self.assertEqual(self.g.num_aristas, 4)
        self.assertEqual(len(list(self.g.aristas())), 4)

    def test_amistad_no_dirigida_con_peso_cero(self):
        self.assertTrue(self.g.son_amigos(20, 3))
        self.assertTrue(self.g.son_amigos(3, 20))
        self.assertIs(self.g.adj[20][3], self.g.adj[3][20])
        self.assertEqual(self.g.adj[3][20].interacciones_mes, 0)

    def test_usuario_aislado(self):
        self.assertEqual(self.g.grado(77), 0)
        self.assertEqual(list(self.g.vecinos(77)), [])

    def test_independencia_del_orden_de_las_filas(self):
        with tempfile.TemporaryDirectory() as temporal:
            carpeta = Path(temporal)
            escribir_dataset(
                carpeta,
                usuarios=list(reversed(USUARIOS_VALIDOS)),
                amistades=list(reversed(AMISTADES_VALIDAS)),
            )
            reordenado = cargar_grafo(carpeta)

        self.assertEqual(reordenado.nodes, self.g.nodes)
        self.assertEqual(reordenado.num_aristas, 4)
        self.assertEqual(
            aristas_normalizadas(reordenado),
            {
                (3, 20): 0,
                (20, 105): 7,
                (3, 8): 5,
                (42, 90): 2,
            },
        )
        self.assertEqual(aristas_normalizadas(reordenado), aristas_normalizadas(self.g))
        self.assertEqual(
            {usuario: reordenado.grado(usuario) for usuario in reordenado.nodes},
            {usuario: self.g.grado(usuario) for usuario in self.g.nodes},
        )


class TestCargaInvalida(unittest.TestCase):
    def cargar_dataset_temporal(self, **cambios):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        carpeta = Path(temporal.name)
        escribir_dataset(carpeta, **cambios)
        return cargar_grafo(carpeta)

    def test_duplicado_inverso_en_csv(self):
        amistades = [["20", "3", "0"], ["3", "20", "10"]]
        with self.assertRaisesRegex(ValueError, r"amistad 3-20 ya existe"):
            self.cargar_dataset_temporal(amistades=amistades)

    def test_id_de_usuario_duplicado(self):
        usuarios = USUARIOS_VALIDOS + [["20", "Otro nombre", "Derecho", "8"]]
        with self.assertRaisesRegex(ValueError, r"ID duplicado: 20"):
            self.cargar_dataset_temporal(usuarios=usuarios, amistades=[])

    def test_amistad_con_usuario_inexistente(self):
        with self.assertRaisesRegex(ValueError, r"No existe el usuario 999"):
            self.cargar_dataset_temporal(amistades=[["20", "999", "4"]])

    def test_peso_negativo(self):
        with self.assertRaisesRegex(ValueError, r"interacciones no pueden ser negativas"):
            self.cargar_dataset_temporal(amistades=[["20", "3", "-1"]])

    def test_autoamistad(self):
        with self.assertRaisesRegex(ValueError, r"amistades consigo mismo"):
            self.cargar_dataset_temporal(amistades=[["20", "20", "1"]])

    def test_encabezado_incompleto_de_usuarios(self):
        with self.assertRaisesRegex(ValueError, r"faltan columnas obligatorias.*semestre"):
            self.cargar_dataset_temporal(
                encabezado_usuarios=["id", "nombre", "carrera"],
                usuarios=[["20", "Ana Torres", "Computación"]],
                amistades=[],
            )

    def test_encabezado_incompleto_de_amistades(self):
        with self.assertRaisesRegex(
            ValueError, r"faltan columnas obligatorias.*interacciones_mes"
        ):
            self.cargar_dataset_temporal(
                encabezado_amistades=["usuario_a", "usuario_b"],
                amistades=[["20", "3"]],
            )


if __name__ == "__main__":
    unittest.main()
