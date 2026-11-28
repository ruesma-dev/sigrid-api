<!-- progress/impl_F-025.md -->
# F-025 · Informe del implementer

Spec v1 aprobada por el humano el 2026-11-26 (D1-D10, todas (a)). Worktree `sigrid-api-F-025`, rama
`feature/F-025-albaran-iva-por-linea`. Rigor `critico`. **Hechas T0-T16 y T19** (T16: APPROVED, `eecb5bd`; T12:
campaña del 2026-11-28, `progress/mutacion_F-025.md`); faltan el reviewer de evidencias y T17-T18 (MANUAL).

## T0 · Contratos (sin código)

- `specs/F-009-alta-albaran-compra/contrato_albaranes.md` → **v8.6**: línea de cambios (qué tiene que hacer albaranes,
  seis puntos, y qué no cambia), fila de «Fuentes cruzadas», §2.2 (fila `iva` nueva y destino de `ctrpro_ide`), §2.3
  (vinculada y sin vincular sobre base fija; caso nuevo «Línea con `iva`»), §3.2 (`producto_sin_historico` (D6),
  `iva_de_otro_proveedor` y el aviso nuevo `iva_distinto_del_contrato`), §3.3 (`iva_no_valido`), §4.2 (párrafo v8.6) y
  §4.3 («No elige IVA», «No hereda columnas de otra `dcapro`», «No recibe» corregido).
- `specs/F-007-registrar-proforma/contrato_proformas.md` → **v1.4**: resumen en la cabecera (tres puntos), §2.2 (nota:
  sin `iva`, el IVA sale como en la v1.3), §3 (viñeta v1.4: base fija, línea de contrato con `natide`/`cueide`/`anexo`
  del `ctrpro`, arrastradas igual) y §8 (párrafo v1.4).
- **Fuera de la lista de T0, por coherencia:** en el de albaranes, §3.4 (los 400 sin código de `iva`, junto a los de
  `dto`, igual que en la v8.4) y §4.1 paso 3 (la lectura del catálogo de IVA y `iva_no_valido` en el orden de
  validación). Son el mismo contenido de §2.2 y §3.3, nada nuevo; sin ellos §3.4 y §4.1 quedarían incompletos. §5 (H11,
  H15) **no** se reescribe: la línea de cambios dice que §2.3 los supera.
- Las columnas de albaranes («Origen en albaranes», «F-053») de las filas nuevas van como **propuesta** de sigrid-api,
  marcadas «a rellenar por albaranes» o «propuesta», según la regla «Quién edita qué» del contrato.
- Verificado: tablas Markdown con el mismo número de columnas en cada fila (script de recuento de `|`, sin salida de
  error) y `git show --stat` del commit sin código de producción ni tests.

- **Textos de aviso** a `albaranes` y `proformas`: en este fichero en `8cfb8ad` (`git show 8cfb8ad:progress/impl_F-025.md`).
  **Acuses (líder, `bc1769f`)**: albaranes acepta la v8.6 sin cambios; proformas, sin dependencias.

## T1 · Línea base de R17

`python -m pytest tests/test_f007_*.py tests/test_f008_naturaleza_albaran.py tests/test_f009_*.py tests/test_f015_*.py
tests/test_f016_*.py tests/test_f018_*.py -q` → **1753 passed** (35,4 s), sobre `bc1769f`. Red de R17 (31 ficheros):
`test_f007_{filas, models, perfil, route, settings, statements_contrato, statements_lineas, transaccion, use_case}`,
`test_f008_naturaleza_albaran`, `test_f009_{caracterizacion, equivalencia, models, mutacion, route, settings,
statements, use_case}`, `test_f015_{statements, use_case}`, `test_f016_{models, route, settings, statements,
transaccion, use_case}`, `test_f018_{compatibilidad, models, proforma, statements, use_case}`.

