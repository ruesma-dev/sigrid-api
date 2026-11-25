<!-- specs/F-020-alta-comparativo/design.md -->
# F-020 · Diseño: `POST /api/sigrid/comparativo` (v2)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, tablas `con`, `com`, `comlin`, `comprv`, `dco`, `dcopro`, `log`) y **4** (contrato público nuevo, consumido por
Compras y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones: [`explore_F-020.md`](../../progress/explore_F-020.md).

v2 (2026-11-25): D1 decidida y todas las demás pasadas por el principio del humano (la app manda, la API registra y valida).
Desaparecen `SIGRID_COMPARATIVO_FICTICIOS` y `SIGRID_COMPARATIVO_IVA` y la búsqueda de proveedor por CIF.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Qué escribe la UI al crear? | `con` 46 + `com`, `comlin` ×N; por oferta `con` 12 + `dco` + `dcopro` ×N + `comprv`; `log` `ope 1` por cada `con` (M79) |
| ¿Qué manda la app? | Obra, serie, resumen, actividad, tipo de contrato, empleado, `usu`; por línea necesidad, cantidad y precio de referencia; por oferta ente, forma de pago, referencia y, por línea, precio, IVA y descuento |
| ¿Qué pone la API? | `ide` y `cod` reservados, estado inicial de Sigrid, totales como la UI, `log`, `synckey`, `pos`, y lo que la UI copia de las fichas al grabar (D13) |
| ¿OFICINA TÉCNICA y OBJETIVO? | Ofertas de un `ref` (`tip 40`) que elige la app, como cualquier otra (D3, D4) |
| ¿Tablas auxiliares y recálculos? | Solo `log`. Sigrid no recalcula nada; el comparativo no tiene totales (M79) |

## 2. Encaje en la arquitectura

Patrón de `sigrid/factura` (F-008): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo puro de sentencias y filas. **No hereda** de
`CreateAlbaranCompraUseCase`. Importa funciones puras ya probadas: de `albaran_compra_statements` `DCA_COLUMNAS` (`dco` tiene **las
mismas 145 columnas** que `dca`, medido), `L15C_CUENTAS`, `L15D_NATURALEZA_DE_FICHA`, `naturalezas_elegidas` (sin forzadas),
`siguiente_cod`, `sellos_del_alta`, `texto_de_dto`, `importe_con_dto`, `redondear_euros` y `resolver_cascada(contrato=None,
respaldo=None, …)` para banco y dirección del `prv`; de `parte_reclamacion_statements` `CON_COLUMNAS` y `fecha_ole_utc`; de
`factura_statements` `LF12_IVAS`. Infraestructura: nada nuevo.

