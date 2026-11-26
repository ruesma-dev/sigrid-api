# F-020 · Diseño: `POST /api/sigrid/comparativo` (v3)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, tablas `con`, `com`, `comlin`, `comprv`, `dco`, `dcopro`, `log`) y **4** (contrato público nuevo, consumido por
Compras y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones: [`explore_F-020.md`](../../progress/explore_F-020.md).

v3 (2026-11-26): D1-D13 decididas y **principio reforzado**: la API no calcula; registra lo que manda la app y valida formato,
existencia, que se pueda registrar y que no haya duplicados. Salen de la API los totales «como la UI» (D14), el neto con descuento
(D8), el estado inicial (D5), la fecha de hoy y el `res` compuesto de la oferta (D18). Nuevas abiertas: D14-D18.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Qué escribe la UI al crear? | `con` 46 + `com`, `comlin` ×N; por oferta `con` 12 + `dco` + `dcopro` ×N + `comprv`; `log` `ope 1` por cada `con` (M79) |
| ¿Qué manda la app? | Obra, serie, estado, fecha, resumen, actividad, tipo de contrato, empleado, `usu`; por línea necesidad, cantidad y precio de referencia; por oferta ente, forma de pago, estado, fecha, resumen, referencia, totales y, por línea, precio bruto, `dto`, neto, importe, IVA y cuota |
| ¿Qué pone la API? | `ide` y `cod` reservados, transacción, `log`, `synckey`, `pos`/`numlin`, sellos de hora y lo que la UI copia de las fichas al grabar (D13). **Ningún importe** |
| ¿Qué comprueba? | Que existe cada código e `ide`, el formato, el estado admitido (D16), que los totales cuadran (D14 (a)) y la idempotencia |
| ¿OFICINA TÉCNICA y OBJETIVO? | Se fijan en la gestión de la app y llegan como ofertas de un `ref` (`tip 40`), como cualquier otra (D3, D4) |
| ¿Firmas? | No. Las crea el proceso «Validar comparativo» del escritorio (M88-M90); la API no las lanza (D15) |

## 2. Encaje en la arquitectura

Patrón de `sigrid/factura` (F-008): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo puro de sentencias y filas. **No hereda** de
`CreateAlbaranCompraUseCase`. Importa funciones puras ya probadas: de `albaran_compra_statements` `DCA_COLUMNAS` (`dco` tiene **las
mismas 145 columnas** que `dca`, medido), `L15C_CUENTAS`, `L15D_NATURALEZA_DE_FICHA`, `naturalezas_elegidas` (sin forzadas),
`siguiente_cod`, `sellos_del_alta`, `texto_de_dto` y `resolver_cascada(contrato=None, respaldo=None, …)` para banco y dirección del
`prv`; de `parte_reclamacion_statements` `CON_COLUMNAS`; de `factura_statements` `LF12_IVAS`. **Ya no** importa `importe_con_dto`
ni `redondear_euros` para escribir: solo `Decimal` para comprobar el cuadre (R24). Infraestructura: nada nuevo.

**Límite de microservicio:** dentro. Es escritura de dominio sobre Sigrid; la lógica de compras (qué necesidades, a quién invitar,
qué precios, IVA, descuentos e importes) es del llamante, que lee Sigrid por `sql/read`.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/comparativo_models.py` | domain | `ComparativoRequest`, `LineaComparativoIn`, `OfertaIn`, `PrecioOfertaIn`, `TotalesOfertaIn`, `ComparativoResultado`, `ComparativoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/comparativo_statements.py` | application | SQL constante `LC1`-`LC15` y `EC1`-`EC12` con `?`, validado con `DatabaseReferenceGuard`; listas blancas; constructores puros; numeración; cuadre |
| `application/use_cases/create_comparativo_use_case.py` | application | `CreateComparativoUseCase.run(request)` |
| `tests/f020_dobles.py`, `tests/test_f020_{models,settings,route,statements,use_case,transaccion}.py` | tests | `SqlRepository` doblado, sin red ni BBDD |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/comparativo`, `_exigir_escritura_de_comparativos` (R4), manejo de `ComparativoError` y 400 sin `input`/`ctx` (R35); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_COMPARATIVO_WRITE_ENABLED` (False), `_PREFIJOS_REFERENCIA` ([]), `_MAX_LINEAS` (400), `_MAX_OFERTAS` (25). Solo llave, prefijos y topes técnicos (R37) |
| `.env.example`, `local.settings.sample.json` | Las cuatro, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md` | §4, §7.6, §8.12 (nueva: qué manda el llamante, cómo lo lee de Sigrid y cómo cuadra los totales), §9.6 (DNC, `ref`, ficticios, `entide`, estados y firmas), §10 (Compras). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; los casos de uso y modelos de F-004 a F-018
(`albaran_compra_statements`, `factura_statements` y `parte_reclamacion_statements` solo se **importan**); los ajustes
`SIGRID_ALBARAN_*`, `SIGRID_PROFORMA_*`, `SIGRID_FACTURA_*` y `SIGRID_DOCUMENT_ALLOWED_CONTIP`; `scripts/`. `azure-apps/compras.md`
es de Compras: no se toca.

