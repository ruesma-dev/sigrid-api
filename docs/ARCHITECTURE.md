<!-- docs/ARCHITECTURE.md -->
# Arquitectura · sigrid-api

> Este documento es NORMATIVO: el spec-author diseña contra él y el
> reviewer rechaza lo que lo incumpla. Si no está aquí, no es un requisito.
>
> La documentación **exhaustiva** del microservicio (endpoints campo a campo,
> infraestructura Azure, diagnóstico, consumidores) vive en el repositorio
> `azure-apps`, fichero `sigrid_api.md`. Este documento es el resumen
> normativo para trabajar dentro del repo; ante duda de detalle, manda aquél,
> y si cambias lo que la API expone o consume hay que actualizarlo en el
> mismo trabajo.

## Qué hace este proyecto

`sigrid-api` es un microservicio (Azure Function App, Python 3.12) que expone
de forma acotada y auditable el SQL Server on-premise del ERP **Sigrid** al
resto de sistemas de Construcciones Ruesma. **Es el único punto de acceso a
esa base de datos**: nadie —ni el datamart, ni el pipeline de albaranes, ni
Power BI, ni los scripts de consulta— se conecta por SQL directo. Ofrece
cuatro capacidades: lectura SQL acotada, descarga de documentos binarios,
escritura SQL genérica transaccional y escritura de dominio de alto nivel
sobre objetos de Sigrid.

## Capas y estructura

Hexagonal, con las dependencias apuntando siempre al dominio.

- **`function_app.py`** — único adaptador de entrada. Declara las rutas HTTP y
  compone las dependencias una sola vez (`build_dependencies()` + `lru_cache`).
  Rutas: `sql/read`, `sql/write`, `sigrid/contrato-lineas`, `sigrid/albaran`,
  `sigrid/albaran-directo`, `sigrid/concepto-grafico`,
  `sigrid/partes-reclamacion`, `sigrid/proforma` (F-007; a origen, F-016),
  `sigrid/factura` (F-008), `sigrid/comparativo` (F-020), `sigrid/planificacion`
  (F-026), `sigrid/presupuesto` (F-023), `documents/read`, `diagnostics/tcp`.
  `build_dependencies()` devuelve una tupla de **ocho** posiciones (la 6 es el
  albarán clásico y la 7 el modo extendido, F-009); las rutas que no la usan
  entera la desempaquetan igual.
- **`domain/`** — sin dependencias de infraestructura.
  - `models/`: `sql_models` (lectura/escritura/documentos), `document_models`,
    `sigrid_domain_models` (líneas de contrato), `albaran_domain_models`,
    `albaran_directo_models`, `albaran_compra_models` (modo extendido de
    `sigrid/albaran`, F-009), `concepto_grafico_models` (adjuntar documentos),
    `parte_reclamacion_models` (alta en lote de partes de Posventa),
    `proforma_models` (proforma de mes, F-007), `proforma_origen_models`
    (códigos y respuesta de la proforma a origen, F-016), `factura_models`
    (factura de compra FR y FRGG, F-008), `comparativo_models` (comparativo de
    ofertas con sus ofertas, F-020), `planificacion_models` (planificación
    valorada de la fase 0, F-026), `presupuesto_models` (presupuesto de la fase
    0, F-023).
  - `ports/sql_repository.py`: interfaz `SqlRepository`.
- **`application/use_cases/`** — un caso de uso por capacidad:
  `execute_sql_query_use_case`, `execute_sql_command_use_case`,
  `read_document_use_case`, `add_contract_lines_use_case`,
  `create_purchase_albaran_use_case`, `create_direct_albaran_use_case`,
  `create_albaran_compra_use_case` (modo extendido de `sigrid/albaran`, con su
  constructor puro `albaran_compra_statements`; F-009),
  `create_partes_reclamacion_use_case` (una transacción por parte, con su
  constructor puro de sentencias `parte_reclamacion_statements`),
  `create_proforma_use_case` (subclase del modo extendido, con su constructor
  puro `proforma_statements`; F-007; y `proforma_origen_statements` para el
  modo a origen, F-016), `create_factura_use_case` (alta de factura de compra, con
  los puros `factura_statements` y `factura_lineas`; F-008),
  `create_comparativo_use_case` (alta de comparativo con sus ofertas, con el puro
  `comparativo_statements`; F-020), `update_planificacion_use_case` (planificación
  valorada de la fase 0, con el puro `planificacion_statements`; F-026),
  `update_presupuesto_use_case` (presupuesto de la fase 0, con los puros
  `presupuesto_statements`, `presupuesto_textos` y `presupuesto_compras`; F-023).
- **`infrastructure/`** — `repositories/sql_server_repository.py` (adaptador
  pyodbc, elige credencial de lectura o escritura según la operación),
  `security/` (guardias) y `serialization/json_encoder.py`.
- **`interface_adapters/http/http_response_factory.py`** — construcción
  uniforme de respuestas HTTP. El 400 de Pydantic de las 10 rutas lo construye
  `validation_error_response(exc)` (F-012): `details = {type, validation}`, con
  `exc.errors()` pasado por `json.dumps(..., default=str)`, de modo que lo no
  serializable (la excepción de una regla con mensaje propio, en `ctx.error`)
  sale como texto en vez de un 500 y lo demás sale idéntico. No traza: la traza
  de cada `except ValidationError` sigue en su ruta. `sigrid/factura` (F-008) construye
  el suyo con la misma forma pero sin `input` ni `ctx` (sin eco de valores, su R1), y
  `sigrid/comparativo` (F-020), `sigrid/planificacion` (F-026) y `sigrid/presupuesto`
  (F-023) reutilizan ese mismo constructor (sus R35, R27 y R39).
- **`config/settings.py`** — `Settings` (pydantic-settings) leído de `.env` en
  local y de App Settings en Azure.

