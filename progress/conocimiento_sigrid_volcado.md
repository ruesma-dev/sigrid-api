<!-- progress/conocimiento_sigrid_volcado.md -->
# Volcado del conocimiento de Sigrid a `azure-apps/sigrid_conocimiento/` (2026-12-02)

Encargo del líder: pasar lo medido de la base de Sigrid que tiene `sigrid-api` a la fuente única nueva
`azure-apps/sigrid_conocimiento/`, en el formato de su `README.md`, para que `mcp-sigrid` se lo sirva a una IA que
escribirá SQL libre (lectura y escritura) contra Sigrid en producción.

**Sin commit ni push.** No se ha ejecutado nada contra bases de datos. En `azure-apps` solo se tocaron los cinco
YAML nuevos y la sección 9 de `sigrid_api.md`. Antes de editar, `git fetch`: `main` no iba por detrás de `origin`
(va **1 commit por delante**, de antes de este trabajo y sin subir), así que no hizo falta `pull`.

## 1 · Qué se ha escrito

| Fichero (en `azure-apps/sigrid_conocimiento/`) | Reglas | Bloqueantes |
|---|---|---|
| `modelo.yaml` | 13 | 6 |
| `presupuesto.yaml` | 9 | 6 |
| `compras.yaml` | 18 | 14 |
| `documentos.yaml` | 7 | 4 |
| `escritura.yaml` | 15 | 11 |
| **Total** | **62** | **41** |

Los cinco con `version: 1`, `area`, `dueno: sigrid-api` y `reglas` con las claves exactas del README
(`codigo`, `titulo`, `severidad`, `tablas`, `aplica_a`, `resumen`, `regla`, `motivo`, `medido`, `ver` opcional).
Comprobado con PyYAML (el `.venv` del datamart; el Python del sistema no lo trae): **los cinco parsean**, **ningún
código repetido** entre ficheros, todo `ver: [S-…]` apunta a un código que existe, todos los códigos en `S-`, y los
`ver: [R-…]` apuntan a reglas que existen hoy en `datamart-seg-anual/config/diccionario/00_global.yaml`. Barrido de
datos sensibles (CIF/NIF, logins, nombres de proveedores o personas, URL, IP, tenant): limpio.

### modelo.yaml

| Código | Sev. | Título |
|---|---|---|
| `S-MOD-CABECERA-EN-CON` | bloqueante | El código, el nombre, la fecha, el tipo y el estado de un documento viven en con, no en su extensión |
| `S-MOD-TIPOS-CONCEPTO` | bloqueante | Mapa medido de con.tip, el discriminador de todo concepto |
| `S-MOD-ASIENTO-COMPARTE-COD` | bloqueante | El asiento contable (tip 20) reutiliza el código del documento que contabiliza |
| `S-MOD-UNICIDAD-COD` | bloqueante | Un código solo es único por (empresa, tipo), y un código borrado se reutiliza |
| `S-MOD-ESTADOS-CONEST` | bloqueante | con.est solo significa algo junto con con.tip, y se resuelve en conest |
| `S-MOD-SERIES-COD` | importante | Los códigos salen de series con prefijo, año o mes y número de cifras fijo; la serie no se guarda |
| `S-MOD-FECHAS-DE-ALTA` | importante | con.fec es la fecha de alta, no la del documento; tiemod va en UTC y hor en hora local |
| `S-MOD-EMPIDE-ES-EMPLEADO` | importante | empide es el empleado que da de alta el documento, no la empresa ni el proveedor |
| `S-MOD-PROVEEDOR-POR-CIF` | importante | Un CIF puede tener varias fichas de proveedor; se filtra por empresa, tipo y baja |
| `S-MOD-SQLSERVER-2012` | importante | El motor es SQL Server 2012 con intercalación sin mayúsculas y columnas text e image |
| `S-MOD-REDONDEO-DECIMAL` | bloqueante | Los importes son float; se redondean en decimal, mitad lejos del cero, nunca con ROUND sobre float |
| `S-MOD-CATALOGOS-Y-EXTENDIDOS` | aviso | Catálogos aux*, campos extendidos conext y contactos siguen patrones fijos |
| `S-MOD-UTE-SIN-MARCA` | aviso | Las UTE no están marcadas en la ficha de empresa; obr.tipute no las identifica |

### presupuesto.yaml