## 6. Clases, funciones y filas

```python
class CreateComparativoUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings) -> None: ...
    def run(self, request: ComparativoRequest) -> dict[str, Any]: ...

def validar_lineas(lineas, necesidades: Mapping[int, Mapping], obra_ide: int, fichas) -> list[LineaResuelta]  # R14-R17
def validar_ofertas(ofertas, entes, formas_pago, ivas, estados) -> list[OfertaResuelta]                       # R12b-R12c, R20
def fallos_de_cuadre(oferta: OfertaIn, cantidades: Sequence[Decimal], tasas: Mapping[str, Decimal]) -> list[dict]  # R24
def estado_admitido(tip: int, est: int, serie: Mapping | None) -> bool                                       # R12c (D16)
def cod_comparativo(serie: Mapping, dnc_cod: str, fec: int, maximo: int | None) -> str                        # R28
def construir_con(...), construir_com(...), construir_comlin(...), construir_dco(...), construir_dcopro(...),
    construir_comprv(...), construir_log(...)                                                               # copian, no calculan
```

`fallos_de_cuadre` **solo compara**: devuelve los fallos con su campo; nunca devuelve un valor corregido ni lo usa para escribir.
Tolerancia: constante `TOLERANCIA_CUADRE = Decimal("0.01")` en el módulo (por línea para `importe_bruto`); no es ajuste.

**Petición** (`ComparativoRequest`, `extra="forbid"`, números estrictos; todo obligatorio salvo lo marcado `?`):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤24), `referencia_externa` (1-128), `commit` (defecto `false`) | R3-R7 |
| `empresa` (> 0), `cod_obra` (1-24), `serie` (`sercon.ide`), `estado` (`conest.est`), `fecha` (`AAAAMMDD`), `resumen` (1-128) | R9-R10, R12b-c, R28 |
| `actividad` (`auxpronat.cod`), `tipo_contrato?` (`auxobrcoc.cod`), `empleado` (`con.cod` `tip 43`) | R11, R12 |
| `lineas` (1..N): `{necesidad, cantidad, precio_referencia}` | R13 |
| `ofertas` (1..N): `{ente, forma_pago, estado, fecha, resumen, referencia_oferta?, totales: {importe_bruto, base, cuota_iva, total}, precios: [{precio, dto?, precio_neto?, importe, iva, cuota_iva}, …]}` | R19, R24 |

**Lecturas** (`?`, previa y commit): `LC1` `usu`; `LC2` obra (`con` 42 + `obr.cenide`, `almide`); `LC3` `sercon` por `ide`
(`tip`, `emp`, `cod`, `estini`); `LC4` `auxpronat` y `LC5` `auxobrcoc` por `cod`; `LC6` empleado; `LC7` necesidades por `ide IN`
con su `dnc` (`obride`, `con.cod`) y las columnas de R23 más `pro.prepma`; `LC8` necesidades ya en `comlin`; L15D/L15C de F-009;
`LC9` entes por `ide IN` (`con` 5/40 con `cod`, `res`, `fecbaj` y la identidad de `prv` o `ref`, y del `prv` `cueide`, `eioide`,
banco y dirección); `LC10` `auxpag` por `cod` (`ide`, `efeide`, `res`, `formul`, `fecbaj`); `LC11` = `LF12_IVAS` (con la tasa, solo
para el cuadre); `LC12` `conest` de `tip` 46 y 12; `LC13` idempotencia (`dco.synckey` + `com.obride` + `con.res`); `LC14`-`LC15`
`MAX` del comparativo y de `OC<aa>/`.

