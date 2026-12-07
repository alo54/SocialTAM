from estructuras.graph import Graph
from operaciones.actualizar_ranking import (
    obtener_indice_ranking,
    reemplazar_claves_ranking,
    validar_cambios_ranking,
)


def eliminar_amistad(g: Graph, a: int, b: int) -> None:
    """Elimina una amistad y actualiza solo las dos llaves afectadas."""
    g.validar_usuario(a)
    g.validar_usuario(b)
    if b not in g.adj[a]:
        raise ValueError(f"La amistad {a}-{b} no existe.")

    indice = obtener_indice_ranking(g)
    grado_a = g.grado(a)
    grado_b = g.grado(b)
    cambios = (
        ((-grado_a, a), (-(grado_a - 1), a)),
        ((-grado_b, b), (-(grado_b - 1), b)),
    )
    validar_cambios_ranking(indice, cambios)

    arista = g.quitar_arista(a, b)
    try:
        reemplazar_claves_ranking(indice, cambios)
    except Exception:
        g.insertar_arista(arista)
        raise
