import heapq

from estructuras.graph import Graph


def cadena_mas_solida(g: Graph, a: int, b: int) -> tuple[float, list[int]] | None:
    """Devuelve (solidez, cadena de IDs), o None si no existe un camino.

    El costo de una amistad con ``w`` interacciones es ``1 / (1 + w)``.
    Se minimiza la suma de esos costos y la solidez devuelta es su inverso.
    Para ``a == b`` se usa por convenio una solidez infinita.
    """
    g.validar_usuario(a)
    g.validar_usuario(b)

    if a == b:
        return float("inf"), [a]

    distancias = {a: 0.0}
    predecesores: dict[int, int] = {}
    pendientes = [(0.0, a)]

    while pendientes:
        costo_actual, actual = heapq.heappop(pendientes)

        # Una mejora posterior puede dejar copias antiguas en el heap.
        if costo_actual != distancias[actual]:
            continue

        # Al salir del heap, la distancia al destino ya es definitiva.
        if actual == b:
            cadena = [b]
            while cadena[-1] != a:
                cadena.append(predecesores[cadena[-1]])
            cadena.reverse()
            return 1.0 / costo_actual, cadena

        # El orden y el desempate hacen el resultado independiente del CSV.
        for vecino, amistad in sorted(g.vecinos(actual), key=lambda par: par[0]):
            costo_amistad = 1.0 / (1 + amistad.interacciones_mes)
            nuevo_costo = costo_actual + costo_amistad
            costo_conocido = distancias.get(vecino)

            if costo_conocido is None or nuevo_costo < costo_conocido:
                distancias[vecino] = nuevo_costo
                predecesores[vecino] = actual
                heapq.heappush(pendientes, (nuevo_costo, vecino))
            elif nuevo_costo == costo_conocido and actual < predecesores[vecino]:
                predecesores[vecino] = actual

    return None
