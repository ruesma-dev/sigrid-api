<!-- progress/impl_F-020.md -->
# F-020 · Informe del implementer (rigor `critico`)

Rama `feature/F-020-alta-comparativo`, sin push. Base `b57a5ae` (spec v4, D1-D23). Hechas **T0-T14, T16, T17 y T21**;
T15 (mutación) va en la pasada de campaña tras el APPROVED; T18-T19 son del humano y T20 del reviewer.
**Ciclo de revisión 1** (CHANGES_REQUESTED, `progress/review_F-020.md`): siete cambios y tres recomendados, abajo.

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

Un commit `F-020 Tn: …` por tarea (`git log --oneline --grep "F-020 T"`): T1-T2 `f1b2a9d` `cb9cce9`; T4, T5, T8, T10
`7a2253c` `8e36244` `7cc9a11` `c90e606`; T0 `860d42d`; T6-T7 `125294a` `2d3ebcd`; T9 `82f4c3c`; T3 `1160e48`; T11-T12
`73fa7e6` `bd7d789`; T13 `3a5ed07`; T14 `ffc2822`; T16 `b95299a` (+ `azure-apps` `19062db`); T17 `b7f0088`.

## Ficheros

- Nuevos: `domain/models/comparativo_models.py`, `application/use_cases/comparativo_statements.py` y
  `create_comparativo_use_case.py`, `tests/f020_dobles.py`, `tests/test_f020_*.py`, `verificacion_manual.md`.
