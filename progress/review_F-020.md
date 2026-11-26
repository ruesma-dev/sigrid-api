<!-- progress/review_F-020.md -->
Revisión incremental desde `674b33e` (pasada 2, principal) · delta `c72048e`..`27eea2c` (13 ficheros, +316/−111)

**F-020 · Veredicto: APPROVED** (ciclo 2 de 2). SHA aprobado: **`27eea2c`**. La pasada de evidencias revisa desde aquí.

Pasada 1 (`b57a5ae`..`ef90dcf`): CHANGES_REQUESTED con siete cambios y cuatro recomendados; lo demás quedó dado por bueno
y no se relee, salvo lo que el delta toca (abajo, «Lo que el delta no invalida»).

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (sin `rigor.local.json`; el delta no la toca). Exige
fase RED, cobertura ≥ 90 % de lo cambiado, mutación exigida (uno por línea, 60 % en [100, 300], cero supervivientes sin
OK del humano), e2e informativa y `MANUAL (humano)` con su comando.

**`ARNES_SIN_CACHE=1 bash harness/init.sh`: VERDE** (exit 0) sobre `27eea2c`, una sola ejecución: `6485 passed, 47 skipped`
en 29 min 58 s (con carga de otra carpeta), `PUERTA COBERTURA` 100 % de 1.031 líneas (umbral 90 %), TAMAÑO, CARRIL y
`CAPA E2E: N/A` en `[OK]`, «ENTORNO LISTO». El test inestable de F-059 pasó esta vez: no hizo falta repetir.

## Cambios requeridos del ciclo 1, comprobados en el código (no en el informe)

| # | Qué pedí | Qué hay ahora | Juicio |
|---|---|---|---|
| 1 | LC13A con `dnc.ide`; dobles con aridad | `LC13A` = `c.ide, c.cod, c.res, m.obride, m.dncide` (5 col.; el caso de uso lee `[4]`). `tests/f020_dobles.py`: `aridad(sql)` (comas de primer nivel antes del `FROM`) y `_con_aridad` con `assert` en **los dos** caminos de lectura: `Repositorio.execute_read_query` y `Cursor.execute` (que sirve `fetchall` y `fetchone`); `responder` sin nombre conocido da `AttributeError` | ✓ **Real y no saltable**: lo **reproduje** quitando en proceso `m.dncide` (8 rojos con el `assert`) y `res` de LC9 (47 rojos). Las 30 SELECT constantes de `ComparativoStatements` dan la aridad correcta (sin subconsultas ni `*`; `COUNT(*)` = 1). El override `Truncado` de `test_f020_route.py` llama a `super()` y también pasa por él |
| 2 | `SUBSTRING` en vez de `RIGHT` | LC14 = LC15 y EC2 = EC3: `SUBSTRING(cod, LEN(?) + 1, 40)` en el `MAX` y en el `NOT LIKE`; sin `RIGHT(` | ✓ Nunca da longitud negativa; 40 ≥ `con.cod` (24, `sigrid_tablas.md`). Los 9 `?` y su orden en `max_cod` no cambian |
| 3 | `precio_neto_sin_dto` como fallo de oferta | `validar_ofertas` lo emite con `indice` y `necesidad`; en `CODIGOS_OFERTA`; el modelo ya no lo corta (`_neto_y_dto` solo exige neto con `dto`); §8.12 lo cita (`azure-apps` `96f023e`) | ✓ Es R19 al pie de la letra; también en la previa |
| 4 | V9 (`emp` 0) | `c["emp"] == emp` (`create_comparativo_use_case.py:446`); V9 fuera de `verificacion_manual.md`; §8.12 «de la empresa» | ✓ Es R20 tal cual. M116 (líder, 8.108 ofertas de 2026: ningún ente con `emp` 0) confirma que no hacía falta relajarla |
| 5 | `entres` según la medida | LC9 lee `res`; `_fichas`: `entres` = `raz` de la ficha si no está vacía (tras `strip`), si no `con.res` del ente (`None` → `''`); `diremp1` = `entres` | ✓ **Desviación de R25 aceptada** (abajo) |
| 6 | Traza R8c útil para T19 | `_Contado` envuelve el cursor dentro de `work` y cuenta **todas** las sentencias (EC1, `MAX`, `max_ide`, `INSERT`, relecturas) e `INSERT` aparte; `duracion_trabajo_ms` de tras los applocks a antes del COMMIT (el repositorio llama a `work` con los applocks tomados); `duracion_transaccion_ms` sigue siendo la cota superior. §3.3 reescrita; §8.12 dice qué incluye cada cifra | ✓ El test ata `sentencias` a lo que ejecutó el doble (23 = `len(repo.sentencias)`, 7 `INSERT`) |
| 7 | `current.md` | MANUAL T18-T19 apuntan a `verificacion_manual.md` §0-§3; V9 fuera | ✓ con una observación (abajo) |