**Instantánea de hoy para R17 (T11)**: `tests/f025_compat_casos.py` (casos de F-009, F-015, F-018, F-007 y F-016,
importados de sus tests, más cinco con los mismos dobles: dto, vinculada sin plantilla, sin vincular de otro proveedor
y sin ninguna) y `tests/fixtures/f025_instantanea_hoy.json`, **generada con el código de `bc1769f`, antes de tocar
nada** (32 fotos: respuesta, lecturas, transacción y trazas). Regenerarla dos veces da el mismo fichero (`cmp`).

## T5 · base fija y L18 (`albaran_compra_statements.py`)

`DCAPRO_COLUMNAS` (las 71 de M112), `_DCAPRO_TEXTO`, `base_dcapro`, `ORIGEN_DCAPRO_VINCULADA`/`_SIN_VINCULAR`
(`_origenes_dcapro`: lo no dicho es `fija`), `TIP_IVA`, `L18_IVAS` y `leer_ivas`. Los constructores, sin `plantilla` y
con `ivaide`; la vinculada añade `natide`, `cueide` y `anexo` del `ctrpro` (`or 0`) y `unimed` cae a `''`. Fuera
`_RESETEO_SIN_VINCULAR`, `_DCAPRO_SIN_PLANTILLA` y `_base_de_linea`. `_SEGUIMIENTO_A_CERO` se queda: lo usa
`proforma_origen_statements.py` (intocable). En el caso de uso, solo lo mecánico para que siga importando: las dos
llamadas con `ivaide=_entero(linea.ivaide)` y la F-007 R17 sin plantilla sin la base de `_DCAPRO_SIN_PLANTILLA` (ya no
hace falta: la base es la de todas). El flujo nuevo es T7. Verificación de T5 (y `test_f009_mutacion.py`,
`test_f008_naturaleza_albaran.py`): **462 passed**.

## T7 · el flujo (`create_albaran_compra_use_case.py`)

`_Linea.iva_pedido`; `_Catalogo.__init__` lee L18 (`_agrupar` por `_clave`, columna 1) solo si alguna línea trae `iva`;
`resolver_iva` da `(ivaide, tasa)` o `iva_no_valido` (inexistente o `fecbaj` ≠ 0), que `_resolver_lineas` acumula tras la
partida y antes de `precio_negativo`. `completar`: plantilla solo para sin vincular sin `iva` y `del_contrato`; L9 solo
para las líneas sin `iva`. `iva_distinto_del_contrato` al final de los avisos de contrato (decisión: tras los de hoy).
`run`: `n_lineas_con_iva` de la petición, solo en las que terminan bien (como `n_lineas_con_dto`, F-018 R18).
Verificación de T7: **1094 passed**; y `test_f007_*`, `test_f016_*`, `test_f008_naturaleza_albaran.py`: **695 passed**.

## T9 · proforma

Ningún ajuste: T8 pasa con el código de T7 (proforma: caso de uso, sentencias, modelos y dobles, `git diff dev` vacío). **680 passed**.

## T11 · compatibilidad (R17, R23)

Por caso: la respuesta igual salvo `filas.dcapro` y `producto_sin_historico` de las vinculadas (también en `warnings`
y en los `codigos` de la traza, que salen de los avisos: **R17 dice «la misma traza»; la traza pierde ese código
cuando la respuesta lo pierde**); en `dcapro` y en su `INSERT`, solo columnas `fija` de `ORIGEN_DCAPRO_*` (más
`natide`/`cueide`/`anexo` en vinculadas) y siempre hacia el vacío de M112, definido en el test y no tomado de
`base_dcapro`; las arrastradas de F-016, idénticas; las lecturas, las de hoy sin L8 de productos de vinculadas; el
resto de sentencias, idénticas. Un control comprueba que las diferencias declaradas existen. **33 passed**. R23: `git
diff dev` de `create_purchase_albaran_use_case.py`, `create_direct_albaran_use_case.py`, `albaran_domain_models.py` y
`albaran_directo_models.py` → **0 líneas**.

