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
- Opción 4: red troncal mediante un bosque de expansión máximo con Prim.
- Opción 5: sugerencias de amistad por amigos en común a dos niveles.
- Menú y medición del tiempo de cada operación.

Las opciones 6 a 9, el índice de nombres y el ranking todavía no están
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

## Red troncal

La opción 4 obtiene un bosque de expansión de peso máximo: dentro de cada
componente conexa conserva suficientes amistades para conectar a todos sus
usuarios, elimina los ciclos y maximiza la suma de interacciones mensuales. Los
usuarios aislados se conservan como componentes sin aristas.

La implementación aplica Prim desde el menor ID no visitado de cada componente.
Cada amistad candidata se guarda en `heapq` con la prioridad:

```text
(-interacciones, id_menor, id_mayor, arista_original)
```

`heapq` es un min-heap. Para dos pesos `w1 > w2` se cumple `-w1 < -w2`, de modo
que negar el peso solo en la prioridad hace que salga primero la amistad con más
interacciones. Matemáticamente, minimizar la suma de `-w` equivale a maximizar
la suma de `w`. El objeto `Edge` y su peso original nunca se modifican; el total
se calcula con los pesos positivos originales. Las amistades de peso cero siguen
siendo candidatas válidas.

Los IDs canónicos de los extremos resuelven los empates. Junto con el recorrido
inicial de usuarios por ID ascendente, esto hace que la lista resultante no
dependa del orden de inserción de las aristas.

### Correctitud por la propiedad del corte

En cada paso, los usuarios visitados y los no visitados forman un corte. La
amistad extraída es una de peso original máximo entre las candidatas que cruzan
ese corte. Por la propiedad del corte para árboles de expansión máximos, existe
un árbol máximo que contiene esa amistad; por tanto, añadirla es una decisión
segura. Solo se acepta cuando incorpora un usuario nuevo, así que nunca forma un
ciclo. Al terminar el heap, todos los usuarios alcanzables desde el inicio están
conectados y se han elegido exactamente `V_i - 1` aristas para esa componente.
Repetir el argumento desde cada usuario aún no visitado produce un bosque máximo
con `V - C` aristas, donde `C` incluye las componentes aisladas.

### Complejidad de esta implementación

Ordenar los IDs iniciales cuesta `O(V log V)`. Cada amistad se inserta como
candidata a lo sumo una vez y cada operación del heap cuesta `O(log E)`, por lo
que el tiempo total es `O(V log V + E log E)`. En un grafo simple también puede
expresarse como `O((V + E) log V)`. El conjunto de visitados usa `O(V)`, el heap
puede crecer hasta `O(E)` y el resultado contiene `O(V)` aristas; el espacio
auxiliar total es `O(V + E)`.

### Comparación y limitaciones

- Kruskal ordena globalmente las `E` aristas y usa conjuntos disjuntos. También
  cuesta `O(E log E)`, obtiene un bosque de forma natural y se usa como referencia
  independiente en las pruebas. Prim crece una componente a la vez y aprovecha
  directamente las listas de adyacencia existentes.
- Prim sin heap debe buscar linealmente la siguiente mejor conexión. Su versión
  habitual cuesta `O(V²)`, razonable para grafos densos pero menos conveniente
  para el dataset grande y disperso.
- Si varios bosques tienen el mismo peso máximo, no existe una única respuesta
  matemática. Se devuelve de forma reproducible la determinada por los IDs.
- El resultado representa la fotografía actual de interacciones mensuales; no
  incorpora calidad, antigüedad ni evolución temporal de las amistades.
- En un grafo desconectado no puede existir un solo árbol global: el contrato
  devuelve deliberadamente un árbol máximo por componente.

## Sugerencias de amistad

La opción 5 conserva la propuesta de Alondra: recorre dos niveles de amistades,
cuenta candidatos en una tabla Hash auxiliar y usa un heap para devolverlos por
prioridad. El diccionario integrado de Python se utiliza aquí como apoyo para el
conteo exacto; no sustituye la obligación del equipo de implementar las
estructuras de datos propias exigidas por el curso.

Para un usuario `u`, primero se construye el conjunto `N(u)` de amigos directos.
Después se recorre la lista de vecinos de cada `v` en `N(u)`. Cada vez que
aparece un usuario `x` que no es `u` ni pertenece a `N(u)`, se incrementa
`conteo[x]`. No se usa el comportamiento habitual de BFS que marca a `x` como
visitado en su primera aparición: si aparece desde tres amigos directos
distintos, esas tres apariciones representan exactamente tres amigos en común.

Una vez terminado el conteo se construye `heapq` con llaves:

```text
(-cantidad_amigos_en_comun, id_usuario)
```

El signo negativo hace que el min-heap extraiga primero la cantidad mayor. Para
cantidades iguales, el segundo campo ordena por el ID menor. Los pesos de las
amistades no intervienen en esta función, por lo que una amistad con cero
interacciones sigue contando como amistad.

### Correctitud del conteo y del orden

Un candidato `x` se visita una vez desde cada usuario que pertenece a la
intersección `N(u) ∩ N(x)`. Como el grafo no admite amistades duplicadas, cada
incremento corresponde a un amigo en común distinto y no puede contarse dos
veces desde el mismo amigo. Al excluir previamente a `u` y a todo `N(u)`, todos
los elementos restantes son usuarios no amigos alcanzables en exactamente dos
pasos. Por tanto, el diccionario guarda el conteo correcto para todos y solo los
candidatos válidos.

