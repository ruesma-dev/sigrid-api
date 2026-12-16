# F-023 · Diseño: `POST /api/sigrid/presupuesto` (v1, pendiente de aprobación)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpar`, `obrparpre` y `dbo.log`) y **4** (contrato público nuevo, para Claude y otras apps). Requisitos:
[`requirements.md`](requirements.md). Mediciones: [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR14, solo lectura,
2026-12-16). Precedentes: F-026 (`sigrid/planificacion`, mismas tablas, patrón de transacción) y la conversión manual de la 0728
por `sql/write` (2026-11-24, `S-PRE-ESCRIBIR-ESTRUCTURA`).

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde vive el presupuesto? | Árbol común a todos los ámbitos en `obrparpar` (`tip` 0 capítulo, 1 partida, `padide`, `pos`); por (obra, partida, ámbito, fase) una fila de `obrparpre` (índice único, PR2) con `can`, `pre` y `des` |
| ¿Qué filas tiene una partida? | Dispersas: solo donde tiene valor (PR6). Los capítulos casi nunca tienen fila (372 de 384 recientes). Las fases > 0 de 3/5/7 son fotos mensuales y las versiones del master, fotos que **nacen cerradas** (750 de 750 desde 2025, PR4) |
| ¿Qué escribe el escritorio en un nodo nuevo? | 0 o `''` en casi todo, nunca NULL salvo `tex`; `tipcos` (100 %), `ctride` y `caaide` (≥ 90 %) iguales al padre; `pos` = última + 128 (PR7-PR8). Sin `log` (PR12). El detalle exacto, en T0 |
| ¿Qué manda la app? | Obra, un ámbito y una fase, una `referencia_externa` y una lista de nodos: capítulos y partidas por código bajo un padre, o partidas existentes por `ide`; por partida, medición, precio y, si quiere, descomposición |
| ¿Qué pone la API? | La mecánica: resolver y reutilizar nodos (clave obra-padre-código), `ide`, `pos`, columnas por defecto, herencia del padre, texto de `des`, una transacción, relectura y `log` |
| ¿Qué no toca? | `planif` y `obrfasamb` (F-026), otros ámbitos o fases, el árbol existente (no renombra, no mueve, no borra), `med`, coeficientes, `DELETE` |

## 2. Encaje en la arquitectura

