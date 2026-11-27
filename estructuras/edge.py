from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Edge:
    """Amistad no dirigida; cero interacciones sigue siendo una amistad."""

    usuario_a: int
    usuario_b: int
    interacciones_mes: int

    def otro(self, usuario: int) -> int:
        """Devuelve el extremo opuesto a usuario."""
        if usuario == self.usuario_a:
            return self.usuario_b
        if usuario == self.usuario_b:
            return self.usuario_a
        raise ValueError(f"El usuario {usuario} no pertenece a esta amistad.")