**Recomendados:** EC1 = LC13, sin `UPDLOCK, HOLDLOCK` (comentado: corre bajo `SIGRID_REFEXT_46`) ✓ · LC15A/LC15B **son**
L15D/L15C de F-008 (test con `is`) ✓ · T3 agrupa por `ivaide` (`ide_de_iva` de `validar_ofertas`; `tasa_de` por grupo;
`I21`/`i21` = un solo redondeo) ✓ · `LIKE ... ESCAPE` no aplicado y anotado para decidirlo con la duración de T19:
aceptable (era recomendado; con el applock de serie el `HOLDLOCK` amplio solo frena, no rompe).

## Desviación nueva: R25, `entres` (CR1.5). Juicio: aceptable

R25 dice «de la ficha del ente `entres` … `diremp1`»; el código añade la caída a `con.res` cuando la `raz` está vacía.
**La medida la respalda de sobra** (M117, solo lectura, 8.108 ofertas de 2026):

- `prv`: `entres` = `raz` en el 99,1 % (`raz` nunca vacía); `con.res` solo daría el 86 %.
- `ref`: `raz` vacía en 4.076 de 4.712 y ahí `entres` = `con.res`; con `raz`, `entres` = `raz` en 620 de 636. La regla
  reproduce ~98,5 %; solo `raz` dejaría vacío el 87 % de las ofertas de `ref`, ficticios incluidos, que el datamart
  reconoce y nombra por `dco.entres` (`08_comparativos.sql:84,123`). `diremp1` = `entres` en el 100 % de los dos.
- No es un cálculo ni una elección de negocio: es copiar lo que copia la UI de los registros del ente (D13 (a), decisión
  del humano), igual que `entcod` ya sale del `con` del ente. Longitudes: `con.res`, `prv.raz`, `ref.raz`, `dco.entres`
  y `dco.diremp1` son todos texto de 128 (`sigrid_tablas.md`): sin truncado posible.
- **Para el humano (en el resumen de la spec al cerrar):** enmendar R25 y design §6 (v5) con esta regla y M117. Hoy
  solo la dicen §8.12 de `sigrid_api.md` y el informe del implementer.

## Lo que el delta no invalida

- `work` → `_trabajo`: mismo orden EC1 → EC2-EC8 → `INSERT` → relectura (R33) → vuelta (COMMIT); el `timeout` se pone
  en el cursor real. Las RM7 de abajo siguen valiendo tal cual.
- Sin tocar en el delta: `function_app.py`, `config/`, `infrastructure/` (incluido `security/`), `docs/`, `CLAUDE.md`.
- `azure-apps` `96f023e`: solo `sigrid_api.md`, commit aparte, sin push. `main` va 4 por delante: `19062db` y `96f023e`
  son de F-020; `e09fd49` (F-084) y `71aab54` (F-064) son de otros. El humano hace `pull` antes del `push`.
- Fase RED del ciclo: una traza real por cambio en el informe (§«Ciclo de revisión 1»); cotejé tres con sus salidas en
  el scratchpad (`8 failed` de CR1.1, igual que mi reproducción; `25 failed` de CR1.5; `KeyError` de CR1.6).

## Observaciones (no bloquean)

- **`progress/current.md`:** el título y el «Prompt para retomar» dicen `in_progress` (tras CHANGES_REQUESTED), y
  `features.json` dice `in_review` desde `27eea2c`, el commit del líder que no lo tocó. C2 mira que describa solo la
  sesión activa, y lo hace; el líder lo pone al día en el próximo cambio de estado.
- **§3.3 es una cota alta:** `por_insert` = trabajo / `INSERT` carga las ~16 lecturas fijas a los `INSERT`. Con una
  grabación pequeña puede sobrestimar el tope (la alarma solo haría bajar los topes, el lado seguro). Si `al_tope` sale
  justo por encima de 5 s, conviene restar antes las lecturas.
- `duracion_trabajo_ms` y los contadores son del **último** intento (ante colisión se sobrescriben). Está dicho en §3.3 y
  en §8.12.
- Siguen abiertos para T18-T19 (del ciclo 1, anotados por el implementer): `bantipide` de un `ref`; `actividad` sin
  `numemp`; primer `INSERT` multifila con `text`/`image` que mezcla `NULL` y valor.

## Checkpoints (estado tras la pasada 2)

- **C1** [x] init.sh entero y sin caché en verde · [x] ficheros previstos. **C2** [x] una activa · [x] prioridad · [x] rama `feature/F-020-alta-comparativo`
  · [x] `current.md` de la sesión activa (título desfasado: observación) · [x] `history.md`.
- **C3** [x] hexagonal (el delta no cruza capas) · [x] primera línea · [x] sin prints, TODOs, secretos ni dependencias ·
  [x] SQL con `?`, sin literales de valor (la excepción del test es `LEN(?) + 1, 40`, estructural) · [x] lo demás, como
  en la pasada 1. **C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** [x]. **C3 quater** [x] (`96f023e`).
