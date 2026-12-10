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

## Evaluación experimental definitiva

Consulta la [tabla compacta, las comparaciones y la interpretación](experimentos/RESULTADOS.md).
La campaña registra todos los casos y muestras de ambos datasets oficiales en
[mediciones.json](experimentos/mediciones.json). Para repetirla desde la raíz
sin sobrescribir ese archivo:

```bash
python -B -m experimentos.evaluar --salida experimentos/repeticion.json
```

La validación final aprobó **117 pruebas**, incluidas dos de integración del
menú con [un dataset sintético](tests/fixtures/sorpresa_sintetico). Las
mediciones de las etapas de implementación se conservan como preliminares.

## Funcionalidades implementadas

- Carga de CSV UTF-8 (también con BOM), perfiles y amistades no dirigidas.
- Base de `Node`, `Edge` y `Graph`, con IDs no consecutivos, amistades con cero
  interacciones y usuarios aislados.
- Opción 1: grados de separación mediante BFS.
- Opción 2: usuarios a `k` saltos o menos mediante BFS.
- Opción 3: cadena de amistad más sólida mediante Dijkstra.
- Opción 4: red troncal mediante un bosque de expansión máximo con Prim.
- Opción 5: sugerencias de amistad por amigos en común a dos niveles.
- Opción 6: búsqueda por prefijo mediante un Trie propio.
- Opción 7: ranking de influencia mediante una Skip List propia.
- Opción 8: agregar amistades y actualizar el ranking incrementalmente.
- Opción 9: eliminar amistades y actualizar el ranking incrementalmente.
- Opción 11: amistades críticas por componente conexa.
- Opción 12: difusión estratégica de información.
- Menú y medición del tiempo de cada operación.

Las nueve funciones obligatorias y las dos funciones extra están implementadas.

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

## Búsqueda por prefijo

La opción 6 sigue la propuesta original de Alondra mediante un Trie implementado
desde cero en `estructuras/trie.py`. Esta es la primera de las dos estructuras
de datos propias requeridas por el profesor. No se usa ninguna implementación
externa.

Cada `NodoTrie` contiene un diccionario de hijos indexado por carácter y una
lista de IDs cuyos nombres terminan exactamente en ese nodo. Esto permite que
varios usuarios con el mismo nombre conserven IDs distintos. Los nombres se
insertan carácter por carácter después de aplicar `casefold()`, pero los textos
originales almacenados en los objetos `Node` nunca se modifican.

`inicializar_indice_nombres` construye el Trie una sola vez después de cargar
los CSV y lo guarda en `Graph.indice_nombres`, usando el punto de integración
que ya existía. Cada consulta reutiliza esa misma instancia: recorre únicamente
los caracteres del prefijo y, si existen, visita el subárbol alcanzado para
recuperar los IDs. No recorre `Graph.nodes` ni reconstruye el índice.

Los prefijos y los nombres usan la misma normalización `casefold()`. Se ignoran
mayúsculas y minúsculas, pero no se eliminan acentos ni se aplica otra
transformación. El prefijo vacío termina en la raíz y, por decisión documentada,
devuelve todos los IDs del índice ordenados ascendentemente.

### Correctitud

Después de recorrer los primeros `p` caracteres normalizados, el nodo actual
representa exactamente el prefijo de longitud `p`: esto se cumple para la raíz
y se conserva al seguir el hijo asociado con cada carácter. Si falta un hijo,
ningún nombre insertado tiene ese prefijo y el resultado correcto es `[]`.

Si el recorrido termina, todo nombre coincidente acaba en el nodo actual o en
uno de sus descendientes, y ningún nombre fuera de ese subárbol comienza con el
prefijo. Recorrer ese subárbol recupera por tanto todos y solo los IDs válidos.
El ordenamiento final hace el resultado determinista e independiente del orden
de inserción.

### Construcción, consulta y espacio

Sea `T` el número total de caracteres normalizados de todos los nombres y `N`
el número de usuarios. Construir el índice cuesta `O(T)` tiempo esperado por los
accesos a diccionarios y `O(T + N)` espacio: hay como máximo un nodo nuevo por
carácter y se almacena una vez cada ID.

Para una consulta, sean `P` la longitud normalizada del prefijo, `R` la cantidad
de nodos del subárbol coincidente y `K` la cantidad de IDs recuperados:

- recorrer el prefijo cuesta `O(P)`;
- recorrer el subárbol cuesta `O(R)`;
- recuperar los IDs cuesta `O(K)`;
- ordenarlos cuesta `O(K log K)`.

Por tanto, la consulta completa cuesta `O(P + R + K log K)`. Su espacio auxiliar
es `O(R + K)` en el peor caso por la pila iterativa y la lista de resultados. El
Trie persistente conserva el espacio `O(T + N)` calculado al cargar los datos.

### Comparación y limitaciones

