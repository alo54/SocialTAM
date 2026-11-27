from estructuras.graph import Graph
from estructuras.edge import Edge


def red_troncal(g: Graph) -> tuple[list[Edge], int]:
    """Devuelve (amistades_elegidas, peso_total).

    Bosque de expansión máximo: un árbol por componente conexa.
    Los usuarios aislados no aportan aristas. Incluir pesos cero si procede.
    """
    # TODO: implementar una adaptación de Prim para maximizar el peso.
    raise NotImplementedError("red_troncal")
