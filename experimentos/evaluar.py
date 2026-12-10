"""Campaña reproducible. Ejecutar desde la raíz con python -B -m experimentos.evaluar."""

import argparse
from collections import Counter, deque
from dataclasses import asdict
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import get_clock_info, perf_counter_ns
from unittest.mock import patch

from estructuras.edge import Edge
from estructuras.skip_list import SkipList
from main import cargar_grafo
from operaciones.agregar_amistad import agregar_amistad
from operaciones.amistades_criticas import amistades_criticas
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.cadena_mas_solida import cadena_mas_solida
from operaciones.difusion_informacion import difusion_informacion, validar_calendario
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.grados_separacion import grados_separacion
from operaciones.ranking import inicializar_ranking, ranking
from operaciones.red_troncal import red_troncal
from operaciones.sugerencias_amistad import sugerencias_amistad
from operaciones.usuarios_a_k_saltos import usuarios_a_k_saltos


SEMILLA = 2026
RAPIDA = 101
MEDIA = 21
COSTOSA = 11


def medir(operacion, repeticiones, *, preparar=None, comprobar=None, restaurar=None):
    """Mide solo la llamada. Preparación, comprobación y reversión quedan fuera."""
    calentamientos = 3 if repeticiones > 5 else 1
    muestras = []
    for i in range(calentamientos + repeticiones):
        if preparar is not None:
            preparar()
        try:
            inicio = perf_counter_ns()
            resultado = operacion()
            duracion = perf_counter_ns() - inicio
            if comprobar is not None:
                comprobar(resultado)
            if i >= calentamientos:
                muestras.append(duracion)
            if i == calentamientos + repeticiones - 1:
                ultimo = resultado
            del resultado  # Evita destruir el resultado anterior dentro del siguiente intervalo.
        finally:
            if restaurar is not None:
                restaurar()
    mediana = statistics.median(muestras)
    estadisticas = {
        "calentamientos": calentamientos,
        "repeticiones": repeticiones,
        "mediana_ns": mediana,
        "media_ns": statistics.fmean(muestras),
        "mad_ns": statistics.median(abs(t - mediana) for t in muestras),
        "muestras_ns": muestras,
    }
    return ultimo, estadisticas


def entorno():
    cpu = platform.processor() or None
    ram = None
    if os.name == "nt":
        try:
            salida = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "@{cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name;"
                 " ram=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory}"
                 " | ConvertTo-Json -Compress"],
                capture_output=True, text=True, check=True, timeout=8,
            )
            datos = json.loads(salida.stdout)
            cpu, ram = datos["cpu"] or cpu, datos["ram"]
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    elif hasattr(os, "sysconf"):
        try:
            ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
            ram = ram if ram > 0 else None
        except (OSError, ValueError):
            pass
    reloj = get_clock_info("perf_counter")
    return {
        "python": platform.python_version(),
        "implementacion": sys.implementation.name,
        "sistema": platform.platform(),
        "procesador": cpu,
        "ram_bytes": ram,
        "cpu_logicos": os.cpu_count(),
        "reloj": "time.perf_counter_ns",
        "resolucion_declarada_s": reloj.resolution,
        "semilla_skip_list": SEMILLA,
    }


