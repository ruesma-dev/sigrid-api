# F-026 · Informe del implementer (`critico`)

Rama `feature/F-026-planificacion-valorada`, spec v6 (aprobada el 2026-12-09). Hechas T0b (M117) y T1-T16 y T18, un commit
por tarea. **Pendientes:** T17 (mutación, en la pasada de campaña), T19-T20 (manuales del humano), T21 (reviewer) y T22.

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

Commits de la rama: `2df012b` T1, `b6ad09c` T2, `fa1c2fc` T3, `d2e6712` T4, `da79b77` T5, `7b5a82d` T6, `65f4462` T7 (+ estilo
`031665a`), `10510e3` T8, `3b2c965` T9, `5d1e043` T10, `59672e0` T11, `6b3419b` T12, `33fd6a3` T13, `ec76f29` T14, `d5dad27`
T15, `437c424` T18, `12b9fb3` T16 (tests de las últimas ramas sin cubrir).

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

`bash harness/init.sh` (tal cual, 2026-12-09, tras el commit `12b9fb3`): **ENTORNO LISTO**, exit 0.

```text
7134 passed, 47 skipped, 1 warning in 2547.18s (0:42:27)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: 100.0% de 970 líneas cambiadas cubiertas (970/970, umbral 90% (del nivel critico), nivel critico;
     diff desde 8431961d16, merge-base con dev)
[OK] PUERTA TAMAÑO: F-026 dentro de los topes (requirements 150/150, design 243/250, impl 131/220)
[OK] PUERTA CARRIL: N/A (F-026 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
[OK] Rama actual: feature/F-026-planificacion-valorada
[AVISO] ruff: 114 avisos (deuda previa, no bloquea)
```

La ejecución de precondición (al empezar) dio rojo solo por `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`
(`FileNotFoundError` de `nieto.pid`, tiempos del arnés con la máquina cargada; la cobertura cayó en rojo porque pytest paró
ahí). Esta ejecución, la de cierre, pasa entera sin repetir nada. Los ficheros nuevos y tocados de F-026 pasan `ruff` limpios.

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

## Evidencias

| Evidencia | Valor medido |
|---|---|
| Tests de F-026 | **468** en verde (settings 5, models 100, statements 128, paquetes 15, cabecera 48, oráculo 54, use_case 48, transaccion 42, route 28), sin red ni BBDD |
| Suite completa | 7134 passed, 47 skipped, 0 failed |
| Cobertura de las líneas cambiadas | **100,0 %** (970/970; umbral 90 % del nivel crítico). Módulos nuevos al 100 % con solo los tests de F-026 (`coverage run`) |
| Tiempo de la suite | 2547,18 s (0:42:27) con medición de cobertura; los tests de F-026 solos, ~50 s |
| Mutación (T17) | **Pendiente de la pasada de campaña** (no se lanza al terminar, por protocolo): el líder relanza tras el APPROVED |
| Capa e2e | N/A (línea `CAPA E2E` de `init.sh`: sin `harness/servicios.json`) |
