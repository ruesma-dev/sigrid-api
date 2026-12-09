# F-026 · Diseño: `POST /api/sigrid/planificacion` (v6.1, aprobada por el humano el 2026-12-09)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, `obrparpre.planif`, `obrfasamb.plafec`/`planif` y `dbo.log`) y **4** (contrato público nuevo, para Control de
Costes, Claude y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones:
[`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M117). v3-v5: D1-D11 (v5 aprobada el 2026-12-09). **v6 (2026-12-09):**
T0 (M116) midió que el escritorio, al cambiar el inicio, solo cambia `plafec`; el humano amplía el endpoint a seis operaciones
combinables (mover el bloque, ampliar por delante, alargar, mover paquetes o una partida, editar). **v6.1** (humano, 2026-12-09, tras
la revisión, que reprodujo que E y G de §7 rompían R21): D13 pasa a (b) y el inicio de un paquete se calcula sin sus editadas.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Dónde guarda Sigrid el reparto? | `obrparpre.planif` (`text`) de la fila (obra, partida, ámbito, fase 0): % ACUMULADO por mes, `|`; anclado en `obrfasamb.plafec`, con `obrfasamb.planif` = nº de periodos (M108). Posición 1 = mes de `plafec`; el datamart no lee N (M116) |
| ¿Qué escribe el escritorio? (T0, M116) | Editar: solo la cadena de esa partida. Alargar: solo `planif`. Cambiar el inicio (atrás o adelante): solo `plafec`, ninguna cadena ni N. Nunca `log`. «Desplazar» una partida: solo su cadena, con `0|` delante, como R11g; no hay «desplazar capítulo» (M117) |
| ¿Qué manda la app? | Obra, un ámbito y una o varias operaciones: `cabecera.inicio` (`mover` o `ampliar`), `cabecera.fin`, `paquetes` (capítulo o partidas con su `nuevo_inicio`) y `partidas` editadas (unidad y `{mes, valor}`) |
| ¿Qué pone la API? | El orden de §7, posiciones, acumulado, texto (M110), avisos, transacción, relectura y `log`; no crea la planificación (D4) |
| ¿Qué no toca? | El mes de lo no afectado (D2), medición, precio, otras fases, master, estructura, la fila de `obrparpre` de un capítulo (salvo los `0` de R11d) |

## 2. Encaje en la arquitectura

Patrón de `sigrid/comparativo` (F-020): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo **puro** de sentencias, plan de cabecera,
desplazamientos, conversión y texto. Del código existente solo **importa** `hora_local_de_madrid` (`albaran_compra_statements`) y el
patrón de 400 sin `input`/`ctx` de F-008/F-020. Infraestructura: nada nuevo. **Límite de microservicio:** dentro: escritura de
dominio sobre Sigrid; el reparto y las fechas son del llamante, que lee Sigrid por `sql/read`. Crear la fila de `obrfasamb` o el
presupuesto es estructura (F-023, D10); crear la planificación es del escritorio (D4).

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/planificacion_models.py` | domain | `PlanificacionRequest`, `CabeceraIn` (`inicio`, `fin`), `InicioIn` (`modo`, `mes`), `PaqueteIn`, `PartidaPlanIn`, `PartidaRefIn` (`partida` xor `codigo`), `MesIn`, `PlanificacionError(ValueError)` con `codigo` y `details` |
| `application/use_cases/planificacion_statements.py` | application | SQL constante `LP1`-`LP5` y `EP1`-`EP7` con `?`, validado con `DatabaseReferenceGuard`; funciones puras de §6-§7 |
| `application/use_cases/update_planificacion_use_case.py` | application | `UpdatePlanificacionUseCase.run(request)` |
| `tests/f026_dobles.py`, `tests/f026_oraculo_datamart.py` | tests | `SqlRepository` doblado; copia literal de `explotar_planif` (F-157) con su origen en la cabecera |
| `tests/test_f026_{models,settings,statements,cabecera,paquetes,use_case,transaccion,route,oraculo}.py` | tests | sin red ni BBDD |
| `specs/F-026-planificacion-valorada/verificacion_manual.md` | spec | Comandos exactos de T19 y T20 |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/planificacion`, `_exigir_escritura_de_planificacion` (R4), manejo de `PlanificacionError` y 400 sin `input`/`ctx` (R27); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py`, `.env.example`, `local.settings.sample.json` | `SIGRID_PLANIFICACION_WRITE_ENABLED` (False) y `SIGRID_PLANIFICACION_MAX_PARTIDAS` (8.000), sin valores reales. Nada más (R29) |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applock |
| `azure-apps/sigrid_api.md` | §4, §7, §8.13 nueva (contrato, operaciones y orden, conversión, avisos), §10, y `sigrid_conocimiento/presupuesto.yaml` (`S-PRE-PLANIF-*`: lo medido en M116). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; casos de uso, modelos y `*_statements` de F-004 a F-025
(solo se **importa** `hora_local_de_madrid`); los ajustes de las demás rutas, `APPLOCK_TIMEOUT_MS`, `DOMAIN_WRITE_MAX_RETRIES`;
`scripts/`. En `azure-apps`, `datamart_seg_anual.md` es del datamart: la regla de lectura no cambia.

## 6. Contrato, clases y funciones

**Petición** (`extra="forbid"`, números estrictos; al menos una operación, R2):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤ 24), `commit` (defecto `false`), `empresa` (> 0), `cod_obra` (1-24), `ambito` (3 \| 7) | R3-R10; un ámbito (D11) |
| `cabecera.inicio`: `{modo: "mover" \| "ampliar", mes: AAAAMM}` (opcional) | `mover`: `plafec` = ese mes, nada más (R11f, D12). `ampliar`: la planificación empieza como muy tarde ahí, con `0` delante (R11d) |
| `cabecera.fin`: `AAAAMM` (opcional) | La planificación llega como poco hasta ese mes (R11c) |
| `paquetes`: `[{capitulo: ide \| codigo_capitulo: str \| partidas: [{partida \| codigo}], nuevo_inicio: AAAAMM}]` | R11g: el primer mes con reparto del paquete pasa a `nuevo_inicio`; una partida sola = paquete de una |
| `unidad` (`porcentaje` \| `importe`), `partidas`: `[{partida \| codigo, meses: [{mes, valor}]}]` (0-120 meses) | Editar (R12-R17); `unidad` obligatoria si hay partidas; `meses` vacío = vaciar |

