from collections.abc import Iterator
from dataclasses import dataclass

from estructuras.edge import Edge
from estructuras.graph import Graph


@dataclass(frozen=True, slots=True)
class AmistadCritica:
    extremos: tuple[int, int]
    interacciones_mes: int
    tamanos: tuple[int, int]
    impacto: int


@dataclass(frozen=True, slots=True)
class ComponenteCritica:
    id_componente: int
    num_usuarios: int
    puentes: list[AmistadCritica]


def amistades_criticas(g: Graph) -> list[ComponenteCritica]:
    """Resume todas las componentes por menor ID, incluidos los aislados.

    Los puentes se ordenan por impacto descendente y luego por extremos.
    Cada tamaño corresponde al grupo del extremo en la misma posición.
    """
    descubrimiento: dict[int, int] = {}
    low: dict[int, int] = {}
    tamano: dict[int, int] = {}
    componentes: list[ComponenteCritica] = []

    for raiz in g.nodes:
        if raiz in descubrimiento:
            continue

        menor_id = raiz
        descubrimiento[raiz] = low[raiz] = len(descubrimiento)
        tamano[raiz] = 1
        pila: list[tuple[int, Iterator[tuple[int, Edge]], Edge | None]] = [
            (raiz, g.vecinos(raiz), None)
        ]
        puentes_dfs: list[tuple[int, int, int, int]] = []

        while pila:
            u, vecinos, entrada = pila[-1]
            vecino = next(vecinos, None)

            if vecino is not None:
                v, arista = vecino
                # La misma amistad también aparece en sentido inverso.
                if entrada is not None and v == pila[-2][0]:
                    continue
                if v in descubrimiento:
                    low[u] = min(low[u], descubrimiento[v])
                    continue

                menor_id = min(menor_id, v)
                descubrimiento[v] = low[v] = len(descubrimiento)
                tamano[v] = 1
                pila.append((v, g.vecinos(v), arista))
                continue

            # Al cerrar u, sus descendientes ya aportaron sus datos.
            pila.pop()
            if entrada is not None:
                padre = pila[-1][0]
                low[padre] = min(low[padre], low[u])
                tamano[padre] += tamano[u]
                if low[u] > descubrimiento[padre]:
                    puentes_dfs.append(
                        (padre, u, entrada.interacciones_mes, tamano[u])
                    )

        n = tamano[raiz]
        puentes = []
        for padre, hijo, peso, s in puentes_dfs:
            if padre < hijo:
                extremos, tamanos = (padre, hijo), (n - s, s)
            else:
                extremos, tamanos = (hijo, padre), (s, n - s)
            puentes.append(AmistadCritica(extremos, peso, tamanos, s * (n - s)))

        puentes.sort(key=lambda puente: (-puente.impacto, puente.extremos))
        componentes.append(ComponenteCritica(menor_id, n, puentes))

    componentes.sort(key=lambda componente: componente.id_componente)
    return componentes
