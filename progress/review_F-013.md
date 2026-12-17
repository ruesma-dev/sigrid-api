<!-- progress/review_F-013.md -->
Revisión completa (pasada 1), diff `7046ba2..1faa16c`; incluye los puntos de mutación (la campaña ya existe).

# F-013 · Revisión (reviewer, 2026-12-17)

**Veredicto: CHANGES_REQUESTED (RECHAZADO).** El código es correcto y está bien probado, salvo **R6**, que tiene
un test nominal: mide el valor del ajuste, no el comportamiento que pide el requisito (detalle en CR1). Los
cambios pedidos son de tests y papeleo: **ninguna línea de producción**, así que la campaña de mutación no se
repite.

**Nivel de rigor:** `critico`, declarado en `features.json` (disparador 4: contrato público de `sql/read`).
Exige fase RED, cobertura ≥ 90 % de lo cambiado, mutación uno por línea con cero supervivientes y MANUAL
listadas. `rigor.local.json` no aparece en el diff.

**Nivel de verificación aplicado (por orden del líder; la máquina está compartida):** **no** he relanzado
`init.sh`, la suite entera ni la campaña. C1 se juzga con la salida que pega el implementer (exit 0 sobre `28c869c`;
desde ese commit solo cambian `progress/`, `specs/`, `BACKLOG.md` y `features.json`) y con lo que sí ejecuté:
los tests de la feature (`test_f013_*`, `test_f011_repositorio`, `test_f012_rutas`: **177 passed**) y mutaciones a
mano en una **copia desechable** (`git archive HEAD` en mi scratchpad). El worktree sigue limpio.

## Checkpoints

**C1** [x] `init.sh` exit 0 (evidencia del implementer; el flake de `test_f059_r9` es ajeno). [x] Ficheros del arnés.

**C2** [x] Una sola activa (F-013 `in_review`). [x] Comprometida por el humano (`30acbf3`). [x] Rama
`feature/F-013-sql-read-timeout`. [ ] `current.md`: restos de F-013 desfasados (CR2). [x] `history.md` (nada se cierra aquí).

**C3** [x] Hexagonal: `QueryTimeoutError` en el dominio sin imports de infraestructura; la traducción del SQLSTATE
vive en el adaptador y la ruta solo mapea a 504. [x] Primera línea con la ruta en los 3 tests nuevos. [x] Sin
prints, TODOs, secretos ni dependencias nuevas. [x] Reglas de Sigrid: solo lectura, SQL parametrizado, sin
`infrastructure/security/`, `_connect` intacto.

**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** [x]: las decisiones citadas (D1-D5, techo 230) llevan fecha y origen.
**C3 quater** (la spec cruza la frontera, `design.md` §8):
- [x] Solo `sigrid_api.md`, en tres commits aparte (`8dfc2e1`, `dd94722`, `09fe466`, SHA en el impl), y coincide con la
  Frontera: §3.4, §4 (variable nueva), §4.1, §6.1, §6.8 nueva del 504, §8.1 y §12.
- [x] No hay pruebas de que un agente hiciera push, **pero los tres commits ya están en `origin/main`**. El reflog de
  `refs/remotes/origin/main` registra `update by push` el 2026-12-16 a las 16:47:51 (con `8dfc2e1`, la versión del
  techo de 200, y también commits de albaranes y facturas) y a las 19:52:45 (el resto). Encaja con un push del humano
  hecho desde otra sesión. El impl y `current.md` siguen diciendo «sin push» (CR2). Que el líder lo confirme con el
  humano.

**C4**
- [ ] Trazabilidad: R1-R5 y R7-R16 tienen tests que fallan si el requisito se rompe (comprobado por mutación,
  abajo). **R6 no**: CR1.
- [x] Sin red ni BBDD: `pyodbc.connect` doblado y `build_dependencies` doblado.
- [ ] MANUAL T12 y T13: el comando literal está en `tasks.md`, no en `current.md` (CR2).
- [x] Dobles cruzados a mano (el arnés no lo automatiza): `ConexionFalsa` (`timeout`, `cursor`, `close`) y
  `CursorFalso` (`execute`, `fetchmany`, `description`) existen en pyodbc; `RepositorioDeLectura` coincide con el
  puerto; producción no invoca nada que los dobles no tengan.

