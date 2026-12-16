# F-023 · Diseño: `POST /api/sigrid/presupuesto` (v2, pendiente de aprobación)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpar`, `obrparpre`, `dncpro.can` y `dbo.log`) y **4** (contrato público nuevo, para Claude y otras apps).
Requisitos: [`requirements.md`](requirements.md). Mediciones: [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR21, solo
lectura, 2026-12-16; PR22 será T0). Precedentes: F-026 (`sigrid/planificacion`, mismas tablas, patrón de transacción) y la
conversión manual de la 0728 por `sql/write` (2026-11-24, `S-PRE-ESCRIBIR-ESTRUCTURA`).

**v2 (2026-12-16).** El humano decidió D1 (COSTE, VENTA y CERTIFICACIÓN, fase 0; el master fuera) y amplió el alcance: editar
nodos existentes, descomposición con todos sus campos y «código 2». Se quitan `version_cerrada`, `coeficientes_sin_recalcular` y
todo lo del master; se añaden R13-R14 (edición), R20 (naturaleza), R24 (planificación de compras) y D14-D19.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde vive el presupuesto? | Árbol común a todos los ámbitos en `obrparpar` (`tip` 0 capítulo, 1 partida, `padide`, `pos`, `res`, `unimed`, `tex`); por (obra, partida, ámbito, fase) una fila de `obrparpre` (índice único, PR2) con `can`, `pre` y `des` |
| ¿Qué es «descompuesto» en COSTE fase 0? | **Dos pestañas** (§9.1): «Descomposición» = `obrparpre.des` (el de Estudios u Oficina técnica) y «Planificación compras» = líneas de `dncpro` de la necesidad de la obra (`obr.dncide`), la del jefe de obra. F-023 escribe la primera; la segunda es otra feature (D15) salvo su `can` derivada (D16) |
| ¿Qué es «código 2»? | El «Código alternativo» de una **línea** de descompuesto: campo 7 de `des` y `dncpro.cod2`. `obrparpar` no tiene segundo código (PR15). D17 |
| ¿Qué manda la app? | Obra, ámbito (3, 5 o 7), fase 0, una `referencia_externa` y nodos: por código bajo un padre (se crean o se usan) o por `ide`; de cada uno, si quiere, `resumen`, `unidad`, `texto`; de cada partida, medición, precio y descomposición |
| ¿Qué pone la API? | La mecánica: resolver nodos (clave obra-padre-código), `ide`, `pos`, columnas por defecto, herencia del padre, texto de `des` y su campo 4, nombre de la naturaleza, `dncpro.can` (D16), una transacción, relectura y `log` |
| ¿Qué no toca? | `planif` y `obrfasamb` (F-026), otros ámbitos o fases, el resto de `dncpro`, `cod`/padre/`pos` de un nodo existente, `med`, coeficientes, `DELETE` |

## 2. Encaje en la arquitectura

