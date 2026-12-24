Revisión incremental desde b9424a7 (pasada 3, de evidencias, hasta 5319693), rama `feature/F-023-presupuesto-obra`

# F-023 · Revisión del reviewer (`critico`)

**Veredicto: APROBADO (condicionado, como el de la pasada 1).** Se han hecho los tres cambios de papeleo de la pasada 2, y
están bien. Quedan dos casillas que este reviewer no ha podido marcar viéndolas: C1 (`init.sh` completo) y C3 quater
(`azure-apps`). Según `CHECKPOINTS.md` son de la revisión, no solo de `done`. Por eso van como condiciones para que el líder
las cumpla **antes de `human_review`**. Están abajo, en «Condiciones que pasan al líder».

**Pasadas anteriores, en una línea cada una.**
- **Pasada 1** (`0f238a4`): APROBADO CONDICIONADO, con cuatro condiciones.
- **Pasada 2** (`b9424a7`, desde `b19b181`): CAMBIOS REQUERIDOS, por tres arreglos de `progress/`. Todo lo demás quedó en
  `[x]`, incluido C4 bis con RM1-RM7 (recálculo, RM4, RM5 con el 20 y RM7 con M3). El detalle está en
  [`review_F-023_pasada2.md`](review_F-023_pasada2.md) y no se vuelve a leer.

**Nivel de rigor:** `critico`, declarado en `features.json`, y sin `rigor.local.json` en el delta. Exige:
- fase RED;
- cobertura ≥ 90 %;
- mutación (uno por línea, el 60 % acotado a [100, 300], y 0 supervivientes sin la aceptación escrita del humano);
- las verificaciones MANUALES T0, T22 y T23.

La capa e2e es N/A, porque no hay `harness/servicios.json`.

## Qué se ejecutó (por orden del líder: ni campañas, ni la suite, ni el `init.sh` completo)

- `ARNES_SALIDA=corta ARNES_SALTAR_SUITES=1 bash harness/init.sh` → **ENTORNO LISTO**. `PUERTA TAMAÑO` en verde: impl
  185/220 y review 116/140 antes de esta reescritura. F-023 es la única feature activa.
- `pytest tests/test_documentos_del_arnes.py tests/test_backlog_md.py tests/test_f023_mutacion.py` → **119 passed**.
- Dos scripts propios en el scratchpad, sobre `progress/mutacion_F-023.md`: uno con `harness.mutacion.analisis_escritos` y
  otro que cruza el informe con la tabla de `progress/mutacion_F-023_supervivientes.md`.

`git status` quedó limpio. Nada contra Sigrid ni la API.

## Delta `b9424a7..HEAD`

Son 3 ficheros, **todos en `progress/`**: `mutacion_F-023.md`, `impl_F-023.md` y `current.md`. No se toca código, ni tests,
ni la spec, ni `features.json`. Así que no hay nada que invalide lo ya aprobado.

### 1. `progress/mutacion_F-023.md` (`f3ebe30`, `d385a95`): `[x]`

- **Lo que no es análisis está intacto.** El diff, quitando las líneas `> …` y las cabeceras `#### Análisis`, sale vacío. La
  cabecera, los totales, el SHA medido y los bloques `Original`/`Mutado` no cambian, así que la campaña sigue siendo la
  verificada en la pasada 2.
- **`PENDIENTE`:** `grep -c PENDIENTE` da **0**. Las 62 secciones `### N.` tienen su `#### Análisis (implementer)`. Las
  únicas «pendiente» en minúsculas son el estado de F-037, en el 24 y el 32, y son correctas.
