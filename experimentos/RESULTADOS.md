# Evaluación experimental definitiva de SocialTAM

Evaluación de los algoritmos publicados en `da01eef`. El dataset oficial
pequeño tiene 30 usuarios y 71 amistades. El grande tiene 3 000 usuarios y
19 345 amistades. Ambos tienen tres componentes.

**Método.** CPython 3.10.0, Windows 10 (19045), Intel64 familia 6/modelo 142,
8 CPU lógicas. La consulta de RAM por CIM recibió acceso denegado. Se usó
`perf_counter_ns()`, con resolución declarada de 100 ns, 3 calentamientos y
11, 21 o 101 repeticiones por caso. La referencia de puentes del grande usó
1 calentamiento y 3 repeticiones completas por su costo. Los intervalos de
consulta excluyen carga, construcción inicial, impresión, verificaciones y
restauración. La carga y cada índice tienen su propia medición. Se fijó la
semilla 2026 al construir cada Skip List durante el experimento.
[El JSON conserva las muestras en ns](mediciones.json), la media, la mediana,
la MAD (desviación absoluta mediana sin escalar), los parámetros y los resultados
de 47 casos por dataset.

## Tabla compacta para el reporte

Dataset **grande**, tiempos en **ms**. Cada celda indica la mediana de los casos
en el orden descrito, con valores redondeados. La dispersión se ilustra con la
MAD del caso indicado entre paréntesis.

| Operación | Casos o resultado | Mediana (ms) | MAD (ms) |
|---|---|---:|---:|
| Carga CSV | 3 000 usuarios y 19 345 amistades | 172.938 | 26.853 |
| Construcción | Trie / Skip List | 84.373 / 90.131 | 13.277 / 5.686 |
| 1. Separación | Cercana (1 salto) / lejana (88) / desconectada | 0.143 / 20.015 / 15.634 | 4.273 (lejana) |
| 2. Alcance | Grado 240, `k=1/2/5` → 240/622/2 591 IDs | 0.367 / 3.028 / 14.201 | 1.711 (`k=5`) |
| 3. Solidez | Cercana / lejana / desconectada | 3.359 / 66.999 / 46.248 | 5.752 (lejana) |
| 4. Red troncal | 2 997 aristas, peso 172 175 | 110.171 | 10.280 |
| 5. Sugerencias | Grados 1/12/240 → 2/249/382 candidatos | 0.0074 / 1.047 / 2.800 | 0.286 (alto) |
| 6. Prefijo | 32 / 155 / 0 / 3 000 coincidencias | 0.282 / 1.284 / 0.0014 / 28.715 | 1.877 (vacío) |
| 7. Ranking | 5 / 100 / 3 000 puestos | 0.0043 / 0.0375 / 3.524 | 0.966 (todos) |
| 8. Alta | `2666–2279` con peso 0 | 0.0986 | 0.0091 |
| 9. Baja | Misma arista | 0.0508 | 0.0024 |
| 11. Amistades críticas | 3 componentes, 157 puentes | 71.481 | 6.141 |
| 12. Difusión | Sin plazo / `k=1/3/5/10` | 20.409 / 98.076 / 116.690 / 116.754 / 104.834 | 4.396 (`k=10`) |

## Comparaciones medidas

| Caso en el grande | SocialTAM (mediana ms) | Alternativa (mediana ms) |
|---|---:|---:|
| Prefijo `ele`, 32 resultados | Trie 0.282 | Escaneo lineal 2.708 |
| Prefijo `mar`, 155 resultados | Trie 1.284 | Escaneo lineal 2.798 |
| Prefijo ausente | Trie 0.0014 | Escaneo lineal 2.871 |
| Prefijo vacío | Trie 28.715 | Escaneo lineal 2.590 |
| Ranking de 5 / 100 / 3 000 | 0.0043 / 0.0375 / 3.524 | Recalcular grados y ordenar 4.169 / 4.367 / 7.629 |
| Alta / baja | Actualización 0.0986 / 0.0508 | Mutación y reconstrucción de Skip List 78.179 / 55.645 |
| Puentes | DFS 71.481 | BFS por cada una de 19 345 aristas 3 568.054 |

El escaneo de prefijos aplica `casefold().startswith()` y devuelve los IDs
ordenados. La alternativa de puentes omite una arista por vez y termina
cuando encuentra otra ruta. Coincidieron los IDs de los puentes en ambos
datasets, aunque el DFS produce además las componentes y el impacto. El puente
de mayor impacto en el grande fue **630–1376** (425 550 pares), y en el pequeño,
**26–28** (88 pares).

## Lectura frente a la complejidad

Parámetros de recorrido como `v` y `e` representan usuarios y amistades de
la región examinada. `V,E` corresponden al grafo completo. Los accesos a
diccionarios y conjuntos se analizan en tiempo esperado.

