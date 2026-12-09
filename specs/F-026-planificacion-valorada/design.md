# F-026 · Diseño: `POST /api/sigrid/planificacion` (v6, pendiente de aprobación del humano)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpre.planif`, `obrfasamb.plafec`/`planif` y `dbo.log`) y **4** (contrato público nuevo, para Control de
Costes, Claude y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones:
[`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M116). v3 (2026-12-02): D1-D10 decididas (§11). v4 (2026-12-09): D4
cambia, el endpoint no crea la planificación (`planificacion_no_creada`). v5, aprobada el 2026-12-09: un ámbito por petición
(D11). **v6 (2026-12-09), tras T0 (M116):** el escritorio, al cambiar el inicio, solo cambia `plafec` (toda la planificación cambia de
mes); R11d se mantiene por D2, no por imitar; operación nueva `nuevo_inicio` (R11f, D12); D13 abierta (§7, ejemplo C).

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde guarda Sigrid el reparto? | `obrparpre.planif` (`text`) de la fila (obra, partida, ámbito, fase 0): % ACUMULADO por mes, `|`; anclado en `obrfasamb.plafec`, con `obrfasamb.planif` = nº de periodos (M108) |
| ¿Periodo? | El mes. Posición 1 = mes de `plafec` (M108; el datamart, validado al céntimo, igual; no lee N, M116) |
| ¿Qué escribe el escritorio? (T0, M116) | Editar: solo la cadena de esa partida. Alargar: solo `planif`. Cambiar el inicio (atrás o adelante): solo `plafec`, ninguna cadena ni N. Nunca `log` |
| ¿Qué manda la app? | Obra, un ámbito (COSTE o VENTA), y uno o los dos: `nuevo_inicio` (mover en bloque) y, por partida (`ide` o código), unidad y `{mes, valor}` |
| ¿Qué pone la API? | Posiciones, acumulado, texto con el formato de Sigrid (M110), mover, alargar y adelantar la cabecera con aviso (no la crea: `planificacion_no_creada`, D4), transacción, relectura y `log` |
| ¿Qué no toca? | El reparto de las partidas no enviadas (R11d solo les pone `0` delante; `nuevo_inicio` las cambia de mes sin tocarlas), medición, precio, otras fases, master, estructura |

## 2. Encaje en la arquitectura

Patrón de `sigrid/comparativo` (F-020): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** de sentencias, ventana, conversión y
texto. Del código existente solo **importa** `hora_local_de_madrid` (`albaran_compra_statements`) y el patrón de 400 sin
`input`/`ctx` de F-008/F-020. Infraestructura: nada nuevo.

**Límite de microservicio:** dentro. Escritura de dominio sobre Sigrid; el reparto y el inicio son del llamante, que lee Sigrid por
`sql/read`. Crear la fila de `obrfasamb` o el presupuesto es estructura (F-023, D10); crear la planificación es del escritorio (D4).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/planificacion_models.py` | domain | `PlanificacionRequest` (con `nuevo_inicio`), `PartidaPlanIn` (`partida` xor `codigo`), `MesIn`, `PlanificacionError(ValueError)` con `codigo` y `details` |
| `application/use_cases/planificacion_statements.py` | application | SQL constante `LP1`-`LP7` y `EP1`-`EP7` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6-§7 |
| `application/use_cases/update_planificacion_use_case.py` | application | `UpdatePlanificacionUseCase.run(request)` |
| `tests/f026_dobles.py`, `tests/f026_oraculo_datamart.py` | tests | `SqlRepository` doblado; copia literal de `explotar_planif` (F-157) con su origen en la cabecera |
| `tests/test_f026_{models,settings,statements,ventana,use_case,transaccion,route,oraculo}.py` | tests | sin red ni BBDD |
| `specs/F-026-planificacion-valorada/verificacion_manual.md` | spec | Comandos exactos de T19 y T20 (las consultas de lectura, las de T0 en `explore_F-026.md`) |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/planificacion`, `_exigir_escritura_de_planificacion` (R4), manejo de `PlanificacionError` y 400 sin `input`/`ctx` (R27); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_PLANIFICACION_WRITE_ENABLED` (False) y `SIGRID_PLANIFICACION_MAX_PARTIDAS` (8.000). Nada más (R29) |
| `.env.example`, `local.settings.sample.json` | Las dos, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applock |
| `azure-apps/sigrid_api.md` | §4 (ruta), §7 (ajustes), §8.13 nueva (contrato, mover, conversión, cabecera, avisos), §10, y `sigrid_conocimiento/presupuesto.yaml` (`S-PRE-PLANIF-*`: lo medido en M116 sobre editar, alargar y cambiar el inicio, sin «pendiente de T0»). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; casos de uso, modelos y `*_statements` de F-004 a F-025
(solo se **importa** `hora_local_de_madrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS`, `DOMAIN_WRITE_MAX_RETRIES`;
`scripts/`. En `azure-apps`, `datamart_seg_anual.md` es del datamart: la regla de lectura no cambia.

## 6. Contrato, clases y funciones

**Petición** (`PlanificacionRequest`, `extra="forbid"`, números estrictos):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`) | R3-R6 |
| `empresa` (> 0), `cod_obra` (1-24), `ambito` (entero 3 \| 7) | R8; un solo ámbito por petición (D11); lista u otro valor → 400 (R2) |
| `nuevo_inicio` (opcional, `AAAAMM`) | Mover en bloque (R11f, D12): `plafec` = día 1 de ese mes; mismo mes → nada |
| `unidad` (`"porcentaje"` \| `"importe"`) | Obligatoria si hay partidas |
| `partidas`: `{partida: int > 0}` **o** `{codigo: str 1-24}` (uno y solo uno), más `meses: [{mes: AAAAMM, valor}]` (0-120) | D1 (c); `meses` vacío = vaciar (R15). ≥ 1; puede faltar o venir vacía solo con `nuevo_inicio` |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "0726",
 "ambito": 3, "unidad": "porcentaje", "partidas": [
  {"partida": 1234567, "meses": [{"mes": 202611, "valor": 40}, {"mes": 202612, "valor": 35.5}, {"mes": 202702, "valor": 24.5}]},
  {"codigo": "02.03.01", "meses": []}]}
```

Solo mover: `{"database": "ruesma", "usu": "prueba", "empresa": 1, "cod_obra": "180501", "ambito": 3, "nuevo_inicio": 202606}`.

**Respuesta** (envoltorio `ok` de las demás rutas). Ilustrativa: COSTE con `plafec` 20261001 y 8 periodos, sin `nuevo_inicio`:

```json
{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {"cod": "0726", "ide": 2817778},
 "ambito": 3, "cabecera": {"acciones": [], "plafec_anterior": 20261001, "periodos_anteriores": 8,
   "plafec": 20261001, "periodos": 8, "movimiento": null}, "mes_inicial": 202610, "mes_final": 202705,
 "partidas_enviadas": 2, "partidas_cambiadas": 2, "partidas_sin_cambios": 0, "filas_desplazadas": 0,
 "partidas_no_enviadas": 1549, "no_enviadas_con_reparto": 1350,
 "partidas": [{"partida": 1234567, "codigo": "01.01", "cambia": true, "planif": "0|0.4|0.755|0.755|1|0|0|0"}, "..."],
 "avisos": []}
```

Con `nuevo_inicio`: `"movimiento": {"inicio_anterior": 202604, "inicio_pedido": 202606, "meses": 2}` (`meses` 0 si ya era ese mes),
`"acciones": ["movida"]` y aviso `{"codigo": "planificacion_movida", "inicio_anterior": 202604, "inicio": 202606, "meses": 2}`.
Error: `{"ok": false, "error": "…", "details": {"type": "PlanificacionError", "codigo": "partidas_no_validas", "partidas":
[{"indice": 1, "codigo": "02.03.01", "codigo_fallo": "partida_ambigua", "candidatos": [416901, 418112]}]}}`.
`candidatos` son `ide` de Sigrid (que la app lee igual por `sql/read`), no un eco de la petición: R1 prohíbe repetir lo que llegó.

```python
class UpdatePlanificacionUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PlanificacionRequest) -> dict[str, Any]: ...

def posicion_de_mes(mes: int, plafec: int) -> int                                   # R11
def mover_inicio(cabecera: Cabecera, nuevo_inicio: int | None) -> tuple[Cabecera, Movimiento | None]  # R11f: solo plafec
def ventana(cabecera: Cabecera, meses_con_movimiento: set[int]) -> CambioDeCabecera   # R11c-R11e sobre la cabecera ya movida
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
def construir_log(*, emp, usu, obra_cod, obra_res, resumen, instante) -> dict      # R24: resumen solo con códigos y cifras
```

**Orden de validación** (cada fallo para ahí, salvo los de partida, que se acumulan): R7 → R6 `usu` → R8 obra → R9 bloqueo → R10
fila del ámbito → R11b planificación creada → R12 partidas (resolución, `tip`, fila) → cabecera: R11f mover, R11d adelantar, R11c
alargar, R11e tope → R11 posiciones → R13-R16 reparto → textos, desplazamientos y diferencias (R17, R21) → previa o transacción.

## 7. Ventana, conversión y texto

**Cabecera (R11-R11f)**, en este orden, con los meses con movimiento de todas las partidas de la petición (`min`, `max`):

| Paso | Condición | `plafec` | `N` | Cadenas existentes |
|---|---|---|---|---|
| sin crear (`plafec` ≤ 0 o `planif` ≤ 0) | cualquiera | — | — | rechazo `planificacion_no_creada` (R11b, D4): no se escribe nada |
| 1 · mover (R11f) | `nuevo_inicio` ≠ mes de `plafec` (m meses, ±) | día 1 de `nuevo_inicio` | igual | intactas: **todo** cambia m meses de calendario, como el escritorio (M116) |
| 2 · adelantar (R11d) | `min` < mes de `plafec` del paso 1 (d meses) | día 1 de `min` | `N + d` | **todas** las no vacías: d `0|` delante (ninguna cambia de mes) |
| 3 · alargar (R11c) | `max` > periodo N del paso 2 | igual | posición de `max` | intactas (cortas, como Sigrid, M115-M116) |

Tras ellos, `N` ≤ 120 (R11e) y `p(M)` se calcula con la cabecera final: los meses de la petición son siempre de calendario.

**Ejemplos** (OBRA PRUEBA 5, COSTE: `plafec` 20260401, N 9, es decir abril de 2026 a diciembre de 2026):

- **A · solo mover, atrasar:** `nuevo_inicio` 202606, sin partidas → `plafec` 20260601, N 9, ninguna cadena; `acciones`
  `["movida"]`, `meses` +2. Todo el reparto cae dos meses más tarde. Deshacer: otra petición con `nuevo_inicio` 202604.
- **B · mover (adelantar) y partidas dentro:** `nuevo_inicio` 202603 y una partida 40 % en 202603 y 60 % en 202605 → `plafec`
  20260301, N 9; la partida, `0.4|0.4|1|0|0|0|0|0|0`; las demás, intactas, un mes antes en el calendario.
- **C · mover y una partida antes del nuevo inicio (D13 (a)):** `nuevo_inicio` 202606 y una partida 100 % en 202605 → paso 1:
  `plafec` 20260601; paso 2: d = 1, `plafec` 20260501, N 10 y `0|` delante de las cadenas no vacías. Las no enviadas quedan 2
  meses más tarde (lo pedido al mover); la enviada, en mayo. `acciones` `["movida", "adelantada"]`, `movimiento.meses` +2,
  `plafec` final 20260501 ≠ `inicio_pedido`: los dos avisos lo dicen. Con D13 (b) sería `mes_antes_del_inicio`, sin escribir.
- **D · mover y alargar:** `nuevo_inicio` 202606 y una partida con 100 % en 202703 → `plafec` 20260601; p(202703) = 10 > 9 →
  N 10 (`alargada`); ninguna cadena existente cambia. **E · idempotencia:** repetir A ya movido → `meses` 0, `sin_cambios` (R21).

**Conversión (R13-R16).** `mov[p]` = `valor` del mes p. `porcentaje`: `A(k) = Σ mov[i ≤ k] / 100` (exacto). `importe`: `A(k) =
R8(Σ mov[i ≤ k] / T)` en precisión 40, dividiendo el acumulado (no sumando fracciones redondeadas). Si `Σ` está dentro de la
tolerancia de R15, el último mes con movimiento se fija a `1`; si no, aviso y se escribe el `A` real. D9 = (b): nada se rechaza;
se escribe el texto, se relee con `lectura_datamart` y cada mes que no da `R6(A(k))` (o que pasa de 2,5) va al aviso de R16.

**Texto (R17).** Posiciones `1..N`: `0` antes de la primera con movimiento; `A(k)` hasta la última (repetido sin movimiento); `0`
después. `formato_numero`: `quantize(1E-8, ROUND_HALF_UP)`, `format(…, "f")`, quitar ceros y punto finales, `-0` → `0`.

Ejemplo (porcentaje, N = 8, mes 1 = 202610): 40 en 202611, 35,5 en 202612, 24,5 en 202702 → `0|0.4|0.755|0.755|1|0|0|0`; la regla
del datamart lee 0; 0,4; 0,755; 0,755; 1; 1; 1; 1. Con 90 en total (aviso): `0|0.4|0.755|0.755|0.9|0|0|0`. Adelantar 1 mes:
`0|0|0.4|0.755|0.755|1|0|0|0` y `plafec` del mes anterior: cada valor sigue en su mes de calendario (R18).

Por qué así: es lo que escribe la UI (M110) y tanto la rejilla de Sigrid como la regla de F-157 lo leen igual (M116): un positivo es
literal, un 0 intermedio es 0 y un 0 final o una posición que falta repite el último valor. Lo que el datamart no lee como se
mandó (negativo, volver a 0 al final, más de 250 %) se guarda igual (Sigrid lo admite, M115-M116) y se avisa con lo que leerá. Ej.:
+50 % en 202611 y −50 % en 202612 → `0|0.5|0|0|…`; el datamart lee 0,5 desde 202612 (aviso `cero_tras_positivo`, `datamart` 0,5).
`lectura_datamart` vive en producción porque el aviso es respuesta; el test la compara con el oráculo copiado (R18).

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
2. Recalcula cabecera (mover, adelantar, alargar), textos y diferencias con lo releído (puro). Nada distinto → ROLLBACK, `sin_cambios`.
3. `EP3`: `UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?` (si cambia la cabecera; mover
   solo cambia `plafec`, con `planif` igual).
4. `EP4`: `UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp JOIN (VALUES (?, ?), …) AS v(ide, t) ON pp.ide =
   v.ide WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = 0`, ≤ 1.000 filas (2.003 parámetros) por sentencia. Solo mover: ninguno.
5. `EP5` `MAX(ide)` de `log` con `UPDLOCK, HOLDLOCK` y `EP6` `INSERT` de la fila de R24.
6. `EP7` relectura (R25): cabecera, `ide` y `CAST(planif AS varchar(max))` de lo escrito y el `log`; letra a letra.

Al tope (8.000 enviadas, o 3.361 desplazadas): ≤ 16 `UPDATE`. Mientras dura, el `UPDLOCK` hace esperar al escritorio que
guarde la planificación de esa obra; el applock de `log` frena un instante a `sigrid/albaran`, `factura` y `comparativo`. La traza
mide `duracion_transaccion_ms` y `sentencias` (R28); T20 los anota.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. **Reversible por la API** en casi todo:
  un movimiento se deshace con otra petición con el inicio anterior (`nuevo_inicio`); un reparto, reenviando la cadena. Lo que la
  API no deshace es lo que R11c-R11d amplían (N y los `0` delante, que se leen igual): antes de grabar (T20) se guardan `plafec`,
  `planif` y las cadenas fuera del repositorio, y se restaura en el escritorio o con `sql/write` autorizado.
- **Mover cambia de mes todo el ámbito**, también lo que la app no ve ni manda. Por eso va solo con `nuevo_inicio` explícito (nunca
  implícito), previa por defecto, aviso `planificacion_movida` con los meses, `movimiento` en la respuesta y `movida ±m` en el `log`.
- **R11d no es lo que hace el escritorio** (M116: cambiar el inicio solo cambia `plafec`). Se mantiene (humano, 2026-12-09) porque es
  la única forma de cumplir D2 al registrar un mes anterior al inicio; el datamart lo lee idéntico mes a mes y no lee N (M116).
  Reescribe todas las cadenas del ámbito (hasta 3.361), en la misma transacción, con relectura y `filas_desplazadas`.
- **Abiertos del datamart (no bloquean, M116):** si la pantalla de Sigrid corta la cadena en N (R11d sube N a N + d y mover no
  cambia N: no afecta); si la planificación de compras (`dncpro`) toca `planif` (no medido); 180501 tiene seis dígitos y el datamart
  la congela entre semana (F-025 del datamart): en T20 la lectura de `stg.plan_mensual_fase0` espera al fin de semana.
- **Carrera con el escritorio:** gana el último (D8); dentro de la transacción las filas están bloqueadas.
- **Precisión:** 8 decimales como Sigrid; en partidas de más de 2 M€ el importe releído puede diferir algún céntimo (R19).
- **Descartado:** acumulado repetido hasta el final (la UI pone ceros; se lee igual); reparto en fracciones (D7); acortar `N`
  (nunca hace falta para registrar lo mandado); mover las cadenas al cambiar el inicio (el escritorio no lo hace, M116; para no
  mover lo no enviado está R11d); mover en bloque sin pedirlo; dar de alta la fila de `obrfasamb` (D10); crear la planificación (D4).
- **Fuera de alcance:** copiar, consolidar o eliminar la planificación; fases ≠ 0; master; ámbitos ≠ 3 y 7; capítulos; `rob`/`roe`.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/planificacion` (contrato público), con reparto por partida y `nuevo_inicio`.
- **Tablas de Sigrid escritas por un endpoint de dominio por primera vez:** `obrparpre` (solo `planif`) y `obrfasamb` (solo
  `plafec`, `planif`); además `log`.
- **App Settings nuevas:** `SIGRID_PLANIFICACION_WRITE_ENABLED` y `SIGRID_PLANIFICACION_MAX_PARTIDAS`.
- **Consumidor de lectura afectado:** `datamart-seg-anual` (`stg.plan_mensual_fase0`, F-157) lee lo escrito; sin cambio de contrato
  porque el texto cumple su regla (R18) y mover es lo mismo que hace el escritorio (posición k = `plafec` + k − 1, recalculado en
  cada construcción, M116); lo que leerá distinto se avisa a la app (R16). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` (§4, §7, §8.13, §10) y `sigrid_conocimiento/presupuesto.yaml`, `git
  pull --rebase` antes, commit aparte en `azure-apps`; push del humano.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Cómo identifica la app la partida | (a) `obrparpar.ide`; (b) código, con `partida_ambigua` si se repite; (c) cualquiera de los dos | (a) | (c): `partida` o `codigo`, uno por partida; código repetido → `partida_ambigua` con `candidatos` (humano, 2026-12-02) |
| D2 Partidas que no vienen | (a) no se tocan, y se cuentan; (b) se vacían | (a) | (a); al adelantar (R11d) se desplazan sin cambiar de mes (humano, 2026-12-02; «al crear» dejó de aplicar con D4). Con `nuevo_inicio` (D12) cambian de mes en bloque, que es lo pedido, sin tocar su cadena |
| D3 Suma del reparto | (a) 100 % o el total, o vacía; (b) cualquier suma, con aviso | (a) | (b): aviso `reparto_no_suma_total` (humano, 2026-12-02) |
| D4 Planificación sin crear o meses fuera | (a) rechazo; (b) la API la crea o la alarga | (a) | Sin crear: (a), `planificacion_no_creada` (R11b), también al solo vaciar o solo mover; meses fuera: (b) con aviso, alargar y adelantar (humano, 2026-12-09). Adelantar (R11d) no imita al escritorio (M116): es la única forma de cumplir D2 (opción A del humano, 2026-12-09) |
| D5 Anotación en `dbo.log` | (a) una fila `ope 6` por petición con cambios; (b) ninguna | (a) | (a) (humano, 2026-12-02) |
| D6 `obr.blofaspla` ≠ 0 | (a) rechazo; (b) se ignora | (a) | (a) (humano, 2026-12-02) |
| D7 Unidad del porcentaje | (a) puntos (12,5 = 12,5 %); (b) fracción | (a) | (a) (humano, 2026-12-02) |
| D8 Concurrencia con el escritorio | (a) gana el último; (b) precondición con el `planif` leído | (a) | (a) (humano, 2026-12-02) |
| D9 Acumulados que el datamart no lee como se mandan | (a) rechazar negativos y el final 0 tras un positivo; avisar de los > 250 %; (b) avisar de todo | (a) | (b): se guarda tal cual y se avisa con lo que leerá el datamart (`lectura_datamart_distinta`, R16) (humano, 2026-12-02); Sigrid tampoco valida (M116) |
| D10 Ámbito sin fila de `obrfasamb` de fase 0 | (a) rechazo `fase_sin_cabecera`; (b) la API da de alta la fila | (a): es estructura (F-023). 190 obras (M115) | (a) (humano, 2026-12-02) |
| D11 Ámbitos por petición | (a) uno: COSTE o VENTA; (b) uno o los dos en una transacción | — | (a): `ambito` es un campo único; una lista u otro valor → 400 (R2) (humano, 2026-12-09) |
| D12 Mover la planificación en bloque | (a) operación `nuevo_inicio` (`AAAAMM`): solo `plafec`, como el escritorio, sin cadenas ni N; (b) no se ofrece | — | (a), en los dos sentidos; idempotente (mismo mes, nada) y la respuesta da los meses; sola o con partidas en la misma petición y transacción, primero el movimiento y los meses de las partidas en el calendario nuevo; R11b y D11 aplican (humano, 2026-12-09) |
| D13 Partida con un mes antes de `nuevo_inicio` (§7, ejemplo C) | (a) R11d sobre el inicio ya movido: `plafec` final antes del pedido, con los dos avisos; (b) rechazo `mes_antes_del_inicio`, sin escribir | (a): es lo que pasaría en dos peticiones seguidas (mover y luego registrar) y no pierde nada; la respuesta enseña el `plafec` final | |

**v5 aprobada por el humano el 2026-12-09. v6 pendiente de su aprobación** (D12 decidida; D13 abierta).
