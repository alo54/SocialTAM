from estructuras.graph import Graph


def inicializar_indice_nombres(g: Graph) -> None:
    """Construye el índice de nombres una sola vez, después de cargar los CSV."""
    # TODO: crear la estructura elegida e insertar todos los nombres.
    # Guardar el índice en g.indice_nombres.
    pass


def busqueda_prefijo(g: Graph, prefijo: str) -> list[int]:
    """Todos los IDs cuyo nombre completo empieza por prefijo.

    Ignorar mayúsculas/minúsculas. No recorrer todos los usuarios por consulta.
    No se exige ignorar los acentos; decidir y documentar esa política.
    """
    # TODO: consultar g.indice_nombres.
    raise NotImplementedError("busqueda_prefijo")