- Una búsqueda lineal con `casefold().startswith()` requiere revisar los `N`
  usuarios en cada consulta. Se utiliza como referencia de pruebas, pero no en
  la implementación principal.
- Una lista ordenada de nombres permitiría localizar el inicio del rango con
  búsqueda binaria, aunque mantenerla ante inserciones es más costoso y aún
  requiere delimitar el rango completo del prefijo.
- Una tabla Hash ofrece búsquedas eficientes de nombres completos, pero no
  resuelve prefijos arbitrarios sin recorrer sus llaves.
- El Trie puede consumir más memoria que una lista porque cada nodo mantiene un
  diccionario de hijos.
- `casefold()` resuelve diferencias de caso, no equivalencias entre texto con y
  sin acento ni distintas normalizaciones Unicode.
- El prefijo vacío debe recorrer todo el Trie y ordenar todos los IDs, por lo que
  es intencionalmente la consulta más amplia.
- El índice refleja los usuarios presentes durante su construcción. Las futuras
  operaciones de alta de usuarios, si se agregan al proyecto, deberán mantenerlo
  sincronizado.

## Ranking de influencia

La opción 7 sigue directamente la propuesta original de Alondra mediante una
Skip List probabilística implementada desde cero en `estructuras/skip_list.py`.
Es la segunda estructura propia requerida por el profesor, junto con el Trie.
No se sustituye por AVL, heap ni una lista ordenada convencional.

La estructura tiene un nodo centinela inicial y nodos con referencias hacia
adelante en todos los niveles que alcanzan. El nivel de cada nodo se genera con
probabilidad `0.5` usando una instancia privada de `random.Random`; el constructor
acepta una semilla para reproducir exactamente los niveles durante las pruebas.
El nivel inferior contiene todas las llaves ordenadas, mientras que los niveles
superiores contienen subconjuntos que permiten saltar elementos.

La Skip List funciona como un conjunto: insertar una llave duplicada y eliminar
una inexistente devuelven `False` sin cambiar la estructura. Ofrece búsqueda,
inserción, eliminación y recuperación de los primeros `k` elementos sin usar
`sorted()` ni recorridos globales en el código principal.

### Llave y construcción del ranking

Cada usuario se almacena con la llave:

```text
(-grado, id_usuario)
```

Si un usuario tiene mayor grado, su valor negativo es menor y aparece antes en
el orden natural de tuplas. Si dos grados son iguales, el segundo campo coloca
primero el ID menor. El grado cuenta amistades directas, sin considerar sus
interacciones; por ello las amistades de peso cero también incrementan el grado.

`inicializar_ranking` inserta una llave por cada usuario después de cargar el
grafo, incluidos los usuarios aislados con llave `(0, id)`, y guarda el índice en
`Graph.indice_ranking`. Las consultas reutilizan esa instancia y recorren solo
los primeros `k` nodos del nivel inferior. Para `k = 0` se devuelve `[]`; si `k`
supera el tamaño se devuelven todos los usuarios; un valor negativo produce
`ValueError`.

### Correctitud

En cada nivel, las referencias de la Skip List permanecen ordenadas. La búsqueda
avanza mientras la siguiente llave sea menor que el objetivo y desciende cuando
avanzar lo rebasaría; por tanto, al llegar al nivel cero queda situada justo
antes de la única posición posible de la llave. La inserción enlaza el nodo en
esa posición en todos sus niveles, y la eliminación retira exactamente esas
referencias. Así se conserva el orden y el nivel cero contiene todas y solo las
llaves vigentes.

Como el orden de las llaves `(-grado, id)` es exactamente el contrato del
ranking, recorrer desde el primer nodo del nivel cero produce primero el mayor
grado y resuelve empates por menor ID. Convertir de nuevo `(-grado, id)` a
`(id, grado)` conserva ese orden.

### Complejidades y límite de niveles

Con probabilidad `0.5`, la altura esperada es logarítmica. Para `V` usuarios:

- buscar, insertar y eliminar cuestan `O(log V)` esperado y `O(V)` en el peor
  caso probabilístico;
- construir el índice cuesta `O(V log V)` esperado y `O(V²)` en el peor caso;
- recuperar y convertir el top `k` cuesta `O(min(k, V))`;
- el espacio esperado es `O(V)`, aproximadamente dos referencias por nodo con
  probabilidad `0.5`.

Se permiten los niveles `0..16`, es decir, hasta 17 referencias por nodo. Llegar
al nivel 16 tiene probabilidad `1/65536`, un límite holgado para los 3000 usuarios
del dataset grande y suficiente para mantener recorridos cortos sin permitir
alturas ilimitadas. Con este límite constante, el espacio peor caso también es
`O(V)`, concretamente `O(17V)`. Para volúmenes muy superiores a 65536 usuarios
convendría elevar o calcular dinámicamente el límite.

### Comparación, actualizaciones y limitaciones

- Un AVL ofrece `O(log V)` determinista, pero requiere mantener alturas y hacer
  rotaciones. La Skip List logra una complejidad esperada equivalente con
  enlaces y recorridos más sencillos.
