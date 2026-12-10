"""Servidor local para presentar SocialTAM con una interfaz SVG."""
from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from main import cargar_grafo
from operaciones.agregar_amistad import agregar_amistad
from operaciones.amistades_criticas import amistades_criticas
from operaciones.busqueda_prefijo import busqueda_prefijo, inicializar_indice_nombres
from operaciones.cadena_mas_solida import cadena_mas_solida
from operaciones.difusion_informacion import difusion_informacion
from operaciones.eliminar_amistad import eliminar_amistad
from operaciones.grados_separacion import _distancias_bfs, grados_separacion
from operaciones.ranking import inicializar_ranking, ranking
from operaciones.red_troncal import red_troncal
from operaciones.sugerencias_amistad import sugerencias_amistad
from operaciones.usuarios_a_k_saltos import usuarios_a_k_saltos

ROOT = Path(__file__).parent


def edge_key(a: int, b: int) -> list[int]:
    return [min(a, b), max(a, b)]


def user_json(g, user_id: int) -> dict:
    n = g.nodes[user_id]
    return {"id": n.id, "nombre": n.nombre, "carrera": n.carrera,
            "semestre": n.semestre, "grado": g.grado(n.id)}


def users_json(g, ids) -> list[dict]:
    return [user_json(g, int(user_id)) for user_id in ids]


def edge_json(g, a: int, b: int, **extra) -> dict:
    value = {"a": user_json(g, a), "b": user_json(g, b),
             "weight": g.adj[a][b].interacciones_mes}
    value.update(extra)
    return value


def graph_json(g) -> dict:
    return {
        "nodes": [{"id": n.id, "nombre": n.nombre, "carrera": n.carrera,
                   "semestre": n.semestre, "grado": g.grado(n.id)} for n in g.nodes.values()],
        "edges": [{"a": e.usuario_a, "b": e.usuario_b, "w": e.interacciones_mes} for e in g.aristas()],
    }


def path_bfs(g, a, b):
    dist = _distancias_bfs(g, a, destino=b)
    if b not in dist:
        return []
    path = [b]
    while path[-1] != a:
        actual = path[-1]
        prev = next(u for u, d in dist.items() if d == dist[actual] - 1 and g.son_amigos(u, actual))
        path.append(prev)
    return path[::-1]


