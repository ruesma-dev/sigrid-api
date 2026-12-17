<!-- progress/mutacion_F-013.md -->
# F-013 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-013 --workers 1 --con-seleccion` el 2026-12-17 03:39.

## Alcance

Origen del diff: **rama** (`7046ba23fc3bd6ed72dee403d00960241d54217b` .. `feature/F-013-sql-read-timeout`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `config/settings.py` | 6 | 3 |
| `domain/models/sql_models.py` | 16 | 0 — sin mutantes |
| `domain/ports/sql_repository.py` | 6 | 0 — sin mutantes |
| `function_app.py` | 17 | 1 |
| `infrastructure/repositories/sql_server_repository.py` | 31 | 10 |
| **Total** | **76** | **14** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 14 |
| Mutantes evaluados | 6 |
| Muertos | 6 |
| Supervivientes | 0 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 8802.8 s |
| SHA de HEAD medido | `9d49d6b12cf98b6d68c170aaacd81c4b66121b01` |
| Línea base (s) — `.` | 1904.9 |
| Media por mutante evaluado (s) | 1467.1 |
| Timeout efectivo por mutante (s) | 3600 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 3600 |
| Workers | 1 |
| Un mutante por línea | sí — 14 generados → 6 candidatos, uno por línea |
| Muestreo | no: campaña completa (6 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | degradada — `.`: la suite bajo coverage no salió verde (código 1) |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 256.3 (6 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Ninguno: cada mutación aplicada la cazó al menos un test.

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `domain/models/sql_models.py` — 16 líneas en alcance, 0 mutantes

#### Declaración del implementer

> Por qué no hay nada que mutar, o qué test lo cubre: la clase `QueryTimeoutError` son una declaración de clase, un docstring, la asignación `self.timeout_seconds = int(timeout_seconds)` y una cadena f del mensaje: no hay operador, comparación, constante numérica ni booleano que el generador sepa mutar. Lo cubren los tests de la fase RED de T3: `test_f013_r11_no_es_un_value_error_y_guarda_el_tope` (herencia de `Exception` y no de `ValueError`, y `timeout_seconds` entero) y `test_f013_r13_el_mensaje_explica_que_paso_y_que_hacer` (el texto del mensaje), más el cuerpo exacto del 504 en `test_f013_r12_el_tope_agotado_responde_504_sin_filas`.

### `domain/ports/sql_repository.py` — 6 líneas en alcance, 0 mutantes

#### Declaración del implementer

> Por qué no hay nada que mutar, o qué test lo cubre: las 6 líneas son el docstring de `execute_read_query` en el puerto abstracto; no hay código ejecutable cambiado, así que no hay nada que mutar ni que probar.

