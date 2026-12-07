from estructuras.graph import Graph
from operaciones.grados_separacion import _distancias_bfs


def usuarios_a_k_saltos(g: Graph, u: int, k: int) -> list[int]:
    """IDs alcanzables en como máximo k saltos, sin incluir a u.

    Ignorar los pesos. Si k == 0, devolver [].
    """
    g.validar_usuario(u)
    if k < 0:
        raise ValueError("k debe ser no negativo.")
    if k == 0:
        return []

    distancias = _distancias_bfs(g, u, limite=k)
    return sorted(usuario for usuario in distancias if usuario != u)