```json
{"database": "ruesma", "usu": "prueba", "commit": false, "empresa": 1, "cod_obra": "180501", "ambito": 3,
 "cabecera": {"inicio": {"modo": "mover", "mes": 202605}, "fin": 202703},
 "paquetes": [{"codigo_capitulo": "12", "nuevo_inicio": 202610}, {"partidas": [{"partida": 1234567}], "nuevo_inicio": 202606}],
 "unidad": "porcentaje", "partidas": [{"codigo": "11.02", "meses": [{"mes": 202605, "valor": 40}, {"mes": 202607, "valor": 60}]}]}
```

**Respuesta** (envoltorio `ok`; R26): `{"ok": true, "estado": "previsto", "committed": false, "dry_run": true, "obra": {…},
"ambito": 3, "cabecera": {"acciones": ["movida", "alargada"], "plafec_anterior": 20260401, "periodos_anteriores": 9, "plafec":
20260501, "periodos": 11, "movimiento": {"inicio_anterior": 202604, "inicio_pedido": 202605, "meses": 1}}, "mes_inicial": …,
"partidas": [{"partida": …, "codigo": "11.02", "cambia": true, "planif": "0.4|0.4|1|0|…"}], "paquetes": [{"indice": 0,
"inicio_anterior": 202609, "inicio": 202610, "meses": 1, "partidas": [{…}], "sin_fila": 0}], "filas_desplazadas": 0, …,
"avisos": [{"codigo": "planificacion_movida", …}, {"codigo": "paquete_movido", …}]}`. Error: `details: {type, codigo:
"partidas_no_validas", partidas: [{lista: "paquetes", indice: 0, codigo: "12", codigo_fallo: "capitulo_ambiguo", candidatos: […]}]}`.

