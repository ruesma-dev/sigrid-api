# F-023 · Diseño: `POST /api/sigrid/presupuesto` (v5, pendiente de aprobación)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpar`, `obrparpre`, `dncpro.can` y `dbo.log`) y **4** (contrato público nuevo, para Claude y otras apps).
Requisitos: [`requirements.md`](requirements.md). Formatos: [`formatos.md`](formatos.md). Lo que pasa a F-031:
[`para_F-031.md`](para_F-031.md). Mediciones: [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR29, solo lectura) y la
revisión independiente de la v3 (`progress/revision_fable_F-023.md`, «Fh*n*»). Precedentes: F-026 (`sigrid/planificacion`,
mismas tablas, patrón de transacción) y F-020 (lee `dncpro`).

**Decidido por el humano (2026-12-16).** D1: 3, 5 y 7, solo fase 0. D3 (a): se editan `res`, `unimed`, `tex`; mover nodos es
F-029 y `cod` queda fuera. D4 (b). D5: detalle, borrar o dejar. D6 (b): entera o línea a línea. D11: 10.000 nodos. D15 (b). D19:
Oficina técnica fuera. Sobre la v3 y la revisión: **D4b**, filas vacías solo en los ámbitos de trabajo de fase 0, enumerados
desde `obrfasamb`, nunca en el master ni en fases > 0; **D6b**, en COSTE la línea es `dncpro.ide` y en 5 y 7 posición + huella;
**D7b**, en 5 y 7 manda el precio de la app y en 3 el calculado; **D20 (c)**, la fase B (líneas de `dncpro`) pasa a F-031;
**D21 (b)**, quitar líneas de `dncpro` solo desde el escritorio (F-031); lo demás, a lo recomendado por la revisión.

**v5 (2026-12-16).** Sale la fase B (llave de compras, altas y ediciones de `dncpro`, applock `SIGRID_IDE_dncpro`, ejemplo C
antiguo, T0B); filas vacías sin master; idempotencia de las altas de línea (Fh1); precio sin pisar el coeficiente (Fh2); tamaño y
bloqueos de la transacción (Fh5); `des` de 38 elementos (Fh6); `dncpro.can` redondeado (Fh7); fórmulas (Fh9); textos (Fh14).
Nueva: D24 (topes hasta medir); D16 lleva recomendación con argumento.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde vive el presupuesto? | El árbol es común a todos los ámbitos, en `obrparpar`. Por (obra, partida, ámbito, fase) hay una fila de `obrparpre` con `can`, `pre`, `des` y `med` (índice único, PR2) |
| ¿Qué descomposición escribe? | La de VENTA y CERTIFICACIÓN: el texto `obrparpre.des`. La de COSTE es la planificación de compras (`dncpro`), que es F-031: aquí solo se recalcula su `can` al cambiar la medición. La `des` de COSTE es de Oficina técnica: solo se le recalcula el campo 4 |
| ¿Y la medición desglosada? | `med` es texto cp1252 con un renglón por línea (uds × largo × ancho × alto). `can` = Σ de los renglones redondeados a `obr.decmd` (PR22, Fh15) |
| ¿Qué precio se escribe? | En 5 y 7, el de la app. La suma de las líneas solo en una fila nueva sin `precio`, porque hay obras con coeficiente (Fh2). En 3, el calculado desde `dncpro` si la partida tiene líneas; si no, el de la app |
| ¿Qué manda la app? | Obra, ámbito, fase 0, `referencia_externa` y nodos, por código bajo un padre o por `ide`. De cada nodo, `resumen`, `unidad` y `texto`; de cada partida, medición (total o desglose), precio y, en 5 y 7, descomposición (entera o por líneas) |
| ¿Qué pone la API? | La mecánica: resolver nodos y líneas, `ide`, `pos`, columnas por defecto y heredadas, filas vacías, textos de `des` y `med`, cantidades derivadas (campo 4 y `dncpro.can`), precio de COSTE, transacción, relectura y `log` |
| ¿Qué no toca? | `planif` y `obrfasamb` (F-026); el master; las fases > 0; `cod`, padre y `pos` (F-029); en `dncpro`, todo salvo `can` (F-031); nunca hace `DELETE` |

## 2. Encaje en la arquitectura

