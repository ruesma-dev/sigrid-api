# F-026 · Informe del implementer (`critico`)

Rama `feature/F-026-planificacion-valorada`, spec v6.1 (aprobada el 2026-12-09). Hechas T0b (M117), T1-T16, T18 y, en el
**ciclo 1** (abajo), T23-T27, un commit por tarea, y T17 (**pasada de campaña**, abajo). **Pendientes:** T19-T20 (manuales
del humano), T21 (reviewer de evidencias) y T22.

## Hecho

`POST /api/sigrid/planificacion`: la planificación valorada de la fase 0 de una obra en un ámbito (COSTE 3 o VENTA 7), con las
seis operaciones de design §7 en su orden (mover, calcular S y d, ampliar, paquetes, alargar, editar), conversión
`porcentaje`/`importe` en `Decimal`, texto de N posiciones, avisos (R15, R16, R19), previa solo de lectura y escritura en una
transacción con applocks, relectura bajo `UPDLOCK, HOLDLOCK`, `UPDATE` por bloques, `log` y relectura antes del COMMIT. Llave
propia `SIGRID_PLANIFICACION_WRITE_ENABLED`, **cerrada por defecto**. Ninguna escritura contra Sigrid en este trabajo.

## Ficheros

| Fichero | Qué | Commit |
|---|---|---|
| `config/settings.py`, `local.settings.sample.json` | `SIGRID_PLANIFICACION_WRITE_ENABLED` (false) y `_MAX_PARTIDAS` (8.000) | T1 `2df012b` |
| `domain/models/planificacion_models.py` | Petición, `MesIn`…`CabeceraIn`, códigos, `PlanificacionError` | T2 `b6ad09c` |
| `application/use_cases/planificacion_statements.py` | Puro: SQL `LP1`-`LP5`/`EP1`-`EP7`, resolución, plan, conversión, texto, avisos, bloques, `log` | T3-T12 |
| `application/use_cases/update_planificacion_use_case.py` | Orden de §6, `calcular`, `respuesta`, transacción | T13 `33fd6a3`, T14 `ec76f29` |
| `function_app.py` | Ruta, `_exigir_escritura_de_planificacion`, `_respuesta_planificacion_error` | T15 `d5dad27` |
| `tests/test_f026_{settings,models,statements,paquetes,cabecera,oraculo,use_case,transaccion,route}.py` | 468 tests | por tarea |
| `tests/f026_dobles.py`, `tests/f026_oraculo_datamart.py` | ERP doble; copia literal de `explotar_planif` (F-157, `e90e42e`) | T13, T10 `5d1e043` |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa), `verificacion_manual.md`, `progress/current.md` | Documentación y T19-T20 | T18 `437c424` |
| `azure-apps`: `sigrid_api.md` §4, §7.6, §8 (tabla), §8.13, §10; `sigrid_conocimiento/presupuesto.yaml` `S-PRE-PLANIF-*` | Ecosistema | `0acccac` (sin push) |

Commits de la rama, uno por tarea: `git log --oneline 8431961..feature/F-026-planificacion-valorada`.

## Decisiones de diseño (detalle en `progress/current.md`)

1. **`.env.example` no existe** en el repositorio (F-020 tampoco): ajustes en `settings.py` y `local.settings.sample.json`.
2. `hora_local_de_madrid` se importa de `concepto_grafico_statements`, donde está definida (design §2 cita la reexportación).
3. Paso 4: los `0` finales más allá de N se quitan con la N del paso 4 (lo que dan el ejemplo D y R11g; la tabla lo pinta en 5).
4. R7 cuenta las partidas **nombradas**; los capítulos no. `paquetes n` del `log` = paquetes que se movieron (d ≠ 0).
5. Miembros de un paquete = sus partidas con fila; solo se desplazan las que tienen reparto. `filas_desplazadas` = no editadas
   cuyo texto cambia. Lo no numérico de una cadena cuenta como reparto. Vaciar no da `reparto_no_suma_total`.
