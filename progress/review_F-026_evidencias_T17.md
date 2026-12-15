<!-- progress/review_F-026_evidencias_T17.md -->
Revisión de evidencias desde 149ca88 (pasada de evidencias de T17; HEAD revisado `03abf4a`)

# F-026 · Revisión de evidencias (mutación, T17)

**Veredicto: APPROVED**, con una observación de papeleo (O1) que no cambia ningún veredicto de la campaña.

Pasada principal: APPROVED del código en `149ca88` (`progress/review_F-026_ciclo1_codigo.md`), dado por bueno y no releído.

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (estado `in_review`). Exige fase RED, cobertura y
mutación con muestreo (uno por línea, 60 % de los candidatos, [100, 300], semilla 20261030) y cero supervivientes salvo
test nuevo o justificación escrita aceptada por el humano.

**Restricción del encargo:** no se ejecutó `bash harness/init.sh` ni la suite completa (la máquina está cargada). Me
apoyo en el `init.sh` de cierre que consta en `impl_F-026.md` (ver C1). Solo ejecuté `pytest` sobre ficheros
`tests/test_f026_*`, en una copia de `HEAD` hecha con `git archive` en mi scratchpad. No se usó ningún worktree ni se
tocó el árbol principal, que sigue limpio (`git status` vacío).

## Delta revisado

- `149ca88..HEAD`: ningún fichero de producción (`application/`, `domain/`, `config/`, `function_app.py` sin cambios).
  Solo `progress/`, `specs/F-026…` (precisiones de spec y `verificacion_manual.md`) y tests
  (`test_f026_mutacion.py` nuevo, `test_f026_statements.py`, `test_f026_transaccion.py`).
- `fd4ded1` (SHA medido)`..HEAD`: solo `progress/current.md`, `impl_F-026.md` y `mutacion_F-026.{md,json}`.
- `63f314d` (init.sh de cierre)`..HEAD`: solo `progress/impl_F-026.md`.

## Checkpoints de evidencias (C4 bis y RM1–RM7)

- [x] **Recálculo independiente.** Con `harness.alcance.alcance_de_feature('F-026', base='dev')` y
  `generar_mutantes` obtengo el mismo alcance (980/579/10/242/73 líneas) y los mismos mutantes por fichero
  (414/145/2/91/8, en total 660). Con `seleccionar(..., ReglaMuestreo(por_linea, 0.6, 100, 300), 20261030)` salen
  323 candidatos, tope 194 y una muestra **idéntica** a los 194 `evaluados` del JSON (mismo fichero, línea, operador,
  original y mutado; 0 diferencias en cada sentido).
- [x] **Totales coherentes.** En el JSON hay 187 muertos y 7 supervivientes (suman 194). En la incremental,
  42 evaluados (25 reevaluados + 17 de control) y 152 reutilizados. No hay cabecera «CAMPAÑA NO VÁLIDA» y
  «Sin veredicto (base rota)» es 0.
- [x] **RM1.** El SHA medido es `fd4ded1`. Lo que vino después solo toca `progress/`, así que la campaña no hay que repetirla.
- [x] **RM2.** 42 × 54,6 s = 2293 s, que cuadra con el «Tiempo total» de 2294,3 s. La media (54,6 s) queda por debajo de
  la línea base (159,2 s), como era de esperar con `-x` y subconjuntos. No hay ningún salto de orden de magnitud.
  Como el tiempo total pasa de 60 s, no reejecuto la campaña: me quedo en el recálculo puro y en la verificación muestreada de abajo.
- [x] **RM3.** Ninguno de los 7 equivalentes sale muerto en el JSON, y ningún muerto de la muestra que miré es equivalente.
- [x] **RM4 y muestra de los 18 «muertos con test nuevo».** Los 18 constan como `muerto` en el JSON incremental, y en
  `tests/test_f026_mutacion.py` hay un test para cada uno. Apliqué 5 mutantes de uno en uno en la copia y corrí solo su test:

  | Mutante | Test | Resultado |
  |---|---|---|
  | statements :854 `Decimal(0)`→`Decimal(1)` | `..._una_posicion_que_el_texto_no_trae_se_lee_como_cero` | 1 failed |
  | caso de uso :569 `f[1] or 0`→`or 1` | `..._un_padide_nulo_cuelga_de_la_raiz_y_no_del_capitulo_1` | 1 failed |
  | caso de uso :261 `ensure_ascii=False`→`True` | `..._la_traza_lleva_las_letras_y_no_sus_escapes` | 1 failed |
  | modelos :177 `valor is None`→`not valor` | `..._fin_cero_es_un_mes_no_valido_y_no_un_fin_ausente` | 1 failed |
  | statements :874 `prec = 40`→`41` | `..._el_redondeo_se_compara_con_40_cifras` | 1 failed |
  | statements :874 `prec = 40`→`41` | `..._el_total_llega_a_40_cifras_...` (el test que **cita el informe**) | **1 passed** (ver O1) |

  Sin mutar, los 20 tests de `test_f026_mutacion.py` dan `20 passed`.
- [x] **RM5 (crítico).** Reproduje un equivalente, :303 (`if ref.partida:`), contra los 14 ficheros `tests/test_f026_*`:
  `666 passed, 3 skipped`, así que sobrevive, coherente con el informe. Son 646 más los 20 tests nuevos.
- [x] **RM6.** El delta no quita ninguna guarda, y ninguno de los 18 muere a costa de borrar código defensivo.
- N/A **RM7.** Esta pasada no tiene ningún requisito central de orden entre colaboradores que revisar: el orden
  transaccional (R22) ya quedó aprobado en la pasada principal, y el delta no toca producción.

## Los 7 equivalentes, contrastados con el código

| Línea | Argumento | Contraste |
|---|---|---|
| statements :303 | `PartidaRefIn.partida` es `gt=0, strict=True` | Correcto (modelos :113). Producción no hace `model_construct` de `PartidaRefIn`: el único `model_construct` es de `SqlReadRequest` (caso de uso :320). |
| statements :364 | `Nodo` no tiene `__bool__` ni `__len__` | Correcto: es un dataclass frozen (:176) y no hay `__bool__`/`__len__` en el fichero. Equivalente estricto. |
| statements :632 | `p.inicio` es `None` o `nuevo_inicio` AAAAMM | Correcto: `PaquetePlan(indice, inicio_s, nuevo_inicio, …)` (:607) pone `inicio = nuevo_inicio`, que viene de `PaqueteIn` validado con `_mes_aaaamm` (modelos :145-148), y el caso sin reparto lo construye con `None` (:604). Equivalente por invariante. |
| statements :679 | `quantize` solo usa el exponente | Correcto: lo comprobé además con 20.000 valores y escalas 0-8 al azar, sin ninguna diferencia. Equivalente estricto. |
| statements :863 | `_peor_redondeo` da `None` o un dict con 2 claves | Correcto (:882-884). Equivalente estricto. |
| modelos :204 | un `BaseModel` siempre es verdadero | Correcto: `CabeceraIn` no define `__bool__` ni `__len__`, y `any()` trata igual `None` y `False`. |
| modelos :205 | `fin` es `None` o AAAAMM entre 200001 y 210012 | Correcto: el validador `_mes` (:174-177) corre antes del `model_validator(after)`, `strict` impide `bool` y `float`, y el 0 lo rechaza `_mes_aaaamm` (ahora con test, :177). |

Tienen que quedar aceptados por escrito por el humano. Eso lo recoge el líder, y que T17 siga en `[ ]` en `tasks.md:28`
es lo esperado.

## Campaña filtrada e init.sh de cierre

- [x] `impl_F-026.md` (líneas 183-188 y 205) documenta el `PYTEST_ADDOPTS` exacto, que filtra a `test_f026_*`, y explica por qué:
  con la máquina cargada, `tests/test_cache_suites_init_sh.py` tumbaba la base o el mapa, en dos intentos. El argumento
  de que el filtro «solo puede dar supervivientes de más, nunca muertos falsos» es correcto, porque la base filtrada salió
  verde. Cuadra además con «Tests en la suite: 669» = 666 passed + 3 skipped.
- [x] **C1.** `init.sh` de cierre sin filtro, sobre `63f314d` (`impl_F-026.md:103-105`): ENTORNO LISTO y exit 0, con
  `7193 passed, 47 skipped`, COBERTURA 100,0 % (976/976) y TAMAÑO dentro de los topes. Después de `63f314d` solo cambia
  `impl_F-026.md`.
- [x] Los 7 aplicados a la vez contra la suite entera dieron un único rojo, `test_f059_r19_…`, que es del arnés y
  **también cae sin mutantes** (`impl_F-026.md:201-203`). Queda documentado y no afecta a F-026.

## Script del diferencial

- [x] `progress/mutacion_F-026_diferencial.py` no es código de producción: vive en `progress/` y queda fuera del alcance de
  la campaña (los 5 ficheros de la tabla de alcance). Carga los mutantes en memoria con `exec` y solo hace
  `git show` de lectura. No usa red, BBDD ni variables de entorno, y no contiene secretos.
- [x] El `# ruff: noqa` de fichero (`fd4ded1`) es razonable para un script de medición de `progress/` y no rebaja ninguna
  puerta del producto.

## Coherencia de `current.md` e `impl_F-026.md`

- [x] `current.md` deja F-026 en `in_review`, con T17 hecha a falta del OK humano a los 7 equivalentes, y su
  «Siguiente» apunta a este reviewer y a la PARADA 2. `features.json` dice `in_review` y `critico`, y `tasks.md:28` T17 `[ ]`.
- [x] La fila de mutación de `impl_F-026.md:218` (187/7, 2294,3 s, base 159,2 s, media 54,6 s) coincide con el informe.

## Observaciones (no bloquean)

1. **O1 · `progress/mutacion_F-026.md`, superviviente n.º 13 (statements :874).** Cita como test que lo mata
   `test_f026_t17_el_total_llega_a_40_cifras_y_no_se_recorta_en_silencio` y repite la traza RED del n.º 9 (:688). Ese
   test **no** mata el mutante de :874 (lo reproduje: `1 passed`). El que lo mata es
   `test_f026_t17_el_redondeo_se_compara_con_40_cifras` (reproducido: `1 failed`), cuyo docstring sí cita :874.
   El veredicto `muerto` es cierto, pero tal como está escrita la evidencia no se puede reproducir. Hay que corregir el
   nombre del test y la traza RED de la entrada 13 (y de paso la lista de `impl_F-026.md:193`, si se cita allí).
2. **O2 · propuesta de automejora (no aplicada).** Para que una traza RED no se reutilice por copia entre mutantes,
   `CHECKPOINTS.md` (C4 bis) podría pedir que cada «muerto con test nuevo» cite el test que **falla primero** con ese mutante.
