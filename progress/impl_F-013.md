<!-- progress/impl_F-013.md -->
# F-013 · Informe del implementer (`critico`)

Rama `feature/F-013-sql-read-timeout` (worktree `sigrid-api-F-013`), 2026-12-16; retomado el 2026-12-17 para T10 y T15.
Encargo: T1-T10 y T15, todas hechas. T11-T13 son MANUAL y T14 la lanza el líder: sin marcar.

## Hecho

`sql/read` pasa a aplicar `timeout_seconds` como **tope de la consulta**, no solo del login. `execute_read_query` fija
`connection.timeout = min(timeout_seconds, QUERY_TIMEOUT_CEILING_SECONDS)` **antes** de `connection.cursor()` (pyodbc lo
copia al cursor solo al crearlo) y traduce el SQLSTATE `HYT00`/`HYT01` de `execute` o `fetchmany` a `QueryTimeoutError`
(dominio, hereda de `Exception`). La ruta responde **504** `{ok:false, error, details:{type:"QueryTimeoutError",
timeout_seconds}}` sin filas y traza un `warning` con base y tope, sin SQL ni parámetros. Las lecturas internas de dominio
(`model_construct`, sin `timeout_seconds`) reciben el techo. El login, la validación y el éxito no cambian.

**Cambio de decisión a mitad del encargo (humano, 2026-12-16, vía líder):** el techo es **230 s** (rango 1-230), no 200
(1-229). Los commits con 200 se corrigieron con commits nuevos (`70508e7` RED, `3f5565e` código), sin reescribir historia;
spec v2 (`893ef10`) con D2 «(a) con techo 230 s», §1, §4, §8, §9 (R-a, R-b y la consecuencia: en el techo el cliente suele
ver antes el 504 del balanceador; lo garantizado es que SQL Server cancela la consulta) y T11 marcada «N/A tras la decisión
del humano» para el datamart, sin borrarla.

## Ficheros

- `config/settings.py`: `query_timeout_ceiling_seconds` (`QUERY_TIMEOUT_CEILING_SECONDS`, 230, `ge=1, le=230`).
- `local.settings.sample.json`: `"QUERY_TIMEOUT_CEILING_SECONDS": "230"`.
- `domain/models/sql_models.py`: `QueryTimeoutError(Exception)` con `timeout_seconds` (int) y el mensaje de R13.
- `domain/ports/sql_repository.py`: docstring de `execute_read_query`.
- `infrastructure/repositories/sql_server_repository.py`: `_SQLSTATE_TOPE`, `_tope_de_consulta` (gestor de contexto
  reutilizable por F-027) y `execute_read_query` según `design.md` §6. `_connect` sin tocar.
- `function_app.py`: `except QueryTimeoutError` en `sql_read`, antes de `QueryValidationError`, `ValueError` y `Exception`.
- `tests/test_f013_settings.py`, `tests/test_f013_repositorio.py`, `tests/test_f013_rutas.py` (nuevos);
  `tests/test_f011_repositorio.py` (`_AJUSTES` con el techo).
- `docs/ARCHITECTURE.md` («Acceso a datos»).
- `specs/F-013-sql-read-timeout/*` (tareas marcadas; v2 con el techo de 230).
- `progress/current.md`.
- **No tocados:** `infrastructure/security/`, `.env`, `_connect`, `execute_write_command`, los casos de uso.

## Decisiones de diseño

- Sin desviaciones de `design.md` (salvo el techo de 230, que es decisión del humano).
- `_tope_de_consulta` envuelve `execute`, `cursor.description` y `fetchmany`: el `HYT00` de `pyodbc.connect` (login) queda
  fuera por construcción (R10).
- La traducción compara `exc.args[0]` exacto con `{"HYT00","HYT01"}` (en minúsculas o sin `args`, se propaga: R9).
- `QueryTimeoutError` normaliza `timeout_seconds` con `int(...)`.
- En la ruta, la traza usa `request_model.database`: solo se llega al `except` tras validar el modelo (el caso de uso lo lanza).

## Requisitos y tests