- **Cruce por número con la tabla de supervivientes**, las 62 filas (script propio): **0 discrepancias**.
  - **Fichero y línea:** coinciden en todas.
  - **39 huecos:** cada sección nombra el test o tests de su fila y el commit `06bf98e`. Ninguna dice «aceptado».
  - **22 equivalentes** (1, 6, 8-12, 20, 22, 23, 25, 27, 31, 36, 39, 41, 42, 46, 51, 52, 57, 62): todos llevan «aceptado por
    el humano el 2026-12-24 («ok a todo»)», y ninguna sección más lo lleva.
  - **El 15:** «Código muerto» y «quitados en `62bd06f`».
  - **El 24 y el 32:** «H1 → F-037».
- **`analisis_escritos` (ejecutado):** devuelve **59 claves**. Las 62 cabeceras dan 59 claves distintas, porque **4, 5, 7 y
  13** comparten `(presupuesto_statements.py, booleano, @dataclass(frozen=True), @dataclass(frozen=False))`. Ninguna cabecera
  queda sin su análisis repuesto. Hay un detalle: la función **descarta** una clave compartida si sus textos difieren. Si la
  recupera, es que los cuatro textos son idénticos, y deben serlo, porque los cuatro son el mismo hueco con el mismo test
  (`lo_leido_y_lo_resuelto_no_se_retoca`). En una campaña posterior se repondrían los 62.

### 2. `progress/impl_F-023.md` (`54fa5f0`): `[x]`

- **«Evidencias»:** 8199 passed, 104 skipped, ENTORNO LISTO en `b3d3352`, cobertura 99,8 % (1439/1442) y suite de 5224 s.
  Son los mismos números que constan en `progress/mutacion_F-023_supervivientes.md:28`. La fila de mutación dice «22
  equivalentes … aceptados por el humano el 2026-12-24» y apunta a las secciones del informe.
- **«Salida de `init.sh`»:** abre con la última ejecución completa, la de `b3d3352`, antes de la histórica del 2026-12-17.
- **Producción posterior a la revisión 1:** `840ad7e` (guarda de `_releer_filas`) y `62bd06f` (defectos de `PlanFila`), con
  su motivo, que es código muerto medido. Coinciden con lo verificado en RM6 en la pasada 2. Quedan corregidas las frases
  «ningún cambio de producción» y «No lo quito».
- **Tamaño:** 185 líneas, dentro del tope de 220.

### 3. Merge de `dev` (`5319693`): `[x]`

- Los padres son `54fa5f0` y `c66210e`.
- `git diff 54fa5f0 5319693` toca **solo `progress/current.md`** (+2 −1). Es el cambio de `dev`: T19 de F-020 pasa a OBRA
  PRUEBA 5.
- `git diff c66210e 5319693 -- progress/current.md` es **exactamente** la sección F-023 de la rama (+19). No se pierde texto
  de ningún lado y no entra nada fuera de `progress/`.
- Con esto queda cerrada la observación de C2 de la pasada 2 (faltaba `c66210e`).

## Checkpoints (estado acumulado)

- **C1:** `[x]` condicionado. La evidencia es del implementer: `init.sh` completo en `b3d3352`, en verde. Desde entonces
  solo cambian `progress/`, `features.json` y `BACKLOG.md`, y mi portero ligero da verde. El
  `ARNES_SIN_CACHE=1 bash harness/init.sh` no lo he visto ejecutarse yo: es la **condición A**.
- **C2:** `[x]`. F-023 es la única activa, F-037 está en `pending`, `BACKLOG.md` está al día y el merge de `dev` ya está hecho.
- **C3, C3 bis y C3 ter:** `[x]` (C3 bis es N/A, porque no se toca `docs/referencia/`), sin cambios desde la pasada 1.
- **C3 quater:** **pendiente**, es la **condición B**. `azure-apps/sigrid_api.md` no documenta `sigrid/presupuesto` (HEAD
  `7bbcf75`). El texto está listo en `progress/azure-apps_F-023.md`.