Patrón de F-020 y F-026: ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con lecturas y
ejecuta en `run_in_write_transaction` un trabajo reentrante, y módulos **puros** con el SQL constante y el plan. Del código existente solo **importa** `hora_local_de_madrid` (de `concepto_grafico_statements`, Fh18) y `decimal_de_sigrid` (de
`planificacion_statements`). `run_in_write_transaction` no cambia: recibe los applocks por obra, y los de `ide` y `log` los toma el
propio `work` con una sentencia `sp_getapplock` (`EE_APPLOCK`) en su momento (§8). Así quedan retenidos solo el final de la
transacción (Fh5).

**Límite de microservicio.** Dentro: la escritura de dominio sobre Sigrid; la app decide y lee Sigrid por `sql/read`. Fuera:
fases y versiones del master, planificación temporal (F-026), mover nodos (F-029), planificación de compras (F-031), Oficina
técnica, procesos de compras y borrar.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/presupuesto_models.py` | domain | `PresupuestoRequest`, `NodoIn`, `RenglonMedIn`, `LineaDesIn`, `PresupuestoError` |
| `application/use_cases/presupuesto_statements.py` | application | SQL constante (`LE*`, `EE*`) con `?`, validado con `DatabaseReferenceGuard`; plan de nodos y filas |
| `application/use_cases/presupuesto_textos.py` | application | Puro: `des` y `med` (leer, escribir, recalcular, huella), números y redondeos de `formatos.md` §1-§2 |
| `application/use_cases/presupuesto_compras.py` | application | Puro: `can` derivada de `dncpro` y precio de COSTE (`formatos.md` §3) |
| `application/use_cases/update_presupuesto_use_case.py` | application | `UpdatePresupuestoUseCase.run(request)` |
| `tests/f023_dobles.py`, `tests/test_f023_*.py` | tests | Sin red ni BBDD; datos anónimos |
| `specs/F-023-presupuesto-obra/verificacion_manual.md` | spec | Comandos de T22 y T23 (los de T0 están en `explore_F-023.md` §T0) |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/presupuesto`, llave (R4), `PresupuestoError` y 400 sin `input`/`ctx`; `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py`, `.env.example`, `local.settings.sample.json` | `SIGRID_PRESUPUESTO_WRITE_ENABLED` (False), `SIGRID_PRESUPUESTO_MAX_NODOS` (10.000), `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` (2.000), `SIGRID_PRESUPUESTO_SEGUNDOS` (120) |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, casos de uso, applocks |
| `azure-apps/sigrid_api.md`, `azure-apps/sigrid_conocimiento/presupuesto.yaml` | §4, §7, §8 (§8.14 nueva) y §10; `S-PRE-*` nuevas (`med`, `des`, precio, `dncpro.can`, filas vacías). Commit aparte |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, el puerto y el adaptador (`run_in_write_transaction` incluido). Los casos de uso, modelos y
`*_statements` de F-004 a F-026. Los ajustes de otras rutas y `scripts/`. En `azure-apps`, los documentos del datamart.

## 6. Contrato

| Campo | Notas |
|---|---|
| `database`, `usu`, `commit` (defecto `false`), `empresa`, `cod_obra`, `ambito` (3, 5, 7), `fase` (0), `referencia_externa` | R2-R8 |
| `nodos[]`: `ref`, `ide` \| (`codigo`, `tipo`, `padre_ide` \| `padre_codigo` \| `padre_ref`), `resumen`, `unidad`, `texto` | R9-R13. Con `ide` o código existente, edita (R11) |
| … `medicion` \| `medicion_desglose[]` (`comentario`, `uds`, `largo`, `ancho`, `alto`), `desglose_existente` (`borrar` \| `dejar`) | R15-R19 |
| … `precio`, `descomposicion[]` \| `cambios_descomposicion[]` (solo 5 y 7) | R20-R28 |
| Línea (`des`) | `linea` y `huella` (solo en cambios), `codigo` (1-24), `resumen` (≤ 128), `unidad` (≤ 8), `precio`, `rendimiento`, `factor`, `codigo_alternativo` (≤ 24), `naturaleza` (≤ 24), `texto` (≤ 4.000), `tipo` |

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