**Filas** (lista blanca: lo no nombrado, el vacío del tipo según T0: 0, `''` o `NULL` en `text`). Origen de cada valor: **P**
petición, **M** mecánica de la API, **F** copiado de una ficha (D13), **A** fijo del alta (medido). Ningún valor sale de un cálculo.

- `con` (`CON_COLUMNAS`): `tip` 46 / 12 (M); `cod` (M, R26, R28); `res`, `fec`, `est` (P); `tiemod` del sello (M); `ico`, `hor`,
  `tex` vacíos (A).
- `com`: `dncide` (de las necesidades), `obride`, `empide`, `natide`, `cocide` (P).
- `comlin`: `dncproide`, `can`, `pre` (P); `dncide`, `pos`, `numlin` (M).
- `dco` (`DCA_COLUMNAS`): `entide`, `entref`, `pagide`, `empide` y los totales de R24b (P); `efeide`, `pagtex` (`auxpag.res`),
  `pagfor` (`auxpag.formul`) de la forma de pago (F); `entcod`, `entres`, `entcif`, `entciftip`, `entcifpai`, `diremp1`, y del `prv`
  `cueide`, `eioide`, grupo de banco y `dirdir1` (F); `obride`, `cenide`, `almide` de la obra (F); `comide`, `cocide`, `hor`,
  `synckey` (M); `cla` 0, `tipgar` −1 (A).
- `dcopro` (`DCOPRO_COLUMNAS`, las 71 de T0): `tar`, `pre`, `dto` (formato, D17), `tot`, `ivacuo`, `ivaide` (P, R22); `can` de la
  `comlin` (P); de la necesidad y el producto (F, R23); `comide`, `comlinide`, `dncide`, `dncproide`, `obride`, `pos`, `numlin` (M).
- `comprv`: `prvide` o `refide` según el `tip` del ente, `docide`, `comide`, `pos` (M).
- `log`: `emp`, `ori` 0, `ope` 1, `fec`/`hor` del alta (M, hora real de la grabación), `usu` (P), `tab` `con`, `tip`, `cod`, `res`
  vacío, `est` 1 (M79).

**Orden de validación** (cada fallo para ahí, salvo los de línea y oferta, que se acumulan): R6-R8 → obra, serie, estado del
comparativo, actividad, tipo de contrato, empleado (R9-R12c) → idempotencia LC13 (R31) → líneas (R14-R17) → ofertas, con su estado
y su cuadre (R20, R24) → construcción pura → previa o transacción.

## 7. Transacción, numeración y SQL

Sin SQL de esquema ni fichero `NN_*.sql`: todo es DML parametrizado en constantes Python, en la capa application, contra `ruesma`.

`run_in_write_transaction` con un `work` reentrante. Applocks en orden fijo, compatible con F-008/F-009 (`con` antes que las
líneas, `log` el último): `SIGRID_REFEXT_46`, `SIGRID_SERIE_46`, `SIGRID_SERIE_12`, `SIGRID_IDE_con`, `SIGRID_IDE_comlin`,
`SIGRID_IDE_comprv`, `SIGRID_IDE_dcopro`, `SIGRID_IDE_log`. Dentro:

1. `EC1` repite LC13 (idempotente o conflicto sin escribir, R31).
2. `EC2` `MAX` del sufijo del comparativo con `UPDLOCK, HOLDLOCK`: `con.tip` 46, `emp`, `LEFT(cod, LEN(?)) = ?` con el prefijo
   (`<dnc.cod>_` o `<prefijo><aa>/`), `LEN(cod) = LEN(?) + 4` y las 4 últimas solo cifras (sin `LIKE` sobre un `cod` que puede
   traer comodines; fuera las revisiones con letra). `EC3`, el de `OC<aa>/` por cada `aa` de las fechas de las ofertas. Más allá de
   9999, más cifras (`siguiente_cod`).
3. `EC4`-`EC8` `MAX(ide)+1` de `con` (1 + P seguidos), `comlin`, `comprv`, `dcopro`, `log`, con `UPDLOCK, HOLDLOCK`.
4. `EC9` `INSERT` por lista blanca en este orden: `con`/`com`; `comlin`; por oferta `con`/`dco`, `dcopro`, `comprv`; `log`.
5. `EC10`-`EC12` relectura antes del COMMIT (R33): cuentas de `comlin` y `comprv` por `comide`, de `dcopro` por `docide`, de `con`
   y `log` por `ide`, y columnas clave (`cod`, `est`, `synckey`, `comlinide`, totales). `NOCOUNT ON`.

