# F-026 · Diseño: `POST /api/sigrid/planificacion` (v1)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpre.planif` y `dbo.log`) y **4** (contrato público nuevo, para Control de Costes, Claude y otras apps).
Requisitos: [`requirements.md`](requirements.md). Mediciones: [`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M114).

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde guarda Sigrid el reparto? | `obrparpre.planif` (texto `text`) de la fila (obra, partida, ámbito, fase 0): % ACUMULADO por periodo, `|`; anclado en `obrfasamb.plafec`, con `obrfasamb.planif` = nº de periodos (M108) |
| ¿Periodo? | El mes. Posición 1 = mes de `plafec` (M108; el datamart, validado al céntimo, igual) |
| ¿Qué más cambia? | Nada medible: sin totales derivados (`rob`, `roe` a 0 o vacías), sin `log` de la rejilla (M111). T0 lo confirma |
| ¿Qué manda la app? | Obra, ámbito(s), unidad y, por partida (`obrparpar.ide`), `{mes, valor}` |
| ¿Qué pone la API? | Posición de cada mes, acumulado, texto con el formato de Sigrid (M110), transacción, relectura y `log` (D5) |
| ¿Qué no toca? | Partidas no enviadas, cabecera de la planificación, medición, precio, otras fases, master, estructura |

## 2. Encaje en la arquitectura

Patrón de `sigrid/comparativo` (F-020): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** de sentencias, conversión y texto. Del
código existente solo **importa** funciones probadas: `hora_local_de_madrid` (`albaran_compra_statements`) para `fec`/`hor` del `log`,
y el patrón de 400 sin `input`/`ctx` de F-008/F-020. Infraestructura: nada nuevo (`UPDATE … FROM … JOIN (VALUES …)` es SQL
parametrizado normal).

**Límite de microservicio:** dentro. Es escritura de dominio sobre Sigrid; el reparto (qué meses, qué %) es del llamante, que lee
Sigrid por `sql/read`. No se diseña aquí crear ni mover la planificación (proceso del escritorio, D4) ni el presupuesto (F-023).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/planificacion_models.py` | domain | `PlanificacionRequest`, `BloqueAmbitoIn`, `PartidaPlanIn`, `MesIn`, `PlanificacionError(ValueError)` con `codigo` y `details` |
| `application/use_cases/planificacion_statements.py` | application | SQL constante `LP1`-`LP6` y `EP1`-`EP6` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6-§7 |
| `application/use_cases/update_planificacion_use_case.py` | application | `UpdatePlanificacionUseCase.run(request)` |
| `tests/f026_dobles.py`, `tests/f026_oraculo_datamart.py` | tests | `SqlRepository` doblado; copia literal de `explotar_planif` (F-157) con su origen en la cabecera |
| `tests/test_f026_{models,settings,statements,use_case,transaccion,route,oraculo}.py` | tests | sin red ni BBDD |
| `specs/F-026-planificacion-valorada/verificacion_manual.md` | spec | Comandos exactos de T0, T19 y T20 |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/planificacion`, `_exigir_escritura_de_planificacion` (R4), manejo de `PlanificacionError` y 400 sin `input`/`ctx` (R27); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_PLANIFICACION_WRITE_ENABLED` (False) y `SIGRID_PLANIFICACION_MAX_PARTIDAS` (8.000). Nada más (R29) |
| `.env.example`, `local.settings.sample.json` | Las dos, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applock |
| `azure-apps/sigrid_api.md` | §4 (ruta), §7 (ajustes), sección nueva del contrato (§8.13), §9 (modelo: `planif`, `plafec`, `planif` de `obrfasamb`), §10 (consumidores). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; los casos de uso, modelos y `*_statements` de F-004 a
F-025 (solo se **importa** `hora_local_de_madrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS` y `DOMAIN_WRITE_MAX_RETRIES`;
`scripts/`. En `azure-apps`, `datamart_seg_anual.md` es del datamart: no se toca (la regla de lectura no cambia).

## 6. Contrato, clases y funciones

**Petición** (`PlanificacionRequest`, `extra="forbid"`, números estrictos; todo obligatorio salvo `commit`):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`) | R3-R6 |
| `empresa` (> 0), `cod_obra` (1-24) | R8 |
| `planificaciones` (1-2): `{ambito: 3 \| 7, unidad: "porcentaje" \| "importe", partidas: [...]}` | Un bloque por ámbito (R2) |
| `partidas` (≥ 1): `{partida: int > 0, meses: [{mes: AAAAMM, valor}]}` (0-120 meses) | `meses` vacío = vaciar (R15) |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "0726",
 "planificaciones": [
  {"ambito": 3, "unidad": "porcentaje", "partidas": [
    {"partida": 1234567, "meses": [{"mes": 202611, "valor": 40}, {"mes": 202612, "valor": 35.5}, {"mes": 202702, "valor": 24.5}]}]},
  {"ambito": 7, "unidad": "importe", "partidas": [
    {"partida": 1234567, "meses": [{"mes": 202611, "valor": 1500.00}, {"mes": 202701, "valor": 2250.00}]}]}]}
```

**Respuesta** (envoltorio `ok` de las demás rutas). Ejemplo ilustrativo con `plafec` 20261001 y 8 periodos en COSTE:

```json
{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {"cod": "0726", "ide": 2817778},
 "ambitos": [{"ambito": 3, "plafec": 20261001, "periodos": 8, "mes_inicial": 202610, "mes_final": 202705,
   "partidas_enviadas": 1, "partidas_cambiadas": 1, "partidas_sin_cambios": 0,
   "partidas_no_enviadas": 1550, "no_enviadas_con_reparto": 1350,
   "partidas": [{"partida": 1234567, "cambia": true, "planif": "0|0.4|0.755|0.755|1|0|0|0"}]}, {"ambito": 7, "...": "..."}],
 "avisos": []}
```

Error: `{"ok": false, "error": "…", "details": {"type": "PlanificacionError", "codigo": "partidas_no_validas", "partidas":
[{"ambito": 7, "indice": 0, "partida": 1234567, "codigo": "reparto_no_cuadra", "esperado": "3750.50", "diferencia": "-0.50"}]}}` (Σ = 3.750,00 frente a T = 3.750,50).

```python
class UpdatePlanificacionUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings,
                 reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PlanificacionRequest) -> dict[str, Any]: ...

def posicion_de_mes(mes: int, plafec: int) -> int                                  # R11
def decimal_de_sigrid(valor: float | None) -> Decimal                              # 15 cifras significativas, None → 0 (R14)
def total_de_partida(can: float, pre: float, decp: int, deci: int) -> Decimal      # R14
def acumulados(partida: PartidaPlanIn, unidad: str, n: int, plafec: int,
               total: Decimal | None) -> list[Decimal]                             # R13-R14: A(1..N), sin redondear el 1 final
def fallos_de_reparto(...) -> list[dict]                                           # R12, R14-R16: solo compara, no escribe
def texto_planif(valores: Sequence[Decimal], meses_con_movimiento: set[int], n: int) -> str  # R17
def formato_numero(valor: Decimal) -> str                                          # R17: 8 decimales, sin ceros ni -0
def avisos_de_redondeo(total: Decimal, acum: Sequence[Decimal], meses) -> list[dict]       # R19
def tiene_reparto(texto: str | None) -> bool                                       # R20: algún valor > 0
def en_bloques_update(filas: Sequence[tuple[int, str]], obride: int, amb: int) -> list[tuple[str, list]]  # R23
def construir_log(*, emp, usu, obra_cod, obra_res, resumen, instante) -> dict     # R24
```

**Orden de validación** (cada fallo para ahí, salvo los de partida, que se acumulan): R7 → R6 `usu` → R8 obra → R9 bloqueo → R10
fase de cada ámbito → R12 partidas (existencia, `tip`, fila, meses) → R14-R16 reparto → textos y diferencias (R17, R21) → previa o
transacción.

## 7. Conversión y texto

Para cada partida, con `p(M)` de R11 y los `valor` en `Decimal`:

1. `mov[p]` = suma de los `valor` del mes p (uno por mes, R2). Meses con movimiento: `{p | mov[p] ≠ 0}`; vacío → texto de N ceros.
2. `porcentaje`: `A(k) = Σ mov[i ≤ k] / 100` (exacto: ≤ 6 decimales en puntos dan ≤ 8 en fracción). `importe`: `A(k) =
   R8(Σ mov[i ≤ k] / T)` con el cociente en precisión 40; el `Σ` acumulado se divide entero, **no** se suman fracciones redondeadas.
3. Comprobaciones de R15 (sobre `Σ mov`) y R16 (sobre cada `A(k)` de las posiciones primera..última con movimiento).
4. Texto: posiciones `1..N`; `0` antes de la primera con movimiento; `A(k)` entre la primera y la penúltima; `1` en la última; `0`
   después. `formato_numero`: `quantize(1E-8, ROUND_HALF_UP)`, `format(…, "f")`, quitar ceros y punto finales, `-0` → `0`.

Ejemplo (porcentaje, N = 8, mes 1 = 202610): 40 en 202611, 35,5 en 202612, 24,5 en 202702 → `mov` en p 2, 3 y 5 → `0|0.4|0.755|
0.755|1|0|0|0`. Con la regla del datamart: 0; 0,4; 0,755; 0,755; 1; 1; 1; 1 (los ceros finales arrastran el último positivo).

Por qué así: es lo que escribe la UI (M110: ceros antes, repetido en medio, ceros después, 8 decimales) y la regla de F-157 lo lee
sin pérdida: un positivo es literal y un 0 final arrastra. Un 0 entre positivos se lee como 0 literal, así que solo aparece si el
acumulado es 0 de verdad. Lo que no se puede representar (acumulado negativo, o volver a 0 al final) se rechaza (R15-R16).

**Total (R14).** `decimal_de_sigrid` usa `format(x, ".15g")`, como el `float8::numeric` de PostgreSQL con que el datamart lee
`can` y `pre`; `T = (can · pre.quantize(10^-decp)).quantize(10^-deci)`, mitad hacia arriba. `impcoe` no interviene: 0 en toda la
fase 0 (M112).

## 8. SQL y transacción

Sin SQL de esquema ni fichero `NN_*.sql`: DML parametrizado en constantes Python, capa application, contra `ruesma`.

**Lecturas (previa y commit, antes de la transacción):** `LP1` `usu`; `LP2` obra: `con` 42 de la empresa sin baja + `obr.blofaspla`,
`decp`, `deci` y `con.res`; `LP3` `obrfasamb` de la obra con `fas` 0 y `amb IN (3, 7)` (`ide`, `amb`, `act`, `est`, `plafec`,
`planif`); `LP4` `obrparpar` por `ide IN (…)` (`ide`, `obride`, `tip`); `LP5` `obrparpre` de fase 0 por `obride`, `amb` y `paride IN
(…)` (`ide`, `paride`, `can`, `pre`, `CAST(planif AS varchar(max))`); `LP6` por ámbito, cuántas partidas (`tip` 1) tienen fila y
cuántas reparto (`planif` con algún dígito 1-9), para R20 (se restan las enviadas en memoria). Los `IN` van en trozos de ≤ 2.000.

**Transacción (`run_in_write_transaction`, `work` reentrante).** Applocks en orden fijo: `SIGRID_PLANIF_<obr.ide>` (serializa las
peticiones a una misma obra) y, con D5 (a), `SIGRID_IDE_log` (el último, como en F-008/F-009/F-020). Dentro:

1. `EP1` relee `obr.blofaspla` y las filas de `obrfasamb` con `UPDLOCK, HOLDLOCK`; `EP2` relee las de `obrparpre` (`can`, `pre`,
   `planif`) de las partidas enviadas con `UPDLOCK, HOLDLOCK`. Si algo de R22 cambió → `planificacion_modificada`.
2. Recalcula textos y diferencias con lo releído (puro). Ninguna diferencia → ROLLBACK, `sin_cambios` (R21).
3. `EP3`: `UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp JOIN (VALUES (?, ?), …) AS v(ide, t) ON pp.ide =
   v.ide WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = 0`, ≤ 1.000 filas (2.002 parámetros) por sentencia.
4. `EP4` `MAX(ide)` de `log` con `UPDLOCK, HOLDLOCK` y `EP5` `INSERT` de la fila de R24 (D5 (a)).
5. `EP6` relectura (R25): `ide`, `CAST(planif AS varchar(max))` de las filas escritas y el `log` por `ide`; se compara letra a letra.

Al tope (8.000 partidas): 8 `UPDATE` y 4 lecturas de relectura. Mientras dura, el `UPDLOCK` sobre esas filas hace esperar al
escritorio que guarde la planificación de la misma obra; el applock de `log` frena un instante a `sigrid/albaran`, `sigrid/factura` y
`sigrid/comparativo`. La traza mide `duracion_transaccion_ms` y `sentencias` (R28), y T20 los anota.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. Reversible: antes de grabar (T20) se
  guarda el `planif` anterior fuera del repositorio y se puede volver a escribir con la propia API.
- **Lo que no se ve (M111):** si la rejilla escribiera algo más al guardar, la API lo dejaría sin hacer. T0 lo comprueba en la 0404
  antes de implementar; si aparece, **para y se vuelve a proponer**.
- **Carrera con el escritorio:** la UI no toma nuestros applocks; gana el último que escribe (D8). Dentro de la transacción las filas
  están bloqueadas y la relectura garantiza lo escrito.
- **Precisión:** 8 decimales como Sigrid; con partidas de más de 2 M€ el importe releído puede diferir algún céntimo (aviso R19).
- **Partidas sin fila en un ámbito o capítulos:** se rechazan; crear filas es F-023.
- **Descartado:** escribir el acumulado repetido hasta el final (M110: la UI pone ceros; las dos se leen igual, se imita a la UI);
  identificar por código (ambiguo en 30 obras); reparto en fracciones (D7); alargar `obrfasamb.planif` desde la API (D4).
- **Fuera de alcance:** crear, desplazar, copiar, consolidar o eliminar la planificación (procesos del escritorio); fases ≠ 0;
  master; ámbitos distintos de 3 y 7; planificar capítulos; `rob`/`roe`.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/planificacion` (contrato público).
- **Tabla de Sigrid escrita por primera vez por un endpoint de dominio:** `obrparpre` (solo `planif`); además `log`.
- **App Settings nuevas:** `SIGRID_PLANIFICACION_WRITE_ENABLED` y `SIGRID_PLANIFICACION_MAX_PARTIDAS`.
- **Consumidor de lectura afectado:** `datamart-seg-anual` (`stg.plan_mensual_fase0`, F-157) lee lo que escribimos; sin cambio de
  contrato porque el texto cumple su regla (R18). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` (§4, §7, §8.13 nueva, §9, §10), `git pull --rebase` antes, commit aparte
  en `azure-apps`; push del humano.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Cómo identifica la app la partida | (a) `obrparpar.ide`; (b) código, con `partida_ambigua` si se repite; (c) cualquiera de los dos | (a): único; el código se repite en 30 de 147 obras (M114) y la app ya lee Sigrid por `sql/read` | |
| D2 Partidas que no vienen | (a) no se tocan, y se cuentan en la respuesta; (b) se vacían | (a): la API registra lo que manda la app; vaciar es mandar `meses: []` | |
| D3 Suma del reparto | (a) 100 % (± 0,0001 puntos) o el total (± 0,01 €), o vacía; (b) cualquier suma, con aviso | (a): «reparto» de la partida; Sigrid acaba en 1 en el 98 % (M110) | |
| D4 Meses fuera de la planificación o planificación sin crear | (a) rechazo (`mes_fuera_de_planificacion`, `planificacion_no_creada`); (b) la API crea o alarga `obrfasamb` | (a): crear o desplazar es un proceso del escritorio con efectos sin medir | |
| D5 Anotación en `dbo.log` | (a) una fila `ope 6` en la obra por petición con cambios (R24); (b) ninguna, como la rejilla | (a): deja en Sigrid quién y cuándo cambió la planificación por la API, como las acciones de planificación (M111) | |
| D6 `obr.blofaspla` ≠ 0 | (a) rechazo `planificacion_bloqueada`; (b) se ignora | (a): sin casos hoy; respetarlo es lo prudente | |
| D7 Unidad del porcentaje | (a) puntos (12,5 = 12,5 %); (b) fracción (0,125) | (a): «% del mes» | |
| D8 Concurrencia con el escritorio | (a) gana el último; la API relee bajo bloqueo; (b) la app manda el `planif` que leyó y se rechaza si cambió | (a): sin sello en la tabla, (b) exigiría a la app mandar textos de Sigrid | |