| Código | Sev. | Título |
|---|---|---|
| `S-PRE-ARBOL-PARTIDAS` | bloqueante | El árbol de partidas es uno por obra y común a todos los ámbitos; la partida se identifica por su ide |
| `S-PRE-FILA-POR-AMBITO-Y-FASE` | bloqueante | obrparpre tiene una fila por (obra, partida, ámbito, fase) y una partida puede no tenerla en un ámbito |
| `S-PRE-TOTAL-PARTIDA` | importante | El total de una partida es ROUND(can · ROUND(pre, obr.decp), obr.deci), y puede ser 0 o negativo |
| `S-PRE-DESCOMPOSICION-TEXTO` | importante | La descomposición de una partida es texto en obrparpre.des, con líneas ~D\| de 37 campos |
| `S-PRE-ESCRIBIR-ESTRUCTURA` | bloqueante | Crear o vaciar partidas toca el árbol y una fila por ámbito y versión, y Sigrid no protege las versiones cerradas |
| `S-PRE-PLANIF-ACUMULADO` | bloqueante | La planificación temporal es un % ACUMULADO por mes en texto, anclado en obrfasamb |
| `S-PRE-PLANIF-LECTURA` | bloqueante | Cómo se lee planif sin inventar meses, la regla validada al céntimo del datamart |
| `S-PRE-PLANIF-CABECERA` | importante | obrfasamb es la cabecera de la planificación; existe antes de planificar y su est 2 es fase cerrada |
| `S-PRE-PLANIF-ESCRIBIR` | bloqueante | Escribir la planificación son N posiciones exactas y, si se adelanta plafec, desplazar todas las cadenas |

`S-PRE-PLANIF-ESCRIBIR` lleva en `medido` «Diseño F-026, pendiente de T0»: lo medido (formato, qué guarda Sigrid)
se cita aparte con M110, M111 y M115 de `explore_F-026.md`.

### compras.yaml

| Código | Sev. | Título |
|---|---|---|
| `S-COM-DCA-ALBARAN-DCF-FACTURA` | bloqueante | dca es el albarán y dcf la factura; las líneas de albarán no son lo facturado |
| `S-COM-PROFORMA-ES-ALBARAN` | bloqueante | Una proforma es un albarán tip 14, y casi siempre de la serie AC; también lo son las provisiones PREV_ |
| `S-COM-PROFORMA-MES-U-ORIGEN` | bloqueante | dca.docoritip en la cabecera es «a origen» (0/1), no un tipo; el origen se suma con tot, nunca con canoriori |
| `S-COM-LINEA-VINCULADA` | importante | Una línea va contra su contrato solo si docoritip = 44 y linoriide = ctrpro.ide; tener contrato en la cabecera no basta |
| `S-COM-PRECIO-NETO-Y-DTO` | bloqueante | pre es el precio NETO, tar el bruto y dto un texto 'N%'; tot = ROUND(can·tar·(1−d), 2) |
| `S-COM-IMPORTE-CONTRATO` | bloqueante | El importe de un contrato es Σ ctrpro.tot; ctr.tot va neto de retención o con IVA |
| `S-COM-SERVIDO-Y-FACTURADO` | importante | Servido y facturado se calculan desde las líneas; ctr.estser y estfac pueden estar viejos |
| `S-COM-STOCK-EN-MOV` | bloqueante | El stock y el PMP viven solo en el ledger mov, y solo para productos con tipmov = 1 |
| `S-COM-RETENCION` | bloqueante | La retención de garantía va en dcarec y dcfrec, sale del contrato y se hereda del albarán a la factura |
| `S-COM-TOTALES-CABECERA` | bloqueante | Los totales de cabecera son sumas de líneas que nadie recalcula y la regla del IVA cambia por documento |
| `S-COM-IVA-DE-LINEA` | bloqueante | ivaide es el con.ide del tipo de IVA de la empresa del documento, y la tasa no identifica el código |
| `S-COM-FACTURA-POR-LINEA` | bloqueante | Factura y albarán se enlazan por línea; dca.idefac, antestfac y facoriide no sirven para eso |
| `S-COM-FRONTERA-CONTABLE` | bloqueante | Dar de alta una factura no la contabiliza; asiento, regiva y regirp los crea «Contabilizar» |
| `S-COM-PAGOS` | importante | Cada vencimiento es un concepto pag (tip 25); la retención tiene el suyo y Tesorería divide después |
| `S-COM-COMPARATIVO` | bloqueante | Un comparativo cuelga de las necesidades de la obra y sus revisiones comparten ofertas con el original |
| `S-COM-OFERTANTE` | bloqueante | El ofertante es dco.entide, que puede ser un proveedor o una referencia; los ficticios se reconocen por el nombre |
| `S-COM-COMPARATIVO-A-CONTRATO` | bloqueante | Comparativo y contrato se enlazan por dos vías; hay que deduplicar antes de sumar |
| `S-COM-FIRMAS-CONFIR` | importante | Las firmas viven en confir por bloques; el vigente es el de mayor idbloque y deshacer no lo borra |

