# F-025 · Mediciones de la spec (M108-M115)

Spec-author, 2026-11-26. Todas por `sql/read` de la API desplegada (base `ruesma`), **solo lecturas**, ninguna previa de
dominio ni escritura. Una lectura se cortó por tiempo (la reconstrucción de plantillas con `OUTER APPLY` sobre todas las
líneas de la API, > 200 s en el cliente) y **no se relanzó**: se partió en lecturas por proveedor (M109) y por línea
(M110). Solo ides y códigos; sin nombres ni CIF. Universo «API» = `con.tip` 14 con `dca.synckey` `ALB-%` (sv9, modo
extendido): **403 albaranes** de la empresa 1, fechas 2026-10-01 a 2026-11-25; 399 tienen líneas con `refent` (las
escritas por la API; 85 líneas sin `refent`, `pos` fuera de los múltiplos de 64, se añadieron después en la UI y se
excluyen). Además, 3 proformas `PRF-` (`sigrid/proforma`).

## M108 · Los dos casos reales (diagnóstico comprobado)

| Albarán | Origen | Líneas | Qué tienen |
|---|---|---|---|
| `AC26/33008` (ide 2874336) | manual, `entref` `PREV_1026_0713`, serie AC, `cla` 0, sin `synckey` | 1 `MA9999` | `ivaide` 496338 = `i0` (0 %); `totiva` 0 |
| `AC26/34206` (ide 2881607) | API, sin contrato, mismo proveedor (`entide` 1550182) | 5 `MA9999` | las 5 con `i0` (0 %), `totiva` 0 sobre `totbas` 730,66 |
| `AC26/34110` (ide 2880684) | API, contrato `ctride` 2850656 | 5 vinculadas `SM370001` + 1 `MA9999` | las 5 vinculadas con `canmed` 0,75 y `med` de 51 bytes; la `MA9999`, sin `med` |

- Una `PREV_` del cierre de mes **no es una proforma**: es un `AC<aa>/` de clase 0 con `entref` `PREV_<MMAA>_<obra>`.
  El filtro de F-015 para el respaldo de cabecera (`entref NOT LIKE 'PROF%'`) **no la excluye** (fuera de alcance,
  design §Riesgos).
- La plantilla L8 de las vinculadas de `AC26/34110` fue la línea de `PROF26/01461` (`PROF_1126_0678_H`, otro
  proveedor) con `canmed` 0,75 y `med` de 51 bytes (M110). Diagnóstico de albaranes: **confirmado** en los dos casos.

## M109 · Alcance del IVA heredado (sin vincular)

Plantilla L8b reconstruida para las **958 sin vincular** de la API: última `dcapro` del mismo proveedor y producto con
`ide` menor y de otro documento (46 proveedores, una lectura cada uno; 70.619 líneas de historia).

| Origen de la plantilla | IVA plantilla → línea hoy | Líneas |
|---|---|---|
| otra línea de la API | `I21`→`I21` 645, `I10`→`I10` 37 | 682 |
| manual | `I21`→`I21` 258, `I10`→`I10` 6, `I21`→`I10` 2 (cambiada después en la UI) | 266 |
| **`PREV_`** | **`i0`→`i0` 5** (`AC26/34206`, plantilla `AC26/33008`) | 5 |
| **`PREV_`** | **`ISP21`→`I21` 2** (`AC26/33910`, plantilla `AC26/32831` `PREV_1026_0678`; hoy en `I21`, la reconstrucción indica que entraron con `ISP21` y se corrigieron a mano) | 2 |
| sin L8b (fue a L8, aviso `iva_de_otro_proveedor`) | — | 3 |
| proforma `PROF` | — | 0 |

**Daño grabado hoy: 1 albarán, 5 líneas al 0 % (`AC26/34206`, 2026-11-20).** Uno más (`AC26/33910`, 2 líneas) lo
tuvo y ya está corregido. Ningún caso por cadena (una línea de la API cuya plantilla heredó de una `PREV_`) queda al
0 %. IVA de las sin vincular de la API: `I21` 907, `I10` 46, `i0` 5. Las 307 vinculadas: `I21` 273, `I10` 34, todas
con el `ivaide` de su `ctrpro`.

## M110 · `med` y `canmed` heredados (vinculadas)

`ctrpro.med` y `ctrpro.canmed` están vacíos en **todas** las líneas de contrato medidas (0 de 28.373). Vinculadas de la
API con `med`: **12 líneas en 7 albaranes**, fechas 2026-10-24 a 2026-11-09:

| Albarán | Líneas | `canmed` | Plantilla L8 (reconstruida, otra empresa no) |
|---|---|---|---|
| `AC26/30670` (prueba de F-015, `current.md`) | 1 | 5 | `PROF26/01341` (`PROF_1026_0678_V`), otro proveedor |
| `AC26/31280` | 1 | 1 | `PROF26/01385` (`PROF_1026_0678_V`), otro proveedor |
| `AC26/31285`, `AC26/31286` | 1 + 1 | 1 | `AC26/31280` y `AC26/31285` (cadena de la API) |
| `AC26/33762` | 1 | **23.922,68** | `PROF26/01435` (`PROF_1126_0713`), otro proveedor |
| `AC26/34110` | 5 | 0,75 | `PROF26/01461` (`PROF_1126_0678_H`), otro proveedor |
| `AC26/34111` | 2 | 0,75 | `AC26/34110` (cadena) |

En 11 de las 12 la `med`/`canmed` es la de la plantilla reconstruida; en `AC26/30670` la plantilla tiene `canmed` 15 y la
línea 5 (la plantilla se editó después o la reconstrucción no es exacta). Las proformas del escritorio llevan `med` en
**6.807 de 16.880** vinculadas de `PROF26/` (desglose del jefe de obra): de ahí sale casi todo lo heredado.

## M111 · Lo que copia la UI en una vinculada (y lo que la API toma de la plantilla)

Vinculadas de `AC26/` de la empresa 1 hechas a mano (sin `synckey`, sin `PREV_`; 28.373) frente a su `ctrpro`, y las
307 de la API:

| Columna | UI = `ctrpro` | API = `ctrpro` | Origen en la API hoy |
|---|---|---|---|
| `natide` | **28.373 (100 %)** | 269 (38 distintas, **15 albaranes**) | plantilla L8 (en las 38, = la de la plantilla) |
| `anexo` | **28.373 (100 %)**, 2.593 ≠ 0 | 266 (41 distintas, **24 albaranes**: 27 con 1 heredado y `ctrpro` 0; 14 con 0 y `ctrpro` 1-7) | plantilla L8 |
| `cueide` | 28.352 (99,93 %) | 307 | plantilla L8 (coincide hoy) |
| `caaide` | 28.370 | 307 | `ctrpro` |
| `ivaide` | 27.512 (97,0 %; 861 cambiadas en la UI) | 307 | `ctrpro` |
| `med`, `canmed` | 28.354 vacías (19 con `med`) | 295 (12 heredadas, M110) | plantilla L8 |

Proformas del escritorio (`PROF26/`, 16.880 vinculadas): `natide` 99,96 %, `anexo` 100 %, `cueide` 100 % iguales al
`ctrpro`. **Vinculadas de la API con al menos una columna heredada distinta de lo que haría la UI: 80 líneas en 40 de
los 154 albaranes con vinculadas** (2026-10-14 a 2026-11-23); sin `AC26/30670`, el albarán de prueba de F-015 (1 línea,
`med` y `natide`), **79 líneas en 39 albaranes reales**.

## M112 · Inventario de columnas de `dcapro` que llegan de la plantilla sin sobrescribir

`dcapro` tiene **71 columnas** (orden físico de `INFORMATION_SCHEMA.COLUMNS`, 2026-11-26): `ide, docide, proide, pos,
pre, can, tar, dto, tot, fec, pla, res, tex, cueide, envide, almide, ivaide, ivacuo, reqcuo, prepma, lintip, cenide,
caaide, anades, serdes, tardiv, totdiv, cod2, refent, garfec, gardes, unimed, docoritip, docoricod, docoriide,
linoriide, canser, canfac, cancan, canorilin, canoriant, canoriori, imporiant, imporiori, taride, cuoman, dncide,
dncproide, obride, paride, natide, parcandes, med, canmed, pac, item, desesp, nueusa, edilin, texcom, anexo, fecimp,
canped, imporiantdiv, imporioridiv, cansub, ico, ivaope, vmg, mesrevpre, ejerevpre` (`med` es `image`; `tex`,
`desesp`, `texcom`, `text`).

| Grupo (código de hoy, `albaran_compra_statements.py`) | Vinculada (L8) | Sin vincular (L8b/L8) |
|---|---|---|
| Las pone la API | 30 | 28 |
| `_SEGUIMIENTO_A_CERO` (9) | a 0 | a 0 |
| `_RESETEO_SIN_VINCULAR` sin `tex`, `cod2`, `dncide`, `dncproide` (18: `med, canmed, parcandes, anades, serdes, fecimp, item, anexo, taride, fec, pla, edilin, garfec, mesrevpre, ejerevpre, texcom, desesp, pac`) | **heredadas** | a vacío |
| `natide`, `cueide` | **heredadas** | de la naturaleza |
| Nunca tocadas (12: `envide, reqcuo, lintip, tardiv, totdiv, gardes, cuoman, nueusa, cansub, ico, ivaope, vmg`) | **heredadas** | **heredadas** |
| `ivaide` | del `ctrpro` | **de la plantilla** (el defecto 1) |
| Total heredado sin sobrescribir | **32** | **12** (+ `ivaide`) |