- Un heap permite consultar rápidamente el primer usuario, pero eliminar o
  actualizar una llave arbitraria requiere índices auxiliares, y obtener un top
  `k` completamente ordenado implica extracciones o una copia destructiva.
- Ordenar globalmente cuesta `O(V log V)` cada vez y no permite actualizaciones
  incrementales eficientes.
- La forma interna es probabilística, aunque el nivel inferior y el resultado
  del ranking siempre son deterministas para las mismas llaves.
- El límite fijo de niveles reduce el beneficio asintótico para colecciones muy
  superiores al tamaño previsto.
- La influencia se define únicamente como número de amigos; no considera pesos,
  calidad de interacción ni otras características del perfil.

Las opciones 8 y 9 actualizan solo los dos usuarios afectados. Eliminan cada
llave anterior `(-grado_anterior, id)` e insertan después
`(-grado_nuevo, id)`, reutilizando las operaciones de la Skip List.

## Agregar y eliminar amistades

Estas operaciones completan la propuesta de Alondra: el grafo conserva las
amistades y la Skip List mantiene el ranking ordenado sin reconstruirlo. Agregar
usa `Graph.insertar_arista` y eliminar usa `Graph.quitar_arista`, por lo que se
mantienen las dos direcciones de cada amistad y `num_aristas`. Los CSV nunca se
escriben; todos los cambios existen solamente en memoria.

Antes de modificar algo se validan los dos usuarios, la autoamistad, el peso y
la existencia o ausencia de la amistad según corresponda. También se comprueba
que `Graph.indice_ranking` esté inicializado, que ambas llaves anteriores existan
y que las nuevas todavía no estén presentes.

Si los grados anteriores son `d(a)` y `d(b)`, agregar reemplaza:

```text
(-d(a), a) por (-(d(a) + 1), a)
(-d(b), b) por (-(d(b) + 1), b)
```

Eliminar hace el reemplazo equivalente con `d - 1`. Solo estos dos grados
cambian al agregar o eliminar una arista, así que ninguna llave de otro usuario
necesita tocarse. El Trie tampoco cambia porque los nombres permanecen iguales.

### Consistencia y recuperación

El auxiliar compartido `operaciones/actualizar_ranking.py` separa validación y
reemplazo. Primero elimina las dos llaves anteriores y después inserta las dos
nuevas, comprobando todos los valores de retorno de la Skip List. Si algún paso
falla, elimina cualquier llave nueva ya insertada y restaura las anteriores. La
operación pública revierte entonces la inserción o eliminación del grafo.

Por tanto, al terminar correctamente, el grafo contiene la amistad exactamente
cuando corresponde y el ranking contiene una llave `(-grado, id)` por usuario.
Si una validación falla, ninguna estructura ha sido modificada; si falla la
actualización del índice, el mecanismo de recuperación devuelve ambas al estado
anterior. La misma instancia de Skip List y la misma instancia de Trie se
conservan durante todo el proceso.

### Complejidad y comparación

Consultar o modificar las adyacencias usa tiempo esperado `O(1)` con los
diccionarios del grafo. Cada operación realiza una cantidad constante de
búsquedas, eliminaciones e inserciones en la Skip List. Por ello:

- tiempo esperado por amistad: `O(log V)`;
- peor caso probabilístico: `O(V)`;
- espacio auxiliar: `O(1)`, pues las listas de cambios y recuperación contienen
  como máximo las llaves de dos usuarios.

Reconstruir el ranking exigiría volver a obtener `V` grados e insertar u ordenar
todos los usuarios, con costo esperado `O(V log V)` y una estructura nueva. La
actualización incremental conserva el índice y limita el trabajo a dos usuarios.

El máximo fijo `0..16` de la Skip List sigue siendo una limitación teórica: es
adecuado para los datasets actuales, pero para colecciones muy superiores a
`65536` usuarios convendría elevarlo o calcularlo según el tamaño. El mecanismo
de recuperación supone además que las primitivas ya probadas de `Graph` y
`SkipList` pueden ejecutar la reversión; no ofrece persistencia ni control de
concurrencia, aspectos fuera del alcance del proyecto.

## Amistades críticas por componente conexa

La opción 11 implementa la primera funcionalidad extra acordada con Alondra.
Identifica las amistades cuya eliminación separaría una parte de la red y
cuantifica cuántos pares de usuarios perderían conectividad. Cada consulta usa
el grafo original en su estado actual, incluidas las amistades con cero
interacciones y los cambios de las opciones 8 y 9.

`amistades_criticas(g)` devuelve una lista de `ComponenteCritica` con
`id_componente` (el menor ID de la componente), `num_usuarios` y `puentes`.
Incluye los aislados y las componentes con lista de puentes vacía. Cada
`AmistadCritica` contiene `extremos` en orden ascendente, el peso original
`interacciones_mes`, los `tamanos` de los grupos en el mismo orden que los
extremos y el `impacto` en pares de usuarios. Las componentes se ordenan por ID
y sus puentes por impacto descendente y luego por ambos IDs. Un grafo vacío
devuelve `[]`. El tiempo del menú incluye el ordenamiento del resultado.

