from estructuras.graph import Graph


def inicializar_ranking(g: Graph) -> None:
    """Construye el ranking inicial, incluyendo usuarios con cero amigos."""
    # TODO: guardar la estructura elegida en g.indice_ranking.
    pass


def ranking(g: Graph, k: int) -> list[tuple[int, int]]:
    """Hasta k pares (id, numero_de_amigos), ordenados por (-grado, id)."""
    if k < 0:
        raise ValueError("k debe ser no negativo.")
    # TODO: consultar g.indice_ranking; no reconstruirlo en cada consulta.
    raise NotImplementedError("ranking")
