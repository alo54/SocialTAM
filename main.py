import argparse
import csv
from pathlib import Path
from time import perf_counter

from estructuras.node import Node
from estructuras.edge import Edge
from estructuras.graph import Graph
from operaciones.grados_separacion import grados_separacion
from operaciones.usuarios_a_k_saltos import usuarios_a_k_saltos
from operaciones.cadena_mas_solida import cadena_mas_solida
from operaciones.red_troncal import red_troncal
from operaciones.sugerencias_amistad import sugerencias_amistad
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.ranking import ranking, inicializar_ranking
from operaciones.agregar_amistad import agregar_amistad
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.amistades_criticas import amistades_criticas


def cargar_grafo(carpeta: Path | str) -> Graph:
    """Lee ambos CSV desde una carpeta proporcionada por el usuario."""
    carpeta = Path(carpeta)
    g = Graph()
    archivos = (
        ("usuarios.csv", {"id", "nombre", "carrera", "semestre"}),
        ("amistades.csv", {"usuario_a", "usuario_b", "interacciones_mes"}),
    )
    for archivo, columnas in archivos:
        ruta = carpeta / archivo
        with ruta.open(encoding="utf-8-sig", newline="") as f:
            lector = csv.DictReader(f)
            if not columnas.issubset(lector.fieldnames or []):
                raise ValueError(f"{ruta}: faltan columnas obligatorias: {columnas - set(lector.fieldnames or [])}")
            for fila in lector:
                try:
                    if archivo == "usuarios.csv":
                        g.agregar_usuario(Node(
                            int(fila["id"]), fila["nombre"],
                            fila["carrera"], int(fila["semestre"]),
                        ))
                    else:
                        g.insertar_arista(Edge(
                            int(fila["usuario_a"]), int(fila["usuario_b"]),
                            int(fila["interacciones_mes"]),
                        ))
                except (ValueError, TypeError) as exc:
                    raise ValueError(f"{ruta}, línea {lector.line_num}: {exc}") from exc
    return g


def ejecutar(funcion, *args):
    """Mide solo la ejecución de la operación, no la lectura ni la impresión."""
    inicio = perf_counter()
    resultado = funcion(*args)
    tiempo_ms = (perf_counter() - inicio) * 1000
    print(f"Tiempo de ejecución: {tiempo_ms:.6f} ms")
    return resultado


MENU = """
===== SOCIALTAM =====
1. Grados de separación
2. Usuarios a k saltos o menos
3. Cadena de amistad más sólida
4. Red troncal
5. Sugerencias de amistad
6. Búsqueda por prefijo
7. Ranking de influencia
8. Agregar amistad
9. Eliminar amistad
10. Consultar perfil y amistades (depuración)
11. Amistades críticas por componente conexa
0. Salir
"""


def entero(mensaje: str) -> int:
    return int(input(mensaje))


def dos_ids() -> tuple[int, int]:
    return entero("ID a: "), entero("ID b: ")


def interfaz(g: Graph) -> None:
    while True:
        print(MENU)
        try:
            opcion = input("Opción: ").strip()
            if opcion == "0":
                break
            elif opcion == "1":
                resultado = ejecutar(grados_separacion, g, *dos_ids())
                print("Sin camino" if resultado is None else f"Saltos: {resultado}")
            elif opcion == "2":
                u, k = entero("ID u: "), entero("k: ")
                print("Usuarios:", ejecutar(usuarios_a_k_saltos, g, u, k))
            elif opcion == "3":
                resultado = ejecutar(cadena_mas_solida, g, *dos_ids())
                if resultado is None:
                    print("Sin camino")
                else:
                    solidez, cadena = resultado
                    print("Solidez:", solidez, "\nCadena:", cadena)
            elif opcion == "4":
                aristas, peso = ejecutar(red_troncal, g)
                print("Amistades:", [(e.usuario_a, e.usuario_b, e.interacciones_mes) for e in aristas])
                print("Peso total:", peso)
            elif opcion == "5":
                print("(id, amigos en común):", ejecutar(sugerencias_amistad, g, entero("ID u: ")))
            elif opcion == "6":
                print("IDs:", ejecutar(busqueda_prefijo, g, input("Prefijo: ").strip()))
            elif opcion == "7":
                print("(id, número de amigos):", ejecutar(ranking, g, entero("k: ")))
            elif opcion == "8":
                a, b = dos_ids()
                ejecutar(agregar_amistad, g, a, b, entero("Interacciones: "))
                print("Amistad agregada. Consulta el ranking con la opción 7.")
            elif opcion == "9":
                ejecutar(eliminar_amistad, g, *dos_ids())
                print("Amistad eliminada. Consulta el ranking con la opción 7.")
            elif opcion == "10":
                u = entero("ID u: ")
                g.validar_usuario(u)
                print(g.nodes[u])
                print("Grado:", g.grado(u))
                print("(id, interacciones):", [(v, e.interacciones_mes) for v, e in g.vecinos(u)])
            elif opcion == "11":
                componentes = ejecutar(amistades_criticas, g)
                if not componentes:
                    print("El grafo está vacío.")
                for componente in componentes:
                    print(
                        f"Componente {componente.id_componente} | "
                        f"Usuarios: {componente.num_usuarios} | "
                        f"Amistades críticas: {len(componente.puentes)}"
                    )
                    for puente in componente.puentes:
                        a, b = puente.extremos
                        s, t = puente.tamanos
                        print(
                            f"  {a}-{b} ({puente.interacciones_mes} interacciones/mes): "
                            f"tamaños de grupos: {s} y {t} | "
                            f"pares desconectados: {puente.impacto}"
                        )
            else:
                print("Opción inválida.")
        except NotImplementedError as exc:
            print(f"Pendiente de implementar: {exc}")
        except ValueError as exc:
            print(f"Error: {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo.")
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Motor de análisis de la red SocialTAM")
    parser.add_argument("carpeta", type=Path, help="Carpeta con usuarios.csv y amistades.csv")
    args = parser.parse_args()
    try:
        g = cargar_grafo(args.carpeta)
        inicializar_indice_nombres(g)
        inicializar_ranking(g)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Error al cargar los datos: {exc}\n")
    print(f"Red cargada: {len(g.nodes)} usuarios, {g.num_aristas} amistades.")
    interfaz(g)


if __name__ == "__main__":
    main()
