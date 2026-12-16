<!-- progress/review_F-025_principal.md -->
# F-025 · Pasada principal: el detalle (anexo de `review_F-025.md`)

Revisión completa (pasada 1) del diff `dev...HEAD` (merge-base `73d7529`, `dev` no se ha movido) hasta `18c8a4e`,
leyendo el código y no el informe. Nada editado en el árbol: las copias van al scratchpad (`git archive`).

## 1. Compatibilidad (R17, D4): la foto es de antes, no de sí misma

- **Reproducida por mí**: `git archive 0790c2c` (código de `dev`, sin nada de F-025: `DCAPRO_COLUMNAS` no existe) en
  el scratchpad, con `tests/f025_compat_casos.py` de HEAD, y `foto(c)` de las 32 claves serializada como `escribir()`:
  **idéntica byte a byte** a `tests/fixtures/f025_instantanea_hoy.json`. La foto sale del código de antes.
- `test_f025_compatibilidad.py` compara HEAD con esa foto caso a caso: respuesta igual salvo `filas.dcapro` y
  `producto_sin_historico` de las vinculadas (también en `warnings` y en los `codigos` de la traza); `filas` igual
  salvo `dcapro`; en cada `dcapro` y en su `INSERT`, una columna distinta solo si está en `fija` de `ORIGEN_DCAPRO_*`
  (más `natide`/`cueide`/`anexo` en vinculadas) **y** su valor nuevo es el vacío de M112, definido en el test y no
  tomado de `base_dcapro`; arrastradas idénticas; lecturas = las de hoy menos L8 de productos de vinculadas, sin
  ninguna nueva (L8b de una vinculada o L18 sin `iva` lo romperían); el resto de la transacción, idéntico con
  parámetros. El control `test_f025_r17_lo_declarado_es_lo_que_cambia` exige que cambien `med`, `natide`, `cueide`,
  `envide` y `vmg` y que se quiten ≥ 2 avisos: la prueba no es vacía.
- Lista de columnas que cambian: es exactamente la declarada (39 `fija` de la vinculada + las 3 del `ctrpro`; 49 `fija`
  de la sin vincular). Comprobé `ORIGEN_DCAPRO_*` con `Counter`: vinculada 39 fija, 12 ctrpro, 9 calculada, 6
  resuelta, 5 peticion; sin vincular 49 fija, 9 resuelta, 8 calculada, 5 peticion, ninguna `ctrpro`. Las 12 de R13
  son exactamente las 71 menos lo que la sin vincular ya escribía o reseteaba (recuento hecho a mano: 59 + 12).

## 2. Base fija de 71 columnas (D5, R10, R11, R13, R15)

- `DCAPRO_COLUMNAS` = la lista de M112 (comparado por programa: 71, mismo orden) y el mismo conjunto que
  `azure-apps/sigrid_tablas.md` (diccionario de Sigrid, `dcapro`). `_DCAPRO_TEXTO` = las 11 de texto del diccionario
  (`dto, res, tex, cod2, refent, unimed, docoricod, pac, desesp, texcom, ico`); `med` (binario) → `None`, ya escrito
  así en producción por las 958 sin vincular de F-009 (`_RESETEO_SIN_VINCULAR`).
- Los dos constructores parten de `base_dcapro(indice)` y solo hacen `update` de claves que ya están en la base: el
  orden de la fila es siempre el de `DCAPRO_COLUMNAS`, así que `insertar_clonada` da el texto de hoy con plantilla.
  Ninguno recibe ya una fila leída (firma `keyword-only`, sin `plantilla`).
- Vinculada: `natide`, `cueide`, `anexo` del `ctrpro` (`or 0`); el `ctrpro` llega de `read_rows_by` = `SELECT *` de
  `ctrpro` (las tres columnas existen en el diccionario). `med` `None`, `canmed` 0. La vinculada ya no lee L8
  (`completar` filtra `del_contrato or not (vinculada or iva_pedido)`).
- Arrastradas de F-016: `filas_arrastradas` y `superponer_cadena` sin tocar (`git diff` vacío en
  `proforma_origen_statements.py`); `test_f025_r16_a_origen_*` y la compatibilidad las comparan con la foto.

## 3. IVA (D1, D2, D3, R2-R9)

- Modelo: `iva: str | None`, `strict`, 1-24 tras recortar (`"   "` → `""` → 400). Sin lista blanca ni App Setting.
- L18: `con` `tip` 23 de `cabecera.obra.emp` + `JOIN dbo.iva`, una vez (`_agrupar`, `IN` validado por
  `_con_lista` → `DatabaseReferenceGuard`), por `_caso._leer` (credenciales de lectura) en `_Catalogo.__init__`, antes
  de cualquier transacción. Sin `iva`, no se lee.
- `resolver_iva` en `_resolver_lineas`, entre partida y `precio_negativo`: inexistente (o sin fila en `dbo.iva`) o
  `fecbaj` ≠ 0 → `iva_no_valido`, acumulado con los demás fallos de esa línea y de las otras. Con fila, `(ivaide,
  tasa)` fijados en la `_Linea` e `iva_pedido`.
- La API no elige nada: el `ivaide` escrito es el del código pedido; sin `iva`, el del `ctrpro` o el de L8b/L8 como
  hoy (D4). L9 solo para las líneas sin `iva` (`sin_tasa`). Cuota, totales y retención salen de `linea.iva` en
  `_construir` (`importe_linea`/`importe_con_dto`): R8 lo prueba contra «hoy» con la tasa al 10 %, previa y commit.