6. `sin_cambios` con `commit: true` no abre transacción; si aparece dentro, ROLLBACK sin `log` (excepción interna).
7. **Relectura del `log`** (R25): enteros como `int` y textos sin espacios de cola (una columna `char` rellena; `hor` puede
   llegar como `Decimal`). Sin eso, una relectura exacta revertiría siempre en producción. `planif` y cabecera: letra a letra.
8. R27/R28: los mensajes no repiten `usu`, `cod_obra` ni `database`; el 500 solo lleva el tipo (`# noqa: BLE001` justificado).
9. `planificacion_modificada` también si cambia el conjunto de filas de un paquete o de una editada.

## Fase RED (trazas reales)

Comando: `.venv/Scripts/python -m pytest <fichero> -q -p no:cacheprovider`, antes del código de cada tarea. T7, T8, T9 y T12
se reprodujeron con los tests de su commit contra el código del commit anterior (worktree aparte): la traza guardada no
conservaba la línea `E`.

```text
T1  tests/test_f026_settings.py   E KeyError: 'SIGRID_PLANIFICACION_WRITE_ENABLED'  →  5 failed
T2  tests/test_f026_models.py     E ModuleNotFoundError: No module named 'domain.models.planificacion_models'
T3  tests/test_f026_statements.py E ModuleNotFoundError: No module named 'application.use_cases.planificacion_statements'
T4  tests/test_f026_paquetes.py   E ImportError: cannot import name 'MAX_CANDIDATOS' from '...planificacion_statements'
T5  tests/test_f026_statements.py E ImportError: cannot import name 'Cabecera' from '...planificacion_statements'
T6  tests/test_f026_cabecera.py   E ImportError: cannot import name 'MAX_PERIODOS' from '...planificacion_statements'
T7  (65f4462^)                    E ImportError: cannot import name 'decimal_de_sigrid' ...  1 error in 4.07s
T8  (10510e3^)                    E ImportError: cannot import name 'TOLERANCIA_IMPORTE' ... 1 error in 3.67s
T9  (3b2c965^)                    E ImportError: cannot import name 'formato_numero' ...     1 error in 3.38s
T12 (6b3419b^)                    E ImportError: cannot import name 'MAX_FILAS_POR_UPDATE' ... 1 error in 4.61s
T13 tests/test_f026_use_case.py   E ModuleNotFoundError: No module named 'application.use_cases.update_planificacion_use_case'
T14 tests/test_f026_transaccion.py   36 × E NotImplementedError  →  36 failed, 2 passed in 5.97s
T15 tests/test_f026_route.py      28 × E AttributeError: <module 'function_app'> has no attribute 'UpdatePlanificacionUseCase'
                                  →  28 failed in 5.78s
```

**T10 (oráculo) y T11** prueban código de tareas anteriores (`lectura_datamart` de T8, `desplazar` de T6, `tiene_reparto` de
T5, el redondeo de T8): su RED es **romper a propósito** ese código en un worktree y ver que caen.

```text
T10: lectura_datamart lee todo no positivo como 0 y desplazar atrás quita del final
     → 15 failed, 39 passed in 1.86s (p. ej. test_f026_r16_lectura_datamart_coincide_con_el_oraculo[0|0|0|1|0|0|0|0]:
       {8: Decimal('0')} != {8: Decimal('1.000000')}; test_f026_r18_un_paquete_se_lee_igual_d_meses_despues[202606-miembros1])
T11: _peor_redondeo nunca avisa y tiene_reparto = bool(texto)
     → 6 failed, 8 passed (test_f026_r19_partida_de_mas_de_2_millones_avisa, test_f026_r19_el_peor_mes_y_negativos,
       test_f026_r20_tiene_reparto[0-False], [0|0|0-False], [0.0|0|0.00-False], [0||0-False])
```

Verde después de cada tarea: ver «Evidencias».

## Tests por requisito (resumen)

