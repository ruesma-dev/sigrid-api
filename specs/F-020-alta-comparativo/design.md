<!-- specs/F-020-alta-comparativo/design.md -->
# F-020 · Diseño: `POST /api/sigrid/comparativo` (v1)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, tablas `con`, `com`, `comlin`, `comprv`, `dco`, `dcopro`, `log`) y **4** (contrato público nuevo, consumido por
Compras y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones: [`explore_F-020.md`](../../progress/explore_F-020.md).

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Qué escribe la UI al crear? | `con` 46 + `com`, `comlin` ×N; por oferta `con` 12 + `dco` + `dcopro` ×N + `comprv`; `log` `ope 1` por cada `con` (M79) |
| ¿De dónde salen las líneas? | **De la DNC de la obra**: 202.493 de 202.493 `comlin` con `dncproide`; la DNC sale del presupuesto (M81). D1 |
| ¿Cómo se numera? | Comparativo `<dnc.cod>_NNNN` (96 %, `MAX`+1 por DNC); oferta `OC<aa>/NNNN` (`MAX`+1 por empresa y año) (M78) |
| ¿OFICINA TÉCNICA y OBJETIVO? | Ofertas de `ref` (`tip 40`) ficticios reconocidos por nombre; no hay uno canónico (M82). D3 |
| ¿Estados al nacer? | Comparativo 1 CURS; oferta 1 PDT («Oferta recibida» es un proceso posterior) (M79). D5 |
| ¿Tablas auxiliares? | Solo `log`. Firmas, adjuntos, recargos y desgloses llegan después o no se usan (M79) |
| ¿Recálculos? | Ninguno de Sigrid. La API calcula los totales de `dco` como la UI (M84); el comparativo no tiene totales |
| ¿Idempotencia? | `dco.synckey` vacío en todas: `referencia_externa` en todas las ofertas (D7) |

## 2. Encaje en la arquitectura

Patrón de `sigrid/factura` (F-008): ruta en `function_app.py` con llave propia, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo puro de sentencias y filas. **No hereda** de
`CreateAlbaranCompraUseCase`. Reutiliza por importación funciones puras ya probadas: de `albaran_compra_statements`
`DCA_COLUMNAS` (`dco` tiene **las mismas 145 columnas** que `dca`, medido), `L17_PROVEEDOR_POR_CIF`, `L15C_CUENTAS`,
`L15D_NATURALEZA_DE_FICHA`, `naturalezas_elegidas` (sin forzadas), `siguiente_cod`, `sellos_del_alta`, `texto_de_dto`,
`importe_con_dto`, `redondear_euros`, `resolver_cascada(contrato=None, respaldo=None, …)` de F-015 para pago, banco y dirección;
de `parte_reclamacion_statements` `CON_COLUMNAS` y `fecha_ole_utc`; de `factura_statements` `LF12_IVAS`. Infraestructura: nada nuevo.

**Límite de microservicio:** dentro. Es escritura de dominio sobre Sigrid, la responsabilidad de esta API; la lógica de compras
(qué invitar, qué adjudicar) queda en el llamante.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/comparativo_models.py` | domain | `ComparativoRequest`, `LineaComparativoIn`, `ProveedorIn`, `OfertaIn`, `OfertaFicticiaIn`, `PrecioOfertaIn`, `ComparativoResultado`, `ComparativoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/comparativo_statements.py` | application | SQL constante `LC1`-`LC16` y `EC1`-`EC12` con `?`, validado con `DatabaseReferenceGuard`; listas blancas; constructores puros de filas; numeración |
| `application/use_cases/create_comparativo_use_case.py` | application | `CreateComparativoUseCase.run(request)` |
| `tests/f020_dobles.py`, `tests/test_f020_{models,settings,route,statements,use_case,transaccion}.py` | tests | `SqlRepository` doblado, sin red ni BBDD |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/comparativo`, `_exigir_escritura_de_comparativos` (R4), manejo de `ComparativoError` y 400 sin `input`/`ctx` (R36); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_COMPARATIVO_WRITE_ENABLED` (False), `_PREFIJOS_REFERENCIA` ([]), `_MAX_LINEAS` (400), `_MAX_OFERTAS` (25), `_FICTICIOS` ({}, validador R38), `_IVA` ("I21") |
| `.env.example`, `local.settings.sample.json` | Las seis, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md` | §4 (ajustes), §7.6 (qué recalcula), §8.12 (nueva), §9.6 (modelo medido: DNC, `ref`, ficticios, `entide`), §10 (Compras). Commit aparte en `azure-apps` |