| Req | Test |
|---|---|
| R1 | `test_f013_r1_el_tope_se_fija_antes_del_cursor` |
| R2 | `test_f013_r2_el_tope_es_el_menor_de_lo_pedido_y_el_techo` (8 casos, con y sin `timeout_seconds`) |
| R3 | `test_f013_r3_el_login_recibe_lo_mismo_que_hoy` |
| R4 | `test_f013_r4_*` (defecto 230; 1 y 230 válidos; 0 y 231 rechazados; entorno; muestra) |
| R5 | `test_f013_r5_230_con_maximo_230_se_acepta`, `test_f013_r5_231_da_el_400_de_hoy` |
| R6 | `test_f013_r6_el_tope_por_defecto_sigue_en_30` |
| R7-R8 | `test_f013_r7_r8_el_vencimiento_del_tope_es_query_timeout_error` (HYT00/HYT01 × execute/fetchmany × 3 topes), `test_f013_r7_un_pyodbc_error_generico_con_hyt00_tambien_se_traduce` |
| R9 | `test_f013_r9_otro_error_se_propaga_sin_convertir` (42S02, 1205, 08S01, sin args, minúsculas × 2 sitios) |
| R10 | `test_f013_r10_el_plazo_de_login_vencido_no_se_convierte` |
| R11 | `test_f013_r11_no_es_un_value_error_y_guarda_el_tope` |
| R12 | `test_f013_r12_el_tope_agotado_responde_504_sin_filas` (cuerpo exacto), `test_f013_r12_el_504_no_es_el_400_del_value_error_ni_el_500` |
| R13 | `test_f013_r13_el_mensaje_explica_que_paso_y_que_hacer`, `test_f013_r13_el_504_no_repite_el_sql_ni_los_parametros` |
| R14 | `test_f013_r14_traza_un_warning_sin_sql_ni_parametros` |
| R15 | `test_f013_r15_el_exito_trae_las_mismas_claves`, `test_f013_r15_el_caso_de_uso_no_captura_el_tope`, `test_f013_r15_el_exito_devuelve_lo_de_siempre` (adaptador) |
| R16 | `test_f013_r16_planificacion_relanza_el_tope_como_cualquier_error_de_lectura` (QueryTimeoutError y RuntimeError) |

## Fase RED (trazas reales)

**T1** (techo, antes de T2). `python -m pytest tests/test_f013_settings.py -q -p no:cacheprovider`:

```
E                   AttributeError: 'Settings' object has no attribute 'query_timeout_ceiling_seconds'   (x4)
E       Failed: DID NOT RAISE ValidationError   (x2)
E       KeyError: 'QUERY_TIMEOUT_CEILING_SECONDS'
7 failed, 1 passed in 4.08s
```

El que pasa es R6 (30 s), caracterización.

**T1 bis** (techo 230, antes de `3f5565e`). `python -m pytest tests/test_f013_settings.py tests/test_f013_repositorio.py tests/test_f013_rutas.py -q -p no:cacheprovider`:

```
E       AssertionError: assert 200 == 230   (... = ajustes().query_timeout_ceiling_seconds)
E       pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
E       QUERY_TIMEOUT_CEILING_SECONDS
E         Input should be less than or equal to 229 [type=less_than_equal, input_value=230, input_type=int]
E       AssertionError: assert '200' == '230'
FAILED tests/test_f013_settings.py::test_f013_r4_el_techo_vale_230_por_defecto
FAILED tests/test_f013_settings.py::test_f013_r4_los_limites_1_y_230_son_validos[230]
FAILED tests/test_f013_settings.py::test_f013_r4_la_muestra_de_ajustes_trae_el_techo
3 failed, 59 passed, 1 warning in 8.44s
```

**T3** (antes de T4). `python -m pytest tests/test_f013_rutas.py -k "r11 or r13" -q -p no:cacheprovider`:

```
E   ImportError: cannot import name 'QueryTimeoutError' from 'domain.models.sql_models' (C:\Users\pgris\PycharmProjects\sigrid-api-F-013\domain\models\sql_models.py)
ERROR tests/test_f013_rutas.py
1 warning, 1 error in 3.96s
```

**T5** (antes de T6). `python -m pytest tests/test_f013_repositorio.py -q -p no:cacheprovider` (agrupado con `sort | uniq -c`):

