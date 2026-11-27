<!-- progress/review_F-025.md -->
Revisión incremental desde `18c8a4e` (pasada 2, ciclo 2 de 2) hasta `7b76135`; la pasada 1, completa, en `76ff454`

# F-025 · Revisión principal

- **Veredicto: APPROVED** (ciclo 2 de 2).
- **Pasada 1** (`18c8a4e`, completa de `dev...HEAD`, merge-base `73d7529`): CHANGES_REQUESTED **sin pedir ningún cambio
  de código, tests, spec ni contratos**; tres CR de papeleo y de `init.sh`, y dos recomendados. Su texto, en
  `git show 76ff454:progress/review_F-025.md`; el detalle del código, en [`review_F-025_principal.md`](review_F-025_principal.md).
- **Lo que no vuelvo a leer:** el código, los tests, la foto de R17, los contratos v8.6/v1.4 y `azure-apps` `00c171b`,
  dados por buenos en la pasada 1 y **sin un solo byte cambiado** desde entonces (abajo, el `--stat`). Siguen valiendo
  sus conclusiones (compatibilidad contra la foto regenerada, base fija, IVA D1-D3, ramas de D6, tests existentes,
  intocables, ninguna escritura nueva).
- **Nivel de rigor:** `critico`, declarado en `harness/features.json`. Exige fase RED, cobertura ≥ 90 %, mutación con la
  regla del nivel y cero supervivientes sin justificar, RM1-RM7 y las `MANUAL` con su comando. Sin
  `harness/rigor.local.json`.
- **Lo que no he hecho:** ni editar el código (solo este informe y su anexo), ni tocar Sigrid ni la API desplegada, ni
  leer ni tocar `.env`, ni medir nada en el árbol principal (`sigrid-api`, con la campaña de F-020), ni push.

## El delta de esta vuelta: solo papeleo

`git diff 18c8a4e..7b76135 --stat`: `progress/current.md`, `progress/impl_F-025.md`, los dos `review_` de la pasada 1
(`76ff454`, idénticos a los que dejé), `requirements.md` (3 líneas, R17) y `tasks.md` (T19 `[x]`). `features.json` y
`BACKLOG.md` van y vuelven (`in_progress` en `42eb546`, `in_review` en `7b76135`). **Vacío** sobre `application/`,
`domain/`, `infrastructure/`, `config/`, `interface_adapters/`, `function_app.py`, `tests/`, `docs/`, los contratos de
F-009 y F-007 y `harness/*.py`. La rama sigue al día con `dev` (`73d7529`, ancestro de `HEAD`).

- **CR1 (C2) · hecho.** `current.md` (`42eb546`, `7566abc`, `7b76135`): una sola sección activa, F-025 `in_review` con
  su estado real (T19 hecha, los tres CR, lo que falta: T16, T12, evidencias, PARADA 2, T17-T18); fuera «Nota
  anterior», «Antecedente», «Sin feature activa» y «Ninguna feature activa»; los pagos de F-008 (2026-12-02), en
  «Llaves y avisos»; acuses de las dos sesiones con fecha y origen (proformas, v1.4 aceptada formalmente el
  2026-11-27); «Lo siguiente» y el prompt para retomar, con F-025. Nada falso que haya encontrado.
- **CR2 (C4 bis) · hecho.** `impl_F-025.md` (`fb94d69`, `7b76135`), 220/220: cabecera y «Pendiente» con T19 hecha;
  «Evidencias» con los cuatro números reales (1890 acotados; suite 6325 passed, 47 skipped, 2230,82 s; COBERTURA
  100,0 % de 50/50; mutación **pendiente de T12**, que es lo que toca) y la fila «Capa e2e» con `CAPA E2E: N/A`.
  Lo recortado para caber (T9, T14, T15) dice lo mismo en menos líneas: nada se pierde.
- **CR3 (C1) · hecho** con el `.env` que puso el humano: el `init.sh` del implementer (2026-11-27 09:21-10:00) y el
  mío de esta pasada, abajo.
- **R-a · hecho.** «Desviaciones» del `impl`: `ivaide` de una vinculada con `ctrpro.ivaide` NULL pasa de NULL a 0, el
  vacío del alta a mano, que L9 ya trataba como 0. Coincide con el código revisado en la pasada 1.
- **R-b · hecho.** R17 cita ahora «R10, R11, R13 y R15». Es una corrección de redacción de lo ya aprobado (D5, base
  fija, decidida por el humano el 2026-11-26): no cambia lo que se prueba, y el test de compatibilidad ya comparaba
  todas las `fija` de `ORIGEN_DCAPRO_*`. La spec sigue en v1; no pide nueva aprobación.

## `ARNES_SIN_CACHE=1 bash harness/init.sh` (en el worktree, tal cual)

- **Mía, en esta pasada** (una sola vez, sobre `7b76135`, terminada a las 10:46 del 2026-11-27): **exit 0, «ENTORNO
  LISTO»**, ningún `[KO]`: `[OK] Existe .env (no versionado)`; **6325 passed, 47 skipped**, 1 warning, en 2602,52 s,
  ningún `test_f059_*` caído; **PUERTA COBERTURA `[OK]` 100,0 % de 50/50** (umbral 90 %, `critico`, diff desde
  `73d7529103`); TAMAÑO `[OK]` (requirements 115/150, design 169/250, impl 220/220, review 116/140, el borrador de
  este); CARRIL y CAPA E2E, N/A con su motivo; ruff, 114 avisos de deuda previa. Coincide con la del implementer
  (09:21-10:00): 6325 passed, 47 skipped, 2230,82 s, 100,0 % de 50.
- **Pasada 1** (2026-11-26, sin `.env`): rojo por el `.env` y por `test_f059_*` de tiempos del arnés con la máquina
  cargada; fuera de ellos, cero fallos (detalle en `76ff454`). Hoy, con la campaña de F-020 en el árbol principal,
  no han caído.

## Checkpoints

- **C1:** [x] `init.sh` en verde, «ENTORNO LISTO», exit 0, en mi ejecución (CR3). [x] Existen los siete ficheros de arnés.
- **C2:** [x] una activa (F-025, `in_review`, comprobado por programa); [x] prioridad 1 comprometida por el humano;
  [x] rama `feature/F-025-albaran-iva-por-linea`, al día con `dev`; [x] **`current.md` solo la sesión activa y sin
  partes falsas (CR1)**; [x] toda `done` en `history.md` (comprobado por programa).
- **C3:** [x] sin cambio de código desde la pasada 1, donde quedó todo en `[x]`: hexagonal, primera línea con ruta en
  los 19 `.py`, sin `print`/TODO/secretos/dependencias nuevas, base `ruesma` y nada en `ruesma_rep`, `cod`/`tip` en
  `con`, nada se recalcula solo, estados sin cambio, SQL con `?`. [x] Lo nuevo es Markdown con primera línea con ruta.
- **C3 bis:** N/A: ni esta vuelta ni la feature tocan `docs/referencia/`. Barrido de datos sensibles sobre el delta
  (correo, IPv4, GUID, `password`, `pwd=`, `AccountKey`, `azurewebsites`): limpio; el `.env` no aparece en git.
- **C3 ter:** [x] lo nuevo lleva fecha y origen («confirmada por el humano en su sesión el 2026-11-27», «CR3 del ciclo
  1», «el `.env` que puso el humano»); nada sin origen.
- **C3 quater:** [x] sin cambios: `azure-apps` sigue con `00c171b` como último commit de `sigrid_api.md`, sin push.
- **C4:** [x] cada requisito con test trazable (tabla, sin cambios); [x] sin red ni BBDD; [x] V0-V5 con su comando en
  `verificacion_manual.md` y listadas en `current.md`; [x] dobles: cruce a mano de la pasada 1, vigente (el arnés
  1.10.1 de aquí no trae la comprobación automática: Automejora en el anexo §9).
- **C4 bis:** [x] `rigor` declarado; [x] **fase RED** (pasada 1, muestra reproducida: 54 failed, 1 passed); [x]
  **cobertura** `[OK]` 100,0 % de 50/50 (umbral 90 %) en mi ejecución; [x] **«Evidencias» con los cuatro números y la
  fila «Capa e2e» (CR2)**; mutación, «todo superviviente», «muertos comprobados», coste por mutante, «CAMPAÑA NO
  VÁLIDA», RM1, RM2, RM5, RM6, manual, análisis, PODADO: **pendiente: pasada de evidencias** (T12 va tras este
  veredicto); capa e2e: N/A, ningún requisito `(capa: e2e)` y `CAPA E2E: N/A (sin harness/servicios.json)`; [x] ningún
  N/A sin motivo.
- **C4 ter:** N/A: no hay `harness/rutas_sensibles.json` (solo el ejemplo).
- **C5:** [x] un commit `F-025 Tn:` por tarea hecha, ahora también `7b76135 F-025 T19:`; T12 y T16 son la campaña y
  esta revisión; T17-T18 `MANUAL` tras el despliegue (criterio del humano desde F-010: bloquean el `done`, no el
  APROBADO). [x] sin artefactos sin trackear: antes de este commit, solo este informe modificado. [x] `features.json` dice `in_review`, que es lo real.

## Cobertura requisito → test (sin cambios desde la pasada 1)

| R | Tests (`tests/test_f025_*`) | R | Tests |
|---|---|---|---|
| R1 | `models::r1_*` (válidos, 400 sin código ×10, null = ausente) | R13 | `statements::r13_*` (las 12 a su vacío) |
| R2 | `use_case::r2_*` (una L18, empresa, como el ERP, fuera) | R14 | `proforma::r14_*` (con y sin plantilla) |
| R3 | `use_case::r3_*` (inexistente, baja, acumulado, sin transacción) | R15 | `statements::r15_*`, `use_case::r22_commit…` |
| R4 | `use_case::r4_vale_cualquier_iva_vigente_sin_lista` | R16 | `proforma::r16_*`, `models::r16_*` |
| R5 | `use_case::r5_sin_vincular_con_iva_…` ×3 | R17 | `compatibilidad::r17_*` (32 casos + control; R10-R15) |
| R6 | `use_case::r6_*`, `statements::r6_*` | R18 | `use_case::r18_*` (claves, `idempotente`) |
| R7 | `use_case::r7_*` (aviso, mensaje, orden, `ctrpro` intacto) | R19 | `models::r19_*`, `test_f009_models`, `test_f016_models` |
| R8 | `use_case::r8_los_calculos_de_hoy_…` (previa y commit) | R20 | `use_case::r20_*` |
| R9 | `use_case::r9_*` | R21 | `statements::r21_*` (guardia, `?`, lista) |
| R10 | `statements::r10_*` (columnas, base, orígenes ejecutables) | R22 | `use_case::r22_*` (applocks, reintento, control) |
| R11 | `statements::r11_*`, `use_case::r11_…_plantilla_sucia` | R23 | dorado `test_f009_caracterizacion` (F-009 R2-R4) + `git diff` vacío |
| R12 | `use_case::r12_*`, compat `vinculada_sin_plantilla` | R24-R26 | MANUAL: acuses (hechos), docs (revisados), V1-V5 (pendientes) |

## Cambios requeridos

Ninguno. CR1, CR2 y CR3 de la pasada 1, cerrados y comprobados arriba; R-a y R-b, hechos.

## Recomendados (no bloquean)

- **R-c · cabecera de `requirements.md`** (l. 8-11): «Decisiones **Dn**: design §Decisiones (abiertas)» y «Los R
  marcados «(D*n*)» siguen la opción recomendada y cambian si el humano decide otra». Desde el 2026-11-26 están
  decididas, todas (a), así que ningún R cambia; pero la frase ya no es cierta. Se me pasó en la pasada 1. Al cerrar:
  «(decididas por el humano el 2026-11-26, todas (a))».
- **R-d · docstring de `tests/test_f025_compatibilidad.py`** (l. 8): cita «R10, R13, R15»; R17 cita también R11. El
  test compara todas las `fija`, así que es solo el comentario.

## Para la pasada de evidencias (T12 tras este veredicto)

Alcance de producción: `albaran_compra_statements.py`, `create_albaran_compra_use_case.py`,
`albaran_compra_models.py` (y el docstring de `function_app.py`). Mirar sobre todo: el filtro `del_contrato or not
(vinculada or iva_pedido)`, `sin_tasa`, `_entero(filas[0][2])` de la baja, los `or 0` de `natide`/`cueide`/`anexo`,
`_DCAPRO_TEXTO` y el `None` de `med`, y el `extend` que sustituye a `avisos[:0]`. Equivalentes candidatos: el
`assert` de `_origenes_dcapro` (se va con `-O`). **RM7**: el orden que protege la feature es «L18 y `iva_no_valido`
antes de la transacción» (`test_f025_r2_l18_fuera_de_la_transaccion`, `test_f025_r3_con_commit_no_llega_a_la_transaccion`);
el reviewer de evidencias decide si aplica. Sin `qa-e2e`: la capa no aplica. Si la máquina está cargada, los
`test_f059_*` de tiempos del arnés pueden caer y, con `-x`, cortar la suite: anexo §9. **Automejora**: anexo §9.
