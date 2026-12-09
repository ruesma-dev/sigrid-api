# F-026 · Diseño: `POST /api/sigrid/planificacion` (v5, aprobada el 2026-12-09)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpre.planif`, `obrfasamb.plafec`/`planif` y `dbo.log`) y **4** (contrato público nuevo, para Control de
Costes, Claude y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones:
[`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M115). v3 (2026-12-02): D1-D10 decididas (§11). v4 (2026-12-09): D4
cambia, el endpoint no crea la planificación (`planificacion_no_creada`); T0 y T20 en OBRA PRUEBA 5 (180501). **v5, aprobada por el
humano el 2026-12-09:** un ámbito por petición (D11) y R11b también al solo vaciar (D4).

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde guarda Sigrid el reparto? | `obrparpre.planif` (`text`) de la fila (obra, partida, ámbito, fase 0): % ACUMULADO por mes, `|`; anclado en `obrfasamb.plafec`, con `obrfasamb.planif` = nº de periodos (M108) |
| ¿Periodo? | El mes. Posición 1 = mes de `plafec` (M108; el datamart, validado al céntimo, igual) |
| ¿Qué más cambia? | Nada medible: sin totales derivados, sin `log` de la rejilla (M111). T0 confirma qué escriben editar, alargar y adelantar |
| ¿Qué manda la app? | Obra, un ámbito (COSTE o VENTA), unidad y, por partida (`ide` o código), `{mes, valor}` |
| ¿Qué pone la API? | Posiciones, acumulado, texto con el formato de Sigrid (M110), alargar/adelantar la cabecera con aviso (no la crea: `planificacion_no_creada`, D4), transacción, relectura y `log` |
| ¿Qué no toca? | El reparto de las partidas no enviadas (solo las desplaza al adelantar), medición, precio, otras fases, master, estructura |

## 2. Encaje en la arquitectura

Patrón de `sigrid/comparativo` (F-020): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** de sentencias, ventana, conversión y
texto. Del código existente solo **importa** `hora_local_de_madrid` (`albaran_compra_statements`) y el patrón de 400 sin
`input`/`ctx` de F-008/F-020. Infraestructura: nada nuevo.

**Límite de microservicio:** dentro. Escritura de dominio sobre Sigrid; el reparto es del llamante, que lee Sigrid por `sql/read`.
Crear la fila de `obrfasamb` o el presupuesto es estructura (F-023, D10); crear la planificación temporal es del escritorio (D4).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/planificacion_models.py` | domain | `PlanificacionRequest`, `BloqueAmbitoIn`, `PartidaPlanIn` (`partida` xor `codigo`), `MesIn`, `PlanificacionError(ValueError)` con `codigo` y `details` |
| `application/use_cases/planificacion_statements.py` | application | SQL constante `LP1`-`LP7` y `EP1`-`EP7` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6-§7 |
| `application/use_cases/update_planificacion_use_case.py` | application | `UpdatePlanificacionUseCase.run(request)` |
| `tests/f026_dobles.py`, `tests/f026_oraculo_datamart.py` | tests | `SqlRepository` doblado; copia literal de `explotar_planif` (F-157) con su origen en la cabecera |
| `tests/test_f026_{models,settings,statements,ventana,use_case,transaccion,route,oraculo}.py` | tests | sin red ni BBDD |
| `specs/F-026-planificacion-valorada/verificacion_manual.md` | spec | Comandos exactos de T19 y T20 (los de T0 están en `explore_F-026.md`) |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/planificacion`, `_exigir_escritura_de_planificacion` (R4), manejo de `PlanificacionError` y 400 sin `input`/`ctx` (R27); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_PLANIFICACION_WRITE_ENABLED` (False) y `SIGRID_PLANIFICACION_MAX_PARTIDAS` (8.000). Nada más (R29) |
| `.env.example`, `local.settings.sample.json` | Las dos, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applock |
| `azure-apps/sigrid_api.md` | §4 (ruta), §7 (ajustes), §8.13 nueva (contrato, conversión, cabecera, avisos), §10, y `sigrid_conocimiento/presupuesto.yaml` (`S-PRE-PLANIF-*`; quitar «pendiente de T0» de `S-PRE-PLANIF-ESCRIBIR` cuando T0 lo confirme). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; casos de uso, modelos y `*_statements` de F-004 a F-025
(solo se **importa** `hora_local_de_madrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS`, `DOMAIN_WRITE_MAX_RETRIES`;
`scripts/`. En `azure-apps`, `datamart_seg_anual.md` es del datamart: la regla de lectura no cambia.

## 6. Contrato, clases y funciones

**Petición** (`PlanificacionRequest`, `extra="forbid"`, números estrictos; todo obligatorio salvo `commit`):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`) | R3-R6 |
| `empresa` (> 0), `cod_obra` (1-24) | R8 |
| `ambito` (entero 3 \| 7), `unidad` (`"porcentaje"` \| `"importe"`) | Un solo ámbito por petición (D11); lista u otro valor → 400 (R2) |
| `partidas` (≥ 1): `{partida: int > 0}` **o** `{codigo: str 1-24}` (uno y solo uno), más `meses: [{mes: AAAAMM, valor}]` (0-120) | D1 (c); `meses` vacío = vaciar (R15) |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "0726",
 "ambito": 3, "unidad": "porcentaje", "partidas": [
  {"partida": 1234567, "meses": [{"mes": 202611, "valor": 40}, {"mes": 202612, "valor": 35.5}, {"mes": 202702, "valor": 24.5}]},
  {"codigo": "02.03.01", "meses": []}]}
```

**Respuesta** (envoltorio `ok` de las demás rutas). Ilustrativa: COSTE con `plafec` 20261001 y 8 periodos:

```json
{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {"cod": "0726", "ide": 2817778},
 "ambito": 3, "cabecera": {"accion": "ninguna", "plafec_anterior": 20261001, "periodos_anteriores": 8,
   "plafec": 20261001, "periodos": 8}, "mes_inicial": 202610, "mes_final": 202705,
 "partidas_enviadas": 2, "partidas_cambiadas": 2, "partidas_sin_cambios": 0, "filas_desplazadas": 0,
 "partidas_no_enviadas": 1549, "no_enviadas_con_reparto": 1350,
 "partidas": [{"partida": 1234567, "codigo": "01.01", "cambia": true, "planif": "0|0.4|0.755|0.755|1|0|0|0"}, "..."],
 "avisos": []}
```

Error: `{"ok": false, "error": "…", "details": {"type": "PlanificacionError", "codigo": "partidas_no_validas", "partidas":
[{"indice": 1, "codigo": "02.03.01", "codigo_fallo": "partida_ambigua", "candidatos": [416901, 418112]}]}}`.
`candidatos` son `ide` de Sigrid (que la app lee igual por `sql/read`), no un eco de la petición: R1 prohíbe repetir lo que llegó.

```python
class UpdatePlanificacionUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PlanificacionRequest) -> dict[str, Any]: ...

def posicion_de_mes(mes: int, plafec: int) -> int                                   # R11
def ventana(cabecera: Cabecera, meses_con_movimiento: set[int]) -> CambioDeCabecera   # R11c-R11e: plafec, N, d, accion
def desplazar(texto: str | None, d: int) -> str | None                              # R11d: d «0|» delante; None/vacía igual
def decimal_de_sigrid(valor: float | None) -> Decimal                               # 15 cifras significativas (R14)
def total_de_partida(can: float, pre: float, decp: int, deci: int) -> Decimal       # R14
def acumulados(partida, unidad: str, n: int, plafec: int, total: Decimal | None) -> list[Decimal]   # R13-R14
def fallos_y_avisos_de_reparto(...) -> tuple[list[dict], list[dict]]                # R14-R16, R19: solo compara
def lectura_datamart(texto: str) -> list[tuple[int, Decimal]]                       # R16: la regla de F-157, para el aviso
def texto_planif(acum: Sequence[Decimal], primera: int, ultima: int, n: int, uno_final: bool) -> str  # R17
def formato_numero(valor: Decimal) -> str                                           # R17
def tiene_reparto(texto: str | None) -> bool                                        # R20
def en_bloques_update(filas: Sequence[tuple[int, str]], obride: int, amb: int) -> list[tuple[str, list]]  # R23
def construir_log(*, emp, usu, obra_cod, obra_res, resumen, instante) -> dict      # R24
```

**Orden de validación** (cada fallo para ahí, salvo los de partida, que se acumulan): R7 → R6 `usu` → R8 obra → R9 bloqueo → R10
fila del ámbito → R11b planificación creada → R12 partidas (resolución, `tip`, fila) → ventana (R11, R11c-R11e) → R13-R16 reparto
→ textos, desplazamientos y diferencias (R17, R21) → previa o transacción.

## 7. Ventana, conversión y texto

**Ventana (R11-R11e)**, con los meses con movimiento de todas las partidas de la petición (`min`, `max`):

| Cabecera | Condición | `plafec` | `N` | Cadenas existentes |
|---|---|---|---|---|
| sin crear (`plafec` ≤ 0 o `planif` ≤ 0) | cualquiera | — | — | rechazo `planificacion_no_creada` (R11b, D4): no se escribe nada |
| creada | `min` < mes de `plafec` (d meses) | día 1 de `min` | `N + d` | **todas** las no vacías: d `0|` delante |
| creada | `max` > periodo N | igual | posición de `max` | intactas (cortas, como Sigrid, M115) |

Adelantar y alargar se combinan. Tras ellas, `N` ≤ 120 (R11e). Luego `p(M)` se calcula con la cabecera nueva.

**Conversión (R13-R16).** `mov[p]` = `valor` del mes p. `porcentaje`: `A(k) = Σ mov[i ≤ k] / 100` (exacto). `importe`: `A(k) =
R8(Σ mov[i ≤ k] / T)` en precisión 40, dividiendo el acumulado (no sumando fracciones redondeadas). Si `Σ` está dentro de la
tolerancia de R15, el último mes con movimiento se fija a `1`; si no, aviso y se escribe el `A` real. D9 = (b): nada se rechaza;
se escribe el texto, se relee con `lectura_datamart` y cada mes que no da `R6(A(k))` (o que pasa de 2,5) va al aviso de R16.

**Texto (R17).** Posiciones `1..N`: `0` antes de la primera con movimiento; `A(k)` hasta la última (repetido sin movimiento); `0`
después. `formato_numero`: `quantize(1E-8, ROUND_HALF_UP)`, `format(…, "f")`, quitar ceros y punto finales, `-0` → `0`.

Ejemplo (porcentaje, N = 8, mes 1 = 202610): 40 en 202611, 35,5 en 202612, 24,5 en 202702 → `0|0.4|0.755|0.755|1|0|0|0`; la regla
del datamart lee 0; 0,4; 0,755; 0,755; 1; 1; 1; 1. Con 90 en total (aviso): `0|0.4|0.755|0.755|0.9|0|0|0`. Adelantar 1 mes:
`0|0|0.4|0.755|0.755|1|0|0|0` y `plafec` del mes anterior: cada valor sigue en su mes de calendario (R18).

Por qué así: es lo que escribe la UI (M110) y la regla de F-157 lo lee sin pérdida: un positivo es literal y un 0 final arrastra.
Lo que esa regla no puede leer (negativo, volver a 0 al final, más de 250 %) se guarda igual (Sigrid lo admite, M115) y se avisa con
lo que leerá el datamart. Ej.: +50 % en 202611 y −50 % en 202612 → `0|0.5|0|0|…`; el datamart lee 0,5 desde 202612 (aviso
`cero_tras_positivo`, `datamart` 0,5). `lectura_datamart` vive en producción porque el aviso es respuesta; el test la compara con
el oráculo copiado (R18), que no se importa desde producción.

**Total (R14).** `decimal_de_sigrid` usa `format(x, ".15g")`, como el `float8::numeric` del datamart; `T = (can ·
pre.quantize(10^-decp)).quantize(10^-deci)`, mitad hacia arriba. `impcoe` no interviene (0 en toda la fase 0, M112).

## 8. SQL y transacción

Sin SQL de esquema ni fichero `NN_*.sql`: DML parametrizado en constantes Python, capa application, contra `ruesma`.

**Lecturas (antes de la transacción):** `LP1` `usu`; `LP2` obra (`con` 42 sin baja + `obr.blofaspla`, `decp`, `deci`, `con.res`);
`LP3` `obrfasamb` de fase 0 y `amb = ?` (`ide`, `amb`, `act`, `est`, `plafec`, `planif`); `LP4` `obrparpar` por `ide IN (…)`
(`ide`, `obride`, `tip`, `cod`); `LP5` `obrparpar` de la obra por `cod IN (…)` (`ide`, `tip`, `cod`); `LP6` `obrparpre` del
ámbito y fase 0 de las partidas (`ide`, `paride`, `can`, `pre`, `CAST(planif AS varchar(max))`); `LP7` filas del ámbito con
`planif` no vacío (`ide`, `planif`) cuando haya que adelantar, y recuentos de R20. Los `IN` en trozos de ≤ 2.000.

**Transacción (`run_in_write_transaction`, `work` reentrante).** Applocks en orden fijo: `SIGRID_PLANIF_<obr.ide>` y
`SIGRID_IDE_log` (el último, como en F-008/F-009/F-020). Dentro:

1. `EP1` relee `obr.blofaspla` y `obrfasamb`; `EP2` relee `obrparpre` del ámbito y fase 0 que se vaya a escribir (enviadas y, si se
   adelanta, todas las no vacías), con `UPDLOCK, HOLDLOCK`. Si algo de R22 cambió → `planificacion_modificada`.
2. Recalcula ventana, textos y diferencias con lo releído (puro). Nada distinto → ROLLBACK, `sin_cambios` (R21).
3. `EP3`: `UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?` (si cambia la cabecera).
4. `EP4`: `UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp JOIN (VALUES (?, ?), …) AS v(ide, t) ON pp.ide =
   v.ide WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = 0`, ≤ 1.000 filas (2.003 parámetros) por sentencia.
5. `EP5` `MAX(ide)` de `log` con `UPDLOCK, HOLDLOCK` y `EP6` `INSERT` de la fila de R24.
6. `EP7` relectura (R25): cabecera, `ide` y `CAST(planif AS varchar(max))` de lo escrito y el `log`; letra a letra.

Al tope (8.000 enviadas, o 3.361 desplazadas): ≤ 16 `UPDATE`. Mientras dura, el `UPDLOCK` hace esperar al escritorio que
guarde la planificación de esa obra; el applock de `log` frena un instante a `sigrid/albaran`, `factura` y `comparativo`. La traza
mide `duracion_transaccion_ms` y `sentencias` (R28); T20 los anota.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. Reversible salvo la cabecera: antes de
  grabar (T20) se guardan `plafec`, `planif` y las cadenas fuera del repositorio; la API puede reescribir cadenas, pero no
  **retrasa** `plafec` ni acorta: deshacer una cabecera se hace en el escritorio o con `sql/write` autorizado.
- **Lo que no se ve (M115):** si «Desplazar» del escritorio no mueve las cadenas como R11d, o alargar escribe algo más, la API no lo
  imitaría. T0 lo mide en OBRA PRUEBA 5 (180501, COSTE fase 0, ya planificada) antes de implementar; si difiere, **para y se vuelve
  a proponer**.
- **Adelantar reescribe todas las cadenas del ámbito** (hasta 3.361): es la única forma de que cada valor siga en su mes con un
  `plafec` anterior. Va en la misma transacción, con relectura, y se avisa con `filas_desplazadas`.
- **Ámbito sin planificación:** se rechaza (`planificacion_no_creada`); primero hay que crearla en el escritorio (D4).
- **Carrera con el escritorio:** gana el último (D8); dentro de la transacción las filas están bloqueadas.
- **Precisión:** 8 decimales como Sigrid; en partidas de más de 2 M€ el importe releído puede diferir algún céntimo (R19).
- **Descartado:** acumulado repetido hasta el final (la UI pone ceros; se lee igual); reparto en fracciones (D7); retrasar `plafec`
  o acortar `N` (nunca hace falta para registrar lo mandado); dar de alta la fila de `obrfasamb` (D10); crear la planificación (D4).
- **Fuera de alcance:** copiar, consolidar o eliminar la planificación; fases ≠ 0; master; ámbitos ≠ 3 y 7; capítulos; `rob`/`roe`.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/planificacion` (contrato público).
- **Tablas de Sigrid escritas por un endpoint de dominio por primera vez:** `obrparpre` (solo `planif`) y `obrfasamb` (solo
  `plafec`, `planif`); además `log`.
- **App Settings nuevas:** `SIGRID_PLANIFICACION_WRITE_ENABLED` y `SIGRID_PLANIFICACION_MAX_PARTIDAS`.
- **Consumidor de lectura afectado:** `datamart-seg-anual` (`stg.plan_mensual_fase0`, F-157) lee lo escrito; sin cambio de contrato
  porque el texto cumple su regla (R18); lo que leerá distinto se avisa a la app (R16). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` (§4, §7, §8.13, §10) y `sigrid_conocimiento/presupuesto.yaml`, `git pull --rebase` antes, commit aparte en
  `azure-apps`; push del humano.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Cómo identifica la app la partida | (a) `obrparpar.ide`; (b) código, con `partida_ambigua` si se repite; (c) cualquiera de los dos | (a) | (c): `partida` o `codigo`, uno por partida; código repetido → `partida_ambigua` con `candidatos` (humano, 2026-12-02) |
| D2 Partidas que no vienen | (a) no se tocan, y se cuentan; (b) se vacían | (a) | (a); al adelantar se desplazan sin cambiar su reparto (humano, 2026-12-02; lo de «al crear» dejó de aplicar con D4 el 2026-12-09) |
| D3 Suma del reparto | (a) 100 % o el total, o vacía; (b) cualquier suma, con aviso | (a) | (b): aviso `reparto_no_suma_total` (humano, 2026-12-02) |
| D4 Planificación sin crear o meses fuera | (a) rechazo; (b) la API la crea o la alarga | (a) | Sin crear: (a), rechazo `planificacion_no_creada` (R11b); meses fuera: (b) con aviso, alargar y adelantar (humano, 2026-12-09; el 2026-12-02 era (b) también para crear). Porqué: el endpoint edita siempre una planificación temporal de COSTE o VENTA fase 0 que ya existe; crearla es del escritorio. Así no imita un «Crear» que no se ha medido ni deja sin cadena las partidas no enviadas. El rechazo vale también cuando la petición solo vacía partidas (OK del humano, 2026-12-09) |
| D5 Anotación en `dbo.log` | (a) una fila `ope 6` por petición con cambios; (b) ninguna | (a) | (a) (humano, 2026-12-02) |
| D6 `obr.blofaspla` ≠ 0 | (a) rechazo; (b) se ignora | (a) | (a) (humano, 2026-12-02) |
| D7 Unidad del porcentaje | (a) puntos (12,5 = 12,5 %); (b) fracción | (a) | (a) (humano, 2026-12-02) |
| D8 Concurrencia con el escritorio | (a) gana el último; (b) precondición con el `planif` leído | (a) | (a) (humano, 2026-12-02) |
| D9 Acumulados que el datamart no lee como se mandan | (a) rechazar negativos y el final 0 tras un positivo; avisar de los > 250 %; (b) avisar de todo | (a): un negativo o un 0 final se leen como otra cosa (0 o el último positivo); > 250 % se guarda y se lee bien, solo el datamart lo descarta. En Sigrid: 36 negativas de 167.477 (M115) | (b): se guarda tal cual y se avisa con lo que leerá el datamart (`lectura_datamart_distinta`, R16) (humano, 2026-12-02) |
| D10 Ámbito sin fila de `obrfasamb` de fase 0 | (a) rechazo `fase_sin_cabecera`; (b) la API da de alta la fila | (a): la fila se crea con el presupuesto y lleva su origen (`oriamb`, `orifas`); es estructura (F-023). 190 obras, 168 EST y 3 ECU (M115) | (a) (humano, 2026-12-02) |
| D11 Ámbitos por petición | (a) uno: COSTE o VENTA; (b) uno o los dos en una transacción | — (la v1-v4 traían (b), pedido el 2026-12-01) | (a): «se pedirá de uno en uno; se le dice a la API cuál es y graba ese; no graba dos a la vez». `ambito` es un campo único; una lista u otro valor → 400 de validación (R2) (humano, 2026-12-09) |

**Spec aprobada por el humano el 2026-12-09 (v5).**