### Los dos modos de `sigrid/albaran` (F-009)

Una sola ruta y dos modos, elegidos **por las claves** del JSON antes de validar
nada (`elegir_modo_albaran`, función pura del dominio): con `lineas` o
`referencia_externa`, **extendido**; sin ninguna, **clásico**; las dos familias
a la vez (`lineas_recibidas` junto a ellas), 400 `peticion_mixta`.

- **Clásico**: `AddPurchaseAlbaranRequest` + `CreatePurchaseAlbaranUseCase`,
  **intocables** (como `albaran-directo`). Los fija un test de caracterización
  con dorado (`tests/test_f009_caracterizacion.py`), que no se regenera. Él y
  `albaran-directo` quedan obsoletos cuando el pipeline de albaranes (F-053)
  esté en real.
- **Extendido** (alta idempotente de UN albarán con líneas vinculadas y sin
  vincular, con o sin partida, y devoluciones), en tres piezas por capa:
  - *domain*: `albaran_compra_models` — petición (`extra="forbid"`), respuesta
    (superconjunto de la clásica, sin columnas bancarias), avisos y
    `AlbaranCompraError(ValueError)` con `codigo` cerrado y `lineas` de fallos.
  - *application*: `albaran_compra_statements` — SQL **constante** con `?`
    (lecturas L1-L17 y sentencias de transacción E1-E12), autovalidado con
    `DatabaseReferenceGuard`, y funciones puras (código de serie, balance de
    stock y PMP, estados del contrato, importes con `Decimal`, constructores de
    filas). Sin E/S. `create_albaran_compra_use_case` orquesta: guardas sin
    leer la base, lecturas de cabecera y de líneas (acumula **todos** los fallos
    de línea), construcción pura y, con `commit`, un `work` reentrante en
    **una** transacción del repositorio (`run_in_write_transaction`) bajo
    applocks en orden fijo (`SIGRID_REFEXT_14`, `SIGRID_SERIE_14`, `SIGRID_IDE_con`,
    `_dcapro`, `_ctrprodes`, `_mov`, `_dcarec`, `_log`): idempotencia re-comprobada dentro,
    `cod` e `ide` reservados con `UPDLOCK, HOLDLOCK`, relecturas antes del
    COMMIT. La colisión de clave agotada sale del caso de uso como
    `AlbaranCompraError(colision_de_clave)`: la ruta no captura `IntegrityError`.
  - **Cabecera por lista blanca (F-015 O1)**: `con` y `dca` no se clonan de
    ninguna fila. `con` lleva exactamente `CON_COLUMNAS` (F-006) y `dca` las 145
    de `DCA_COLUMNAS`, cada una con UN origen (`ORIGEN_DCA`): identidad (del
    contrato; sin él, del respaldo por CIF o del `prv` único del CIF, L17),
    cascada contrato → respaldo → `prv` (pago y banco en bloque; sin fuente, vacía
    y aviso `cabecera_sin_dato`), calculadas (petición, obra, totales) y fijas (lo
    que deja el alta a mano). El **respaldo** es el último albarán `AC` de clase 0
    del proveedor que no es proforma (L5), y es opcional. Desde F-025, tampoco
    `dcapro` se clona (abajo).
  - **Retención del contrato (F-015 O2)**: con contrato, L16 lee sus `ctrrec`;
    uno soportado (clases 3, 4, 5, sin `valfij` ni `ivaide`) da UNA `dcarec`
    (`bas` sobre `totbas` o `totdoc`, `cuo` en `Decimal` `ROUND_HALF_UP`) y
    `dca.tot` = `totpag` = `totdoc` − `cuo`; más de uno o uno raro, 400
    `retencion_no_soportada`. En el commit, su `ide` (E6b) va bajo el applock
    `SIGRID_IDE_dcarec`, el `INSERT` tras los `mov` y su relectura en E12.
  - **Descuento por línea (F-018)**: `LineaAlbaranIn.dto` opcional (0-100, como
    mucho 2 decimales; 0 o ausente = sin descuento, `con_dto`). Con `dto`
    pedido, `precio` es el bruto: `dcapro.tar` = bruto, `dcapro.dto` = texto de
    Sigrid (`40%`, `1,5%`), `tot` = `redondear_euros(can·tar·(1 − dto/100))`,
    `pre` = `tot`/`can` (neto, el de `mov` y del PMP) e `ivacuo` sobre `tot`;
    `dca.impbru` suma los brutos (sin ninguna línea con descuento, = `totbas`
    como antes). Una vinculada **sin** `dto` que casa por la opción C con un
    `ctrpro` de dto legible > 0 y `tar` ≠ 0 copia `tar`/`dto` como antes y
    calcula `tot`/`pre`/`ivacuo` como Sigrid (R15). Con `dto` pedido, la
    vinculada escribe lo pedido y avisa de cada diferencia con el `ctrpro`
    (bruto frente a `tar`: `precio_distinto_del_contrato`; porcentaje:
    `dto_distinto_del_contrato`). La línea de respuesta lleva `dto` y
    `precio_bruto` solo con descuento (un serializador omite las dos claves
    cuando valen `None`); la traza, `n_lineas_con_dto` si hay alguna. Sin SQL
    nuevo. El clásico y `albaran-directo` **ignoran** `dto`: sus líneas
    (`ReceivedLine`, `DirectLine`) no llevan `extra="forbid"`, así que la clave
    se descarta en silencio. Riesgo: quien mande el bruto con `dto` a esas rutas
    graba la línea sin descuento y sin error; solo el modo extendido lo aplica
    (y `sigrid/proforma` lo rechaza con 400).
  - **IVA por línea y base fija de `dcapro` (F-025)**: `LineaAlbaranIn.iva`
    opcional, el código de un IVA (`con.cod`, `tip` 23) de la empresa de la obra;
    `_Catalogo` lo resuelve con UNA lectura nueva, L18 (`con` + `dbo.iva`, fuera
    de la transacción), y `resolver_iva` da `iva_no_valido` (inexistente o de
    baja) junto a los demás fallos de línea. El pedido manda sobre el `ctrpro`
    (con otro `ivaide`, aviso `iva_distinto_del_contrato`) y sobre la plantilla
    (una sin vincular con `iva` no la lee); sin `iva`, como antes. Toda `dcapro`
    nueva sale de `base_dcapro` (las 71 de `DCAPRO_COLUMNAS` a su vacío, en el
    orden físico) más lo que escribe su constructor, sin plantilla: el origen de
    cada columna está en `ORIGEN_DCAPRO_VINCULADA` y `ORIGEN_DCAPRO_SIN_VINCULAR`
    (`peticion`, `ctrpro`, `calculada`, `resuelta` o `fija`). Las vinculadas ya
    no leen L8 (toman `natide`, `cueide` y `anexo` del `ctrpro`, sin
    `producto_sin_historico`); L8b/L8 solo dan el `ivaide` de una sin vincular
    sin `iva` y lo de F-007 R17. El `INSERT` sigue por `insertar_clonada`, ahora
    con las 71 columnas siempre. La respuesta no gana claves; la traza,
    `n_lineas_con_iva`.
  - *infrastructure*: nada nuevo; reutiliza los métodos del repositorio.