**Respuesta:** R38. Error: `details: {type, codigo: "nodos_no_validos", nodos: [{indice, ref, codigo_fallo, linea?,
candidatos?}]}`.

**Funciones puras.** Las firmas son orientativas; el implementer las cierra en RED.
- Plan: `validar_cabecera`, `resolver` (R9-R10, fallos acumulados), `cambios_de_nodo` (R11), `orden_de_creacion`, `asignar_pos`,
  `fila_obrparpar` (R12), `filas_vacias` (R13), `cambios_de_fila` (R14-R21).
- En `presupuesto_textos`: `texto_med`, `suma_med`, `renglones_titulo` (§1); `leer_des` (legible), `texto_des`, `huella`,
  `aplicar_cambios_des` (R24, altas ya presentes); `recalcular_cantidades` (R20), `precio_des` (calculable o no),
  `formato_numero`, `tiene_enlace_de_compras` (R23).
- En `presupuesto_compras`: `cantidades_de_compras` (R27), `precio_compras` (R28).
- Además: `avisos`, `filas_a_escribir` (R7), `en_bloques_insert`, `en_bloques_update`, `construir_log` (R36).

**Orden de validación.** R7 (nodos) → R5 → `usu` → obra y cabeceras (R8, LE3) → nodos y líneas (R9-R10, R19-R25, acumulados) →
plan → R7 (filas, con `commit`) → avisos → previa o transacción. Para saber si algo cambia: los números, por `decimal_de_sigrid`
(15 cifras, como F-026); los textos, letra a letra tras normalizar (R11).

## 7. Ejemplos (OBRA PRUEBA 5, 180501; cada uno dos veces da `sin_cambios` la segunda, R31)

- **A · estructura con desglose y descomposición (VENTA).** Es el cuerpo de §6 sin el último nodo.
  - Crea `15` bajo `CD`, y `15.01` y `15.02` con `pos` 128 y 256. Cada partida lleva fila en 7 fase 0 y filas vacías en 3 y 5
    fase 0: sus cabeceras están abiertas (PR5). No hay filas en 8, 9 ni 11 (R13).
  - `15.01`: `med` según `formatos.md` §1, `haymed` 1, `can` 30.
  - `15.02`: `des` de tres líneas. La de `MO01` es el literal de §2 (campo 14 `1.2x0.1`, campo 4 `0.24`, importe 3). La de `%MA`
    lleva campo 3 = 10 + 3 = 13 (base acumulada) e importe 0,26.
  - Sin `precio`, `pre` = 13,26 (fila nueva). Con `"precio": 14`, `pre` 14 y aviso `descomposicion_no_cuadra` (R28).
- **B · medición y resumen de una partida existente (COSTE).** `{"ide": 252220, "medicion": 1200, "resumen": "…"}` con `ambito` 3:
  - `res` cambiado y aviso `nodo_comun_modificado` (`ambitos` [3, 5, 7, 8, 11], PR21);
  - `can` 1.200, campo 4 de su `des` (R20) y `can` de su línea de `dncpro` = ROUND(`canren` × 1.200, 3) (R27);
  - `pre` sin tocar; avisos `importe_planificado_cambia` y `planificacion_compras_recalculada`.
- **C · reintento de un cambio de líneas (VENTA, Fh1).** Sobre `15.02` ya creada: `cambios_descomposicion` con `{"linea": 2,
  "huella": "171f4cd1bf2ea713", "precio": 26}` y una línea nueva `MT02`.
  - Primera llamada: línea 2 con campo 3 `26`, la base de `%MA` recalculada (10 + 3,12 = 13,12) y `MT02` al final.
  - Segunda: la línea 2 ya vale 26 y las últimas líneas ya son `MT02`, así que da `sin_cambios` con aviso `lineas_ya_presentes`.
- **D · desglose existente.** `{"ide": 421924, "medicion": 100}` sobre `haymed` 1 da `medicion_desglosada`. Con
  `desglose_existente` `borrar`: `med` NULL, `haymed` 0, `can` 100. Con `dejar` y `precio`: solo `pre`.
- **E · padre ambiguo.** `padre_codigo` `05.01` (PR8) da `padre_ambiguo` con `candidatos` [418936, 429535]; no se escribe nada.
- **F · línea que no coincide (VENTA).** El mismo cambio de C con la huella vieja, tras cambiar otro la línea 2 desde el escritorio,
  da `linea_no_coincide`. Con la huella actual, cambia solo su campo 3.