Un choque de clave (`IntegrityError` de PK) relanza el `work` hasta `DOMAIN_WRITE_MAX_RETRIES`; agotado,
`ComparativoError(colision_de_clave)`. La previa no toma applocks: `cod` provisional (`MAX`+1 leído) con aviso `cod_provisional`.

## 8. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto; grabación solo con autorización expresa
  en una obra de prueba (T17). La API no borra: un comparativo de prueba se anula en el escritorio (V5).
- **Importes de la app** (D14): con (a) un total que no cuadra se rechaza, pero un precio mal puesto que cuadra entra tal cual; con
  (b) entraría también un total incoherente, que el datamart leería (`dco.totbas`, M85) y el escritorio mostraría sin recalcular
  (Sigrid no tiene triggers, M79). El `totiva` de la UI es Σ por IVA de base·tasa, no Σ `ivacuo` (M84): la regla de R24 es esa.
- **Firmas** (D15): grabar VAL (2) no lanza el circuito; lo crea «Validar comparativo» (`conpro` 1170, programa `comp_docs` con
  comprobaciones), que exige ofertas en REB y crea un bloque de `confir` con la oferta propuesta (M88-M90). Por eso R12c no admite VAL.
- **Lo que la app manda y Sigrid no comprueba**: IVA, forma de pago, estado, fecha y resumen son de la app; la API solo valida que
  existen y su formato (D11, D12, D18). Se documenta en §8.12 de `sigrid_api.md` con cómo leer cada ficha.
- **`dco.almide`**: el de la obra (82 %); el 18 % a 0 no tiene regla medida (M86).
- **Idempotencia en `dco.synckey`** (D7): si alguien borra **todas** las ofertas en el escritorio, un reintento duplicaría.
- **Fuera de alcance:** crear o tocar la DNC (D1), revisiones (`com.comide`), PDF de ofertas (`sigrid/concepto-grafico` no admite
  `tip 12`/`46`), firmas y procesos de estado («Validar comparativo», «Oferta recibida», D15), recargos de oferta (`dcorec`, 2 de
  ~600), adjudicar y contratar (F-021), modificar o anular.

## 9. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/comparativo` (contrato público para Compras y otras apps).
- **Tablas de Sigrid** escritas por primera vez: `com`, `comlin`, `comprv`, `dco`, `dcopro` (además de `con` y `log`).
- **App Settings nuevas** `SIGRID_COMPARATIVO_*` (cuatro), en la Function App.
- **Consumidores de lectura**: `datamart-seg-anual` (`compras.comparativos` y su detalle) y el Power BI de comparativos, sin cambio
  de contrato si las filas cumplen M80-M84.
- **Documento del ecosistema**: `azure-apps/sigrid_api.md` (§4, §7.6, §8.12, §9.6, §10), con `git pull --rebase` antes y commit
  aparte en `azure-apps`; push del humano. `compras.md` no se toca (es de Compras).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Origen de las líneas | (a) la app manda el id de la necesidad (`dncpro.ide`) y la API la valida y la copia; (b) la API crea `dncpro` desde partidas; (c) las dos | (a) | (a) id de la necesidad (humano, 2026-11-25) |