### DFS, descubrimiento y low

1. Se inicia un DFS en cada usuario que aún no tiene tiempo de descubrimiento.
   Al descubrirlo, se asigna un tiempo único y se inicializa su tamaño en uno.
2. Cada marco de la pila conserva el iterador de vecinos y la amistad por la que
   llegó al usuario. Se omite el enlace inverso hacia el padre. Al encontrar
   un vecino nuevo se apila su marco. Si el vecino ya se descubrió, se usa su
   tiempo para actualizar `low`.
3. Al agotar los vecinos, se cierra el marco. Se suman los tamaños de
   subárbol al padre y se propaga `low`. En ese momento se decide si la arista
   de entrada es un puente y se registra el tamaño del subárbol del hijo.
4. Al cerrar la raíz se conoce el tamaño `n` de la componente. Para cada puente
   con subárbol de tamaño `s`, los grupos tienen tamaños `s` y `n - s`. Hay
   `s * (n - s)` pares separados, uno por cada combinación entre los grupos.

El tiempo de descubrimiento indica cuándo se visitó un usuario por primera
vez. `low[v]` es el menor tiempo que se puede alcanzar desde el subárbol de
`v` usando las aristas del árbol DFS hacia abajo y, como máximo, una arista
de regreso a un ancestro. Se obtiene tomando el mínimo entre el descubrimiento
propio, los tiempos de vecinos ya descubiertos distintos del padre y los
valores `low` de los hijos.

En un DFS de un grafo no dirigido, las aristas fuera del árbol unen ancestros
con descendientes. Para una arista del árbol entre `u` y su hijo `v`, si
`low[v] <= descubrimiento[u]`, el subárbol tiene una salida alternativa hacia
`u` o uno de sus ancestros. Si `low[v] > descubrimiento[u]`, la arista
`u-v` es la única salida. Quitarla separa exactamente el subárbol de `v`
del resto de la componente. Una arista fuera del árbol tiene como ruta
alternativa el camino del árbol, así que tampoco requiere una prueba de puente
propia. Esta propiedad permite obtener el impacto sin recorridos adicionales.

### Complejidad y limitaciones

Con `V` usuarios y `E` amistades, el análisis DFS cuesta `O(V + E)` en
tiempo esperado con diccionarios y `O(V)` en memoria auxiliar. Cada entrada
de adyacencia se examina una vez. La pila explícita usa hasta `O(V)` marcos
y permite recorrer cadenas más profundas que el límite de recursión de Python.

Para `C` componentes y `B_i` puentes en la componente `i`, el ordenamiento
añade `O(C log C + Σ B_i log B_i)` en el peor caso. La salida ocupa
`O(C + Σ B_i)`, acotado por `O(V)` porque los puentes forman un bosque.

La alternativa de ignorar cada arista y repetir la búsqueda de conectividad
cuesta hasta `O(E(V + E))`. Se usa como referencia de validación en grafos
pequeños. La implementación supone el grafo simple y no dirigido de SocialTAM.
El impacto mide la desconexión al retirar una sola amistad y es independiente
de su peso. Cada consulta analiza de nuevo las adyacencias actuales.

## Difusión estratégica de información

La opción 12 implementa la segunda función extra acordada con Alondra. Encuentra
alumnos a quienes informar inicialmente para hacer llegar un mensaje a toda la
red. La modalidad A resuelve el problema sin plazo y la B busca un conjunto
pequeño que permita informar a todos en un máximo de `k` días.

### Modelo y cotas

Los alumnos iniciales están informados en el día 0. En cada día posterior, las
transmisiones forman un emparejamiento entre alumnos informados al inicio del
día y amigos todavía no informados. Cada transmisor y cada receptor se usan a
lo sumo una vez ese día. Los receptores quedan disponibles como transmisores
al día siguiente. Toda amistad existente es elegible, con cualquier peso.

Cada componente se resuelve por separado. Los calendarios se pueden ejecutar
simultáneamente porque sus usuarios y amistades son disjuntos. Por tanto, el
óptimo global es la suma de los óptimos de las componentes.

Sin plazo basta un alumno por componente. Es necesario porque el mensaje no
puede cruzar a otra componente. Es suficiente porque las aristas de un árbol de
expansión llevan el mensaje a todos, incluso si se usa una sola transmisión por
día en la componente. Se elige el usuario de mayor grado y, ante empate, el de
menor ID. Es un criterio determinista de selección, sin garantía sobre la
duración de un calendario.