```python
class UpdatePlanificacionUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, reloj: Callable[[], datetime] = ahora_utc) -> None: ...
    def run(self, request: PlanificacionRequest) -> dict[str, Any]: ...

def posicion_de_mes(mes: int, plafec: int) -> int                                   # R11
def resolver(arbol: Sequence[Nodo], filas: Mapping[int, Fila], request) -> Resueltas # R12: partidas, capítulos, descendientes, conflictos
def descendientes(arbol: Sequence[Nodo], capitulo: int) -> list[int]                # R11g: `tip` 1 bajo `padide`, recursivo y sin ciclos
def meses_con_reparto(texto: str | None, plafec: int) -> tuple[int, int] | None     # R11: primer y último mes ≠ 0
def plan_de_cabecera(cab, inicio, fin, editadas, paquetes) -> PlanCabecera          # R11f, R11d, R11g (d de cada paquete), R11c, R11e
def desplazar(texto: str | None, d: int, n: int) -> str | None                      # d > 0: `0|` delante; d < 0: quita |d| (exige `0`); quita `0` finales > n
def decimal_de_sigrid(valor: float | None) -> Decimal                               # 15 cifras significativas (R14)
def total_de_partida(can: float, pre: float, decp: int, deci: int) -> Decimal       # R14
def acumulados(partida, unidad: str, n: int, plafec: int, total: Decimal | None) -> list[Decimal]   # R13-R14
def fallos_y_avisos_de_reparto(...) -> tuple[list[dict], list[dict]]                # R14-R16, R19: solo compara
def lectura_datamart(texto: str) -> list[tuple[int, Decimal]]                       # R16: la regla de F-157, para el aviso
def texto_planif(acum: Sequence[Decimal], primera: int, ultima: int, n: int, uno_final: bool) -> str  # R17
def formato_numero(valor: Decimal) -> str                                           # R17
def tiene_reparto(texto: str | None) -> bool                                        # R11g, R20
def en_bloques_update(filas: Sequence[tuple[int, str]], obride: int, amb: int) -> list[tuple[str, list]]  # R23
def construir_log(*, emp, usu, obra_cod, obra_res, resumen, instante) -> dict      # R24: resumen solo con códigos y cifras
```

**Orden de validación** (cada fallo para ahí, salvo los de R12, que se acumulan): R7 → R6 `usu` → R8 obra → R9 bloqueo → R10 fila
del ámbito → R11b planificación creada → R12 partidas, capítulos y conflictos → plan de cabecera (§7, con `mes_antes_del_inicio`) →
R11e → R13-R16 reparto →
textos y diferencias (R17, R21) → previa o transacción. **Cifras de la respuesta** (revisión, O1-O4): `cabecera.periodos_anteriores`
es la N original y el aviso `planificacion_alargada` da la N justo antes de alargar (ya ampliada); `filas_desplazadas` de la respuesta
son las filas no editadas reescritas por R11d o un paquete, y la del aviso de R11d, todas las que reciben `0` (editadas incluidas);
`partidas_no_enviadas` y `no_enviadas_con_reparto` cuentan solo `tip` 1; vaciar no avisa `reparto_no_suma_total` (D3).

## 7. Orden de aplicación, conversión y texto

Todo mes de la petición es de calendario; «mes editado» = mes con `valor` ≠ 0 (uno a 0 no amplía, no alarga ni rechaza).
`plafec`/`N` iniciales, cadenas actuales; los pasos van **siempre en este orden**:

| Paso | Qué | `plafec` | `N` | Cadenas |
|---|---|---|---|---|
| 1 · mover (R11f) | `inicio.modo` `mover` (al mes de `plafec`, no mueve). Con `mover`, **también al mismo mes**, un mes editado o un `nuevo_inicio` antes de `mes` → `mes_antes_del_inicio`, sin escribir (D13 (b)) | día 1 de `mes` | igual | intactas: **todo** cambia m meses (como el escritorio) |
| 2 · calcular | S de cada paquete (primer mes ≠ 0 de sus partidas con reparto **no editadas**, calendario del paso 1) y su d = `nuevo_inicio` − S | — | — | — |
| 3 · ampliar (R11d) | sin `mover`: el más temprano de `ampliar.mes`, los `nuevo_inicio` de paquetes con d ≠ 0 y los meses editados, antes de `plafec` (e meses) | día 1 de ese mes | `N + e` | **todas** las no vacías: e `0|` delante |
| 4 · paquetes (R11g) | desplazar d cada cadena con reparto no editada del paquete | igual | igual | solo esas |
| 5 · alargar (R11c) | el más tardío de `fin`, los meses editados y el último ≠ 0 de las desplazadas, tras el periodo N | igual | su posición | intactas; las desplazadas pierden los `0` finales > N |
| 6 · editar (R12-R17) | texto de N posiciones con la cabecera final | — | — | las editadas: R17 escribe la cadena entera; la de un paquete no se desplaza (D16 (b)) |