| D2 Ente de cada oferta | (a) la app manda el `con.ide` de un `prv` (`tip 5`) o de un `ref` (`tip 40`) y la API comprueba que existe en la empresa sin baja; (b) `prv` por CIF y `ref` por `ide`; (c) solo `prv` | (a) | (a) (humano, 2026-11-26) |
| D3 OBJETIVO y OFICINA TÉCNICA | (a) son ofertas más: la app manda el `ref` y la API solo comprueba que existe; (b) App Setting con un `ref` por ficticio | (a) | Se fijan en la gestión de la app (editables allí) y llegan como ofertas más; la API registra lo que recibe, sin ajuste (humano, 2026-11-26) |
| D4 Qué ficticios | (a) cualquiera que mande la app; (b) solo OBJETIVO y OFICINA TÉCNICA | (a) | (a) (humano, 2026-11-26) |
| D5 Estado inicial | (a) el inicial que fija Sigrid; (b) lo manda la app | (a) | (b) lo manda la app; la API valida que es un `conest` del tipo (R12b); lista admitida en D16 y firmas en D15 (humano, 2026-11-26) |
| D6 Serie y código | (a) la app elige la serie y la API reserva el número; (b) solo `<OBR>`; (c) la app manda el código | (a) | (a) (humano, 2026-11-26) |
| D7 Clave de idempotencia | (a) `dco.synckey` = `referencia_externa` en todas las ofertas; (b) `com.tex`; (c) una fila de `conext` | (a) | (a) (humano, 2026-11-26) |
| D8 Descuento por línea de oferta | (a) bruto y `dto` y la API calcula el neto (F-018); (b) solo neto | (a) | El neto lo calcula la app: manda `precio` (bruto), `dto?` y `precio_neto` (obligatorio con `dto`); la API registra sin recalcular (R19, R22) (humano, 2026-11-26) |
| D9 Empleado | (a) lo manda la app y la API comprueba que existe; (b) el del `usu`; (c) el jefe de obra | (a) | (a) (humano, 2026-11-26) |
| D10 Cantidad y precio de referencia | (a) obligatorios en cada línea; (b) por defecto los de la necesidad | (a) | (a) (humano, 2026-11-26) |
| D11 IVA de la línea de oferta | (a) lo manda la app por línea; (b) uno por oferta; (c) App Setting | (a) | (a) (humano, 2026-11-26) |
| D12 Forma de pago de la oferta | (a) la manda la app y la API copia de ella efecto, texto y fórmula; (b) la de la ficha | (a) | (a) (humano, 2026-11-26) |
| D13 Datos que la UI copia de las fichas | (a) la API los copia al grabar, como la UI; (b) los manda la app | (a) | (a) (humano, 2026-11-26) |
| D14 Totales | (a) la app manda importe y cuota por línea y los totales de la oferta, y la API comprueba que cuadran (R24, tolerancia 0,01 €) y rechaza si no; (b) la app los manda y la API los registra sin comprobar | (a): comprobar no es calcular (no escribe nada que no venga de la app) y es «que se pueda registrar»: Sigrid no recalcula al abrir y el datamart y el circuito de firmas (`confir.totimp` = `dco.totbas`, M89) leen esas cifras; un error de redondeo de la app quedaría a la vista sin que nadie lo corrija | |
| D15 Lanzar el circuito de firmas | (a) la API no lo lanza: graba en el estado inicial y el circuito se lanza en el escritorio con «Validar comparativo»; (b) feature aparte que replique ese proceso (sus comprobaciones y el bloque de `confir`); (c) grabar VAL (2) sin `confir` | (a) y, si Compras lo necesita, (b) como feature propia: lanzar firmas **no es grabar un estado** (M88-M90): exige la oferta propuesta (ADEF, 128 de 128), las comprobaciones de `comp_docs` y crear el bloque; (c) deja un VAL sin circuito, como el único de 198 de noviembre (M90) | |
| D16 Estados admitidos | (a) comparativo solo en el inicial de su serie (1 CURS; 100 CURSINST); oferta 1 PDT, 2 SOL o 3 REB; (b) cualquier `conest` del tipo fuera del circuito de firmas (sin VAL-APR, 101-104, 110) ni `edi` 1; (c) cualquier `conest` del tipo | (a): los demás estados del comparativo son pasos del circuito (D15) o rechazos tras él, y REJ/ADEF de la oferta son decisiones de adjudicación (ADEF es la propuesta de firmas, M89). REB lo pone «Oferta recibida» con comprobaciones que la API ya hace casi todas (R14-R16, R23), pero REB no es editable (`edi` 1, M87): a verificar (V7) | |
| D17 Formato del descuento | (a) la app manda el número y la API lo escribe en el texto de Sigrid (`10%`, `1,5%`; `texto_de_dto` de F-018): cambio de formato, no cálculo; (b) la app manda el texto tal como lo guarda Sigrid y la API valida el patrón | (a): los 11.518 `dto` de ofertas de 2026 son `N%`, ninguno compuesto (M91), y es el contrato de F-018 que ya usa albaranes | |
| D18 Fecha y resumen de los documentos | (a) los manda la app: `fecha` del comparativo y de cada oferta, `resumen` de cada oferta; la API valida el formato; (b) la API pone hoy en Madrid y compone `<entres>. (<referencia_oferta>)` como la UI (86 %, M83) | (a): son datos del documento, no mecánica: la oferta lleva otra fecha que su comparativo en 252 de 1.611 (16 %, M92) y el `res` no sigue la regla en el 14 % (M83). Sigue siendo de la API la hora real del alta (`hor`, `tiemod`, `log`) | |