Con plazo, si hay `s` alumnos informados al inicio, al terminar un día puede
haber como máximo `2s`. Por inducción, en `k` días pueden estar informados a
lo sumo `s * 2**k`. Una componente de tamaño `n` requiere al menos
`ceil(n / 2**k)` alumnos iniciales. Para `n > 0` se calcula como
`((n - 1) >> k) + 1`, sin construir la potencia. Se suman las cotas de
duplicación por componente. Con `k = 0`, todos deben estar informados
desde el inicio.

### Construcción de calendarios factibles

- **Hacia adelante.** Se parte de tantos alumnos iniciales como indica la cota,
  priorizando mayor grado y menor ID. Cada transmisor elegible elige un amigo
  disponible con la misma prioridad. Reservar cada receptor evita duplicados.
  Se activan nuevos transmisores al día siguiente. Si queda alguien sin recibir
  el mensaje al vencer el plazo, se agrega al conjunto inicial. Como esa persona
  nunca participó en el calendario, las transmisiones siguen siendo válidas.
- **Hacia atrás.** Se empieza con toda la componente informada al final del
  último día. Se recorren candidatos a receptor de menor a mayor grado y, ante
  empate, de mayor a menor ID. Para cada uno se elige un amigo disponible de
  mayor grado y menor ID. Los extremos de cada pareja se reservan ese día.
  El receptor se retira del conjunto que debía estar informado el día anterior.
  Los transmisores permanecen en ese conjunto, de modo que al invertir el orden
  de los días todas las transmisiones respetan el modelo.

Se conserva el plan con menos alumnos iniciales, con desempate por la lista
ordenada de IDs. Si el primer plan ya alcanza la cota, puede omitirse el segundo.
Cada componente de tamaño `n > 1` usa como máximo `min(k, n - 1)` días
productivos. En un calendario factible, cada día productivo informa a alguien
nuevo y los días sin transmisiones se pueden omitir.

### Búsqueda exacta temporal

Cuando queda una brecha y la componente tiene hasta **12 usuarios**, se prueban
conjuntos iniciales en orden creciente de cardinalidad, desde la cota hasta
una posición antes del tamaño del mejor plan factible. Para cada conjunto se
exploran emparejamientos del día, incluidas las alternativas que omiten una
transmisión de un alumno concreto. Se usan máscaras de bits para representar
los usuarios informados y los receptores. Dos emparejamientos que informan al
mismo conjunto de receptores producen el mismo estado para los días siguientes.

La memoización guarda estados inviables con el mismo conjunto informado y los
mismos días restantes. Se poda si ni duplicando la cobertura se llegaría a
todos, o si ni usando a todos los transmisores pendientes del día se cubrirían
los receptores mínimos necesarios para que la siguiente ronda supere esa cota.
Las podas son condiciones necesarias y cualquier calendario factible sin días
vacíos está representado por las alternativas exploradas.

La primera solución encontrada tiene cardinalidad mínima. Si se descartan
todas las cardinalidades menores que la del plan ya disponible, ese plan queda
certificado. El presupuesto de **50,000 llamadas de búsqueda o ramas de
emparejamiento** se comparte por consulta, en orden de ID mínimo de componente.
Si se agota, se conserva el calendario factible y la cota solo sube por
cardinalidades ya descartadas por completo. La salida certifica el óptimo
cuando la cota inferior demostrada coincide con la cantidad inicial. En los
demás casos devuelve un intervalo cerrado.

### Contrato, validación y complejidad

`difusion_informacion(g, k=None)` devuelve `ResultadoDifusion` con los IDs
ordenados, su cantidad, las cotas, el método y el indicador de optimalidad.
Con plazo, el calendario comienza en el día 1 y la cobertura incluye el día 0.
Una vez completada la difusión, la cobertura se mantiene hasta el plazo sin
agregar registros diarios. En la modalidad A el calendario es `None` y la
cobertura es vacía. Los argumentos opcionales `limite_exacto` y
`presupuesto_exacto` permiten reducir la búsqueda durante las pruebas.

`validar_calendario` simula cada día de forma independiente del planificador.
Comprueba IDs, adyacencias, unicidad, transmisores ya informados, plazo,
cobertura acumulada y cobertura final. Con `T` transmisiones y `D` días
registrados, cuesta `O(V + T + D)` en tiempo esperado y `O(V)` en espacio.

Con `V` usuarios, `E` amistades y `C` componentes, el modo sin plazo cuesta
`O(V + E + C log C)` en tiempo esperado y `O(V)` en espacio. Con plazo,
ordenar las prioridades cuesta `O(V log V + Σ d(u) log d(u))`. El recorrido
hacia adelante cuesta `O(V + E)` después de ordenar porque cada puntero de
vecinos avanza de forma monótona y cada transmisor activo transmite o se
retira. El recorrido hacia atrás examina hasta `O(n + e)` por ronda en una
componente de `n` usuarios y `e` amistades y ejecuta a lo sumo
`min(k, n - 1)` rondas. Ambos usan `O(V + E)` de espacio incluyendo las
adyacencias ordenadas. Combinar y ordenar las transmisiones añade a lo sumo
`O(V log V)`, porque cada receptor aparece una sola vez.

