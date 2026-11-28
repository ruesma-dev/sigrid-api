<!-- progress/mutacion_F-025.md -->
# F-025 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-025 --workers 1 --con-seleccion` el 2026-11-28 11:17.

## Alcance

Origen del diff: **rama** (`73d75291039d5bface0a73ff1edfc79d9700962a` .. `feature/F-025-albaran-iva-por-linea`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `application/use_cases/albaran_compra_statements.py` | 110 | 17 |
| `application/use_cases/create_albaran_compra_use_case.py` | 69 | 38 |
| `domain/models/albaran_compra_models.py` | 10 | 3 |
| `function_app.py` | 7 | 0 — sin mutantes |
| **Total** | **196** | **58** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 58 |
| Mutantes evaluados | 23 |
| Muertos | 18 |
| Supervivientes | 5 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 10870.8 s |
| SHA de HEAD medido | `96dbddf68fd24883b100b5fd185573a01c617eb2` |
| Línea base (s) — `.` | 1199.2 |
| Media por mutante evaluado (s) | 472.6 |
| Timeout efectivo por mutante (s) | 3600 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 3600 |
| Workers | 1 |
| Un mutante por línea | sí — 58 generados → 23 candidatos, uno por línea |
| Muestreo | no: campaña completa (23 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | degradada — `.`: la suite bajo coverage no salió verde (código 1) |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 335.8 (23 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `application/use_cases/albaran_compra_statements.py:768` [aritmetico]

- Original: `assert set(variables) <= set(DCAPRO_COLUMNAS), sorted(set(variables) - set(DCAPRO_COLUMNAS))`
- Mutado:   `assert set(variables) <= set(DCAPRO_COLUMNAS), sorted(set(variables) + set(DCAPRO_COLUMNAS))`
- Juicio: MEDIDO

#### Análisis (implementer)

> Por qué ningún test lo caza: Hueco real, pequeño: el mensaje del `assert` solo se evalúa cuando la guarda salta, y con el inventario de hoy nunca salta; ningún test le pasaba a `_origenes_dcapro` una columna que no existe. Con el mutante, una errata daría `TypeError` (`set + set`) en vez del `AssertionError` con el nombre que sobra.
> Decisión: **test nuevo** `test_f025_r10_un_origen_de_una_columna_que_no_existe_se_rechaza_con_su_nombre` (`db74ead`). Con el mutante a mano: `1 failed, 1890 passed`; sin él, `1891 passed`. Sobre `-O` (el reviewer): con `-O` la guarda desaparece y el test fallaría, pero ni la suite ni la Function App corren con `-O`, y lo que protege (que cada `ORIGEN_DCAPRO_*` cubra las 71) lo mide además `test_f025_r10_los_origenes_cubren_las_71`.

### 2. `application/use_cases/create_albaran_compra_use_case.py:348` [veracidad]

- Original: `con_iva = sum(1 for linea in request.lineas if linea.iva is not None)`
- Mutado:   `con_iva = sum(1 for linea in request.lineas if linea.iva)`
- Juicio: MEDIDO

#### Análisis (implementer)

> Por qué ningún test lo caza: Mutante equivalente (traza `n_lineas_con_iva`, R20). `LineaAlbaranIn.iva` es `str | None` con `min_length=1`, `strict=True` y el recorte de `_recortar_textos`: tras validar, el único valor falso que puede tener es `None` (medido: `""`, `"   "` y `"	"` → `string_too_short`; los cubre `test_f025_r1_iva_no_valido_da_400_sin_codigo[vacio|blancos]`). Ningún código de producción reasigna ese campo (`validate_assignment` apagado, sin `model_construct` de líneas; la proforma construye `LineaAlbaranIn` sin `iva`, es decir `None`). `x is not None` y `bool(x)` coinciden en todo el dominio alcanzable.
> Decisión: **equivalente demostrado**; aplicado a mano: `1891 passed` (exit 0). Sin test nuevo: no hay entrada que los distinga.

### 3. `application/use_cases/create_albaran_compra_use_case.py:944` [veracidad]

- Original: `if iva is not None:`
- Mutado:   `if iva:`
- Juicio: MEDIDO

#### Análisis (implementer)

> Por qué ningún test lo caza: Mutante equivalente. Aquí `iva` no es el campo de la petición sino lo que devuelve `resolver_iva`: `None` o la tupla `(ivaide, tasa)` de dos elementos, que siempre es verdadera (aunque `ivaide` o la tasa fueran 0).
> Decisión: **equivalente demostrado**; aplicado a mano: `1891 passed` (exit 0).

### 4. `application/use_cases/create_albaran_compra_use_case.py:1398` [veracidad]

- Original: `self._s.leer_ivas, [l.iva for l in lineas if l.iva is not None], cabecera.obra.emp, 1`
- Mutado:   `self._s.leer_ivas, [l.iva for l in lineas if l.iva], cabecera.obra.emp, 1`
- Juicio: MEDIDO

#### Análisis (implementer)

> Por qué ningún test lo caza: Mutante equivalente (la lista de códigos de L18, R2). `LineaAlbaranIn.iva` es `str | None` con `min_length=1`, `strict=True` y el recorte de `_recortar_textos`: tras validar, el único valor falso que puede tener es `None` (medido: `""`, `"   "` y `"	"` → `string_too_short`; los cubre `test_f025_r1_iva_no_valido_da_400_sin_codigo[vacio|blancos]`). Ningún código de producción reasigna ese campo (`validate_assignment` apagado, sin `model_construct` de líneas; la proforma construye `LineaAlbaranIn` sin `iva`, es decir `None`). `x is not None` y `bool(x)` coinciden en todo el dominio alcanzable.
> Decisión: **equivalente demostrado**; aplicado a mano: `1891 passed` (exit 0).

### 5. `application/use_cases/create_albaran_compra_use_case.py:1600` [veracidad]

- Original: `if linea.iva is None:`
- Mutado:   `if not linea.iva:`
- Juicio: MEDIDO

#### Análisis (implementer)

> Por qué ningún test lo caza: Mutante equivalente (`resolver_iva` sin `iva`, R9). `LineaAlbaranIn.iva` es `str | None` con `min_length=1`, `strict=True` y el recorte de `_recortar_textos`: tras validar, el único valor falso que puede tener es `None` (medido: `""`, `"   "` y `"	"` → `string_too_short`; los cubre `test_f025_r1_iva_no_valido_da_400_sin_codigo[vacio|blancos]`). Ningún código de producción reasigna ese campo (`validate_assignment` apagado, sin `model_construct` de líneas; la proforma construye `LineaAlbaranIn` sin `iva`, es decir `None`). `x is not None` y `bool(x)` coinciden en todo el dominio alcanzable. Su único llamador le pasa la línea de la petición (bucle de `_resolver_lineas` sobre `request.lineas`), no la `_Linea` interna, cuyo `iva` es la tasa.
> Decisión: **equivalente demostrado**; aplicado a mano: `1891 passed` (exit 0).

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `application/use_cases/albaran_compra_statements.py:768` | aritmetico | superviviente | 0 |
| `application/use_cases/create_albaran_compra_use_case.py:348` | veracidad | superviviente | 0 |
| `application/use_cases/create_albaran_compra_use_case.py:944` | veracidad | superviviente | 0 |
| `application/use_cases/create_albaran_compra_use_case.py:1398` | veracidad | superviviente | 0 |
| `application/use_cases/create_albaran_compra_use_case.py:1600` | veracidad | superviviente | 0 |

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `function_app.py` — 7 líneas en alcance, 0 mutantes

#### Declaración (implementer)

> Por qué no hay nada que mutar, o qué test lo cubre: las 7 líneas son texto del docstring de `sigrid_albaran`
> (`git diff 73d7529 -- function_app.py`: un solo hunk, siete líneas `+` dentro del docstring, ninguna sentencia). No hay
> operador que aplicar; el comportamiento que describen lo cubren los tests de modelo, sentencias y caso de uso de F-025.


## Medido a mano por el implementer (2026-11-28)

Cada mutante, aplicado sobre el fichero de producción, con los tests acotados (`test_f007_*`,
`test_f008_naturaleza_albaran`, `test_f009_*`, `test_f015_*`, `test_f016_*`, `test_f018_*`, `test_f025_*`, 1891 tests) y
restaurado después (`git status` limpio salvo los informes). Script en el scratchpad, sin tocar otro árbol.

| Mutante | Resultado a mano |
|---|---|
| 1 · `statements.py:768`, mensaje del `assert` | `FAILED …::test_f025_r10_un_origen_de_una_columna_que_no_existe_se_rechaza_con_su_nombre` · `1 failed, 1890 passed` |
| 2 · `use_case.py:348` | `1891 passed` (equivalente) |
| 3 · `use_case.py:944` | `1891 passed` (equivalente) |
| 4 · `use_case.py:1398` | `1891 passed` (equivalente) |
| 5 · `use_case.py:1600` | `1891 passed` (equivalente) |

**Fuera de la muestra (uno por línea), medidos porque los pide la revisión principal:**

| Mutante extra | Resultado a mano | Juicio |
|---|---|---|
| `statements.py:759`, `med` `None` → `0` | `47 failed, 1844 passed` (p. ej. `test_f025_r11_vinculada_natide_cueide_anexo_del_ctrpro_y_med_vacio`) | muerto |
| `statements.py:759`, sin `_DCAPRO_TEXTO` (todo a 0) | `44 failed, 1847 passed` (p. ej. `test_f025_r10_base_dcapro_es_el_vacio_del_alta_a_mano[4]`) | muerto |
| `use_case.py:1788`, `avisos.extend(propios)` → `avisos[:0] = propios` | `1891 passed` | equivalente: al llegar ahí, `linea.avisos` está vacío en toda línea con `ctrpro` (la vinculada ya no lee plantilla, R12, y la `del_contrato` de la proforma va con `ctrpro=None`, l. 1569-1570, y se salta), así que añadir al final o al principio da la misma lista |

Los demás puntos de «Para la pasada de evidencias», en la campaña: el filtro `del_contrato or not (vinculada or
iva_pedido)` (18, muerto), `sin_tasa` (19, muerto), `_entero(filas[0][2])` de la baja (16, muerto), los `or 0` de
`natide`/`cueide`/`anexo` (5-7, muertos). **RM7** (orden «L18 e `iva_no_valido` antes de la transacción»): lo protegen
`test_f025_r2_l18_fuera_de_la_transaccion` y `test_f025_r3_con_commit_no_llega_a_la_transaccion`; la campaña no generó un
mutante de orden sobre esas líneas; decide el reviewer de evidencias.

**Selección degradada:** el mapa línea → tests (suite entera bajo coverage) no salió verde (código 1) y la campaña juzgó
los 23 con la suite ENTERA, sin poda (ningún PODADO). La línea base sin coverage, en verde (1199,2 s). El informe no dice
qué test cayó bajo coverage; por los antecedentes del 2026-11-27, probablemente un `test_f059_*` de tiempos del arnés.
