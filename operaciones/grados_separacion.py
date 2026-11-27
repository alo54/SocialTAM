from estructuras.graph import Graph


def grados_separacion(g: Graph, a: int, b: int) -> int | None:
    """Número mínimo de saltos entre a y b; None si no hay camino.

    Ignorar los pesos. Si a == b, devolver 0.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)
    # TODO: implementar algoritmo y analizar su complejidad.
    raise NotImplementedError("grados_separacion")