Patrón de F-020 y F-026: ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con lecturas y
ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** con el SQL constante y el plan (resolución,
columnas, `pos`, texto de `des`, avisos). Del código existente solo **importa** `hora_local_de_madrid`
(`albaran_compra_statements`) y `decimal_de_sigrid` (`planificacion_statements`), sin cambiarlos. Infraestructura: nada nuevo.
**Límite de microservicio:** dentro: escritura de dominio sobre Sigrid. Lo que la app decide (códigos, textos, mediciones,
precios, descomposición) llega hecho; la app lee Sigrid por `sql/read`. Fuera: crear o cerrar fases y versiones del master
(proceso del escritorio), la planificación (F-026), mover o borrar nodos (escritorio).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/presupuesto_models.py` | domain | `PresupuestoRequest`, `NodoIn` (`ide` xor `codigo`), `LineaDesIn`, `PresupuestoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/presupuesto_statements.py` | application | SQL constante `LE1`-`LE5` y `EE1`-`EE9` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6 |
| `application/use_cases/update_presupuesto_use_case.py` | application | `UpdatePresupuestoUseCase.run(request)` |
| `tests/f023_dobles.py` | tests | `SqlRepository` doblado con un árbol y filas de ejemplo (sin datos reales) |
| `tests/test_f023_{models,settings,statements,resolver,des,use_case,transaccion,route}.py` | tests | sin red ni BBDD |
| `specs/F-023-presupuesto-obra/verificacion_manual.md` | spec | Comandos exactos de T0, T20 y T21 |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/presupuesto`, `_exigir_escritura_de_presupuesto` (R4), manejo de `PresupuestoError` y 400 sin `input`/`ctx` (R30); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py`, `.env.example`, `local.settings.sample.json` | `SIGRID_PRESUPUESTO_WRITE_ENABLED` (False) y `SIGRID_PRESUPUESTO_MAX_NODOS` (5.000), sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md`, `azure-apps/sigrid_conocimiento/presupuesto.yaml` | §4, §7.2, §7.5, §7.6, §8 (tabla y §8.14 nueva), §10; `S-PRE-ESCRIBIR-ESTRUCTURA` pasa a apuntar al endpoint y `S-PRE-*` recoge PR4, PR7, PR8, PR10. Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; casos de uso, modelos y `*_statements` de F-004 a
F-026 (solo se **importan** `hora_local_de_madrid` y `decimal_de_sigrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS`,
`DOMAIN_WRITE_MAX_RETRIES`; `scripts/`. En `azure-apps`, `datamart_seg_anual.md` y `datamart_presupuesto.yaml` son del datamart.

## 6. Contrato, clases y funciones

**Petición** (`extra="forbid"`, números estrictos):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`), `empresa` (> 0), `cod_obra` (1-24) | R3-R8 |
| `ambito` (3, 7, 8, 11 según D1), `fase` (≥ 0; 0 en 3 y 7) | R9: la fila de `obrfasamb` existe, activa y no cerrada |
| `referencia_externa` (1-40) | Va a la respuesta, la traza y el `log`; la idempotencia es por contenido (D2) |
| `nodos[]`: `ref`, `ide` \| (`codigo`, `tipo`, `resumen`, `padre_ide` \| `padre_codigo` \| `padre_ref`, `unidad`, `texto`), `medicion`, `precio`, `descomposicion` | R2, R10-R19. `ide`: partida existente (solo `medicion`, `precio`, `descomposicion`). `codigo`: se reutiliza si existe bajo ese padre, si no se crea |
| `descomposicion[]`: `codigo`, `resumen`, `unidad`, `precio`, `rendimiento`, `tipo` | Ausente = no cambia; `[]` = vaciar; con líneas = sustituir (R17) |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "180501", "ambito": 3, "fase": 0,
 "referencia_externa": "PRE-180501-0001",
 "nodos": [{"ref": "c15", "codigo": "15", "tipo": "capitulo", "resumen": "Capítulo de prueba", "padre_codigo": "CD"},
  {"codigo": "15.01", "tipo": "partida", "resumen": "Partida A", "unidad": "m2", "padre_ref": "c15", "medicion": 10, "precio": 5},
  {"codigo": "15.02", "tipo": "partida", "resumen": "Partida B", "unidad": "ud", "padre_ref": "c15", "medicion": 2, "precio": 12.5,
   "descomposicion": [{"codigo": "MT01", "resumen": "Material", "unidad": "ud", "precio": 10, "rendimiento": 1, "tipo": 10},
                      {"codigo": "MO01", "resumen": "Oficial", "unidad": "h", "precio": 25, "rendimiento": 0.1, "tipo": 8}]},
  {"ide": 252220, "medicion": 1200, "precio": 0.2}]}
```

**Respuesta** (envoltorio `ok`; R29): `{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {…}, "ambito":
3, "fase": 0, "referencia_externa": "…", "nodos": [{"indice": 0, "ref": "c15", "tipo": "capitulo", "codigo": "15", "ide": null,
"padre_ide": 252105, "nodo": "creado", "fila": null, "campos": []}, …, {"indice": 3, "ide": 252220, "nodo": "existente", "fila":
"actualizada", "campos": ["can"]}], "resumen": {"capitulos_creados": 1, "partidas_creadas": 2, "filas_creadas": 2,
"filas_actualizadas": 1}, "avisos": [{"codigo": "importe_planificado_cambia", "indice": 3, "ide": 252220}]}`. Error: `details:
{type, codigo: "nodos_no_validos", nodos: [{indice: 0, ref: "c15", codigo_fallo: "padre_ambiguo", candidatos: […]}]}`.

```python
class UpdatePresupuestoUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PresupuestoRequest) -> dict[str, Any]: ...

def validar_cabecera(filas: Sequence[Sequence[Any]], ambito: int) -> Cabecera                 # R9: sin fila, inactiva, cerrada
def resolver(arbol: Sequence[Nodo], filas: Mapping[int, Fila], request) -> Plan               # R10-R12, R16, R18: fallos acumulados
def orden_de_creacion(plan: Plan) -> list[NodoNuevo]                                           # padres antes que hijos; `ref_circular`
def asignar_pos(arbol: Sequence[Nodo], nuevos: Sequence[NodoNuevo]) -> dict[int, int]         # R14: máx. hermanos + 128, o 128
def fila_obrparpar(nuevo: NodoNuevo, padre: Nodo | None, ide: int, obride: int, pos: int) -> dict  # R13: lista blanca + herencia
def texto_des(lineas: Sequence[LineaDesIn], medicion: Decimal, decc: int) -> str               # R17, R19
def recalcular_cantidades(des: str, medicion: Decimal, decc: int) -> str                       # R17b: solo el campo 4; si no, fallo
def formato_numero(valor: Decimal) -> str                                                      # R19
def tiene_enlace_de_compras(des: str | None) -> bool                                           # R18: campo 36 ≠ '' y ≠ '0'
def cambios_de_fila(actual: Fila | None, partida: NodoIn, ambito: int, fase: int) -> CambioFila  # R15, R23: crear, actualizar o nada
def avisos(plan: Plan) -> list[dict]                                                           # R11, R20-R22
def en_bloques_insert(filas: Sequence[dict], columnas: Sequence[str]) -> list[tuple[str, list]]  # R25: ≤ 1.000 filas, ≤ 2.099 parámetros
def en_bloques_update(filas: Sequence[CambioFila], obride: int, amb: int, fas: int) -> list[tuple[str, list]]  # R25
def construir_log(*, emp, usu, obra_cod, obra_res, ambito, fase, resumen, referencia, instante) -> dict  # R27
```

**Orden de validación** (cada fallo para ahí, salvo los de R12, que se acumulan): R7 → R6 `usu` → R8 obra → R9 cabecera →
R10-R12 nodos (con R16, R17b y R18) → plan (R13-R19) → avisos (R11, R20-R22) → previa o transacción. La previa solo lee. Para saber si
una fila cambia, `can` y `pre` se comparan pasados por `decimal_de_sigrid` (15 cifras, como F-026) y `des` letra a letra.

## 7. Ejemplos (OBRA PRUEBA 5, 180501, COSTE fase 0; cada uno enviado dos veces da `sin_cambios` la segunda, R23)

- **A · capítulo nuevo con dos partidas:** el cuerpo de §6 sin el último nodo → crea `15` bajo `CD` (`tipcos` 0 heredado, `pos` =
  última de los hijos de `CD` + 128), `15.01` y `15.02` (128 y 256) y sus dos filas de COSTE fase 0; `15.02` con `haydes` 1 y `des`
  `~D|MT01|Material|10|2|ud|||||||||1||10|…|0|` + `\n~D|MO01|Oficial|25|0.2|h|…|0.1||8|…|0|` + `\n` (37 campos por línea).
- **B · medición de una partida existente:** `{"ide": 252220, "medicion": 1200, "precio": 0.2}` → fila actualizada (`can`), aviso
  `importe_planificado_cambia` (tiene reparto). Su `des` solo cambia en el campo 4 de su línea: 1 × 1.200 = `1200` (R17b, D13).
- **C · la misma partida en VENTA:** `ambito` 7 con un nodo nuevo que solo existía en COSTE → la fila de VENTA fase 0 se crea; el
  árbol no cambia; COSTE intacto.
- **D · vaciar una descomposición (caso 0728):** `{"ide": 252220, "medicion": 0, "precio": 0, "descomposicion": []}` → `can` 0,
  `pre` 0, `des` NULL, `haydes` 0. Las partidas que sustituyen a sus líneas van en la misma petición, como en A.
- **E · padre ambiguo:** `padre_codigo` `05.01` (dos capítulos con ese código en 180501, PR8) → `nodos_no_validos`,
  `padre_ambiguo` con `candidatos` [418936, 429535]; nada escrito, también en previa.
- **F · medición desglosada:** `{"ide": 421924, …}` (`haymed` 1) con otra `medicion` → `medicion_desglosada` (D5).

## 8. SQL y transacción

Sin SQL de esquema ni fichero `NN_*.sql`: DML parametrizado en constantes Python, capa application, contra `ruesma`. Las
constantes de columnas por defecto (0 y `''`) van **escritas en el SQL**, no como parámetros: no son datos de la petición.

**Lecturas (antes de la transacción):** `LE1` `usu`; `LE2` obra (`con` 42 sin baja, `con.res`, `obr.decc`); `LE3` `obrfasamb` (obra, ámbito,
fase: `ide`, `act`, `est`); `LE4` el árbol de la obra (`obrparpar`: `ide`, `padide`, `tip`, `cod`, `res`, `unimed`, `pos`, `tipcos`,
`ctride`, `caaide`; hasta 26.812 filas, PR14: paginado por `ide` en bloques de 5.000 si hace falta); `LE5` las filas de
`obrparpre` del ámbito y fase de las partidas resueltas (`ide`, `paride`, `can`, `pre`, `haymed`, `haydes`, `CAST(des AS
varchar(max))`, «tiene reparto» calculado en SQL sobre `planif`), en bloques de `IN` de ≤ 1.000 `paride`.

**Transacción (`run_in_write_transaction`, `work` reentrante).** Applocks en orden fijo: `SIGRID_PRESUP_<obr.ide>`,
`SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre`, `SIGRID_IDE_log` (el de `log` el último, como F-008, F-009, F-020 y F-026: sin
orden inverso posible). Dentro:

1. `EE1` relee `obrfasamb` con `UPDLOCK, HOLDLOCK`; `EE2` relee el árbol de los padres implicados y `EE3` las filas de las
   partidas, los dos con `UPDLOCK, HOLDLOCK`. Rehace el plan (puro). Fallo nuevo → ROLLBACK con su código. Nada que escribir →
   ROLLBACK, `sin_cambios`.
2. `EE4` `MAX(ide)` de `obrparpar`, `obrparpre` y `log` con `UPDLOCK, HOLDLOCK`; `ide` y `pos` repartidos en memoria.
3. `EE5` `INSERT INTO dbo.obrparpar (48 columnas) VALUES (…), (…)` por niveles (padres antes que hijos), en bloques.
4. `EE6` `INSERT INTO dbo.obrparpre (22 columnas) VALUES …` de las filas nuevas.
5. `EE7` `UPDATE p SET can = v.can, pre = v.pre, des = CASE … END, haydes = v.haydes FROM dbo.obrparpre p JOIN (VALUES (?, ?, ?, ?,
   ?), …) AS v(ide, can, pre, des, haydes) ON p.ide = v.ide WHERE p.obride = ? AND p.amb = ? AND p.fas = ?` (con una marca para
   «`des` no cambia»).
6. `EE8` `INSERT` de la fila de `log` (R27).
7. `EE9` relectura (R28): nodos, filas (`CAST(des AS varchar(max))`) y `log`; letra a letra.

Al tope (5.000 nodos): unas 25 sentencias de `obrparpar` (10 parámetros por fila), 15 de `obrparpre` y 25 `UPDATE`. Mientras dura,
el applock de la obra frena a otra petición de presupuesto de esa obra, el de `log` un instante a `albaran`, `factura`,
`comparativo` y `planificacion`, y los `UPDLOCK` al escritorio que guarde esas filas. F-026 y F-023 sobre la misma obra se
serializan por el applock de `log` (los dos lo toman al empezar, antes de bloquear filas): sin interbloqueo. La traza mide
`duracion_transaccion_ms` y `sentencias`; T21 los anota.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. Lo que crea **no se puede deshacer por la
  API** (no borra): un nodo creado por error se borra desde el escritorio (como en la 0728). Un cambio de `can`/`pre`/`des` sí: se
  reenvía el valor anterior (la respuesta da qué campos cambiaron; T21 copia antes las filas afectadas, fuera del repositorio).
- **Lo que hace el escritorio no está medido al detalle** (PR7-PR10 son perfiles de lo que hay): T0 lo mide en OBRA PRUEBA 5
  antes de T6. Si el escritorio escribe otra tabla, otras filas o columnas distintas de R13-R17, se PARA y se rehace la spec.
- **El árbol es común:** un capítulo o partida nuevos se ven en todos los ámbitos (sin fila, con importe 0). Por eso un nodo
  existente nunca se modifica (D3) y no se mueve ni se borra nada.
- **Clave natural (D2):** obra, padre y código. En obras antiguas hay 54 grupos repetidos (PR8): se rechazan (`codigo_ambiguo`).
  Una petición que cambia el código de un nodo crea otro: renombrar es del escritorio.
- **Formato de `des`:** 37 campos medidos; la API solo rellena 1, 2, 3, 4, 5, 14, 16 y 36. El factor (`a x b` en el campo 14),
  el texto largo (9) y la naturaleza (11, 17) quedan fuera de v1. Un `|` en un texto desplazaría los campos: R2 lo rechaza.
  Pisar una descomposición enlazada con la planificación de compras (campo 36 ≠ 0) se rechaza (R18).
- **Master:** hoy no hay versiones abiertas (PR4). Con D1 (b) el código está listo para cuando el escritorio deje una abierta; en
  11 no se recalculan `impcoe`/`impOcoe` (aviso, R22).
- **Descartado:** crear la fila de `obrfasamb` o versiones del master (D10, proceso del escritorio); renombrar, mover o borrar
  nodos; insertar entre hermanos (siempre al final); escribir `med` (formato binario sin documentar); calcular el precio desde la
  descomposición (la app lo decide, D7); guardar `referencia_externa` en una columna de Sigrid (D2).
- **Fuera de alcance:** ámbitos 5, 9 y los demás; fases > 0 de 3 y 7; planificación (F-026); coeficientes; partidas de UTE.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/presupuesto` (contrato público). **App Settings nuevas:**
  `SIGRID_PRESUPUESTO_WRITE_ENABLED` y `SIGRID_PRESUPUESTO_MAX_NODOS`.
- **Tablas de Sigrid escritas por un endpoint de dominio por primera vez:** `obrparpar` (`INSERT`) y `obrparpre` (`INSERT`; `UPDATE`
  de `can`, `pre`, `des`, `haydes`); además `log`. Hasta hoy solo `sql/write` a mano (0728) y F-026 (`planif`).
- **Consumidor de lectura afectado:** `datamart-seg-anual`, sin cambio de contrato (carga completa nocturna; 180501 solo el fin de
  semana, su F-025). Lo nuevo entra en: `stg/04_partidas.sql` (árbol, ruta y **categoría CD/CI/CP por el código del capítulo**:
  el código que mande la app decide la categoría), `stg/06_presupuesto.sql` (importe por ámbito y fase), `stg/09_plan_mensual_fase0.sql`
  (el importe planificado sigue a `can`·`pre`, R21), `stg/10_master_versiones.sql` y `descompuestos/02_lineas_coste.sql`,
  `03_lineas_master.sql`, `05_cuadre.sql` (troceado de `des` con sus `POSICIONES`: R17 respeta las 1, 2, 3, 4, 5, 14, 16 y 36; el
  cuadre precio-descomposición puede salir `NO_CUADRA` si la app lo manda así, R20). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml` (T16), `git pull --rebase`
  antes, commit aparte en `azure-apps`; push del humano.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Ámbitos y fases | (a) solo 3 y 7, fase 0; (b) además 8 y 11 en una versión no cerrada (`est` 0); (c) como (b) y también versiones cerradas (lo que se hizo en la 0728) | (b): es lo pedido y cumple el criterio «versión cerrada rechazada»; **pero desde 2025 toda versión nace cerrada (PR4)**, así que hoy rechazaría siempre: ¿qué versión quiere escribir Estudios (la «ABC» del jefe de obra)? | |
| D2 Idempotencia | (a) por contenido: clave obra-padre-código, `referencia_externa` solo en respuesta, traza y `log`; (b) guardar la referencia en una columna libre de `obrparpar` (`numord`); (c) buscarla en `log` | (a): Sigrid no tiene `synckey` en estas tablas, (b) usa una columna de Sigrid para otra cosa y (c) busca en 8,7 M filas de `text`; (a) da `sin_cambios` al reintentar con la misma u otra referencia | |
| D3 Nodo existente con `resumen` o `unidad` distintos | (a) no se toca, aviso `nodo_existente_distinto`; (b) se actualiza | (a): el árbol es común a todos los ámbitos; renombrar es del escritorio | |
| D4 Filas de una partida nueva | (a) solo la del ámbito y fase pedidos; (b) además filas vacías en todos los ámbitos y versiones (como la 0728) | (a): las filas son dispersas (PR6) y en 180501 las últimas partidas creadas en el escritorio solo tienen la fila de VENTA, también a 0; la otra se crea al pedir ese ámbito; T0 lo confirma | |
| D5 Cambiar `can` con medición desglosada (`haymed` 1) | (a) rechazo `medicion_desglosada`; (b) escribir `can` y dejar `med` (descuadre); (c) borrar el desglose | (a): `med` es binario sin documentar; T0 mira qué hace el escritorio | |
| D6 Descomposición | (a) escribir `des` en el formato de 37 campos (R17), sustituirla entera o vaciarla, rechazar si enlaza con compras; (b) fuera de v1 | (a): está en el encargo y el formato está medido (PR10); T0 coteja el texto de una tecleada | |
| D7 Precio que no cuadra con la descomposición | (a) aviso `descomposicion_no_cuadra`; (b) rechazo; (c) la API calcula el precio | (a): la app decide; Sigrid tampoco lo exige (10 % no cuadra, PR10) | |
| D8 `dbo.log` | (a) una fila `ope` 6 «Acción : Presupuesto (API), …» por petición con cambios; (b) ninguna (el escritorio no anota) | (a): como F-026 (D5), deja rastro de quién y cuándo | |
| D9 Herencia del padre en un nodo nuevo | (a) `tipcos`, `ctride` y `caaide` del padre; (b) todo a 0; (c) que los mande la app | (a): es lo que hay en Sigrid (100 %, 96,8 %, 90,4 %, PR7); T0 lo confirma | |
| D10 Sin fila de `obrfasamb` del ámbito y fase | (a) rechazo `fase_sin_cabecera`; (b) escribir igual (190 obras EST tienen filas sin ella) | (a): sin cabecera no se sabe si está cerrada; como F-026 D10 | |
| D11 Tope de nodos por petición | (a) 5.000 (`SIGRID_PRESUPUESTO_MAX_NODOS`); (b) otro | (a): más que la 0728 entera (2.228); la traza medirá la duración | |
| D12 Medir el escritorio en OBRA PRUEBA 5 antes de T6 (T0) | (a) sí: el humano crea capítulo, partida con medición y precio y una descomposición de dos líneas, e intenta cambiar una medición desglosada; el agente lee antes y después; (b) no | (a): barato y es lo único que no se ve leyendo (PR7-PR11) | |
| D13 Cambiar la medición de una partida con descomposición sin mandarla | (a) la API reescribe solo el campo 4 de cada línea (factor × rendimiento × medición, a `decc` decimales), como el escritorio; (b) exigir la descomposición entera (`descomposicion_requerida`); (c) dejarla como está, con aviso | (a): el campo 4 cuadra con la medición en el 99 % de la 0728 (PR10; T0 lo confirma) y (b) obligaría a la app a reconstruir campos que la API no escribe (texto largo, naturaleza), perdiéndolos | |
