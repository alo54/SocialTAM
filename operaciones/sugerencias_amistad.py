from estructuras.graph import Graph


def sugerencias_amistad(g: Graph, u: int) -> list[tuple[int, int]]:
    """Pares (id, amigos_en_comun), ordenados por (-amigos_en_comun, id).

    Excluir a u y a todos sus amigos actuales.
    """
    g.validar_usuario(u)
    # TODO: implementar.
    raise NotImplementedError("sugerencias_amistad")
