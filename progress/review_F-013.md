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
- `pytest tests/test_f013_settings.py tests/test_f013_rutas.py tests/test_f013_repositorio.py tests/test_f011_repositorio.py tests/test_f012_rutas.py -q`:
  **177 passed** en el worktree.
- Mutaciones a mano sobre una **copia desechable** (`git archive HEAD` en mi scratchpad), nunca en el árbol de trabajo.
  El worktree sigue limpio (`git status` vacío).

## Checkpoints

**C1** [x] `init.sh` exit 0 (evidencia del implementer, ver arriba; el flake previo de `test_f059_r9` es ajeno: F-013
no toca `harness/`). [x] Ficheros del arnés presentes.

**C2** [x] Una sola activa (F-013 `in_review`). [x] Comprometida por el humano (`30acbf3`). [x] Rama
`feature/F-013-sql-read-timeout`. [ ] `current.md`: restos de F-013 desfasados (CR2). [x] `history.md` (nada se cierra aquí).

**C3** [x] Hexagonal: `QueryTimeoutError` en el dominio sin imports de infraestructura; la traducción del SQLSTATE
vive en el adaptador y la ruta solo mapea a 504. [x] Primera línea con la ruta en los 3 tests nuevos. [x] Sin
prints, TODOs, secretos ni dependencias nuevas. [x] Reglas de Sigrid: solo lectura, SQL parametrizado, sin
`infrastructure/security/`, `_connect` intacto.

**C3 bis** N/A: no toca `docs/referencia/`.
**C3 ter** N/A en lo nuevo: las decisiones del humano citadas (D1-D5, techo 230) llevan fecha y origen (2026-12-16).

**C3 quater** (la spec cruza la frontera, `design.md` §8):
- [x] Solo `sigrid_api.md` en `azure-apps`, en tres commits aparte (`8dfc2e1`, `dd94722`, `09fe466`), con los SHA en el impl.
- [x] Lo que cambia coincide con la Frontera: §3.4, §4 (variable nueva), §4.1, §6.1, §6.8 nueva del 504, §8.1 y §12.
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
- [x] Dobles contra el original. El arnés no tiene la comprobación automática, así que lo crucé a mano:
  - `ConexionFalsa` (`timeout`, `cursor`, `close`) y `CursorFalso` (`execute`, `fetchmany`, `description`) existen en
    `pyodbc.Connection` y `pyodbc.Cursor`, con firmas compatibles.
  - `RepositorioDeLectura.execute_read_query(request)` coincide con el puerto.
  - Producción no invoca sobre la conexión nada que el doble no tenga.

**C4 bis**
- [x] `rigor` declarado: `critico`.
- [x] Fase RED con trazas reales para T1, T1 bis (techo 230), T3, T5 y T7. Las caracterizaciones (R3, R5, R9, R10,
  R15, R16) están anotadas como tales.
- [x] Cobertura: `[OK] 100.0% de 26 líneas cambiadas` (umbral 90 %).
- [x] Mutación: existe `progress/mutacion_F-013.md` generado por la herramienta. **Lo he recalculado por mi cuenta**
  con `harness.alcance.alcance_de_feature` y `harness.mutacion.mutantes_del_alcance`:
  - mismo alcance (5 ficheros, 76 líneas) y **14 mutantes**;
  - con `reducir_por_linea` y la semilla 20261030 salen **los mismos 6 candidatos**, con el mismo operador y el mismo
    texto original→mutado del `.json`;
  - campaña completa porque 6 ≤ suelo 100 del nivel.
- [x] Ficheros sin mutantes. Prueba de control con `generar_mutantes` sobre el fichero entero, sin la exclusión de alcance:
  - `sql_models.py` da 70 mutantes, así que el generador funciona y el 0 del alcance es legítimo (una llamada `int()`
    y una cadena f);
  - `ports/sql_repository.py` da 0 también en el fichero entero (clase abstracta), y lo que cambia ahí es un docstring.
  - Ninguna declaración queda en `PENDIENTE`.
- [x] Sin supervivientes: no hay nada que reproducir ni analizar.
- [x] Muertos comprobados. El «Tiempo total» es 8802,8 s (más de 60 s), así que **la campaña no se reejecutó**: vale
  el recálculo puro más RM1-RM7. Además apliqué con la vía RM4 **los 14 mutantes generados** (no solo los 6 evaluados)
  en la copia y corrí 9 ficheros de tests relacionados con `-x`. **Los 14 caen en rojo**; el test que falla primero
  es siempre uno de F-013 (`r4`, `r12`, `r7_r8`, `r9`, `r1` o `r15`).
