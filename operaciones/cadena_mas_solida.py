from estructuras.graph import Graph


def cadena_mas_solida(g: Graph, a: int, b: int) -> tuple[float, list[int]] | None:
    """Devuelve (medida_de_solidez, cadena_de_ids), o None si no hay cadena.

    TODO: definir la medida, el tratamiento de pesos cero y de a == b.
    La medida debe considerar todas las amistades de la cadena.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)
    # TODO: implementar y justificar el algoritmo según la medida elegida.
    raise NotImplementedError("cadena_mas_solida")