Patrón de F-020 y F-026: ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con lecturas y
ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** con el SQL constante y el plan. Del código
existente solo **importa** `hora_local_de_madrid` (`albaran_compra_statements`) y `decimal_de_sigrid` (`planificacion_statements`),
sin cambiarlos. Infraestructura: nada nuevo. **Límite de microservicio:** dentro: escritura de dominio sobre Sigrid; la app decide
códigos, textos, mediciones, precios y descomposición y lee Sigrid por `sql/read`. Fuera: crear o cerrar fases y versiones del
master, la planificación temporal (F-026), mover o borrar nodos (escritorio) y la planificación de compras (D15).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/presupuesto_models.py` | domain | `PresupuestoRequest`, `NodoIn` (`ide` xor `codigo`), `LineaDesIn`, `PresupuestoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/presupuesto_statements.py` | application | SQL constante `LE1`-`LE7` y `EE1`-`EE11` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6 |
| `application/use_cases/update_presupuesto_use_case.py` | application | `UpdatePresupuestoUseCase.run(request)` |
| `tests/f023_dobles.py` | tests | `SqlRepository` doblado con un árbol, filas y líneas de compras de ejemplo (sin datos reales) |
| `tests/test_f023_{models,settings,statements,resolver,edicion,des,compras,use_case,transaccion,route}.py` | tests | sin red ni BBDD |
| `specs/F-023-presupuesto-obra/verificacion_manual.md` | spec | Comandos exactos de T21 y T22 (los de T0 están en `explore_F-023.md` §T0) |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/presupuesto`, `_exigir_escritura_de_presupuesto` (R4), manejo de `PresupuestoError` y 400 sin `input`/`ctx` (R34); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py`, `.env.example`, `local.settings.sample.json` | `SIGRID_PRESUPUESTO_WRITE_ENABLED` (False) y `SIGRID_PRESUPUESTO_MAX_NODOS` (5.000), sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md`, `azure-apps/sigrid_conocimiento/presupuesto.yaml` | §4, §7.2, §7.5, §7.6, §8 (tabla y §8.14 nueva), §10; `S-PRE-ESCRIBIR-ESTRUCTURA` apunta al endpoint y `S-PRE-*` recoge PR4, PR7, PR8, PR10, PR15-PR19. Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; casos de uso, modelos y `*_statements` de F-004 a
F-026 (solo se **importan** `hora_local_de_madrid` y `decimal_de_sigrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS`,
`DOMAIN_WRITE_MAX_RETRIES`; `scripts/`. En `azure-apps`, `datamart_seg_anual.md` y `datamart_presupuesto.yaml` son del datamart.

## 6. Contrato, clases y funciones

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`), `empresa` (> 0), `cod_obra` (1-24) | R3-R8 |
| `ambito` (3, 5 o 7), `fase` (0) | R9: cabecera existe, activa y no cerrada |
| `referencia_externa` (1-40) | Respuesta, traza y `log`; la idempotencia es por contenido (D2) |
| `nodos[]`: `ref`, `ide` \| (`codigo`, `tipo`, `padre_ide` \| `padre_codigo` \| `padre_ref`), `resumen`, `unidad`, `texto`, `medicion`, `precio`, `descomposicion` | R2, R10-R24. Con `ide` o con un `codigo` que ya existe, `resumen`/`unidad`/`texto` **editan** el nodo (R13) |
| `descomposicion[]`: `codigo`, `resumen`, `unidad`, `precio`, `rendimiento`, `factor`, `codigo_alternativo`, `naturaleza`, `texto`, `tipo` | Ausente = no cambia; `[]` = vaciar; con líneas = sustituir entera (R19, D6) |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "180501", "ambito": 3, "fase": 0,
 "referencia_externa": "PRE-180501-0001",
 "nodos": [{"ref": "c15", "codigo": "15", "tipo": "capitulo", "resumen": "Capítulo de prueba", "padre_codigo": "CD"},
  {"codigo": "15.01", "tipo": "partida", "resumen": "Partida A", "unidad": "m2", "padre_ref": "c15", "medicion": 10, "precio": 5},
  {"codigo": "15.02", "tipo": "partida", "resumen": "Partida B", "unidad": "ud", "padre_ref": "c15", "medicion": 2, "precio": 12.5,
   "descomposicion": [{"codigo": "MT01", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 1, "tipo": 10,
                       "codigo_alternativo": "HORM", "texto": "Texto largo\nde dos líneas"},
                      {"codigo": "MO01", "resumen": "Oficial", "unidad": "h", "precio": 25, "rendimiento": 0.1, "factor": 1, "tipo": 8}]},
  {"ide": 252220, "medicion": 1200, "precio": 0.2}]}
```

**Respuesta** (envoltorio `ok`; R33): `{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {…}, "ambito":
3, "fase": 0, "referencia_externa": "…", "nodos": [{"indice": 0, "ref": "c15", "tipo": "capitulo", "codigo": "15", "ide": null,
"padre_ide": 252105, "nodo": "creado", "campos_nodo": [], "fila": null, "campos": []}, …, {"indice": 3, "ide": 252220, "nodo":
"existente", "fila": "actualizada", "campos": ["can", "des"]}], "resumen": {"creados": 3, "editados": 0, "filas_creadas": 2,
"filas_actualizadas": 1, "lineas_compras": 1}, "avisos": [{"codigo": "importe_planificado_cambia", "indice": 3, "ide": 252220},
{"codigo": "planificacion_compras_recalculada", "indice": 3, "lineas": 1, "adjudicadas": 0}]}`. Error: `details: {type, codigo:
"nodos_no_validos", nodos: [{indice: 0, ref: "c15", codigo_fallo: "padre_ambiguo", candidatos: […]}]}`.

```python
class UpdatePresupuestoUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PresupuestoRequest) -> dict[str, Any]: ...

def validar_cabecera(filas: Sequence[Sequence[Any]]) -> Cabecera                                 # R9
def resolver(arbol: Sequence[Nodo], filas: Mapping[int, Fila], request) -> Plan                 # R10-R12, R18, R22: fallos acumulados
def cambios_de_nodo(nodo: Nodo, entrada: NodoIn) -> dict[str, Any]                               # R13: solo res, unimed, tex
def orden_de_creacion(plan: Plan) -> list[NodoNuevo]                                             # padres antes que hijos; `ref_circular`
def asignar_pos(arbol: Sequence[Nodo], nuevos: Sequence[NodoNuevo]) -> dict[int, int]           # R16
def fila_obrparpar(nuevo: NodoNuevo, padre: Nodo | None, ide: int, obride: int, pos: int) -> dict  # R15: lista blanca + herencia
def texto_des(lineas: Sequence[LineaDesIn], medicion: Decimal, decc: int, naturalezas: Mapping) -> str  # R19, R20, R23
def recalcular_cantidades(des: str, medicion: Decimal, decc: int) -> str                         # R21: solo el campo 4
def formato_numero(valor: Decimal) -> str                                                        # R23
def tiene_enlace_de_compras(des: str | None) -> bool                                             # R22: campo 36 ≠ '' y ≠ '0'
def cambios_de_fila(actual: Fila | None, partida: NodoIn) -> CambioFila                          # R17, R27
def cantidades_de_compras(lineas: Sequence[LineaDnc], medicion: Decimal) -> list[tuple[int, float]]  # R24
def avisos(plan: Plan) -> list[dict]                                                             # R14, R24-R26
def en_bloques_insert(filas, columnas) -> list[tuple[str, list]]                                 # R29: ≤ 1.000 filas, ≤ 2.099 parámetros
def en_bloques_update(cambios, filtro) -> list[tuple[str, list]]                                 # R29
def construir_log(*, emp, usu, obra_cod, obra_res, ambito, resumen, referencia, instante) -> dict  # R31
```

**Orden de validación** (cada fallo para ahí, salvo los de R12, que se acumulan): R7 → R6 `usu` → R8 obra → R9 cabecera → R10-R12
nodos (con R18, R20-R22) → plan (R13, R15-R24) → avisos → previa o transacción. La previa solo lee. Para saber si algo cambia,
`can`, `pre` y `dncpro.can` se comparan por `decimal_de_sigrid` (15 cifras, como F-026); `res`, `unimed`, `tex` y `des`, letra a letra.

## 7. Ejemplos (OBRA PRUEBA 5, 180501; cada uno enviado dos veces da `sin_cambios` la segunda, R27)

- **A · capítulo nuevo con dos partidas** (COSTE): el cuerpo de §6 sin el último nodo → crea `15` bajo `CD` (`tipcos` 0 heredado),
  `15.01` y `15.02` (`pos` 128 y 256) y sus filas de COSTE fase 0; `15.02` con `haydes` 1 y `des` `~D|MT01|Material|10|2|ud||HORM||Texto
  largo\nde dos líneas|||||1||10|…|0|` + `\n~D|MO01|Oficial|25|0.2|h|…|1x0.1||8|…|0|` + `\n` (37 campos al partir cada línea).
- **B · medición de una partida existente** (COSTE): `{"ide": 252220, "medicion": 1200, "precio": 0.2}` → fila actualizada
  (`can`; su `des`, solo el campo 4, R21), su línea de `dncpro` a `canren` × 1.200 (R24, D16) y avisos `importe_planificado_cambia` y
  `planificacion_compras_recalculada`.
- **C · la misma partida en VENTA y en CERTIFICACIÓN:** `ambito` 7 y 5 con una partida que solo existía en COSTE → se crea su
  fila de fase 0 en ese ámbito; COSTE intacto y sin tocar `dncpro` (R24 solo en 3).
- **D · vaciar una descomposición (caso 0728):** `{"ide": 252220, "medicion": 0, "precio": 0, "descomposicion": []}` → `can` 0,
  `pre` 0, `des` NULL, `haydes` 0.
- **E · padre ambiguo:** `padre_codigo` `05.01` (dos capítulos con ese código, PR8) → `nodos_no_validos`, `padre_ambiguo` con
  `candidatos` [418936, 429535]; nada escrito, también en previa.
- **F · medición desglosada:** `{"ide": 421924, …}` (`haymed` 1) con otra `medicion` → `medicion_desglosada` (D5).
- **G · editar un nodo:** `{"ide": 252220, "resumen": "<otro>"}` en VENTA → `res` cambiado, ninguna fila tocada y aviso
  `nodo_comun_modificado` con `ambitos` [3, 5, 7, 8, 11] (PR21): se ve también en COSTE, CERTIFICACIÓN y las versiones del master.

## 8. SQL y transacción

Sin SQL de esquema ni fichero `NN_*.sql`: DML parametrizado en constantes Python, capa application, contra `ruesma`. Las
columnas por defecto (0 y `''`) van **escritas en el SQL**, no como parámetros.

**Lecturas (antes de la transacción):** `LE1` `usu`; `LE2` obra (`con` 42 sin baja, `con.res`, `obr.decc`, `obr.dncide`); `LE3`
`obrfasamb` (obra, ámbito, 0: `ide`, `act`, `est`); `LE4` el árbol (`obrparpar`, columnas de R10; hasta 26.812 filas, PR14:
paginado por `ide` de 5.000); `LE5` las filas de `obrparpre` del ámbito y fase 0 de las partidas resueltas (`ide`, `paride`, `can`,
`pre`, `haymed`, `haydes`, `CAST(des AS varchar(max))`, «tiene reparto» calculado sobre `planif`), en bloques de `IN` de ≤ 1.000;
`LE6` los ámbitos con fila de cada nodo editado (R14); `LE7` `auxpronat` (`cod`, `res`) de las naturalezas pedidas y, con `ambito` 3,
las líneas de `dncpro` de `obr.dncide` y esas partidas (`ide`, `paride`, `canren`, `factip`, `faccan`, `can`, `adjctride`).

**Transacción (`run_in_write_transaction`, `work` reentrante).** Applocks en orden fijo: `SIGRID_PRESUP_<obr.ide>`,
`SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre`, `SIGRID_IDE_log` (el de `log` el último, como F-008, F-009, F-020 y F-026). Dentro:

1. `EE1` relee `obrfasamb`, `EE2` el árbol de los nodos y padres implicados, `EE3` las filas de las partidas y `EE4` sus líneas de
   `dncpro`, con `UPDLOCK, HOLDLOCK`. Rehace el plan (puro). Fallo nuevo → ROLLBACK con su código. Nada que escribir → `sin_cambios`.
2. `EE5` `MAX(ide)` de `obrparpar`, `obrparpre` y `log` con `UPDLOCK, HOLDLOCK`; `ide` y `pos` repartidos en memoria.
3. `EE6` `INSERT INTO dbo.obrparpar (48 columnas) VALUES …` por niveles, en bloques. `EE7` `UPDATE` de `res`, `unimed`, `tex` de los
   nodos editados (`JOIN (VALUES …)`, `WHERE obride = ?`).
4. `EE8` `INSERT INTO dbo.obrparpre (22 columnas) VALUES …`; `EE9` `UPDATE` de `can`, `pre`, `des`, `haydes` (`WHERE obride = ? AND
   amb = ? AND fas = 0`, con marca de «`des` no cambia»).
5. `EE10` `UPDATE dbo.dncpro SET can = v.can … WHERE d.dncide = ?` (R24); `EE11` `INSERT` del `log` (R31) y relectura (R32).

Al tope (5.000 nodos): unas 25 sentencias de `obrparpar`, 15 de `obrparpre` y 25 `UPDATE`. El applock de la obra frena a otra
petición de presupuesto de esa obra; el de `log`, un instante a `albaran`, `factura`, `comparativo` y `planificacion`; los
`UPDLOCK`, al escritorio que guarde esas filas o esas líneas del DPC. F-026 y F-023 sobre la misma obra se serializan por el applock
de `log` (los dos lo toman antes de bloquear filas): sin interbloqueo. La traza mide `duracion_transaccion_ms` y `sentencias`.

## 9. Riesgos, alternativas descartadas y fuera de alcance

1. **Descompuesto, planificación de compras y Oficina técnica** (lo que dice el datamart, `datamart-seg-anual`): COSTE fase 0 tiene
   dos pestañas; la del jefe de obra es «Planificación compras» (`dncpro`) y «Descomposición» es la de Estudios, que «pierde
   sentido» en fase 0 (`docs/referencia/08_glosario_control_costes.md` §5 y §19; `02_lineas_coste.sql`, cabecera). Oficina técnica =
   Estudios = master 0: su descompuesto «se importa a Sigrid al adjudicar la obra como coste de estudio y queda bloqueado» (§7). El
   campo 36 enlaza una línea de `des` con `dncpro.ide` cuando Sigrid copia la planificación en la Descomposición (7.866 de 42.958
   partidas, `config/diccionario/descompuestos.yaml` cabecera, punto 3; 0 en las 9 obras recientes medidas, PR17). Consecuencia:
   «escribir el descompuesto» del jefe de obra es escribir `dncpro` (D15); el de Oficina técnica, `des` (D19). R22 sigue
   rechazando pisar una `des` copiada de la planificación (D18).
2. **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. Lo creado **no se deshace por la API**
   (no borra): un nodo de más se borra desde el escritorio. Un cambio de valor sí: se reenvía el anterior (la respuesta dice qué
   cambió; T22 copia antes lo afectado, fuera del repositorio).
3. **El árbol es común** (D14): editar `res`, `unimed` o `tex` cambia el nodo en todos los ámbitos y **en las versiones del master
   ya guardadas** (comparten `obrparpar`), y el datamart lo relee esa noche (`stg/04_partidas.sql`). Aviso `nodo_comun_modificado`.
4. **Lo que hace el escritorio no está medido al detalle** (PR7-PR11 y PR19 son perfiles): T0 lo mide en OBRA PRUEBA 5 antes de T6.
   Si escribe otra tabla, otras filas o columnas distintas de R13-R24, se PARA y se rehace la spec.
5. **`dncpro.can`** (D16): el 20 % de las líneas está adjudicado y el 32 % en un comparativo (PR19): cambiar la medición cambia lo
   pendiente del DPC, como en el escritorio si T0 lo confirma; si no lo hace, D16 pasa a (c).
6. **Formato de `des`:** 37 campos; con valor en Sigrid solo 1, 2, 3, 4, 5, 7, 9, 11, 14, 16, 17 y 36 (PR17). CERTIFICACIÓN tiene 42
   filas con formatos viejos (18 y 28 campos): la API escribe siempre 37 y R21 rechaza lo que no lee. Un `|` o `~` en un texto
   desplazaría campos: R2 lo rechaza; el `texto` (campo 9) admite saltos de línea, como el datamart (`fn_trocear`).
7. **Descartado:** crear `obrfasamb` o versiones del master (D10); renombrar `cod`, mover o borrar nodos (D3); insertar entre
   hermanos; escribir `med`; calcular el precio desde la descomposición (D7); guardar `referencia_externa` en Sigrid (D2).
8. **Fuera de alcance:** ámbitos distintos de 3, 5 y 7 (entre ellos 2 ESTUDIO, D19); fases > 0; master; planificación temporal
   (F-026); alta y edición de líneas de `dncpro` (D15); coeficientes; partidas de UTE.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/presupuesto` (contrato público). **App Settings nuevas:**
  `SIGRID_PRESUPUESTO_WRITE_ENABLED` y `SIGRID_PRESUPUESTO_MAX_NODOS`.
- **Tablas de Sigrid escritas por un endpoint de dominio por primera vez:** `obrparpar` (`INSERT`; `UPDATE` de `res`, `unimed`,
  `tex`), `obrparpre` (`INSERT`; `UPDATE` de `can`, `pre`, `des`, `haydes`) y `dncpro` (`UPDATE` de `can`); además `log`.
- **Consumidor de lectura afectado:** `datamart-seg-anual`, sin cambio de contrato (carga completa nocturna; 180501 solo el fin de
  semana, su F-025). Entra en `stg/04_partidas.sql` (árbol, resúmenes y **categoría CD/CI/CP por el código del capítulo**),
  `stg/06_presupuesto.sql`, `stg/09_plan_mensual_fase0.sql` (R26), `descompuestos/02_lineas_coste.sql` (ESTUDIO solo en obras sin
  master 0; PLANIF_JO con la `can` de R24) y `05_cuadre.sql` (puede salir `NO_CUADRA`, R25). Las versiones del master guardadas
  muestran el resumen nuevo (D14). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml` (T17), `git pull --rebase`
  antes, commit aparte en `azure-apps`; push del humano.

## 11. Decisiones

D1 (ámbitos y fases) la decidió el humano el 2026-12-16: 3, 5 y 7, fase 0. Las demás siguen abiertas.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D2 Idempotencia | (a) por contenido: clave obra-padre-código, `referencia_externa` solo en respuesta, traza y `log`; (b) guardarla en `numord`; (c) buscarla en `log` | (a): sin `synckey` en estas tablas; `numord` es de Sigrid (vacío hoy, PR15) y `log` tiene 8,7 M filas de `text` | |
| D3 Qué se edita de un nodo existente | (a) `res`, `unimed`, `tex`; (b) además `cod`; (c) además mover (padre, `pos`) | (a): `cod` es la clave natural (D2) y decide la categoría CD/CI/CP del datamart; mover cambia la ruta. Renombrar y mover, desde el escritorio | |
| D4 Filas de una partida nueva | (a) solo la del ámbito pedido; (b) además filas vacías en los demás (como la 0728) | (a): filas dispersas (PR6); la otra se crea al pedir ese ámbito; T0 lo confirma | |
| D5 Cambiar `can` con medición desglosada (`haymed` 1) | (a) rechazo `medicion_desglosada`; (b) escribir `can` y dejar `med`; (c) borrar el desglose | (a): `med` es binario sin documentar; T0 mira qué hace el escritorio | |
| D6 Descomposición | (a) sustituirla entera con todos los campos con valor en Sigrid (R19); (b) además editar línea a línea | (a): la app la lee por `sql/read`, la cambia y la manda entera; (b) exige una clave de línea que `des` no tiene | |
| D7 Precio que no cuadra con la descomposición | (a) aviso `descomposicion_no_cuadra`; (b) rechazo; (c) la API calcula el precio | (a): la app decide; Sigrid tampoco lo exige (10 % no cuadra, PR10) | |
| D8 `dbo.log` | (a) una fila `ope` 6 «Acción : Presupuesto (API), …» por petición con cambios; (b) ninguna | (a): como F-026, deja rastro de quién y cuándo | |
| D9 Herencia del padre en un nodo nuevo | (a) `tipcos`, `ctride`, `caaide` del padre; (b) todo a 0; (c) que los mande la app | (a): lo que hay en Sigrid (100 %, 96,8 %, 90,4 %, PR7); T0 lo confirma | |
| D10 Sin fila de `obrfasamb` | (a) rechazo `fase_sin_cabecera`; (b) escribir igual | (a): sin cabecera no se sabe si está cerrada; como F-026 | |
| D11 Tope de nodos | (a) 5.000; (b) otro | (a): más que la 0728 entera (2.228) | |
| D12 Medir el escritorio antes de T6 (T0) | (a) sí, los pasos de `explore_F-023.md` §T0; (b) no | (a): barato y es lo único que no se ve leyendo | |
| D13 Medición nueva sin mandar la descomposición | (a) la API reescribe solo el campo 4; (b) exigir la descomposición; (c) dejarla, con aviso | (a): el campo 4 cuadra con la medición en el 99 % (PR10); (b) obligaría a reconstruir campos | |
| D14 El árbol es común: editar un nodo se ve en todos los ámbitos y en el master guardado | (a) se edita y aviso `nodo_comun_modificado` con los ámbitos afectados; (b) solo si el nodo no tiene filas en otros ámbitos; (c) no editar | (a): es lo pedido; (b) dejaría casi todo fuera (252220 tiene filas en 3, 5, 7, 8 y 11, PR21) | |
| D15 Planificación de compras (`dncpro`, el «descompuesto» del jefe de obra) | (a) feature aparte (alta y edición de líneas: producto, naturaleza, `canren`, factor, `cod2`, precio, proveedor…); (b) dentro de F-023 (spec v3) | (a): es otro documento (DNC, `con.tip` 36, 73 columnas, PR18) enlazado con comparativos y contratos (PR19); no cabe aquí sin medir su escritorio | |
| D16 Medición nueva en COSTE de una partida con planificación de compras | (a) la API pone `dncpro.can` = `canren` × factor × medición (R24); (b) rechazo; (c) escribir y aviso, sin tocar `dncpro` | (a) si T0 confirma que el escritorio lo hace (así está el 99,9 %, PR19); si no, (c) | |
| D17 «Código 2» | (a) el «Código alternativo» de la línea: campo 7 de `des` (aquí) y `dncpro.cod2` (D15); (b) otro campo de la partida | (a): `obrparpar` no tiene segundo código (PR15) y el datamart lo llama «CÓDIGO 2» (`descompuestos.yaml`, `codigo_alternativo`). Si es (b), ¿qué columna de la pantalla? | |
| D18 Pisar una `des` copiada de la planificación (campo 36 ≠ 0) | (a) rechazo `descomposicion_de_compras`; (b) se pisa | (a): en esa partida el descompuesto es `dncpro` (D15) y Sigrid lo vuelve a copiar | |
| D19 Dónde escribe Oficina técnica su descompuesto | (a) la «Descomposición» (`des`) de COSTE fase 0, que es lo que escribe `descomposicion` en 3, 5 y 7; (b) el ámbito 2 ESTUDIO (669 obras, 8.130 filas con `des`, PR16), fuera de lo decidido | (a), a confirmar: el glosario dice que se importa al adjudicar en el coste (§7) | |
