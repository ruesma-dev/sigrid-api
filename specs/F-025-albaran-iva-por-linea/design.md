# F-025 · Diseño (v1)

**Rigor: `critico`.** Disparadores de `CHECKPOINTS.md` §Niveles de rigor: **2** (escribe en producción: `dcapro` del SQL
Server de Sigrid, por `sigrid/albaran` y `sigrid/proforma`) y **4** (cambia el contrato público con albaranes,
`specs/F-009-alta-albaran-compra/contrato_albaranes.md` §2-§4, y con proformas, `contrato_proformas.md`). Medidas:
[`progress/explore_F-025.md`](../../progress/explore_F-025.md) (M108-M115). Base: F-009 design §Filas, F-015 design
§Lista blanca (D6), F-018 design D8-D10, F-008 R24 (`iva` por código en `sigrid/factura`).

## La decisión de fondo

**Un campo opcional más en la línea, `iva` (código), que manda sobre el `ctrpro` y la plantilla; y la `dcapro` deja de
clonarse: se construye sobre una base fija de 71 columnas, como la `dca` desde F-015.** Sin ruta nueva, sin App
Setting, una lectura nueva (L18) y ninguna escritura nueva. El cambio vive en el modelo, el constructor puro y el caso
de uso del modo extendido; la proforma lo hereda por el núcleo. Sin `iva`, el IVA se resuelve como hoy (compatibilidad
de sv9, que reenvía peticiones guardadas, M115).

- **Por qué base fija y no «resetear más».** M111-M112: las vinculadas heredan 32 columnas de una línea de **otro
  proveedor y documento**; cuatro ya han dejado daño (`med`, `canmed`, `natide`, `anexo`: 80 líneas, 40 albaranes) y
  las otras 28 están hoy a 0 solo porque la plantilla las traía a 0. Una lista de reseteo vuelve a fallar con la
  siguiente columna; una base fija no (mismo argumento que F-015 D6 para `dca`).
- **Lo que hace la UI con una vinculada** (M111): copia del `ctrpro` `natide` (100 %), `anexo` (100 %), `cueide`
  (99,93 %), `caaide` e `ivaide` (97 %, el usuario lo cambia en el 3 %); `med` vacío. Es la mecánica de Sigrid, no una
  elección de negocio: la API la reproduce.
- **El IVA es de la app.** Elegir entre `I21`, `I21NDED` e `I21RCC` (misma tasa, M113) es negocio: el código lo manda
  la app; la API valida que exista y esté vigente en la empresa de la obra y lo registra.
- **Cálculos existentes.** La cuota (`round(tot·iva, 2)`), `totiva`, `totdoc`, `tot` y la retención no cambian de regla:
  cambia la tasa que reciben cuando la línea trae `iva` (R8). La retención de clase 4 (`bas` = `totdoc`) se mueve con el
  IVA, como ya lo hacía con el de la plantilla.
- **Límite de microservicio: cabe.** Registrar el IVA que manda el llamante y construir la línea como el ERP es dar de
  alta bien el documento.

## Frontera

**¿Cruza la frontera del proyecto? Sí.** Cambia el contrato de `POST /api/sigrid/albaran` (campo `lineas[].iva`, código
de línea `iva_no_valido`, aviso `iva_distinto_del_contrato`, columnas de `dcapro` escritas, `producto_sin_historico`
solo en sin vincular) y lo que `sigrid/proforma` escribe en `dcapro`. Documentos: `azure-apps/sigrid_api.md` §8.6,
§8.10 y §9.5 (commit aparte en `azure-apps`, protocolo de `CLAUDE.md`), `contrato_albaranes.md` v8.6 y
`contrato_proformas.md` v1.4 (§Contratos). Sin variables de entorno, sin bases nuevas, sin recursos de Azure.