### documentos.yaml

| Código | Sev. | Título |
|---|---|---|
| `S-DOC-DOS-BASES` | bloqueante | ruesma es la base de negocio y ruesma_rep la documental; ruesma_rep no es una réplica y guarda la única copia de los ficheros |
| `S-DOC-PAREJA-EMP-COD` | bloqueante | El adjunto de negocio y su binario se emparejan por (emp, cod), nunca por ide |
| `S-DOC-VIN-Y-CLASE` | importante | gra.vin dice dónde está el binario y gra.gratipide es la clase del adjunto, que en la documental va siempre a 0 |
| `S-DOC-ADJUNTAR` | bloqueante | Adjuntar un documento son tres filas en una transacción, con el mismo cod y emp en las dos bases |
| `S-DOC-PARTE-RECLAMACION` | bloqueante | Un parte de posventa es con 708 + rcp + rcpint + log, y hay más de mil con 708 sin rcp |
| `S-DOC-PARTE-OFICIOS` | aviso | Una UPV se resuelve por empresa y código y los oficios de obra no son únicos por oficio ni por proveedor |
| `S-DOC-POSVENTA-SIN-COSTE` | importante | Sigrid no enlaza un parte de posventa con su coste; el coste entra como albarán en la obra POSTV2 |

### escritura.yaml

| Código | Sev. | Título |
|---|---|---|
| `S-ESC-PRODUCCION` | bloqueante | Sigrid es producción sin entorno de pruebas; toda escritura necesita autorización expresa para esa acción |
| `S-ESC-USAR-ENDPOINT` | bloqueante | Si existe un endpoint de dominio de sigrid-api para lo que quieres escribir, se usa ese |
| `S-ESC-SIN-TRIGGERS` | bloqueante | Sigrid no tiene triggers, ni IDENTITY, ni valores por defecto; todo lo derivado lo escribe quien escribe |
| `S-ESC-NUNCA-DELETE` | bloqueante | Nunca DELETE contra Sigrid; anular o borrar se hace en la UI |
| `S-ESC-RESERVA-IDE` | bloqueante | El ide se reserva con MAX + 1 bloqueando, dentro de la transacción y con los applocks de sigrid-api |
| `S-ESC-RESERVA-COD` | bloqueante | El código de serie se reserva dentro de la transacción, por empresa y con el número de cifras exacto |
| `S-ESC-FILA-DESDE-CERO` | bloqueante | Una fila nueva se construye desde su vacío, columna a columna; nunca copiando otra fila |
| `S-ESC-ALBARAN-COMPLETO` | bloqueante | Dar de alta un albarán o una proforma es con, dca, dcapro, ctrprodes, mov, contadores del contrato, retención y log, todo junto |
| `S-ESC-FACTURA-COMPLETA` | bloqueante | El alta de una factura de compra escribe documento, cartera, SII y marcas del albarán, y nada de contabilidad |
| `S-ESC-COMPARATIVO-COMPLETO` | importante | Un comparativo con sus ofertas son seis tablas y una fila de log por concepto; no se calcula nada ni se lanzan firmas |
| `S-ESC-PROCESOS-NO-SON-UPDATE` | bloqueante | Los cambios de estado los hacen procesos; un UPDATE de con.est deja un estado que el escritorio no sabe deshacer |
| `S-ESC-LOG-DE-ALTA` | importante | El escritorio deja una fila de alta en dbo.log por cada concepto que crea |
| `S-ESC-TRANSACCION-Y-RELECTURA` | importante | Un documento, una transacción, releído antes del COMMIT; los UPDATE condicionados al valor leído |
| `S-ESC-ENSAYO-SIN-GRABAR` | bloqueante | Se ensaya sin grabar, y WHERE 1 = 0 no protege si la consulta lleva un agregado |
| `S-ESC-IDEMPOTENCIA` | importante | synckey está vacío en lo que da de alta el escritorio y sigrid-api lo usa para no duplicar |

