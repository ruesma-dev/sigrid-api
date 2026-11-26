<!-- progress/impl_F-020.md -->
# F-020 · Informe del implementer (rigor `critico`)

Rama `feature/F-020-alta-comparativo`, sin push. Base `b57a5ae` (spec v4, D1-D23). Hechas **T0-T14, T16, T17 y T21**;
T15 (mutación) va en la pasada de campaña tras el APPROVED; T18-T19 son del humano y T20 del reviewer.

## Qué cambió

`POST /api/sigrid/comparativo`: alta, en **una** transacción, de `con` 46 + `com` + `comlin` y, por oferta, `con` 12
+ `dco` + `dcopro` + `comprv`; para las ofertas en REB, `rac` (1622, 1 → 3) y `log ope 5` «Oferta recibida»; un
`log ope 1` por `con`. La API copia lo que manda la app y solo **compara** los importes (R24): ningún constructor
calcula un importe. Previa por defecto; el commit exige `SIGRID_COMPARATIVO_WRITE_ENABLED` (cerrada por defecto).

## T0 · esquema vivo

Fuente: `progress/esquema_F-020.json` (`INFORMATION_SCHEMA.COLUMNS`, `truncated` falso, 307 columnas; lectura que mandó
lanzar el humano, `a420e0d`). Un test (`test_f020_t0_listas_blancas_iguales_al_esquema_vivo`) compara las ocho
listas blancas con ese fichero en cada ejecución.

| Tabla | Col. | Comprobación | `NOT NULL` |
|---|---|---|---|
| `dco` | 145 | **= `DCA_COLUMNAS`** en orden y nombre; sus `varchar`/`text` = `_DCA_TEXTO` | `ide` |
| `dcopro` | 71 | `DCOPRO_COLUMNAS` (≠ `dcfpro`, 73) | `ide`, `docide` |
| `con` / `log` | 19 / 14 | = `CON_COLUMNAS` / `LOG_COLUMNAS` (F-006) | `ide` |
| `com` | 20 | `tex` `text`, el resto `int` | `ide` |
| `comlin` | 12 | `can`, `pre`, `canant` `float` | `ide`, `comide`, `dncproide` |
| `comprv` | 10 | todas `int` | `ide`, `comide` |
| `rac` | 16 | `res` varchar 48, `usu` varchar 128, `tex` `text` | `ide`, `conide` |

Ninguna medida queda contradicha. Vacíos: números 0, `varchar` `''`, `text`/`image` `NULL`.

## Commits (uno por tarea)

| Tarea | Commit | Qué |
|---|---|---|
| T1, T2 | `f1b2a9d`, `cb9cce9` | ajustes `SIGRID_COMPARATIVO_*`; modelos, `ComparativoError`, `ComparativoResultado` |
| T4, T5, T8, T10 | `7a2253c`, `8e36244`, `7cc9a11`, `c90e606` | numeración, estados/fechas/UTE, cuadre en `Decimal`, `en_bloques` |
| T0 | `860d42d` | tabla de arriba |
| T6, T7 | `125294a`, `2d3ebcd` | `validar_lineas` (R14-R17); `emparejar_precios` y `validar_ofertas` (R2, R12, R19-R21, R24) |
| T9 | `82f4c3c` | `construir_con/com/comlin/dco/dcopro/comprv/rac/log` por lista blanca, sin calcular |
| T3 | `1160e48` | `ComparativoStatements`: LC1-LC16 y EC1-EC12 con `?`, `DatabaseReferenceGuard` |
| T11, T12 | `73fa7e6`, `bd7d789` | `CreateComparativoUseCase`: previa y transacción |
| T13 | `3a5ed07` | ruta en `function_app.py` |
| T14 | `ffc2822` | cobertura del 100 % de lo nuevo, sin código muerto |
| T16 | `b95299a` (+ `azure-apps` `19062db`) | `docs/ARCHITECTURE.md`, mapa de `CLAUDE.md`; `azure-apps/sigrid_api.md` |
| T17 | `b7f0088` | `specs/F-020-alta-comparativo/verificacion_manual.md` |

## Ficheros

- Nuevos: `domain/models/comparativo_models.py`, `application/use_cases/comparativo_statements.py`,
  `application/use_cases/create_comparativo_use_case.py`, `tests/f020_dobles.py`, `tests/test_f020_{settings,models,
  statements,use_case,transaccion,route}.py`, `specs/F-020-alta-comparativo/verificacion_manual.md`.
