from estructuras.graph import Graph
from estructuras.trie import Trie


def inicializar_indice_nombres(g: Graph) -> None:
    """Construye el Trie una vez, después de cargar los usuarios."""
    indice = Trie()
    for usuario in g.nodes.values():
        indice.insertar(usuario.nombre, usuario.id)
    g.indice_nombres = indice


def busqueda_prefijo(g: Graph, prefijo: str) -> list[int]:
    """Devuelve IDs cuyos nombres empiezan con el prefijo, sin distinguir caso.

    El prefijo vacío coincide con todos los usuarios del índice.
    """
    if g.indice_nombres is None:
        raise ValueError("El índice de nombres no está inicializado.")
    return g.indice_nombres.buscar_prefijo(prefijo)