## 8. SQL y transacción (Fh5, Fh19)

DML parametrizado en constantes Python contra `ruesma`. Las columnas por defecto (0, `''`) van escritas en el SQL.

**Lecturas.**
- `LE1` `usu`.
- `LE2` obra (`con` 42, `obr.decc`, `decp`, `decmd`, `dncide`).
- `LE3` `obrfasamb` de (obra, {3, 5, 7}, 0): la pedida (R8) y las de destino de las filas vacías (R13).
- `LE4` árbol con `formul`, paginado por `ide` de 5.000 (hasta 26.812 nodos, PR14).
- `LE5` filas de fase 0 de 3, 5 y 7 de las partidas resueltas, en bloques de ≤ 1.000: `can`, `pre`, `haymed`, `med` y `des` como
  texto, y «tiene reparto».
- `LE6` ámbitos con fila de cada nodo editado (R11).
- `LE7` `auxpronat` de las naturalezas.
- Con `ambito` 3, `LE8` líneas de `dncpro` de esas partidas: `ide`, `canren`, `factip`, `faccan`, `pre`, `can`, `adjctride`.

**Transacción** (`run_in_write_transaction` con `applock_resources` = [`SIGRID_PRESUP_<obr.ide>`, `SIGRID_PLANIF_<obr.ide>`];
`work` reentrante). Pasos:
1. Relee con `UPDLOCK, HOLDLOCK` las cabeceras, el árbol implicado, las filas y las líneas de `dncpro`, y rehace el plan. Un
   fallo hace ROLLBACK con su código; si no hay nada que hacer, `sin_cambios`.
2. `UPDATE` de `res`, `unimed` y `tex` de `obrparpar`.
3. `EE_APPLOCK` `SIGRID_IDE_obrparpar`, `MAX(ide)` e `INSERT` de `obrparpar` por niveles.
4. `UPDATE` de `can`, `pre`, `des`, `haydes`, `med` y `haymed` (`med` como `varbinary` con los bytes cp1252).
5. `EE_APPLOCK` `SIGRID_IDE_obrparpre`, `MAX(ide)` e `INSERT` de `obrparpre` (la pedida y las vacías).
6. `UPDATE` de `dncpro.can` (`WHERE dncide = ? AND ide = ?`).
7. `EE_APPLOCK` `SIGRID_IDE_log`, `MAX(ide)` e `INSERT` de `log`.
8. Relectura (R37).

Antes de cada sentencia se mira el reloj: pasado `SIGRID_PRESUPUESTO_SEGUNDOS`, ROLLBACK y `tiempo_agotado` (R34; precedente
`SIGRID_RECLAMACION_PRESUPUESTO_SEGUNDOS`).

**Orden de los applocks:** primero los de obra, luego los de tabla, y `log` el último. Es el mismo orden que F-008, F-009, F-020 y
F-026, así que no hay interbloqueo; F-026 y F-023 sobre una obra se excluyen por `SIGRID_PLANIF_<obr.ide>`.

**Tamaño (Fh5).** Con ~10 parámetros por fila caben ~200 filas por `INSERT`:
- 10.000 partidas nuevas son 50 sentencias de `obrparpar` y hasta 150 de `obrparpre` (3 filas por partida);
- 2.000 filas, el tope de confirmación hasta medir (D24), son unas 10 sentencias.

Mientras dura la transacción, el `UPDLOCK, HOLDLOCK` del `MAX(ide)` retiene el final de los índices de `obrparpar` y `obrparpre`:
el escritorio espera para dar de alta nodos en cualquier obra. Por eso el tope es bajo hasta que T23 mida
`duracion_transaccion_ms` con un cuerpo realista.

**`log`** (R36): `tex` «Acción : Presupuesto (API), ámbito a, creados c, editados e, filas n, compras l, ref
<referencia_externa>».

**Si el balanceador corta a los 230 s** y la transacción termina después, la app no ve la respuesta. Al reintentar pasa una de
dos cosas:
- espera al applock de la obra y obtiene `sin_cambios` (R31);
- si la primera aún escribe, `bloqueo_no_disponible`, y reintenta más tarde.