Tras el paso 5, `N` ≤ 120 (R11e). En el paso 4, d < 0 solo quita `0`: el paso 3 ya adelantó `plafec` lo bastante. Ningún paso
acorta `N` ni retrasa `plafec`, salvo `mover`. Mover hacia atrás una partida con reparto en las primeras posiciones es siempre
«ampliar y desplazar» (ejemplo F). Una partida editada no mueve su paquete ni se mueve con él (ejemplo G). Cada paso es absoluto y
nada de lo que escribe cambia lo que lee el siguiente envío: cada ejemplo, enviado dos veces, da `sin_cambios` la segunda (R21).

**Ejemplos** (OBRA PRUEBA 5, COSTE: `plafec` 20260401, N 9 = abril a diciembre de 2026). Partidas: P = `0|0|0.5|1|0|0|0|0|0`
(junio 50 %, julio 100 %), Q = `1` (abril 100 %); capítulo 12 con X = `0|0|0|0|0.3|0.6|1|0|0` y Y = `0|0|0|0|0|0|0.5|1|0` (S = agosto).

- **A · mover el bloque:** `inicio` `{mover, 202606}` → `plafec` 20260601; ninguna cadena; P cae en agosto-septiembre. Deshacer:
  `{mover, 202604}`. Repetir: `meses` 0, `sin_cambios`.
- **B · ampliar por delante:** `{ampliar, 202602}` → `plafec` 20260201, N 11, `0|0|` delante de todas: P `0|0|0|0|0.5|1|0|0|0|0|0`,
  Q `0|0|1`; nada cambia de mes. Repetir (o `{ampliar, 202603}`): nada.
- **C · alargar:** `fin` 202703 → N 12; cadenas intactas. `fin` 202611: nada.
- **D · capítulo 12 dos meses adelante:** `nuevo_inicio` 202610 → d = +2: X `0|0|0|0|0|0|0.3|0.6|1`, Y `0|0|0|0|0|0|0|0|0.5|1` (enero de
  2027 → N 10, `alargada`); los `0` finales sobrantes se quitan. P y Q intactas. Repetir: S = octubre, nada.
- **E · mover y editar antes del nuevo inicio (D13 (b)):** `{mover, 202605}` y 11.02 con 100 % en 202604 → `mes_antes_del_inicio`,
  nada escrito (con D13 (a), cada reintento volvía a mover y ampliar: N 10, 11, 12…). Lo mismo en dos peticiones, cada una
  idempotente: (1) `{mover, 202605}` → `plafec` 20260501; (2) 11.02 en 202604 → ampliar 1: `plafec` 20260401, N 10, `0|` delante.
- **F · Q un mes atrás (reparto en la posición 1):** paquete `{partidas: [Q], nuevo_inicio: 202603}` → d = −1; paso 3: e = 1,
  `plafec` 20260301, N 10, `0|` delante de todas (Q `0|1`); paso 4: Q pierde un `0` → `1` (marzo). Las demás, en su mes.
- **G · capítulo 12 con X editada (D16 (b)):** `nuevo_inicio` 202612 y X con 100 % en 202605 → S sale solo de Y (octubre), d = +2:
  Y `0|0|0|0|0|0|0|0|0.5|1` (N 10); X = `0|1|0|0|0|0|0|0|0|0` (`editada: true`). Repetir: S = diciembre, nada. Con 202610 (el de D),
  d = 0: Y ya empieza en octubre. Si todas las del paquete están editadas, el paquete no mueve nada (`paquete_sin_reparto`).

