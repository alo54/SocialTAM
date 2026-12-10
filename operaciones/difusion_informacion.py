from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import combinations

from estructuras.graph import Graph


Transmision = tuple[int, int]
Dia = tuple[Transmision, ...]
Calendario = tuple[Dia, ...]
_MAX_COMPONENTE_EXACTA = 12


@dataclass(frozen=True)
class ResultadoDifusion:
    """El calendario empieza en el día 1 y la cobertura incluye el día 0.

    La cobertura permanece constante después del último día registrado.
    Sin plazo, el calendario y la cota de duplicación son None.
    """

    iniciales: tuple[int, ...]
    calendario: Calendario | None
    cobertura: tuple[int, ...]
    cota_inferior: int
    cota_duplicacion: int | None
    metodo: str

    @property
    def cantidad_inicial(self) -> int:
        return len(self.iniciales)

    @property
    def optimalidad_demostrada(self) -> bool:
        return self.cantidad_inicial == self.cota_inferior


@dataclass(frozen=True)
class _Plan:
    iniciales: tuple[int, ...]
    calendario: Calendario


def _componentes(g: Graph) -> Iterator[list[int]]:
    visitados: set[int] = set()
    for raiz in g.nodes:
        if raiz in visitados:
            continue
        visitados.add(raiz)
        pila = [raiz]
        componente = []
        while pila:
            u = pila.pop()
            componente.append(u)
            for v, _ in g.vecinos(u):
                if v not in visitados:
                    visitados.add(v)
                    pila.append(v)
        yield componente


def _cota(n: int, k: int) -> int:
    """Para n positivo, ceil(n / 2**k) sin construir la potencia."""
    return ((n - 1) >> k) + 1


def _plan_hacia_adelante(
    orden: list[int], vecinos: dict[int, list[int]], cantidad: int, k: int
) -> _Plan:
    semillas = orden[:cantidad]
    informados = set(semillas)
    pendientes = {u: iter(vecinos[u]) for u in orden}
    transmisores = semillas
    calendario = []
    for _ in range(k):
        dia = []
        siguientes = []
        for u in transmisores:
            v = next((v for v in pendientes[u] if v not in informados), None)
            if v is not None:
                informados.add(v)  # Reserva el destino en este día.
                dia.append((u, v))
                siguientes.append(u)
        if not dia:
            break
        calendario.append(tuple(dia))
        if len(informados) == len(orden):
            break
        transmisores = siguientes + [v for _, v in dia]

    # Quienes nunca participaron pueden recibir el mensaje en el día 0.
    iniciales = set(semillas) | (vecinos.keys() - informados)
    return _Plan(tuple(sorted(iniciales)), tuple(calendario))


def _plan_hacia_atras(orden: list[int], vecinos: dict[int, list[int]], k: int) -> _Plan:
    activos = set(orden)
    calendario = []
    for _ in range(k):
        disponibles = activos.copy()
        dia = []
        for v in reversed(orden):
            if v not in disponibles:
                continue
            u = next((u for u in vecinos[v] if u in disponibles), None)
            if u is not None:
                disponibles.remove(u)
                disponibles.remove(v)
                activos.remove(v)
                dia.append((u, v))
        if not dia:
            break
        calendario.append(tuple(dia))
    return _Plan(tuple(sorted(activos)), tuple(reversed(calendario)))


class _PresupuestoAgotado(Exception):
    pass


class _Presupuesto:
    def __init__(self, disponible: int) -> None:
        self.disponible = disponible

    def consumir(self) -> None:
        if self.disponible == 0:
            raise _PresupuestoAgotado
        self.disponible -= 1


def _buscar_exacto(
    usuarios: list[int], vecinos: dict[int, list[int]], k: int,
    cota: int, mejor: _Plan, presupuesto: _Presupuesto,
) -> tuple[_Plan, int, str]:
    n = len(usuarios)
    completo = (1 << n) - 1
    bits = {u: 1 << i for i, u in enumerate(usuarios)}
    adyacencias = [sum(bits[v] for v in vecinos[u]) for u in usuarios]
    fallidos: set[tuple[int, int]] = set()

    def buscar(informados: int, dias: int) -> Calendario | None:
        presupuesto.consumir()
        if informados == completo:
            return ()
        cantidad = informados.bit_count()
        if cantidad < _cota(n, dias) or (informados, dias) in fallidos:
            return None

        # Solo pueden enviar quienes ya estaban informados al inicio del día.
        opciones = [
            (i, adyacencias[i] & ~informados)
            for i in range(n)
            if informados & (1 << i) and adyacencias[i] & ~informados
        ]
        minimo_receptores = max(1, _cota(n, dias - 1) - cantidad)
        transmisiones: list[Transmision] = []

        def emparejar(posicion: int, receptores: int) -> Iterator[tuple[int, Dia]]:
            presupuesto.consumir()
            if receptores.bit_count() + len(opciones) - posicion < minimo_receptores:
                return
            if posicion == len(opciones):
                yield receptores, tuple(transmisiones)
                return
            i, candidatos = opciones[posicion]
            candidatos &= ~receptores
            while candidatos:
                bit = candidatos & -candidatos
                candidatos ^= bit
                transmisiones.append((usuarios[i], usuarios[bit.bit_length() - 1]))
                yield from emparejar(posicion + 1, receptores | bit)
                transmisiones.pop()
            yield from emparejar(posicion + 1, receptores)

        # Para los días siguientes importa quién recibió, no quién lo informó.
        vistos: set[int] = set()
        for receptores, dia in emparejar(0, 0):
            if receptores not in vistos:
                vistos.add(receptores)
                resto = buscar(informados | receptores, dias - 1)
                if resto is not None:
                    return (dia,) + resto
        fallidos.add((informados, dias))
        return None

    try:
        for cantidad in range(cota, len(mejor.iniciales)):
            for iniciales in combinations(usuarios, cantidad):
                calendario = buscar(sum(bits[u] for u in iniciales), k)
                if calendario is not None:
                    return _Plan(iniciales, calendario), cantidad, "exacto"
            cota = cantidad + 1
    except _PresupuestoAgotado:
        return mejor, cota, "heurístico (presupuesto exacto agotado)"
    return mejor, cota, "exacto"