Despliegue: llave cerrada; prefijos acordados con Compras (p. ej. `COMPRAS-`); `_FICTICIOS` = `{"objetivo": 2077512,
"oficina_tecnica": 2597879}` si el humano lo confirma (D3); `_IVA` `I21`.

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; los casos de uso y modelos de F-004 a F-018
(`albaran_compra_statements`, `factura_statements` y `parte_reclamacion_statements` solo se **importan**); los ajustes
`SIGRID_ALBARAN_*`, `SIGRID_PROFORMA_*`, `SIGRID_FACTURA_*` y `SIGRID_DOCUMENT_ALLOWED_CONTIP`; `scripts/`. `azure-apps/compras.md`
es de Compras: no se toca (se enlaza desde §10 de `sigrid_api.md`).

## 6. Clases, funciones y filas

```python
class CreateComparativoUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings) -> None: ...
    def run(self, request: ComparativoRequest) -> dict[str, Any]: ...

def resolver_lineas(lineas, necesidades: Mapping[int, Mapping], dnc_ide: int, ...) -> list[LineaResuelta]  # R13-R16
def resolver_ofertas(request, prvs, refs, ficticios: Mapping[str, int]) -> list[OfertaResuelta]          # R18-R20
def linea_de_oferta(linea: LineaResuelta, precio: PrecioOfertaIn, tasa: Decimal) -> dict                 # R22-R23
def totales_de_oferta(lineas: Sequence[Mapping], tasa: Decimal) -> dict                                  # R24
def cod_comparativo(prefijo_dnc: str, maximo: int | None) -> str                                         # R28
def construir_con(...), construir_com(...), construir_comlin(...), construir_dco(...), construir_comprv(...), construir_log(...)
```

**Petición** (`ComparativoRequest`, `extra="forbid"`, números estrictos):

| Campo | Tipo | Notas |
|---|---|---|
| `database`, `usu` (≤24), `referencia_externa` (1-128) | texto | R5-R7 |
| `empresa` (entero > 0), `cod_obra` (1-24) | | R9 |
| `resumen` (1-128), `actividad` (`auxpronat.cod`), `tipo_contrato?` (`auxobrcoc.cod`) | texto | R11, R28 |
| `lineas` (1..N) | `{necesidad: int > 0, cantidad?, precio_referencia?}` | R13-R14 |
| `ofertas` (0..N) | `{proveedor: {cif} \| {referencia: int}, referencia_oferta? (≤128), precios}` | exactamente uno de `cif`/`referencia` (R18) |
| `objetivo?`, `oficina_tecnica?` | `{referencia_oferta?, precios}` | R19 |
| `precios` | lista de `{precio, dto?}`, una por línea | R21 |
| `commit` | bool | `false` |

**Lecturas** (todas con `?`, previa y commit): `LC1` `usu` (`cod`, `codemp`); `LC2` obra (`con` 42 + `obr.cenide`, `almide`,
`empide`); `LC3` DNC de la obra (`dnc` + `con.cod`); `LC4` `auxpronat` y `LC5` `auxobrcoc` por `cod`; `LC6` empleado (`con` 43 por
`cod`); `LC7` necesidades por `ide IN` (`dncide`, `nivpad`, `proide`, `paride`, `cenide`, `caaide`, `unimed`, `res`, `tex`, `cod2`,
`can`, `pre`, `adjctride`, `pro.prepma`); `LC8` necesidades ya en `comlin`; L15D/L15C de F-009 (naturaleza de ficha y cuenta);
`L17` y `LC9` `prv` por CIF con sus columnas de pago, banco y dirección; `LC10` `ref` por `ide` (`con` 40 + `cif`, `tipcif`,
`cifpai`); `LC11` `auxpag` (`pagtex`, `pagfor`); `LC12` = `LF12_IVAS` de F-008; `LC13` `conest` (46 `CURS`, 12 `PDT`); `LC14` idempotencia
(`dco.synckey` + `com.obride` + `con.res`); `LC15` `MAX` del comparativo; `LC16` `MAX` de `OC<aa>/`.

**Filas** (lista blanca: lo no nombrado, el vacío del tipo según T0: 0, `''` o `NULL` en `text`):

- `con` (los dos tipos): `CON_COLUMNAS`; comparativo `tip` 46, `res` = `resumen`; oferta `tip` 12, `res` = `<entres>.
  (<referencia_oferta>)` a 128 (M83); `fec` = hoy en Madrid, `est` de LC13, `tiemod` del sello; `ico`, `hor`, `tex` vacíos (M80).
