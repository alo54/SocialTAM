# SocialTAM

Proyecto en Python 3.10+ sin dependencias externas.

## Ejecución

Desde la raíz del proyecto:

```bash
python main.py datos_demo
python main.py /ruta/a/pequeno
python main.py /ruta/a/grande
```

En Windows se puede usar `python main.py "C:\ruta\a\pequeno"` (o `py` en
lugar de `python`). La carpeta debe contener `usuarios.csv` y `amistades.csv`
con los encabezados del enunciado. `datos_demo` es un ejemplo sintético propio,
no uno de los conjuntos oficiales ni un fixture de pruebas.

Para ejecutar todas las pruebas:

```bash
python -m unittest discover -s tests -v
```

## Funcionalidades implementadas

- Carga de CSV UTF-8 (también con BOM), perfiles y amistades no dirigidas.
- Base de `Node`, `Edge` y `Graph`, con IDs no consecutivos, amistades con cero
  interacciones y usuarios aislados.
- Opción 1: grados de separación mediante BFS.
- Opción 2: usuarios a `k` saltos o menos mediante BFS.
- Opción 3: cadena de amistad más sólida mediante Dijkstra.
- Menú y medición del tiempo de cada operación.

Las opciones 4 a 9, el índice de nombres y el ranking todavía no están
implementados. Sus módulos conservan las firmas previstas y señalan el trabajo
pendiente con `NotImplementedError`.

## Cadena de amistad más sólida

Para una amistad con `w` interacciones mensuales se define el costo:

```text
c(w) = 1 / (1 + w)
```

Por tanto, incluso una amistad con cero interacciones tiene costo `1`, y todos
los costos son estrictamente positivos. Para una cadena no vacía
`P = (e1, e2, ..., ek)`:

```text
C(P) = c(e1) + c(e2) + ... + c(ek)
S(P) = 1 / C(P)
```

Maximizar la solidez `S(P)` equivale a minimizar el costo `C(P)`. Una cadena
con más aristas puede ganar si cada una representa una amistad mucho más
activa. Cuando origen y destino son el mismo usuario se devuelve, por convenio,
`(float("inf"), [origen])`; si están en componentes distintas se devuelve
`None`.

### Algoritmo y correctitud

La función aplica Dijkstra con un heap de pares `(distancia, id)`. Al extraer
una entrada obsoleta, la descarta; al extraer el destino con su distancia
vigente, termina y reconstruye la cadena mediante el diccionario de
predecesores.

Dijkstra es correcto aquí porque `c(w) > 0` para todo `w >= 0`. Cuando un
usuario sale del heap con la menor distancia vigente, ninguna ruta que pase por
un usuario aún pendiente puede abaratarla: añadir otra arista siempre aumenta
el costo. Las relajaciones consideran todas las formas de mejorar cada vecino;
por ello, al extraer el destino, su costo es mínimo. Los predecesores guardados
en esas mejoras forman la cadena que alcanza dicho costo. Si el heap se vacía,
no existe camino desde el origen al destino.

Para que un empate no dependa del orden de las filas del CSV, los vecinos se
recorren por ID ascendente, el heap desempata por ID y, ante el mismo costo, se
elige el predecesor de menor ID.

### Complejidad

Sean `V` los usuarios y `E` las amistades de la componente explorada. Con
`heapq`, Dijkstra cuesta `O((V + E) log V)`. Ordenar las listas de vecinos
durante la consulta queda dentro de la misma cota, pues cada lista se ordena a
lo sumo una vez. El espacio auxiliar es `O(V + E)` en el peor caso: distancias y
predecesores usan `O(V)`, y el heap puede conservar entradas obsoletas hasta
`O(E)`.

### Limitaciones y alternativas

- La fórmula es un modelo acordado: premia muchas interacciones, pero no mide
  su calidad, antigüedad ni reciprocidad.
- Los costos usan `float`; diferencias extremadamente pequeñas pueden quedar
  sujetas a la precisión de punto flotante.
- La búsqueda se calcula por consulta y no precalcula rutas entre todos los
  pares.
- BFS sería más barato, `O(V + E)`, pero minimiza saltos y no el costo ponderado.
- Bellman-Ford admitiría costos negativos, pero aquí no son necesarios y su
  costo `O(VE)` sería mayor. La transformación positiva permite conservar
  Dijkstra.
- Floyd-Warshall puede servir para muchas consultas entre todos los pares, pero
  requiere `O(V³)` tiempo y `O(V²)` espacio, poco conveniente para el dataset
  grande.

## Validación actual

La suite contiene 37 pruebas: las 28 pruebas previas y 9 específicas de la
cadena más sólida. Estas últimas cubren caminos largos que superan a uno corto,
pesos cero, ciclos, actualización de rutas, empates independientes del orden de
carga, componentes desconectadas, usuarios aislados, IDs no consecutivos,
validación de usuarios y el convenio de origen igual a destino.

Además, en un grafo pequeño se comparan todas las parejas de usuarios contra
una referencia independiente que enumera todos los caminos simples. No se usan
librerías externas de grafos.

Consultas de comprobación realizadas sobre los datasets oficiales disponibles:

| Dataset | Consulta | Resultado |
|---|---:|---|
| pequeño | `1 -> 30` | solidez `14.79352226720648`, cadena `[1, 28, 29, 30]` |
| pequeño | `13 -> 25` | solidez `4.242424242424242`, cadena `[13, 22, 25]` |
| pequeño | `1 -> 11` | `None` (componentes distintas) |
| pequeño | `11 -> 11` | `(inf, [11])` |
| grande | `1 -> 3000` | solidez `4.5663263631290425`, cadena `[1, 2588, 236, 1673, 38, 3000]` |
| grande | `341 -> 2721` | solidez `2.2913222775022666`, cadena `[341, 1406, 895, 2438, 1192, 1507, 487, 2169, 1011, 794, 2721]` |
| grande | `1 -> 1064` | `None` (componentes distintas) |
| grande | `1064 -> 1064` | `(inf, [1064])` |

## Contratos de funciones

| Módulo / función | Retorno |
|---|---|
| `grados_separacion` | `int` o `None` si no hay camino |
| `usuarios_a_k_saltos` | `list[int]` |
| `cadena_mas_solida` | `(solidez, list[int])` o `None` |
| `red_troncal` | `(list[Edge], peso_total)` |
| `sugerencias_amistad` | `list[tuple[int, int]]` |
| `busqueda_prefijo` | `list[int]` |
| `ranking` | `list[tuple[int, int]]` |
| `agregar_amistad` | `None` (modifica el grafo) |
| `eliminar_amistad` | `None` (modifica el grafo) |