## Decisiones (D1-D10 decididas por el humano el 2026-11-26)

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Forma del campo IVA | (a) `iva` = **código** del IVA (`con.cod`, `tip` 23) en la empresa de la obra, p. ej. `"I21"`, como `sigrid/factura` (F-008 R24); (b) `ivaide` (`con.ide`): exige a la app leer el catálogo por `sql/read` por empresa (cada `ide` es de una sola, M113); (c) **tasa** (`0.21`) resuelta por la API, con error si es ambigua: en la empresa 1 lo es **toda** tasa usada (0,21 → `I21`/`I21NDED`/`I21RCC`; 0,10 → 3; 0,04 → 3; 0,00 → 25 códigos, entre ellos `i0`, `ISP21`, `IE21`; M113), así que rechazaría casi siempre o la API tendría que elegir uno, que es negocio; (d) tasa + mapeo tasa → código en una App Setting: la elección de negocio pasa a la configuración de sigrid-api | (a). Con tasa, **ninguna** gana: elegir uno de dos IVA de la misma tasa es una decisión de negocio que toma albaranes (p. ej. 0,21 → `I21`, 0,10 → `I10`, 0,04 → `i4`; para 0,00 tiene que decidir entre `i0`, `ISP21`, …), con el catálogo de M113 o leyéndolo por `sql/read` | (a) (humano, 2026-11-26) |
| D2 · Qué IVA se admiten | (a) cualquiera **vigente** de la empresa de la obra (`fecbaj` = 0); (b) además, solo los de una App Setting `SIGRID_ALBARAN_IVAS` (lista blanca, como `SIGRID_FACTURA_IVAS` de F-008) | (a): el usuario lo cambia línea a línea (M114: la UI usa 8 códigos en 2026; `ISP21` en 33.384 líneas a mano); una lista obligaría a desplegar configuración por cada código nuevo. (b) si el humano quiere la misma puerta que la factura | (a) (humano, 2026-11-26) |
| D3 · Vinculada con `iva` distinto del `ctrpro` | (a) se escribe el pedido y aviso informativo `iva_distinto_del_contrato`; (b) se escribe sin aviso; (c) se rechaza | (a): validar sin pisar, como `dto` (F-018 D3); la UI lo cambia en el 3 % (M111) | (a) (humano, 2026-11-26) |
| D4 · Línea sin `iva` | (a) como hoy (vinculada del `ctrpro`; sin vincular, L8b → L8, también si es una `PREV_` o `PROF`); (b) L8b/L8 sin `PREV_` ni `PROF` solo en el perfil del albarán (en la proforma la plantilla correcta **es** la proforma anterior: no vale para los dos); (c) `iva` obligatorio en las sin vincular | (a): compatibilidad (sv9 reenvía peticiones guardadas sin el campo) y la API no elige; sv9 mandará siempre `iva`. (c) rompe esas peticiones | (a) (humano, 2026-11-26) |
| D5 · Construcción de la `dcapro` | (a) **base fija** de 71 columnas (R10-R15); L8 deja de leerse para vinculadas; L8b/L8 solo para el IVA de una sin vincular sin `iva` (y lo de F-007 R17); (b) seguir clonando L8/L8b y aplicar a las vinculadas `_RESETEO_SIN_VINCULAR` más `natide`/`cueide`/`anexo` del `ctrpro` | (a): las 12 que nadie toca y las 28 de las vinculadas dejan de depender de la línea de otro (M112); mismo `INSERT` | (a) (humano, 2026-11-26) |
| D6 · `producto_sin_historico` | (a) solo en sin vincular sin `iva` y sin plantilla (una vinculada ya no la necesita; con `iva`, no se lee plantilla); (b) como hoy | (a). Aviso a albaranes: es el único **bloqueante** de su defecto (contrato §3.2) y deja de salir en las vinculadas | (a) (humano, 2026-11-26) |
| D7 · La proforma | (a) hereda D5/D6 sin interruptor (como F-018 D10), sin admitir `iva`; (b) interruptor de perfil para dejarla como hoy | (a): sus vinculadas también heredan `med` de otra proforma (en el escritorio, `med` en 6.807 de 16.880, M110) | (a) (humano, 2026-11-26) |
| D8 · Lo ya grabado (M109-M111) | (a) no se corrige en F-025: la lista va en `explore_F-025.md` y el humano decide quién lo corrige desde la UI; (b) feature aparte de corrección (hoy no hay endpoint de modificación; `sql/write` no recalcula) | (a). IVA: **`AC26/34206`, 5 líneas al 0 %** (y `AC26/33910` ya corregido). Vinculadas: **80 líneas en 40 albaranes** (12 `med`/`canmed` en 7, 38 `natide` en 15, 41 `anexo` en 24), 2026-10-14 a 2026-11-23; una es `AC26/30670`, la prueba de F-015 | (a) (humano, 2026-11-26) |
| D9 · Respuesta | (a) sin claves nuevas (`filas.dcapro[].ivaide`, `iva_cuota`); (b) `iva` (código) en cada línea | (a): R7 de F-018, una línea sin cambios se vuelca igual | (a) (humano, 2026-11-26) |
| D10 · Clásico y `albaran-directo` | (a) no se tocan (obsoletos, sin consumidores, F-009 R4); se documenta en §8.7 que `albaran-directo` calcula la cuota con la tasa de la plantilla aunque llegue `ivaide` (M115); (b) corregir `albaran-directo` aquí | (a) | (a) (humano, 2026-11-26) |

