# F-023 · Diseño: `POST /api/sigrid/presupuesto` (v4, pendiente de aprobación)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpar`, `obrparpre`, `dncpro` y `dbo.log`) y **4** (contrato público nuevo, para Claude y otras apps).
Requisitos: [`requirements.md`](requirements.md). Formatos: [`formatos.md`](formatos.md). Mediciones:
[`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR29, solo lectura, 2026-12-16; PR30 será T0). Precedentes: F-026
(`sigrid/planificacion`, mismas tablas, patrón de transacción), F-020 (lee `dncpro`) y la 0728 (`S-PRE-ESCRIBIR-ESTRUCTURA`).

**v3 (2026-12-16).** El humano decidió D3 (a), D4 (b), D5 (detalle, borrar o dejar), D6 (b), D7 (c), D11 (10.000), D15 (b) y
D19 (fuera); mover nodos es F-029. Cambia: la descomposición de COSTE pasa a ser `dncpro` (fase B), se escribe `med` (PR22 la
descifra: es texto), la API calcula el precio y las partidas nuevas llevan fila en 3, 5 y 7.

**v4 (2026-12-16).** El humano decidió D4b (c) (filas como la 0728: 3, 5, 7 fase 0 y cada versión de 8 y 11, PR28), D7b (b)
(en VENTA y CERTIFICACIÓN manda el precio de la app) y pidió buscar el identificador de línea (D6b): existe en COSTE (`dncpro.ide`)
pero no en `des` (PR29); se propone posición + huella de la línea. El resto de lo abierto en v3, aprobado a lo recomendado.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde vive el presupuesto? | Árbol común a todos los ámbitos en `obrparpar`; por (obra, partida, ámbito, fase) una fila de `obrparpre` con `can`, `pre`, `des` y `med` (índice único, PR2) |
| ¿Qué es la descomposición? | En VENTA y CERTIFICACIÓN, el texto `obrparpre.des`. En COSTE fase 0, **la planificación de compras**: las líneas de `dncpro` de la necesidad de la obra (`obr.dncide`), con producto, naturaleza, rendimiento, factor, código 2 y precio (§9.1). La `des` de COSTE es de Oficina técnica (fuera): solo se le recalcula el campo 4 |
| ¿Y la medición desglosada? | `med` es texto cp1252 con un renglón por línea (uds × largo × ancho × alto); `can` = Σ renglones redondeados a `obr.decmd` (99,8 %, PR22) |
| ¿Qué precio se escribe? | En COSTE, con descomposición, el que sale de sus líneas (Σ importes a `obr.decp`, 96,6 %, PR25). En VENTA y CERTIFICACIÓN, el de la app (precio de contrato: solo el 41 % cuadra con sus líneas); la suma solo si no lo manda |
| ¿Qué manda la app? | Obra, ámbito, fase 0, `referencia_externa` y nodos: por código bajo un padre o por `ide`; de cada uno `resumen`, `unidad`, `texto`; de cada partida medición (total o desglose), precio y descomposición (entera o por líneas) |
| ¿Qué pone la API? | La mecánica: resolver nodos y líneas, `ide`, `pos`, columnas por defecto y derivadas, filas vacías, textos de `des` y `med`, cantidades y precio derivados, transacción, relectura y `log` |
| ¿Qué no toca? | `planif`, `obrfasamb` (F-026), el master (salvo las filas vacías de una partida nueva), otras fases, `cod`/padre/`pos` (F-029), lo que pone compras en `dncpro`, `DELETE` |

## 2. Encaje en la arquitectura

Patrón de F-020 y F-026: ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con lecturas y
ejecuta en `run_in_write_transaction` un trabajo reentrante, y módulos **puros** con el SQL constante y el plan. Del código
existente solo **importa** `hora_local_de_madrid` (`albaran_compra_statements`) y `decimal_de_sigrid` (`planificacion_statements`).
**Límite de microservicio:** dentro: escritura de dominio sobre Sigrid; la app decide y lee Sigrid por `sql/read`. Fuera: fases y
versiones del master, planificación temporal (F-026), mover nodos (F-029), Oficina técnica, procesos de compras (comparativo,
adjudicación) y borrar.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/presupuesto_models.py` | domain | `PresupuestoRequest`, `NodoIn`, `RenglonMedIn`, `LineaVentaIn`, `LineaCompraIn`, `PresupuestoError` |
| `application/use_cases/presupuesto_statements.py` | application | SQL constante (`LE*`, `EE*`) con `?` validado con `DatabaseReferenceGuard`; plan de nodos y filas |
| `application/use_cases/presupuesto_textos.py` | application | Puro: `des` y `med` (leer, escribir, recalcular), números y redondeos de `formatos.md` §1-§2 |
| `application/use_cases/presupuesto_compras.py` | application | Puro: plan de líneas de `dncpro` (`formatos.md` §3), `can` derivada, precio |
| `application/use_cases/update_presupuesto_use_case.py` | application | `UpdatePresupuestoUseCase.run(request)` |
| `tests/f023_dobles.py`, `tests/test_f023_*.py` | tests | Sin red ni BBDD; datos anónimos |
| `specs/F-023-presupuesto-obra/verificacion_manual.md` | spec | Comandos de T22 y T23 (los de T0 están en `explore_F-023.md` §T0) |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/presupuesto`, llaves (R4, R5), `PresupuestoError` y 400 sin `input`/`ctx`; `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py`, `.env.example`, `local.settings.sample.json` | `SIGRID_PRESUPUESTO_WRITE_ENABLED` y `SIGRID_PRESUPUESTO_COMPRAS_ENABLED` (False), `SIGRID_PRESUPUESTO_MAX_NODOS` (10.000) |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, casos de uso, applocks |
| `azure-apps/sigrid_api.md`, `azure-apps/sigrid_conocimiento/presupuesto.yaml` | §4, §7, §8 (§8.14 nueva), §10; `S-PRE-*` nuevas con PR15-PR27 (`med`, precio, `dncpro`). Commit aparte |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, el puerto y el adaptador; casos de uso, modelos y `*_statements` de F-004 a F-026; los
ajustes de otras rutas; `scripts/`; en `azure-apps`, los documentos del datamart.

## 6. Contrato

| Campo | Notas |
|---|---|
| `database`, `usu`, `commit` (defecto `false`), `empresa`, `cod_obra`, `ambito` (3, 5, 7), `fase` (0), `referencia_externa` | R2-R8 |
| `nodos[]`: `ref`, `ide` \| (`codigo`, `tipo`, `padre_ide` \| `padre_codigo` \| `padre_ref`), `resumen`, `unidad`, `texto` | R9-R13: con `ide` o código existente, edita (R11) |
| … `medicion` \| `medicion_desglose[]` (`comentario`, `uds`, `largo`, `ancho`, `alto`), `desglose_existente` (`borrar` \| `dejar`) | R15-R19 |
| … `precio`, `descomposicion[]` \| `cambios_descomposicion[]` | R20-R28; precio según el ámbito (R28) |
| Línea en 5 y 7 (`des`) | `linea` y `huella` (solo en cambios), `codigo` (1-24), `resumen`, `unidad`, `precio`, `rendimiento`, `factor`, `codigo_alternativo` (≤ 24), `naturaleza` (≤ 24), `texto`, `tipo` |
| Línea en 3 (`dncpro`, fase B) | `ide` (editar), `producto` (≤ 24), `naturaleza`, `resumen`, `texto`, `unidad`, `codigo_alternativo`, `rendimiento`, `factor`, `precio` |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "180501", "ambito": 7, "fase": 0,
 "referencia_externa": "PRE-180501-0001",
 "nodos": [{"ref": "c15", "codigo": "15", "tipo": "capitulo", "resumen": "Capítulo de prueba", "padre_codigo": "CD"},
  {"codigo": "15.01", "tipo": "partida", "resumen": "Partida A", "unidad": "m2", "padre_ref": "c15",
   "medicion_desglose": [{"comentario": "Planta baja", "uds": 2, "largo": 5, "ancho": 3}], "precio": 5},
  {"codigo": "15.02", "tipo": "partida", "resumen": "Partida B", "unidad": "ud", "padre_ref": "c15", "medicion": 2,
   "descomposicion": [{"codigo": "MT01", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 1, "tipo": 10,
                       "codigo_alternativo": "HORM", "texto": "Texto largo\nde dos líneas"},
                      {"codigo": "MO01", "resumen": "Oficial", "unidad": "h", "precio": 25, "rendimiento": 0.1, "factor": 1.2, "tipo": 8},
                      {"codigo": "%MA", "resumen": "Medios auxiliares", "rendimiento": 0.02, "tipo": 13}]},
  {"ide": 252220, "medicion": 1200, "resumen": "Otro resumen"}]}
```

**Respuesta** (R36): `estado`, `committed`, `dry_run`, `obra`, `ambito`, `fase`, `referencia_externa`, `nodos[]` (`indice`, `ref`,
`tipo`, `codigo`, `ide`, `padre_ide`, `nodo`, `campos_nodo`, `fila`, `campos`, `precio_calculado`, `lineas[]`), `resumen`, `avisos`.
Error: `details: {type, codigo: "nodos_no_validos", nodos: [{indice, ref, codigo_fallo, linea?, candidatos?}]}`.

**Funciones puras** (firmas orientativas; el implementer las cierra en RED): `validar_cabecera`, `resolver` (R9-R10, fallos
acumulados), `cambios_de_nodo` (R11), `orden_de_creacion`, `asignar_pos`, `fila_obrparpar` (R12), `filas_vacias` (R13),
`cambios_de_fila` (R14-R19); en `presupuesto_textos`: `texto_med`, `suma_med` (§1), `texto_des`, `aplicar_cambios_des` (R23),
`recalcular_cantidades` (R20), `precio_des` (§2), `formato_numero`, `tiene_enlace_de_compras` (R22); en `presupuesto_compras`:
`cantidades_de_compras` (R26), `plan_lineas` (R27), `precio_compras` (§3); `avisos`, `en_bloques_insert`, `en_bloques_update`,
`construir_log` (R34).

**Orden de validación:** R7 → R5 → `usu` → obra y cabecera (R8) → nodos y líneas (R9-R10, R19-R24, R27, acumulados) → plan → avisos
→ previa o transacción. Para saber si algo cambia: números por `decimal_de_sigrid` (15 cifras, como F-026); textos letra a letra.

## 7. Ejemplos (OBRA PRUEBA 5, 180501; cada uno dos veces da `sin_cambios` la segunda, R30)

- **A · estructura con desglose y descomposición (VENTA):** el cuerpo de §6 sin el último nodo → `15` bajo `CD`, `15.01` y `15.02`
  (`pos` 128, 256); filas de 7 fase 0 y vacías en 3 y 5 fase 0 y en 8 y 11 (las versiones que tenga 180501) (R13). `15.01`: `med` `2|7||` + `;0|Planta baja|2|5|3|0||` + `P;0||0|0|0|0||`
  (CRLF), `haymed` 1, `can` 30. `15.02`: `des` de tres líneas; la de `MO01`, campo 14 `1.2x0.1`, campo 4 `0.24` e importe 3; la de
  `%MA`, campo 3 = 10 + 3 = 13 (base acumulada) e importe 0,26; sin `precio`, `pre` = 10 + 3 + 0,26 = 13,26; con `"precio":
  14`, `pre` 14 y aviso `descomposicion_no_cuadra` (R28).
- **B · medición y resumen de una partida existente (COSTE):** `{"ide": 252220, "medicion": 1200, "resumen": "…"}` con `ambito` 3 →
  `res` cambiado y aviso `nodo_comun_modificado` (`ambitos` [3, 5, 7, 8, 11], PR21); `can` 1.200, campo 4 de su `des` (R20), su línea
  de `dncpro` a `canren` × 1.200 (R26) y avisos `importe_planificado_cambia` y `planificacion_compras_recalculada`.
- **C · planificación de compras (COSTE, fase B):** a 252219, `cambios_descomposicion` con `{"ide": 195917, "codigo_alternativo":
  "DEMO", "precio": 0.25}` y una línea nueva con `producto` → la 195917 cambia `cod2` y `pre`, la nueva nace con `formatos.md` §3 y
  `pre` de la partida = Σ ROUND(`canren` × factor × `pre`, 2).
- **D · desglose existente:** `{"ide": 421924, "medicion": 100}` (`haymed` 1) → `medicion_desglosada`; con `desglose_existente`
  `borrar` → `med` NULL, `haymed` 0, `can` 100; con `dejar` y `precio` → solo `pre`.
- **E · padre ambiguo:** `padre_codigo` `05.01` (PR8) → `padre_ambiguo` con `candidatos` [418936, 429535]; nada escrito.
- **F · línea que no coincide (VENTA):** `cambios_descomposicion` `{"linea": 2, "huella": "<la de la previa>", "precio": 26}` tras
  cambiar otro la línea 2 desde el escritorio → `linea_no_coincide`; con la huella actual, cambia solo su campo 3.

## 8. SQL y transacción

DML parametrizado en constantes Python contra `ruesma`; columnas por defecto (0, `''`) escritas en el SQL.

**Lecturas:** `LE1` `usu`; `LE2` obra (`con` 42, `obr.decc`, `decp`, `decmd`, `dncide`, `cenide`); `LE3` `obrfasamb` (la pedida y las versiones de 8 y 11, R13); `LE4` árbol
(paginado por `ide` de 5.000; hasta 26.812 nodos, PR14); `LE5` filas de fase 0 de 3, 5 y 7 de las partidas resueltas (`can`, `pre`,
`haymed`, `med` y `des` como texto, «tiene reparto») en bloques de ≤ 1.000; `LE6` ámbitos con fila de cada nodo editado (R11);
`LE7` `auxpronat` de las naturalezas; con `ambito` 3, `LE8` líneas de `dncpro` de esas partidas (columnas de `formatos.md` §3,
`adjctride`, «en comparativo» por `comlin`) y `LE9` productos (`con.tip` 3 por código y empresa, `pro.natide`).

**Transacción** (`run_in_write_transaction`, `work` reentrante). Applocks: `SIGRID_PRESUP_<obr.ide>`, `SIGRID_IDE_obrparpar`,
`SIGRID_IDE_obrparpre`, `SIGRID_IDE_dncpro` (solo fase B), `SIGRID_IDE_log` (el último, como F-008, F-009, F-020 y F-026). Dentro:
(1) relectura con `UPDLOCK, HOLDLOCK` de cabecera, árbol implicado, filas y líneas, plan rehecho; fallo → ROLLBACK con su código;
nada → `sin_cambios`. (2) `MAX(ide)` de cada tabla y `pos` en memoria. (3) `INSERT` de `obrparpar` por niveles; `UPDATE` de `res`,
`unimed`, `tex`. (4) `INSERT` de `obrparpre` (la pedida y las vacías); `UPDATE` de `can`, `pre`, `des`, `haydes`, `med`, `haymed`
(`med` como `varbinary` con los bytes cp1252). (5) `UPDATE`/`INSERT` de `dncpro` (`WHERE dncide = ?`). (6) `log` y relectura (R35).
Al tope (10.000 nodos): ~50 sentencias de `obrparpar`, ~30 de `obrparpre` (más las vacías) y ~50 `UPDATE`; la traza mide la
duración. F-026 y F-023 sobre la misma obra se serializan por el applock de `log`: sin interbloqueo.

## 9. Riesgos, alternativas descartadas y fuera de alcance

1. **Descomposición = planificación de compras en COSTE** (decisión del humano, coherente con el datamart:
   `02_lineas_coste.sql`, cabecera; glosario `08_glosario_control_costes.md` §5, §19). Escribir `dncpro` toca lo que leen el DPC,
   los comparativos (F-020) y compras: el 20 % de las líneas está adjudicado y el 32 % en un comparativo (PR19). Por eso R27 no
   borra, no cambia producto ni naturaleza de una línea comprometida ni el precio de una adjudicada (D21, D22), y la fase B tiene
   llave propia (D20). La `des` de COSTE (Oficina técnica) no se escribe salvo el campo 4.
2. **Columnas de un alta de `dncpro` no medidas del todo** (`caaide`, `tipman`, `pos`: `formatos.md` §3): T0 fase B las mide antes
   de T10; si el escritorio escribe otras tablas o columnas, PARAR y rehacer la spec (D23).
3. **`med`**: formato leído en 4.500 filas (PR22), con dos lecturas a confirmar en T0 (máscara de la cabecera y renglón `P;`). Si T0
   no las confirma, R16 se queda fuera y la app solo puede `borrar` o `dejar` (D5b).
4. **El árbol es común** (D14): editar un nodo se ve en todos los ámbitos y en las versiones del master guardadas.
5. **Precio en VENTA y CERTIFICACIÓN** (D7b): solo el 41 % de las partidas de VENTA con `des` cuadra con sus líneas (PR25): su
   precio es el de contrato y manda el de la app (aviso si no cuadra). En COSTE manda la suma de la planificación de compras.
   **Filas vacías en el master cerrado** (D4b): como la 0728; no cambian importes, pero sí la huella de esas versiones.
6. **Producción sin entorno de pruebas:** llaves cerradas, previa por defecto; lo creado no se deshace por la API (no borra); un
   valor cambiado sí (se reenvía el anterior; T23 copia antes lo afectado, fuera del repositorio).
7. **Descartado:** `DELETE` de líneas (regla dura; se quitan a 0, D21); insertar entre hermanos; crear `obrfasamb` o versiones;
   escribir `canref`/`preref`/adjudicación; guardar `referencia_externa` en Sigrid (D2).
8. **Fuera de alcance:** Oficina técnica (su descompuesto y el ámbito 2 ESTUDIO, D19); mover nodos (F-029); cambiar `cod`; fases >
   0; master; planificación temporal (F-026); coeficientes; partidas de UTE.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/presupuesto`; **App Settings nuevas** `SIGRID_PRESUPUESTO_WRITE_ENABLED`,
  `SIGRID_PRESUPUESTO_COMPRAS_ENABLED`, `SIGRID_PRESUPUESTO_MAX_NODOS`.
- **Tablas escritas por un endpoint de dominio por primera vez:** `obrparpar`, `obrparpre` (incluido `med` y filas vacías en
  versiones cerradas del master, como la 0728) y `dncpro`; más `log`. El datamart relee esa noche las versiones con huella nueva.
- **Consumidores de lectura afectados, sin cambio de contrato:** `datamart-seg-anual` (`stg/04_partidas.sql` árbol y categoría
  CD/CI/CP por código, `06_presupuesto.sql`, `09_plan_mensual_fase0.sql`, `descompuestos/02_lineas_coste.sql` PLANIF_JO,
  `05_cuadre.sql`, compras `10_necesidades.sql`); el DPC y los comparativos de Sigrid; `sigrid/comparativo` (F-020) lee `dncpro`.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml` (T18), `git pull --rebase`
  antes, commit aparte; push del humano.

## 11. Decisiones

**Decididas por el humano (2026-12-16):** D1 3, 5 y 7 fase 0; D3 (a) `res`, `unimed`, `tex` (mover: F-029; `cod`: fuera); D4 (b);
D5 las tres opciones; D6 (b); D7 (c); D11 10.000; D15 (b) dentro, salvo Oficina técnica; D19 fuera; sobre la v3, D4b (c), D7b (b)
y las demás a lo recomendado. La tabla queda para la columna «Decidido» del líder; D6b es la única con propuesta nueva (v4):

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D2 Idempotencia | (a) por contenido (clave obra-padre-código, líneas por `ide` o posición); (b) `numord`; (c) buscar en `log` | (a): sin `synckey`; `numord` es de Sigrid; `log` tiene 8,7 M filas | |
| D4b En qué ámbitos nacen las filas vacías | (a) 3, 5 y 7 fase 0; (b) además 8, 9, 11; (c) los de la 0728 | (c), elegida: 3, 5, 7 fase 0 y cada versión de 8 y 11 con cabecera, no 9 (PR28) | |
| D5b `med` si T0 no confirma el formato | (a) sin detalle: solo `borrar` o `dejar`; (b) escribir igual | (a): un `med` mal formado rompería la pantalla de medición | |
| D6b Clave de línea | (a) 3: `dncpro.ide`; 5 y 7: posición + `huella` del texto de la línea; (b) 5 y 7: posición + `codigo`; (c) código de línea | (a): en COSTE la línea SÍ tiene `ide` y Sigrid lo usa (comparativos, campo 36: 900 de 900 a la misma partida); en `des` no hay identificador (PR29): el datamart usa la posición y la 0728 convirtió por orden; la huella detecta cualquier cambio ajeno y el código no (se repite en el 2 %, falta en el 4 %, PR24) | |
| D7b Precio y descomposición juntos | (a) manda el calculado; (b) en 5 y 7 manda el de la app (aviso `descomposicion_no_cuadra`), en 3 el calculado (aviso `precio_recalculado`); (c) rechazo | (b), elegida (R28) | |
| D8 `dbo.log` | (a) una fila `ope` 6 por petición con cambios; (b) ninguna | (a): como F-026 | |
| D9 Herencia del padre | (a) `tipcos`, `ctride`, `caaide`; (b) 0; (c) la app | (a): PR7; T0 lo confirma | |
| D10 Sin `obrfasamb` | (a) `fase_sin_cabecera`; (b) escribir | (a): como F-026 | |
| D12 T0 en el escritorio | (a) sí, fases A y B (`explore_F-023.md` §T0); (b) no | (a): `med`, `dncpro` y filas vacías solo se ven así | |
| D13 Campo 4 de `des` al cambiar la medición | (a) la API lo reescribe; (b) exigir la descomposición; (c) aviso | (a): cuadra en el 99 % (PR10) | |
| D14 Árbol común | (a) editar y avisar con los ámbitos; (b) solo nodos sin filas ajenas; (c) no editar | (a): lo pedido; (b) dejaría casi todo fuera (PR21) | |
| D16 `dncpro.can` al cambiar la medición | (a) recalcular (R26); (b) rechazo; (c) aviso | (a): 99,9 % (PR19); T0 lo confirma | |
| D17 «Código 2» | (a) campo 7 de `des` y `dncpro.cod2`; (b) otro campo | (a): `obrparpar` no tiene segundo código (PR15) | |
| D18 `des` con campo 36 ≠ 0 en 5 y 7 | (a) rechazo; (b) se pisa | (a): 0 casos medidos (PR17), barato de guardar | |
| D20 Fases | (a) una spec, dos fases: A (nodos, filas, `med`, `des`, precio, `dncpro.can`) y B (líneas de `dncpro`) tras su T0, con llave propia; (b) todo a la vez; (c) B como feature aparte | (a): A se puede desplegar y usar sin esperar a medir el alta de `dncpro` | |
| D21 Quitar una línea de planificación (no hay `DELETE`) | (a) `canren` y `can` a 0 si no está comprometida; (b) rechazo, se borra en el escritorio | (a): deja la sustitución entera útil sin borrar | |
| D22 Línea adjudicada o en comparativo | (a) no cambian producto, naturaleza ni (adjudicada) precio, ni se quita; (b) todo libre; (c) intocables | (a): la medición sí cambia, como manda el glosario (§19) | |
| D23 Columnas derivadas de un alta de `dncpro` | (a) `formatos.md` §3 con `caaide`, `tipman`, `pos` según T0; (b) que las mande la app | (a): son mecánica de Sigrid; si T0 no las aclara, PARAR | |