**Conversión (R13-R16).** `mov[p]` = `valor` del mes p. `porcentaje`: `A(k) = Σ mov[i ≤ k] / 100` (exacto). `importe`: `A(k) =
R8(Σ mov[i ≤ k] / T)` en precisión 40, dividiendo el acumulado. Dentro de la tolerancia de R15, el último mes con movimiento se fija
a `1`; si no, aviso y el `A` real. D9 (b): nada se rechaza; se relee con `lectura_datamart` y cada mes que no da `R6(A(k))` (o pasa
de 2,5) va al aviso de R16.

**Texto (R17).** Posiciones `1..N`: `0` antes de la primera con movimiento; `A(k)` hasta la última (repetido sin movimiento); `0`
después. `formato_numero`: `quantize(1E-8, ROUND_HALF_UP)`, `format(…, "f")`, sin ceros ni punto finales, `-0` → `0`. Ejemplo
(N 8, mes 1 = 202610): 40 en 202611, 35,5 en 202612, 24,5 en 202702 → `0|0.4|0.755|0.755|1|0|0|0`; con 90 en total (aviso):
`…|0.9|0|0|0`. Por qué: es lo que escribe la UI (M110) y la rejilla de Sigrid y la regla de F-157 lo leen igual (M116): un
positivo es literal, un 0 intermedio es 0, un 0 final o una posición que falta repite el último valor. Por eso quitar `0`
finales (paso 5) o poner `0` delante (paso 3) no cambia la lectura; lo que el datamart lee distinto se avisa (R16).

**Total (R14).** `decimal_de_sigrid` usa `format(x, ".15g")`, como el `float8::numeric` del datamart; `T = (can ·
pre.quantize(10^-decp)).quantize(10^-deci)`, mitad hacia arriba. `impcoe` no interviene (0 en toda la fase 0, M112).

## 8. SQL y transacción

Sin SQL de esquema ni fichero `NN_*.sql`: DML parametrizado en constantes Python, capa application, contra `ruesma`.

**Lecturas (antes de la transacción):** `LP1` `usu`; `LP2` obra (`con` 42 sin baja + `obr.blofaspla`, `decp`, `deci`, `con.res`);
`LP3` `obrfasamb` de fase 0 y `amb = ?` (`ide`, `act`, `est`, `plafec`, `planif`); `LP4` el árbol de la obra (`obrparpar`: `ide`,
`padide`, `tip`, `cod`; unos miles de filas) para resolver ide, códigos y descendientes en Python; `LP5` todas las filas de
`obrparpre` del ámbito y fase 0 (`ide`, `paride`, `can`, `pre`, `CAST(planif AS varchar(max))`), para paquetes, R11d y R20.

**Transacción (`run_in_write_transaction`, `work` reentrante).** Applocks en orden fijo: `SIGRID_PLANIF_<obr.ide>` y
`SIGRID_IDE_log` (el último, como en F-008/F-009/F-020). Dentro:

1. `EP1` relee `obr.blofaspla` y `obrfasamb`; `EP2` relee las filas de `obrparpre` del ámbito y fase 0 con `UPDLOCK, HOLDLOCK`. Si
   algo de R22 cambió → `planificacion_modificada`.
2. Recalcula el plan (§7), los textos y las diferencias con lo releído (puro). Nada distinto → ROLLBACK, `sin_cambios`.
3. `EP3`: `UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?` (si cambia la cabecera).
4. `EP4`: `UPDATE pp SET planif = CAST(v.t AS varchar(max)) FROM dbo.obrparpre pp JOIN (VALUES (?, ?), …) AS v(ide, t) ON pp.ide =
   v.ide WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = 0`, ≤ 1.000 filas (2.003 parámetros) por sentencia.
5. `EP5` `MAX(ide)` de `log` con `UPDLOCK, HOLDLOCK` y `EP6` `INSERT` de la fila de R24.
6. `EP7` relectura (R25): cabecera, `ide` y `CAST(planif AS varchar(max))` de lo escrito y el `log`; letra a letra.