Sin presupuesto, la búsqueda exacta tiene crecimiento exponencial o superior
por los conjuntos y emparejamientos que enumera. Con presupuesto `B` y tamaño
límite `L`, el trabajo exacto está acotado por `O(BL)`, además de preparar
las componentes. El espacio extra es `O(B + L²)` por los estados explorados
y las pilas de emparejamientos anidadas.

BFS o una cobertura de vecinos a distancia `k` permiten modelar distancia,
pero por sí solos no imponen el máximo de un envío diario por persona.
Enumerar todos los calendarios sí respeta ese límite y se usa como referencia
en grafos diminutos. Los dos métodos voraces respetan la capacidad diaria,
aunque una mala elección temprana puede aumentar el número de alumnos
iniciales. La cota de duplicación puede quedar muy lejos del óptimo por la
topología, como en una estrella donde solo el centro puede informar a nuevas
hojas. Alcanzar cobertura total demuestra factibilidad y deja abierta la
optimalidad si sigue existiendo una brecha.

Para ejecutar un ejemplo, abre el dataset pequeño con
`python main.py datos_oficiales/pequeno`, selecciona `12` y elige `A`.
En otra consulta elige `B` y escribe `3` como plazo. En B verás la cobertura
por día y el número de transmisiones. Responde `s` si quieres ver los
detalles completos.

## Validación preliminar durante la implementación

La suite al finalizar la implementación contenía 115 pruebas, incluidas las
99 anteriores y 16 nuevas para difusión estratégica. Se conservan las 9 pruebas
de la cadena más sólida,
que cubren caminos largos que superan a uno corto,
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

Las pruebas del Trie y su integración cubren prefijos de tres letras y de otras
longitudes, coincidencias múltiples, nombres completos e idénticos, diferencias
de caso, acentos, nombres compuestos, prefijos inexistentes y vacíos, Trie vacío,
IDs no consecutivos, orden de inserción, un nombre que también es prefijo de
otro, conservación de los nombres originales y reutilización de la misma
instancia del índice. Todas las consultas de prueba coinciden con una referencia
lineal independiente basada en `casefold().startswith()`.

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

Construcción del Trie y consultas sobre los datasets oficiales:

| Dataset | Construcción del índice |
|---|---:|
| pequeño, 30 usuarios | 0.950 ms |
| grande, 3000 usuarios | 127.884 ms |

| Dataset | Prefijo | Coincidencias | Primeros IDs | Consulta promedio |
|---|---|---:|---|---:|
| pequeño | `pau` | 3 | `[3, 23, 24]` | 0.042870 ms |
| pequeño | `REN` | 2 | `[4, 5]` | 0.028084 ms |
| pequeño | `Ósc` | 2 | `[11, 22]` | 0.020313 ms |
| pequeño | `osc` | 0 | `[]` | 0.000680 ms |
| pequeño | nombre completo `Javier Peña Moreno` | 1 | `[1]` | 0.004081 ms |
| pequeño | vacío | 30 | `[1, 2, 3, 4, 5, ...]` | 0.242403 ms |
| grande | `mar` | 155 | `[7, 38, 45, 57, 82, ...]` | 1.275357 ms |
| grande | `PaU` | 102 | `[49, 97, 147, 183, 186, ...]` | 0.681555 ms |
| grande | `Ósc` | 41 | `[22, 37, 63, 74, 112, ...]` | 0.210712 ms |
| grande | `osc` | 0 | `[]` | 0.000646 ms |
| grande | vacío | 3000 | `[1, 2, 3, 4, 5, ...]` | 29.197847 ms |

Las consultas se repitieron 500 veces para reportar un promedio separado del
tiempo de construcción. Todas coincidieron con la referencia lineal y
reutilizaron la misma instancia de `Graph.indice_nombres`.

Las pruebas nuevas cubren estructura vacía, distintos órdenes de inserción,
búsquedas exitosas y fallidas, duplicados, eliminación del primero, último e
intermedios, eliminación inexistente, consistencia de niveles, actualización de
llaves y semillas reproducibles. Una prueba ejecuta 500 operaciones aleatorias
reproducibles y contrasta continuamente contra un conjunto ordenado de
referencia. Las pruebas del ranking cubren grados distintos, empates, aislados,
IDs no consecutivos, peso cero, todos los valores límite de `k`, grafo vacío,
reutilización del índice e independencia del orden. El resultado coincide con
una referencia que recalcula y ordena todos los grados solo durante las pruebas.

Construcción de la Skip List sobre los datasets oficiales:

| Dataset | Usuarios | Construcción | Nivel máximo alcanzado |
|---|---:|---:|---:|
| pequeño | 30 | 0.125 ms | 5 |
| grande | 3000 | 14.664 ms | 10 |

Consultas promedio del ranking oficial:

