Revisión incremental desde 761aa04 (ciclo 1, pasada 2) · encargo CÓDIGO · HEAD `a993bf0` (código idéntico en `989172d`)

# F-026 · Re-revisión del código del ciclo 1 contra la spec v6.1

**Veredicto parcial: APPROVED** (solo este encargo; el de la feature lo da el líder al juntar los encargos del ciclo 1).

**Nivel de rigor:** `critico` (`features.json`). Alcance del líder: `git diff 761aa04..HEAD -- '*.py'` (9 ficheros, +299/−50),
H1, H2 y O1-O4 de `review_F-026_dominio.md` y H1-H2 de `review_F-026_escritura.md`. **Sin** `init.sh` ni suite completa (lo
prohíbe el encargo; el implementer: 7171 passed). `tests/test_f026_*.py`: **644 passed, 3 skipped** (los 3, de
`test_f026_textos.py`, del taller del arnés). Cero llamadas a la API o a BBDD; todo corre sobre una **copia** de HEAD.

## 1. Hallazgos del ciclo 0: estado

| Hallazgo | Estado | Dónde | Evidencia |
|---|---|---|---|
| Dominio H1 (E: `mover` + algo antes no idempotente) | **Resuelto** (D13 (b)) | `planificacion_statements.py:583-589` | E, E hacia atrás y `mover 202606` + paquete `[P] → 202605`: `mes_antes_del_inicio` en los 3 envíos, ERP intacto y sin `log` (§2) |
| Dominio H2 (G: paquete con editada no idempotente) | **Resuelto** (D16 (b)) | `:599-607`; `update_planificacion_use_case.py:135` | G v6.1 (→ 202612), G v6 (→ 202610, ahora d = 0), G' (X en 202611) y `[P, W] → 202607`: `actualizado` y luego `sin_cambios` ×2 |
| Dominio O1 (`periodos_anteriores`) | Resuelto en la spec v6.1 (design §6); test nuevo | `test_f026_use_case.py` `…o1_periodos_anteriores…` | cabecera 9 → 14, aviso 11 → 14 |
| Dominio O2 (dos `filas_desplazadas`) | Resuelto en la spec; test | `…e_la_segunda_peticion_del_par_amplia` | respuesta 4, aviso 5 |
| Dominio O3 (capítulos en `partidas_no_enviadas`) | **Resuelto en código** | `update_planificacion_use_case.py:164-166` | solo `tip` 1; `tip` se lee con `int()` (`:569`) |
| Dominio O4 (vaciar no avisa) | Resuelto en la spec; ya cubierto | `test_f026_r15_vaciar_deja_n_ceros` | `avisos == []` |
| Escritura H1 (`res`/`err` no se releían) | **Resuelto** | `planificacion_statements.py:90-93`, `update_…:498` | `EP7_LOG` con las 14 columnas en el orden de `LOG_COLUMNAS` y `err` (`text`) con `CAST` |
| Escritura H2 (`_normalizado` truncaba) | **Resuelto** | `update_planificacion_use_case.py:523-533` | un no entero queda tal cual y no se iguala a su entero |

## 2. Idempotencia (R21), reproducida

**a) Las reproducciones del ciclo 0, adaptadas** (`repro_ciclo0_adaptadas.py`, tres envíos con `commit: true` por la transacción
completa contra el `Mundo`): las 3 de H1 dan `mes_antes_del_inicio` las tres veces, sin `log` y con el ERP intacto. Las 4 de H2
dan `actualizado` y después `sin_cambios` ×2, con una sola fila de `log`. Lo que queda escrito coincide con design §7: G →
`plafec` 20260401, N 10, X `0|1|0|0|0|0|0|0|0|0`, Y `0|0|0|0|0|0|0|0|0.5|1`.

**b) Búsqueda de combinaciones que sigan sin ser idempotentes** (`fuzz_idempotencia.py`). Genera peticiones aleatorias:
`mover` o `ampliar` de −4 a +6 meses, `fin`, 0-2 paquetes (capítulo 11 o 12, o 1-3 partidas) con `nuevo_inicio` de −5 a N+4,
y 0-2 editadas con 0-3 meses (valores 0, negativos, 33,333333, `importe` en el 20 %). Las aplica sobre mundos aleatorios:
`plafec` en 4 meses distintos (el 15 % con día 15), N de 2 a 14 y cadenas `NULL`, vacías, todo ceros, cortas o más largas que
N. Cada petición se confirma dos veces. Criterio: la segunda da `sin_cambios` (o el mismo error) y deja el ERP y el `log`
idénticos.

| Código | Casos | 1.er envío `actualizado` | `mes_antes_del_inicio` | NO idempotentes | Excepciones no de dominio |
|---|---|---|---|---|---|
| HEAD (semillas 1-5) | 6.300 | 4.436 | 574 | **0** | 0 |
| Control: 761aa04 con su doble (semilla 1) | 300 | 241 | — | **44** | — |

