<!-- progress/verificacion_F-025.md -->
# F-025 · Verificación tras el despliegue (T17)

Desplegada por el humano el 2026-11-28 a las 18:35 (`func publish` desde `dev`, `69776e9`). Lo de abajo lo lanzó el líder ese
mismo día contra la API desplegada, siguiendo `specs/F-025-albaran-iva-por-linea/verificacion_manual.md`: **solo lecturas por
`sql/read` y previas con `commit: false`**; nada escrito. Las SQL son las literales del guion.

## V0 · Tras desplegar

Previa de `sigrid/albaran` sin `iva`: las líneas de la respuesta no traen ninguna clave nueva (las 23 de siempre, sin `iva`) y
cada `filas.dcapro[]` lleva **71 columnas**. Bien.

## V1 · Lecturas

- **V1a:** el catálogo de IVA de la empresa 1 tiene 58 filas. `I21` = `ide` 777740, tasa 0,21, vigente; `I10` = 777742, 0,10;
  `i0` = 496338, 0; no existe `I99`. Como en M113.
- **V1b:** `AC26/34206` tiene 5 líneas, todas `MA9999`, con el `ivaide` de `i0` y cuota 0; proveedor `entide` 1550182, obra 0692.
- **V1c:** `AC26/34110` tiene 5 líneas vinculadas al contrato `CTSU26/0424` (`ctr.ide` 2850656, obra 0678). Las cinco llevan
  `anexo` 1, `med` de 51 bytes y `canmed` 0,75, cuando su `ctrpro` tiene `anexo` 0: es el dato heredado que F-025 deja de copiar.

## V2 · Previas sin vincular (proveedor y primera línea de `AC26/34206`)

| Previa | Resultado | Esperado |
|---|---|---|
| s1, `iva: "I21"` | `previsto`; `ivaide` 777740; `tot` 259,20, `ivacuo` 54,43; `dca` 259,20 + 54,43 = 313,63; `med` vacío, `canmed`, `envide` y `vmg` a 0; sin avisos de línea | igual |
| s2, sin `iva` | `previsto`; `ivaide` 496338 (`i0`), cuota 0; `dca` 259,20 | como hoy (D4) |
| s3, `iva: "I99"` | 400 `lineas_no_validas`, línea 0 con `iva_no_valido` («El IVA 'I99' no existe o esta de baja en la empresa de la obra.») | igual |

## V3 · Previas vinculadas (`ctrpro` 270630 de `CTSU26/0424`)

| Previa | Resultado | Esperado |
|---|---|---|
| v1, sin `iva` | `previsto`; `med` vacío, `canmed` 0; `natide` 88, `cueide` 524875 y `anexo` 0, los del `ctrpro`; `ivaide` 777740, el del `ctrpro`; cuota 8,20 sobre 39,06; sin `producto_sin_historico` | igual |
| v2, `iva: "I10"` | `previsto`; `ivaide` 777742; cuota 3,91; aviso `iva_distinto_del_contrato` | igual |

En las dos salen además `sin_partida_en_linea_con_partida` y `supera_pendiente`, ajenos a F-025 (el guion los prevé).

## V4 · Previa de proforma de mes con `med` (obra 0678)

Proforma de origen: la última del escritorio con vinculadas con `med`, del contrato `CTSB25/0620` (`fec` 20261127), 9 líneas.
Resultado: `previsto`; 9 filas de `dcapro`, las 9 vinculadas, **ninguna con `med` ni con `canmed`**, y `natide`/`cueide`/`anexo`
iguales a los de su `ctrpro` en las 9; 71 columnas. Avisos: `cod_provisional`, `retencion_del_contrato`, `contrato_a_origen`,
`otra_del_mes` y, de línea, `supera_pendiente`; ninguno de F-025 ni `producto_sin_historico`.

## V5 · Grabación de prueba (2026-11-29, autorizada expresamente por el humano)

Obra de pruebas **0404**, proveedor del contrato de pruebas `CTSU16/0206` (ficha `2643`), usuario `prueba`, referencia
`ALB-prueba-F025-6`. Una línea sin vincular: producto `MA9999`, cantidad 1, precio 1,00, `iva: "I21"`. Primero la previa
(`previsto`, `AC26/34402` provisional, 71 columnas, avisos `cod_provisional` y `cabecera_sin_dato`) y después el mismo cuerpo
con `commit: true`.

| Paso | Resultado | Esperado |
|---|---|---|
| Grabación | `creado`, `AC26/34402`, `con_ide` 2882724 | igual |
| `dcapro` releída | `ivaide` 777740 (`I21`), `tot` 1,00, `ivacuo` 0,21; `natide` 274, `cueide` 524871, `anexo` 0; `med` vacío, `canmed`, `envide` y `vmg` a 0 | igual que la previa |
| `dca` releída | `totbas` 1,00, `totiva` 0,21, `totdoc` 1,21, `tot` 1,21 | igual |
| Repetición del mismo cuerpo | `idempotente`, mismo `con_ide`, una sola `dca` con esa referencia | igual |

Releído el 2026-11-30: sigue en estado 1 con los mismos totales.

## Pendiente

**Del humano, en el escritorio de Sigrid:** abrir `AC26/34402` (IVA de la línea al 21 %, totales 1,00 + 0,21 = 1,21), abrir la línea
y cerrarla **sin cambiar nada**, y **anularlo** (nunca `DELETE`). Después el líder relee que no queda nada (0, 0 y 0) y avisa a
albaranes y a proformas (T18).
