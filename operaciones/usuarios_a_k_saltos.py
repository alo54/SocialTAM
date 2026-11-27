from estructuras.graph import Graph


def usuarios_a_k_saltos(g: Graph, u: int, k: int) -> list[int]:
    """IDs alcanzables en como máximo k saltos, sin incluir a u.

    Ignorar los pesos. Si k == 0, devolver [].
    """
    g.validar_usuario(u)
    if k < 0:
        raise ValueError("k debe ser no negativo.")
    # TODO: implementar. Evitar IDs repetidos.
    raise NotImplementedError("usuarios_a_k_saltos")