**C4 bis**
- [x] `rigor` declarado: `critico`.
- [x] Fase RED con trazas reales para T1, T1 bis (techo 230), T3, T5 y T7. Las caracterizaciones (R3, R5, R9, R10,
  R15, R16) están anotadas como tales.
- [x] Cobertura: `[OK] 100.0% de 26 líneas cambiadas` (umbral 90 %).
- [x] Mutación: existe `progress/mutacion_F-013.md` generado por la herramienta. **Lo he recalculado por mi cuenta**
  con `harness.alcance.alcance_de_feature` y `harness.mutacion.mutantes_del_alcance`:
  mismo alcance (5 ficheros, 76 líneas), **14 mutantes** y, con `reducir_por_linea` y la semilla 20261030, **los
  mismos 6 candidatos** (operador y texto original→mutado del `.json`). Campaña completa: 6 ≤ suelo 100.
- [x] Ficheros sin mutantes, prueba de control (`generar_mutantes` sobre el fichero entero): `sql_models.py` da 70,
  así que el 0 del alcance es legítimo (`int()` y una cadena f); el puerto da 0 entero y lo cambiado es un docstring.
  Ninguna declaración en `PENDIENTE`.
- [x] Sin supervivientes: no hay nada que reproducir ni analizar.
- [x] Muertos comprobados. El «Tiempo total» es 8802,8 s (más de 60 s), así que **la campaña no se reejecutó**: vale
  el recálculo puro más RM1-RM7. Además apliqué con la vía RM4 **los 14 mutantes generados** (no solo los 6 evaluados)
  en la copia y corrí 9 ficheros de tests relacionados con `-x`. **Los 14 caen en rojo**; el test que falla primero
  es siempre uno de F-013 (`r4`, `r12`, `r7_r8`, `r9`, `r1` o `r15`).
- [x] Coste por mutante 256,3 s (suite entera, 1 worker). [x] Sin «⚠ CAMPAÑA NO VÁLIDA», base rota 0, base en verde.
- [x] RM1: se midió `9d49d6b` y HEAD es `1faa16c`. `git diff 9d49d6b..HEAD` solo toca `progress/`, `tasks.md`,
  `BACKLOG.md` y `features.json`: ningún fichero del alcance.
- [x] RM2: 6 × 1467,1 = 8802,6 ≈ 8802,8. Con la suite entera, 256,3 s / 1904,9 s = 0,13, por encima de la décima
  parte, y es coherente con `-x` y 6 de 6 muertos.
- RM3 sin equivalentes; RM5 N/A (ni supervivientes ni equivalentes); RM6 N/A (no se quitó ninguna guarda).
- [x] **RM7** (R1 es un orden: el plazo va antes que `cursor()`). Mutaciones de orden en la copia, cada una con su test en rojo:
  - `connection.timeout` movido **después** de `cursor()`: cae `test_f013_r1_el_tope_se_fija_antes_del_cursor`;
  - `_tope_de_consulta` subido un paso para envolver `_connect` (el login): cae `test_f013_r10_…`;
  - `fetchmany` sacado de la traducción: cae `test_f013_r7_r8_…[fetchmany-HYT00]`;
  - `except QueryTimeoutError` movido **debajo** de `except Exception` en `sql_read`: 5 fallos en `test_f013_rutas.py`.
- [x] «Evidencias» con los cuatro números (workers 1 en la sección Mutación). [x] Capa e2e N/A: `CAPA E2E: N/A`
  (sin `harness/servicios.json`) y ningún requisito `(capa: e2e)`.

**C4 ter** N/A: no hay `harness/rutas_sensibles.json`.
**C5** [x] T1-T10 y T15 con commit `F-013 Tn:`. Las que siguen abiertas, sin `[x]` y con su motivo:
T11 N/A por decisión del humano (2026-12-16, techo 230); **T12 y T13 MANUAL tras el despliegue**, las lanza el
humano: no bloquean este veredicto, sí el `done`; T14 es esta revisión. [x] Sin temporales. [x] `features.json` al día.

## Cobertura requisito → test

