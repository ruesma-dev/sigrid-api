# F-023 · Informe del implementer (`critico`)

Rama `feature/F-023-presupuesto-obra` (worktree `sigrid-api-F-023`), spec v5 aprobada el 2026-12-16. Tareas T1-T19 hechas, un
commit por tarea (`git log --oneline dev..HEAD`). T0, T20-T24: ver «Pendiente».

## Hecho

`POST /api/sigrid/presupuesto` crea y edita el presupuesto de la fase 0 de una obra en COSTE (3), CERTIFICACIÓN (5) o VENTA (7):
nodos `obrparpar` por `ide` o por código bajo un padre (`padre_ide`/`padre_codigo`/`padre_ref`), la fila `obrparpre` de cada
partida (medición, precio, `des` en 5 y 7 entera o por línea con `linea` + `huella`), filas vacías de cada partida nueva en los
otros ámbitos con cabecera abierta, y en COSTE `dncpro.can` al cambiar la medición. Previa por defecto; la escritura en una
transacción con applocks, plan rehecho bajo `UPDLOCK, HOLDLOCK`, `INSERT`/`UPDATE` por bloques, `log` el último y relectura.
Llave nueva `SIGRID_PRESUPUESTO_WRITE_ENABLED`, **cerrada por defecto**. Ninguna escritura contra Sigrid: solo lecturas por
`sql/read` para medir el esquema (con el `.env` del repo principal, sin copiarlo).

## Ficheros

- `config/settings.py`, `local.settings.sample.json`: 4 ajustes (llave `false`, 10.000 nodos, 2.000 filas, 120 s).
- `domain/models/presupuesto_models.py`: `PresupuestoRequest`, `NodoIn`, `LineaDesIn`, `PresupuestoError`, códigos.
- `application/use_cases/presupuesto_statements.py` (puro): SQL `LE1`-`LE8`, `EE_*`; obra y cabecera; resolución de nodos y
  niveles; nodos nuevos (`pos` + 128, herencia), filas vacías; edición de nodo; plan de fila; precio y avisos; `Plan` y topes;
  bloques; `construir_log`; `planificar`.