Al tope (8.000 editadas, o 3.361 desplazadas): ≤ 16 `UPDATE`. Mientras dura, el `UPDLOCK` hace esperar al escritorio que guarde la
planificación de esa obra; el applock de `log` frena un instante a `sigrid/albaran`, `factura` y `comparativo`. La traza mide
`duracion_transaccion_ms` y `sentencias` (R28); T20 los anota.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto. **Reversible por la API** casi todo:
  mover el bloque, con el inicio anterior; un paquete, con su `inicio_anterior` (lo da la respuesta); un reparto, reenviándolo. No
  deshace lo que amplían R11d y R11c (N y los `0` delante, que se leen igual): antes de grabar (T20) se guardan `plafec`, `planif`
  y las cadenas fuera del repositorio, y se restaura en el escritorio o con `sql/write` autorizado.
- **Mover el bloque cambia de mes todo el ámbito**, también lo que la app no ve: solo con `modo: "mover"` explícito, previa, aviso
  `planificacion_movida`, `movimiento` en la respuesta y `movida ±m` en el `log`. `ampliar` y `mover` son dos operaciones distintas
  sobre `plafec`: el nombre del modo lo hace explícito, nunca se deduce.
- **R11d no es lo que hace el escritorio** (M116): se mantiene (opción A del humano, 2026-12-09; la B era hacer como el
  escritorio, solo `plafec`, que mueve de mes lo no enviado: hoy es la operación `mover`) porque es la única forma de cumplir D2; reescribe todas las cadenas no vacías del ámbito (hasta 3.361), en la misma transacción, con relectura.
- **Paquetes:** el capítulo se resuelve en Python con el árbol (`padide`), sin CTE recursivo; un ciclo o un nodo huérfano se
  ignora y se cuenta. La fila del capítulo no se desplaza (casi nunca tiene reparto, M112). «Desplazar» del escritorio
  con una partida pone `0|` delante de su cadena, como R11g (M117, T0b); hacia atrás no se midió y por capítulo no existe (R18).
- **Abiertos del datamart (no bloquean, M116):** si la pantalla de Sigrid corta la cadena en N (R11d sube N; mover no lo cambia: no
  afecta); si la planificación de compras (`dncpro`) toca `planif` (no medido); 180501 se congela en el datamart entre semana (F-025
  del datamart): T20 lee `stg.plan_mensual_fase0` tras el fin de semana.
- **Carrera con el escritorio:** gana el último (D8); dentro de la transacción las filas están bloqueadas.
- **Precisión:** 8 decimales como Sigrid; en partidas de más de 2 M€ el importe releído puede diferir algún céntimo (R19).
- **Descartado:** acortar `N`; mover las cadenas al cambiar el inicio (el escritorio no lo hace; para eso está `ampliar`);
  desplazamiento relativo de paquetes (D14); reparto en fracciones (D7); alta de la fila de `obrfasamb` (D10); crear (D4).
- **Fuera de alcance:** copiar, consolidar o eliminar la planificación; fases ≠ 0; master; ámbitos ≠ 3 y 7; reparto de capítulos.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/planificacion` (contrato público), con las seis operaciones.
- **Tablas de Sigrid escritas por un endpoint de dominio por primera vez:** `obrparpre` (solo `planif`) y `obrfasamb` (solo
  `plafec`, `planif`); además `log`. **App Settings nuevas:** `SIGRID_PLANIFICACION_WRITE_ENABLED` y `..._MAX_PARTIDAS`.
- **Consumidor de lectura afectado:** `datamart-seg-anual` (`stg.plan_mensual_fase0`, F-157) lee lo escrito; sin cambio de contrato:
  el texto cumple su regla (R18) y mover el bloque es lo que hace el escritorio (posición k = `plafec` + k − 1, recalculado en cada
  construcción, M116). No se toca su documento.
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` (§4, §7, §8.13, §10) y `sigrid_conocimiento/presupuesto.yaml`, `git
  pull --rebase` antes, commit aparte en `azure-apps`; push del humano.

