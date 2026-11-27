from estructuras.graph import Graph


def eliminar_amistad(g: Graph, a: int, b: int) -> None:
    """Elimina una amistad existente y actualiza el ranking incrementalmente.

    Usar g.quitar_arista(a, b) y actualizar las entradas afectadas.
    Los usuarios permanecen en el grafo aunque su grado llegue a cero.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)
    # TODO: actualizar grafo y ranking sin reconstrucción global.
    raise NotImplementedError("eliminar_amistad")