## T13 · `azure-apps/sigrid_api.md` (R25)

`git -C ../azure-apps pull --rebase` → «Current branch main is up to date», sin conflicto; encima de `19062db` y
`96f023e` (F-020) y `71aab54` (F-064), sin tocarlos. Solo `sigrid_api.md`: §8.6 (viñeta F-025: `iva`, L18,
`iva_no_valido`, `iva_distinto_del_contrato`, base fija, `producto_sin_historico` solo en sin vincular sin `iva`, lo ya
grabado), §8.7 (D10, el defecto latente de `albaran-directo`), §8.10 (la proforma hereda la base fija) y §9.5 (lo que
copia la UI, M111). Commit aparte **`00c171b`** en `azure-apps`, sin push (queda `main` 5 por delante de `origin`).

## T14 · `docs/ARCHITECTURE.md` y `function_app.py` (R25)

ARCHITECTURE: viñeta F-025 del modo extendido (L18, `resolver_iva`, `base_dcapro`, `ORIGEN_DCAPRO_*`, L8 solo donde
hace falta) y la de la proforma; corregida «solo `dcapro` se sigue clonando». Docstring: `iva`, dos códigos, base fija.

## T15 · `verificacion_manual.md`

V0 (setup, sin secretos), V1 (tres lecturas con `?`), V2-V4 (cuerpos `commit:false` literales) y V5 (grabación,
`idempotente`, anulación desde la UI y lecturas de comprobación), cada una con lo que se mira; listadas en `current.md`.

## Fase RED (trazas reales, antes del código de cada tarea)

**T2 · R1, R19** — `python -m pytest tests/test_f025_models.py -q` → `25 failed, 1 passed` (el que pasa es R16: la
proforma ya rechaza `iva`, guarda de regresión). Extracto:

```
FAILED tests/test_f025_models.py::test_f025_r1_iva_no_valido_da_400_sin_codigo[tasa]
E       AssertionError: assert 'extra_forbidden' not in {'extra_forbidden'}
E       AssertionError: assert 'iva_no_valido' in frozenset({'analitica_no_resuelta', 'linea_no_es_del_contrato', ...})
E       iva
E         Extra inputs are not permitted [type=extra_forbidden, input_value=' i0 ', input_type=str]
```

**T4 · R10, R11, R13, R15, R21** — `python -m pytest tests/test_f025_statements.py -q` → `29 failed`. Extracto:

```
E       AttributeError: module 'application.use_cases.albaran_compra_statements' has no attribute 'DCAPRO_COLUMNAS'. Did you mean: 'DCAREC_COLUMNAS'?
E       AttributeError: module 'application.use_cases.albaran_compra_statements' has no attribute 'base_dcapro'
E       TypeError: construir_dcapro_vinculada() got an unexpected keyword argument 'ivaide'
E       assert 'plantilla' not in mappingproxy(OrderedDict({'plantilla': <Parameter "plantilla: 'Mapping[str, Any] | None'">, ...
E           AssertionError: _RESETEO_SIN_VINCULAR
E       AttributeError: module 'application.use_cases.albaran_compra_statements' has no attribute 'L18_IVAS'
```

**T6 · R2-R9, R12, R18, R20** — `python -m pytest tests/test_f025_use_case.py -q` → `26 failed, 9 passed` (pasan
ya los de «como hoy»: R2 sin `iva`, R9 ×3, R18 ×3, R20 sin `iva`, y R11, que cerró T5). Extracto:

```
E       assert (3, 8.03, 1.69) == (777750, 8.03, 0.8)
E       Failed: DID NOT RAISE AlbaranCompraError
E       AssertionError: assert [] == [[23, 1, 'I21', 'I10']]
E         At index 2 diff: (1, 'L2', 'producto_no_permitido') != (0, 'L1', 'iva_no_valido')
E       AssertionError: assert ['precio_dist...del_contrato'] == ['precio_dist...del_contrato']
E         Right contains one more item: 'iva_distinto_del_contrato'
E       AssertionError: assert ['producto_sin_historico'] == []
E       KeyError: 'n_lineas_con_iva'
```