Valores medidos en las líneas de la API: de las 32 de las vinculadas, solo `med`, `canmed`, `anexo` y `natide` llegan
con algo distinto de lo que haría la UI (M110, M111); las otras 28 están a 0/vacío en las 307. Las 12 de las sin
vincular, a 0/vacío en las 958. En las líneas a mano de `AC26/`: las 12 a 0/vacío en todas salvo `cuoman` (12
vinculadas y 57 no vinculadas de 117.140). **Cabecera**: no hay plantilla desde F-015 (lista blanca, `DCA_COLUMNAS`);
`dca.ivaide` es fija a 0 y la UI también la deja a 0 (33.590 de 33.590 en `AC26/`).

## M113 · Tipos de IVA por empresa (`con.tip` 23 + `dbo.iva`)

- **1.562 códigos en 35 empresas**; cada `ide` es de una sola empresa. Por `(emp, cod)` son únicos también sin distinguir
  mayúsculas (0 colisiones; hay códigos en minúscula: `i0`, `i4`, `ic0`).
- **Empresa 1: 58 códigos, 51 vigentes** (7 de baja desde 2008: `CER, GEN, GER, RED, RER, SUP, SUR`). Tasas vigentes
  compartidas por más de un código: **10 de 13**. Las que importan a albaranes:

| Tasa (`iva.iva`) | Códigos vigentes en la empresa 1 |
|---|---|
| 0,21 | `I21`, `I21NDED`, `I21RCC` |
| 0,10 | `I10`, `I10NDED`, `IT10` |
| 0,04 | `i4`, `I4NDED`, `ia4` |
| 0,00 | **25**: `i0`, `ISP21`, `ISP10`, `ISP0`, `IE21`, `II21`, `D2006-112`, … (inversión del sujeto pasivo e intracomunitarias llevan `iva` 0 e `ivaintra` > 0) |

- En **todas** las empresas hay entre 3 y 10 tasas compartidas. `I21`, `I10` e `I21NDED` existen en 34 de 35 empresas
  con la misma tasa; `I21RCC` vale 0,21 en unas empresas y 0 en otras.
- 16 códigos vigentes de la empresa 1 tienen sucesor (`nueivaide`: `i16`→`I18`→`I21`, `I8`→`I10`…); no están de baja.

## M114 · Cómo guarda Sigrid el IVA de una línea y cuáles se usan

- `dcapro.ivaide` = `con.ide` del IVA (`tip` 23) **de la empresa del documento**: 133.967 de 133.967 líneas de `AC26/`
  de la empresa 1 con IVA (171 de `PREV_` sin IVA). `ivacuo` = round(`tot`·`iva.iva`, 2) en 133.940 (99,98 %), la regla
  de F-009 (R17, M11).
- IVA de las líneas de 2026 (empresa 1) por origen. **Todos vigentes**:

| Origen | Líneas por IVA |
|---|---|
| a mano | `I21` 78.002, `ISP21` 33.384, `I10` 5.430, `i0` 164, `I21RCC` 154, `i16` 4, `ISP0` 2, `IE21` 1 |
| `PREV_` | `i0` 7.340, `ISP21` 5.619, `I21` 2.515, sin IVA 171, `I10` 43, `I21RCC` 2 |
| `PROF` | `ISP21` 23.819, `I21` 1.961, `ISP10` 65, `I21RCC` 28, `I10` 24 |
| API | `I21` 1.245, `I10` 100, `i0` 5 |

## M115 · Clientes del endpoint y compatibilidad

- **albaranes sv9** (`albaranes/services/albaranes-alta-sigrid`, `domain/models/alta_models.py`, `dev` `c4c9f31`): único
  cliente del modo extendido. Manda por línea `referencia_linea`, `ctrpro_ide` o `producto`, `descripcion`, `unidad`,
  `cantidad`, `precio`, `dto` y `partida` (nunca `paride`), y omite lo nulo. Guarda la petición (`peticion_json`) y
  **reenvía la misma** para retomar un `incierto`: el campo nuevo tiene que ser opcional.
- **proformas** (`sigrid/proforma`, F-007/F-016): construye sus `LineaAlbaranIn` dentro de la API
  (`proforma_statements.py:703`) y comparte el núcleo (`super()._construir`): hereda cualquier cambio de filas.
  3 proformas `PRF-` grabadas (6 vinculadas, sin `med`).
- **Clásico y `albaran-directo`**: sin consumidores (`azure-apps/sigrid_api.md` §10), obsoletos e intocables (F-009 R4,
  F-015 R11). Clonan la última `dcapro` del producto entera; `albaran-directo` ya admite `ivaide` por línea pero calcula
  la cuota con la tasa de la **plantilla** (`create_direct_albaran_use_case.py:136-139`): defecto latente, sin uso.