- **Ruta**: la guarda `SIGRID_ALBARAN_WRITE_ENABLED` (R8) va en `sigrid/albaran`
  (los dos modos) y en `sigrid/albaran-directo`, **después** de validar el modelo
  y **antes** del caso de uso, solo con `commit`. `AlbaranCompraError` → 400
  `details:{type, codigo[, lineas]}`; los `except` previos no cambian.
- **Trazas** (R32): una por petición extendida, la emite el **caso de uso** al
  terminar (obra, contrato, referencia, `commit`, `estado`, `cod`, nº de líneas,
  códigos y duración; nunca textos, precios ni datos bancarios). Lo que la ruta
  corta antes del caso de uso (`peticion_mixta`, Pydantic, R8) deja solo su
  `warning` de ruta, sin esa traza.

### `sigrid/proforma` (F-007): el núcleo del modo extendido con otro perfil

Alta idempotente de UNA proforma de mes de un subcontratista como albarán de compra
(`con.tip` 14) de la serie `PROF<aa>/` (5 cifras) con `dca.cla` 141. No hay núcleo
nuevo: `CreateProformaUseCase` **hereda** de `CreateAlbaranCompraUseCase` y cambia
solo lo que pasan cinco costuras, que en el albarán valen lo de antes (R31; su
dorado y sus tests no se tocan):

1. **`PerfilAlta`** (`PERFIL_ALBARAN` / `PERFIL_PROFORMA`): endpoint de la traza,
   prefijo y cifras de la serie, `cla`, la llave y su código, los nombres de las
   App Settings (prefijos, tope de líneas, productos y naturalezas) y la clase del
   error (`AlbaranCompraError` / `ProformaError`). `naturaleza_de_ficha` (F-008
   enmienda 1): el albarán toma la naturaleza forzada por `<emp>:<producto>` o la de
   la ficha (L15D) con `naturalezas_elegidas`; la proforma (`False`) sigue con su mapa
   por producto.
2. **Serie**: `prefijo_de_serie` y `sellos_del_alta` reciben el prefijo; las
   constantes SQL no cambian.
3. **`_comprobar_dentro`**: gancho tras E1 bajo `SIGRID_REFEXT_14`, vacío en el
   albarán; en la proforma repite LP1 por el cursor (R28) y, si alguien registró la
   del mes entre la previa y el commit, responde `existente` (o
   `proforma_del_mes_existente`) sin escribir.
4. **Catálogo**: con `productos_del_contrato`, una línea sin vincular admite además
   los productos de las líneas del contrato (R17).
5. **Códigos de clase**: `FalloLinea`, `AlbaranCompraError` y `AvisoAlbaran` validan
   contra su `codigos`; las subclases de proforma los amplían.

Lo propio de la proforma, por capa:

- *domain*: `proforma_models` — `ProformaRequest` (`periodo` entero `AAAAMM`,
  números estrictos, `extra="forbid"`), `LineaProformaIn` (`ctrpro_ide` o
  `producto`, nunca juntos), `ProformaResponse` (la del modo extendido más
  `existente`, `contrato` y `origen`), `ProformaError` (con `reparto` solo en
  `hoja_de_varios_contratos`) y `FalloLineaProforma` (con `candidatos`).
- *application*: `proforma_statements` — LP1-LP6, SQL constante con `?` validado con
  `DatabaseReferenceGuard` (solo `SELECT`), y funciones puras: resolver el contrato
  (R7-R9: por petición, por proveedor —el CIF manda sobre el nombre— o por las
  líneas), identificar las líneas (R14), la fecha del periodo, cuadrar la hoja
  (R19), anterior y origen sobre las proformas del contrato (R20-R22), buscar la del
  mes (R24) y traducir la petición a un `AlbaranCompraRequest` del núcleo.
  `create_proforma_use_case` orquesta: obra, referencia (R23), contrato, líneas,
  existente o idempotente, y el resto por el flujo del núcleo; el contexto de R28
  viaja en un `PrivateAttr` de una subclase interna de la petición del núcleo.
- **Descuento (F-018)**: la petición de proforma **no** admite `dto` (400 sin
  `codigo`), pero sus vinculadas se construyen con el núcleo, así que una línea
  contra un `ctrpro` con dto legible hereda R15 (de mes y a origen, sin
  interruptor ni cambio en `create_proforma_use_case`): `tot`/`pre` de Sigrid,
  `dca.impbru` bruto, `dto` y `precio_bruto` en la línea de respuesta, y a origen
  `importe_origen_cadena` con ese `pre`.
