class NodoTrie:
    """Nodo interno del Trie."""

    def __init__(self) -> None:
        self.hijos: dict[str, NodoTrie] = {}
        self.ids: list[int] = []


class Trie:
    """Índice de nombres normalizados con ``casefold()``."""

    def __init__(self) -> None:
        self.raiz = NodoTrie()

    def insertar(self, nombre: str, usuario_id: int) -> None:
        actual = self.raiz
        for caracter in nombre.casefold():
            if caracter not in actual.hijos:
                actual.hijos[caracter] = NodoTrie()
            actual = actual.hijos[caracter]
        actual.ids.append(usuario_id)

    def buscar_prefijo(self, prefijo: str) -> list[int]:
        actual = self.raiz
        for caracter in prefijo.casefold():
            if caracter not in actual.hijos:
                return []
            actual = actual.hijos[caracter]

        encontrados: list[int] = []
        pendientes = [actual]
        while pendientes:
            nodo = pendientes.pop()
            encontrados.extend(nodo.ids)
            pendientes.extend(nodo.hijos.values())

        return sorted(encontrados)
