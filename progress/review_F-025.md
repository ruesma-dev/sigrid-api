<!-- progress/review_F-025.md -->
Revisión de evidencias desde `7b76135` (SHA aprobado por la principal) hasta `4e9dff7`

# F-025 · Revisión de evidencias

- **Veredicto: APPROVED** (pasada de evidencias). Queda para el humano, en la PARADA 2, la **aceptación escrita de los 4
  equivalentes** y del extra `:1788` (C4 bis, `critico`): mi juicio, abajo, es que los cinco lo son.
- **Principal:** APPROVED sobre `7b76135` (ciclo 2 de 2), sin cambios pedidos; su texto entero, en
  `git show eecb5bd:progress/review_F-025.md`, y el detalle del código en [`review_F-025_principal.md`](review_F-025_principal.md).
- **Nivel:** `critico`, declarado en `harness/features.json`; sin `harness/rigor.local.json`. Regla de `harness/rigor.json`:
  uno por línea, 60 % de los candidatos acotado a [100, 300], semilla 20261030, cero supervivientes sin justificar.
- **Lo que no he hecho:** editar código o tests; tocar Sigrid, la API desplegada, el `.env` o el árbol principal; push.
  Todos los mutantes a mano, en **copias desechables** (`git archive 4e9dff7`) del scratchpad y no en el worktree,
  porque `init.sh` corría a la vez en él; el worktree siguió limpio (`git status` vacío) hasta este informe.

## El delta desde el APPROVED: un test y papeleo

`git diff eecb5bd..4e9dff7 --stat`: `tests/test_f025_statements.py` (+8, un test), `progress/mutacion_F-025.{md,json}`,
`impl_F-025.md`, `current.md` y `tasks.md` (T12 y T16 `[x]`). **Vacío** sobre `application/`, `domain/`, `function_app.py`,
`infrastructure/`, `config/` e `interface_adapters/`: nada invalida lo aprobado. Commits `F-025 T12:` (`db74ead`, `4e9dff7`).

## Campaña: totales recalculados de forma independiente

- **Alcance** (`harness.alcance.alcance_de_feature`, base `dev`): 4 ficheros, **196 líneas** (110 + 69 + 10 + 7), diff
  `73d7529..rama`: coincide fila a fila. Las «50 líneas» son las **ejecutables** que mide la cobertura; las 196, las del
  diff entero (comentarios, docstrings y firmas incluidos).
- **Mutantes** (`generar_mutantes`): **58** (17 + 38 + 3 + 0), en **23 líneas distintas**. `seleccionar` con la regla del
  nivel y la semilla: **C = 23, tope = 100** (el suelo), 23 ≤ 100 → **campaña completa**, sin sorteo; los 23 coinciden uno
  a uno (fichero, línea, columna, operador) con `evaluados` del JSON. Son 23 porque solo 23 líneas del diff dan mutantes.
- **`function_app.py`, 0 mutantes:** control sin exclusión de alcance, el fichero entero da **68** (el generador
  funciona); las líneas en alcance, 222-228, son texto del docstring de `sigrid_albaran`. Cero legítimo.
- **MD ↔ JSON:** SHA, nivel, semilla, 58/23, regla y veredictos (18 muertos, 5 supervivientes) cuadran.
- **Validez:** sin «⚠ CAMPAÑA NO VÁLIDA»; «Sin veredicto (base rota)» 0; línea base corrida (1199,2 s, en verde);
  1 worker; timeout 3600 a mano (≥ suelo 120); 0 timeouts, 0 indeterminados, 0 PODADOS. Selección **degradada a suite
  entera** (el mapa bajo coverage salió con código 1): más cara, no menos fiable; por eso rejuzgo los muertos abajo.
- **RM1:** medida sobre `96dbddf`; desde ahí solo `db74ead` (un test) y papeleo: el alcance medido es el revisado.
- **RM2:** 23 × 472,6 = 10 870 s = «Tiempo total» ✓. «Media juzgada con la suite entera» 335,8 s frente a base 1199,2 s
  (W = 1): 28 %, lejos de la décima parte, y cuadra con 5 supervivientes a suite completa (~6000 s) y 18 muertos que
  `-x` aborta (~96 s cada uno). Coste por mutante ≫ 1 s. Campaña > 60 s: **no la reejecuto entera**; en su lugar, el
  rejuicio de los 23 de la sección siguiente, más fuerte que el recálculo puro.

## Rejuicio de los 23 en copia (RM4), solo con los tests de F-025 y afines

