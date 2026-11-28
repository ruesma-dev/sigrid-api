<!-- progress/review_F-020_evidencias.md -->
# F-020 · Anexo de la pasada de evidencias (reviewer)

Detalle de `progress/review_F-020.md`. Todo lo mutado a mano se hizo en **copias desechables** del scratchpad
(`git archive HEAD` y `git archive ff07820`; la producción de las dos es byte a byte la del árbol), salvo las dos
reproducciones de equivalentes que pidió el líder en el árbol (restauradas con `git checkout --`; `git status` limpio
después de cada una). Intérprete: `.venv/Scripts/python`; «tests de F-020» = los siete `tests/test_f020_*.py` (323 en
HEAD, 319 en `ff07820`), con `-p no:cacheprovider` y `PYTHONDONTWRITEBYTECODE=1`. Nada contra Sigrid.

## A. Recálculo puro (C4 bis), sin ejecutar la suite

`alcance_de_feature("F-020", base="dev")` + `generar_mutantes` por fichero + `seleccionar` con la regla del nivel
(`_regla_configurada("F-020")` → por línea, 0,6, [100, 300], semilla 20261030):

| Fichero | Líneas | Mutantes |
|---|---|---|
| `application/use_cases/comparativo_statements.py` | 1009 | 247 |
| `application/use_cases/create_comparativo_use_case.py` | 783 | 241 |
| `config/settings.py` | 16 | 4 |
| `domain/models/comparativo_models.py` | 252 | 107 |
| `function_app.py` | 72 | 8 |
| **Total** (origen rama, `73d7529`..rama) | **2132** | **607** → 338 candidatos → **203** |

La muestra recalculada es **idéntica, mutante a mutante** (fichero, línea, columna, operador, original y mutado), a los
203 del estado de la campaña (`mutacion_pasada2.json`, que el implementer movió de `progress/` al scratchpad): 203
comunes, 0 de más, 0 de menos. Estado: `fiable: true`, `criterio: codigo_1`, `sha ff07820…`, 196 muertos y 7
supervivientes. Pasada 1 (`mutacion_pasada1.json`, `0e1ebb1`): 611 → 341 → 205; 169 / 33 / 3 timeouts, como dice el informe.

## B. Coherencia interna de la pasada 2

- 196 + 7 = 203; media 35.379,0 / 203 = 174,3 s (la del informe); serie (1 worker), así que el coste por mutante es 174 s.
- Selección: 167 juzgados por subconjunto + **36** con la suite entera desde el principio. Conté con `ast` los
  mutantes de la muestra en líneas que se ejecutan **al importar** (nivel de módulo o de clase: constantes y `Field`):
  son **exactamente 36**, los que el mapa de coverage no puede atribuir a un test. 36 + 7 revalidados = 43 juicios con
  la suite entera, media 701,3 s (0,61 de la base de 1.152,7 s: RM2 bien). 43 × 701,3 = 30.156 s; con o sin base y
  mapa dentro del total, quedan entre 2.374 y 5.223 s para 167 subconjuntos (14-31 s cada uno, 50,8 tests de media): cuadra.
- Timeout fijo 2.400 s ≥ 2 × base (2.306 s): ningún timeout falso posible en la pasada 2. En la **pasada 1** no: base
  1.510,6 s → el automático habría sido 3.022 s, y el fijo de 2.400 s quedó por debajo; de ahí sus 3 timeouts (todos
  supervivientes en serie: `repro1.txt`), ya cerrados (`:738` y `models :105` con test, `models :89` equivalente).

## C. RM4 sobre los 196 muertos: ¿alguno lo mató la carga?

Solo podían salir muertos «por la carga» los juzgados con la suite entera (34 de importación + los 2 que murieron al
revalidar): un test de tiempos (`test_f059_*`) que cae bajo carga daría código 1. Los de subconjunto, no: ese
subconjunto corrió verde sin mutar justo antes. Para no depender de esa distinción (el estado no guarda el modo ni el
primer test que cae), rejuzgué **los 196** con solo los tests de F-020 (ningún test de tiempos), con `-x`:

- **En HEAD (`1b7765a`, 323 tests):** los 196 salen con **código 1** (7,6 s de media). Primer fichero que cae:
  statements 73, use case 57, transacción 26, `test_f020_mutacion.py` 27, models 8, settings 2, ruta 3.
- **En `ff07820`** (la suite que vio la campaña, 319 tests; producción idéntica byte a byte): los 196 salen también con
  **código 1** (7,4 s de media) y con el mismo reparto de primer fallo (los 27 de `test_f020_mutacion.py` caen con
  los 22 tests que ya traía `ca76c80`): la campaña no necesitó a ningún test de otra feature para matarlos.

Ningún muerto depende de un test de otra feature ni de uno de tiempos.

## D. Supervivientes de la pasada 2, en HEAD

| Mutante | Tests de F-020 en HEAD | Juicio |
|---|---|---|
| statements :213 `prec 60` → `61` | exit 0, 323 passed | **no equivalente** (E1, §E bis) |
| statements :522 `iva is None` → `not iva` | exit 0 | equivalente (E2) |
| use case :558 `idempotente is not None` → `idempotente` | exit 0 | equivalente (E4) |
| use case :563 `bloquear=True` → `False` | exit 1: `test_f020_r30_crea_todo_en_una_transaccion` (el doble estricto de `2cdb683`) | muerto |
| models :89 `max(0` → `max(1` | exit 0 | equivalente (E5) |
| models :158 `strict=True` → `False` | exit 1: `test_f020_t15_totales_estrictos_y_referencia_de_una_letra` | muerto |
| models :189 `min_length=1` → `2` | exit 1: el mismo test | muerto |

Más use case :402 de la pasada 1 (`o.empleado is not None` → `o.empleado`): exit 0 (E3).

## E. Equivalentes: reproducción y demostración

- **A mano en el árbol** (lo pidió el líder): :213 (`sed` sobre la línea, 323 passed, exit 0) y :558 (323 passed,
  exit 0); `git checkout -- <fichero>` y `git status --short` vacío tras cada uno.
- **En la copia**: :522, models :89 y use case :402: exit 0, 323 passed cada uno.
- **RM5 (uno, elegido por mí): :213.** Reejecuté su demostración ejecutable (`dif_precision.py`: 40.000 cuadres
  aleatorios válidos, original contra el mutante construido del fuente): **0 diferencias**. Y una mía, adversaria, sobre
  la única operación inexacta (`importe / can` antes de `quantize(1E-10, ROUND_HALF_UP)`), con cantidades de solo
  factores 2 y 5 para forzar cocientes largos: 986.650 cocientes, **976.351 con más de 60 cifras** (donde 60 y 61 sí
  difieren antes de cuantizar), **0 diferencias** después. Las dos usan importes realistas (≤ 10^7 y ≤ 10^10): el
  doble redondeo no rompe nada; lo que rompe es el **tamaño**, abajo.
- Por qué cada uno es (o no) equivalente: `progress/review_F-020.md` §4.

## E bis. :213 no es equivalente: el borde de magnitud

`quantize(Decimal("1E-10"))` necesita «cifras enteras + 10» dentro de la precisión del contexto; si no caben, lanza
`decimal.InvalidOperation` (atrapada por defecto). El modelo no acota importes (`ge=0`, ≤ 2 decimales) ni cantidades
(`ge=0`, ≤ 6 decimales). Con `importe / cantidad` de 51 cifras enteras, `prec 60` lanza y `prec 61` no.

- En memoria (`borde_prec.py`, mutante construido del fuente como `dif_precision.py`), oferta con `dto` 10,
  `precio_neto` 0,9 y `cantidad` 0,000001: `importe` 5e43 → los dos, 3 fallos; **5e44 → original `InvalidOperation`,
  mutante 3 fallos** (L1, L2, L2); 5e45 → los dos `InvalidOperation`.
- Por la ruta (test desechable en la copia, con `_dependencias`/`_llamar` de `test_f020_route.py` y el doble), la
  misma petición: **original → 500** «Error interno ejecutando sigrid/comparativo.», `details.type` `InvalidOperation`;
  **mutante → 400** `ofertas_no_validas`. R24 pide `totales_no_cuadran` y R35 un 400.