| Req | Test | Comprobado al romperlo |
|---|---|---|
| R1 | `test_f013_r1_el_tope_se_fija_antes_del_cursor` | sí (RM7) |
| R2 | `test_f013_r2_el_tope_es_el_menor_…` (8 casos) | sí (`max`, `and`) |
| R3 | `test_f013_r3_el_login_recibe_lo_mismo_que_hoy` | caracterización |
| R4 | `test_f013_r4_*` (6) | sí (`231`, `ge=2`, `le=231`) |
| R5 | `test_f013_r5_230_…`, `test_f013_r5_231_…` | caracterización |
| **R6** | `test_f013_r6_el_tope_por_defecto_sigue_en_30` | **no: CR1** |
| R7-R8 | `test_f013_r7_r8_…` (12), `test_f013_r7_un_pyodbc_error_generico_…` | sí |
| R9 | `test_f013_r9_otro_error_se_propaga_sin_convertir` (10) | sí (`or`) |
| R10 | `test_f013_r10_el_plazo_de_login_vencido_no_se_convierte` | sí (RM7) |
| R11, R13 | `test_f013_r11_…`, `test_f013_r13_…` (4) | lectura (no hay mutantes) |
| R12 | `test_f013_r12_…` (4) | sí (`505`, orden del `except`) |
| R14 | `test_f013_r14_traza_un_warning_sin_sql_ni_parametros` | sí (orden del `except`) |
| R15 | `test_f013_r15_*` (4) | sí (`fetchmany`, `description`) |
| R16 | `test_f013_r16_planificacion_relanza_…` (2) | caracterización |

## Cambios requeridos

1. **CR1 · R6 sin test de comportamiento** (`tests/test_f013_settings.py:74-78`).
   - **Qué pide R6:** que una petición de `sql/read` **sin** `timeout_seconds` tenga 30 s de tope de **consulta**.
     Antes de F-013 ese 30 era solo el plazo del login; aplicarlo a la consulta es lo nuevo que decidió D1 (a), y
     `sigrid_api.md` §6.8 lo publica («30 s si la petición no manda `timeout_seconds`»).
   - **Qué mira el test:** solo que `Settings().default_query_timeout_seconds == 30`.
   - **Qué hay en el código:** la cadena real es que `SqlReadRequest._validate_timeout_seconds`
     (`domain/models/sql_models.py:51-54`) rellena el 30 y luego el adaptador aplica `min(30, 230)`. El segundo paso
     se prueba; **el primero, no**.
   - **Medido en la copia:** cambié ese relleno por `return None` (con lo que el tope sería el techo de 230) y,
     aparte, por `return settings.max_query_timeout_seconds`. Con cualquiera de los dos, los **908 tests** de los
     27 ficheros que mencionan `timeout_seconds`, `SqlReadRequest` o `sql_read` siguen **en verde**.
   - **Lo que hay que hacer:** añadir un test `test_f013_r6_*` que recorra la cadena. Por ejemplo:
     `SqlReadRequest.model_validate({"database": "ruesma", "sql": "SELECT 1"})` con `sql_models.get_settings`
     doblado (defecto 30, máximo 230), pasado a `SqlServerRepository` con `pyodbc.connect` doblado (los dobles de
     `test_f013_repositorio.py`). Tiene que comprobar `conexion.timeout == 30`, `eventos[1] == ("cursor", 30)` y el
     login a 30. Otra opción: por la ruta, con el caso de uso real sobre ese repositorio.
   - **Prueba:** pegar en el impl su traza roja con las dos rupturas de arriba (en una copia). Solo tests.
2. **CR2 · Papeleo desfasado** (C2 y C4):
   - `progress/current.md`: el comando literal de **T12** y la verificación de **T13** (de `tasks.md`), y fuera lo
     desfasado de F-013: «Spec (2026-12-16)» con D2 a 200 s, «Lo siguiente en el backlog» («Ninguna activa», F-013
     `pending`) y «sin push» de `azure-apps`;
   - `progress/impl_F-013.md`: corregir «sin push», los tres commits ya están en `origin/main` (C3 quater).

## Observaciones (no bloquean)

- La traza R14 usa `request_model.database`: correcto (el error solo sale tras validar), frágil si el `try` cambia.
- `docs/ARCHITECTURE.md:449-450` da 1.000 filas y 120 s (código), no lo desplegado (500.000 y 230); previo a F-013.
- Siguiente pasada: incremental desde `1faa16c`; sin cambios de producción la campaña sigue valiendo (RM1).
- **Propuesta para `reviewer.md` / C4** (sin aplicar): si un requisito dice «mantener X como Y del flujo Z», su
  test tiene que recorrer el flujo Z, no solo leer el valor de X. Lo vigila la ruptura a mano de RM4/RM7 sobre el
  código que **no** está en el diff pero compone el requisito: es justo lo que el generador no ve.