def difusion_informacion(
    g: Graph, k: int | None = None, *, limite_exacto: int = _MAX_COMPONENTE_EXACTA,
    presupuesto_exacto: int = 50_000,
) -> ResultadoDifusion:
    """Minimiza las semillas sin plazo o estima y acota el óptimo con plazo.

    El presupuesto de estados y ramas exactas se comparte entre componentes.
    """
    if k is not None and k < 0:
        raise ValueError("k debe ser no negativo.")
    if not 0 <= limite_exacto <= _MAX_COMPONENTE_EXACTA:
        raise ValueError(f"El límite exacto debe estar entre 0 y {_MAX_COMPONENTE_EXACTA}.")
    if presupuesto_exacto < 0:
        raise ValueError("El presupuesto exacto debe ser no negativo.")
    if k is None:
        iniciales = tuple(sorted(
            min(componente, key=lambda u: (-g.grado(u), u))
            for componente in _componentes(g)
        ))
        return ResultadoDifusion(iniciales, None, (), len(iniciales), None, "componentes")

    if k == 0 or not g.nodes:
        iniciales = tuple(sorted(g.nodes))
        n = len(iniciales)
        return ResultadoDifusion(iniciales, (), (n,), n, n, "directo")

    iniciales_lista = []
    calendario: list[list[Transmision]] = []
    cota_global = cota_duplicacion = 0
    metodos: set[str] = set()
    presupuesto = _Presupuesto(presupuesto_exacto)
    # El orden fijo también determina quién usa primero el presupuesto exacto.
    for componente in sorted(_componentes(g), key=min):
        n = len(componente)
        inferior = _cota(n, k)
        cota_duplicacion += inferior
        if n == 1:
            iniciales_lista.append(componente[0])
            cota_global += inferior
            continue

        dias = min(k, n - 1)
        grados = {u: g.grado(u) for u in componente}

        def prioridad(u: int) -> tuple[int, int]:
            return -grados[u], u

        orden = sorted(componente, key=prioridad)
        vecinos = {
            u: sorted((v for v, _ in g.vecinos(u)), key=prioridad) for u in orden
        }
        plan = _plan_hacia_adelante(orden, vecinos, inferior, dias)
        if len(plan.iniciales) > inferior:
            atras = _plan_hacia_atras(orden, vecinos, dias)
            plan = min((plan, atras), key=lambda p: (len(p.iniciales), p.iniciales))
        metodo = "heurístico"
        if len(plan.iniciales) > inferior and n <= limite_exacto:
            plan, inferior, metodo = _buscar_exacto(
                sorted(componente), vecinos, dias, inferior, plan, presupuesto
            )

        metodos.add(metodo)
        cota_global += inferior
        iniciales_lista.extend(plan.iniciales)
        for i, dia in enumerate(plan.calendario):
            if i == len(calendario):
                calendario.append([])
            calendario[i].extend(dia)

    iniciales = tuple(sorted(iniciales_lista))
    dias_ordenados = tuple(tuple(sorted(dia)) for dia in calendario)
    cobertura = [len(iniciales)]
    for dia in dias_ordenados:
        cobertura.append(cobertura[-1] + len(dia))
    return ResultadoDifusion(
        iniciales, dias_ordenados, tuple(cobertura), cota_global, cota_duplicacion,
        " + ".join(sorted(metodos)) if metodos else "directo",
    )


def validar_calendario(
    g: Graph, iniciales: Sequence[int], calendario: Sequence[Sequence[Transmision]],
    cobertura: Sequence[int], k: int,
) -> bool:
    """Verifica el calendario simulando cada día sobre el grafo actual."""
    if k < 0 or len(calendario) > k or len(cobertura) != len(calendario) + 1:
        return False
    informados = set(iniciales)
    if len(informados) != len(iniciales) or not informados.issubset(g.nodes):
        return False
    if cobertura[0] != len(informados):
        return False

    for numero_dia, dia in enumerate(calendario, 1):
        transmisores: set[int] = set()
        nuevos: set[int] = set()
        for u, v in dia:
            if (
                u not in informados or v not in g.nodes
                or u in transmisores or v in informados or v in nuevos
                or not g.son_amigos(u, v)
            ):
                return False
            transmisores.add(u)
            nuevos.add(v)
        informados.update(nuevos)
        if cobertura[numero_dia] != len(informados):
            return False
    return len(informados) == len(g.nodes)