| Dataset | k | Devueltos | Primeros resultados | Tiempo promedio |
|---|---:|---:|---|---:|
| pequeño | 0 | 0 | `[]` | 0.000584 ms |
| pequeño | 5 | 5 | `(27,10), (23,9), (17,8), (1,7), (10,7)` | 0.001766 ms |
| pequeño | 10 | 10 | `(27,10), (23,9), (17,8), (1,7), (10,7), ...` | 0.003424 ms |
| pequeño | 80 | 30 | `(27,10), (23,9), (17,8), (1,7), (10,7), ...` | 0.007148 ms |
| grande | 0 | 0 | `[]` | 0.000560 ms |
| grande | 5 | 5 | `(2666,240), (1720,231), (2279,222), (635,220), (2827,220)` | 0.002011 ms |
| grande | 10 | 10 | `(2666,240), (1720,231), (2279,222), (635,220), (2827,220), ...` | 0.002773 ms |
| grande | 100 | 100 | mismos primeros elementos | 0.021265 ms |
| grande | 3050 | 3000 | todos los usuarios | 0.838935 ms |

Las consultas con `k <= 10` se repitieron 1000 veces y las mayores 300 veces.
Todas coincidieron con la referencia ordenada y reutilizaron la misma instancia
de `Graph.indice_ranking`. El tiempo de construcción se midió por separado.

Las pruebas de las opciones 8 y 9 cubren altas válidas y de peso cero,
duplicados, autoamistades, peso negativo, usuarios inexistentes, bajas válidas e
inexistentes, pérdida de la última amistad, empates, IDs no consecutivos,
simetría, contador de aristas, operaciones inválidas sin cambios, reutilización
de índices y actualización exclusiva de los usuarios afectados. Una falla
simulada durante la inserción en la Skip List confirma la recuperación del grafo
y del ranking. Otra prueba ejecuta 400 modificaciones aleatorias reproducibles y
contrasta el ranking después de cada una con los grados reales ordenados.

También se comprobó después de modificar amistades que BFS, Dijkstra, Prim,
sugerencias, búsqueda por prefijo y ranking reflejen el estado nuevo.

Experimentos reversibles en memoria sobre los datasets oficiales, usando una
amistad de peso cero y 1000 ciclos de agregar/eliminar:

| Dataset | Usuarios | Par | Agregar promedio | Eliminar promedio |
|---|---:|---|---:|---:|
| pequeño | 30 | `23-17` | 0.024018 ms | 0.023474 ms |
| grande | 3000 | `2666-2279` | 0.034068 ms | 0.033243 ms |

En el dataset pequeño, el top pasó de:

```text
[(27, 10), (23, 9), (17, 8), (1, 7), (10, 7)]
```

a:

```text
[(23, 10), (27, 10), (17, 9), (1, 7), (10, 7)]
```

En el grande, los usuarios `2666` y `2279` pasaron respectivamente de grados
`240` y `222` a `241` y `223`. Tras cada eliminación se recuperaron el ranking,
el número de aristas y la ausencia de la amistad original. Las instancias del
ranking y del Trie conservaron su identidad.

Los cuatro CSV oficiales mantuvieron exactamente sus hashes SHA-256 originales:

```text
pequeño/usuarios.csv  24F50D1621300FAC5855C1CC8A1F3963B24DBC7689A447AED14B73D84FAC73F9
pequeño/amistades.csv A5FD8D49025E936B4B666ACDDAC35751B8C1249DCE1DB6071617A6396CE5EBCC
grande/usuarios.csv   C9E14DCA06992BE1EE65EE07EF1BEF81F6AD371AAACE6DE2EF928753DA683FA6
grande/amistades.csv  483CA930732026DB2EF3770F538DB9BA8C68AFC4BF0C31A5692AFF0356ADAA7C
```

### Validación de amistades críticas

Las 13 pruebas nuevas incluyen una cadena de 3,201 usuarios, cambios de
amistades en memoria, la opción 11 del menú y 100 grafos aleatorios
reproducibles comparados con la referencia por conectividad. La opción 11
también se ejecutó desde el menú con ambos datasets oficiales.

| Dataset | Usuarios | Amistades | Componentes | Puentes por componente (ID → cantidad) | Total de puentes | Mediana |
|---|---:|---:|---:|---|---:|---:|
| pequeño | 30 | 71 | 3 | 1 → 4, 11 → 0, 13 → 2 | 6 | 0.2902 ms |
| grande | 3,000 | 19,345 | 3 | 1 → 148, 341 → 9, 1064 → 0 | 157 | 117.0365 ms |

| Dataset | Amistad | Interacciones al mes | Tamaños por extremo | Pares desconectados |
|---|---|---:|---|---:|
| pequeño | 26–28 | 39 | 4 y 22 | 88 |
| pequeño | 12–26 | 8 | 3 y 23 | 69 |
| grande | 630–1376 | 18 | 2,837 y 150 | 425,550 |
| grande | 18–1376 | 14 | 149 y 2,838 | 422,862 |
| grande | 18–2575 | 10 | 2,839 y 148 | 420,172 |

