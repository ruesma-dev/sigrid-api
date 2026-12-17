<!-- progress/review_F-013.md -->
Revisión incremental desde 1faa16c (pasada 2), diff `1faa16c..bd1adff`. Pasada 1: completa, `7046ba2..1faa16c`.

# F-013 · Revisión (reviewer, 2026-12-17)

**Veredicto: APPROVED (APROBADO).** CR1 y CR2 de la pasada 1 quedan resueltos. El delta son un test nuevo,
papeleo y los cambios de estado del líder: **ninguna línea de producción** desde el commit medido por la
campaña, así que la mutación sigue valiendo (RM1).

**Pasada 1 (resumen):** CHANGES_REQUESTED por CR1 (R6 con un test nominal: leía el ajuste, no recorría la
cadena `SqlReadRequest` → repositorio) y CR2 (papeleo desfasado en `progress/current.md` e `impl_F-013.md`). Todo lo
demás quedó aprobado entonces y aquí se da por bueno: hexagonal, convenciones, C3 quater (`sigrid_api.md`, tres
commits aparte ya en `origin/main`), fase RED, cobertura 100 %, mutación recalculada (14 generados, 6 evaluados,
6 muertos, 0 supervivientes), los 14 mutantes aplicados a mano en rojo (RM4) y RM7 con cuatro mutaciones de orden.

**Nivel de rigor:** `critico`, declarado en `features.json` (disparador 4: contrato público de `sql/read`).
Exige fase RED, cobertura ≥ 90 % de lo cambiado, mutación uno por línea con cero supervivientes y MANUAL
listadas. `rigor.local.json` no existe ni aparece en el diff.

**Nivel de verificación aplicado (por orden del líder; la máquina está compartida):** **no** he relanzado
`init.sh`, la suite entera ni la campaña. Sí ejecuté: los tests de la feature (`test_f013_settings`, `_rutas`,
`_repositorio`, `test_f011_repositorio`, `test_f012_rutas`: **178 passed**, 177 + el nuevo) y las dos rupturas de
CR1 en una **copia desechable** (`git archive HEAD` en mi scratchpad). El worktree sigue limpio (`git status` vacío).

## Delta revisado (`git diff 1faa16c..HEAD`)

| Commit | Qué | Ficheros |
|---|---|---|
| `b44c0d7`, `bd1adff` | líder: `in_progress` y vuelta a `in_review` | `features.json`, `BACKLOG.md` (neto: sin cambio) |
| `4f0e06b` | CR1: test nuevo de R6 | `tests/test_f013_repositorio.py` (+30) |
| `962a710`, `89823a3` | CR2: papeleo y traza RED de R6; salida de `init.sh` del ciclo 2 | `progress/current.md`, `progress/impl_F-013.md` |

`git diff --name-only 9d49d6b..HEAD` (commit medido por la campaña): solo `BACKLOG.md`, `features.json`,
`progress/*`, `tasks.md` y `tests/test_f013_repositorio.py`. **Ningún fichero del alcance** de la mutación.

## CR1 · R6 por la cadena real: [x] resuelto

- **Test:** `test_f013_r6_sin_timeout_la_peticion_rellena_30_y_la_consulta_lo_lleva`
  (`tests/test_f013_repositorio.py:261-283`). Hace lo que se pidió: `SqlReadRequest.model_validate` **sin**
  `timeout_seconds`, con `sql_models.get_settings` doblado (defecto 30, máximo 230, techo 230), pasado a
  `SqlServerRepository` con `pyodbc.connect` doblado. Comprueba `conexion.timeout == 30`, `eventos[1] == ("cursor", 30)`
  (el plazo ya está fijado al crear el cursor), el login a 30 (`doble.llamadas`) y el relleno a 30.
- **Reproducido por mí** en la copia, sustituyendo el relleno de `_validate_timeout_seconds`
  (`domain/models/sql_models.py:55`), con `python -m pytest tests/test_f013_repositorio.py -q -k r6`:
  - `return None` → **1 failed**: `assert 230 == 30` (`ConexionFalsa.timeout`): el adaptador cae al techo.
  - `return settings.max_query_timeout_seconds` → **1 failed**: `assert 230 == 30`.
  - original restaurado → **1 passed**.
  Coincide con la traza RED pegada en el impl (sección «Ciclo 2»). En la pasada 1 las mismas dos rupturas dejaban
  en verde 908 tests: ahora hay un test que las ve.
- El test nominal de `test_f013_settings.py` (que `Settings()` trae 30) sigue: los dos juntos cubren R6 entero (el
  valor del ajuste y que ese valor llega a la consulta).

## CR2 · Papeleo: [x] resuelto

- `progress/current.md`: **T12** con el comando literal de `tasks.md:16` (cuerpo JSON, `TOP (20000000)`, la medida
  previa con 60 s, lo esperado y dónde se anota) y **T13** con su verificación (`tasks.md:17`). Fuera «Spec
  (2026-12-16)» con D2 a 200 s; «Lo siguiente en el backlog» dice ahora «Activa: F-013» y saca F-013 de `pending`;
  `azure-apps` consta como subido por el humano. El único «sin push» que queda (línea 80) es de F-025, ajeno.
- `progress/impl_F-013.md`: «Ya en `origin/main`: los subió el humano»; en «Lo que falta», solo el push de la rama.
  Evidencias al día (7256 passed, 63 tests de F-013).

## Checkpoints (estado tras la pasada 2)

**C1** [x] `init.sh` exit 0 sobre `962a710` (salida del implementer en el impl: `7256 passed, 47 skipped`, 1861,82 s,
COBERTURA 100 % 26/26, TAMAÑO impl 217/220, CARRIL y CAPA E2E N/A). Desde `962a710` solo cambian el impl
(`89823a3`) y el estado del líder (`bd1adff`): nada ejecutable. No relanzado por orden del líder. [x] Ficheros del arnés.