| Operación | Implementación real y alternativa (tiempo; espacio auxiliar) | Lectura experimental |
|---|---|---|
| 1. Separación | BFS `O(v+e); O(v)`. Floyd–Warshall para todas las parejas `O(V³); O(V²)`, después `O(1)` por consulta. | BFS termina al descubrir el destino. Un destino lejano puede exigir tanto recorrido como uno desconectado. |
| 2. Alcance | BFS hasta `k` y orden de `r` IDs, `O(v+e+r log(r+1)); O(v)`. BFS sin límite y filtrado `O(V+E+r log(r+1)); O(V)`. | Con `k=5`, el origen de grado 1 devolvió 13 IDs en 0.032 ms y el de grado 240 devolvió 2 591 en 14.201 ms. |
| 3. Solidez | Dijkstra con heap perezoso `O(v+e log(e+1)+Σ d log(d+1)); O(v+e)`. La suma corresponde a las adyacencias ordenadas al expandir. Selección lineal de mínimo `O(V²+E); O(V)`. | Se detiene al confirmar el destino. La pareja lejana dio 91 aristas y solidez 0.08451, frente a 88 saltos mínimos en BFS. |
| 4. Red troncal | Prim con heap `O(V log(V+1)+E log(E+1)); O(V+E)`. Kruskal con ordenamiento y conjuntos disjuntos `O(V+E log(E+1)); O(V+E)`. | El bosque examina el grafo completo y procesa las candidatas del heap. |
| 5. Sugerencias | Con `S` igual a la suma de grados de los vecinos y `r` candidatos, `O(d+S+r log(r+1)); O(d+r)`. Escaneo global con conteo y orden `O(V+E+r log(r+1)); O(d+r)`. | Influyen los grados de los amigos y el número de candidatos, además del grado propio. |
| 6. Prefijo | Con `P` caracteres de prefijo, `R` nodos visitados y `K` resultados, `O(P+R+K log(K+1)); O(P+R+K)`. Lineal `O(P+V+T+K log(K+1)); O(P+L+K)`, con `T` caracteres totales de nombres y longitud máxima `L`. | Ausencias terminan pronto. El prefijo vacío recorre el Trie completo y el escaneo lineal fue más rápido. Construir el índice cuesta `O(T+V)` en tiempo esperado y espacio. |
| 7. Ranking | Skip List `O(min(k,V)+1); O(min(k,V))` por consulta. Recalcular y ordenar `O(V log(V+1)); O(V)`. | La consulta indexada recorre el nivel inferior y crece con la cantidad entregada. |
| 8 y 9. Amistades | Dos claves por operación, `O(log V)` esperado en el rango de diseño y `O(V)` en el peor caso. Espacio `O(H)` con tope fijo `H=16`. Reconstruir `O(V log V)` esperado en ese rango, peor `O(V²)`, espacio esperado `O(V)`. | El alta y la baja preservaron la instancia del índice dinámico y el Trie. El tope de niveles limita la garantía esperada al crecer mucho `V`. Un recorrido al final puede cruzar en promedio del orden de `V/2^H` nodos del nivel superior. |
| 11. Puentes | DFS `O(V+E)` más `O(C log C+Σ Bᵢ log Bᵢ)` por ordenar `C` componentes y sus puentes, espacio `O(V)`. BFS por arista `O(E(V+E)); O(V+E)` incluyendo adyacencias temporales. | La terminación anticipada ayuda a la referencia. Aun así la referencia completa tardó unos 50 veces más en el grande. |
| 12. Difusión | Sin plazo `O(V+E+C log C); O(V)`. Con plazo, los ordenamientos cuestan `O(V log V+Σ d log(d+1))`. Por componente, el avance cuesta `O(n+e)` y el retroceso hasta `O(min(k,n−1)(n+e))`. Espacio base `O(V+E)`. La búsqueda añade `O(BL)` y `O(B+L²)` con presupuesto `B` y `L=12`. Una enumeración sin presupuesto puede probar `2^n` conjuntos y hasta `A^k` hojas de calendario por conjunto, con `A ≤ (n+1)^n` y espacio `O(kn+n)` para un DFS de calendarios. | La cota y el mejor plan cambian con `k`. Los tiempos no son necesariamente monótonos y los planes heurísticos solo certifican el óptimo si alcanzan una cota probada. |

Los calendarios temporales de **cada calentamiento y cada repetición** pasaron
el validador independiente. Sin plazo bastaron tres iniciales en ambos
datasets. Con `k=1/3/5/10`, el grande usó 1 576/479/202/93 frente a las cotas
1 501/377/97/5. Las cuatro soluciones son factibles. El pequeño con `k=10`
alcanzó la cota de 3 y certificó el mínimo. El JSON detalla todas las coberturas.

**Integración y límites.** Pasaron las 115 pruebas previas y 2 pruebas nuevas
con un dataset sintético de 18 usuarios, 15 amistades y cuatro componentes.
Se comprobó la carga por argumento, el menú 1–12, ambas modalidades de difusión
y el retorno al estado original después de un alta y una baja. Los cuatro CSV
oficiales conservaron su SHA-256. Los tiempos corresponden a una máquina, una
sesión, caché de archivos caliente y consultas seleccionadas. Dos tamaños no
demuestran una complejidad asintótica. Las latencias próximas a la resolución
del reloj son sensibles a la sobrecarga de medir. La referencia larga tiene solo
tres muestras y algunos casos muestran variación, como la cadena lejana, con
66.999 ms de mediana y 81.324 ms de media en el grande.

## Reproducción

Ejecutar desde la raíz con los CSV oficiales en `datos_oficiales/pequeno` y
`datos_oficiales/grande`. `--datos` permite cambiar el directorio padre.
El comando escribe una nueva copia para conservar el JSON de la entrega.

```powershell
python -B -m experimentos.evaluar --salida experimentos/repeticion.json
python -B -m unittest discover -s tests -v
python -B main.py tests/fixtures/sorpresa_sintetico
```

`--muestrear-puentes` limita la referencia ingenua a hasta 200 aristas
deterministas en el dataset grande. El JSON declara el alcance medido. Los
tiempos de una muestra solo describen esa muestra.