- `application/use_cases/presupuesto_textos.py` (puro): `des` (leer/escribir, huella, campo 4, %, altas, cambios por línea).
- `application/use_cases/presupuesto_compras.py` (puro): precio de COSTE y `dncpro.can` (R27, R28).
- `application/use_cases/update_presupuesto_use_case.py`: orquestación, lecturas paginadas, respuesta, traza, transacción.
- `function_app.py`: ruta `sigrid/presupuesto` (llave tras validar, 400 sin eco).
- Docs: `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa), `specs/F-023-presupuesto-obra/verificacion_manual.md` (T19),
  `progress/azure-apps_F-023.md` (texto listo para `azure-apps`, ver «Documento del ecosistema»), `progress/current.md`.
- Tests: `tests/f023_dobles.py` (ERP de mentira que reconoce cada SQL exacto y revierte en ROLLBACK),
  `tests/f023_oraculo_datamart.py` (copia literal del troceado del datamart, commit `de19e98`), y 14 ficheros
  `tests/test_f023_{settings,models,statements,resolver,estructura,edicion,des,fila,precio,compras,topes,use_case,transaccion,route}.py`.
  Ojo: `tests/test_f023_{bytecode,estado,no_versionados,textos,veredicto}.py` son de otra F-023 antigua del arnés: no son míos.

## Decisiones de diseño y desviaciones (justificadas)

1. **D5b (a) aplicada: T0 no está hecho** (es MANUAL, de escritorio). El contrato **no** lleva `medicion_desglose`;
   `desglose_existente` solo admite `borrar` (deja `med` NULL, `haymed` 0) y `dejar`. T8 reducida a eso; `texto_med`,
   `suma_med` y el aviso `desglose_con_titulos_sustituido` quedan para cuando T0 confirme el formato. Es la salida que la spec
   escribe para «si T0 no confirma».
2. T6 y T9 (formato de `des`, `pos`, herencia) se implementaron con lo medido en producción (formatos.md, PR7-PR9) **antes de
   T0**: T0 debe confirmarlos en el escritorio. El literal MO01 de formatos.md da la huella `171f4cd1bf2ea713` (test).
3. `.env.example` no existe en el repo: las claves nuevas van en `local.settings.sample.json`.
4. `presupuesto_statements` importa `decimal_de_sigrid` **y `tiene_reparto`** de `planificacion_statements` (design §2 solo
   nombraba el primero): reutilizar el «tiene reparto» de F-026 evita una segunda regla divergente.
5. R37 necesitó dos sentencias de relectura no listadas en design §8: `EE_RELEER_NODOS` y `EE_RELEER_COMPRAS` (solo `SELECT`).
6. `EE_MAX_*` devuelven `MAX(ide)` (no `+ 1`): el `+ 1` lo pone el caso de uso; `ide` consecutivos en el orden de los niveles.
7. Un fallo del applock de obra del repositorio llega como `ValueError("No se pudo obtener el bloqueo de aplicacion …")`: se
   traduce a `bloqueo_no_disponible` por ese prefijo (sin tocar el repositorio).
8. `obrparpar.haydes` de una partida nueva = 1 si su fila pedida lleva `des` no vacía; si no, 0.
9. Partida nueva sin `medicion` → `partida_sin_fila`; partida existente sin fila en el ámbito y con `medicion` → fila nueva.
10. Línea nueva sin `precio` → campo 3 `"0"`. La base de una línea `%` cuenta como 0 los importes no calculables.
11. `precio_compras` devuelve `None` si alguna línea tiene un `factip` desconocido: entonces se usa el precio de la app (R28).
12. Dentro de la transacción, los ámbitos por nodo (LE6) y naturalezas (LE7) se reutilizan de la previa; el resto se relee con
    bloqueo y el plan se rehace (nodo creado por otro → `existente`; línea cambiada → `linea_no_coincide`; cabecera cerrada →
    `fase_cerrada`; nada que hacer → `sin_cambios` sin `log`).
13. `tiempo_agotado` (R34): el reloj se mira antes de **cada** sentencia de la transacción, contado desde que llegó la petición.
14. Topes: `demasiados_nodos` antes de leer nada (también en previa); `demasiadas_filas` solo con `commit`, tras planificar.

## Tests por requisito (resumen; el detalle, en cada fichero)

- R1-R2, R39-R40 (contrato, 400 sin eco, traza): `test_f023_models.py` (101), `test_f023_route.py`, `test_f023_use_case.py::…r39…`.
- R3-R8 (previa, llaves, topes, `usu`, obra, cabecera): `test_f023_use_case.py`, `test_f023_topes.py`, `test_f023_statements.py`.
- R9-R13 (resolver, nodos nuevos, filas vacías): `test_f023_resolver.py`, `test_f023_estructura.py`.
- R11 (edición de nodo): `test_f023_edicion.py`. R14-R26 (fila y `des`): `test_f023_fila.py`, `test_f023_des.py` (con el oráculo
  del datamart). R27-R30 (compras, precio, avisos): `test_f023_compras.py`, `test_f023_precio.py`.
- R31-R37 (idempotencia y transacción): `test_f023_transaccion.py` (22) y `test_f023_route.py::test_f023_r31_cada_ejemplo_dos_veces`
  (A, B, C y D confirmados dos veces: `sin_cambios` sin otro `log`), con un caso F-026 + F-023 sobre el mismo `SIGRID_PLANIF_<obr.ide>`.

## Fase RED (trazas reales, comando y primera línea de error)

Cada test se escribió antes que su código; trazas tal cual salieron (`python -m pytest <fichero> -q -p no:cacheprovider`):

```
T1  tests/test_f023_settings.py   E AttributeError: 'Settings' object has no attribute 'sigrid_presupuesto_write_enabled'.
                                  E AttributeError: 'Settings' object has no attribute 'sigrid_presupuesto_max_nodos'