Tests: `test_f007_*`, `test_f008_naturaleza_albaran`, `test_f009_*`, `test_f015_*`, `test_f016_*`, `test_f018_*`,
`test_f025_*` (**1891**; base en verde, 19,7 s). Cada mutante regenerado con `generar_mutantes`, aplicado con
`aplicar_mutante`, suite acotada **sin `-x`**, restaurado (`scratchpad/rejuzgar.py`).

- **Los 18 muertos lo están de verdad**, y **ninguno por un `test_f059_*`** (fuera del conjunto; cero en los fallos):
  de 1 a 85 fallos cada uno, todos de tests de F-025/F-007/F-009 que miran lo mutado. Ejemplos: `TIP_IVA` 23→24, 30
  (`test_f025_r21_l18_lee_el_catalogo…`); `max_length` 24→25, 1 (`test_f025_r1_iva_no_valido_da_400_sin_codigo[25]`);
  `:1780` `and`→`or`, 1 (`test_f025_r6_vinculada_con_el_iva_de_su_ctrpro_sin_aviso`); `:1663` sin el `not`, 85.
- **RM3:** ningún mutante que juzgo equivalente sale muerto; los 4 sobreviven también aquí (1891 passed).
- **Superviviente 1** (`statements:768`, mensaje del `assert`): con `db74ead`, **1 failed** (el test nuevo). Cerrado.

## Los 4 equivalentes, uno por uno (RM5: reproducidos los cuatro, no solo uno)

Cada uno, aplicado en copia con la suite acotada: **1891 passed**. Busqué entrada que los distinga:

- **2 (`use_case:348`), 4 (`:1398`), 5 (`:1600`): `linea.iva is not None` → `linea.iva`.** Solo se separan si llega un
  `iva` falso que no sea `None`, o sea `""`. Contra `LineaAlbaranIn` (Python y `model_validate_json`): `""`, `" "`, `"\t"`,
  `"\xa0"`, `" "`, `"　"`, `"\x1c"`, `"\x85"`, `" "` → **rechazados** (el `before` recorta con `str.strip()`,
  que quita el espacio Unicode, y `min_length=1` mide después); `"​"`, `"﻿"`, `"\x00"`, `"0"`, `"᠎"` →
  aceptados pero **verdaderos** (longitud 1): igual en los dos. Una subclase de `str` con `__bool__` falso sale como `str`
  puro. `strict=True` deja fuera números y booleanos. Rutas: el clásico (`AddPurchaseAlbaranRequest`) y `albaran-directo`
  (`AddDirectAlbaranRequest`) no pasan por este caso de uso; solo la proforma construye `AlbaranCompraRequest` fuera de
  la ruta (`proforma_statements.py:703-705`, sin `iva` → `None`) y `create_proforma_use_case.py:309` la revalida con
  `model_validate(model_dump())`. Ningún `model_construct`, `model_copy` ni asignación a `LineaAlbaranIn.iva` en
  producción: el `.iva =` de `:946` y `:1675` es la `_Linea` interna (su `iva` es la tasa), que ni `:348`, ni `:1398`
  (`lineas = request.lineas`), ni `:1600` reciben. **Equivalentes demostrados**: a diferencia de F-020, no hay entrada
  válida para el modelo que los separe.
- **3 (`use_case:944`): `iva is not None` → `iva`**, sobre lo que devuelve `_Catalogo.resolver_iva` (`:1597-1608`), único
  de la clase (el de `factura_lineas.py` es de otro caso de uso; `_Catalogo` no tiene subclases): tres caminos, `return
  None`, `raise _FalloDeLinea` y `return (int, float)`, tupla de 2, verdadera aunque valga `(0, 0.0)`. **Equivalente.**
- **Extra `:1788` (`extend` → `avisos[:0] =`), fuera de la muestra:** lo comparto: `linea.avisos` solo se llena antes en
  `_plantilla_de_linea` (`:1700`, `:1711`), que no corre para una vinculada (filtro de `:1659`); la `del_contrato` lleva
  `ctrpro=None` (`:1569`) y `_avisos_de_contrato` la salta. Equivalente; a mano, también pide aceptación del humano.

## El test nuevo (`db74ead`)

`test_f025_r10_un_origen_de_una_columna_que_no_existe_se_rechaza_con_su_nombre` llama a `_origenes_dcapro` con una
columna inventada y exige `AssertionError` **con su nombre**. Comprueba un comportamiento real de la guarda (una errata
del inventario no se pierde en silencio y se nombra), no el texto del mutante: cualquier rotura del mensaje cae. Pero
ata el contrato a `assert`: con `python -O` el test **falla** (medido en copia: 1 failed, 29 passed) y la guarda
desaparece. Ni la suite ni la Function App usan `-O`, y los valores de `ORIGEN_DCAPRO_*` los vigilan los tests de
filas: no bloquea. **R-e** abajo.

## RM6 y RM7

- **RM6:** N/A justificado: ningún mutante se mató quitando código; el delta no toca producción.
- **RM7** (aplica: R2 y R3 protegen un orden, «L18 e `iva_no_valido` antes de la transacción»): en copia, bajé la puerta
  un paso, **`_resolver_lineas` dentro de `work`**, tras `run_in_write_transaction`, único colaborador que precede
  (`scratchpad/rm7.py`). Solo con `tests/test_f025_*.py`: **17 failed, 120 passed**, entre ellos
  `test_f025_r2_l18_fuera_de_la_transaccion` y `test_f025_r3_con_commit_no_llega_a_la_transaccion`. La feature ve su
  orden por sí misma.

## `ARNES_SIN_CACHE=1 bash harness/init.sh` (worktree, tal cual, una vez, sobre `4e9dff7`)

**Exit 0, «ENTORNO LISTO»**, ningún `[KO]`: `[OK] Existe .env`; **6326 passed, 47 skipped**, 1 warning, 832,29 s, ningún
`test_f059_*` caído (con mi rejuicio corriendo a la vez); **COBERTURA `[OK]` 100,0 % de 50/50** (umbral 90 %, `critico`);
TAMAÑO `[OK]`; CARRIL y CAPA E2E, N/A con su motivo; ruff, 114 avisos de deuda previa. Cuadra con el implementer
(6326 passed, 47 skipped, 796,45 s).

## C4 bis (lo que dejó pendiente la principal)

- [x] Mutación: informe de la herramienta, totales recalculados (alcance 196; 58 → 23 candidatos = 23 evaluados; tope
  100 por suelo; semilla 20261030); `function_app.py` con control de 68. [x] Todo superviviente reproducido (los 5).
- [x] Muertos comprobados: campaña de 10 870 s (> 60 s), no reejecutada entera; **los 18 rejuzgados** en copia, muertos.
- [x] Coste por mutante coherente (335,8 s a suite entera, W = 1). [x] Sin «CAMPAÑA NO VÁLIDA»; base rota 0.
- [x] RM1, [x] RM2, [x] RM5 (los 4), N/A RM6 (motivo arriba), [x] RM7; RM3 y RM4, aplicados.
- [x] Análisis de los 5 completado, ninguno `PENDIENTE`; [x] declaración de `function_app.py` completada.
- **Pendiente del humano (PARADA 2):** aceptación escrita de los equivalentes 2-5 y del extra `:1788`. No es un cambio
  para el implementer: es la aceptación que `critico` reserva al humano; sin ella, la feature no cierra.
- N/A PODADO: la selección se degradó y no hubo poda. [x] «Evidencias» con workers (1), totales y tiempos.
- N/A capa e2e: ningún requisito `(capa: e2e)` y `CAPA E2E: N/A (sin harness/servicios.json)`; sin `qa-e2e`.
- C1-C5 de la principal, vigentes (el delta no toca producción); C1, con el `init.sh` de arriba; C5, commits
  `F-025 T12:` y `tasks.md` al día (T17-T18 `MANUAL` tras el despliegue).

## Cambios requeridos

Ninguno.

## Recomendados (no bloquean)

- **R-e · `albaran_compra_statements.py:768`:** cambiar el `assert` por `if …: raise ValueError(sorted(…))` (y el test a
  `ValueError`), para que guarda y test no dependan de que nadie arranque con `-O`. Es producción: al cerrar o en otra
  feature, con su test en rojo antes.
- R-c y R-d de la principal (cabecera de `requirements.md`, docstring de `test_f025_compatibilidad.py`), siguen abiertos.

## Automejora (propuesta, no aplicada)

- `reviewer.md`, RM5: en `critico`, si varios equivalentes comparten **el mismo argumento** («el modelo nunca deja pasar
  X»), reproducir uno no basta: hay que atacar el argumento con entradas al modelo (aquí, una batería de espacios Unicode
  y controles, dos minutos). Lo piden F-020 (donde el argumento era falso) y F-025 (donde aguanta).