| Requisitos | Fichero |
|---|---|
| R1, R2, R27 (400 sin eco), R4 (llave propia), R5 vía ruta, R28 (trazas de la ruta) | `test_f026_route.py` |
| R2 (forma de la petición), códigos | `test_f026_models.py` |
| R4, R7, R29 (ajustes y muestra) | `test_f026_settings.py` |
| R12 (resolución, ambiguos, repetidas, sin fila, capítulos) | `test_f026_paquetes.py` |
| R11, R11b-R11g, R11e (ejemplos A-G de design §7 literales) | `test_f026_cabecera.py` |
| R13-R17, R19, R20, R23-R24 (SQL, conversión, texto, avisos, bloques, `log`) | `test_f026_statements.py` |
| R16, R18 contra el oráculo (casos fijos, cadenas de M110/M116/M117 y 2.600 aleatorios con semilla) | `test_f026_oraculo.py` |
| R3, R5-R21, R26, R28 en previa (orden, cada operación, ejemplo combinado de §6, idempotencia) | `test_f026_use_case.py` |
| R21-R25, R28 (applocks, R22 campo a campo, bloques, `log`, relectura, colisión) | `test_f026_transaccion.py` |

## Salida de `bash harness/init.sh`

Cierre de T16 (`12b9fb3`, 2026-12-09): **ENTORNO LISTO**, `7134 passed, 47 skipped` (2547 s), `PUERTA COBERTURA` 100,0 %
(970/970). Ciclo 1 (`d11f4f1`): la primera cayó solo en `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`nieto.pid`,
tiempos del arnés: 1 failed, 6176 passed); repetida una vez, **ENTORNO LISTO**: `7171 passed, 47 skipped` (2065 s), 100,0 %
(976/976), impl 197/220. Los ficheros nuevos y tocados de F-026 pasan `ruff` limpios.

**Pasada de campaña** (tal cual, sin `PYTEST_ADDOPTS`, sobre `63f314d`, 2026-12-15): **ENTORNO LISTO**, exit 0 a la primera:
`7193 passed, 47 skipped in 1892.33s`; `PUERTA COBERTURA` 100,0 % (976/976); `PUERTA TAMAÑO` 150/150, 250/250, impl 217/220;
`CARRIL` y `CAPA E2E` N/A; ruff 114 avisos (los de siempre).

## Verificaciones MANUAL pendientes

Comandos exactos, sin secretos, en `specs/F-026-planificacion-valorada/verificacion_manual.md`:
- **T19** (humano, tras desplegar con la llave cerrada): App Settings releídas; 13 previas en una obra planificada real
  (0726): cada operación, combinada, `ambito` `[3, 7]`, suma ≠ 100 %, `partida_ambigua`, `planificacion_no_creada` (0727
  VENTA); cabecera y cadenas iguales antes y después; textos cotejados con `explotar_planif`.
- **T20** (humano, grabación autorizada expresamente en OBRA PRUEBA 5): copia previa fuera del repositorio, `commit:true`
  que además alarga, relectura, rejilla del escritorio, `sin_cambios` al repetir, `log`, duración, `stg.plan_mensual_fase0`
  tras el fin de semana y **restauración** (por `sql/write` si sus prefijos lo admiten, o desde el escritorio: la API nunca
  acorta `planif`).

## Fuera de alcance y riesgos para el reviewer

- No crea la planificación, partidas ni filas (D4, F-023). No toca `infrastructure/security/`, el puerto ni el adaptador.
- `function_app.py` y `config/settings.py` traían avisos de ruff previos (I001, BLE001/RUF010 de otra ruta, S110/BLE001 en
  settings): no son de esta feature y no se tocan.
- La relectura tolerante del `log` (decisión 7) es una lectura de R25 («letra a letra»): la confirma o la corrige T20.
- `test_f026_compila_el_payload.py`, `test_f026_informe.py`, `test_f026_operadores.py` y `test_f026_textos.py` son de una
  F-026 anterior del arnés (otro dominio), no de esta feature.

## Documento del ecosistema

`azure-apps` (repositorio del ecosistema de `CLAUDE.md`): `git pull --rebase` sin conflicto («up to date»), commit aparte
`0acccac86b1d6b33f0be3d60da95e823dec599ce` con `sigrid_api.md` (§4 dos ajustes, §7.6 fila, §8 tabla, §8.13 nueva con las seis
operaciones, su orden y ejemplos, §10 consumidor previsto) y `sigrid_conocimiento/presupuesto.yaml` (`S-PRE-PLANIF-ACUMULADO`,
`-CABECERA` y `-ESCRIBIR` con M116 y M117; YAML validado). **Sin push**: lo hace el humano (`git -C ../azure-apps pull` y
después `push`). `datamart_*.yaml` sin tocar.

## Ciclo 1 (CHANGES_REQUESTED de los cuatro reviewers, spec v6.1)

| Qué | Cambio | Commit |
|---|---|---|
| T23 · D13 (b) | `plan_de_cabecera` paso 1: con `mover`, un mes editado (`valor` ≠ 0) o un `nuevo_inicio` antes de `inicio.mes` → `mes_antes_del_inicio` (también con `mover` al mismo mes), sin escribir ni abrir transacción; código nuevo en `CODIGOS_PLANIFICACION` | `5eca6c3` |
| T24 · D16 (b) | `plan_de_cabecera(..., filas_editadas=)`: S y el desplazamiento solo con las partidas no editadas; todas editadas o sin reparto → `paquete_sin_reparto` | `2257c9f` |
| T25 · R21 | `test_f026_r21_cada_ejemplo_confirmado_dos_veces_...` (A, deshacer A, B, C, D, par de E, F, G, G con d 0, paquete con editada, §6) y E en una petición dos veces | `14d9e52` |
| T26 · O1-O4, R26 | `partidas_no_enviadas`/`no_enviadas_con_reparto` solo `tip` 1 (O3); tests de O1, O2, `paquetes n` y R26 entero (verificación H1) | `5ddc1fd` |
| Escritura H1-H2 | `EP7_LOG` relee las 14 columnas (`res`; `err` es `text`: CAST); `_normalizado` no trunca un no entero | `3852aae` |
| T27 y verificación H2-H4 | `verificacion_manual.md` sin `jq` (Python del `.venv`, probado con datos falsos), previas dos veces, E y G en T19, T20 con lectura, ensayo `max_affected_rows` 1 y grabación con tope exacto; `ARCHITECTURE.md`; `current.md` | `3a888be` |
| Ecosistema H1-H4 + v6.1 | `azure-apps` `4a238a5` (commit aparte, sin push, tras `pull --rebase` sin conflicto): §8.13 con tabla de 8 avisos, límites de formato, ejemplos con `cabecera`, E y G, idempotencia, cifras O1-O3, `mes_antes_del_inicio`; `S-PRE-PLANIF-ESCRIBIR` enlaza §8.13, sin el contrato, motivo corregido (YAML validado). `datamart_*.yaml` sin tocar | `4a238a5` |

Decisión: «mes editado» de R11f = mes con `valor` ≠ 0 (criterio de R11/R11d; un 0 fuera de 1..N no cambia nada). El test del
oráculo «mover, ampliar y paquetes» combinaba `mover` con un paquete antes del inicio (ya rechazo): se parte en mover + paquetes
después y ampliar + paquetes antes. Escritura H3 (tildes del `log` en la relectura) y H4 (escritorio abierto tras `ampliar`, D8)
quedan como avisos en T20 de `verificacion_manual.md` (pasos 4 y 6) y para el resumen al humano.

**Fase RED** (`.venv/Scripts/python -m pytest <ficheros> -q -p no:cacheprovider`, contra el código de antes de cada cambio):

```text
T25 (contra v6, 761aa04) tests/test_f026_transaccion.py -k r21
  [G]        AssertionError: (1, {'acciones': ['alargada'], ... 'periodos_anteriores': 12 ...}) 'actualizado' == 'sin_cambios'
  [G_d0]     AssertionError: (1, {... 'periodos_anteriores': 10 ...}, [... 'planificacion_alargada' ... 'periodos': 15}])
  [par_editado_dentro] AssertionError: (1, {...}, [{'codigo': 'paquete_movido', 'inicio_anterior': 202605, 'inicio': 202607 ...
  ejemplo_e_da_el_mismo_rechazo   Failed: DID NOT RAISE PlanificacionError
  ejemplos_e_y_g_dejan_lo_del_diseno   assert [[77, 1, 0, 20260401, 12]] == [[77, 1, 0, 20260401, 10]]
  → 5 failed, 11 passed
T23 tests/test_f026_cabecera.py tests/test_f026_use_case.py -k "r11f or r11d"
  6 × [ejemplo_e|una_de_dos|paquete|paquete_sin_reparto|atras|mismo_mes] Failed: DID NOT RAISE PlanificacionError
  use_case [False]/[True]/paquete: DID NOT RAISE; con commit, AssertionError: La previa no abre transaccion → 9 failed, 16 passed
T24 tests/test_f026_use_case.py -k r11g
  g_capitulo_adelante: {'inicio_anterior': 202608, 'inicio': 202612, 'meses': 4, ...} != {... 202610 ... 'meses': 2 ...}
  g_con_202610: [(202608, 2)] == [(202610, 0)];  todas_editadas: 'paquete_movido' ... != 'paquete_sin_reparto' → 3 failed
T26 tests/test_f026_use_case.py   (6, 5) == (5, 4); (2, 4, 3) == (2, 3, 2); (3, 2, 1) == (3, 1, 0); (5, 5, 0) == (4, 4, 0)
  → 4 failed, 51 passed
H1-H2 tests/test_f026_transaccion.py -k todas_sus_columnas  [res|err_numero|err_texto|hor_no_entero|fec_no_entero]
  5 × Failed: DID NOT RAISE PlanificacionError → 5 failed
```

R26 (verificación H1) prueba código ya correcto: su RED es la rotura. Con el test nuevo, B16 (sin `obra`) → 1 failed, B22 (sin
`ambito`) → 1 failed, B26 (`indice` 0) → 2 failed (antes, 468 passed con las tres).

## Pasada de campaña (T17, 2026-12-14/15)

**Retoques previos a la campaña** (ya en git, del ciclo 1 del código): `3ccf48b` (orden de las columnas de `EP7_LOG`, O1),
`eddce84` (R21 como propiedad: 200 peticiones al azar, semilla fija, O3), `5b761b7` (spec: «mes editado» = `valor` ≠ 0 y el
rechazo de D13 (b) también con mover al mismo mes), `aec1f94` (`verificacion_manual.md`) y `azure-apps` `646c5b8` (sin push).

**Campaña** (la lanzó el líder, `31e0268`, HEAD medido `aec1f94`): `PYTEST_ADDOPTS="--ignore-glob=*test_[!f]*.py
--ignore-glob=*test_f[!0]*.py --ignore-glob=*test_f0[!2]*.py --ignore-glob=*test_f02[!6]*.py" .venv/Scripts/python -m
harness.mutacion --feature F-026 --workers 1 --con-seleccion --timeout 900`. Solo los `test_f026_*` (649): con la suite
entera, `tests/test_cache_suites_init_sh.py` caía con la máquina cargada y tumbaba la base o el mapa (dos intentos), a ~12
min por mutante. El filtro solo puede dar supervivientes de más, nunca muertos falsos. 660 generados, 323 candidatos, 194
evaluados (60 %, semilla 20261030): **169 muertos, 25 supervivientes**, 0 timeouts.

**Los 25, reproducidos a mano** en un worktree desechable (`test_f026_*`: los 25 exit 0, `646 passed`); análisis de cada uno en
`progress/mutacion_F-026.md`. **18 huecos reales**, muertos con `tests/test_f026_mutacion.py` (20 tests, `7c7bc33`), cada uno
con su RED sobre el mutante (`1 failed`, traza en su análisis): `frozen` de los cinco dataclass de lo leído (:186, :197, :217,
caso de uso :68, :78), `capitulo` 0 (:315), precisión 40/40/60 en sus bordes (:688, :874, :896), `vacia` (:729), posición
ausente = 0 (:854), `ensure_ascii` de la traza (:261), `padide` NULL (:569) y la petición (`partida` 1, `capitulo` estricto,
`codigo_capitulo` y `database` de un carácter, `fin` 0). **7 equivalentes** medidos con
`progress/mutacion_F-026_diferencial.py` (mutante en memoria, semilla 20261215, 720.000 casos, 0 diferencias dentro del
dominio): estrictos :364, :679, :863 y modelos :204; por invariante del modelo :303 (`partida` > 0), :632 (`nuevo_inicio`
AAAAMM; sus 52 diferencias son todas fuera de dominio) y modelos :205 (`fin` AAAAMM). **Necesitan la aceptación escrita del
humano** (nivel crítico): hasta entonces T17 sigue sin marcar en `tasks.md`. Ningún cambio de producción ni código muerto.

**Los 7 juntos, suite entera** (worktree desechable, sin `PYTEST_ADDOPTS`): `1 failed, 7192 passed, 47 skipped in 2454.79s`;
el rojo es del arnés, `test_f059_plantillas.py::test_f059_r19_pytest_no_colecta_nada_del_payload` (colecta desde el temp y
se cruzó con el `mutacion_F-999_*` de otra campaña), y **sin mutantes también cae** (`1 failed, 10 passed`, `TimeoutExpired`).

**Incremental** (la orden de arriba con `--rama feature/F-026-planificacion-valorada --incremental`, en un worktree desechable
de `fd4ded1`, 669 tests): 25 reevaluados (18 mueren; 7 siguen vivos, revalidados), 17 muertos de control (salen muertos
los 17) y 152 reutilizados → **194 evaluados, 187 muertos, 7 supervivientes**, 0 timeouts, 2294,3 s; los 7 análisis traídos,
y los de los 18 muertos, en un anexo de `progress/mutacion_F-026.md`.

## Evidencias

| Evidencia | Valor medido |
|---|---|
| Tests de F-026 | **525** con los 20 de `test_f026_mutacion.py` (T17); **505** en verde tras el ciclo 1 (settings 5, models 100, statements 128, paquetes 15, cabecera 58, oráculo 55, use_case 55, transaccion 61, route 28; antes 468), sin red ni BBDD |
| Suite completa | T17: 7193 passed, 47 skipped, 0 failed. Ciclo 1: 7171 passed, 47 skipped, 0 failed (antes 7134) |
| Cobertura de las líneas cambiadas | **100,0 %** (ciclo 1: 976/976; antes 970/970; umbral 90 % del nivel crítico). Módulos nuevos al 100 % con solo los tests de F-026 (`coverage run`) |
| Tiempo de la suite | T17: 1892,33 s con cobertura. Ciclo 1: 2065,32 s (0:34:25) con medición de cobertura (antes 2547,18 s); los tests de F-026 solos, ~50 s |
| Mutación (T17) | 660 generados, 194 evaluados (60 % de 323, semilla 20261030): **187 muertos, 7 supervivientes equivalentes** (análisis y diferencial en `progress/mutacion_F-026.md`), 0 timeouts; **1 worker**, 2294,3 s la incremental (base 159,2 s, media 54,6 s), 5063,7 s la primera. Solo `test_f026_*` (`PYTEST_ADDOPTS`, ver «Pasada de campaña») |
| Capa e2e | N/A (línea `CAPA E2E` de `init.sh`: sin `harness/servicios.json`) |
