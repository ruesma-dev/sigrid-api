Revisión completa (pasada 1, principal) · encargo 3 de 4 · HEAD `be2acb1` · bloques C1, C2, C4, C4 bis (salvo mutación) y C5

# F-026 · Revisión: verificación, estado y cierre

**Veredicto parcial: CHANGES_REQUESTED** (1 hallazgo medio y 3 bajos, abajo). Lo demás de estos bloques, en verde.

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (escribe en producción, Sigrid; contrato público nuevo).
Exige fase RED, cobertura ≥ 90 % de las líneas cambiadas, mutación exigida (pasada de campaña) y MANUAL con su comando. Sin
`harness/rigor.local.json`: no hay capa local que vigilar.

**Qué se ejecutó y qué no.** Por el encargo, **ni `bash harness/init.sh` ni la suite completa ni nada contra Sigrid**. Sí: los 9
ficheros de tests de F-026, `coverage` solo con ellos, `harness.cobertura --cov`, `harness.tamano`, `harness/backlog.py --comprobar`
y un worktree desechable en el scratchpad (ya borrado; `git worktree list` y `git status` limpios salvo los informes de los otros encargos).

## Evidencias de `impl_F-026.md`: contrastadas

| Evidencia | Declarada | Medida aquí | |
|---|---|---|---|
| Tests de F-026 | 468 (5/100/128/15/48/54/48/42/28) | **468 passed** en 12,5 s, mismos conteos por fichero | [x] |
| Cobertura de lo cambiado | 970/970 desde `8431961` | **970/970** con SOLO los tests de F-026 (los tres módulos nuevos al 100 %) | [x] |
| Tamaños | 150/150, 243/250, 131/220 | 150/150, 243/250, **154/220** | obs. 1 |
| Suite completa | 7134 passed, 47 skipped | no ejecutable aquí; desde `12b9fb3` (donde corrió) solo cambian `impl`, `tasks`, `BACKLOG` y `features.json` | ver C1 |
| Commits por tarea | T1-T16, T18 | `git log dev..HEAD`: uno por tarea (+ estilo de T7) | [x] |

## Fase RED reproducida (tests del commit de la tarea contra el código del commit anterior)

| Tarea | Declarado | Reproducido | |
|---|---|---|---|
| T6 (`7b5a82d` vs `da79b77`) | `ImportError: MAX_PERIODOS` | idéntico; con el código de T6, 48 passed | [x] |
| T10 (rotura en `5d1e043`) | 15 failed, 39 passed | **15 failed, 39 passed**, con los mismos parámetros que cita | [x] |
| T13 (`33fd6a3` vs `6b3419b`) | `ModuleNotFoundError ...update_planificacion_use_case` | idéntico | [x] |
| T14 (`ec76f29` vs `33fd6a3`) | 36 × `NotImplementedError`: 36 failed, 2 passed | 38 × `NotImplementedError`: **38 failed, 2 passed**; con T14, 40 passed | obs. 2 |
| T15 (`d5dad27` vs `ec76f29`) | 28 × `AttributeError ... UpdatePlanificacionUseCase` | idéntico, 28 failed | [x] |

Casi todos los RED son errores de colección: prueban el orden test → código, no que cada test discrimine. Eso lo cubren las roturas.

## Roturas deliberadas (copia en el scratchpad, una a una, contra los 9 ficheros de F-026)

| Rotura | Req. | Caen |
|---|---|---|
| B1 `desplazar` atrás quita del final · B2 `lectura_datamart` lee todo no positivo como 0 | R11g, R16, R18 | 15 · 17 |
| B3 ampliar no desplaza ninguna cadena · B3b desplaza d − 1 | R11d, R20 | 15 · 14 |
| B4 sin `1` exacto en tolerancia · B5 `total_de_partida` mitad al par | R15, R14 | 4 · 2 |
| B6 R22 sin mirar el `planif` de los miembros · B7 R25 sin releer cadenas · B15 applocks al revés | R22, R25 | 1 · 3 · 1 |
| B8 sin llave propia en la ruta · B8b en el caso de uso | R4, R5 | 1 · 1 |
| B9 sin `sin_cambios` · B10 bloques de 1.048 · B11 traza con el cuerpo · B12 `ide` del `log` = MAX + 2 | R21, R23, R28, R24 | 7 · 3 · 3 · 2 |
| B13 `blofaspla` no bloquea · B14 mover no avisa · B23 editada y en paquete = repetida | R9, R11f, R12 (D16 b) | 3 · 6 · 2 |
| B17-B21, B24, B25, B27: `partidas_enviadas`, `_sin_cambios`, `_cambiadas`, `sin_fila`, `editada`, `mes_final`, `codigo` | R26 | 1-5 cada una |
| **B16 sin `"obra"` · B22 sin `"ambito"` · B26 `paquetes[].indice` siempre 0** | **R26** | **0 (468 passed)** |

Oráculo (R18): `tests/f026_oraculo_datamart.py` es **copia literal** (diff vacío desde `from __future__`) de
`datamart-seg-anual/etl_sigrid/domain/planif.py` en `e90e42e`, que sigue siendo la última versión del fichero allí.

