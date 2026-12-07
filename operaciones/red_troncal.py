import heapq

from estructuras.edge import Edge
from estructuras.graph import Graph


def red_troncal(g: Graph) -> tuple[list[Edge], int]:
    """Devuelve el bosque de expansión máximo y su peso original total.

    Se aplica Prim a cada componente. El peso se niega únicamente en la
    prioridad del heap para extraer primero las amistades más fuertes.
    """
    visitados: set[int] = set()
    elegidas: list[Edge] = []
    peso_total = 0

    for inicio in sorted(g.nodes):
        if inicio in visitados:
            continue

        visitados.add(inicio)
        candidatas: list[tuple[int, int, int, Edge]] = []

        def agregar_candidatas(usuario: int) -> None:
            for vecino, amistad in g.vecinos(usuario):
                if vecino not in visitados:
                    menor = min(usuario, vecino)
                    mayor = max(usuario, vecino)
                    heapq.heappush(
                        candidatas,
                        (-amistad.interacciones_mes, menor, mayor, amistad),
                    )

        agregar_candidatas(inicio)

        while candidatas:
            _, extremo_a, extremo_b, amistad = heapq.heappop(candidatas)

            if extremo_a in visitados and extremo_b in visitados:
                continue

            nuevo = extremo_b if extremo_a in visitados else extremo_a
            visitados.add(nuevo)
            elegidas.append(amistad)
            peso_total += amistad.interacciones_mes
            agregar_candidatas(nuevo)

    return elegidas, peso_total