- **Base fija de `dcapro` (F-025)**: la petición tampoco admite `iva`, pero sus
  líneas heredan del núcleo la base fija (de mes y a origen, sin interruptor ni
  cambio en `create_proforma_use_case`): las vinculadas no copian nada de otra
  `dcapro` y la sin vincular del contrato sigue tomando naturaleza, cuenta y
  analítica de su plantilla y el IVA de su `ctrpro`. Las arrastradas a origen
  (F-016 R12) siguen clonando su anterior (`proforma_origen_statements`).
- *infrastructure*: nada nuevo.
- **Ruta**: la llave `SIGRID_PROFORMA_WRITE_ENABLED` (R5) solo con `commit`,
  después de validar y antes del caso de uso; la de albaranes no la abre.
  `ProformaError` → 400 `details:{type, codigo[, lineas][, reparto]}`. Una traza por
  petición (R33) sin textos, nombres, CIF ni importes.

### `sigrid/proforma` a origen (F-016): un modo de la misma ruta, sin tocar el núcleo

Con `modo: "origen"` la proforma se registra a origen (`dca.docoritip` 1, `docoriide`
= la anterior; por línea `canorilin` y `canoriori` acumulado). Sin `modo`, F-007
exacta: cada rama nueva es inerte en mes y la respuesta no trae claves nuevas (R1).
La API **registra y valida**; elegir el modo, la anterior y qué línea continúa cada
una es del llamante (`proformas`), que lee Sigrid por `sql/read`
(`contrato_proformas.md` v1.2 §2.3). No toca el núcleo de F-009 ni `proforma_statements`:

- *domain*: `ProformaRequest` y `LineaProformaIn` ganan `modo`,
  `proforma_anterior`, `primera_de_cadena` y `linea_anterior` (combinaciones de R3
  → 400 sin `codigo`). `proforma_origen_models` amplía por **subclases** los códigos,
  el error, el fallo de línea, el aviso y la respuesta (`cadena`, campos de línea);
  los conjuntos y clases de F-007 no cambian.
- *application*: `proforma_origen_statements` — LP7 (la anterior por `cod` en el
  contrato), LP8 (sus sucesoras), LP9 (sus `dcapro`, `SELECT *` como plantilla),
  constantes con `?` validadas con `DatabaseReferenceGuard`, y funciones puras
  (validar la anterior y las continuaciones, aviso de R10, superponer las columnas a
  origen, construir las **arrastradas**, cabecera a origen, la del mes a origen e
  importe de cadena). `create_proforma_use_case` ramifica por `modo`: valida fuera
  (LP7-LP9), en `_construir` superpone la cadena y añade las arrastradas **al final**
  de `filas.dcapro` (así numeración, previa, `INSERT` y relectura E12 las cuentan sin
  cambiar el núcleo; no generan `ctrprodes`, `mov` ni `UPDATE`), en
  `_comprobar_dentro` relee LP8 por el cursor bajo el applock (R17) y en `_convertir`
  devuelve `ProformaOrigenResponse`.
- **Ruta**: tercera llave `SIGRID_PROFORMA_ORIGEN_ENABLED` (defecto `false`) solo con
  `commit` y `modo: "origen"`, después de la de F-007 y antes del caso de uso. La
  traza añade `modo`, `primera_de_cadena`, la anterior y los nº de continuadas y
  arrastradas.

### `sigrid/factura` (F-008): alta de la factura de compra, sin contabilidad

Da de alta UNA factura de compra **FR** (en REC, `cod` `FR<aa>/` + 5 cifras) o **FRGG**
(en RECGG, `FRGG<aa>/` + 4 cifras) con lo que arrastra el alta del escritorio: `con`
15, `dcf` (`cla` 1001, `synckey` = `referencia_externa`), `dcfpro` ×N, `dcfrec` ×0-1,
`con` 25 + `pag` por vencimiento (y el `pag cla 2` de la garantía), `consii`, `log` y,
con orígenes, `dcaprodes` y las marcas de los albaranes o proformas (`dcapro.canfac`,
`dca.estfac`/`fecfac`/`horfac`/`antestfac`, `con.est` CON → FAC, `ctrpro.canfac` y
`ctr.estfac`). **No** escribe asiento, `regiva`, `regirp`, `mov`, `dcfproana`,
`dcfpropar`, `dcfprodes`, `dcfproimp` ni `confir`, ni saca la factura de su estado
inicial, ni borra nada: «Comprobar» y «Contabilizar» siguen en el escritorio (P1).
La API **registra y valida; no deduce**: serie, modo, `a_origen`, vencimientos,
cuentas y analíticas los manda el llamante.

- *domain*: `factura_models` — `FacturaRequest` (`extra="forbid"`, números estrictos;
  campos de línea por serie: FR **o** `producto`/`partida`/`paride`/`unidad` **o**
  `cuenta`/`analitica` (enmienda 1; las dos cosas, «ambigua»), FRGG
  `cuenta`/`analitica`), `FacturaError` con `codigo` y `details`, `FacturaResultado`.
- *application*: `factura_lineas` (puro: línea de origen copiada de su `dcapro`, de mes
  o a origen por la regla de M63, comparación con `a_origen`; un solo constructor de
  línea sin origen con dos resolvedores, FR con las reglas de F-009 y FRGG con cuenta y
  analítica hoja, elegidos **por línea**: una FR sin producto va por el de cuenta;
  vencimientos), `factura_statements` (listas blancas de T0,
  constructores de filas, numeración y todo el SQL constante con `?`, validado con
  `DatabaseReferenceGuard`) y `create_factura_use_case` (orden de validación de design
  §7; idempotencia por `synckey` antes que los orígenes; previa solo con lecturas).
  La naturaleza de una FR con producto es la de `naturalezas_elegidas`
  (`albaran_compra_statements`, común con `sigrid/albaran`): forzada en
  `SIGRID_FACTURA_NATURALEZA_FORZADA` para `<emp>:<producto>` (L15A solo con esos `cod`)
  o la de la ficha (L15D solo con los `proide` no forzados).