- **C4** [x] trazabilidad (tabla) · [x] sin red ni BBDD · [x] MANUAL T18-T19 en `current.md` con su comando
  (`verificacion_manual.md` §0-§3) · [x] **dobles fieles**: aridad comprobada por `assert` en cada lectura; métodos y
  firmas, como en la pasada 1.
- **C4 bis** [x] rigor declarado · [x] fase RED (T1-T13 en la pasada 1; CR1.1-CR1.6 y recomendados ahora) · [x]
  cobertura: `PUERTA COBERTURA` 100 % de 1.031 líneas · **pendiente: pasada de evidencias**: mutación (totales, recálculo o
  reejecución, coste por mutante, cabecera válida), RM1-RM7 y supervivientes · capa e2e N/A: `CAPA E2E: N/A` y ningún
  requisito `(capa: e2e)`.
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`. **C5** [x] un commit `F-020 CR1.n` por cambio · [x] árbol
  limpio · [x] `features.json` · `tasks.md`: T15 (mutación) y T20 por fase; T18-T19 MANUAL tras el despliegue.

## Para el reviewer de evidencias (tras la campaña, desde `27eea2c`)

RM7 (orden como requisito central): bajar un paso cada puerta y exigir rojo con tests de F-020 — R4 en la ruta antes del
caso de uso; R6/R8 antes de la primera lectura; R9c antes de LC2; LC13 antes de leer líneas y ofertas; EC1 antes de
EC2/`INSERT`; relectura (R33) antes de volver de `work`. Más RM1 (SHA = `27eea2c` o posterior sin tocar el alcance),
RM2, RM5 (uno) y **RM6** en lo nuevo: la caída `cons[ide]["res"] or ""`, `ivaides.get(...) if ivaides else` y la guarda
`precio.precio_neto is not None` de `precio_neto_sin_dto`. Mutantes que deben morir: `inserts += …startswith("INSERT ")`
y `sentencias += 1` de `_Contado` (los ata `test_f020_r8c_*`).

## Cobertura: requisito → test (nombres `test_f020_<r>_*`; todos PASAN en el init.sh de arriba)

| Requisitos | Tests |
|---|---|
| R1, R2, R13, R19, R24 (formato), R34, R35 | `test_f020_models.py` (R19: el modelo ya admite el neto distinto) y `test_f020_route.py` |
| R3-R8, R37 | `test_f020_use_case.py`, `test_f020_route.py` (`r4_*`), `test_f020_settings.py` |
| R8b, R30, R32, R33 | `test_f020_statements.py` (`r8b_*`, `r32_*`, `cr1_2_*`), `test_f020_transaccion.py` (`r30_*`, `r32_*`, `r33_*`) |
| R8c | `test_f020_transaccion.py` (`r8c_duracion_y_sentencias_en_la_traza`, `r8c_duracion_tambien_si_falla`) |
| R9-R12d | `test_f020_statements.py` y `test_f020_use_case.py` (sin cambios en el delta) |
| R14-R17, R21 | `test_f020_statements.py`, `test_f020_use_case.py` |
| R19 (`precio_neto_sin_dto`) | `test_f020_statements.py::test_f020_cr1_3_r19_precio_neto_sin_dto_distinto_del_precio` |
| R20 | `test_f020_use_case.py::test_f020_r20_ente_de_otra_empresa_o_sin_ficha` (`emp` 0, otra empresa, sin ficha) |
| R18, R22-R29 | `test_f020_statements.py`, `test_f020_transaccion.py::test_f020_cr1_5_entres_es_la_razon_de_la_ficha_o_el_res_del_ente` (R25) |
| R24 (cuadre) | `test_f020_statements.py` (`r24_*` ×14 y `cr1_recomendado_t3_agrupa_por_ivaide_*`) |
| R31 | `test_f020_use_case.py` (`r31_*` ×5), `test_f020_transaccion.py` (`r31_*`): ya no es verde falso (aridad) |
| R36 | `test_f020_use_case.py` (`r36_*`), `test_f020_route.py` (`r36_*`); las cifras nuevas de la traza no llevan datos |
| R38 | Sin test: revisado a mano (§8.12 de `96f023e` y `verificacion_manual.md` §1 y §3.3) |

## Automejora (propuesta, no aplicada)

- **C4 (dobles), para `arnes-base`:** «(d) un doble que contesta por SQL devuelve exactamente las columnas que selecciona
  la sentencia, con `assert`». Aquí ya existe (`aridad`) y cazó un 500 real; falta la regla general.
- **leader.md:** el commit que cambia el `status` en `features.json` actualiza en el mismo commit el título de
  `current.md` (el desfase del cambio 7 volvió por el commit de estado).
- **reviewer.md:** cruzar con la SQL del código la columna de origen que mide cada `Mxx` (caso `entres`).