**T8 · R14, R16** — los tests se escriben tras T5/T7, que ya dan a la proforma la base fija (la hereda por
`super()._construir`); el ROJO se mide en una **copia aislada** del código de T3 (`git archive e06a2cd` en el scratchpad,
sin tocar ningún árbol) con el `DCAPRO_COLUMNAS` del test pegado en lugar del import. `python -m pytest
tests/test_f025_proforma.py -q` → `6 failed, 4 passed` (pasan: los `INSERT` de las arrastradas, `iva` → 400 ×2 y la
del contrato sin plantilla, que ya eran así). Primero por el orden de columnas; quitando esas aserciones en la copia, por
`med` y, quitando también la de `med`, por `natide`:

```
E             At index 2 diff: 'pos' != 'proide'
E             Right contains 31 more items, first extra item: 'canoriant'
E             At index 0 diff: b'medicion ajena' != None
E         At index 3 diff: 6 != 0                                    # F23 (del contrato): envide de la plantilla
E         At index 0 diff: (999, 888, 7) != (8101, 8102, 2)          # natide, cueide, anexo de L8, no del ctrpro
```

**T10 · R22** — mismo método que T8 (copia aislada del código de T3, con `DCAPRO_COLUMNAS` y `L18_IVAS` pegados):
`python -m pytest tests/test_f025_use_case.py -k r22 -q` → `2 failed, 1 passed` (el control negativo pasa también
con el código viejo: es un control). En el worktree: `3 passed`.

```
E       assert False      # all(sql.startswith(cabecera de 71) and len(p) == 71 ...)
E       assert [90, 701] == [777750, 777740]
```

**T11 · R17** — `test_f025_compatibilidad.py` compara los 32 casos con la foto de T1. ROJO en una copia aislada del
código de T10 (`git archive HEAD`) cuya `base_dcapro` lleva valores de «otra `dcapro`» (`med`, `natide` 999, `cueide`
888, `envide` 6, `tex`, `cod2` de la plantilla sucia): `31 failed, 2 passed` (pasan `mes_existente`, sin `dcapro`, y el
control). Extracto:

```
E           AssertionError: ('albaran/vinculada_sin_plantilla/previa dcapro[0]', 'envide', 0, 6)
E           AssertionError: ('proforma/mes_previa dcapro[0]', 'envide', <object object at 0x…>, 6)
```

## Tests existentes que cambian (lista cerrada, cada uno justificado)