- `com`: `ide`, `dncide`, `obride`, `empide`, `natide`, `cocide`.
- `comlin`: `ide`, `comide`, `dncproide`, `pos`, `dncide`, `can`, `pre`, `numlin` (R17).
- `dco` (`DCA_COLUMNAS`, cada columna con UN origen, como F-015): **identidad** `entide`, `entcod` (`con.cod`), `entres`
  (`con.res`), `entcif`, `entciftip`, `entcifpai`, `diremp1` = `entres`; **del `prv`** `cueide`, `pagide`, `efeide`, `eioide`, el
  grupo de banco y `dirdir1` (cascada de F-015 sin respaldo) y `pagtex`/`pagfor` de LC11; **del `ref`** `pagide` 23, `efeide` 7,
  `bantipide` 1 (constantes con su medida, M83; V4); **calculadas** `hor`, `obride`, `comide`, `cocide`, `cenide`/`almide` de la obra,
  `empide`, `synckey`, `entref` = `referencia_oferta`, totales (R24); **fijas** `cla` 0, `tipgar` −1; el resto, vacío.
- `dcopro` (`DCOPRO_COLUMNAS`, las 71 de T0): R22-R23; `ivaide` de LC12.
- `comprv`: `ide`, `comide`, `prvide` o `refide`, `pos`, `docide` (R27).
- `log`: `emp`, `ori` 0, `ope` 1, `fec`/`hor` del alta, `usu`, `tab` `con`, `tip`, `cod`, `res` vacío, `est` 1 (M79).

**Orden de validación** (cada fallo para ahí, salvo los de línea y oferta, que se acumulan): R6, R7, R8 → obra, DNC (R9-R10) →
`actividad`, `tipo_contrato` (R11) → empleado (R12) → idempotencia LC14 (R33) → líneas (R13-R16) → ofertas y ficticios (R18-R19)
→ IVA y estados → construcción pura → previa o transacción.

## 7. Transacción, numeración y SQL

Sin SQL de esquema ni fichero `NN_*.sql`: todo es DML parametrizado en constantes Python, en la capa application, contra `ruesma`.

`run_in_write_transaction` con un `work` reentrante. Applocks en orden fijo, compatible con los de F-008/F-009 (`con` antes que
las líneas, `log` el último): `SIGRID_REFEXT_46`, `SIGRID_SERIE_46`, `SIGRID_SERIE_12`, `SIGRID_IDE_con`, `SIGRID_IDE_comlin`,
`SIGRID_IDE_comprv`, `SIGRID_IDE_dcopro`, `SIGRID_IDE_log`. Dentro:

1. `EC1` repite LC14 (idempotente o conflicto sin escribir, R33).
2. `EC2` `MAX` del sufijo del comparativo con `UPDLOCK, HOLDLOCK`: `con.tip` 46, `emp`, `LEFT(cod, LEN(?)+1) = ? + '_'`,
   `LEN(cod) = LEN(?) + 5` y las 4 últimas solo cifras (sin `LIKE` con el `cod` de la DNC, que puede traer comodines). `EC3`, el de
   `OC<aa>/` (4 cifras; por encima de 9999, más cifras: `siguiente_cod`).
3. `EC4`-`EC8` `MAX(ide)+1` de `con` (1 + P seguidos), `comlin`, `comprv`, `dcopro`, `log`, con `UPDLOCK, HOLDLOCK`.
4. `EC9` `INSERT` por lista blanca en este orden: `con`/`com`; `comlin`; por oferta `con`/`dco`, `dcopro`, `comprv`; `log`.
5. `EC10`-`EC12` relectura antes del COMMIT (R34): cuenta de `comlin` por `comide`, de `comprv` por `comide`, de `dcopro` por
   `docide`, de `con` y `log` por `ide`, y las columnas clave (`cod`, `est`, `synckey`, `comlinide`, totales). `NOCOUNT ON`.

Un choque de clave (`IntegrityError` de PK) relanza el `work` hasta `DOMAIN_WRITE_MAX_RETRIES`; agotado,
`ComparativoError(colision_de_clave)` (la ruta no captura `IntegrityError`). La previa no toma applocks: `cod` provisional
(`MAX`+1 leído) con aviso `cod_provisional`.

## 8. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada por defecto; previa por defecto; grabación solo con
  autorización expresa y en una obra de prueba (T17). La API no borra: un comparativo de prueba se anula en el escritorio (V5).
- **Línea sin necesidad (`dncproide` 0)**: descartado. Nunca ocurre en la historia (M81) y el datamart saca la partida de la
  necesidad (M85): rompería el comparativo para la UI y para los informes.