Criterio de reparto: `compras.yaml` dice cómo se **lee** cada documento de compra; las recetas de **escritura** de
albarán, factura y comparativo están en `escritura.yaml` (con `ver:` cruzados). La escritura de adjuntos y partes se
quedó en `documentos.yaml` y la de presupuesto y planificación en `presupuesto.yaml`, por ser de su área.

## 2 · `sigrid_api.md` §9

Cuerpo de «## 9. Conocimiento del modelo de datos Sigrid» sustituido (título intacto) por un párrafo que remite a
`sigrid_conocimiento/` como fuente única desde el 2026-12-02 y una tabla 9.1-9.8 → fichero → códigos. Nada más del
documento cambió: el índice cita `#9-conocimiento-del-modelo-de-datos-sigrid`, que sigue valiendo, y no cita
subsecciones 9.x. Fin de línea CRLF conservado (`git diff --stat`: 19 líneas nuevas, 199 quitadas, solo esa sección).
Lo que la vieja §9 decía y no tenía sitio obvio se añadió a los YAML: `bas.conagrega` (en `S-MOD-CABECERA-EN-CON`),
los catálogos `aux*`/`conext`/`concnt` (`S-MOD-CATALOGOS-Y-EXTENDIDOS`), `com.natide`/`cocide`, `mov.fecdoc` 0.

## 3 · Quién enlaza a una subsección 9.x

Búsqueda en `azure-apps` y `sigrid-api` (sin `.git` ni `.venv`). Fuera de los informes históricos, quedan apuntando
a una subsección que ya no existe:

| Dónde | Cita | Qué hacer (no hecho: fuera del encargo) |
|---|---|---|
| `azure-apps/sigrid_api.md` §8.6 (≈ línea 1243) | «como la UI (§9.5)» | Cambiar por `S-COM-LINEA-VINCULADA` / `S-ESC-FILA-DESDE-CERO`. El encargo prohibía tocar fuera de §9 y el índice |
| `sigrid-api/BACKLOG.md` y `harness/features.json` (F-020) | «`azure-apps/sigrid_api.md` §9.6» (ficticios) | `features.json` es la fuente y `BACKLOG.md` se genera: cambiar la descripción por `S-COM-OFERTANTE` |
| `sigrid-api/specs/F-009-alta-albaran-compra/contrato_albaranes.md` | «`sigrid_api.md` §9.4» (CIF sin prefijo de país) | Ahora `S-MOD-PROVEEDOR-POR-CIF` |
| **`sigrid-api/specs/F-026-planificacion-valorada/design.md` §4 y §10, y `tasks.md` T18** | «`azure-apps/sigrid_api.md` … §9 (`planif`, `plafec`, `obrfasamb.planif`)» | **Importa a la feature en curso:** T18 ya no debe escribir en §9 de `sigrid_api.md` sino actualizar `presupuesto.yaml` (`S-PRE-PLANIF-*`), y quitar «pendiente de T0» de `S-PRE-PLANIF-ESCRIBIR` cuando T0 lo confirme |
| Specs cerradas: F-006 (§9.2), F-008 design (§9.5), F-018 (§9.4), F-020 (§9.6), F-025 (§9.5) | Tareas de documentación ya hechas | Histórico; no hace falta tocarlas |
| `progress/` (impl/review de F-006, F-009, F-018, F-025; `explore_F-018.md`) | Ídem | Histórico |

No son enlaces a `sigrid_api.md`: `docs/propuestas/2026-09-03_endpoint_adjuntar_documento.md` (§9.x propios),
`specs/F-004…/design.md` («propuesta §9.1»), `docs/ARCHITECTURE.md` («§Semántica 9»).

## 4 · Contradicciones encontradas (se quedó la fuente más reciente; consta en el `motivo` de cada regla)

1. **`con.tip 40`**: la memoria `tipos-de-concepto-y-graficos-sigrid` (2026-09/10) dice «cliente»; F-020 M82
   (2026-11-24) mide 4.433 ofertas cuyo ente es un `tip 40` de la serie «Referencias». Queda «referencia» en
   `S-MOD-TIPOS-CONCEPTO`. **Conviene corregir esa memoria.**