- **Transacción**: `run_in_write_transaction` con applocks en orden fijo
  (`SIGRID_REFEXT_15`, `SIGRID_SERIE_15`, `SIGRID_IDE_con`, `_dcfpro`, `_dcaprodes`,
  `_dcfrec`, `_pag`, `_consii`, `_log`); dentro, reentrante: idempotencia y duplicadas
  otra vez, orígenes y sus líneas releídos con `UPDLOCK, HOLDLOCK` (y R14, R15, R22,
  totales y vencimientos otra vez), reserva de `cod` e `ide` (`pag` comparte `ide` con
  su `con`), `INSERT`s por lista blanca, `UPDATE`s condicionados y relectura de cada
  fila y cada marca antes del COMMIT (`NOCOUNT ON`: no se fía de `rowcount`).
- **Ruta**: llave propia `SIGRID_FACTURA_WRITE_ENABLED` (defecto `false`), tras validar
  el cuerpo y antes del caso de uso; ninguna otra la abre. Su 400 de validación es el
  de F-012 **sin** `input` ni `ctx` (R1: sin eco de CIF, número ni importes). La traza
  lleva obra, prefijo, `usu`, serie, modo, `commit`, estado, `cod`, nº de líneas por
  clase y de vencimientos, códigos y duración; nunca textos, CIF, número, cuentas ni
  importes.

### `sigrid/comparativo` (F-020): alta de un comparativo con todas sus ofertas

Da de alta UN comparativo de ofertas (`con` 46 en el estado inicial de su serie,
`cod` `<dnc.cod>_` + 4 cifras en `<OBR>` o `<prefijo><aa>/` + 4 en las demás; `com`;
una `comlin` por necesidad) y, de una vez, **todas** sus ofertas: por oferta `con` 12
(`OC<aa>/` + 4 cifras, `aa` de su fecha), `dco` (las 145 columnas de `dca`, `synckey` =
`referencia_externa`), una `dcopro` por línea del comparativo y una `comprv`; para la
oferta que llega en REB, la `rac` (1622 «Oferta recibida», 1 → 3) y su `log ope 5`; y un
`log ope 1` por cada `con`. **No** toca la DNC (`dnc`, `dncpro`), ni `confir`, `conext`,
`comlinpar`, `dcorec`, `dcopropar`, `dcoproana`, `dcoprodes` ni `rcg`, ni ejecuta procesos
ni lanza firmas, ni crea revisiones, ni hace `UPDATE` ni `DELETE`. Las UTE (empresa en
`conpro.empstr` de un proceso 46) quedan fuera (`empresa_en_ute`).

**La API registra lo que manda la app; no calcula ni elige.** El llamante lee Sigrid por
`sql/read` y manda necesidades (`dncpro.ide`), cantidades y precio de referencia, entes
(`prv` o `ref`, ficticios incluidos, sin trato especial), forma de pago, estado, fecha,
empleado, y por línea de oferta precio bruto, `dto`, `precio_neto`, importe, IVA (opcional:
sin él, `ivaide` 0) y cuota, más los totales. La API solo **comprueba** que cuadran
(`totales_no_cuadran` con `campo`, `esperado` y `diferencia`, solo diagnóstico) y escribe
lo recibido. De las fichas copia (D13) `natide`/`cueide` del producto (cuenta única con el
`cuacomcod` de su naturaleza, o `cuenta_no_resuelta`), lo de la necesidad, `pro.prepma`,
`obr.cenide`/`almide`, la identidad del ente y, si es `prv`, su cuenta, banco y dirección.

- *domain*: `comparativo_models` — `ComparativoRequest` (`extra="forbid"`, números
  estrictos; precios emparejados **por necesidad**), `ComparativoError` con `codigo` y
  `details` (`lineas`, `ofertas` o `diferencias`), `ComparativoResultado`.
- *application*: `comparativo_statements` (puro: numeración, estados, margen de ±31 días,
  UTE, `validar_lineas`, `validar_ofertas`, `fallos_de_cuadre` en `Decimal` con
  `ROUND_HALF_UP`, filas por lista blanca del esquema vivo de T0, `en_bloques` y todo el
  SQL constante con `?`, validado con `DatabaseReferenceGuard`) y
  `create_comparativo_use_case` (orden de validación de design §6; idempotencia por
  `dco.synckey` comparando obra, resumen, líneas, ofertas, necesidades y entes; previa
  solo con lecturas y `cod` provisional).
- **Transacción**: `run_in_write_transaction` con applocks en orden fijo
  (`SIGRID_REFEXT_46`, `SIGRID_SERIE_46`, `SIGRID_SERIE_12`, `SIGRID_IDE_con`, `_comlin`,
  `_comprv`, `_dcopro`, `_rac`, `_log`); dentro, reentrante: idempotencia otra vez, un
  `MAX` por serie y por tabla con `UPDLOCK, HOLDLOCK` (`ide` repartidos en memoria),
  `INSERT` de varias filas (≤ 2.099 parámetros y ≤ 1.000 filas por sentencia) en el orden
  `con`, `com`, `comlin`, `dco`, `dcopro`, `comprv`, `rac`, `log`, y relectura de cuentas
  y columnas clave antes del COMMIT. Mientras dura frena a `sigrid/albaran` y
  `sigrid/factura` (applock de `con`) y al escritorio: la traza mide
  `duracion_transaccion_ms` y `sentencias`, y la grabación de prueba (T19) decide si los
  topes (400 líneas, 20 ofertas, 1.200 líneas de oferta) bastan.