## Trazabilidad R1-R30 (C4)

Todo requisito tiene `test_f026_rN_*` salvo R30. Por requisito, el test o la rotura que lo prueba: R1-R2 `test_f026_models.py` (100)
y `..._r1_r2_r27_cuerpo_invalido_sin_eco`; R3 `..._r3_previa_lee_en_orden_y_no_abre_transaccion`; R4 B8; R5 B8b; R6
`..._r6_r8_r10_lecturas_con_sus_parametros`; R7 `..._r7_demasiadas_partidas_cuenta_las_nombradas_aun_en_previa`; R8
`..._r8_obra_no_encontrada_con_ninguna_o_varias`; R9 B13; R10-R11b `..._r10_r11b_fila_del_ambito`; R11 `..._r11_los_seis_pasos_en_orden_...`;
R11c `..._r11c_ejemplo_c_...`; R11d B3; R11e `..._r11e_periodos_fuera_de_rango` (120 sí, 121 no); R11f B14; R11g B1; R12 B23; R13
`..._r13_porcentaje_del_ejemplo_del_diseno`; R14 B5; R15 B4; R16 B2; R17 `..._r17_formato_numero`; R18 oráculo; R19
`..._r19_partida_de_mas_de_2_millones_avisa`; R20 `..._r20_tiene_reparto`; R21 B9; R22 B6, B15; R23 B10; R24 B12; R25 B7; **R26 parcial
(H1)**; R27 `..._r27_el_error_de_dominio_solo_admite_sus_codigos`; R28 B11; R29 `..._r29_los_dos_ajustes_arrancan_ausentes_y_cerrados`;
**R30** sin test, verificado leyendo (obs. 3).

## Checkpoints

- **C1** · [ ] `ARNES_SIN_CACHE=1 bash harness/init.sh` exit 0: **no verificado en este encargo** (prohibido). Evidencia del
  implementer: exit 0 sobre `12b9fb3` más el borrador de `impl`; sin código posterior. Lo cierra quien ejecute el portero.
  [x] Existen `CLAUDE.md`, `features.json`, `specs/SPECS.md`, `current.md`, `history.md`, `ARCHITECTURE.md`, `CONVENTIONS.md`.
- **C2** · [x] una sola activa (1 `in_review`, 17 `done`, 9 `pending`) · [x] comprometida por el humano (`e068e84`) · [x] rama
  `feature/F-026-planificacion-valorada` · **[ ] `current.md` coherente** (H4) · [x] las 17 `done` están en `history.md`.
- **C4** · **[ ] cada requisito con un test que lo verifique de verdad**: R26 parcial (H1); R30 por revisión (obs. 3) · [x] sin red ni
  BBDD (repositorio doble; la ruta dobla `build_dependencies`; nada importa `pyodbc`, `requests` ni el adaptador) · [x] MANUAL T19-T20
  apuntadas en `current.md` a `verificacion_manual.md` con sus comandos (patrón de F-025) · [x] dobles contra el original: **no hay
  comprobación automática por barrido en este repositorio** (P1); cruce a mano: `Repositorio` solo declara métodos de
  `SqlServerRepository`; su `run_in_write_transaction(**kwargs)` es permisivo, pero `test_f026_r22_applocks_en_orden_y_ajustes_de_la_transaccion`
  fija por igualdad los cinco nombres reales; los 10 campos de `Ajustes` existen en `Settings` y son todos los que lee el código; el
  `Cursor` usa `execute`, `fetchall`, `fetchone` y `connection.timeout`, todos de pyodbc.
- **C4 bis** · [x] `rigor: critico` · [x] capa local N/A: no existe `rigor.local.json` · [x] fase RED con trazas reales, 5 tareas
  reproducidas (obs. 2) · [x] cobertura 100 % (970/970, umbral 90 %), reproducida · [x] «Evidencias» con tests, cobertura, tiempo y
  capa e2e · [x] capa e2e N/A: `CAPA E2E: N/A (sin harness/servicios.json)` y ningún requisito `(capa: e2e)` · **pendiente: pasada de
  evidencias** la mutación (totales, RM1-RM7, supervivientes y workers en «Evidencias»): T17 sin lanzar, por protocolo.
- **C5** · [x] `tasks.md`: T0-T16 y T18 `[x]` con su commit; T17, T19-T20 (MANUAL tras desplegar) y T21-T22 pendientes por fase (obs. 4)
  · [x] sin temporales: los ignorados nuevos son `.coverage` y `coverage.json` del portero · [x] `features.json` en `in_review` y
  `BACKLOG.md` al día (`backlog.py --comprobar` exit 0).

## `verificacion_manual.md` (T19-T20)