- `iva_distinto_del_contrato`: solo vinculada con `iva_pedido` e `ivaide` ≠ `ctrpro.ivaide`, al final de los avisos
  de contrato; informativo (no corta nada). Mensaje con el código pedido y el `ivaide` del `ctrpro`.

## 4. `producto_sin_historico` (D6), rama a rama

Solo se emite en `_plantilla_de_linea` (único sitio, `grep`), que solo se llama para `del_contrato or not (vinculada
or iva_pedido)`:

| Línea | ¿Plantilla? | `producto_sin_historico` | Test |
|---|---|---|---|
| vinculada sin `iva` | no | nunca | `test_f025_r12_vinculada_sin_historico_sin_aviso`, compat `vinculada_sin_plantilla` |
| vinculada con `iva` | no | nunca | `test_f025_r12_vinculada_no_lee_l8` |
| sin vincular con `iva` | no | nunca (tampoco `iva_de_otro_proveedor`) | `test_f025_r5_…` ×3 (incl. `XA9999` sin historia) |
| sin vincular sin `iva` | L8b → L8 | sí, si no hay ninguna | `test_f025_r9_sin_vincular_sin_iva_como_hoy[sin_historico]` |
| `del_contrato` (solo proforma, sin `iva`) | L8b → L8 | sí (F-007 R17, como hoy) | `test_f025_r14_del_contrato_sin_plantilla_…` |

El perfil del albarán no tiene `productos_del_contrato`, así que en `sigrid/albaran` la última fila es imposible.

## 5. Tests existentes modificados

Los 9 ficheros tocados (`test_f007_perfil`, `test_f009_{equivalencia, models, mutacion, statements, use_case}`,
`test_f015_statements`, `test_f016_models`, `test_f018_use_case`) están todos en la lista cerrada de
`impl_F-025.md`, con su porqué. Leí cada hunk: cambian llamadas a los constructores, el vacío esperado donde R10
cambia la regla (`unimed` `"kg"` → `""`), la lectura L8 de las vinculadas (`[[55]]` → `[]`), los recuentos 48 → 49
(L18) y la huella de F-018 (L18 fuera, como L15D). La equivalencia con el clásico sigue fijando qué columnas difieren
(ahora además `natide`, `cueide`, `med`, con sus valores) y que `pre`, `tar`, `dto`, `tot`, `ivacuo`, `paride`,
`caaide`, `almide` y `cenide` coinciden. El test de mutación sustituido (design §Riesgos) es coherente: sin avisos
previos en una vinculada, `avisos[:0]` → `[:1]` era equivalente; `extend` lo quita y el test nuevo fija el orden de
los avisos de contrato en dos líneas y que no se lee L8. `git diff dev...HEAD` vacío en `tests/f007_dobles.py`,
`f009_dobles.py`, `f016_dobles.py`, `test_f008_naturaleza_albaran.py` y `tests/fixtures/` (salvo la foto nueva).

## 6. Fase RED reproducida (muestra)

Sobre la copia de `0790c2c`: `pytest tests/test_f025_models.py tests/test_f025_statements.py` → **54 failed, 1
passed** (25 + 29 fallos de T2 y T4; pasa R16, la proforma ya rechazaba `iva`), igual que las trazas pegadas.

## 7. Lo que no se toca (D10, R21, R23)

`git diff dev...HEAD` vacío en `infrastructure/`, `config/`, `create_purchase_albaran_use_case.py`,
`create_direct_albaran_use_case.py`, `albaran_domain_models.py`, `albaran_directo_models.py`,
`create_proforma_use_case.py`, `proforma_statements.py`, `proforma_origen_statements.py`, `proforma_models.py` y
`factura_statements.py`. El dorado del clásico y de `albaran-directo` (`test_f009_caracterizacion.py`, F-009 R2-R4,
que R23 cita) pasa sin regenerar. Sentencias: `todas_las_sentencias()` gana solo L18 (SELECT); en la transacción, el
mismo SQL con y sin `iva` (`test_f025_r22_control_negativo_…`).

## 8. Barrido de datos sensibles

Sobre las líneas AÑADIDAS de `git diff dev...HEAD` (sin la foto) y de `azure-apps` `00c171b`, patrones: correo
(`x@y.zz`), IPv4, GUID, `password`, `pwd=`, `AccountKey`, `azurewebsites.net`, CIF (`[A-W]\d{7}[0-9A-J]`); en la foto,
correo, `password`, `AccountKey`, `azurewebsites`. **Sin resultados** salvo falsos positivos (decoradores `@pytest`).
Los ides de Sigrid (documentos, contrato, proveedor) de `explore`/`verificacion_manual` no son secretos y no hay CIF.

## 9. Automejora (propuesta para el humano, no aplicada)

- **C4 de `CHECKPOINTS.md`** dice que la coherencia de los dobles con el original es una «comprobación automática»
  del arnés, pero el 1.10.1 instalado aquí no la trae (ni en `harness/` ni en `tests/`). Propuesta: «si el arnés la
  trae; si no, cruce a mano con su resultado escrito en el informe», o portarla desde `arnes-base` si ya existe.
- **`test_f059_r7_…[TIMEOUT]`** (y su hermano `…_r9_…`): con la máquina cargada, el nieto no escribe su pid dentro
  del timeout de 2 s y el test cae; con `-x`, corta la suite entera de `init.sh` y deja ~1.030 tests sin correr (medido: 1002 passed, 29 skipped, 3 failed). Es
  candidato a feature del arnés (más margen o esperar al pid antes del timeout), en `arnes-base`.