T2  tests/test_f023_models.py     E ModuleNotFoundError: No module named 'domain.models.presupuesto_models'
T3  tests/test_f023_statements.py E ModuleNotFoundError: No module named 'application.use_cases.presupuesto_statements'
T4  tests/test_f023_statements.py E ImportError: cannot import name 'Obra' from 'application.use_cases.presupuesto_statements'
T5  tests/test_f023_resolver.py   E ImportError: cannot import name 'MAX_CANDIDATOS' from '…presupuesto_statements'
T6  tests/test_f023_estructura.py E ImportError: cannot import name 'filas_vacias' from '…presupuesto_statements'
T7  tests/test_f023_edicion.py    E ImportError: cannot import name 'aviso_nodo_comun' from '…presupuesto_statements'
T9  tests/test_f023_des.py        E ModuleNotFoundError: No module named 'application.use_cases.presupuesto_textos'
T10 tests/test_f023_fila.py       E ImportError: cannot import name 'Fila' from '…presupuesto_statements'
T11 tests/test_f023_precio.py     E ModuleNotFoundError: No module named 'application.use_cases.presupuesto_compras'
T12 tests/test_f023_compras.py    E ImportError: cannot import name 'cantidades_de_compras' from '…presupuesto_compras'
T13 tests/test_f023_topes.py      E ImportError: cannot import name 'Plan' from '…presupuesto_statements'
T14 tests/test_f023_statements.py E ImportError: cannot import name 'MAX_FILAS_POR_SENTENCIA' from '…presupuesto_statements'
T15 tests/test_f023_use_case.py   E ModuleNotFoundError: No module named 'application.use_cases.update_presupuesto_use_case'
T16 tests/test_f023_transaccion.py  22 failed: 21 x «E NotImplementedError: La transaccion es T16.»
                                    (y 1 x «AttributeError: 'str' object has no attribute 'texto'», error del propio test, corregido)
T17 tests/test_f023_route.py      18 failed: E AssertionError: assert {'sigrid_comp...', 'sql_read'} <= {...}
                                    Extra items in the left set: 'sigrid_presupuesto'   (y la ruta inexistente en el resto)