El control prueba que la búsqueda discrimina (44 de 300 en el ciclo 0; 0 de 6.300 en HEAD). Por lectura: con `mover`, nada
cae antes del nuevo `plafec` y el paso 3 no amplía; en el reintento, `movida` = 0 y S = `nuevo_inicio` (d = 0), porque S ya
no depende de las editadas.

## 3. Decisión del implementer: «mes editado» = mes con `valor` ≠ 0

**Es coherente con R11, R11d y R11f.** No encuentro ningún caso en que contradiga la spec.
- R11 define el «primer/último mes con reparto» de una editada como su primer/último `valor` ≠ 0. Design §7 llama «los meses
  editados» a lo mismo en el paso 3 (ampliar) y en el paso 5 (alargar), y en el paso 5 tiene que ser «con movimiento» (R11c).
  `_rango` (`update_…:150`) ya era así en el ciclo 0. Lo nuevo es solo el uso en el rechazo de D13 (b).
- Un mes a 0 no cambia ningún texto: `movimientos` lo ignora en cualquier posición y R17 escribe `0` ahí de todos modos.
- Con la otra lectura («todo mes de `meses`»), un 0 antes de `plafec` ampliaría la obra entera (`0|` en todas las cadenas,
  N + e) sin mover nada, y con `mover` se rechazaría una petición cuyo par de peticiones sí se acepta. Con la del implementer,
  la petición única y su par dan el mismo resultado. Reproducido: `mover 202605` + Q `{202604: 0, 202606: 100}` → `movida`, Q
  `0|1|0…`, y luego `sin_cambios`. Sin `mover`, Q `{202602: 0, 202605: 100}` no amplía y repetir da `sin_cambios`.
- **Rechazo también con `mover` al mismo mes** (test `mismo_mes`): es la letra de R11f («SI además … cae antes de `mes`») y
  la **única lectura idempotente**. Lo he medido con una copia mutada que no rechaza si `movida` = 0: `mover 202604` + Q en
  202603 da `actualizado` (amplía a 202603, N 10) en el 1.er envío y `mes_antes_del_inicio` en el 2.º. Ver la observación O2.

## 4. ¿Los tests nuevos fallarían con el código de antes? (no tautológicos)

**RED reproducido** (copias con el código de antes de cada cambio): T25 contra 761aa04 → **5 failed, 11 passed** (`G`, `G_d0`,
`par_editado_dentro`, `ejemplo_e_da_el_mismo_rechazo`, `ejemplos_e_y_g_dejan_lo_del_diseno`). Las 5 de H1-H2 contra
`3852aae^` → **5 failed**. Las dos cifras coinciden con `impl_F-026.md`.

**Mutaciones a mano sobre HEAD** (`mutar.py`: cada una revierte un cambio en una copia y corre los 500 tests de `cabecera`,
`use_case`, `transaccion`, `oraculo`, `models`, `statements`, `paquetes` y `route`):

| # | Mutación | Resultado |
|---|---|---|
| M1 | sin el rechazo de D13 (b) | 10 failed |
| M2 | `mes <= inicio.mes` (borde del mismo mes) | 5 failed (incluido R21 §6) |
| M3 / M4 | D13 solo con editadas / solo con paquetes | 3 / 7 failed |
| M5 | S con las editadas (D16 (b) revertido en `plan_de_cabecera`) | 11 failed |
| M6 | S sin la editada, pero la editada se desplaza | 2 failed (`partidas` del aviso `paquete_movido`) |
| M7 | `calcular` sin `filas_editadas` | 7 failed (R21 G, G_d0, `par_editado_dentro`) |
| M8 | `_normalizado` vuelve a truncar | 2 failed (`hor`/`fec` no enteros) |
| M9 | O3 revertido (los capítulos cuentan) | 4 failed |
| M10 | `EP7_LOG` con `res` y `CAST(tex …)` intercambiados | **500 passed: sobrevive** (O1) |
| M11 | la relectura espera otra columna en lugar de `err` | 31 failed |

## 5. Regresiones en el resto del endpoint

- `plan_de_cabecera` gana `filas_editadas` solo por nombre (`()` por defecto); solo `calcular` la pasa.
- D13 (b) salta en `calcular` tras R12 y antes de abrir la transacción, también con `commit`
  (`…sin_transaccion[True]`: solo lecturas); 400 por `_respuesta_planificacion_error`, mensaje constante sin eco (R27); en
  `CODIGOS_PLANIFICACION` y en `sigrid_api.md` §8.13 (`azure-apps` `4a238a5`).
- Tests cambiados: E y G, por la spec; el combinado del oráculo se parte en dos y exige que todo paquete mueva
  (`all(p.meses …)`); el de G ya no afirma `partidas_no_enviadas`, cubierta por los 4 tests de O3 (M9).