- Modificados: `config/settings.py`, `local.settings.sample.json`, `function_app.py` (solo añade: 72 líneas),
  `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa). **Sin tocar:** `infrastructure/security/`, `.env`, puerto, adaptador ni
  casos de uso y rutas existentes (solo se importan funciones puras). `azure-apps/sigrid_api.md`: commits aparte, sin push.

## Decisiones de diseño y desviaciones (justificadas)

- **Orden de tareas:** las puras (T4, T5, T8, T10) antes que T3/T6/T7, que esperaban el esquema (T0).
- **`.env.example` no existe** en el repositorio; no lo he creado (la spec lo nombra como si existiera).
- **R2 en el modelo**: precios que no casan por `necesidad` dan el 400 sin `codigo`; el caso de uso lo repite como
  segunda barrera (`ofertas_no_validas` con `precios_no_emparejados`, solo alcanzable saltándose el modelo).
- **SQL sin dato del diccionario no medido**: los ofertantes se leen en `con` (`tip`, `emp`, `fecbaj`, `cod`) y la
  ficha en `prv` o `ref` con las columnas de F-015 (`raz`, `cif`, `tipcif`, `cifpai`; del `prv` también cuenta,
  banco y `dir`, como `DCA_CASCADA`). `dncpro.dncide` → `dnc`, y el `cod` de la DNC en su `con` (tip 36, M78).
  `nivpad` ≠ 0 es «nodo padre» (M81).
- **Ente solo de la empresa (R20, CR1.4):** la V9 de la primera pasada (admitir `emp` 0) se quitó; M116 mide que
  ninguna oferta de 2026 usa un ente con `emp` 0.
- **Desviación de R25 (CR1.5, M117):** `entres` = `raz` de la ficha (`prv`/`ref`) si no está vacía y, si lo está, el
  `con.res` del ente (LC9 lee ahora `res`); `diremp1` = `entres`. R25 dice solo «`raz`»: M117 mide que la UI cae a
  `con.res` cuando la `raz` está vacía (ficticios), y el datamart nombra al ofertante por `dco.entres`.
  `NULL` de la ficha pasa al vacío de su tipo.
  La forma de pago (`pagide`, `pagtex`, `pagfor`, `efeide`) sale de la que manda la app, no de la ficha del `prv`.
- **`rac.res`** = constante «Oferta recibida» (el nombre del proceso 1622 medido en M96), sin leer `conpro`.
- **`MAX` del sufijo:** `SUBSTRING(cod, LEN(?) + 1, 40)` como F-008/F-009 (CR1.2), `LEFT(cod, LEN(?)) = ?`,
  `LEN(cod) >= LEN(?) + 4` y sufijo `NOT LIKE '%[^0-9]%'` (patrón como parámetro); dentro, `UPDLOCK, HOLDLOCK`.
  **`LIKE ... ESCAPE` no aplicado (anotado):** acotaría el rango que cubre el `HOLDLOCK`, pero su semántica (prefijo
  con `_` escapado) solo la prueba SQL Server, y los dobles no la cubren; se decide con la duración de T19.
- **Duración (R8c, CR1.6):** `duracion_transaccion_ms` alrededor de `run_in_write_transaction` (conexión, applocks,
  COMMIT, reintentos); `duracion_trabajo_ms` dentro de `work` (tras los applocks, antes del COMMIT); `sentencias` y
  `sentencias_insert` los cuenta un envoltorio del cursor (`_Contado`) en el último intento. El adaptador no se toca.
- **EC1 = LC13** (recomendado): sin `UPDLOCK, HOLDLOCK` sobre `dco`; el applock `SIGRID_REFEXT_46` ya serializa.
  LC15A/LC15B son `L15D`/`L15C` de F-008 importadas. T3 agrupa la base por `ivaide` (`I21` e `i21` son uno).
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

## Ciclo de revisión 1 (commits y fase RED)

Comando de cada RED: `.venv/Scripts/python -m pytest tests/<fichero> -q -p no:cacheprovider`, con el test nuevo y
antes del arreglo. Salida real (líneas `E` y resumen):

| Cambio | Commit | Traza RED |
|---|---|---|
| CR1.1 LC13A con `m.dncide`; dobles con aridad exacta | `c72048e` | `8 failed` · `El doble devuelve 5 columnas y la SQL pide 4: SELECT c.ide, c.cod, c.res, m.obride FROM dbo.con c JOIN dbo.com m ...` |
| CR1.2 `SUBSTRING` en LC14/EC2/EC3 | `1ce002c` | `AssertionError: assert 'RIGHT(' not in 'SELECT MAX(...) NOT LIKE ?'` |
| CR1.3 `precio_neto_sin_dto` (oferta, con `indice` y `necesidad`) | `db96dec` | `ValidationError ... Value error, Sin dto, precio_neto (si viene) es el precio.` (el modelo lo cortaba como 400) |
| CR1.4 ente solo de la empresa | `194be02` | `assert [(0, 'ente_no..._encontrado')] == ...` · `Right contains one more item: (2, 'ente_no_encontrado')` |
| CR1.5 `entres` con `con.res` (M117) | `7b0b75b` | `25 failed` · `El doble devuelve 6 columnas y la SQL pide 5: SELECT ide, tip, emp, fecbaj, cod FROM dbo.con ...` |
| CR1.6 traza R8c | `12b042a` | `KeyError: 'duracion_trabajo_ms'` · `assert (100.0 == 500.0)` · `2 failed` |
| CR1.7 `progress/current.md` | `426440d` | (documental) |
| Rec. EC1 sin bloqueo; L15 importadas | `1433117` | `assert 'SELECT TOP (...RDER BY d.ide' == ...` (EC1 aún con `WITH (UPDLOCK, HOLDLOCK)`) |
| Rec. T3 por `ivaide` | `d64094a` | `ComparativoError: 1 oferta(s) no validas` (T3 con 0,00 + 0,00 en vez de 0,01); `1 failed` |

CR1.1 no destapó más lecturas mal emparejadas: con la aridad comprobada en todos los dobles, solo LC13A fallaba;
CR1.5 la volvió a usar como red al añadir `res`. `verificacion_manual.md` §3.3 reescrita (CR1.6): fijo = transacción −
trabajo; por `INSERT` = trabajo / `sentencias_insert` (cota alta); al tope ≈ 53 `INSERT` (design §5). V9 quitada.
`azure-apps/sigrid_api.md` §8.12: commit aparte **`96f023e`** (sin push): `precio_neto_sin_dto`, `regla`, el 400 sin
`codigo` de R2, ente de la empresa, `entres` (M117), T3 por `ivaide` y qué incluye cada cifra de la traza. El
`git pull --rebase` no pudo correr porque `azure-apps` tiene un cambio ajeno sin commit en `postventa_incidencias.md`
(no lo toqué); un `git fetch` confirmó `origin/main` sin commits nuevos (rama 2 por delante, 0 por detrás), así que
el rebase no tenía nada que traer. **Al hacer push, el humano hace antes `pull`** (ese cambio ajeno sigue sin commit).

**Para T18-T19 (anotado, sin tocar):** `bantipide` de un `ref` (UI 1 en M83; la API pone 0 según la spec);
`actividad` sin filtrar por `numemp`; el primer `INSERT` multifila con `text`/`image` que mezcla `NULL` y valor
entre filas (`dirdir1` de `ref` y `prv`).

## Tests por requisito

- `test_f020_statements.py` (153): T0 contra el JSON; R9b, R9c, R10, R12b-c, R14-R17 (todos los fallos juntos,
  avisos), R2, R12, R19-R21, R24 (M94, `I21RCC`, un céntimo en cada regla), R8b (29/14/110 filas), R12d, R18, R22-R29
  (cada fila con su lista blanca y lo no nombrado al vacío de su tipo según el JSON), R32 y T3 (cada sentencia: guardia
  de bases, solo `?`, sin literales, sin `UPDATE`/`DELETE`/tablas de R32, `MAX` con bloqueo).
- `test_f020_use_case.py` (53): R3, R4-R8, R9-R12c, R31 (idempotente y seis diferencias), R14-R17 y R20 por el caso
  de uso, D23, R36 (traza sin textos, nombres, CIF ni importes).
- `test_f020_transaccion.py` (25): R30 (todo en una), orden de applocks y sentencias, R8b con 40 líneas (29 + 11),
  R18-R25 (enlaces y valores tal cual), R12d, R31 dentro, reintento y `colision_de_clave`, R33 (diez relecturas que no
  cuadran revierten), R8c, R32.
- `test_f020_route.py` (14): R1, R2, R35 sin eco, R4 (ninguna otra llave abre), commit, R35, R36.
- `test_f020_models.py` (46) y `test_f020_settings.py` (6); `test_f020_mutacion.py` (26), de la campaña (T15).

## Salida de `init.sh`

**Pasada de campaña:** verde a la primera sobre `1112163`: `6511 passed, 47 skipped in 1044.03s`; cobertura 100 % de 1.030.
**Ciclo 1:** verde sobre `3250038`: `6485 passed, 47 skipped in 1891.90s`; cobertura 100 % de 1.031 líneas cambiadas.
**Primera pasada:** verde sobre `9e49e75`: `6479 passed, 47 skipped in 2250.11s`; cobertura 100 % de 1.005 líneas.
En las tres, `PUERTA CARRIL` y `CAPA E2E` N/A; ruff, 113 avisos de deuda previa (los ficheros de F-020, limpios).

## Verificaciones MANUAL pendientes

- **T18** (humano): despliegue con la llave cerrada y previas de `verificacion_manual.md` §0-§2.
- **T19** (humano, con autorización expresa): una grabación fuera de horas, relecturas M80-M84 y M96, extrapolación de §3.3
  (si al tope pasa de 5 s, bajar topes), V8 en el escritorio, reintento idempotente y en conflicto, anulación.
- **Push** de la rama y de `azure-apps` (`19062db`, `96f023e`): lo hace el humano (`pull` y luego `push` en `azure-apps`).

## Fuera de alcance

Añadir ofertas después, ADEF (D20 (b)), UTE, firmas y procesos (F-024), contrato (F-021), DNC, recargos (`dcorec`).

## CR2 de la pasada de evidencias: cota de magnitud (2026-11-28, opción (a) del humano)

- **Qué:** `MAXIMO_MAGNITUD = 10**12` y `le=` en `cantidad`, `precio_referencia`, `precio`, `precio_neto`, `importe`,
  `cuota_iva` y los cuatro totales (`ee4b7a2`); por encima, 400 «Solicitud invalida.» (R1). Enmienda R24c y nota en
  `design.md` (`bad175f`); `azure-apps` §8.12 `f197953` (`pull --rebase` al día, sin push). Sin reglas de negocio.
- **RED** (`pytest tests/test_f020_cota.py -q`, con la constante y sin `le=`): `11 failed, 2 passed` · el reproductor
  del anexo §E bis por la ruta, `AssertionError: assert ((500, 'Error ...comparativo.') == (400, 'Solicitud invalida.')`
  · 10 × `Failed: DID NOT RAISE ValidationError` (un centimo por encima de la cota en cada campo). Verde después.
- **La garantía, con las cuentas:** en `fallos_de_cuadre` todo es exacto con precisión 60 salvo `importe / can`. Las
  multiplicaciones caben: `can` ≤ 19 cifras significativas (≤ 10^12, 6 decimales), `precio` ≤ 17 (`repr` de un float),
  `1 − dto/100` ≤ 5, neto ≤ 23 → ≤ 41 cifras. El cociente mayor es 10^12 / 0,000001 = 10^18: 19 cifras enteras, y su
  `quantize(1E-10)` pide 29 ≤ 60 (antes, sin cota, ≥ 61 desde 5e44). No hace falta acotar más la `cantidad`: el modelo
  ya la deja en ≤ 6 decimales y `can` 0 no divide. Test `test_f020_cr2_ninguna_entrada_admitida_hace_lanzar_al_cuadre`
  (todo en su extremo) y diferencial de bordes (`borde_cota.py`): 60.000 cuadres con 10^12, 0, 0,000001, netos de 10
  decimales, `dto` 0,01/99,99 y el float mínimo: **el original no lanza nunca y el mutante :213 da lo mismo (0
  diferencias)**. Doble redondeo (60 frente a 61 cifras antes del `quantize` HALF_UP): solo cambiaría el resultado
  si el cociente `q = (importe·100)·10^4 / (can·10^6)` cayese a menos de 10^-41 (media unidad de la cifra 60) de un
  medio paso de 10^-10; con numerador entero y divisor ≤ 10^18, la distancia es 0 (empate de ≤ 30 cifras, exacto en
  las dos) o ≥ 1/(2·10^10·10^18) = 5·10^-29. Así que :213 es equivalente **dentro de la cota**.

## Pasada de campaña (T15)

Detalle completo en `progress/mutacion_F-020.md`; scripts y trazas en el scratchpad (`mut020/`).

- **Intentos sin veredicto:** 4 workers (`exit 3`: la base, ~1.890 s sola, no cupo en 2.400 s); 2 workers con
  selección (matada por falta de memoria al medir el mapa). Sin mutantes aplicados en ninguno.
- **Pasada 1** (`0e1ebb1`, `--workers 1 --con-seleccion --timeout 2400`, 35,1 GB libres): 205 evaluados, **169
  muertos, 33 supervivientes, 3 timeouts**, 76.371 s (372,5 s por mutante). Los 36 se reprodujeron a mano (exit 0;
  ningún `exit 5` ni `INDETERMINADO`). Cierre: **31 con test nuevo** (`tests/test_f020_mutacion.py`, `ca76c80`; RED
  de cada uno: `1 failed` con el mutante), **2 por código muerto quitado** (`ff07820`) y **3 equivalentes**.
- **Pasada 2** (`ff07820`, `--incremental`, que cayó a campaña completa por tocar producción; 30,8 GB libres): 203
  evaluados, **196 muertos, 7 supervivientes, 0 timeouts**, 35.379 s (174,3 s por mutante; base 1.152,7 s; mapa
  1.696,4 s). Reproducidos a mano los 7: **3 con test nuevo** (`2cdb683`) y **4 equivalentes medidos**.
- **Código de producción tocado en la campaña** (`ff07820`): fuera el parámetro `bloquear` de
  `ComparativoStatements.idempotencia` (EC1 = LC13 desde CR1.r1: el ternario era muerto) y la clave `ide` del dict
  de entes del caso de uso (nadie la leía). Sin cambio de comportamiento: los 321 tests de F-020, en verde.
- **Doble endurecido** (`2cdb683`): desde CR1.r1 renombraba a `tx_` toda lectura de fuera y tapaba un `MAX` sin
  bloqueo dentro (pasada 2, use case :563); ahora dentro solo admite las de la idempotencia (EC1 = LC13, LC13A-C).
- **Equivalentes, que decide el humano** (nivel `critico`): statements :522 (`iva is None` → `not iva`: el valor es
  siempre una tupla de dos), use case :402 (`empleado is not None` → truthy: el modelo rechaza `""` y blancos), use
  case :558 (`idempotente is not None` → truthy: `BaseModel` sin `__bool__`) y models :89 (`max(0` → `max(1`:
  diferencial de 600.009 valores × 3 topes, 0 diferencias). **Statements :213 (`prec` 60 → 61) NO era equivalente**
  (CR1 de la revisión de evidencias: 500 con `importe` 5e44 y `cantidad` 0,000001); lo cierra la cota de CR2, abajo.
- **Para la pasada de evidencias:** RM1, SHA medido `ff07820` (después, solo tests: `2cdb683`, `166e5c0`). RM6 a
  mano (`rm6.py`, 8 mutantes): mueren los de `ivaides.get(...) if ivaides`, la guarda `precio_neto is not None`,
  `inserts`/`sentencias` de `_Contado`; `cons[ide]["res"] or ""` y quitar `dto is None` sobrevivían y los matan dos
  tests nuevos (`166e5c0`; RED `assert [(None, None)] == [('', '')]` y `ComparativoError: 1 oferta(s) no validas`).
  RM7: el orden lo atan `test_f020_r7_orden_de_lecturas_*` y `test_f020_r31_*` (`test_f020_use_case.py`),
  `test_f020_design7_orden_de_las_sentencias` (`tx_idempotencia` primero, relectura tras el último `INSERT`) y
  `test_f020_r4_*` en `test_f020_route.py`; no los he bajado de sitio uno a uno (lo deja el reviewer).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests de F-020 | 297 pasan en los seis ficheros (statements 153, use_case 53, models 46, transaccion 25, route 14, settings 6) |
| Cobertura de lo nuevo (medida con `coverage --branch`) | 100 % de líneas y ramas de los tres módulos nuevos |
| Suite completa e `init.sh` | campaña: 6511 passed, 1044,03 s, cobertura 100 % (1030/1030); ciclo 1: 6485 passed, 47 skipped, 1891,90 s; verde; cobertura de líneas cambiadas 100 % (1031/1031) |
| Mutación | pasada 2 (`ff07820`): 196/203 muertos, 7 supervivientes (3 con test nuevo, 4 equivalentes medidos); pasada 1: 169/205, 33 + 3 timeouts, todos cerrados (31 test, 2 muerto, 3 equivalentes). Equivalentes, para el humano |
| Capa e2e | N/A: sin requisitos `(capa: e2e)` en la spec |