```

T1-T15 fallaban al importar (el símbolo aún no existía); en T16 y T17 el fallo era de comportamiento (stub y ruta ausente).
Todos en verde tras su commit. T6 tuvo un segundo ciclo: un hijo antes que su padre en la petición no se creaba por niveles
(`test_f023_r12_hijo_antes_que_su_padre_en_la_peticion`), arreglado en `68f9a3c`.

## Documento del ecosistema

La spec responde «sí» a la frontera y `CLAUDE.md` declara `azure-apps`, pero **el líder ordenó no tocar el clon compartido**
(tres agentes a la vez). Texto listo para pegar en `progress/azure-apps_F-023.md`: `sigrid_api.md` §4 (4 ajustes), §7.6, tabla
de §8, §8.14 nueva, §10, y en `sigrid_conocimiento/presupuesto.yaml` las reglas `S-PRE-ESCRIBIR-PRESUPUESTO`,
`S-PRE-DES-ESCRIBIR`, `S-PRE-MEDICION-COMPRAS` y `S-PRE-MEDICION-DESGLOSE`. Sin SHA: el commit en `azure-apps` lo hace el líder.

## Salida de `init.sh`

**Última, completa (HEAD `b3d3352`, con `.env`): ENTORNO LISTO**, 8199 passed, 104 skipped en 5224 s, `PUERTA COBERTURA`
99,8 % (1439/1442), `PUERTA TAMAÑO` en verde. Primera ejecución, la del 2026-12-17:

`bash harness/init.sh` (2026-12-17, tras `a0e3cda`): **una sola comprobación en rojo, `[KO] Falta .env`**: el `.env` aún no
está en el worktree (lo copia el humano; el encargo dice no crearlo). Todo lo demás en verde:

```
7576 passed, 47 skipped, 1 warning in 3386.40s (0:56:26)
[OK] pytest en verde (con medición de cobertura)
[OK] PUERTA COBERTURA: 99.4% de 1444 líneas cambiadas cubiertas (1435/1444, umbral 90% (del nivel critico), nivel critico; diff desde ea710e5d71, merge-base con dev)
[OK] PUERTA TAMAÑO: F-023 dentro de los topes (requirements 149/150, design 245/250, impl 120/220)
[OK] PUERTA CARRIL: N/A (F-023 es de nivel critico: no declara límites)
[OK] CAPA E2E: N/A (sin harness/servicios.json: declara el proyecto como servicio para usar la capa e2e)
```

La primera pasada (antes de `a0e3cda`) cayó en `test_f023_r40_las_rutas_existentes_siguen`: usaba `app.get_functions()`, que
no es idempotente en la suite (ya lo documenta `test_f006_route`). Corregido leyendo el `_function` de cada ruta.

## Pendiente (fuera de mi alcance o MANUAL)

- **T0** (escritorio, pasos 1-7, 10, 11): MANUAL del humano; sin marcar. Condiciona D5b (desglose nuevo) y confirma T6/T9.
- **T20** campaña de mutación: ver «Evidencias». **T21** reviewer. **T22-T23** despliegue y grabaciones: MANUAL, autorización
  expresa una a una, solo en OBRA PRUEBA 5; guion en `verificacion_manual.md`. T23 fija `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT`.
- Aplicar `progress/azure-apps_F-023.md` en `azure-apps` (líder) y el push (humano).
- **No hecho a propósito:** F-031 (altas de `dncpro`, descomposición de COSTE), desglose nuevo de medición (D5b), mover nodos (F-029).

## Evidencias

| Evidencia | Valor medido |
|---|---|
| Tests ejecutados (suite entera, `init.sh` completo en `b3d3352`) | **8199 passed, 104 skipped**, 0 fallos; ENTORNO LISTO |
| Tests de F-023 (los 14 ficheros nuevos) | **320 passed** en 56,45 s |
| Cobertura de las líneas cambiadas | **99,8 %** (1439/1442; umbral 90 % del nivel `critico`; `PUERTA COBERTURA` de `b3d3352`). Módulos nuevos: compras y modelos 100 %, statements, textos y caso de uso 99 % |
| Tiempo de la suite | **5224 s** en `init.sh` de `b3d3352` (máquina compartida con otras campañas; la línea base de la campaña, 100,6 s) |
| Mutantes generados y supervivientes | Campaña de `99616ef` (`progress/mutacion_F-023.md`): 983 generados, 285 evaluados, 223 muertos, **62 supervivientes**, 0 timeouts. T20: 39 huecos con test, 1 código muerto quitado, **22 equivalentes medidos, aceptados por el humano el 2026-12-24** («ok a todo»); análisis en cada sección de `progress/mutacion_F-023.md` (detalle en `progress/mutacion_F-023_supervivientes.md`) |
| Capa e2e | N/A (`CAPA E2E: N/A`, sin `harness/servicios.json`) |

**Campaña de mutación (T20).** El primer intento (2026-12-17) se paró por la carga de la máquina. La pasada de campaña la lanzó el líder sobre `99616ef` con `--workers 1 --con-seleccion --timeout 3600` (19.289 s). Análisis de los 62 supervivientes, midiendo (mutante aplicado, canarios en la suite entera y diferencial en memoria), en `progress/mutacion_F-023_supervivientes.md`; tests nuevos en `tests/test_f023_mutacion.py`.

## Correcciones tras revisión 1

`progress/review_F-023.md`, «Antes de la campaña», puntos 1-5. **Solo tests** en esta pasada (la producción cambió después: ver abajo). Un commit por
punto (`ccf6da2`, `ac5c48a`, `bc00d7d`, `0fb52cd`, `c0eda0b`). El punto 6 lo decide el líder. Por orden del líder **no** se
ejecutaron `init.sh`, la suite entera ni la campaña: solo los 14 ficheros de F-023, **330 passed** en 29,61 s. La cobertura de
los módulos nuevos con esos tests es del 99 % (1409 sentencias; solo falta `_ahora_utc`, que los tests sustituyen por un reloj).

Los tests nuevos pasan a la primera porque el código ya existía. Para demostrar que detectan el fallo, apliqué cada mutante en
una **copia del scratchpad** (`git archive HEAD` más los tests nuevos), nunca en el worktree, y ejecuté su fichero:

| Punto | Test | Mutante aplicado en la copia | Resultado |
|---|---|---|---|
| 1 (M3) | `r27_r33_ejemplo_b_confirmado`: orden exacto de las escrituras y `log` el último | `UPDATE` de `dncpro` movido detrás del `INSERT` del `log` | 1 failed |
| 2 (M4) | `r32_parametros_de_la_transaccion_y_de_los_applocks` (ajustes 7777 ms, 45 s y 5 reintentos) | `cs.applock(recurso, 0)` | 1 failed |
| 2 (M5) | ídem | `timeout_seconds=1` | 1 failed |
| 2 (M9) | ídem | `database="otra"` (transacción, línea 337) | 1 failed |
| 2 (M10) | ídem | `applock_timeout_ms=0` (applocks de obra) | 1 failed |
| 3 (M6) | ídem: `connection.timeout` de cada cursor == 45 | `cursor_real.connection.timeout = timeout` → `pass` | 1 failed |
| 4 (M7) | `r34_en_el_limite_exacto_aun_no_se_agota` (120,0 escribe; 120,001 `tiempo_agotado`) | `>` → `>=` | 1 failed |
| 5 (M8) | `r24_cambiar_el_tipo_de_una_linea_existente` | `textos.py:293` → `pass` | 1 failed |
| 5 | `r24_factor_sobre_una_linea_sin_rendimiento_no_inventa_el_campo_14` | `textos.py:303` → `if True:` | 1 failed |
| 5 | `r33_fila_existente_y_fila_nueva_en_el_mismo_commit` | `use_case.py:529` `continue` → `pass` | 1 failed |
| 5 | `r32_una_excepcion_cualquiera_revierte_y_sale_tal_cual` | `use_case.py:356` `raise` → `pass` | 1 failed |
| 5 (RM6) | `r36_el_log_solo_lleva_codigos_y_cifras` (3 casos) | guarda de `construir_log` (`statements.py:1004`) → `pass` | 3 failed |
| 5 | `r37_commit_que_solo_edita_nodos` (cubre `use_case.py:584`) | `if not esperadas:` → `if esperadas:` | 1 failed (`r37_relectura_que_no_coincide_revierte`) |

**Mutante equivalente, medido:** `use_case.py:584`, `return` → `pass`, sale **27 passed**. Sin filas esperadas, los bucles
que siguen recorren listas vacías y no lanzan ninguna sentencia: el `return` solo ahorra trabajo. En esta pasada no lo
quité (encargo solo de tests); **después sí**, por la regla del proyecto (el código muerto medido se quita, no se acepta).

**Cambios de producción posteriores a la revisión 1** (los dos quitan código muerto medido; ninguno cambia el comportamiento):
- `840ad7e`: quita la guarda `if not esperadas: return` de `_releer_filas` (`use_case.py:584`): `_unicos([])` y
  `_trozos([])` dan `[]`, así que sin ella no sale ninguna sentencia. Lo fija `r37_commit_que_solo_edita_nodos`.
- `62bd06f`: quita los defectos `Decimal(0)` de `PlanFila.can_antes` y `pre_antes` (superviviente 15): canario en la
  suite entera, 0 usos en producción; los dos constructores pasan los dos campos.

**Cambio en el doble (punto 2).** `Repositorio.run_in_write_transaction` y `con_transaccion` tienen ahora la firma
keyword-only del repositorio real (`database`, `timeout_seconds`, `applock_resources`, `applock_timeout_ms`, `max_retries`,
`work`): un nombre mal escrito falla. Además el doble guarda los cursores de cada intento (`repo.cursores`).
