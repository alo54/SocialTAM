import heapq

from estructuras.graph import Graph


def sugerencias_amistad(g: Graph, u: int) -> list[tuple[int, int]]:
    """Devuelve pares (id, amigos en común) en el orden solicitado."""
    g.validar_usuario(u)

    amigos_directos = {amigo for amigo, _ in g.vecinos(u)}
    amigos_en_comun: dict[int, int] = {}

    for amigo in amigos_directos:
        for candidato, _ in g.vecinos(amigo):
            if candidato != u and candidato not in amigos_directos:
                amigos_en_comun[candidato] = (
                    amigos_en_comun.get(candidato, 0) + 1
                )

    candidatos = [
        (-cantidad, candidato)
        for candidato, cantidad in amigos_en_comun.items()
    ]
    heapq.heapify(candidatos)

    resultado: list[tuple[int, int]] = []
    while candidatos:
        cantidad_negativa, candidato = heapq.heappop(candidatos)
        resultado.append((candidato, -cantidad_negativa))

    return resultado