## 9. Riesgos, alternativas descartadas y fuera de alcance

1. **`dncpro.can` en la fase A (D16).** Se toca una tabla que leen el DPC, los comparativos (F-020) y compras, pero solo `can`:
   - es lo que hace el escritorio al cambiar la medición (Fh7; también en las adjudicadas);
   - la medición sin la planificación recalculada dejaría el DPC pidiendo la cantidad vieja.
   180501 no tiene líneas adjudicadas (PR18): ese caso solo lo cubren los unit (Fh16).
2. **`med`.** El formato está confirmado en 3.000 filas (Fh15). Queda para T0 qué son los bits 1-3 de la máscara y si el escritorio
   acepta la forma canónica. Si T0 no lo confirma, se aplica D5b.
3. **El árbol es común** (D14): editar un nodo se ve en todos los ámbitos y en las versiones guardadas del master.
4. **Precio en VENTA con coeficiente** (Fh2). En 3 obras, `pre` es la suma × una razón constante, sin guardar en ninguna columna.
   Por eso la suma nunca pisa una fila existente (R28).
5. **Fórmulas** (Fh9). Hay 8.018 nodos con `formul`, sobre todo costes proporcionales. La API no les pone precio (R21) y avisa si
   cambia la venta (R29). T0 mide si el escritorio recalcula solo.
6. **Producción sin entorno de pruebas.** Las llaves están cerradas y la previa va por defecto. Lo creado no se deshace por la API,
   que no borra. Un valor cambiado sí se puede deshacer reenviando el anterior; T23 copia antes lo afectado, fuera del repositorio.
7. **El datamart no coteja 180501** (Fh16): está congelada. T23 replica sus lecturas sobre Sigrid.
8. **Descartado:** `DELETE`; insertar entre hermanos; crear `obrfasamb` o versiones; filas en el master (D4b); inventar un
   identificador en el campo 36 (Fh17); guardar `referencia_externa` en Sigrid (D2); avisar de una medición de fase 0 por debajo
   de la ejecutada a origen (Fh24): el dato no está a mano (fases > 0), queda para una feature si el humano la pide.
9. **Fuera de alcance:** planificación de compras (F-031); Oficina técnica y el ámbito 2 (D19); mover nodos (F-029); cambiar `cod`;
   fases > 0; master; planificación temporal (F-026); coeficientes; partidas de UTE.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/presupuesto`.
- **App Settings nuevas:** `SIGRID_PRESUPUESTO_WRITE_ENABLED`, `SIGRID_PRESUPUESTO_MAX_NODOS`,
  `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` y `SIGRID_PRESUPUESTO_SEGUNDOS`.
- **Tablas escritas por un endpoint de dominio por primera vez:** `obrparpar`, `obrparpre` (incluido `med`), `dncpro.can` y `log`.
  El master no se escribe.
- **Consumidores de lectura afectados, sin cambio de contrato:**
  - `datamart-seg-anual`: `stg/04_partidas.sql` (árbol y categoría por código), `06_presupuesto.sql`,
    `09_plan_mensual_fase0.sql`, `descompuestos/01_troceado.sql`, `02_lineas_coste.sql` (PLANIF_JO), `05_cuadre.sql` y compras
    `10_necesidades.sql`;
  - el DPC y los comparativos de Sigrid;
  - `sigrid/comparativo` (F-020), que lee `dncpro`.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml` (T18). Antes, `git pull
  --rebase`; commit aparte; el push lo hace el humano.

## 11. Decisiones

