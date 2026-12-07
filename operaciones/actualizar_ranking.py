from estructuras.graph import Graph
from estructuras.skip_list import Clave, SkipList


Cambio = tuple[Clave, Clave]


def obtener_indice_ranking(g: Graph) -> SkipList:
    if g.indice_ranking is None:
        raise ValueError("El índice de ranking no está inicializado.")
    return g.indice_ranking


def validar_cambios_ranking(indice: SkipList, cambios: tuple[Cambio, ...]) -> None:
    """Comprueba todas las llaves antes de modificar alguna estructura."""
    for anterior, nueva in cambios:
        if not indice.buscar(anterior):
            raise RuntimeError(f"Falta la llave anterior del ranking: {anterior}.")
        if indice.buscar(nueva):
            raise RuntimeError(f"La llave nueva del ranking ya existe: {nueva}.")


def reemplazar_claves_ranking(
    indice: SkipList, cambios: tuple[Cambio, ...]
) -> None:
    """Reemplaza llaves y recupera el estado anterior si una operación falla."""
    eliminadas: list[Clave] = []
    insertadas: list[Clave] = []

    try:
        for anterior, _ in cambios:
            if not indice.eliminar(anterior):
                raise RuntimeError(
                    f"No se pudo eliminar la llave del ranking: {anterior}."
                )
            eliminadas.append(anterior)

        for _, nueva in cambios:
            if not indice.insertar(nueva):
                raise RuntimeError(
                    f"No se pudo insertar la llave del ranking: {nueva}."
                )
            insertadas.append(nueva)
    except Exception as error:
        recuperado = True
        for nueva in reversed(insertadas):
            recuperado = indice.eliminar(nueva) and recuperado
        for anterior in eliminadas:
            recuperado = indice.insertar(anterior) and recuperado
        if not recuperado:
            raise RuntimeError(
                "No fue posible recuperar completamente el índice de ranking."
            ) from error
        raise
