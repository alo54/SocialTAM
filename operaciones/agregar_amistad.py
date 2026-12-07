from estructuras.edge import Edge
from estructuras.graph import Graph
from operaciones.actualizar_ranking import (
    obtener_indice_ranking,
    reemplazar_claves_ranking,
    validar_cambios_ranking,
)


def agregar_amistad(g: Graph, a: int, b: int, interacciones: int) -> None:
    """Inserta una amistad y actualiza solo las dos llaves afectadas."""
    g.validar_usuario(a)
    g.validar_usuario(b)
    if a == b:
        raise ValueError("No se permiten amistades consigo mismo.")
    if interacciones < 0:
        raise ValueError("Las interacciones no pueden ser negativas.")
    if b in g.adj[a]:
        raise ValueError(f"La amistad {a}-{b} ya existe.")

    indice = obtener_indice_ranking(g)
    grado_a = g.grado(a)
    grado_b = g.grado(b)
    cambios = (
        ((-grado_a, a), (-(grado_a + 1), a)),
        ((-grado_b, b), (-(grado_b + 1), b)),
    )
    validar_cambios_ranking(indice, cambios)

    g.insertar_arista(Edge(a, b, interacciones))
    try:
        reemplazar_claves_ranking(indice, cambios)
    except Exception:
        g.quitar_arista(a, b)
        raise