## Ficheros a crear

| Fichero | Qué contiene |
|---|---|
| `tests/test_f025_models.py` | R1, R19: `iva` válido e inválido; códigos nuevos en los conjuntos cerrados |
| `tests/test_f025_statements.py` | R10, R11, R13, R15, R21: base fija, `ORIGEN_DCAPRO_*`, constructores con `ivaide`, `INSERT`, L18 |
| `tests/test_f025_use_case.py` | R2-R9, R12, R14, R18, R20, R22 con el doble de F-009 sin modificarlo (subclase con L18 y una plantilla «sucia») |
| `tests/test_f025_proforma.py` | R14, R16: mes, a origen (arrastradas intactas), `del_contrato`, `iva` → 400 sin código |
| `tests/test_f025_compatibilidad.py` | R17, R23: peticiones de F-009, F-015, F-018, F-007, F-016 sin `iva`; diferencias solo en las columnas declaradas |
| `specs/F-025-albaran-iva-por-linea/verificacion_manual.md` | Comandos literales de §V |

## Ficheros a modificar

| Fichero | Qué cambia |
|---|---|
| `domain/models/albaran_compra_models.py` | `LineaAlbaranIn.iva`; `iva_no_valido` en `CODIGOS_LINEA`; `iva_distinto_del_contrato` en `CODIGOS_AVISO` |
| `application/use_cases/albaran_compra_statements.py` | `DCAPRO_COLUMNAS`, base fija, `ORIGEN_DCAPRO_*`, L18 y `leer_ivas`; `construir_dcapro_vinculada` y `_sin_vincular` sin `plantilla` y con `ivaide`; fuera `_RESETEO_SIN_VINCULAR`, `_DCAPRO_SIN_PLANTILLA` y `_base_de_linea` (absorbidos) |
| `application/use_cases/create_albaran_compra_use_case.py` | §Flujo: `_Catalogo` (L18, fallos, plantilla solo si hace falta), `_construir`, avisos, traza |
| `tests/test_f009_models.py`, `tests/test_f016_models.py` | Una línea por código nuevo en los conjuntos que lo fijan (precedente F-018 D12) |
| `tests/test_f009_equivalencia.py` | `DECLARADAS["dcapro"]` gana las columnas de origen nuevo (`ORIGEN_DCAPRO_VINCULADA`), como F-015 R26 |
| `tests/test_f009_statements.py`, `tests/test_f009_mutacion.py`, `tests/test_f008_naturaleza_albaran.py` | Solo las llamadas a los constructores (sin `plantilla`, con `ivaide`) y las aserciones de columnas heredadas o de `producto_sin_historico` en vinculadas (R11-R13; lista cerrada en `impl_F-025.md`) |
| `specs/F-009-…/contrato_albaranes.md`, `specs/F-007-…/contrato_proformas.md` | v8.6 y v1.4 (§Contratos), **antes** de implementar (T0) |
| `docs/ARCHITECTURE.md`, `function_app.py` (docstring de `sigrid_albaran`), `azure-apps/sigrid_api.md` | R25 |

## Ficheros que NO se tocan

`infrastructure/` (guardias y repositorio), `config/settings.py` (D2 = (a): sin App Setting),
`create_purchase_albaran_use_case.py`, `create_direct_albaran_use_case.py`, `albaran_domain_models.py`,
`albaran_directo_models.py` (D10), `create_proforma_use_case.py`, `proforma_statements.py`,
`proforma_origen_statements.py` (las arrastradas clonan su anterior, legítimo: F-016 R12), `proforma_models.py`,
`factura_*` (F-008 tiene su propio L de IVA), `tests/f009_dobles.py`, `tests/f007_dobles.py`, `tests/f016_dobles.py`.

## Funciones y constantes (application, `albaran_compra_statements.py`, sin E/S)

- `DCAPRO_COLUMNAS: tuple[str, ...]` — las 71 de M112, en orden físico. `_DCAPRO_TEXTO` (varchar/text: `dto, res, tex,
  cod2, refent, unimed, docoricod, pac, desesp, texcom, ico`); `med` → `None`; el resto → 0.
