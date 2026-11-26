<!-- progress/impl_F-020.md -->
# F-020 · Informe del implementer (rigor `critico`) — BLOQUEADO en T0

Rama `feature/F-020-alta-comparativo`, sin push. Base: `b57a5ae` (spec v4 aprobada, D1-D23 decididas).

## T0 · esquema vivo (cerrada el 2026-11-26)

Fuente: `progress/esquema_F-020.json` (`INFORMATION_SCHEMA.COLUMNS`, `truncated` falso, 307 columnas), lectura
que mandó lanzar el humano (`a420e0d`). Contrastado con un script contra las listas del código:

| Tabla | Columnas | Comprobación | `NOT NULL` |
|---|---|---|---|
| `dco` | 145 | **= `DCA_COLUMNAS` en orden y nombre**; sus `varchar`/`text` = `_DCA_TEXTO` exactamente | `ide` |
| `dcopro` | 71 | fijadas como `DCOPRO_COLUMNAS` (≠ `dcfpro`, 73: sin `candes`, `apuide`, `dvfproide`, `serdesdat`, `totimpret`, `nueusa`…; con `ao`, `canant`, `numlin`) | `ide`, `docide` |
| `con` | 19 | = `CON_COLUMNAS` (F-006) | `ide` |
| `log` | 14 | = `LOG_COLUMNAS` (F-006); `usu` varchar 48 | `ide` |
| `com` | 20 | `tex` es `text`; el resto `int` | `ide` |
| `comlin` | 12 | `can`, `pre`, `canant` `float` | `ide`, `comide`, `dncproide` |
| `comprv` | 10 | todas `int` | `ide`, `comide` |
| `rac` | 16 | `res` varchar **48**, `usu` varchar 128, `tex` `text` | `ide`, `conide` |

Ninguna medida queda contradicha. Vacíos por tipo (design §6): `int`/`float`/`tinyint` 0, `varchar` `''`, `text` e
`image` `NULL`.

## Estado en una línea

T0 cerrada con el esquema que trajo el humano. Hechas T1, T2, T4, T5, T8 y T10 en la primera pasada; esta pasada,
ver «Hecho».

## Hecho (una tarea, un commit)

| Tarea | Commit | Qué |
|---|---|---|
| T1 | `f1b2a9d` | `config/settings.py`: las cinco `SIGRID_COMPARATIVO_*` (llave `False`, prefijos `[]`, topes 400 / 20 / 1.200); `local.settings.sample.json` con las cinco cerradas |
| T2 | `cb9cce9` | `domain/models/comparativo_models.py`: petición, líneas, ofertas, precios, totales, `ComparativoError`, `ComparativoResultado` y los conjuntos de códigos |
| T4 | `7a2253c` | `comparativo_statements.py`: `prefijo_comparativo`, `cod_comparativo`, `prefijo_oferta`, `cods_de_ofertas` |
| T5 | `8e36244` | `estado_valido`, `estado_admitido` (D20 (b)), `fecha_en_margen`, `empresa_en_ute` |
| T8 | `7cc9a11` | `fallos_de_cuadre`: L1-L3 y T1-T4 de R24 en `Decimal`, `ROUND_HALF_UP` |
| T10 | `c90e606` | `en_bloques`: `INSERT` de varias filas, ≤ 2.099 parámetros y ≤ 1.000 filas |

## Ficheros

- `config/settings.py`, `local.settings.sample.json` (T1).
- `domain/models/comparativo_models.py` (nuevo, T2).
- `application/use_cases/comparativo_statements.py` (nuevo; de momento solo la parte pura: T4, T5, T8, T10).
- `tests/test_f020_settings.py`, `tests/test_f020_models.py`, `tests/test_f020_statements.py` (nuevos).
- No se ha tocado `infrastructure/security/`, `.env`, `function_app.py`, ni ningún caso de uso existente.

## Decisiones de diseño (y desviaciones, justificadas)

- **Orden de tareas.** Las puras (T4, T5, T8, T10) se hicieron antes que T3, T6 y T7 porque no dependen del
  esquema; T3 se reduce a su parte SQL, que espera a T0. T6 y T7 operan sobre filas leídas cuya forma la fija el SQL
  de T3: también esperan.
- **`.env.example` no existe en el repositorio** (solo `local.settings.sample.json`). No lo he creado: la spec lo
  nombra como si existiera; anotado para el reviewer.
- **R2 en el modelo.** Necesidad repetida y precios que no casan **por `necesidad`** (falta, sobra o se repite) se
  rechazan en el `model_validator`: así salen como el 400 «Solicitud invalida.» sin `codigo` que pide R2.
- **`precio_neto`** (R19): obligatorio con `dto`; sin `dto`, si viene, igual a `precio`. La propiedad
  `PrecioOfertaIn.neto` devuelve lo que manda la app (`precio_neto` o `precio`), sin calcular.
- **Decimales** se miden sobre `repr` del número (lo que se escribió), no sobre su binario. Los `int` de JSON valen
  como número; `true`/`"1"` no (estricto).
- **Numeración.** `sercon.cod` se interpreta solo con dos patrones: `<OBR>` → `<dnc.cod>_`, o un único `<AÑO2>`
  (sin distinguir mayúsculas: `OC<año2>/`) → el año de la `fecha`. Cualquier otro patrón es `ValueError`, que el
  caso de uso convertirá en `serie_no_valida`. Más allá de 9999, más cifras (`siguiente_cod` de F-009).
- **Estados (D20 (b)).** Oferta: `{1, 2, 3}`; el 6 ADEF se rechaza. No existe el código `varias_ofertas_adef`.
  Comparativo: `sercon.estini`, con 0 → 1 CURS.