- Sin mutante (`borde_sin_dto.py`, `cantidad` 1): con `dto` y neto que no cuadra, 5e49 → fallos, **5e50 →
  `InvalidOperation`**; sin `dto` y cuadrando, 5e57 → sin fallos (se grabaría), **5e58 → `InvalidOperation`**.

## F. RM7: cada puerta de orden, bajada un paso por colaborador (copia, tests de F-020 sin `-x`)

| Mutación de orden | Resultado | Tests de F-020 que caen (los primeros) |
|---|---|---|
| R4: la llave de la ruta, tras **construir** el caso de uso | rojo, 1 | `test_f020_r4_commit_con_la_llave_cerrada_antes_del_caso_de_uso` |
| R4: la llave, tras **ejecutar** el caso de uso | rojo, 1 | el mismo (`creados == []`) |
| R4-R6, R8 (`_comprobar_guardas`) tras la primera lectura (`usu`) | rojo, 7 | `test_f020_r8_topes_aun_en_previa` ×3, `test_f020_r4_r5_commit_sin_llaves`… |
| R9c (UTE) tras LC2 (obra) | rojo, 4 | `test_f020_r7_orden_de_lecturas_ute_antes_que_la_obra`, `test_f020_r9c_…` ×3 |
| LC13 tras leer las líneas | rojo, 2 | `test_f020_r7_orden_de_lecturas_…`, `test_f020_r31_idempotente_sin_leer_mas` |
| LC13 tras leer las ofertas | rojo, 2 | los mismos |
| EC1 tras EC2-EC8 (`numerar`) | rojo, 1 | `test_f020_design7_orden_de_las_sentencias` |
| EC1 tras los `INSERT` | rojo, 2 | el anterior y `test_f020_r31_idempotencia_dentro_bajo_el_applock` |
| R33: la relectura, tras el COMMIT (fuera de `work`) | rojo, 11 | `test_f020_r33_relectura_que_no_cuadra_revierte` ×10, … |

Ninguna sobrevive y todas las caza un test **de F-020** (solo se corrieron esos). EC1 tras los `MAX` solo la ve la
prueba de orden: semánticamente es inocuo (más bloqueos, mismo resultado), así que es lo esperable.

## G. RM6: las guardas nuevas del ciclo 1, quitadas (copia)

| Guarda quitada | Resultado |
|---|---|
| `cons[ide]["res"] or ""` → `cons[ide]["res"]` (use case `_fichas`) | rojo: `test_f020_t15_rm6_sin_raz_ni_res_entres_vacio` |
| `precio.precio_neto is not None and` (statements, `precio_neto_sin_dto`) | rojo: 67 tests (`test_f020_r20_oferta_valida_…`) |
| `ivaides.get(…) if ivaides else precio.iva` → `precio.iva` | rojo: `test_f020_cr1_recomendado_t3_agrupa_por_ivaide_…` |

Coinciden con `rm6b.txt` del implementer (8 mutantes, todos rojos tras `166e5c0`). Lo que quitó `ff07820` no es una
guarda.

## H. `init.sh` y la campaña de F-025

`python -m harness.mutacion --feature F-025 --estado --raiz …/sigrid-api-F-025`: a las 08:04, «EN CURSO, pid 23412»;
a las 08:20, «Sin campaña» (exit 0) **con el proceso vivo**: `Get-CimInstance Win32_Process` muestra 23412 (`harness.mutacion
--feature F-025 --workers 1`) y su `coverage run` del mapa (pid 29188, desde las 08:03:45); el `.arnes_cache/` de
`sigrid-api-F-025` quedó vacío a las 08:19. A las 08:45, `--estado` sigue en «Sin campaña» y 23412 sigue vivo (el
mapa ya terminó). Por el espíritu de la orden (no competir con una campaña viva) **no lancé `init.sh`**; para un
CHANGES_REQUESTED no hace falta. Además corren a la vez una campaña de `facturas` (F-081, 3 workers) y suites de `partes`.