**Límite de microservicio:** dentro. Es escritura de dominio sobre Sigrid; la lógica de compras (qué necesidades, a quién invitar,
qué precios, qué IVA) es del llamante, que lee Sigrid por `sql/read`.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/comparativo_models.py` | domain | `ComparativoRequest`, `LineaComparativoIn`, `OfertaIn`, `PrecioOfertaIn`, `ComparativoResultado`, `ComparativoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/comparativo_statements.py` | application | SQL constante `LC1`-`LC15` y `EC1`-`EC12` con `?`, validado con `DatabaseReferenceGuard`; listas blancas; constructores puros; numeración |
| `application/use_cases/create_comparativo_use_case.py` | application | `CreateComparativoUseCase.run(request)` |
| `tests/f020_dobles.py`, `tests/test_f020_{models,settings,route,statements,use_case,transaccion}.py` | tests | `SqlRepository` doblado, sin red ni BBDD |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/comparativo`, `_exigir_escritura_de_comparativos` (R4), manejo de `ComparativoError` y 400 sin `input`/`ctx` (R35); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_COMPARATIVO_WRITE_ENABLED` (False), `_PREFIJOS_REFERENCIA` ([]), `_MAX_LINEAS` (400), `_MAX_OFERTAS` (25). Solo llave, prefijos y topes técnicos (R37) |
| `.env.example`, `local.settings.sample.json` | Las cuatro, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md` | §4, §7.6, §8.12 (nueva: qué manda el llamante y cómo lo lee de Sigrid), §9.6 (DNC, `ref`, ficticios, `entide`), §10 (Compras). Commit aparte en `azure-apps` |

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
def validar_ofertas(ofertas, entes, formas_pago, ivas) -> list[OfertaResuelta]                                 # R20
def linea_de_oferta(linea: LineaResuelta, precio: PrecioOfertaIn, iva: Mapping) -> dict                       # R22-R23
def totales_de_oferta(lineas: Sequence[Mapping], tasas: Mapping[int, Decimal]) -> dict                        # R24
def cod_comparativo(serie: Mapping, dnc_cod: str, fec: int, maximo: int | None) -> str                        # R28
def construir_con(...), construir_com(...), construir_comlin(...), construir_dco(...), construir_comprv(...), construir_log(...)
```

**Petición** (`ComparativoRequest`, `extra="forbid"`, números estrictos; todo obligatorio salvo lo marcado `?`):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤24), `referencia_externa` (1-128), `commit` (defecto `false`) | R3-R7 |
| `empresa` (> 0), `cod_obra` (1-24), `serie` (`sercon.ide`), `resumen` (1-128) | R9, R10, R28 |
| `actividad` (`auxpronat.cod`), `tipo_contrato?` (`auxobrcoc.cod`), `empleado` (`con.cod` `tip 43`) | R11, R12 |
| `lineas` (1..N): `{necesidad, cantidad, precio_referencia}` | R13 |
| `ofertas` (1..N): `{ente, forma_pago, referencia_oferta?, precios: [{precio, iva, dto?}, …]}` | R19 |

**Lecturas** (`?`, previa y commit): `LC1` `usu`; `LC2` obra (`con` 42 + `obr.cenide`, `almide`); `LC3` `sercon` por `ide`
(`tip`, `emp`, `cod`, `estini`); `LC4` `auxpronat` y `LC5` `auxobrcoc` por `cod`; `LC6` empleado; `LC7` necesidades por `ide IN`
con su `dnc` (`obride`, `con.cod`) y las columnas de R23 más `pro.prepma`; `LC8` necesidades ya en `comlin`; L15D/L15C de F-009;
`LC9` entes por `ide IN` (`con` 5/40 con `cod`, `res`, `fecbaj` y la identidad de `prv` o `ref`, y del `prv` `cueide`, `eioide`,
banco y dirección); `LC10` `auxpag` por `cod` (`ide`, `efeide`, `res`, `formul`, `fecbaj`); `LC11` = `LF12_IVAS`; `LC12`
`conest`; `LC13` idempotencia (`dco.synckey` + `com.obride` + `con.res`); `LC14`-`LC15` `MAX` del comparativo y de `OC<aa>/`.

**Filas** (lista blanca: lo no nombrado, el vacío del tipo según T0: 0, `''` o `NULL` en `text`). Origen de cada valor: **P**
petición, **M** mecánica de la API, **F** copiado de una ficha (D13), **A** fijo del alta (medido).

- `con` (`CON_COLUMNAS`): `tip` 46 / 12 (M); `cod` (M, R26, R28); `res` = `resumen` (P) o `<entres>. (<referencia_oferta>)` (P+F);
  `fec`, `tiemod` del sello (M); `est` inicial (M, R28); `ico`, `hor`, `tex` vacíos (A).
- `com`: `dncide` (de las necesidades), `obride`, `empide`, `natide`, `cocide` (P).
- `comlin`: `dncproide`, `can`, `pre` (P); `dncide`, `pos`, `numlin` (M).
- `dco` (`DCA_COLUMNAS`): `entide`, `entref`, `pagide`, `empide` (P); `efeide`, `pagtex` (`auxpag.res`), `pagfor` (`auxpag.formul`)
  de la forma de pago (F); `entcod`, `entres`, `entcif`, `entciftip`, `entcifpai`, `diremp1`, y del `prv` `cueide`, `eioide`, grupo de
  banco y `dirdir1` (F); `obride`, `cenide`, `almide` de la obra (F); `comide`, `cocide`, `hor`, `synckey`, totales (M); `cla` 0,
  `tipgar` −1 (A).
- `dcopro` (`DCOPRO_COLUMNAS`, las 71 de T0): `can` de la `comlin`, `pre`, `tar`, `dto`, `tot`, `ivaide`, `ivacuo` (P + M, R22);
  de la necesidad y el producto (F, R23); `comide`, `comlinide`, `dncide`, `dncproide`, `obride`, `pos`, `numlin` (M).
- `comprv`: `prvide` o `refide` según el `tip` del ente, `docide`, `comide`, `pos` (M).
- `log`: `emp`, `ori` 0, `ope` 1, `fec`/`hor` del alta, `usu` (P), `tab` `con`, `tip`, `cod`, `res` vacío, `est` 1 (M79).

**Orden de validación** (cada fallo para ahí, salvo los de línea y oferta, que se acumulan): R6-R8 → obra, serie, actividad,
tipo de contrato, empleado (R9-R12) → idempotencia LC13 (R31) → líneas (R14-R17) → ofertas (R20) → estados → construcción pura →
previa o transacción.

## 7. Transacción, numeración y SQL

Sin SQL de esquema ni fichero `NN_*.sql`: todo es DML parametrizado en constantes Python, en la capa application, contra `ruesma`.

`run_in_write_transaction` con un `work` reentrante. Applocks en orden fijo, compatible con F-008/F-009 (`con` antes que las
líneas, `log` el último): `SIGRID_REFEXT_46`, `SIGRID_SERIE_46`, `SIGRID_SERIE_12`, `SIGRID_IDE_con`, `SIGRID_IDE_comlin`,
`SIGRID_IDE_comprv`, `SIGRID_IDE_dcopro`, `SIGRID_IDE_log`. Dentro:

1. `EC1` repite LC13 (idempotente o conflicto sin escribir, R31).
2. `EC2` `MAX` del sufijo del comparativo con `UPDLOCK, HOLDLOCK`: `con.tip` 46, `emp`, `LEFT(cod, LEN(?)) = ?` con el prefijo
   (`<dnc.cod>_` o `<prefijo><aa>/`), `LEN(cod) = LEN(?) + 4` y las 4 últimas solo cifras (sin `LIKE` sobre un `cod` que puede
   traer comodines; fuera las revisiones con letra). `EC3`, el de `OC<aa>/`. Más allá de 9999, más cifras (`siguiente_cod`).
3. `EC4`-`EC8` `MAX(ide)+1` de `con` (1 + P seguidos), `comlin`, `comprv`, `dcopro`, `log`, con `UPDLOCK, HOLDLOCK`.
4. `EC9` `INSERT` por lista blanca en este orden: `con`/`com`; `comlin`; por oferta `con`/`dco`, `dcopro`, `comprv`; `log`.
5. `EC10`-`EC12` relectura antes del COMMIT (R33): cuentas de `comlin` y `comprv` por `comide`, de `dcopro` por `docide`, de `con`
   y `log` por `ide`, y columnas clave (`cod`, `est`, `synckey`, `comlinide`, totales). `NOCOUNT ON`.

Un choque de clave (`IntegrityError` de PK) relanza el `work` hasta `DOMAIN_WRITE_MAX_RETRIES`; agotado,
`ComparativoError(colision_de_clave)`. La previa no toma applocks: `cod` provisional (`MAX`+1 leído) con aviso `cod_provisional`.

## 8. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto; grabación solo con autorización expresa
  en una obra de prueba (T17). La API no borra: un comparativo de prueba se anula en el escritorio (V5).
- **Lo que la app manda y Sigrid no comprueba**: con D11 y D12 la app puede mandar un IVA o una forma de pago distintos de los que
  pondría la UI (`I21` sin ficha y `P120` para un `ref`, M86); la API solo valida que existen. Es el contrato que pide el humano y
  se documenta en §8.12 de `sigrid_api.md` con cómo leer la ficha.
- **Datos de ficha (D13)**: si el humano prefiere que la app los mande, crece la petición (naturaleza, cuenta, almacén por línea;
  cuenta, banco y dirección por oferta) y la API pasaría a validar su coherencia (cuenta de la naturaleza, 99,3 % en la UI).
- **`dco.almide`**: el de la obra (82 %); el 18 % a 0 no tiene regla medida (M86).
- **Idempotencia en `dco.synckey`** (D7): si alguien borra **todas** las ofertas en el escritorio, un reintento duplicaría.
- **Fuera de alcance:** crear o tocar la DNC (D1), revisiones (`com.comide`), PDF de ofertas (`sigrid/concepto-grafico` no admite
  `tip 12`/`46`), firmas, procesos de estado («Validar», «Oferta recibida»), recargos de oferta (`dcorec`, 2 de ~600), adjudicar y
  contratar (F-021), modificar o anular.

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
| D2 Ente de cada oferta | (a) la app manda el `con.ide` de un `prv` (`tip 5`) o de un `ref` (`tip 40`) y la API comprueba que existe en la empresa sin baja; (b) `prv` por CIF y `ref` por `ide` (la API busca y puede salir ambigua); (c) solo `prv` | (a): sin búsqueda ni elección; el 45 % de los comparativos invita a `ref` (M82). El mismo ente dos veces se admite, como la UI (M86) | |
| D3 OBJETIVO y OFICINA TÉCNICA | (a) son ofertas más: la app manda el `ref` y la API solo comprueba que existe; (b) App Setting con un `ref` por ficticio | (a): no hay uno canónico (14 OBJETIVO, M82) y elegirlo es de la app; desaparece `SIGRID_COMPARATIVO_FICTICIOS` | |
| D4 Qué ficticios | (a) cualquiera que mande la app (también PLANIFICACIÓN, en 970 de 2.297, y ABC); (b) solo OBJETIVO y OFICINA TÉCNICA | (a): con D3 (a) la API no distingue ficticios | |
| D5 Estado inicial | (a) el inicial que fija Sigrid: comparativo el de su serie (`estini`; 0 → 1 CURS), oferta 1 PDT; (b) lo manda la app | (a): los estados cambian por procesos (`log ope 5`) y firmas (`confir`, que aparecen al validar, M79); un comparativo dado de alta en APR quedaría aprobado sin firmas y el datamart lee firmas y fecha de aprobación (M85). REB lo da «Oferta recibida», con efectos no medidos | |
| D6 Serie y código | (a) la app elige la serie (`sercon` `tip 46`: `<OBR>`, `COM<AÑO2>/`, `COMINST<AÑO2>/`) y la API reserva el número; (b) solo `<OBR>`; (c) la app manda el código | (a): la serie es del negocio (instalaciones o no); el número es mecánica: con (c) dos llamantes chocarían y la UI reutiliza códigos borrados (M78). `COMINST` nace en 100 por `estini`, a verificar (V6) | |
| D7 Clave de idempotencia | (a) `dco.synckey` = `referencia_externa` en todas las ofertas (exige al menos una: 2.297 de 2.347 la tienen); (b) `com.tex` (se ve en la UI); (c) una fila de `conext` | (a) | |
| D8 Descuento por línea de oferta | (a) la app manda precio bruto y `dto` opcional y la API calcula el neto como la UI (F-018); (b) solo precio neto | (a): 12 % de las líneas de oferta lo llevan (M84) | |
| D9 Empleado | (a) lo manda la app (`con.cod` `tip 43`) y la API comprueba que existe; (b) el del `usu` (`usu.codemp`, 99 % en la UI); (c) el jefe de obra | (a) | |
| D10 Cantidad y precio de referencia | (a) obligatorios en cada línea; (b) por defecto los de la necesidad | (a): sin valores por defecto; la UI copia la necesidad (precio 99,2 %, cantidad 87,7 %, M81), la app la lee | |
| D11 IVA de la línea de oferta | (a) lo manda la app por línea (`iva.cod`) y la API comprueba que existe; (b) uno por oferta; (c) App Setting (`I21`) | (a): no sale de ninguna ficha (`I21` 99,9 %, `I21RCC` del `prv` en 8 líneas) y 46 ofertas mezclan IVA (M86); desaparece `SIGRID_COMPARATIVO_IVA` | |
| D12 Forma de pago de la oferta | (a) la manda la app (`auxpag.cod`) y la API copia de ella efecto, texto y fórmula; (b) la de la ficha del `prv` y `P120` para un `ref` | (a): es una condición de la oferta; el efecto sale de la forma de pago en el 96-100 %, pero `P120` de un `ref` no sale de ninguna ficha (M86) | |
| D13 Datos que la UI copia de las fichas | (a) la API los copia al grabar, como la UI: de la necesidad (producto, partida, centro, analítica, unidad, textos), del producto (naturaleza 99,97 %, PMP), de la naturaleza (cuenta 99,3 %), del ente (identidad; del `prv`, cuenta, banco, dirección), de la obra (centro 100 %, almacén 82 %); (b) los manda la app | (a): no son decisiones del comparativo sino datos maestros, como los totales; mandarlos permitiría una cuenta que no es la de su naturaleza. El almacén a 0 del 18 % queda sin explicar (M86) | |
