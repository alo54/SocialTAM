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
from operaciones.difusion_informacion import difusion_informacion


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
12. Difusión estratégica de información
0. Salir
"""


def entero(mensaje: str) -> int:
    return int(input(mensaje))


def dos_ids() -> tuple[int, int]:
    return entero("ID a: "), entero("ID b: ")


def mostrar_difusion(g: Graph) -> None:
    print("A. Difusión sin límite de días")
    print("B. Difusión en un máximo de k días")
    modalidad = input("Modalidad: ").strip().upper()
    if modalidad not in ("A", "B"):
        raise ValueError("Modalidad inválida. Elige A o B.")
    k = entero("Máximo de días: ") if modalidad == "B" else None
    resultado = ejecutar(difusion_informacion, g, k)
    print("Alumnos inicialmente informados:", resultado.cantidad_inicial)
    ids = list(resultado.iniciales[:20])
    ids_truncados = len(ids) < resultado.cantidad_inicial
    etiqueta_ids = "IDs seleccionados (primeros 20):" if ids_truncados else "IDs seleccionados:"
    print(etiqueta_ids, ids)
    print("Método:", resultado.metodo)
    if resultado.cota_duplicacion is not None:
        print("Cota de duplicación:", resultado.cota_duplicacion)
    print("Cota inferior:", resultado.cota_inferior)
    print("Optimalidad demostrada:", "sí" if resultado.optimalidad_demostrada else "no")
    if not resultado.optimalidad_demostrada:
        print(f"Intervalo del óptimo: [{resultado.cota_inferior}, {resultado.cantidad_inicial}]")

    calendario = resultado.calendario
    if calendario is not None:
        print(f"Día 0: {resultado.cobertura[0]} informados.")
        for dia in range(1, min(len(calendario), 10) + 1):
            print(
                f"Día {dia}: {resultado.cobertura[dia]} informados, "
                f"{len(calendario[dia - 1])} transmisiones."
            )
        if len(calendario) > 10:
            print(f"Día {len(calendario)}: {resultado.cobertura[-1]} informados (fin).")
        if k is not None and len(calendario) < k:
            print(f"La cobertura permanece en {resultado.cobertura[-1]} hasta el día {k}.")

    if calendario or ids_truncados:
        respuesta = input("¿Mostrar detalles completos? [s/N]: ").strip().lower()
        if respuesta == "s":
            print("IDs completos:", list(resultado.iniciales))
            for dia, transmisiones in enumerate(calendario or (), 1):
                pares = ", ".join(f"{u} → {v}" for u, v in transmisiones)
                print(f"Día {dia} ({resultado.cobertura[dia]} informados): {pares}")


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
            elif opcion == "12":
                mostrar_difusion(g)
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