Lo ya decidido está en la cabecera. Como en las versiones anteriores, la columna «Decidido» queda vacía para el líder. La recomendación
nueva de la v5 es la D24, y la D16 lleva argumento nuevo.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D2 Idempotencia | (a) por contenido: nodo por obra-padre-código; línea por posición + huella, con las altas ya presentes al final sin repetir; (b) `numord`; (c) buscar en `log` | (a): no hay `synckey`, `numord` es de Sigrid y `log` tiene 8,7 M filas. Límite: para añadir una copia exacta de las últimas líneas hay que mandar la `descomposicion` entera | Lo recomendado. Humano 2026-12-16 |
| D4b Filas vacías | Decidida: 3, 5 y 7 fase 0 con cabecera | Aplicación: solo con `act` 1 y `est` 0; si no, se omiten con aviso (R13) | Decidida por el humano: sin el master; 3, 5 y 7 fase 0 con cabecera. Humano 2026-12-16 |
| D5b `med` si T0 no confirma el formato | (a) sin detalle, solo `borrar` o `dejar`; (b) escribir igual | (a): un `med` mal formado rompería la pantalla de medición | Lo recomendado. Humano 2026-12-16 |
| D6b Clave de línea | Decidida | 3: `dncpro.ide` (interna, R27); 5 y 7: posición + huella (R24) | Decidida por el humano: dncpro.ide en 3; posición + huella en 5 y 7. Humano 2026-12-16 |
| D7b Precio | Decidida | Aplicación (Fh2, Fh11): sin `precio`, una fila existente de 5 o 7 no cambia `pre`; en 3, el calculado solo si hay líneas | Decidida por el humano: en 5 y 7 el precio de la app; en 3 el calculado. Humano 2026-12-16 |
| D8 `dbo.log` | (a) una fila `ope` 6 por petición con cambios; (b) ninguna | (a): como F-026 | Lo recomendado. Humano 2026-12-16 |
| D9 Herencia del padre | (a) `tipcos`, `ctride`, `caaide`; (b) 0; (c) la app | (a): 5.865 de 5.866 (Fh15); se devuelve en `heredado` (R38) | Lo recomendado. Humano 2026-12-16 |
| D10 Sin `obrfasamb` | (a) `fase_sin_cabecera`; (b) escribir | (a): como F-026; en los destinos, se omite (R13) | Lo recomendado. Humano 2026-12-16 |
| D12 T0 en el escritorio | (a) sí (`explore_F-023.md` §T0, pasos 1-7, 10 y 11); (b) no | (a): `med`, fórmulas y filas solo se ven así | Lo recomendado. Humano 2026-12-16 |
| D13 Campo 4 de `des` | (a) la API lo reescribe en las líneas legibles con rendimiento; (b) exigir la descomposición; (c) aviso | (a): cuadra en el 99 % (PR10); sin rendimiento se deja (Fh8) | Lo recomendado. Humano 2026-12-16 |
| D14 Árbol común | (a) editar y avisar con los ámbitos; (b) solo nodos sin filas ajenas; (c) no editar | (a): lo pedido; (b) dejaría casi todo fuera (PR21) | Lo recomendado. Humano 2026-12-16 |
| D16 `dncpro.can` al cambiar la medición de COSTE | (a) recalcular en F-023 (R27); (b) pasarlo a F-031 y, mientras, rechazar el cambio de medición en partidas con líneas; (c) pasarlo a F-031 y dejar la medición y la planificación descuadradas | **(a)**: es mecánica de Sigrid, la que hace el escritorio (98,7 %, adjudicadas incluidas). Es una sola columna de líneas que ya existen, sin altas, sin `caaide` y sin identidad que resolver. Con (b), F-023 no podría cambiar la medición de COSTE de la mayoría de las partidas; con (c), el DPC compraría la cantidad vieja | (a) recalcular en F-023. Humano 2026-12-16 |
| D17 «Código 2» | (a) campo 7 de `des`; (b) otro campo | (a): 2.222 de 2.223 en el master (revisión, apartado 0.a) | Lo recomendado. Humano 2026-12-16 |
| D18 `des` con campo 36 ≠ 0 en 5 y 7 | (a) rechazo, y la API escribe siempre `0`; (b) se pisa | (a): 0 casos medidos; es el enlace a `dncpro` (Fh17) | Lo recomendado. Humano 2026-12-16 |
| D24 Topes hasta medir (nuevo, Fh5) | (a) previa hasta 10.000 nodos y confirmación hasta 2.000 filas y 120 s, que se suben por App Setting tras medir en T23; (b) 10.000 nodos también al confirmar; (c) partir en lotes dentro de la API | (a): 10.000 partidas son ~30.000 filas y, mientras dura la transacción, el escritorio no da de alta nodos en ninguna obra; nada está medido por encima de 9 sentencias (F-026: 213 ms). (c) rompe «una transacción» | (a) topes hasta medir en T23. Humano 2026-12-16 |