- **Crear líneas de necesidad desde partidas** (D1 b/c): descartado en esta feature. La DNC se genera del presupuesto (rendimiento ×
  medición, `cod2` del descompuesto, M81); crearlas a mano duplica la planificación y no se sabe si la UI lo hace (V3). Si el humano
  lo quiere, feature aparte con su medición de `dncpro`.
- **Idempotencia en `com.tex` o `conext`** (D7): descartadas; `tex` se ve en la UI y `conext` es configuración de campos.
  Riesgo de `dco.synckey`: si alguien borra **todas** las ofertas en el escritorio, un reintento duplicaría el comparativo.
- **Ficticio por nombre** (D3 c): descartado, hay 14 OBJETIVO distintos (M82).
- **Totales de IVA**: `totiva` sobre la base, no Σ `ivacuo` (97,9 % frente a 72,7 %, M84); un solo IVA por línea (`I21`, 99,9 %).
- **`dco.almide`**: el de la obra (82 %); el 18 % a 0 no tiene regla medida.
- **Fuera de alcance:** revisiones (`_0101A`, `com.comide`), series `COM<aa>/` y `COMINST<aa>/` (D6), PLANIFICACIÓN y ABC (D4),
  adjuntar PDF de ofertas (`sigrid/concepto-grafico` no admite `tip 12`/`46`), firmas, procesos de estado («Validar», «Oferta
  recibida»), recargos de oferta (`dcorec`, 2 de ~600), adjudicar y contratar (F-021), modificar o anular.

## 9. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/comparativo` (contrato público para Compras y otras apps).
- **Tablas de Sigrid** escritas por primera vez: `com`, `comlin`, `comprv`, `dco`, `dcopro` (además de `con` y `log`).
- **App Settings nuevas** `SIGRID_COMPARATIVO_*` (seis), en la Function App.
- **Consumidores de lectura afectados por el dato**: `datamart-seg-anual` (`compras.comparativos` y su detalle) y el Power BI de
  comparativos: sin cambio de contrato si las filas cumplen M80-M84.
- **Documento del ecosistema**: `azure-apps/sigrid_api.md` (§4, §7.6, §8.12, §9.6, §10), con `git pull --rebase` antes y commit
  aparte en `azure-apps`; push del humano. `compras.md` no se toca (es de Compras).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Origen de las líneas | (a) líneas existentes de la DNC de la obra (`necesidad` = `dncpro.ide`; cantidad y precio de referencia opcionales, por defecto los de la DNC); (b) la API crea una `dncpro` por línea desde partida, unidad, cantidad, precio y producto; (c) las dos por línea | (a): es lo que hace la UI en el 100 % (M81) y la DNC sale del presupuesto; (b) sería feature aparte | |
| D2 Proveedores invitados | (a) solo `prv` por CIF; (b) `prv` por CIF o `ref` (`tip 40`) por `ide` | (b): el 45 % de los comparativos invita a referencias sin ficha (M82) | |
| D3 Cómo se identifican OBJETIVO y OFICINA TÉCNICA | (a) App Setting `SIGRID_COMPARATIVO_FICTICIOS` con un `ref` por clave (propuesta 2077512 y 2597879, los más usados en 2026), validado por nombre; (b) el llamante manda el `ide` del `ref`; (c) buscarlo por nombre | (a) | |
| D4 Ficticios admitidos | (a) solo OBJETIVO y OFICINA TÉCNICA (lo pedido); (b) también PLANIFICACIÓN (970 de 2.297) y ABC | (a); ampliable con una clave más | |
| D5 Estado inicial de las ofertas | (a) 1 PDT todas, como el alta de la UI; (b) 3 REB las que traen precio, con `log ope 5` «Oferta recibida» | (a): los procesos de estado se quedan en el escritorio | |
| D6 Serie del comparativo | (a) solo `<dnc.cod>_NNNN`; (b) también `COM<aa>/` y `COMINST<aa>/` (instalaciones, nace en 100) | (a): 96 % de 2026 | |
| D7 Clave de idempotencia | (a) `dco.synckey` = `referencia_externa` en todas las ofertas (exige al menos una); (b) `com.tex`; (c) una fila de `conext` | (a) | |
| D8 Descuento por línea de oferta | (a) solo precio neto; (b) `dto` opcional con la regla de F-018 | (b): 12 % de las líneas de oferta lo llevan (M84) | |
| D9 Empleado sin `usu.codemp` | (a) error `usuario_sin_empleado`; (b) el jefe de obra (`obr.empide`) con aviso | (b): un usuario técnico de la API no tiene empleado | |