Sin secretos (barrido de GUID, IPs, correos, `password`, `code=`, `sig=`, `Bearer`, `azurewebsites`: nada; URL y claves por
entorno). Copias fuera del repositorio (`$TEMP/f026/`). **T20 trae copia previa (paso 1) y restauración (paso 11) con relectura y
`diff`.** El cotejo con el oráculo de §2 funciona tal cual (probado con `0|0.4|0.4|1|0`). Las consultas de §1 cumplen el guardia de
`sql/read` por forma (una sentencia `SELECT` parametrizada). Pegas: H2 y H3.

## Hallazgos

**H1 · MEDIA · R26 (contrato público) sin verificar en tres campos.** Quitar `"obra"` o `"ambito"` del dict de `respuesta()`
(`application/use_cases/update_planificacion_use_case.py:168-169`), o poner `"indice": 0` en cada paquete (`:190`), deja los 468 tests en
verde. Reproducción: aplicar una de las tres en una copia y pasar los 9 ficheros → `468 passed`. La app consume esa respuesta, y
borrar una clave no es un operador del mutador: la campaña de T17 puede no verlo.

**H2 · BAJA · `verificacion_manual.md` no se puede ejecutar aquí tal como está.** `planificar()` (§2, `| jq .`) y la comparación de §1
(`jq -c '.rows'`) usan `jq`, que no está en el PATH de Git Bash ni de PowerShell (`which jq` y `Get-Command jq`: nada).

**H3 · BAJA · T20 paso 11 (restaurar) sin ensayo previo.** No pide el ensayo con `max_affected_rows` 1 (ROLLBACK) antes de grabar,
que exige `CLAUDE.md` («primero en dry-run») y que se usó el 2026-11-30; confunde `ALLOWED_WRITE_PREFIXES` (la operación, `UPDATE`)
con las tablas; y no dice que la fila del `log` de la prueba se queda (nunca `DELETE`).

**H4 · BAJA · `progress/current.md` desfasado.** La cabecera de F-026 (línea 10) dice `in_progress` y `features.json`, `in_review`;
«Lo siguiente en el backlog» (163-166) dice «Ninguna activa» sin nombrar F-026; «Prompt para retomar» (208-213) no la menciona.

**Observaciones (no bloquean):** (1) `impl` 131/220 se midió sobre el borrador; el commiteado (`fa55a15`) tiene 154/220, dentro del
tope. (2) La traza RED de T14 es de una versión anterior del fichero (38 tests); el del commit tiene 40 y da 38 failed por la misma
causa. (3) R30 es documental: leídos `docs/ARCHITECTURE.md` (§`sigrid/planificacion`), el mapa de `CLAUDE.md` y `azure-apps` `0acccac`
(`sigrid_api.md` §4, §7.6, §8, §8.13, §10); mismo trato que F-020 R38; el fondo es de C3 quater (otro encargo). (4) El commit `12b9fb3`
«T16» añade tests de ramas sin cubrir; la compatibilidad de T16 (R29) la prueban los tests de T1 y la suite completa: etiqueta
imprecisa. (5) `tests/test_f026_{operadores,informe,textos,compila_el_payload}.py` son de una F-026 del arnés (`28c4330`, 1.10.1) con
nombres `test_f026_r1_…`: un `grep` de trazabilidad los cuenta como de esta feature, y `pytest tests/test_f026_*.py` da 607 passed.

## Cambios requeridos

1. **H1:** en `tests/test_f026_use_case.py`, `test_f026_r26_peticion_de_ejemplo_del_diseno_combinada` (o uno nuevo `test_f026_r26_…`):
   el conjunto exacto de claves de la respuesta y `r["obra"] == {"cod": COD_OBRA, "ide": OBRIDE}`, `r["ambito"] == 3` y
   `[p["indice"] for p in r["paquetes"]] == [0, 1]`. B16, B22 y B26 tienen que caer.
2. **H2:** cambiar `jq` en `verificacion_manual.md` por un `python -c` con `json` (el venv ya está) o declarar la dependencia con su
   orden de instalación antes de §1.
3. **H3:** en T20 paso 11, ensayo por `sql/write` con `max_affected_rows: 1` (debe revertir y decir cuántas filas tocaría) y luego la
   grabación con el tope exacto; «si `UPDATE` está en `ALLOWED_WRITE_PREFIXES`»; y anotar que la fila del `log` se queda.
4. **H4:** poner al día `progress/current.md`: F-026 en `in_review`, en «Lo siguiente en el backlog» y en «Prompt para retomar».

## Automejora (propuestas, no aplicadas)

- **P1 (`CHECKPOINTS.md` C4, a `arnes-base`):** el punto de los dobles exige una comprobación automática por barrido que este
  repositorio no tiene: o se instala (un test que recorra `tests/*_dobles.py` y cruce firmas con la clase imitada) o el punto dice qué
  vale mientras falte. Hoy solo cabe el cruce a mano.
- **P2 (`reviewer.md`):** en respuestas de contrato público, una rotura obligada «quitar una clave del dict de respuesta», que el
  mutador no genera (B16, B22 y B26 sobrevivieron con cobertura del 100 %).
- **P3 (arnés):** los ids de feature del arnés (`test_f026_*` de la 1.10.1) chocan con los del proyecto: prefijo propio para sus tests.