2. **Capítulos en `obrparpre`**: la memoria `presupuesto-sigrid-partidas-y-descompuestos` (2026-11-24, obra 0728)
   dice que no tienen filas; F-026 M112 (2026-12-01, 147 obras) cuenta 1.175 filas de capítulo en COSTE. Queda la
   medición (`S-PRE-ARBOL-PARTIDAS`). **Conviene corregir esa memoria.**
3. **`dcf.facoriide`**: la vieja §9.5 lo presentaba como el enlace abono → factura; F-008 M57 lo mide a 0 en los 326
   abonos de FR26 (`S-COM-FACTURA-POR-LINEA`).
4. **Descuadres de la UI en ofertas**: F-020 M84 los atribuía a la UI midiendo en `float`; M95 los deshace en
   `decimal` (`S-MOD-REDONDEO-DECIMAL`).
5. **«Validar exige todas las ofertas en REB»**: es la respuesta del administrador de Sigrid (correo del
   2026-11-27, recogida en `explore_F-024.md`), no una medición, y choca con M107 (5 ofertas PDT en validaciones de
   noviembre). Va en `S-ESC-PROCESOS-NO-SON-UPDATE` citando que es su palabra.
6. **Códigos M-nn no únicos entre informes**: `explore_F-025.md` y `explore_F-026.md` usan los dos M108-M115 para
   cosas distintas; `explore_F-015.md` numera sus propios M1-M28, que chocan con los de `explore_F-007.md`. En
   `medido` se cita siempre fichero + código. Sería sano que el arnés exija numeración global o por feature.

## 5 · Dudas y avisos para quien decida

- **`mcp-sigrid` con SQL libre salta las barreras de `sigrid-api`.** `DatabaseReferenceGuard`, la lista blanca de
  bases y la política «`ruesma_rep` solo por `sigrid/concepto-grafico`» viven en la API. Medido en F-002: el usuario
  de escritura tiene `INSERT` y `UPDATE` sobre `ruesma_rep.dbo.gra` (única copia de 359.000 documentos, recuperación
  `SIMPLE`). Si `mcp-sigrid` escribe con ese usuario, la regla `S-DOC-DOS-BASES` es texto, no barrera.
- **Applocks**: `S-ESC-RESERVA-IDE` pide a quien escriba por SQL que tome los mismos `sp_getapplock` que
  `sigrid-api` (`SIGRID_IDE_<tabla>`, `SIGRID_SERIE_<tip>`…, el de `log` el último). Es lo que evita duplicar `ide`
  con la API; que `mcp-sigrid` lo haga de verdad es decisión de su diseño.
- **`R-SIGRID-CON` es `entrega: fuera_mcp`** en el datamart (no se publica en `_meta`). Varias reglas `S-` la citan
  en `ver:`; mientras el datamart no traiga su `datamart_*.yaml`, ese `ver` no resuelve en ningún sitio servido.
- `S-MOD-SQLSERVER-2012` nombra funciones que no existen en 2012 (`STRING_SPLIT`, `OPENJSON`, `STRING_AGG`) por la
  versión medida (11.0.6020), no porque se probaran una a una.
- `S-ESC-PRODUCCION` y `S-ESC-USAR-ENDPOINT` son política del proyecto (CLAUDE.md, §7 de `sigrid_api.md`), no
  mediciones; se dejaron porque son lo que más muerde a una IA que escribe.
- Excluido a propósito por sensible: logins que aparecen en los `gra.cod` de ejemplo (se escribe `<login>`), nombres
  de proveedores y de obras de los informes, importes de contratos o proformas concretos y el ejemplo numérico de
  PMP de §9.7.

## 6 · Lo que queda para el humano

- Revisar y hacer el commit en `azure-apps` (los cinco YAML y `sigrid_api.md`; el README ya estaba sin versionar).
  `main` de `azure-apps` ya iba 1 commit por delante de `origin` antes de este trabajo.
- Después: `git -C C:\Users\pgris\PycharmProjects\azure-apps pull --rebase` y `git -C … push`.
- Decidir si se corrigen las citas a §9.x de la tabla del punto 3 (sobre todo T18 de F-026) y las dos memorias del
  punto 4.