- **Cuadre.** `fallos_de_cuadre` devuelve `{regla, campo, necesidad?, esperado, diferencia}`; `diferencia` = enviado
  − esperado. Añadí `regla` (L1…T4) al fallo para que el diagnóstico diga qué regla no se cumple. Dos casos que la
  spec no detalla y resolví sin salir de ella:
  - con `can` 0 y `dto`, el neto «exacto» se compara redondeado a 10 decimales (el máximo que admite R19);
  - con un IVA que no está en las tasas leídas no se evalúa L3 de esa línea **ni T3**: esa oferta ya cae por
    `iva_no_valido` (R20) y un T3 sin la tasa sería un falso descuadre (lo cazó un test, traza abajo).
- **`en_bloques`** recibe además la tabla (la firma de design §6 no la nombra, pero el `INSERT` la necesita) y solo
  admite las ocho tablas del alta (R32).

## Fase RED (trazas reales)

Comando de todas: `.venv/Scripts/python -m pytest tests/test_f020_<fichero>.py -q`, antes de escribir el código.

T1 (`test_f020_settings.py`, 6 failed):
```
E   AttributeError: 'Settings' object has no attribute 'sigrid_comparativo_write_enabled'. Did you mean: 'sigrid_domain_write_enabled'?
E   AttributeError: 'Settings' object has no attribute 'sigrid_comparativo_prefijos_referencia'. Did you mean: 'sigrid_albaran_prefijos_referencia'?
E   AssertionError: assert set() == {'sigrid_comp...rite_enabled'}
E   KeyError: 'SIGRID_COMPARATIVO_WRITE_ENABLED'
6 failed in 4.16s
```
T2 (`test_f020_models.py`):
```
E   ModuleNotFoundError: No module named 'domain.models.comparativo_models'
1 error in 2.03s
```
T4 (`test_f020_statements.py`):
```
E   ModuleNotFoundError: No module named 'application.use_cases.comparativo_statements'
1 error in 1.30s
```
T5:
```
E   ImportError: cannot import name 'ESTADOS_OFERTA_ADMITIDOS' from 'application.use_cases.comparativo_statements'
1 error in 2.18s
```
T8 (primero el import; luego, ya con código, un fallo real de lógica que obligó a corregir T3):
```
E   ImportError: cannot import name 'fallos_de_cuadre' from 'application.use_cases.comparativo_statements'
---
FAILED tests/test_f020_statements.py::test_f020_r24_l3_iva_desconocido_no_se_cuadra_aqui
E   Left contains one more item: {'regla': 'T3', 'campo': 'totales.cuota_iva', 'esperado': 0.0, 'diferencia': 2.1}
1 failed, 45 passed in 2.64s
```
T10:
```
E   ImportError: cannot import name 'MAX_FILAS_POR_SENTENCIA' from 'application.use_cases.comparativo_statements'
```
Las seis, en verde tras el código: `114 passed in 2.97s` (los tres ficheros de F-020).

## Tests por requisito (lo hecho)

- R1, R2, R9b, R13, R19, R24 (formato), R34, R35 → `test_f020_models.py` (46): un caso por regla de R2 y R19, más
  `extra="forbid"` en todos los niveles, números estrictos y fechas de calendario.
- R4, R6, R8, R37 (ajustes) → `test_f020_settings.py` (6), incluido que no hay ajustes de negocio.
- R10, R26, R28 → numeración (9); R9b, R9c, R12b, R12c → estados, margen y UTE (20); R24 → cuadre con los ejemplos
  anónimos de M94 (`can` 31.918,06, 5,43 %, neto 3,3099499155) y de `I21RCC`, y un céntimo de más en cada regla
  (14); R8b, R32 → bloques (13: 71 columnas → 29 filas, 145 → 14, 19 → 110; `dcopro` al tope, 42 sentencias).

## Salida de `init.sh`

`bash harness/init.sh` **en verde** (exit 0) el 2026-11-26 sobre `3cea131`: `6302 passed, 47 skipped in 2339.65s`;
`PUERTA COBERTURA: 100.0% de 291 líneas cambiadas cubiertas (umbral 90%, nivel critico)`; `PUERTA TAMAÑO` dentro de
topes; `PUERTA CARRIL: N/A`; `CAPA E2E: N/A`; aviso esperado «features en estado blocked: F-020». Una pasada anterior
dio rojo en un test del arnés (`test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar`, `nieto.pid` sin escribir),
ajeno a F-020: solo pasa 98/98 y la repetición completa salió verde. Lo más probable es la carga de un `init.sh`
previo detenido que seguía corriendo; lo anoto por si vuelve a salir.

## Pendiente

- **T0** (bloqueo de arriba) y, tras él, en orden: T3 (SQL `LC1`-`LC16`, `EC1`-`EC12` con `DatabaseReferenceGuard`),
  T6, T7, T9, T11-T17 y T21.
- Para T12, nota de diseño ya vista: los applocks los toma el repositorio **antes** de llamar a `work`, y no se puede
  tocar. La duración de R8c se medirá alrededor de `run_in_write_transaction` (incluye abrir la conexión), no desde
  el primer applock exacto; se dirá así en la traza y en el informe.
- T18-T19 (humano) y T20 (reviewer), fuera de mi alcance.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests de F-020 | 114 pasan (`test_f020_settings` 6, `test_f020_models` 46, `test_f020_statements` 62), 2,97 s |
| Suite completa e `init.sh` | 6302 passed, 47 skipped, 2339,65 s; `init.sh` verde |
| Cobertura de líneas cambiadas | 100,0 % (291/291), umbral 90 % |
| Mutación | no lanzada: va en la pasada de campaña, tras el APPROVED (y la feature no ha llegado ahí) |
| Capa e2e | N/A: sin requisitos `(capa: e2e)` en la spec |