| Test | Cambio | Por qué |
|---|---|---|
| `test_f009_models.py::test_f009_r9_codigos_cerrados_de_design` | +1 línea en `CODIGOS_LINEA` (`iva_no_valido`) y +1 en `CODIGOS_AVISO` (`iva_distinto_del_contrato`) | R19: fija el conjunto cerrado; precedente F-018 D12 |
| `test_f016_models.py` (`_LINEA_F007`, `_AVISO_F007`) | +1 línea en cada conjunto literal | R19: la proforma amplía los del albarán (costura 5); lo usan dos tests |
| `test_f009_statements.py::test_f009_r31_sin_delete_merge_ni_ddl` y `test_f015_statements.py::test_f015_r24_control_negativo_…` | 48 → 49 sentencias, con su comentario | R21: L18 entra en `todas_las_sentencias()` (precedente: L15D de F-008 enm. 1, 47 → 48) |
| `test_f009_statements.py` `_vinculada`/`_sin_vincular` (ayudantes; los importa también `test_f018_statements.py`, que no cambia) | `"plantilla": …` → `"ivaide": 3` | R10: los constructores ya no reciben plantilla; el `ivaide` es el que daban el `ctrpro` y la plantilla del doble |
| `…::test_f009_r12_dcapro_vinculada_desde_su_plantilla_y_su_ctrpro` → `…_desde_la_base_y_su_ctrpro` y `…::test_f009_r13_dcapro_sin_vincular_con_reseteo` | lo esperado parte de `base_dcapro(i)`, no de `_plantilla_dcapro()` | R10, R11, R13 (D5): ninguna columna de otra `dcapro`; el resto de lo esperado, igual |
| `…::test_f009_r12_sin_unidad_en_el_ctrpro_queda_la_de_la_plantilla` → `…_queda_vacia` | `"kg"` → `""` | R10: sin plantilla, el vacío de la base. Cambia lo que fija porque R10 cambia la regla |
| `…::test_f009_r12_sin_plantilla_minimo_del_clasico` y `…::test_f009_r13_iva_de_su_plantilla_y_sin_plantilla_a_0` | `plantilla=None`/`plantilla=…` → sin argumento o `ivaide=4`/`ivaide=0` | R9, R10: el IVA de la plantilla lo pasa el caso de uso; las aserciones, iguales |
| `…::test_f009_r13_la_plantilla_no_se_toca` → `…::test_f009_r13_las_entradas_no_se_tocan` | el `ctrpro` no se toca y cada fila es nueva | R10: ya no hay plantilla que mutar; se conserva la intención (no tocar las entradas) |
| `test_f009_mutacion.py::_vinculada_pura` | sin el `None` posicional, con `"ivaide": 0` | R10: firma nueva; los dos tests que la usan matan los mismos mutantes (`or 0` → `or 1`) |
| `test_f009_use_case.py::test_f009_r12_vinculada_toma_del_ctrpro_y_no_de_la_plantilla` y `…::test_f009_r12_varias_al_mismo_ctrpro_no_se_suman` | `parametros_de("plantilla_linea") == [[55]]` → `== []` | R12: la vinculada ya no lee L8; el resto de cada test, igual |
| `test_f009_mutacion.py::test_f009_r16_los_avisos_del_contrato_van_delante_de_los_de_la_plantilla` → `…_los_avisos_de_una_vinculada_son_solo_los_del_contrato` | sustituido (design §Riesgos) | R12: sin avisos previos en una vinculada, el mutante `avisos[:0]`→`[:1]` era equivalente; `[:0] =` pasa a `extend` y el test fija el orden de los avisos de contrato en dos líneas y que no se lee L8 |
| `test_f009_equivalencia.py` (`DECLARADAS["dcapro"]`, `_filas_del_clasico`, lo esperado de `…_mismas_filas_que_el_clasico_salvo_las_declaradas`) | `DECLARADAS` + las `fija` de `ORIGEN_DCAPRO_VINCULADA` y `natide`/`cueide`/`anexo`; la L8 del clásico, con las 71 columnas en orden (`_plantilla_completa`: lo del doble y el resto a su vacío); lo esperado gana `natide`, `cueide`, `med`, con sus valores | R10, R11, como F-015 R26 en `dca`. La plantilla de 35 columnas del doble no es la de Sigrid (`SELECT *` da las 71) y rompía `_diferencias` (mismo orden de columnas) |
| `test_f018_use_case.py::test_f018_r23_las_sentencias_son_las_de_dev` | L18 fuera de la huella, como L15D | R21: solo lectura y ajena a F-018 (precedente: F-008 enm. 1) |
| `test_f007_perfil.py` (import y `…_t32_sin_historico_…`) | `_DCAPRO_SIN_PLANTILLA` → la lista literal de sus cinco columnas | R10: la constante desaparece (design); el test sigue comprobando las mismas cinco a 0. **Desviación**: no estaba en la tabla de design |

## Desviaciones y decisiones (justificadas)

- `test_f007_perfil.py` cambia sin estar en la tabla de design (importaba `_DCAPRO_SIN_PLANTILLA`, que design quita):
  la lista literal de sus cinco columnas, misma intención.