- **C4:** `[x]`. La trazabilidad R1-R40 sigue como en la pasada 1, y `test_f023_mutacion.py` pasa.
- **C4 bis:** `[x]` completo:
  - el análisis está dentro del informe;
  - 0 supervivientes sin aceptación;
  - las Evidencias están al día;
  - RM1-RM7 se quedan como en la pasada 2, porque el delta no toca el alcance.
- **C4 ter:** N/A, porque no existe `harness/rutas_sensibles.json`.
- **C5:** `[x]`. T0 y T22-T24 siguen `[ ]`, como corresponde (manuales o posteriores). T21 se marca con este APROBADO.

## Condiciones que pasan al líder (las dos antes de `human_review`)

`CHECKPOINTS.md` pone `ARNES_SIN_CACHE=1 bash harness/init.sh` en verde (C1) y el documento del ecosistema (C3 quater) como
casillas de la revisión, no solo del `done`. Este APROBADO no las da por vistas: las **traslada**, igual que la pasada 1.

- **A. Portero completo.** El líder ejecuta `ARNES_SIN_CACHE=1 bash harness/init.sh` en la rama, con `.env`, cuando la
  máquina esté libre. Es la T24, o lo que haga sus veces. Tiene que salir ENTORNO LISTO, con `PUERTA COBERTURA` ≥ 90 %, y
  el resultado se anota en `impl` o en `current.md`. Si sale rojo, no hay APROBADO: la feature vuelve al implementer.
- **B. `azure-apps`.** El líder aplica `progress/azure-apps_F-023.md` en la integración, siguiendo el protocolo de
  `CLAUDE.md`:
  1. `pull --rebase`;
  2. solo `sigrid_api.md`;
  3. un commit aparte, sin push;
  4. anotar el SHA y la ruta en `progress/impl_F-023.md`.

  C3 quater pide que **el reviewer** compruebe ese commit (qué toca y que coincide con la «Frontera» de la spec). Lo dejo
  pedido como una comprobación corta, en una pasada mínima o en la revisión del líder antes de la PARADA 2, dicho así en el
  resumen. Si el `pull --rebase` da conflicto: `blocked`.
  **Hecho el 2026-12-24: azure-apps 1877cd0 revisado, APPROVED → `progress/review_F-023_azure.md` (A1-A5, no bloquean).**
- **Antes de cualquier `commit:true` (no bloquea el APROBADO):** T0 manual en el escritorio. Hasta entonces, se despliega con
  `SIGRID_PRESUPUESTO_WRITE_ENABLED` cerrada y solo previas (T22). Si T0 contradice R11-R28, se PARA y se rehace la spec.

## Observaciones (no bloquean)

- **O1.** F-037 está con rigor `estandar`, pero cambia el contrato de un endpoint que escribe en producción. Según
  `rigor.json` sería `critico`. Lo decide el humano.
- **O2.** `padre_ide_estricto` y `descomposicion_y_cambios_vacios_no_van_juntos` siguen sin mirar `loc` en su
  `pytest.raises(ValidationError)` (pasada 2).
- **O3.** En `progress/current.md` falta una línea en blanco antes de `## mcp-sigrid desplegado`: la sección de F-023 termina
  pegada. Es cosmético.
- **O4.** Al desplegar, la clave `mcp-sigrid` va en esta ruta y hay que avisar a Fermín (memoria del proyecto).

## Automejora (para el humano; sigue en pie la de la pasada 2)

- La propuesta de la pasada 2 era que C4 bis exija el análisis **dentro** del informe generado y que `init.sh` avise de los
  `PENDIENTE`. Esta pasada la refuerza: el informe aparte no lo repone `analisis_escritos`, y el de dentro sí.
- **Nueva:** que `analisis_escritos` (o `init.sh`) **avise** cuando descarte una clave compartida por textos distintos. Hoy
  esos análisis se pierden en silencio en la campaña siguiente, y el caso de 4, 5, 7 y 13 enseña que las claves compartidas
  son frecuentes (`@dataclass(frozen=True)`).