## 6. Escritura H1-H2, detalle

`EP7_LOG` (`:90-93`) relee `ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, res, CAST(tex …), est, CAST(err …)`, que es
exactamente `LOG_COLUMNAS` en el mismo orden. `err` es `text` en Sigrid (`explore_F-026.md`:135 lo lee con `CAST`). El esperado
se construye con `_RELEIDAS_DEL_LOG = LOG_COLUMNAS`, así que el INSERT y la relectura comparten la lista y ya no pueden
divergir en el número de columnas: el doble comprueba la aridad. `_normalizado`: `None` y `bool` pasan tal cual, un texto
pierde solo los espacios de cola (`res` va escrito ya recortado a 128 y se compara igual por los dos lados) y un número
entero pasa a `int`. Un `Decimal('100000.9')` o un `20261209.5` quedan como están y revierten con
`filas_afectadas_inesperadas`. Los 5 tests nuevos (`test_f026_transaccion.py:457`) retocan cada columna tras el INSERT.

## Observaciones (BAJA, no bloquean)

- **O1 · El orden de las columnas de `EP7_LOG` no lo fija ningún test** (M10 sobrevive). El doble contesta la relectura en el
  orden de `LOG_COLUMNAS` (`tests/f026_dobles.py:156-158`) sea cual sea el `SELECT`, y `test_f026_statements.py:94` solo
  comprueba que aparece `CAST(tex …)`. Si alguien reordenara el `SELECT`, contra Sigrid **toda** grabación revertiría con
  `filas_afectadas_inesperadas`. El fallo es seguro, nunca graba mal, pero hoy solo lo vería T20. El hueco ya existía en el
  ciclo 0, porque el doble llevaba su propia lista literal. Propuesta: en `test_f026_statements.py:84`, afirmar `S.EP7_LOG`
  entero, construido desde `LOG_COLUMNAS` (con `CAST(… AS varchar(max))` en `tex` y `err`). O que el doble lea el orden de
  las columnas del propio `EP7_LOG`.
- **O2 · Precisar dos frases en la spec y en `sigrid_api.md` §8.13**, sin cambiar el código. (a) «Mes editado» = mes con
  `valor` ≠ 0: los meses a 0 no amplían, no alargan y no cuentan para `mes_antes_del_inicio` (§3). (b) Design §7, paso 1:
  la tabla dice «`mover`, mes ≠ el de `plafec`», pero el rechazo de D13 (b) se aplica **también** con `mover` al mismo mes,
  y es lo único idempotente (§3). La app lee el contrato, no el código.
- **O3 · Propuesta de test de propiedad**: llevar a la suite una versión acotada del generador de §2.b, con semilla fija y
  unos 200 casos (unos 2 s), en `test_f026_transaccion.py`. Los ejemplos fijos de T25 cubren lo que dice el diseño. La
  propiedad R21 se rompió en el ciclo 0 justo en combinaciones que no estaban entre los ejemplos.

## Checkpoints de este encargo (solo el delta)

- [x] **C1 (parcial):** tests de F-026 en verde (644 passed); el `init.sh` sin caché, fuera por orden del líder (el del
  implementer, exit 0, en `impl_F-026.md`).
- [x] **C2 · trazabilidad del delta:** R11f/D13 (b) → `…r11f_d13b_*`, `…r11f_e_*`; R11g/D16 (b) → `…r11g_d16b_*`,
  `…r11g_g_*`; R21 → `test_f026_transaccion.py:204`, `:218`; R20 (O3) → 4 de `use_case`; R24 → `…r24_paquetes_…`; R25 → `:457`.
- [x] **C3 · convenciones del delta:** hexagonal intacta, sin `print`, secretos ni dependencias; SQL con `?` y validado por
  el guardia; `infrastructure/security/` sin tocar.
- N/A **C4 bis:** la campaña es de la pasada de evidencias (`impl_F-026.md`); las mutaciones de §4 son RM4/RM7, no la campaña.

## Cambios requeridos

Ninguno bloqueante. Recomendados: O1 (un test) y O2 (texto de la spec y del contrato), en este ciclo o el siguiente.

## Reproducciones (scratchpad, fuera del repositorio)

`C:\Users\pgris\AppData\Local\Temp\claude\90f63e28bbee5bac\5471ca9c-00bc-4e25-8ddb-45ce2c0270ac\scratchpad\ciclo1\`: `base\` (HEAD
por `git archive`), `old\` (código y doble de 761aa04) y `scripts\`. Desde `base\` u `old\`, con el python del `.venv`:
`-W ignore ..\scripts\fuzz_idempotencia.py <semilla> <casos>` o `..\scripts\repro_ciclo0_adaptadas.py`; desde `ciclo1\`,
`scripts\mutar.py base` (una copia por mutación, que se borra).