Las medianas corresponden a 30 consultas por dataset en Python 3.10.0, sin
carga de datos, inicialización de índices ni impresión. La referencia por
conectividad comprobó todas las aristas de ambos datasets y coincidió en los
puentes, sus pesos, tamaños e impactos. En el grande, el contraste de las
19,345 aristas tomó 6.502 s. El recorrido podía terminar en cuanto alcanzaba el
otro extremo. Los dos grafos conservaron sus adyacencias, pesos, contadores e
índices. Los cuatro CSV conservaron sus hashes SHA-256.

### Validación de difusión estratégica

Las pruebas compararon la búsqueda exacta con una referencia exhaustiva
independiente en los 64 grafos simples de cuatro usuarios y en 25 grafos
reproducibles de seis usuarios, para tres plazos por grafo. También verificaron
la heurística contra los óptimos de referencia, el agotamiento del presupuesto,
los cambios de amistades, el determinismo y el rechazo de calendarios inválidos.
Se ejecutaron ambas modalidades de la opción 12 con los dos datasets.

| Dataset | Usuarios | Amistades | Mínimo sin plazo e IDs | Mediana sin plazo |
|---|---:|---:|---|---:|
| pequeño | 30 | 71 | 3 · `[11, 22, 27]` | 0.071 ms |
| grande | 3,000 | 19,345 | 3 · `[794, 1064, 2666]` | 20.886 ms |

En la tabla temporal, la brecha es la cantidad inicial menos la cota inferior
demostrada. La cobertura se muestra desde el día 0 hasta que se informa a todos.
Los tiempos son medianas de diez consultas en Python 3.10.0, con la carga, la
impresión y el validador fuera de la medición.

| Dataset | k | Iniciales | Cota de duplicación | Cota inferior | Brecha | Método | Óptimo certificado | Cobertura acumulada | Mediana | Validador |
|---|---:|---:|---:|---:|---:|---|---|---|---:|---|
| pequeño | 0 | 30 | 30 | 30 | 0 | directo | sí | 30 | 0.004 ms | válido |
| pequeño | 1 | 17 | 16 | 16 | 1 | heurístico | no | 17, 30 | 0.295 ms | válido |
| pequeño | 3 | 7 | 6 | 6 | 1 | heurístico | no | 7, 11, 18, 30 | 0.647 ms | válido |
| pequeño | 5 | 4 | 3 | 3 | 1 | heurístico | no | 4, 6, 9, 12, 18, 30 | 0.714 ms | válido |
| pequeño | 10 | 3 | 3 | 3 | 0 | heurístico | sí | 3, 5, 8, 12, 20, 27, 28, 29, 30 | 0.645 ms | válido |
| grande | 0 | 3,000 | 3,000 | 3,000 | 0 | directo | sí | 3000 | 0.085 ms | válido |
| grande | 1 | 1,576 | 1,501 | 1,501 | 75 | exacto + heurístico | no | 1576, 3000 | 117.816 ms | válido |
| grande | 3 | 479 | 377 | 377 | 102 | exacto + heurístico | no | 479, 849, 1578, 3000 | 123.049 ms | válido |
| grande | 5 | 202 | 96 | 97 | 105 | exacto + heurístico | no | 202, 295, 484, 855, 1581, 3000 | 133.910 ms | válido |
| grande | 10 | 93 | 5 | 5 | 88 | heurístico | no | 93, 104, 118, 135, 164, 207, 299, 486, 855, 1581, 3000 | 159.694 ms | válido |

La búsqueda exacta se ejecutó únicamente en componentes que respetaban el
límite. En el dataset grande con `k = 5`, demostró que la componente de 12
usuarios requería al menos dos alumnos iniciales y elevó la cota global de 96
a 97. Todos los experimentos terminaron y las consultas preservaron ambos
grafos y sus índices. Los cuatro CSV conservaron sus hashes SHA-256.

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
| `amistades_criticas` | `list[ComponenteCritica]` |
| `difusion_informacion` | `ResultadoDifusion` |
| `validar_calendario` | `bool` |

## Demo visual local

El demo SVG reutiliza las operaciones del proyecto y mantiene las modificaciones solo en memoria:

```bash
py visual_demo.py datos_demo
# o: py visual_demo.py tests/fixtures/sorpresa_sintetico
```

Abre `http://127.0.0.1:8000` (se intenta abrir automáticamente). Se puede usar `--port 8080` y `--no-browser`. El botón Reiniciar vuelve a cargar los CSV.

La vista usa un layout de fuerzas local y determinista por componentes; la rueda hace zoom, el fondo permite desplazar la cámara, los nodos se pueden arrastrar y los botones Ajustar vista y Pantalla completa están pensados para la presentación. Las etiquetas de peso aparecen únicamente en aristas resaltadas o al pasar el cursor.