- **Ruta**: llave propia `SIGRID_COMPARATIVO_WRITE_ENABLED` (defecto `false`), tras
  validar el cuerpo y antes del caso de uso; ninguna otra la abre. Prefijos de
  `referencia_externa` en `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA` (vacía no admite
  ninguno). 400 de validación sin `input` ni `ctx`. La traza lleva obra, prefijo, `usu`,
  serie, estados, `commit`, estado, `cod`, nº de líneas y ofertas, códigos y duraciones;
  nunca textos, nombres, CIF ni importes.

### `sigrid/planificacion` (F-026): planificación valorada de la fase 0

Escribe el reparto mensual de las partidas de UNA obra en UN ámbito (COSTE 3 o VENTA 7)
de la fase 0: `obrparpre.planif` (el % **acumulado** de cada mes en tanto por uno,
separado por `|`, con la posición 1 en el mes de `obrfasamb.plafec`) y la cabecera
`obrfasamb.plafec` / `planif` (N periodos). **No crea** la planificación (se crea en el
escritorio: `planificacion_no_creada`), ni partidas, ni filas, ni toca medición, precio,
otras fases o ámbitos, el master, `obrparpar` u `obr`.

Seis operaciones combinables, **siempre en este orden** (design §7): 1 mover el bloque
(solo `plafec`, como el escritorio: todo cambia m meses; con algo editado o un paquete
antes del nuevo inicio, `mes_antes_del_inicio`: van en dos peticiones); 2 calcular el
inicio S (con las partidas no editadas) y el desplazamiento d de cada paquete; 3 ampliar
por delante, sin `mover` (`0|` delante de **toda** cadena no vacía, N += e: nada cambia
de mes); 4 mover paquetes (capítulo por `padide` o lista de partidas: d posiciones, atrás
solo quita ceros; los `0` finales más allá de N se quitan; la editada no se mueve);
5 alargar (sube N; nunca acorta); 6 editar (`porcentaje` o `importe`: texto de N
posiciones con el formato de la UI, `1` exacto en el último mes si la suma está dentro de
la tolerancia). Lo no afectado no cambia de mes. Toda operación es absoluta: repetir la
petición da `sin_cambios` (un test confirma dos veces cada ejemplo del diseño). La app decide el reparto y las fechas; la API valida y
registra. Lo que el datamart leería distinto (negativos, ceros tras un positivo, más de
2,5) se avisa, no se rechaza (`lectura_datamart_distinta`, con la regla de F-157 copiada).

- *domain*: `planificacion_models` — `PlanificacionRequest` (`extra="forbid"`, números
  estrictos, un ámbito, al menos una operación), `PlanificacionError` con `codigo` y
  `details.partidas` (todos los fallos de partidas, capítulos y paquetes juntos).
- *application*: `planificacion_statements` (puro: SQL constante `LP1`-`LP5` y
  `EP1`-`EP7` con `?`, validado con `DatabaseReferenceGuard`; resolución de partidas y
  capítulos, plan de cabecera, desplazamientos, conversión en `Decimal`, texto, avisos,
  `UPDATE` por bloques y fila del `log`) y `update_planificacion_use_case` (orden de
  validación de design §6; la previa solo lee).
- **Transacción**: `run_in_write_transaction` con applocks `SIGRID_PLANIF_<obr.ide>` y
  `SIGRID_IDE_log`; dentro, relee `obr.blofaspla`, la fila de `obrfasamb` y las de
  `obrparpre` del ámbito con `UPDLOCK, HOLDLOCK` (`planificacion_modificada` si cambió
  algo de lo vigilado), recalcula con lo releído, `UPDATE` de la cabecera solo si cambia,
  `UPDATE … FROM … JOIN (VALUES …)` solo de `planif` en bloques de 1.000 filas, un `log`
  `ope` 6 como los del escritorio (`MAX` + 1) y relectura antes del COMMIT
  (`filas_afectadas_inesperadas`). Ningún `INSERT` salvo el `log`, ningún `DELETE`.
- **Ruta**: llave propia `SIGRID_PLANIFICACION_WRITE_ENABLED` (defecto `false`), tras
  validar el cuerpo y antes del caso de uso; además `SIGRID_DOMAIN_WRITE_ENABLED`,
  credenciales de escritura y la base en `ALLOWED_WRITE_DATABASES`. Tope de partidas
  nombradas `SIGRID_PLANIFICACION_MAX_PARTIDAS` (8.000). 400 de validación sin `input` ni
  `ctx`; los mensajes de error no repiten la petición. La traza lleva obra, `usu`,
  ámbito, unidad, cuántas partidas y paquetes, acciones y meses de cabecera, `commit`,
  estado, códigos, filas, duraciones y sentencias; nunca valores, importes ni textos de
  `planif`.

### `sigrid/presupuesto` (F-023): presupuesto de la fase 0

Crea y edita el presupuesto de UNA obra en UN ámbito de trabajo (COSTE 3, CERTIFICACIÓN 5
o VENTA 7) de la fase 0: el árbol `obrparpar` (común a todos los ámbitos: editar un nodo
se ve en todos, aviso `nodo_comun_modificado`), la fila `obrparpre` de cada partida
(`can`, `pre`, `des`, `haydes`; el desglose de medición existente solo se borra o se
deja, D5b (a)) y, en COSTE, `dncpro.can` al cambiar la medición (`ROUND(canren × factor ×
medición, obr.decc)`, como el escritorio). Nodos por `ide` o por código bajo un padre
(`padre_ide`, `padre_codigo` o `padre_ref` a otro nodo de la petición); líneas de `des`
por posición y huella (`linea` + `huella`, SHA-256 de 16 hex) en 5 y 7; en COSTE la
descomposición no se escribe (`descomposicion_de_coste_no_disponible`: es F-031). El
precio lo manda la app en 5 y 7 (con descomposición y sin precio, la suma, solo en fila
nueva); en COSTE se calcula de las líneas de compras. Una partida nueva lleva además sus
filas vacías en los otros ámbitos de trabajo con cabecera de fase 0 abierta. **Nunca**
borra, ni mueve nodos (`cod`, `padide`, `pos`), ni toca `planif`, `obrfasamb`, el master
(8, 9, 11), fases > 0, ni otra columna de `dncpro` que `can`.