def result_for(g, op, q):
    def integer(name): return int(q.get(name, [""])[0])
    if op == "agregar":
        a, b, w = integer("a"), integer("b"), integer("w"); agregar_amistad(g, a, b, w)
        return {"changed": [edge_key(a, b)], "text": f"Amistad {a}-{b} agregada. Ranking: {ranking(g, 10)}"}
    if op == "eliminar":
        a, b = integer("a"), integer("b"); eliminar_amistad(g, a, b)
        return {"changed": [edge_key(a, b)], "text": f"Amistad {a}-{b} eliminada. Ranking: {ranking(g, 10)}"}
    if op == "separacion":
        a, b = integer("a"), integer("b"); path = path_bfs(g, a, b)
        return {"nodes": path, "edges": [edge_key(x, y) for x, y in zip(path, path[1:])],
                "users": users_json(g, path), "text": "Sin camino" if not path else f"{len(path)-1} saltos", "path": path}
    if op == "usuarios_k":
        u, k = integer("u"), integer("k"); dist = _distancias_bfs(g, u, limite=k)
        return {"nodes": list(dist), "layers": dist, "users": [{**user_json(g, u), "distancia": d} for u, d in dist.items()], "text": f"{len(dist)-1} usuarios alcanzables"}
    if op == "solida":
        a, b = integer("a"), integer("b"); r = cadena_mas_solida(g, a, b)
        if not r: return {"text": "Sin camino", "path": []}
        solid, path = r
        return {"nodes": path, "edges": [edge_key(x, y) for x, y in zip(path, path[1:])],
                "users": users_json(g, path), "path": path, "text": f"Solidez total: {solid:.4f}"}
    if op == "troncal":
        es, peso = red_troncal(g); chosen = [edge_key(e.usuario_a, e.usuario_b) for e in es]
        return {"edges": chosen, "edge_details": [edge_json(g, e.usuario_a, e.usuario_b) for e in es], "text": f"Peso total: {peso} | {len(chosen)} aristas"}
    if op == "sugerencias":
        u = integer("u"); r = sugerencias_amistad(g, u)
        friends = list(g.adj[u])
        return {"nodes": [u] + friends + [x[0] for x in r], "suggestions": r, "friends": friends, "source": user_json(g, u), "suggested_users": [{**user_json(g, x), "amigos_en_comun": n} for x, n in r], "text": str(r)}
    if op == "prefijo":
        ids = busqueda_prefijo(g, q.get("texto", [""])[0]); return {"nodes": ids, "users": users_json(g, ids), "text": ", ".join(map(str, ids)) or "Sin coincidencias"}
    if op == "ranking":
        r = ranking(g, integer("k")); return {"nodes": [x[0] for x in r], "ranking": [{"rank": i, **user_json(g, u), "grado": degree} for i, (u, degree) in enumerate(r, 1)], "text": str(r)}
    if op == "criticas":
        cs = amistades_criticas(g); bridges = []
        for c in cs:
            for p in c.puentes:
                a, b = p.extremos; left = []; stack = [a]; seen = {b}
                while stack:
                    u = stack.pop()
                    if u in seen: continue
                    seen.add(u); left.append(u)
                    stack.extend(v for v, _ in g.vecinos(u) if not (u == a and v == b) and not (u == b and v == a))
                right = [u for u in g.nodes if u not in seen]
                bridges.append({"edge": list(p.extremos), "endpoints": [user_json(g, a), user_json(g, b)], "weight": p.interacciones_mes, "sizes": list(p.tamanos), "impact": p.impacto, "component": c.id_componente, "sides": [left, right]})
        return {"edges": [x["edge"] for x in bridges], "bridges": bridges, "text": f"{len(bridges)} amistades críticas"}
    if op == "difusion":
        k = None if q.get("modo", ["sin"])[0] == "sin" else integer("k"); r = difusion_informacion(g, k)
        calendar = [list(x) for x in (r.calendario or ())]
        return {"nodes": list(r.iniciales), "initial": list(r.iniciales), "initial_users": users_json(g, r.iniciales), "calendar": calendar, "transmissions": [[edge_json(g, a, b) for a, b in day] for day in calendar], "coverage": list(r.cobertura), "text": f"Iniciales: {list(r.iniciales)} | {r.metodo} | cota: {r.cota_inferior}"}
    raise ValueError("Operación desconocida")


class Handler(BaseHTTPRequestHandler):
    graph = None
    def send_json(self, value, status=200):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        parsed = urlparse(self.path); q = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/graph": return self.send_json(graph_json(self.graph))
            if parsed.path == "/api/op": return self.send_json(result_for(self.graph, q.pop("op")[0], q))
            if parsed.path == "/api/reset":
                Handler.graph = load_graph(self.graph._demo_folder); self.graph = Handler.graph
                return self.send_json(graph_json(self.graph))
            file = (ROOT / "visual" / ("index.html" if parsed.path == "/" else parsed.path.lstrip("/"))).resolve()
            if file.parent != (ROOT / "visual").resolve() or not file.is_file(): return self.send_error(404)
            data = file.read_bytes(); self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(str(file))[0] or "text/plain"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        except (ValueError, KeyError, StopIteration) as exc: self.send_json({"error": str(exc)}, 400)
    def log_message(self, *_): pass


def load_graph(folder):
    g = cargar_grafo(folder); inicializar_indice_nombres(g); inicializar_ranking(g); g._demo_folder = Path(folder); return g


def main():
    p = argparse.ArgumentParser(description="Demo web local de SocialTAM")
    p.add_argument("carpeta", nargs="?", type=Path, default=Path("datos_demo")); p.add_argument("--port", type=int, default=8000); p.add_argument("--no-browser", action="store_true")
    args = p.parse_args(); Handler.graph = load_graph(args.carpeta)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler); url = f"http://127.0.0.1:{args.port}"
    print(f"SocialTAM visual: {url} (Ctrl+C para salir)")
    if not args.no_browser: threading.Timer(.4, lambda: webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__ == "__main__": main()
