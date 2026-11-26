<!-- progress/impl_F-025.md -->
# F-025 · Informe del implementer

Spec v1 aprobada por el humano el 2026-11-26 (D1-D10, todas (a)). Worktree `sigrid-api-F-025`, rama
`feature/F-025-albaran-iva-por-linea`. Rigor `critico`. **Hecha la T0 (contratos)**. Faltan los acuses de las dos
sesiones, que recoge el líder, y T1-T19.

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

## Tests existentes que cambian (lista cerrada, cada uno justificado)

| Test | Cambio | Por qué |
|---|---|---|
| `test_f009_models.py::test_f009_r9_codigos_cerrados_de_design` | +1 línea en `CODIGOS_LINEA` (`iva_no_valido`) y +1 en `CODIGOS_AVISO` (`iva_distinto_del_contrato`) | R19: fija el conjunto cerrado; precedente F-018 D12 |
| `test_f016_models.py` (`_LINEA_F007`, `_AVISO_F007`) | +1 línea en cada conjunto literal | R19: la proforma amplía los del albarán (costura 5); lo usan dos tests |

## Pendiente

- Acuses de `albaranes` y `proformas` (los recoge el líder; T0 los exige antes de T1).
- T1-T19. Fase RED y lista cerrada de tests existentes que cambian: en las tareas que los producen.

## Evidencias

T0 no lleva código ni tests: no hay suite, cobertura ni mutación que medir. No se ha ejecutado `bash harness/init.sh`
ni la suite, por orden del líder: otro agente mide en la misma máquina. Esta sección se completa con números reales en
T1-T12 y en la pasada de campaña.