def distancias(g, origen):
    dist = {origen: 0}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for v, _ in g.vecinos(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                cola.append(v)
    return dist


def componentes(g):
    asignados = set()
    grupos = []
    for u in sorted(g.nodes):
        if u not in asignados:
            grupo = sorted(distancias(g, u))
            asignados.update(grupo)
            grupos.append(grupo)
    return grupos


def prefijo_lineal(g, prefijo):
    prefijo = prefijo.casefold()
    return sorted(u.id for u in g.nodes.values() if u.nombre.casefold().startswith(prefijo))


def ranking_ordenado(g, k):
    return sorted(((u, g.grado(u)) for u in g.nodes), key=lambda p: (-p[1], p[0]))[:k]


def puentes_por_conectividad(g, aristas):
    """Omite cada arista en dos sentidos y busca otra ruta entre sus extremos."""
    vecinos = {u: tuple(v for v, _ in g.vecinos(u)) for u in g.nodes}
    puentes = []
    for a, b in aristas:
        origen, destino = (a, b) if len(vecinos[a]) <= len(vecinos[b]) else (b, a)
        visitados = {origen}
        cola = deque([origen])
        while cola and destino not in visitados:
            u = cola.popleft()
            for v in vecinos[u]:
                if v in visitados or (u == origen and v == destino):
                    continue
                visitados.add(v)
                if v == destino:
                    break
                cola.append(v)
        if destino not in visitados:
            puentes.append((a, b))
    return puentes


def estado_grafo(g):
    return (
        tuple(g.nodes.items()), g.num_aristas,
        {u: tuple(g.vecinos(u)) for u in g.nodes},
    )


def resumir_cadena(resultado):
    if resultado is None:
        return {"solidez": None, "saltos": None, "cadena": []}
    solidez, cadena = resultado
    return {"solidez": solidez, "saltos": len(cadena) - 1, "cadena": cadena}


def evaluar_dataset(carpeta, referencia_completa):
    g = cargar_grafo(carpeta)
    grupos = componentes(g)
    if len(grupos) < 2 or not g.num_aristas:
        raise ValueError(f"El dataset {carpeta} debe tener aristas y varias componentes.")
    principal = min(grupos, key=lambda grupo: (-len(grupo), grupo[0]))
    por_grado = sorted(principal, key=lambda u: (g.grado(u), u))
    bajo, medio = por_grado[0], por_grado[len(por_grado) // 2]
    alto = min(principal, key=lambda u: (-g.grado(u), u))
    primero = distancias(g, principal[0])
    a = min(primero, key=lambda u: (-primero[u], u))
    segundo = distancias(g, a)
    b = min(segundo, key=lambda u: (-segundo[u], u))
    vecino = min(v for v, _ in g.vecinos(alto))
    desconectado = next(grupo[0] for grupo in grupos if grupo != principal)
    pares = {
        "cercana": (alto, vecino, 1),
        "lejana": (a, b, segundo[b]),
        "desconectada": (alto, desconectado, None),
    }
    prefijos = Counter(
        u.nombre.casefold()[:3] for u in g.nodes.values() if len(u.nombre.casefold()) >= 3
    )
    raro = min(prefijos, key=lambda p: (prefijos[p], p))
    frecuente = min(prefijos, key=lambda p: (-prefijos[p], p))
    ausente = "zz_prefijo_ausente"
    while prefijo_lineal(g, ausente):
        ausente += "_"

    mediciones = []

    def registrar(opcion, caso, funcion, numero, resumen, consulta=None, **controles):
        resultado, estadisticas = medir(funcion, numero, **controles)
        mediciones.append({
            "opcion": opcion, "caso": caso, "consulta": consulta,
            "resultado": resumen(resultado), **estadisticas,
        })
        return resultado

    registrar("carga", "CSV", lambda: cargar_grafo(carpeta), COSTOSA,
              lambda nuevo: {"usuarios": len(nuevo.nodes), "amistades": nuevo.num_aristas})
    registrar("trie", "construcción", lambda: inicializar_indice_nombres(g), COSTOSA,
              lambda _: {"usuarios_indexados": len(g.nodes)},
              preparar=lambda: setattr(g, "indice_nombres", None))
    registrar("skip", "construcción", lambda: inicializar_ranking(g), COSTOSA,
              lambda _: {"usuarios_indexados": len(g.indice_ranking)},
              preparar=lambda: setattr(g, "indice_ranking", None))
    inicial = estado_grafo(g)
    trie, indice = g.indice_nombres, g.indice_ranking

    for caso, (u, v, saltos) in pares.items():
        real = registrar("1", caso, partial(grados_separacion, g, u, v), RAPIDA if caso == "cercana" else MEDIA,
                         lambda r: {"saltos": r}, {"a": u, "b": v})
        assert real == saltos
        cadena = registrar("3", caso, partial(cadena_mas_solida, g, u, v),
                           RAPIDA if caso == "cercana" else MEDIA, resumir_cadena, {"a": u, "b": v})
        assert (cadena is None) == (saltos is None)

    for nivel, u in (("bajo", bajo), ("medio", medio), ("alto", alto)):
        for k in (1, 2, 5):
            registrar("2", f"{nivel} k={k}", partial(usuarios_a_k_saltos, g, u, k), MEDIA,
                      lambda r: {"cantidad": len(r)}, {"usuario": u, "grado": g.grado(u), "k": k})
        registrar("5", nivel, partial(sugerencias_amistad, g, u), MEDIA,
                  lambda r: {"candidatos": len(r), "primeros": r[:5]},
                  {"usuario": u, "grado": g.grado(u)})

    bosque, _ = registrar("4", "bosque máximo", partial(red_troncal, g), COSTOSA,
                          lambda r: {"aristas": len(r[0]), "peso_total": r[1]})
    assert len(bosque) == len(g.nodes) - len(grupos)

    for caso, valor in (("escaso", raro), ("frecuente", frecuente), ("ausente", ausente), ("vacío", "")):
        consulta = {"prefijo": valor}
        r = registrar("6", caso, partial(busqueda_prefijo, g, valor), RAPIDA,
                      lambda ids: {"cantidad": len(ids)}, consulta)
        alternativo = registrar("6 lineal", caso, partial(prefijo_lineal, g, valor), MEDIA,
                                lambda ids: {"cantidad": len(ids)}, consulta)
        assert r == alternativo

    for caso, k in (("k=5", 5), ("k=100", 100), ("todos", len(g.nodes))):
        r = registrar("7", caso, partial(ranking, g, k), RAPIDA,
                      lambda lista: {"cantidad": len(lista), "primeros": lista[:5]}, {"k": k})
        alternativo = registrar("7 ordenado", caso, partial(ranking_ordenado, g, k), MEDIA,
                                lambda lista: {"cantidad": len(lista), "primeros": lista[:5]}, {"k": k})
        assert r == alternativo

    # Se cambia únicamente una amistad nueva. Cada muestra parte del estado previsto.
    u = alto
    v = min((v for v in principal if v != u and not g.son_amigos(u, v)),
            key=lambda v: (-g.grado(v), v), default=desconectado)
    arista = Edge(u, v, 0)
    consulta = {"a": u, "b": v, "interacciones_mes": 0, "grados_originales": [g.grado(u), g.grado(v)]}
    rango_original = ranking_ordenado(g, len(g.nodes))

    def agregar_completo():
        g.insertar_arista(arista)
        inicializar_ranking(g)

    def quitar_completo():
        g.quitar_arista(u, v)
        inicializar_ranking(g)

    def verificar_mutacion(existe):
        assert g.son_amigos(u, v) == g.son_amigos(v, u) == existe
        assert g.num_aristas == inicial[1] + int(existe)
        for extremo in (u, v):
            esperado = dict(consulta_grados)[extremo] + int(existe)
            assert g.grado(extremo) == esperado
            assert g.indice_ranking.buscar((-esperado, extremo))
            assert not g.indice_ranking.buscar((-(esperado + (1 if not existe else -1)), extremo))

    consulta_grados = [(u, g.grado(u)), (v, g.grado(v))]
    dinamico_a = partial(agregar_amistad, g, u, v, 0)
    dinamico_b = partial(eliminar_amistad, g, u, v)
    for opcion, agregar, quitar, n in (
        ("dinámica", dinamico_a, dinamico_b, RAPIDA),
        ("reconstrucción", agregar_completo, quitar_completo, COSTOSA),
    ):
        registrar("8", opcion, agregar, n, lambda _: {"amistad_presente": True}, consulta,
                  comprobar=lambda _: verificar_mutacion(True), restaurar=quitar)
        registrar("9", opcion, quitar, n, lambda _: {"amistad_presente": False}, consulta,
                  preparar=agregar, comprobar=lambda _: verificar_mutacion(False))
        assert estado_grafo(g) == inicial and ranking(g, len(g.nodes)) == rango_original
        assert g.indice_nombres is trie
        if opcion == "dinámica":
            assert g.indice_ranking is indice

    def resumir_puentes(resultado):
        puentes = [p for c in resultado for p in c.puentes]
        mayor = min(puentes, key=lambda p: (-p.impacto, p.extremos), default=None)
        return {
            "componentes": len(resultado), "puentes": len(puentes),
            "por_componente": {c.id_componente: len(c.puentes) for c in resultado},
            "mayor_impacto": asdict(mayor) if mayor else None,
        }

    criticas = registrar("11", "DFS", partial(amistades_criticas, g), COSTOSA, resumir_puentes)
    lista_aristas = sorted(tuple(sorted((e.usuario_a, e.usuario_b))) for e in g.aristas())
    # La referencia completa es el valor predeterminado. El modo breve es útil en equipos lentos.
    if referencia_completa or len(lista_aristas) <= 200:
        muestra = lista_aristas
    else:
        muestra = lista_aristas[::(len(lista_aristas) + 199) // 200]
    esperados = {p.extremos for c in criticas for p in c.puentes} & set(muestra)
    r = registrar("11 ingenua", "BFS por arista", partial(puentes_por_conectividad, g, muestra),
                  3 if len(muestra) > 200 else COSTOSA, lambda p: {"puentes": len(p)},
                  {"aristas_examinadas": len(muestra), "aristas_totales": len(lista_aristas),
                   "referencia_completa": muestra is lista_aristas})
    assert set(r) == esperados

    for k in (None, 1, 3, 5, 10):
        def comprobar_difusion(r):
            if k is None:
                assert r.cantidad_inicial == len(grupos) and r.optimalidad_demostrada
            else:
                assert validar_calendario(g, r.iniciales, r.calendario, r.cobertura, k)

        def resumir_difusion(r):
            return {
                "iniciales": r.cantidad_inicial, "ids_sin_plazo": r.iniciales if k is None else None,
                "cota_duplicacion": r.cota_duplicacion, "cota_inferior": r.cota_inferior,
                "brecha": r.cantidad_inicial - r.cota_inferior,
                "optimo_demostrado": r.optimalidad_demostrada, "metodo": r.metodo,
                "cobertura": r.cobertura, "validador": "válido" if k is not None else None,
            }

        registrar("12", "sin plazo" if k is None else f"k={k}", partial(difusion_informacion, g, k),
                  COSTOSA, resumir_difusion, {"k": k}, comprobar=comprobar_difusion)

    assert estado_grafo(g) == inicial and ranking(g, len(g.nodes)) == rango_original
    return {
        "usuarios": len(g.nodes), "amistades": g.num_aristas,
        "componentes": [len(grupo) for grupo in grupos],
        "estado_original_restaurado": True, "mediciones": mediciones,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, default=Path("datos_oficiales"))
    parser.add_argument("--salida", type=Path, default=Path("experimentos/mediciones.json"))
    parser.add_argument("--muestrear-puentes", action="store_true",
                        help="Limitar la referencia ingenua a como máximo 200 aristas en datasets grandes.")
    args = parser.parse_args()
    if args.salida.suffix.lower() != ".json":
        parser.error("--salida debe ser un archivo .json.")
    if not __debug__:
        parser.error("Ejecuta sin -O para conservar las comprobaciones experimentales.")
    nombres = ("pequeno", "grande")
    archivos = [Path(n) / a for n in nombres for a in ("usuarios.csv", "amistades.csv")]

    def huellas():
        return {p.as_posix(): sha256((args.datos / p).read_bytes()).hexdigest() for p in archivos}

    hashes = huellas()
    salida = {
        "entorno": entorno(), "unidad": "ns", "dispersion": "MAD sin escalar respecto a la mediana",
        "csv_sha256": hashes, "datasets": {},
    }
    with patch("operaciones.ranking.SkipList", partial(SkipList, semilla=SEMILLA)):
        for nombre in nombres:
            print(f"Evaluando dataset {nombre}…", flush=True)
            salida["datasets"][nombre] = evaluar_dataset(args.datos / nombre, not args.muestrear_puentes)
    assert huellas() == hashes, "Los CSV cambiaron durante la campaña."
    args.salida.write_text(
        json.dumps(salida, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"Mediciones y muestras en {args.salida}")


if __name__ == "__main__":
    main()
