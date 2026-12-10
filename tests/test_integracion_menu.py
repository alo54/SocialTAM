import os
from pathlib import Path
import subprocess
import sys
import unittest


RAIZ = Path(__file__).resolve().parent.parent
DATASET = Path("tests/fixtures/sorpresa_sintetico")


class TestIntegracionMenu(unittest.TestCase):
    def ejecutar(self, consultas):
        archivos = [RAIZ / DATASET / nombre for nombre in ("usuarios.csv", "amistades.csv")]
        original = [archivo.read_bytes() for archivo in archivos]
        lineas = [valor for consulta in consultas for valor in consulta]
        entradas = "\n".join(lineas + ["0", ""])
        proceso = subprocess.run(
            [sys.executable, "-B", "main.py", str(DATASET)], cwd=RAIZ,
            input=entradas, capture_output=True, encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=15,
        )
        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        self.assertEqual(proceso.stderr, "")
        self.assertNotRegex(proceso.stdout, "Opción inválida|Pendiente de implementar|Error:")
        cabecera, *bloques, _ = proceso.stdout.split("===== SOCIALTAM =====")
        self.assertIn("Red cargada: 18 usuarios, 15 amistades.", cabecera)
        self.assertEqual(len(bloques), len(consultas), proceso.stdout)
        self.assertEqual([archivo.read_bytes() for archivo in archivos], original)
        return [bloque.split("Opción:", 1)[1] for bloque in bloques]

    def test_opciones_1_a_12_y_ambas_modalidades_de_difusion(self):
        bloques = self.ejecutar((
            ("1", "17", "1100"), ("2", "1100", "2"), ("3", "17", "42"), ("4",),
            ("5", "1100"), ("6", "ANA"), ("7", "3"), ("8", "1100", "1400", "0"),
            ("9", "1100", "1400"), ("10", "101"), ("11",),
            ("12", "A"), ("12", "B", "1", "s"),
        ))
        esperados = (
            "Saltos: 3", "Usuarios: [101, 901]", "Cadena: [17, 42]", "Peso total: 83",
            "[(101, 1)]", "IDs: [17, 42, 199]", "[(101, 12), (17, 2), (42, 2)]",
            "Amistad agregada.", "Amistad eliminada.", "Grado: 12",
            "Componente 17 | Usuarios: 14 | Amistades críticas: 11",
            "IDs seleccionados: [101, 1400, 2300, 3001]", "Día 1: 18 informados",
        )
        for consulta, (observado, esperado) in enumerate(zip(bloques, esperados), 1):
            with self.subTest(consulta=consulta):
                self.assertIn(esperado, observado)
        self.assertIn("Solidez: 6.0", bloques[2])
        self.assertIn("(17, 0)", bloques[9])
        self.assertIn("Componente 2300 | Usuarios: 1 | Amistades críticas: 0", bloques[10])
        self.assertIn("Optimalidad demostrada: sí", bloques[11])
        self.assertIn(" → ", bloques[12])

    def test_alta_y_baja_cambian_consultas_y_luego_restauran_respuestas(self):
        consultas = (
            ("1", "1100", "1800"), ("2", "1100", "2"), ("3", "1100", "1800"),
            ("5", "1100"), ("6", "ANA"), ("7", "18"), ("11",), ("12", "A"),
        )
        bloques = self.ejecutar((
            *consultas, ("8", "1100", "1400", "0"),
            *consultas, ("9", "1100", "1400"), *consultas,
        ))
        antes, durante, despues = bloques[:8], bloques[9:17], bloques[18:]

        def sin_tiempo(bloque):
            prefijo, _, resto = bloque.partition("Tiempo de ejecución:")
            return prefijo + resto.partition("\n")[2]

        self.assertEqual(list(map(sin_tiempo, antes)), list(map(sin_tiempo, despues)))
        self.assertIn("Sin camino", antes[0])
        self.assertIn("Saltos: 2", durante[0])
        self.assertIn("Usuarios: [101, 901, 1400, 1800]", durante[1])
        self.assertIn("Solidez: 0.5", durante[2])
        self.assertIn("Cadena: [1100, 1400, 1800]", durante[2])
        self.assertIn("[(101, 1), (1800, 1)]", durante[3])
        self.assertIn("IDs: [17, 42, 199]", durante[4])
        self.assertIn("(1100, 2), (1400, 2)", durante[5])
        self.assertIn("Componente 17 | Usuarios: 16 | Amistades críticas: 13", durante[6])
        self.assertIn("IDs seleccionados: [101, 2300, 3001]", durante[7])


if __name__ == "__main__":
    unittest.main()
