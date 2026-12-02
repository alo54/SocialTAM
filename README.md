# SocialTAM — plantilla del proyecto final

Python 3.10+; sin dependencias externas.

## Ejecución

Desde la raíz del proyecto:

```bash
python main.py datos_demo
python main.py /ruta/a/pequeno
python main.py /ruta/a/grande
python main.py /ruta/a/sorpresa
```

En Windows, usar `python main.py "C:\ruta\a\pequeno"` (o `py` en lugar de `python`). La carpeta debe contener `usuarios.csv` y `amistades.csv`, con los encabezados del enunciado. `datos_demo` es un ejemplo sintético propio, NO el conjunto oficial ni el fixture de pruebas.

Pruebas de la infraestructura de carga y del grafo:

```bash
python -m unittest discover -s tests -v
```

Las pruebas de carga usan fixtures estables bajo `tests/fixtures/`; no dependen de `datos_demo`.

## Qué está implementado

- Lectura de CSV UTF-8 (también con BOM), perfiles y amistades no dirigidas.
- Menú de las nueve operaciones obligatorias y una consulta adicional de depuración.
- Medición de tiempo por operación (excluye lectura de parámetros e impresión).
- Base de Node, Edge y Graph: altas/bajas internas de aristas, vecinos, grado y recorrido de aristas sin duplicados.
- Manejo de IDs no consecutivos, amistades con cero interacciones y usuarios aislados.

## Qué falta implementar

Cada función obligatoria tiene su propio módulo en `operaciones/`, con firma, tipo de retorno y comentarios. Los cuerpos pendientes lanzan `NotImplementedError`; el menú avisa y sigue funcionando. Las inicializaciones de índices son puntos de extensión sin implementación. Al implementar la búsqueda y el ranking, completar también `inicializar_indice_nombres` e `inicializar_ranking`, llamadas una sola vez después de cargar los archivos.

Las modificaciones públicas de amistades deberán mantener el grafo y el ranking sincronizados. Los métodos internos de Graph solo modifican el grafo; se usan para la carga inicial y podrán reutilizarse desde las operaciones públicas.

## Contratos de funciones

| Módulo / función | Retorno |
|---|---|
| grados_separacion | int o None si no hay camino |
| usuarios_a_k_saltos | list[int] |
| cadena_mas_solida | (solidez, list[int]) o None |
| red_troncal | (list[Edge], peso_total) |
| sugerencias_amistad | list[tuple[int, int]] |
| busqueda_prefijo | list[int] |
| ranking | list[tuple[int, int]] |
| agregar_amistad | None (modifica g) |
| eliminar_amistad | None (modifica g) |

## Decisiones provisionales / pendientes

- La base usa diccionarios por ID y listas de adyacencia implementadas como diccionarios de vecinos. Es una representación provisional, reemplazable. Los diccionarios de Python no cuentan aquí como implementación propia de las dos estructuras exigidas; el equipo debe elegir, implementar y justificar las estructuras adicionales.
- La medida de solidez, la estructura del ranking y el índice de prefijos quedan abiertos. No se han implementado algoritmos de grafos ni estructuras de curso adicionales.
- La plantilla rechaza amistades repetidas, autoamistades y pesos negativos (política provisional). Para las listas sin orden exigido, escoger un criterio determinista si se desea; respetar los desempates por ID del ranking y sugerencias.
- Se propone devolver todos los usuarios disponibles cuando k supera el tamaño del ranking y rechazar k negativo. Las actualizaciones son en memoria, sin modificar los CSV originales.
- Añadir pruebas de los algoritmos conforme se implementen y medir repetidamente sobre el conjunto grande para el reporte. La consulta de depuración no se presenta como funcionalidad extra de evaluación.
