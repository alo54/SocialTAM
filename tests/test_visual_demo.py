from pathlib import Path

from main import cargar_grafo
from operaciones.busqueda_prefijo import inicializar_indice_nombres
from operaciones.ranking import inicializar_ranking
from visual_demo import graph_json, path_bfs, result_for

DATA = Path(__file__).parent / "fixtures" / "sorpresa_sintetico"

def demo_graph():
    g = cargar_grafo(DATA)
    inicializar_indice_nombres(g)
    inicializar_ranking(g)
    return g

def test_visual_shortest_path_and_json():
    g = demo_graph()
    path = path_bfs(g, 901, 42)
    response = result_for(g, "separacion", {"a": ["901"], "b": ["42"]})
    assert path[0] == 901 and path[-1] == 42
    assert response["path"] == path
    assert len(graph_json(g)["nodes"]) == len(g.nodes)

def test_visual_mutation_stays_in_memory():
    g = demo_graph()
    result_for(g, "agregar", {"a": ["333"], "b": ["42"], "w": ["3"]})
    assert g.son_amigos(333, 42)
    result_for(g, "eliminar", {"a": ["333"], "b": ["42"]})
    assert not g.son_amigos(333, 42)