- *domain*: `presupuesto_models` — `PresupuestoRequest` (`extra="forbid"`, estricto, fase
  0, ámbito 3, 5 o 7, `referencia_externa`), `NodoIn`, `LineaDesIn` y `PresupuestoError`
  con `codigo` y `details.nodos` (todos los fallos juntos, con `indice`, `ref` y
  `codigo_fallo`).
- *application*: `presupuesto_statements` (puro: SQL `LE1`-`LE8` y `EE_*` con `?`,
  validado con `DatabaseReferenceGuard`; resolución de nodos, `pos` y herencia, plan de
  nodos y filas, precio, avisos, topes, bloques de `INSERT`/`UPDATE` y fila del `log`),
  `presupuesto_textos` (lectura y escritura del texto `des`, huellas, cantidades y
  redondeos), `presupuesto_compras` (precio y `can` de `dncpro`) y
  `update_presupuesto_use_case` (orden de validación de design §6; la previa solo lee;
  árbol paginado de 5.000 en 5.000).
- **Transacción**: `run_in_write_transaction` con applocks `SIGRID_PRESUP_<obr.ide>` y
  `SIGRID_PLANIF_<obr.ide>` (excluye a F-026 sobre la misma obra); dentro, relee con
  `UPDLOCK, HOLDLOCK` cabeceras, árbol, filas y `dncpro` y rehace el plan; los applocks
  `SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre` y `SIGRID_IDE_log` se toman con
  `sp_getapplock` justo antes de su `MAX(ide)` + 1; `INSERT` por niveles y bloques (≤ 200
  filas, ≤ 2.099 parámetros), `UPDATE … JOIN (VALUES …)` solo de lo que cambia, un `log`
  `ope` 6 el último y relectura antes del COMMIT (`filas_afectadas_inesperadas`). Antes de
  cada sentencia mira el reloj (`SIGRID_PRESUPUESTO_SEGUNDOS`, `tiempo_agotado`).
- **Ruta**: llave propia `SIGRID_PRESUPUESTO_WRITE_ENABLED` (defecto `false`), tras validar
  el cuerpo y antes del caso de uso; además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de
  escritura y la base en `ALLOWED_WRITE_DATABASES`. Topes `SIGRID_PRESUPUESTO_MAX_NODOS`
  (10.000, también en previa) y `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` (2.000, solo al
  confirmar, hasta medir). 400 sin `input` ni `ctx`; la traza nunca lleva textos ni
  importes.

## Semántica de dominio imprescindible

Reglas que **no** se deducen del código y que causan bugs si se ignoran:

1. **Dos bases con propósitos distintos, no una y su réplica.** `ruesma` es la
   base de **negocio** (todo dato y casi toda escritura). `ruesma_rep` es la
   base **documental** (BLOBs: PDFs y ofimática adjuntos a los conceptos): se
   lee por `documents/read` y se escribe **solo** por
   `sigrid/concepto-grafico`, nunca por `sql/write`. Las dos filas de un mismo
   documento se relacionan por **`(emp, cod)`**, nunca por `ide`: los `ide` de
   las dos `gra` divergen desde 2009 y el join por `ide` devuelve documentos
   ajenos el 99,85 % de las veces [MEDIDO].
2. **Casi todo en Sigrid es un Concepto (`con`)** con extensión 1:1 por tipo
   (`obr`, `ctr`, `dca`, `dcf`, `prv`…) que comparte el mismo `ide`. El
   discriminador es `con.tip`; el nombre legible es `con.res`. Para obtener
   código y descripción de casi cualquier objeto hay que hacer
   `JOIN dbo.con ON con.ide = X.ide`: la extensión sola no los tiene.
3. **`cod`, `res` y `fec` viven en `con`, NUNCA en la extensión.** Insertarlos
   en la extensión da `42S22 "El nombre de columna 'cod' no es válido"`.
4. **Las fechas son enteros `YYYYMMDD`**, y `0` significa nulo.
5. **`ide` no es IDENTITY y no hay SEQUENCE activa.** Se asigna por
   `MAX(ide)+1`, lo que es una condición de carrera: los endpoints de dominio
   lo resuelven con `sp_getapplock` + reintento. Quien escriba con `sql/write`
   se queda sin esa protección.
6. **Sigrid no tiene triggers: nada se recalcula solo.** Totales de cabecera,
   `canser`, estados `estser/estfac`, stock y PMP en el ledger `mov` los
   mantiene la API en los endpoints de dominio. Un INSERT a mano deja el ERP
   a medias.
7. **`con.est` es un entero cuyo significado depende del tipo y es
   configurable por instalación.** Nunca hardcodear un estado: resolverlo
   contra `dbo.conest` por `con.tip = conest.tip AND con.est = conest.est`.
8. **`dca` es albarán y `dcf` es factura.** Confundir `dcapro` con líneas
   facturadas es el error más frecuente.
9. **El facturado se prorratea sobre `tot`**: `SUM(canfac / NULLIF(can,0) * tot)`.
   `dcapro.pre` ya es el precio **neto** (`tot`/`can` sin redondear: el
   descuento de línea está dentro; el bruto es `tar` y el porcentaje, el texto
   `dto`), así que `canfac * pre` no ignora el descuento; prorratear sobre `tot`
   sigue siendo la regla porque es exacta al céntimo (corregido en F-018).