- `base_dcapro(indice: int) -> dict[str, Any]` — las 71 con su vacío, `ide`/`docide` `None` y `pos` = (indice+1)·64. Es
  `_base_de_linea` sin plantilla: el seguimiento (`_SEGUIMIENTO_A_CERO`) y el reseteo ya son su vacío.
- `ORIGEN_DCAPRO_VINCULADA`, `ORIGEN_DCAPRO_SIN_VINCULAR: dict[str, str]` — columna → `peticion` | `ctrpro` |
  `calculada` | `resuelta` | `fija`, derivadas de lo que escribe cada constructor (inventario de M112, ejecutable). Los
  tests de R10-R13 y `DECLARADAS` de la equivalencia los usan.
- `construir_dcapro_vinculada(*, indice, ctrpro, ivaide: int, …resto de hoy…, dto=None)` — `base_dcapro` + lo de hoy +
  `natide`, `cueide`, `anexo` del `ctrpro` (`or 0`) + `ivaide` (el pedido o el del `ctrpro`, lo decide el caso de uso).
- `construir_dcapro_sin_vincular(*, indice, ivaide: int, …resto de hoy…, dto=None)` — `base_dcapro` + lo de hoy.
- `L18_IVAS = "SELECT c.ide, c.cod, c.fecbaj, i.iva FROM dbo.con c JOIN dbo.iva i ON i.ide = c.ide WHERE c.tip = ? AND
  c.emp = ? AND c.cod IN {marcadores}"`; `leer_ivas(emp, codigos)` → `[23, emp, *codigos]`; `TIP_IVA = 23`. Entra en
  `todas_las_sentencias()` y en la validación del constructor de la clase (R21).
- `insertar_dcapro` sigue por `insertar_clonada` (columnas de la fila, validadas): la fila trae ya las 71 en orden, así
  que el texto es el de hoy con plantilla (R15) y las arrastradas de F-016 siguen igual.

## Flujo (cambios en `CreateAlbaranCompraUseCase` y `_Catalogo`; la proforma los hereda)

1. `_Catalogo.__init__`: con algún `iva`, L18 una vez con todos los códigos (`_agrupar` por `_clave`, columna 1).
2. `resolver_origen`/`_vinculada`/`_sin_vincular`: `iva` pedido sin fila o con `fecbaj` ≠ 0 → `_FalloDeLinea("iva_no_valido",
   …)`, acumulado como los demás (un fallo por línea y causa, contrato §3.3). Con fila, `linea.ivaide` y `linea.iva`
   (la tasa) quedan fijados y `linea.iva_pedido = True`.
3. `completar`: `_plantilla_de_linea` solo para sin vincular sin `iva_pedido` (L8b → L8, avisos de hoy) y para
   `del_contrato` (natide/cueide/caaide, F-007 R17); nunca para vinculadas (R12). L9 solo con los `ivaide` sin tasa
   (los de L18 ya la traen). Vinculada con `iva_pedido` y `ivaide` ≠ `ctrpro.ivaide` → `iva_distinto_del_contrato` en
   `_avisos_de_contrato` (R7), con los códigos de L18 y del `ctrpro` (L9 no da código: el mensaje cita el pedido y el
   `ivaide` del contrato).
4. `_construir`: pasa `ivaide=linea.ivaide` a los dos constructores; los importes, como hoy con `linea.iva` (R8).
5. `run`: `n_lineas_con_iva` en la traza si > 0 (R20).

## Contratos (los escribe T0 y el líder los envía ANTES de implementar; R24)

| Cambio (`contrato_albaranes.md` v8.6) | § | Qué hace sv9 (sus F-128, F-129) |
|---|---|---|
| `lineas[].iva` opcional: código del IVA (`con.cod`, `tip` 23) de la empresa de la obra, 1-24, texto; manda sobre el `ctrpro` y la plantilla; ausente = como hoy | §2.2, §2.3 | Mandarlo siempre: su regla impreso → pie → defecto (21 %/10 %) da una **tasa**; la traducción tasa → código es suya (D1) |
| Fallo de línea `iva_no_valido` (no existe en la empresa de la obra o de baja) | §3.3 | Propuesta: `error` (configuración) o `no_admitido` si el usuario puede elegir uno inválido |
| Aviso informativo `iva_distinto_del_contrato` (vinculada) | §3.2 | Informativo |
| `producto_sin_historico` solo en sin vincular sin `iva` (D6); con `iva`, tampoco `iva_de_otro_proveedor` | §3.2 | Revisar `ALTA_SIGRID_AVISOS_BLOQUEANTES` |
| Vinculadas: `natide`, `cueide`, `anexo` del `ctrpro`; `med` vacío; nada de otra `dcapro`. Sin vincular: base fija | §2.3, §4.2 | Nada |
| `IVA` deja de estar en «no recibe» de §4.3; la API no elige IVA (D1, D4) | §4.3 | — |