- Modificados: `config/settings.py`, `local.settings.sample.json`, `function_app.py` (solo **añade** la ruta y dos
  ayudantes: 72 líneas, 0 borradas), `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa), `specs/.../tasks.md`.
- **Sin tocar:** `infrastructure/security/`, `.env`, puerto y adaptador, casos de uso y rutas existentes (solo se
  importan `naturalezas_elegidas`, `sellos_del_alta`, `siguiente_cod`, `texto_de_dto`, `redondear_euros`,
  `DCA_COLUMNAS`, `CON_COLUMNAS`, `LOG_COLUMNAS`, `hora_local_de_madrid`).
- **Documento del ecosistema:** `azure-apps/sigrid_api.md` §4 (tres filas), §7.6, tabla de §8, **§8.12 nueva**, §9.6 y
  §10 (Compras, consumidor previsto). `git pull --rebase` antes (al día, sin conflicto), solo ese documento, commit
  aparte **`19062db`** en `azure-apps`, **sin push**.

## Decisiones de diseño y desviaciones (justificadas)

- **Orden de tareas:** las puras (T4, T5, T8, T10) antes que T3/T6/T7, que esperaban el esquema (T0).
- **`.env.example` no existe** en el repositorio; no lo he creado (la spec lo nombra como si existiera).
- **R2 en el modelo**: precios que no casan por `necesidad` dan el 400 sin `codigo`; el caso de uso lo repite como
  segunda barrera (`ofertas_no_validas` con `precios_no_emparejados`, solo alcanzable saltándose el modelo).
- **SQL sin dato del diccionario no medido**: los ofertantes se leen en `con` (`tip`, `emp`, `fecbaj`, `cod`) y la
  ficha en `prv` o `ref` con las columnas de F-015 (`raz`, `cif`, `tipcif`, `cifpai`; del `prv` también cuenta,
  banco y `dir`, como `DCA_CASCADA`). `dncpro.dncide` → `dnc`, y el `cod` de la DNC en su `con` (tip 36, M78).
  `nivpad` ≠ 0 es «nodo padre» (M81).
- **V9 (nueva, para T18):** el ente vale si es de la empresa **o** tiene `emp` 0. La spec dice «de la empresa»; no
  está medido qué `emp` llevan los `ref`. Si la previa con un `ref` invitado da `ente_no_encontrado`, hay que verlo
  antes de abrir la llave (anotado en `verificacion_manual.md`).
- **Ficha del ente:** `entres` = `raz` y `diremp1` = `entres` (M83); `NULL` de la ficha pasa al vacío de su tipo.
  La forma de pago (`pagide`, `pagtex`, `pagfor`, `efeide`) sale de la que manda la app, no de la ficha del `prv`.
- **`rac.res`** = constante «Oferta recibida» (el nombre del proceso 1622 medido en M96), sin leer `conpro`.
- **`MAX` del sufijo** sin `LIKE` sobre el prefijo: `LEFT(cod, LEN(?)) = ?`, `LEN(cod) >= LEN(?) + 4` y sufijo
  `NOT LIKE '%[^0-9]%'` (el patrón va como parámetro). La previa y la transacción usan la misma sentencia; la de
  dentro, con `UPDLOCK, HOLDLOCK`.
- **Duración (R8c):** se mide alrededor de `run_in_write_transaction` (los applocks los toma el repositorio antes de
  `work`, y no se toca); incluye abrir la conexión. `sentencias` cuenta los `INSERT` del último intento.
- **Relectura (R33):** `con` por rango de `ide` (`tip`, `cod`, `est`), `dco` por `comide` (`synckey` y cuatro
  totales), cuentas de `com`, `comlin`, `comprv`, `dcopro` (por `docide IN` y `comlinide > 0`), `log` y `rac`.
- **Idempotente:** `dnc` lleva solo `ide` (sale de `com.dncide`) y `filas` va vacío: no se ha escrito nada.
- Ruff `--fix` reformateó imports ajenos de `function_app.py`: lo deshice; el diff solo añade.

## Fase RED (trazas reales)

Comando: `.venv/Scripts/python -m pytest tests/<fichero> -q`, antes de escribir el código de cada tarea. Las de T1,
T2, T4, T5, T8 y T10 (primera pasada) están en el commit `84a1312` de este informe; todas eran `ImportError` /
`AttributeError` salvo un fallo de lógica real en T8 (T3 contaba un IVA desconocido).

```
T6  E   ImportError: cannot import name 'validar_lineas' from 'application.use_cases.comparativo_statements'
T7  E   ImportError: cannot import name 'emparejar_precios' from 'application.use_cases.comparativo_statements'
T9  E   ImportError: cannot import name 'COLUMNAS_DE_ALTA' from 'application.use_cases.comparativo_statements'
T3  E   ImportError: cannot import name 'ComparativoStatements' from 'application.use_cases.comparativo_statements'
T11 E   ModuleNotFoundError: No module named 'application.use_cases.create_comparativo_use_case'
T12       23 failed, 1 passed            23 x  E       NotImplementedError: T12
T13 14 x  E       AttributeError: <module 'function_app' ...> has no attribute 'CreateComparativoUseCase'
```

T11: el caso de uso se escribió junto a sus tests y la traza se sacó apartando el módulo y ejecutándolos (lo de arriba);
`_escribir` quedó como `NotImplementedError` hasta que los 24 tests de T12 fallaron (traza de arriba). Ya con código,
T3 cazó un error mío en el test (LC7 lleva un `?` más, el de `ISNULL(prepma, ?)`) y T11 dos expectativas mal puestas
(margen de 31 días, empleado de otra empresa); las tres eran del test, no del código, y se corrigieron allí.

## Tests por requisito

- `test_f020_statements.py` (149): T0 contra el JSON; R9b, R9c, R10, R12b-c, R14-R17 (todos los fallos juntos,
  avisos), R2, R12, R19-R21, R24 (M94, `I21RCC`, un céntimo en cada regla), R8b (29/14/110 filas), R12d, R18, R22-R29
  (cada fila con su lista blanca y lo no nombrado al vacío de su tipo según el JSON), R32 y T3 (cada sentencia: guardia
  de bases, solo `?`, sin literales, sin `UPDATE`/`DELETE`/tablas de R32, `MAX` con bloqueo).
- `test_f020_use_case.py` (52): R3, R4-R8, R9-R12c, R31 (idempotente y seis diferencias), R14-R17 y R20 por el caso
  de uso, D23, R36 (traza sin textos, nombres, CIF ni importes).
- `test_f020_transaccion.py` (24): R30 (todo en una), orden de applocks y sentencias, R8b con 40 líneas (29 + 11),
  R18-R25 (enlaces y valores tal cual), R12d, R31 dentro, reintento y `colision_de_clave`, R33 (diez relecturas que no
  cuadran revierten), R8c, R32.
- `test_f020_route.py` (14): R1, R2, R35 sin eco, R4 (ninguna otra llave abre), commit, R35, R36.
- `test_f020_models.py` (46) y `test_f020_settings.py` (6), de la primera pasada.

## Salida de `init.sh`

`bash harness/init.sh` **en verde** (exit 0) el 2026-11-26 sobre `9e49e75`: `6479 passed, 47 skipped in 2250.11s`;
`PUERTA COBERTURA: 100.0% de 1005 líneas cambiadas cubiertas` (umbral 90 %, nivel critico); `PUERTA TAMAÑO` dentro
(requirements 144/150, design 223/250, impl 146/220); `PUERTA CARRIL: N/A`; `CAPA E2E: N/A`; ruff, 113 avisos de
deuda previa (no bloquea; los ficheros de F-020 pasan limpios).

## Verificaciones MANUAL pendientes

- **T18** (humano): despliegue con la llave cerrada y previas de `verificacion_manual.md` §0-§2, incluida V9.
- **T19** (humano, con autorización expresa): una grabación fuera de horas, relecturas M80-M84 y M96, duración por
  sentencia (si al tope pasa de 5 s, bajar topes), V8 en el escritorio, reintento idempotente y en conflicto, anulación.
- **Push** de la rama y de `azure-apps` (`19062db`): lo hace el humano (`pull` y luego `push` en `azure-apps`).

## Fuera de alcance

Añadir ofertas después, ADEF (D20 (b)), UTE, firmas y procesos (F-024), contrato (F-021), DNC, recargos (`dcorec`).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests de F-020 | 291 pasan en los seis ficheros (statements 149, use_case 52, models 46, transaccion 24, route 14, settings 6) |
| Cobertura de lo nuevo (medida con `coverage --branch`) | 100 % de líneas y ramas de los tres módulos nuevos |
| Suite completa e `init.sh` | 6479 passed, 47 skipped, 2250,11 s; `init.sh` verde; cobertura de líneas cambiadas 100 % (1005/1005) |
| Mutación | no lanzada: va en la pasada de campaña, tras el APPROVED (T15) |
| Capa e2e | N/A: sin requisitos `(capa: e2e)` en la spec |