Finalmente, el orden lexicográfico del heap sobre
`(-cantidad, id)` devuelve primero el mayor conteo y resuelve cada empate por el
menor ID. Si el diccionario queda vacío, el heap también queda vacío y se
devuelve `[]`.

### Complejidad específica

Sea `d(u)` el grado del usuario inicial, sea
`S = Σ d(v)` para todos sus amigos directos `v`, y sea `C` el número de
candidatos distintos. Construir el conjunto de amigos cuesta `O(d(u))` y el
recorrido de segundo nivel cuesta `O(S)`, suponiendo acceso Hash promedio
`O(1)`. Crear el heap con `heapify` cuesta `O(C)` y extraer los `C` resultados
cuesta `O(C log C)`. El tiempo total es:

```text
O(d(u) + S + C log C)
```

El conjunto de amigos, el diccionario y el heap requieren `O(d(u) + C)` de
espacio auxiliar; la lista devuelta ocupa `O(C)`.

### Comparación y limitaciones

- Ordenar directamente los pares también costaría `O(C log C)` y sería una
  alternativa breve. El heap respeta la propuesta acordada y permitiría obtener
  solo los primeros `k` con `O(C + k log C)` si el contrato cambiara.
- Una búsqueda exhaustiva puede revisar todos los usuarios y calcular
  `N(u) ∩ N(x)` para cada uno. Es útil como referencia independiente de pruebas,
  pero inspecciona incluso usuarios de otras componentes y realiza trabajo
  innecesario frente al recorrido local de dos niveles.
- Un Bloom Filter usa menos memoria para pertenencia aproximada, pero puede dar
  falsos positivos y por sí solo no conserva conteos exactos. No es apropiado
  para este contrato.
- La recomendación solo considera cantidad de amigos en común. No usa el número
  de interacciones, carrera, semestre ni otras medidas de afinidad.
- Solo se consideran candidatos a distancia dos; una persona potencialmente
  relevante a mayor distancia no aparece.
- Como se devuelve la lista completa, el heap no mejora la cota asintótica
  respecto de un ordenamiento directo.

## Validación actual

La suite contiene 50 pruebas: las 44 pruebas previas y 6 específicas de
sugerencias de amistad. Se conservan las 9 pruebas de la cadena más sólida, que
cubren caminos largos que superan a uno corto,
pesos cero, ciclos, actualización de rutas, empates independientes del orden de
carga, componentes desconectadas, usuarios aislados, IDs no consecutivos,
validación de usuarios y el convenio de origen igual a destino.

Además, en un grafo pequeño se comparan todas las parejas de usuarios contra
una referencia independiente que enumera todos los caminos simples. No se usan
librerías externas de grafos.

Las pruebas de red troncal cubren máximo conocido, ciclos, varias componentes,
usuarios aislados, grafo vacío, pesos cero, pesos iguales, IDs no consecutivos,
independencia del orden, preservación de las aristas originales, conectividad,
ausencia de ciclos y el conteo `V - C`. Dos grafos se contrastan con una
implementación independiente de Kruskal y producen el mismo peso máximo.

Las pruebas de sugerencias cubren conteos distintos, candidatos encontrados por
varios amigos, empates por ID, exclusiones, aislados, componentes desconectadas,
usuarios inexistentes, IDs no consecutivos, peso cero, ciclos, ausencia de
sugerencias, independencia del orden y ausencia de mutaciones. Para cada
usuario de un grafo de prueba, el resultado coincide con una referencia
independiente basada en intersecciones de conjuntos de amigos.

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

Resultados de red troncal sobre los datasets oficiales:

| Dataset | Usuarios | Amistades | Componentes | Aristas elegidas | Peso total | Tiempo de Prim |
|---|---:|---:|---:|---:|---:|---:|
| pequeño | 30 | 71 | 3 | 27 | 929 | 0.791 ms |
| grande | 3000 | 19345 | 3 | 2997 | 172175 | 179.014 ms |

En ambos casos se verificó que `aristas elegidas = V - C`, que el bosque no
tiene ciclos y que conserva exactamente las componentes originales. Kruskal
independiente obtuvo respectivamente los mismos pesos `929` y `172175`. Los
tiempos corresponden a una ejecución local y solo son orientativos.

Consultas de sugerencias sobre los datasets oficiales:

| Dataset | Usuario | Grado | Candidatos | Primeras sugerencias | Tiempo |
|---|---:|---:|---:|---|---:|
| pequeño | 27 | 10 | 10 | `(19, 5), (21, 3), (3, 2), (10, 2), (28, 2)` | 0.046 ms |
| pequeño | 23 | 9 | 12 | `(29, 6), (14, 4), (2, 2), (6, 2), (4, 1)` | 0.075 ms |
| pequeño | 11 | 0 | 0 | `[]` | 0.004 ms |
| grande | 2666 | 240 | 382 | `(52, 16), (1744, 14), (2235, 14), (880, 13), (1653, 13)` | 1.737 ms |
| grande | 1720 | 231 | 378 | `(1831, 15), (2134, 15), (88, 13), (281, 13), (1586, 13)` | 1.583 ms |
| grande | 1064 | 0 | 0 | `[]` | 0.012 ms |

Todas estas consultas coincidieron con la referencia por intersección de
conjuntos. Los tiempos corresponden a una ejecución local y son orientativos.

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
