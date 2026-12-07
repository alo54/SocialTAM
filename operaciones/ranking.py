from estructuras.graph import Graph
from estructuras.skip_list import SkipList


def inicializar_ranking(g: Graph) -> None:
    """Construye una vez el índice con todos los usuarios, incluso aislados."""
    indice = SkipList()
    for usuario_id in g.nodes:
        indice.insertar((-g.grado(usuario_id), usuario_id))
    g.indice_ranking = indice


def ranking(g: Graph, k: int) -> list[tuple[int, int]]:
    """Devuelve hasta k pares (id, grado), ordenados por (-grado, id)."""
    if k < 0:
        raise ValueError("k debe ser no negativo.")
    if g.indice_ranking is None:
        raise ValueError("El índice de ranking no está inicializado.")

    return [
        (usuario_id, -grado_negativo)
        for grado_negativo, usuario_id in g.indice_ranking.primeros(k)
    ]