- [x] Coste por mutante: 256,3 s con la suite entera y 1 worker (no hubo selección, se degradó). Muy por encima de 1 s.
- [x] Sin «⚠ CAMPAÑA NO VÁLIDA»; «Sin veredicto (base rota)» = 0. La línea base corrió en verde (1904,9 s).
- [x] RM1: se midió `9d49d6b` y HEAD es `1faa16c`. `git diff 9d49d6b..HEAD` solo toca `progress/`, `tasks.md`,
  `BACKLOG.md` y `features.json`: ningún fichero del alcance.
- [x] RM2: 6 × 1467,1 = 8802,6 ≈ 8802,8. Con la suite entera, 256,3 s / 1904,9 s = 0,13, por encima de la décima
  parte, y es coherente con `-x` y 6 de 6 muertos.
- RM3: no hay equivalentes declarados. RM5: N/A, porque no hay supervivientes ni equivalentes. RM6: N/A, porque no se
  quitó ninguna guarda.
- [x] **RM7** (R1 es un orden: el plazo va antes que `cursor()`). Mutaciones de orden en la copia, cada una con su test en rojo:
  - `connection.timeout` movido **después** de `cursor()`: cae `test_f013_r1_el_tope_se_fija_antes_del_cursor`;
  - `_tope_de_consulta` subido un paso para envolver `_connect` (el login): cae `test_f013_r10_…`;
  - `fetchmany` sacado de la traducción: cae `test_f013_r7_r8_…[fetchmany-HYT00]`;
  - `except QueryTimeoutError` movido **debajo** de `except Exception` en `sql_read`: 5 fallos en `test_f013_rutas.py`.
- [x] «Evidencias» con los cuatro números. Los workers (1) aparecen en la sección Mutación del impl.
- [x] Capa e2e N/A: `init.sh` imprime `CAPA E2E: N/A` (no hay `harness/servicios.json`) y ningún requisito es `(capa: e2e)`.

**C4 ter** N/A: no hay `harness/rutas_sensibles.json`.

**C5** [x] T1-T10 y T15 con commit `F-013 Tn:`. Las que siguen abiertas, sin `[x]` y con su motivo:
- T11: N/A por decisión del humano (2026-12-16, techo 230).
- **T12 y T13: MANUAL tras el despliegue.** Las lanza el humano. No bloquean este veredicto, pero sí el `done`.
- T14: es esta revisión.

[x] Sin ficheros temporales trackeados. [x] `features.json` en `in_review`.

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
   - **Prueba de que el test vale:** pegar en el impl la traza roja de ese test con las dos rupturas de arriba,
     aplicadas en una copia.
   - **Alcance:** es un cambio solo de tests. El código de producción ya hace lo correcto.
2. **CR2 · Papeleo desfasado** (C2 y C4):
   - en `progress/current.md`, poner el comando literal de **T12** y la verificación de **T13** (copiados de `tasks.md`);
   - en `progress/current.md`, quitar o actualizar lo que ya no vale de F-013: la sección «Spec (2026-12-16)» con
     D2 a 200 s, «Lo siguiente en el backlog» (dice «Ninguna activa» y lista F-013 como `pending`) y «sin push»
     para `azure-apps`;
   - en `progress/impl_F-013.md`, corregir también «sin push»: los tres commits ya están en `origin/main` (ver C3 quater).

## Observaciones (no bloquean)

- La traza R14 usa `request_model.database`. Es correcto porque `QueryTimeoutError` solo sale de `sql_use_case.run`,
  después de validar. Si un día el `try` cambia de forma, ahí habría un `UnboundLocalError`.
- `docs/ARCHITECTURE.md:449-450` sigue diciendo `MAX_ALLOWED_ROWS` 1.000 y `MAX_QUERY_TIMEOUT_SECONDS` 120. Es
  anterior a F-013 y son los valores del código, no los desplegados (500.000 y 230).
- Siguiente pasada: incremental desde `1faa16c`. Como no cambia producción, la campaña sigue valiendo (RM1).
- **Propuesta para `reviewer.md` / C4** (sin aplicar): si un requisito dice «mantener X como Y del flujo Z», su
  test tiene que recorrer el flujo Z, no solo leer el valor de X. Lo vigila la ruptura a mano de RM4/RM7 sobre el
  código que **no** está en el diff pero compone el requisito: es justo lo que el generador no ve.
