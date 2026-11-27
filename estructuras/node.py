from dataclasses import dataclass


@dataclass(slots=True)
class Node:
    """Perfil de un usuario. El identificador no es un índice de arreglo."""

    id: int
    nombre: str
    carrera: str
    semestre: int