```
      6 E           pyodbc.OperationalError: ('HYT01', '[HYT01] Query timeout expired (0) (SQLExecDirectW)')
      6 E           pyodbc.OperationalError: ('HYT00', '[HYT00] Query timeout expired (0) (SQLExecDirectW)')
      4 E       assert 0 == 200
      1 E       AssertionError: assert ('cursor', 0) == ('timeout', 45)
      1 E       assert 0 == 45 / 0 == 3 / 0 == 199 / 0 == 150
22 failed, 15 passed, 1 warning in 6.32s
```

Fallan R1, R2 (el tope no se fijaba: `timeout` seguía en 0) y R7 (el `HYT00`/`HYT01` salía sin traducir). Los 15 que
pasan son caracterización de lo que no debe cambiar: R3 (3), R9 (10), R10 (1) y el éxito del adaptador (1).

**T7** (antes de T8). `python -m pytest tests/test_f013_rutas.py -q -p no:cacheprovider -rA`:

```
E       assert 500 == 504   (x3, R12 con tope 1, 45 y 200)
E       AssertionError: assert (500, 'QueryTimeoutError') == (504, 'QueryTimeoutError')
E       assert 0 == 1    (R14: ningún warning de QueryTimeoutError; salía el logger.exception del 500)
5 failed, 12 passed, 1 warning in 6.87s
```

Pasan ya (caracterización, anotado como pide T7): R5 (2), R15 (3), R16 (2), R11/R13 (4, ya en verde por T4) y R13 «sin
SQL» (el 500 tampoco lo repetía).

Tras cada implementación, en verde: T2 `8 passed`; T4 `4 passed`; T6 `150 passed` (f013 + f011 + f010 repositorio) y
`54 passed` (f010/f011 caso de uso y ruta); T8 `43 passed` (f013 + f012 rutas); tras el techo 230, `151 passed`.

## Documento del ecosistema

`azure-apps/sigrid_api.md` (§3.4, §4, §4.1, §6.1, §6.8 nueva del 504, §8.1, §12), con `git pull --rebase` antes (sin
conflictos): commits `8dfc2e1` (versión 200), `dd94722` (techo 230) y `09fe466` (§12 con el techo 230), en `main` de
`azure-apps`. **Ya en `origin/main`**: los subió el humano (comprobado el 2026-12-17 con `git branch -r --contains`).
`mcp_sigrid.md` no se toca (es de su dueño).

## Ciclo 2 (CR1 y CR2 de `progress/review_F-013.md`)

**CR1, R6 por la cadena real** (commit `4f0e06b`, solo test): `test_f013_r6_sin_timeout_la_peticion_rellena_30_y_la_consulta_lo_lleva`
en `tests/test_f013_repositorio.py`. `SqlReadRequest.model_validate` sin `timeout_seconds` (con `sql_models.get_settings`
doblado: defecto 30, máximo 230) → `SqlServerRepository` con `pyodbc.connect` doblado: `conexion.timeout == 30`, cursor
creado con 30, login a 30 y, al final, el relleno a 30. **RED** en una copia desechable del worktree (scratchpad, nunca en el
worktree), con cada ruptura del relleno de `_validate_timeout_seconds` (`domain/models/sql_models.py:54`), comando
`python -m pytest tests/test_f013_repositorio.py -q -k r6`:

```
=== ruptura1 (relleno -> return None)
E       assert 230 == 30
E        +  where 230 = <test_f013_repositorio.ConexionFalsa object at 0x00000195039FFCB0>.timeout
tests\test_f013_repositorio.py:280: AssertionError
1 failed, 37 deselected, 1 warning in 1.63s
=== ruptura2 (relleno -> return settings.max_query_timeout_seconds)
E       assert 230 == 30
E        +  where 230 = <test_f013_repositorio.ConexionFalsa object at 0x0000017EA7783B30>.timeout
tests\test_f013_repositorio.py:280: AssertionError
1 failed, 37 deselected, 1 warning in 1.29s
=== original: 1 passed, 37 deselected
```

Sin cambios de producción: la mutación no se repite (RM1). **CR2**: `progress/current.md` y este informe al día.
Tests de la feature: `178 passed` (`test_f013_settings`, `_rutas`, `_repositorio`, `test_f011_repositorio`, `test_f012_rutas`).
`bash harness/init.sh` sobre `962a710`, **exit 0**: `7256 passed, 47 skipped` en 1861,82 s; COBERTURA 100 % (26/26); TAMAÑO
impl 217/220; CARRIL y CAPA E2E N/A; sin el flake de F-059 esta vez.