**C2** [x] Una sola activa (F-013 `in_review`; el resto `pending` o `done`). [x] Comprometida por el humano.
[x] Rama `feature/F-013-sql-read-timeout`. [x] `current.md` al día (CR2). [x] `history.md` (nada se cierra aquí).

**C3** [x] Sin cambios de producción en el delta; el test nuevo lleva la ruta en la primera línea del fichero,
comentarios en español, sin prints ni secretos (la contraseña del doble es un literal de mentira, como en la pasada 1).
**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** [x]. **C3 quater** [x] (pasada 1; el delta no toca
`azure-apps` y el papeleo ya refleja el push del humano).

**C4**
- [x] Trazabilidad: **R1-R16 con test que cae si el requisito se rompe** (R6 resuelto por CR1; tabla abajo).
- [x] Sin red ni BBDD: el test nuevo dobla `pyodbc.connect` y `get_settings`.
- [x] MANUAL T12 y T13 con comando y verificación literales en `current.md` (CR2).
- [x] Dobles cruzados (pasada 1); el test nuevo reutiliza `Doble`/`ConexionFalsa`/`CursorFalso` sin añadirles nada.

**C4 bis** [x] Todo lo de la pasada 1 sigue en pie:
- [x] RM1: campaña medida en `9d49d6b`; desde ahí **ningún fichero del alcance** (lista arriba). No se repite.
- [x] Fase RED del ciclo 2 con traza real (las dos rupturas), además de las de T1, T3, T5 y T7.
- [x] Cobertura `[OK] 100.0%` (26 líneas): el delta no añade líneas de producción.
- [x] Mutación: sin cambios desde la pasada 1 (recálculo coincidente, 0 supervivientes, «Tiempo total» 8802,8 s,
  no reejecutada; RM2 coherente). RM3 sin equivalentes; RM5 y RM6 N/A (ni equivalentes ni guardas quitadas).
- [x] RM7 (pasada 1). El delta no toca el orden.
- [x] «Evidencias» con los cuatro números. Capa e2e N/A (`CAPA E2E: N/A`, sin requisitos `(capa: e2e)`).

**C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
**C5** [x] T1-T10 y T15 `[x]` con commit `F-013 Tn:`; CR1 y CR2 con commit `F-013 CRn:`. Abiertas con motivo: T11 N/A
por decisión del humano (techo 230); **T12 y T13 MANUAL tras el despliegue**, las lanza el humano: no bloquean este
veredicto, sí el `done`; T14 es esta revisión (la marca el líder). [x] Sin temporales en el árbol. [x] `features.json`.

## Cobertura requisito → test

| Req | Test | Comprobado al romperlo |
|---|---|---|
| R1 | `test_f013_r1_el_tope_se_fija_antes_del_cursor` | sí (RM7) |
| R2 | `test_f013_r2_el_tope_es_el_menor_…` (8 casos) | sí (`max`, `and`) |
| R3 | `test_f013_r3_el_login_recibe_lo_mismo_que_hoy` | caracterización |
| R4 | `test_f013_r4_*` (6) | sí (`231`, `ge=2`, `le=231`) |
| R5 | `test_f013_r5_230_…`, `test_f013_r5_231_…` | caracterización |
| R6 | `test_f013_r6_el_tope_por_defecto_sigue_en_30` + **`test_f013_r6_sin_timeout_la_peticion_rellena_30_…`** | **sí (pasada 2: `return None` y `return max`)** |
| R7-R8 | `test_f013_r7_r8_…` (12), `test_f013_r7_un_pyodbc_error_generico_…` | sí |
| R9 | `test_f013_r9_otro_error_se_propaga_sin_convertir` (10) | sí (`or`) |
| R10 | `test_f013_r10_el_plazo_de_login_vencido_no_se_convierte` | sí (RM7) |
| R11, R13 | `test_f013_r11_…`, `test_f013_r13_…` (4) | lectura (no hay mutantes) |
| R12 | `test_f013_r12_…` (4) | sí (`505`, orden del `except`) |
| R14 | `test_f013_r14_traza_un_warning_sin_sql_ni_parametros` | sí (orden del `except`) |
| R15 | `test_f013_r15_*` (4) | sí (`fetchmany`, `description`) |
| R16 | `test_f013_r16_planificacion_relanza_…` (2) | caracterización |

## Cambios requeridos

Ninguno.

## Observaciones (no bloquean)

- El impl cita el relleno en `sql_models.py:54`; está en la **55** (la 54 es el `if value is None:`). Cosmético.
- `impl_F-013.md` va a 219/220 líneas: el cierre (`done`, T12-T13) tendrá que resumir, no añadir.
- Siguen las de la pasada 1: la traza R14 usa `request_model.database` (correcto, frágil si el `try` cambia);
  `docs/ARCHITECTURE.md:449-450` da 1.000 filas y 120 s (código), no lo desplegado; previo a F-013.
- Antes del `done` faltan las MANUAL T12 y T13 en `progress/verificacion_F-013.md`, tras el despliegue del humano.
- **Propuesta para `reviewer.md` / C4** (sin aplicar, repetida de la pasada 1): si un requisito dice «mantener X
  como Y del flujo Z», su test tiene que recorrer el flujo Z, no solo leer el valor de X. Lo vigila la ruptura a
  mano (RM4/RM7) sobre el código que **no** está en el diff pero compone el requisito: el generador no lo ve. CR1
  de esta feature es el caso de origen.