## 11. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Cómo identifica la app la partida | (a) `ide`; (b) código; (c) cualquiera | (a) | (c), con `partida_ambigua` y `candidatos`; v6: igual para capítulos (humano, 2026-12-02) |
| D2 Partidas no afectadas | (a) no cambian de mes, se cuentan; (b) se vacían | (a) | (a): solo reciben los `0` de R11d; con `mover` cambian de mes todas, que es lo pedido (humano, 2026-12-02; v6) |
| D3 Suma del reparto | (a) 100 % o vacía; (b) cualquiera, con aviso | (a) | (b) `reparto_no_suma_total` (humano, 2026-12-02) |
| D4 Sin crear o meses fuera | (a) rechazo; (b) crear o ampliar | (a) | Sin crear: (a) `planificacion_no_creada`, para toda operación; fuera: (b), alargar y ampliar con aviso. R11d no imita al escritorio (M116): opción A del humano (2026-12-09) |
| D5 `dbo.log` | (a) una fila `ope 6` por petición con cambios; (b) ninguna | (a) | (a) (humano, 2026-12-02) |
| D6 `obr.blofaspla` ≠ 0 | (a) rechazo; (b) se ignora | (a) | (a) (humano, 2026-12-02) |
| D7 Unidad del porcentaje | (a) puntos; (b) fracción | (a) | (a) (humano, 2026-12-02) |
| D8 Concurrencia con el escritorio | (a) gana el último; (b) precondición | (a) | (a) (humano, 2026-12-02) |
| D9 Acumulados que el datamart lee distinto | (a) rechazar algunos; (b) avisar de todo | (a) | (b) `lectura_datamart_distinta` (humano, 2026-12-02); Sigrid tampoco valida (M116) |
| D10 Sin fila de `obrfasamb` de fase 0 | (a) `fase_sin_cabecera`; (b) alta | (a) | (a) (humano, 2026-12-02) |
| D11 Ámbitos por petición | (a) uno; (b) uno o dos | — | (a) (humano, 2026-12-09) |
| D12 Mover el bloque | (a) mes de inicio nuevo, solo `plafec`; (b) no | — | (a), en los dos sentidos, idempotente, combinable y primero; v6 lo pone en `cabecera.inicio` con `modo: "mover"` (humano, 2026-12-09) |
| D13 Mes editado o `nuevo_inicio` de paquete antes del inicio ya movido (ej. E) | (a) ampliar (R11d) sobre el inicio movido, con avisos; (b) rechazo `mes_antes_del_inicio` | (a): da lo mismo que dos peticiones seguidas y no pierde nada | (b) (humano, 2026-12-09, v6.1): la (a), decidida antes ese día, no era idempotente (ejemplo E, revisión) |
| D14 Cómo se mueve un paquete | (a) `nuevo_inicio` absoluto: el primer mes con reparto del paquete pasa ahí, todas sus partidas el mismo d; (b) `desplazar_meses` relativo; (c) los dos | (a): idempotente como el bloque (un reintento tras un corte no mueve dos veces); la respuesta da `meses` e `inicio_anterior` para deshacer | (a) (humano, 2026-12-09) |
| D15 `ampliar` o `fin` que no amplían | (a) nada (idempotente); (b) rechazo | (a): nunca acorta y repetir no falla | (a) (humano, 2026-12-09) |
| D16 Partida en dos operaciones (editada y en un paquete, o en dos paquetes) | (a) rechazo `partida_repetida`; (b) primero el paquete y luego la edición | (a): el resultado de (b) no es evidente para la app | (b): la edición gana y sustituye la cadena entera; v6.1: la editada no cuenta para el inicio del paquete ni se desplaza, para que el reintento dé `sin_cambios` (ejemplo G) (humano, 2026-12-09). Sigue siendo `partida_repetida` la misma partida en dos paquetes (también vía capítulos: no hay orden con sentido entre dos `nuevo_inicio`) o editada dos veces |
| D17 Medir «Desplazar» del escritorio (partida y capítulo) en OBRA PRUEBA 5 antes de T6 (T0b) | (a) sí, solo lecturas del agente; (b) no | (a): barato; si quita `0` finales o recorta distinto, se ajusta el formato, no el diseño | (a): T0b antes de T6 (humano, 2026-12-09) |

**v5, v6 y v6.1 aprobadas por el humano el 2026-12-09** (D1-D17 decididas).
