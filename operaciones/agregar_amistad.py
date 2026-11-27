from estructuras.graph import Graph
from estructuras.edge import Edge


def agregar_amistad(g: Graph, a: int, b: int, interacciones: int) -> None:
    """Inserta una amistad nueva y actualiza el ranking incrementalmente.

    Usar g.insertar_arista(Edge(a, b, interacciones)) y actualizar únicamente
    las entradas afectadas del índice. Mantener ambos consistentes.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)
    # TODO: validar, actualizar grafo y ranking sin reconstrucción global.
    # No modificar el grafo hasta que esté implementada la actualización.
    raise NotImplementedError("agregar_amistad")
