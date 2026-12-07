from collections import deque

from estructuras.graph import Graph


def _distancias_bfs(
    g: Graph,
    origen: int,
    destino: int | None = None,
    limite: int | None = None,
) -> dict[int, int]:
    """Calcula distancias mínimas en saltos desde origen mediante BFS.

    Si se proporciona destino, termina en cuanto lo descubre. Si se proporciona
    limite, no visita usuarios situados a más de esa cantidad de saltos.
    """
    distancias = {origen: 0}
    cola = deque([origen])

    if origen == destino:
        return distancias

    while cola:
        actual = cola.popleft()
        distancia_actual = distancias[actual]

        if limite is not None and distancia_actual >= limite:
            continue

        for vecino, _ in g.vecinos(actual):
            if vecino in distancias:
                continue

            nueva_distancia = distancia_actual + 1
            distancias[vecino] = nueva_distancia

            if vecino == destino:
                return distancias

            if limite is None or nueva_distancia < limite:
                cola.append(vecino)

    return distancias


def grados_separacion(g: Graph, a: int, b: int) -> int | None:
    """Número mínimo de saltos entre a y b; None si no hay camino.

    Ignorar los pesos. Si a == b, devolver 0.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)
    if a == b:
        return 0

    distancias = _distancias_bfs(g, a, destino=b)
    return distancias.get(b)