- `linea.avisos[:0] = propios` → `extend(propios)` (design §Riesgos): sin avisos previos en una vinculada, el
  mutante era equivalente; se quita en vez de dejarlo vivo.
- `iva_no_valido` se acumula tras la partida y antes de `precio_negativo`; `iva_distinto_del_contrato`, tras los
  demás avisos de contrato. La spec no fija el orden.
- `n_lineas_con_iva` solo en las peticiones que terminan bien y contado de la petición (la respuesta no lleva `iva`),
  como `n_lineas_con_dto`; la traza pierde `producto_sin_historico` en `codigos` cuando la respuesta lo pierde (R12).
- La RED de T8, T10 y T11 se mide en copias aisladas (`git archive` en el scratchpad): las de T8/T10, sobre el código de
  T3, porque T5/T7 ya implementan lo que prueban; la de T11, la que pide la tarea. Ningún árbol tocado.
- T8 y T9 van en un solo commit (`fda02d2`): T9 no cambia código.
- `ivaide` de una vinculada cuyo `ctrpro.ivaide` es NULL: con la base fija pasa de NULL (`ctrpro.get`) a **0**
  (`_entero`), el vacío del alta a mano, que L9 ya trataba como 0. No estaba entre las excepciones de R17 (R-a).
- R17 de `requirements.md` cita ya R10 junto a R11, R13 y R15 (R-b): las 28 `fija` de la vinculada cambian por R10.

## Pendiente

- CR3 cerrado: T19 en verde con el `.env` que puso el humano (ningún agente lo leyó ni lo tocó).
- Reviewer de evidencias (T12); **T17-T18** (MANUAL, tras el despliegue); `azure-apps` `00c171b` sin push.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests acotados (`test_f007_*`, `test_f008_naturaleza_albaran`, `test_f009_*`, `test_f015_*`, `test_f016_*`, `test_f018_*`, `test_f025_*`) | **1890 passed**, 24,98 s |
| Tests nuevos de F-025 | `test_f025_models` 26 · `_statements` 30 (uno de T12) · `_use_case` 38 · `_proforma` 10 · `_compatibilidad` 33 |
| Suite completa (`ARNES_SIN_CACHE=1 bash harness/init.sh`) | tras T12, 2026-11-28 11:24-11:37, máquina libre: **6326 passed, 47 skipped**, 1 warning, **796,45 s**; CR3 (2026-11-27, con la campaña de F-020 a la vez): 6325 passed, 47 skipped, 2230,82 s |
| Cobertura de líneas cambiadas | **`PUERTA COBERTURA` 100,0 % de 50** (50/50; umbral 90 %, `critico`; diff desde `73d7529103`, merge-base con `dev`) |
| Resto de `init.sh` (tras T12) | **«ENTORNO LISTO»**, exit 0, sin ningún `[KO]` ni test caído; `PUERTA TAMAÑO` OK (impl 220/220), `PUERTA CARRIL` N/A; ruff, 114 avisos de deuda previa |
| Mutación (T12) | **58 generados → 23 evaluados (uno por línea, sin muestreo): 18 muertos, 5 supervivientes, 0 timeouts**; 1 worker, `--con-seleccion` degradada a suite entera (mapa bajo coverage en rojo, código 1), timeout 3600 s; 2026-11-28 08:03-11:17 (10870,8 s; 472,6 s por mutante; base 1199,2 s), máquina sin otra campaña, 26,8 GB libres al lanzar. Supervivientes, medidos a mano: 1 hueco real cerrado con test (`db74ead`), 4 equivalentes demostrados (`iva` nunca es `""`); 3 extra de la revisión: 2 muertos y 1 equivalente. Sin cambios de producción |
| Capa e2e | N/A: ningún requisito `(capa: e2e)` y `CAPA E2E: N/A (sin harness/servicios.json)` |