10. **Comparativo → contrato tiene doble vía** (`ctr.comide` y
    `comlin.ctride`): hay que deduplicar antes de sumar importes.

## Acceso a datos y sistemas externos

- **Único sistema externo: SQL Server on-premise de Sigrid** (PRODUCCIÓN, sin
  entorno de pruebas), alcanzado por red privada desde la Function App.
- **Límites duros**: `MAX_ALLOWED_ROWS` (1.000 filas por petición),
  `MAX_QUERY_TIMEOUT_SECONDS` (120 s) y un corte del balanceador a 230 s.
  Toda agregación se hace en SQL, nunca trayéndose filas para sumarlas fuera.
- **Tope de la consulta en las lecturas** (F-013): `execute_read_query` fija
  `connection.timeout` (plazo de consulta ODBC, `SQL_ATTR_QUERY_TIMEOUT`) **antes**
  de crear el cursor, porque pyodbc lo copia al cursor solo al crearlo. El tope
  es `min(timeout_seconds, QUERY_TIMEOUT_CEILING_SECONDS)`; sin `timeout_seconds`
  (las lecturas internas de los endpoints de dominio, con `model_construct`), el
  techo. El techo (230 s por defecto, de 1 a 230; decisión del humano del
  2026-12-16) coincide con el corte del balanceador: recorta, no rechaza, y
  `MAX_QUERY_TIMEOUT_SECONDS` sigue decidiendo qué valor se acepta. En una
  consulta que llega al techo el cliente suele ver antes el 504 del balanceador;
  lo garantizado es que SQL Server la cancela. Al vencer, el driver cancela la sentencia en el servidor
  (SQLSTATE `HYT00`/`HYT01`) y el adaptador lanza `QueryTimeoutError` (dominio,
  no hereda de `ValueError`), sin filas; `sql/read` responde **504** con
  `details.type` `QueryTimeoutError` y `details.timeout_seconds`, y los endpoints
  de dominio lo tratan como cualquier otro error de lectura. El plazo de login
  sigue siendo `timeout_seconds` (o `DEFAULT_QUERY_TIMEOUT_SECONDS`). Fuera de
  alcance: `sql/write` (F-027), las transacciones de escritura de dominio, que
  fijan el plazo **después** de crear el cursor y por eso no aplica, y
  `documents/read` y los lectores auxiliares, sin plazo de consulta.
- **SQL siempre parametrizado** con `?` y valores en `parameters`.
- **Las listas blancas de bases se aplican dos veces**: al campo `database` de
  la petición (la base de la conexión) y a **las bases que el SQL nombra
  dentro**, con `DatabaseReferenceGuard`. Sin lo segundo, una sentencia puede
  saltar a otra base de la misma instancia cualificando el nombre
  (`otra_base.dbo.tabla`) y la lista blanca no aplica nada. Los nombres de
  cuatro partes (servidor vinculado) se rechazan siempre. La lectura cruzada
  entre las bases de `ALLOWED_DATABASES` sigue permitida: hay diagnósticos que
  la usan. `documents/read` valida su `database` contra la misma
  `ALLOWED_DATABASES` (F-011), en el caso de uso y por igualdad exacta, antes
  de los identificadores y de conectar: fuera de ella, 400
  `BaseNoPermitidaError` (hereda de `ValueError`, pero su `details.type` nunca
  es `"ValueError"`, que para mcp-bbdd significa «sin binario»).
- **Toda base pasa por `IdentifierGuard` antes de conectar** (F-011, D2 = A1):
  `SqlServerRepository._connect` la valida con
  `IdentifierGuard.validate_identifier(database, field_name="database")` y
  compone `DATABASE=` con el valor validado, porque la cadena ODBC no la escapa.
  Es la defensa en profundidad de toda la API, no la lista blanca: cierra el
  dry-run de `contrato-lineas`, `albaran` (los dos modos) y `albaran-directo`,
  que conectan con la base de la petición sin mirar `ALLOWED_WRITE_DATABASES`
  (solo con `commit`), y el caso de una lista blanca mal configurada. Fuera del
  patrón, 400 `IdentifierValidationError` sin conectar.
- **Escritura apagada por defecto**, y encendida por capas independientes:
  credenciales `user_rw`, `ALLOWED_WRITE_PREFIXES`, `ALLOWED_WRITE_DATABASES`
  y, para dominio, `SIGRID_DOMAIN_WRITE_ENABLED` más `commit:true` explícito
  en la petición (por defecto **dry-run**). Albaranes, partes y documentos
  tienen además su segunda llave propia (`SIGRID_ALBARAN_WRITE_ENABLED`,
  `SIGRID_RECLAMACION_WRITE_ENABLED`, `SIGRID_DOCUMENT_WRITE_ENABLED`).
- **PROHIBIDO desde local**: escribir sin autorización expresa del humano para
  esa acción concreta; `DELETE` contra Sigrid en cualquier caso; escribir en
  `ruesma_rep` por cualquier vía que no sea `sigrid/concepto-grafico` (y ese,
  con `commit:true` solo con autorización expresa); y tocar `.env` o cualquier
  secreto.
- Los **tests no tocan red ni base de datos**: el puerto `SqlRepository` se
  dobla.

## Infra y despliegue

- Azure Function App (Flex Consumption, Python 3.12) + Storage Account + Key
  Vault para secretos + subnet dedicada para la integración de red hacia
  on-premise. Detalle y comandos en
  `docs/DEPLOYMENT_TERRAFORM_AND_CODE.md` y en `azure-apps/sigrid_api.md`.
- **Autenticación**: `x-functions-key` en cabecera; sin ella, 401.
- **Secretos**: solo en Key Vault / App Settings. Ni contraseñas, ni cadenas
  de conexión, ni claves, ni IDs de suscripción o tenant, ni IPs internas
  entran en el repositorio. `.env` nunca viaja ni se versiona.