| Cambio (`contrato_proformas.md` v1.4) | § | Qué hace `proformas` |
|---|---|---|
| La petición sigue sin `iva` (400 sin código) | §2.2 | Nada |
| Vinculadas y sin vincular sobre base fija: `natide`/`cueide`/`anexo` del `ctrpro`, `med` vacío (antes, a veces, el de otra proforma); arrastradas igual | §3, §8 | Nada; el desglose de medición sigue siendo cosa de la UI |

## V · Verificación manual (R26; comandos literales en `verificacion_manual.md`)

- **V1** (lecturas `sql/read`): catálogo de IVA de la empresa 1 (M113) y las filas de `AC26/34206` y `AC26/34110`.
- **V2** (previa `commit:false`): sin vincular `MA9999` del proveedor `entide` 1550182 (el de `AC26/34206`) con
  `"iva": "I21"` → `ivaide` 777740, `ivacuo` al 21 %, sin `iva_de_otro_proveedor`; y la misma sin `iva` → `i0` (D4 =
  (a), el comportamiento de hoy). Con `"iva": "I99"` → `iva_no_valido`.
- **V3** (previa): vinculada del contrato `ctride` 2850656 (el de `AC26/34110`) → `med` `NULL`, `canmed` 0, `natide`,
  `cueide`, `anexo` del `ctrpro`; con `"iva": "I10"` → aviso `iva_distinto_del_contrato`.
- **V4** (previa): proforma de mes de un contrato con proformas con `med` (obra 0678) → vinculadas sin `med`.
- **V5**: solo con autorización expresa para esa escritura, un `commit:true` revisado en la UI, `idempotente` y anulado
  desde la UI (nunca `DELETE`).

## Riesgos

- **Columna nueva de Sigrid en `dcapro`.** Con base fija no se escribe (toma su defecto), como `dca` desde F-015; antes
  se copiaba de la plantilla. Si fuera `NOT NULL` sin defecto, el `INSERT` fallaría con todo en `ROLLBACK`.
- **`cueide` del `ctrpro` en vez de la plantilla**: en las 307 vinculadas de la API coinciden (M111); en la UI, 99,93 %.
  Una cuenta del `ctrpro` vacía da 0, como en la UI.
- **IVA elegido mal por la app** (p. ej. `I21RCC` o `IE21` en vez de `I21`): la API lo registra; es negocio de albaranes
  (D1, D2). El aviso `iva_distinto_del_contrato` solo cubre las vinculadas.
- **Sin `iva`, el defecto 1 sigue** (D4 = (a)) para quien no lo mande: proformas (su plantilla es la proforma anterior,
  correcta) y sv9 hasta que despliegue su F-128.
- **`PREV_` en el respaldo de cabecera** (M108): F-015 excluye `PROF%` pero no `PREV_`; sin contrato, pago, banco,
  `cueide`, `eioide`, dirección e `ivadif` pueden salir de una previsión. **No medido**; fuera de alcance, candidato a
  feature propia.
- **Tests existentes que cambian** (lista cerrada en `impl_F-025.md`, cada uno justificado): los de la tabla de
  modificaciones. Un test de mutación (`test_f009_r16_los_avisos_del_contrato_van_delante_de_los_de_la_plantilla`) pierde
  su caso (vinculada sin plantilla): se sustituye por uno que mate el mismo mutante o se demuestra equivalente.

## Fuera de alcance

Corregir lo ya grabado (D8); el clásico y `albaran-directo` (D10); `iva` en `sigrid/proforma` y `sigrid/factura` (F-008
ya lo tiene); recargo de equivalencia (`reqcuo`, 0 en todas las líneas medidas); IVA de cabecera (`dca.ivaide`, 0 en la
UI y en la API); la `PREV_` como respaldo de cabecera (Riesgos); IVA sustituido (`nueivaide`, M113: se admite como en la
UI); las arrastradas de F-016; avisar al usuario de que un IVA no cuadra con el del albarán impreso (eso es de sv9).
