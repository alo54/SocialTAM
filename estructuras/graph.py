from collections.abc import Iterator
from estructuras.node import Node
from estructuras.edge import Edge


class Graph:
    """Base funcional para cargar datos; representación provisional."""

    def __init__(self) -> None:
        self.nodes: dict[int, Node] = {}
        # Cada amistad tiene dos referencias al mismo Edge inmutable.
        self.adj: dict[int, dict[int, Edge]] = {}
        self.num_aristas = 0

        # TODO: sustituir None por las estructuras que decida el equipo.
        self.indice_nombres = None
        self.indice_ranking = None

    def validar_usuario(self, u: int) -> None:
        if u not in self.nodes:
            raise ValueError(f"No existe el usuario {u}.")

    def agregar_usuario(self, node: Node) -> None:
        if node.id in self.nodes:
            raise ValueError(f"ID duplicado: {node.id}.")
        self.nodes[node.id] = node
        self.adj[node.id] = {}

    def vecinos(self, u: int) -> Iterator[tuple[int, Edge]]:
        self.validar_usuario(u)
        return iter(self.adj[u].items())

    def son_amigos(self, a: int, b: int) -> bool:
        self.validar_usuario(a)
        self.validar_usuario(b)
        return b in self.adj[a]

    def grado(self, u: int) -> int:
        self.validar_usuario(u)
        return len(self.adj[u])

    def aristas(self) -> Iterator[Edge]:
        """Recorre cada amistad exactamente una vez."""
        for a, vecinos in self.adj.items():
            for b, edge in vecinos.items():
                if a < b:
                    yield edge

    def insertar_arista(self, edge: Edge) -> None:
        """Operación interna de grafo: NO actualiza los índices auxiliares."""
        a, b = edge.usuario_a, edge.usuario_b
        self.validar_usuario(a)
        self.validar_usuario(b)
        if a == b:
            raise ValueError("No se permiten amistades consigo mismo.")
        if edge.interacciones_mes < 0:
            raise ValueError("Las interacciones no pueden ser negativas.")
        if b in self.adj[a]:
            raise ValueError(f"La amistad {a}-{b} ya existe.")
        self.adj[a][b] = edge
        self.adj[b][a] = edge
        self.num_aristas += 1

    def quitar_arista(self, a: int, b: int) -> Edge:
        """Operación interna de grafo: NO actualiza los índices auxiliares."""
        if not self.son_amigos(a, b):
            raise ValueError(f"La amistad {a}-{b} no existe.")
        edge = self.adj[a].pop(b)
        del self.adj[b][a]
        self.num_aristas -= 1
        return edge