## Salida de `init.sh` (T15)

`bash harness/init.sh` (2026-12-17, sobre `28c869c`, con el `.env` que copió el humano), **exit 0**:

```
[OK] Existe .env (no versionado)
7255 passed, 47 skipped, 1 warning in 2250.77s (0:37:30)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: 100.0% de 26 líneas cambiadas cubiertas (26/26, umbral 90% (del nivel critico), nivel critico; diff desde 7046ba23fc, merge-base con dev)
[OK] PUERTA TAMAÑO: F-013 dentro de los topes (requirements 82/150, design 175/250, impl 179/220)
[OK] PUERTA CARRIL: N/A (F-013 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
[OK] Rama actual: feature/F-013-sql-read-timeout
```

Una pasada previa (2026-12-17, sobre `611ea8c`) salió **roja por un flake de carga ajeno a F-013**:
`tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`FileNotFoundError` de `nieto.pid`: el
servicio de prueba tiene 3 s para arrancar un nieto y la máquina iba cargada; `1 failed, 6260 passed` y `-x`). Reejecutado
aislado tres veces: `98 passed` las tres. F-013 no toca ni ese test ni `harness/e2e.py` (`git diff 7046ba2` vacío).

## Mutación (T10)

`python -m harness.mutacion --feature F-013 --rama feature/F-013-sql-read-timeout --workers 1 --con-seleccion --timeout 3600
--salida progress/mutacion_F-013.md` → exit 0. Detalle en `progress/mutacion_F-013.md` (+ `.json`), commit `28c869c`.

- `--timeout 3600` (autorizado por el líder): sin él la línea base tiene `120 × 5 × 1 = 600 s` y la suite limpia tardaba
  ~30-50 min con la máquina compartida (la vez anterior, exit 3). No uso 1800 porque un superviviente se revalida con la
  suite entera y esta podía rozar ese reloj. `rigor.json` sin tocar. Línea base medida: 1904,9 s, en verde.
- La selección de tests se **degradó** sola (el mapa bajo coverage no salió verde, código 1, probablemente el mismo flake
  de F-059): todo se juzgó con la suite entera, sin poda. Más lento, mismo veredicto.
- 14 mutantes generados → 6 candidatos (uno por línea) → campaña completa (6 ≤ suelo 100 del nivel). **6 muertos, 0
  supervivientes, 0 timeouts**, criterio `codigo_1` y `fiable: true` en el estado: los muertos son tests que fallan (exit 1),
  no un exit 5 ni una colección rota.
- Ficheros sin mutantes (`domain/models/sql_models.py`, `domain/ports/sql_repository.py`): declaraciones escritas en el informe
  (clase sin operadores mutables cubierta por R11/R12/R13; docstring del puerto). Ningún `PENDIENTE`.
- No hubo supervivientes que matar: ningún test nuevo, nada que restaurar (`--estado`: sin campaña; árbol limpio).

## Pendiente

- **T11** N/A para el datamart (decisión del humano); queda la parte de proformas (60 s) si el líder la quiere.
- **T12, T13** MANUAL tras el despliegue (el humano). **T14**: reviewer, la lanza el líder.
- Aviso a mcp-sigrid (Fermín) del contrato del 504 y de que en el techo verá el 504 del balanceador: lo decide el líder.
- Push de la rama: lo hace el humano (`azure-apps` ya está subido).
- Cabeceras de `tasks.md` y `requirements.md` ya corregidas («D1-D5 decididas», commit `9d49d6b`).

## Evidencias

| Evidencia | Valor real |
|---|---|
| Tests ejecutados | **7256 passed, 47 skipped** (`init.sh` del ciclo 2, exit 0; antes 7255); de F-013: 63 en `test_f013_*` |
| Cobertura de líneas cambiadas | **100,0 %** (26/26), umbral 90 % del nivel `critico` |
| Mutantes generados / supervivientes | **14 generados, 6 evaluados (uno por línea, campaña completa), 6 muertos, 0 supervivientes**, 0 timeouts |
| Tiempo de la suite | 2250,77 s (37 min 31 s) con coverage en `init.sh`; línea base de la campaña 1904,9 s; campaña 8802,8 s |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |
