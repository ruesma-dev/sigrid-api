<!-- progress/review_F-025.md -->
Revisión completa (pasada 1) de `dev...HEAD` (merge-base `73d7529`) hasta `18c8a4e`; `azure-apps` `00c171b`

# F-025 · Revisión principal

- **Veredicto: CHANGES_REQUESTED** (ciclo 1 de 2). **Ningún cambio en código, tests, spec, contratos ni documentos
  del ecosistema**: lo que pido es papeleo de `progress/` (CR1, CR2) y que `init.sh` salga en verde con el `.env` que
  pone el humano (CR3). Leído el código entero del diff, no el informe; detalle en
  [`review_F-025_principal.md`](review_F-025_principal.md).
- **Nivel de rigor:** `critico`, declarado en `harness/features.json` (disparadores 2 y 4 de design). Exige fase RED,
  cobertura ≥ 90 % (`rigor.json`, critico), mutación con la regla del nivel y cero supervivientes sin justificar,
  RM1-RM7 y las `MANUAL` con su comando. Sin `harness/rigor.local.json`.
- **Lo que no he hecho:** ni editar el árbol (copias por `git archive` en el scratchpad), ni tocar Sigrid ni la API
  desplegada, ni leer ni crear `.env`, ni push.

## `ARNES_SIN_CACHE=1 bash harness/init.sh` (al final, tal cual)

- **Ejecución 1** (21:49-22:08, sobre `18c8a4e`, árbol limpio salvo estos dos informes): exit 1 por **dos** `[KO]`:
  `Falta .env` y pytest: **1 failed, 5341 passed, 18 skipped** en 1126 s, cortado por `-x` en
  `test_f059_ejecucion.py::test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar[…TIMEOUT]` (`nieto.pid` no
  existe: el nieto no llega a arrancar en el timeout de 2 s). Puertas: **COBERTURA `[OK]` 100,0 % de 50/50**
  (umbral 90 %); TAMAÑO, CARRIL y CAPA E2E en `[OK]`/N/A; ruff, 114 avisos de deuda previa.
- **Ese test, repetido:** solo en el worktree (22:08) **falla**; en la copia de `0790c2c` (22:09) y otra vez en el
  worktree (22:10), **pasa**. `harness/e2e.py` y el test son idénticos a `dev` (`cmp`): tiempos del arnés, no F-025.
- **Lo que `-x` dejó sin correr** (35 ficheros desde `test_f059_ejecucion.py`, a mano, 22:11): **3 failed, 1002
  passed, 29 skipped** en 783 s; las 3, `…_r9_timeout_…` y dos `…_r7_…` (nieto sin pid o vivo). El fichero entero,
  repetido sin carga (22:24): **98 passed**. Fuera de `test_f059_*`, **cero fallos en la suite**.

## Lo que pedía el líder, comprobado en el código

- **Compatibilidad (R17, D4).** La foto `tests/fixtures/f025_instantanea_hoy.json` **la he regenerado yo** con el
  código de `0790c2c` (sin nada de F-025) y sale **idéntica byte a byte**: el test compara contra el antes, no contra
  sí mismo. Una columna de `dcapro` solo puede cambiar si es `fija` en `ORIGEN_DCAPRO_*` (más `natide`/`cueide`/`anexo`
  en vinculadas) y hacia el vacío de M112 escrito en el test; lecturas, las de hoy menos L8 de vinculadas; transacción,
  idéntica salvo esas columnas del `INSERT`; traza, igual salvo el código de R12. Un control exige que las diferencias
  existan. La lista que cambia es exactamente la declarada (recuento en el anexo §1).
- **Base fija (D5).** `DCAPRO_COLUMNAS` = M112 (comparado por programa) = el conjunto del diccionario de Sigrid. Los
  dos constructores parten de `base_dcapro` y no reciben fila leída; la vinculada saca `natide`, `cueide` y `anexo` del
  `ctrpro` (`SELECT *` de `read_rows_by`), `med` `NULL`, `canmed` 0, y ya no lee L8. Arrastradas de F-016 intactas
  (código sin tocar y test contra la foto).
- **IVA (D1-D3).** Código, no tasa; L18 una vez, empresa de la obra, `IN` validado, credenciales de lectura y antes de
  la transacción; `iva_no_valido` (inexistente, sin `dbo.iva` o de baja) acumulado con los demás fallos; la API no
  elige: sin `iva`, como hoy. `iva_distinto_del_contrato` solo informativo. Cuota, totales y retención con la tasa
  pedida (R8 contra «hoy» al 10 %, previa y commit).
- **`producto_sin_historico` (D6).** Único punto de emisión, rama a rama en el anexo §4: solo sin vincular sin `iva`
  (y la `del_contrato` de la proforma, como F-007 R17).
- **Tests existentes.** Los 9 ficheros tocados están en la lista cerrada de `impl_F-025.md` con su porqué; ningún
  doble (`f007/f009/f016_dobles.py`) ni fixture previa tocados. El test de mutación sustituido es coherente (anexo §5).
- **Contratos v8.6 y v1.4** (`8cfb8ad`): coherentes con el código (campo, códigos, D6, base fija, «no elige IVA»,
  proforma sin `iva`). Acuses de las dos sesiones en `current.md`.
- **Intocables.** `git diff dev...HEAD` vacío en `infrastructure/`, `config/`, clásico, `albaran-directo` y sus
  modelos, proforma (caso de uso, sentencias, modelos) y `factura_*`. Ninguna escritura nueva: `todas_las_sentencias()`
  gana solo L18 (SELECT).
- **`azure-apps` `00c171b`**: solo `sigrid_api.md` (+57; §8.6, §8.7, §8.10, §9.5), sin push (`main` 5 por delante).

## Checkpoints

- **C1:** [ ] `init.sh` en verde: **CR3** (`.env` y tiempos del arnés). [x] Existen los siete ficheros de arnés.
- **C2:** [x] una activa (F-025, `in_review`); [x] prioridad 1 comprometida por el humano; [x] rama
  `feature/F-025-albaran-iva-por-linea`, al día con `dev`; [ ] **`current.md` solo la sesión activa y sin partes
  falsas: CR1**; [x] toda `done` en `history.md` (comprobado por programa).
- **C3:** [x] hexagonal (dominio sin infraestructura; el cambio vive en modelo, constructor puro y caso de uso); [x]
  primera línea con ruta en los 19 `.py`; [x] sin `print`, TODO ni secretos, sin dependencias nuevas; [x] base
  `ruesma`, nada en `ruesma_rep`; [x] `cod`/`tip` en `con` (L18 por `JOIN dbo.con`); [x] nada se recalcula solo:
  totales y retención con la tasa escrita, `mov`/`canser`/estados como hoy; [x] estados, sin cambio; [x] SQL con `?`.
- **C3 bis:** N/A: no toca `docs/referencia/`. Barrido de datos sensibles hecho igualmente (anexo §8): limpio.
- **C3 ter:** [x] decisiones y acuses con fecha y origen («humano, 2026-11-26»; acuses «recogidos por el líder»); la
  interpretación (propuestas de mapeo de sv9) va marcada «propuesta»; nada sin origen.
- **C3 quater:** [x] solo `sigrid_api.md` en el commit; [x] commit aparte con SHA en `impl` (T13); [x] sin push; [x]
  coincide con la Frontera de design (`sigrid/albaran`, `sigrid/proforma`, §9.5).
- **C4:** [x] cada requisito con test trazable (tabla); [x] sin red ni BBDD; [x] V0-V5 con su comando en
  `verificacion_manual.md` y listadas en `current.md`; [x] dobles: no hay comprobación automática en el arnés 1.10.1
  de este repositorio (ni en `harness/` ni en `tests/`); cruce a mano: `RepositorioConIvas` solo redefine
  `execute_read_query(request)`, que existe con esa firma en `SqlServerRepository` y en el puerto, y producción no
  llama a ningún método nuevo del repositorio (L18 va por `_leer`).
- **C4 bis:** [x] `rigor` declarado; [x] **fase RED** pegada para R1-R22 (T2, T4, T6, T8, T10) y R17 (T11, ruptura en
  copia); reproducida una muestra: tests de T2+T4 sobre la copia de `0790c2c` → **54 failed, 1 passed**, lo pegado;
  [x] **cobertura**: `PUERTA COBERTURA` `[OK]` 100,0 % de 50/50 (umbral 90 %), en mi ejecución; [ ] **«Evidencias» con los números reales: CR2**; mutación, «todo superviviente», «muertos
  comprobados», coste por mutante, «CAMPAÑA NO VÁLIDA», RM1, RM2, RM5, RM6, manual, análisis, PODADO: **pendiente:
  pasada de evidencias** (T12 va tras este APPROVED); capa e2e: N/A, ningún requisito `(capa: e2e)` y `CAPA E2E: N/A
  (sin harness/servicios.json)`; [x] ningún N/A sin motivo.
- **C4 ter:** N/A: no hay `harness/rutas_sensibles.json` (solo el ejemplo).
- **C5:** [x] un commit `F-025 Tn:` por tarea hecha (T8 y T9 juntas, T9 sin código, anotado); T12 y T16 son las
  pasadas de evidencias y esta; T17-T18 `MANUAL` tras el despliegue (criterio del humano desde F-010: bloquean el
  `done`, no el APROBADO); T19 queda con CR3. [x] sin artefactos sin trackear (solo los dos `review_` de esta pasada);
  [x] `features.json` dice `in_review`, que es lo real.

## Cobertura requisito → test

| R | Tests (`tests/test_f025_*`) | R | Tests |
|---|---|---|---|
| R1 | `models::r1_*` (válidos, 400 sin código ×10, null = ausente) | R13 | `statements::r13_*` (las 12 a su vacío) |
| R2 | `use_case::r2_*` (una L18, empresa, como el ERP, fuera) | R14 | `proforma::r14_*` (con y sin plantilla) |
| R3 | `use_case::r3_*` (inexistente, baja, acumulado, sin transacción) | R15 | `statements::r15_*`, `use_case::r22_commit…` |
| R4 | `use_case::r4_vale_cualquier_iva_vigente_sin_lista` | R16 | `proforma::r16_*`, `models::r16_*` |
| R5 | `use_case::r5_sin_vincular_con_iva_…` ×3 | R17 | `compatibilidad::r17_*` (32 casos + control) |
| R6 | `use_case::r6_*`, `statements::r6_*` | R18 | `use_case::r18_*` (claves, `idempotente`) |
| R7 | `use_case::r7_*` (aviso, mensaje, orden, `ctrpro` intacto) | R19 | `models::r19_*`, `test_f009_models`, `test_f016_models` |
| R8 | `use_case::r8_los_calculos_de_hoy_…` (previa y commit) | R20 | `use_case::r20_*` |
| R9 | `use_case::r9_*` | R21 | `statements::r21_*` (guardia, `?`, lista) |
| R10 | `statements::r10_*` (columnas, base, orígenes ejecutables) | R22 | `use_case::r22_*` (applocks, reintento, control) |
| R11 | `statements::r11_*`, `use_case::r11_…_plantilla_sucia` | R23 | dorado `test_f009_caracterizacion` (F-009 R2-R4) + `git diff` vacío, mío |
| R12 | `use_case::r12_*`, compat `vinculada_sin_plantilla` | R24-R26 | MANUAL: acuses (hechos), docs (revisados), V1-V5 (pendientes) |

## Cambios requeridos

1. **CR1 · C2, `progress/current.md` tiene partes falsas hoy** (precedente: H1 de F-018):
   - l. 10: «F-025 · in_progress … falta T19 (`init.sh`), luego T16 y T12»: está `in_review` y T19 se lanzó;
     l. 12-14, «`init.sh` y la suite completa sin lanzar», lo contradice la l. 18;
   - l. 46-51, «Nota anterior»: «Faltan los acuses … antes de T1» (llegaron, l. 36-44); l. 53-68, «Antecedente»:
     «Decisiones abiertas («Decidido» vacío)» (decididas el 2026-11-26);
   - l. 70-74, «Sin feature activa»; l. 125-129, «Ninguna feature activa ni en `todo`»; l. 131-135, «Prompt para
     retomar»: «No hay feature activa». Una sesión nueva que siga ese prompt no retoma F-025.
   - Arreglo: la sección de F-025 con su estado real; fuera «Nota anterior» y «Antecedente» (ya están en `impl` y en
     la spec); el aviso de los pagos de F-008 (2026-12-02), a «Llaves y avisos»; «Lo siguiente» y el prompt, con F-025.
2. **CR2 · C4 bis, `progress/impl_F-025.md` §Evidencias l. 217 y 219** dicen «PENDIENTE de T19 (… sin lanzar por
   orden del líder)», y §Pendiente l. 207, «T19 … cuando lo diga el líder»; T19 se lanzó (21:03-21:34) y sus números
   están solo en `current.md` l. 18-22: **6325 passed, 47 skipped, 1794,43 s; COBERTURA 100,0 % de 50 líneas**.
   Ponerlos en «Evidencias» sustituyendo el texto (el informe está en 220/220: reescribir, no añadir).
3. **CR3 · C1, `init.sh` en verde.** Rojo por `[KO] Falta .env` y, en mi ejecución, por el test inestable del arnés
   de arriba. El `.env` lo pone el **humano** en el worktree (ningún agente lo crea ni lo copia) y se repite
   `ARNES_SIN_CACHE=1 bash harness/init.sh` entero; si cae solo un `test_f059_*` de tiempos, se repite una vez y se anota.

## Recomendados (no bloquean)

- **R-a · `ivaide` de una vinculada con `ctrpro.ivaide` NULL**: antes se escribía NULL (`ctrpro.get`), ahora 0
  (`_entero`). Es el vacío de la UI y L9 ya lo trataba como 0, pero no está en las excepciones de R17: anotarlo en
  «Desviaciones» del `impl`.
- **R-b · R17 cita R11, R13 y R15**, pero las otras 28 `fija` de la vinculada cambian por R10; el test lo declara bien.
  Si se toca la spec, citar también R10.

## Para la pasada de evidencias (T12 tras este APPROVED)

Alcance de producción: `albaran_compra_statements.py`, `create_albaran_compra_use_case.py`,
`albaran_compra_models.py` (y el docstring de `function_app.py`). Mirar sobre todo: el filtro `del_contrato or not
(vinculada or iva_pedido)`, `sin_tasa`, `_entero(filas[0][2])` de la baja, los `or 0` de `natide`/`cueide`/`anexo`,
`_DCAPRO_TEXTO` y el `None` de `med`, y el `extend` que sustituye a `avisos[:0]`. Equivalentes candidatos: el
`assert` de `_origenes_dcapro` (se va con `-O`). **RM7**: el orden que protege la feature es «L18 y `iva_no_valido`
antes de la transacción» (`test_f025_r2_l18_fuera_de_la_transaccion`, `test_f025_r3_con_commit_no_llega_a_la_transaccion`);
el reviewer de evidencias decide si aplica. Sin `qa-e2e`: la capa no aplica. **Automejora** propuesta: anexo §9.
