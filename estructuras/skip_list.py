from __future__ import annotations

import random


Clave = tuple[int, int]


class NodoSkipList:
    """Nodo con una referencia hacia adelante por cada nivel que alcanza."""

    def __init__(self, clave: Clave | None, nivel: int) -> None:
        self.clave = clave
        self.siguientes: list[NodoSkipList | None] = [None] * (nivel + 1)


class SkipList:
    """Conjunto ordenado probabilístico de llaves ``(entero, entero)``."""

    PROBABILIDAD = 0.5
    MAX_NIVEL = 16

    def __init__(
        self, semilla: int | None = None, max_nivel: int = MAX_NIVEL
    ) -> None:
        if max_nivel < 0:
            raise ValueError("max_nivel debe ser no negativo.")
        self.max_nivel = max_nivel
        self.nivel_actual = 0
        self.cabeza = NodoSkipList(None, max_nivel)
        self._aleatorio = random.Random(semilla)
        self._tamano = 0

    def __len__(self) -> int:
        return self._tamano

    def _generar_nivel(self) -> int:
        nivel = 0
        while (
            nivel < self.max_nivel
            and self._aleatorio.random() < self.PROBABILIDAD
        ):
            nivel += 1
        return nivel

    def _anteriores(self, clave: Clave) -> list[NodoSkipList]:
        anteriores = [self.cabeza] * (self.max_nivel + 1)
        actual = self.cabeza

        for nivel in range(self.nivel_actual, -1, -1):
            siguiente = actual.siguientes[nivel]
            while siguiente is not None and siguiente.clave < clave:
                actual = siguiente
                siguiente = actual.siguientes[nivel]
            anteriores[nivel] = actual

        return anteriores

    def buscar(self, clave: Clave) -> bool:
        anterior = self._anteriores(clave)[0]
        candidato = anterior.siguientes[0]
        return candidato is not None and candidato.clave == clave

    def insertar(self, clave: Clave) -> bool:
        anteriores = self._anteriores(clave)
        candidato = anteriores[0].siguientes[0]
        if candidato is not None and candidato.clave == clave:
            return False

        nivel_nuevo = self._generar_nivel()
        if nivel_nuevo > self.nivel_actual:
            for nivel in range(self.nivel_actual + 1, nivel_nuevo + 1):
                anteriores[nivel] = self.cabeza
            self.nivel_actual = nivel_nuevo

        nuevo = NodoSkipList(clave, nivel_nuevo)
        for nivel in range(nivel_nuevo + 1):
            nuevo.siguientes[nivel] = anteriores[nivel].siguientes[nivel]
            anteriores[nivel].siguientes[nivel] = nuevo

        self._tamano += 1
        return True

    def eliminar(self, clave: Clave) -> bool:
        anteriores = self._anteriores(clave)
        candidato = anteriores[0].siguientes[0]
        if candidato is None or candidato.clave != clave:
            return False

        for nivel in range(len(candidato.siguientes)):
            if anteriores[nivel].siguientes[nivel] is candidato:
                anteriores[nivel].siguientes[nivel] = candidato.siguientes[nivel]

        while (
            self.nivel_actual > 0
            and self.cabeza.siguientes[self.nivel_actual] is None
        ):
            self.nivel_actual -= 1

        self._tamano -= 1
        return True

    def primeros(self, k: int) -> list[Clave]:
        if k < 0:
            raise ValueError("k debe ser no negativo.")

        resultado: list[Clave] = []
        actual = self.cabeza.siguientes[0]
        while actual is not None and len(resultado) < k:
            resultado.append(actual.clave)
            actual = actual.siguientes[0]
        return resultado
