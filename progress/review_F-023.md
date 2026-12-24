Revisión de evidencias desde b19b181 (pasada 2, incremental hasta 841d153), rama `feature/F-023-presupuesto-obra`

# F-023 · Revisión del reviewer (`critico`)

**Veredicto: CAMBIOS REQUERIDOS.** No hay que tocar ni código ni tests: son tres arreglos de papeleo en `progress/`. Todo
lo demás está verificado y en `[x]`, así que la pasada 3 solo mirará el delta de `progress/`.

**Pasada 1 (`0f238a4`, a `b19b181`):** APROBADO CONDICIONADO, con cuatro condiciones: `init.sh` con `.env`, los cambios
de «Antes de la campaña» más la campaña, T0 antes de `commit:true` y `azure-apps`. El texto está en git (`0f238a4`) y la
tabla M1-M10, en [`review_F-023_detalle.md`](review_F-023_detalle.md).

**Nivel de rigor:** `critico`, declarado en `features.json`, y sin `rigor.local.json`. Exige fase RED, cobertura ≥ 90 %,
mutación (uno por línea, 60 % acotado a [100, 300], 0 supervivientes sin la aceptación escrita del humano) y la verificación
MANUAL de T0, T22 y T23. La capa e2e es informativa: N/A, porque no hay `harness/servicios.json`.

**Qué se ejecutó (con la máquina cargada, por orden del líder):** no se lanzaron `init.sh` completo, la suite entera ni la
campaña. Sí se ejecutó:

- `ARNES_SALIDA=corta ARNES_SALTAR_SUITES=1 bash harness/init.sh` → **ENTORNO LISTO**;
- `tests/test_f023_*.py` → **438 passed, 1 skipped**;
- `test_backlog_md.py` y `test_documentos_del_arnes.py` → **83 passed**;
- el recálculo de la campaña, 4 supervivientes aplicados con `mut.py` y M3 en una copia (detalle en
  [`review_F-023_pasada2.md`](review_F-023_pasada2.md)).

`git status` quedó limpio.

## Condiciones de la pasada 1

| # | Condición | Estado |
|---|---|---|
| 1 | `init.sh` en verde con `.env` | `[x]` según el implementer, en `b3d3352`: ENTORNO LISTO, 8199 passed, 104 skipped, cobertura 99,8 % (1439/1442) y tamaño en verde. Desde entonces solo cambian `progress/`, `features.json` y `BACKLOG.md`. Mi portero ligero da verde y los tests de F-023 pasan. El `ARNES_SIN_CACHE=1` completo no lo he podido ver yo (restricción del líder): queda para T24 antes de `done` |
| 2 | Tests de «Antes de la campaña», campaña y pasada de evidencias | `[x]` Puntos 1-5 en `ccf6da2`, `ac5c48a`, `bc00d7d`, `0fb52cd` y `c0eda0b`; el 6 lo resolvió el líder con `--con-seleccion`. Campaña de `99616ef` y análisis T20. **M3 ya sale muerto**: lo caza `r27_r33_ejemplo_b_confirmado` |
| 3 | T0 antes de cualquier `commit:true` | **PENDIENTE (manual, del humano)**, como dejó escrito la pasada 1: no bloquea el APROBADO. T0 sigue `[ ]` en `tasks.md`. Hasta hacerlo: despliegue con `SIGRID_PRESUPUESTO_WRITE_ENABLED` cerrada y solo previas (T22). Si T0 contradice R11-R28, se PARA y se rehace la spec |
| 4 | `azure-apps` (C3 quater) | **PENDIENTE (líder)**: el encargo de esta pasada no la nombraba. `azure-apps/sigrid_api.md` no tiene `sigrid/presupuesto` (último commit `7bbcf75`). Hay que aplicar `progress/azure-apps_F-023.md` en un commit aparte, con `pull --rebase` antes y el SHA anotado en `impl`, **antes de `done`** |

## Delta b19b181..HEAD (fuera de `progress/` y del merge de `dev`)

- **Producción, solo dos cambios, los dos de quitar código:**
  - `840ad7e`: la guarda muerta de `_releer_filas`;
  - `62bd06f`: los defectos `Decimal(0)` de `PlanFila.can_antes` y `pre_antes`.

  Ninguno cambia el comportamiento. RM6 está verificado en el origen del dato (ver el detalle). `infrastructure/security/`
  no se toca.
- **Tests:** `tests/test_f023_mutacion.py` (36 casos), los 5 commits de la revisión 1 y el doble con la firma
  keyword-only. Cumplen las convenciones (ruta en la primera línea, sin `print` y `ruff` limpio). Por muestreo, son de
  verdad: con `mut.py` en el árbol (restaurado después), los supervivientes **43, 26, 53 y 16** tumban exactamente el test
  previsto, y sin mutar dan `36 passed`.
- **El merge de `dev` (`99616ef`)** trae el arnés 1.18.0, F-013 y el backlog. No toca los ficheros de F-023.

## Checkpoints

- **C1** `[x]` con la salvedad de la condición 1.
- **C2** `[x]`:
  - F-023 es la única activa (`in_review`);
  - F-037 está bien dada de alta (`pending`, `sdd` false, 6 `acceptance`, H1 descrito) y `BACKLOG.md` está al día
    (`backlog.py --comprobar` sale 0);
  - `PUERTA TAMAÑO` en verde.
  - *Observación:* a la rama le falta `c66210e` de `dev`, que solo toca `progress/current.md`. Hay que mergearlo antes de
    integrar.
- **C3**, **C3 bis** (N/A, no se toca `docs/referencia/`) y **C3 ter:** `[x]`, sin cambios desde la pasada 1.
- **C3 quater:** **PENDIENTE**, condición 4.
- **C4** `[x]`. La trazabilidad R1-R40 sigue como en la pasada 1, y los 39 huecos tienen test con nombre
  `test_f023_t20_*`.
- **C4 ter:** N/A, porque no existe `harness/rutas_sensibles.json`.
- **C5:** `[x]` salvo T0 y T21-T24, que siguen `[ ]` como corresponde. Árbol sin temporales.

### C4 bis (mutación)

- `[x]` **Nivel y regla:** 474 candidatos, 285 evaluados. Lo recalculé de forma independiente: el alcance (2598 líneas),
  los mutantes (983) y la **muestra entera** coinciden con el JSON.
- `[x]` **RM1-RM7:** todas comprobadas (una fila por regla en el detalle). El SHA medido es `99616ef`. Lo único que ha
  cambiado después dentro del alcance es `62bd06f`, que quita la línea del superviviente 15: no hace falta repetir la
  campaña. La reevaluación del arnés en `62bd06f` da 39 muertos y 22 supervivientes, que son exactamente los equivalentes.
- `[x]` **RM5:** reproduje yo el equivalente **20**.
- `[x]` **Supervivientes sin aceptación:** 0. Hay 39 con test, 1 de código muerto quitado y 22 equivalentes. Los 22 tienen
  la aceptación del humano escrita y fechada el 2026-12-24 («ok a todo», en `progress/mutacion_F-023_supervivientes.md`,
  commit `841d153`). El dato de `ide` 0 lo leyó el líder en Sigrid (0 nodos, mínimo 1) y consta con hora. La frase
  coincide con lo que el humano escribió al coordinador.
- `[ ]` **«Cada superviviente tiene su sección de análisis completada (ninguna en `PENDIENTE`)».**
  `progress/mutacion_F-023.md` conserva las **62** cabeceras `#### Análisis (PENDIENTE del implementer)`. El análisis
  existe, pero en un fichero aparte. Eso incumple el punto al pie de la letra. Además, `harness.mutacion.analisis_escritos`
  no lo repondría en una campaña posterior. F-020, F-025 y F-026 lo escribieron dentro del informe.
- `[ ]` **Evidencias de `impl`:** los números son viejos. Ver el cambio 2.
- `[x]` **Workers:** 1, declarado.
- `[x]` **Sin veredicto (base rota):** 0.
- **Capa e2e:** N/A, por `CAPA E2E: N/A`.

## Cambios requeridos (solo `progress/`, sin tocar código ni tests)

1. **`progress/mutacion_F-023.md`: completar las 62 secciones dentro del propio informe, sin regenerar la campaña.**
   - En cada `### N.`, cambiar `#### Análisis (PENDIENTE del implementer)` por `#### Análisis`.
   - Sustituir las dos líneas `> … PENDIENTE` por la clase, el test o la evidencia y el commit de la fila N de la tabla de
     `progress/mutacion_F-023_supervivientes.md`.
   - En los 22 equivalentes, añadir «aceptado por el humano el 2026-12-24».
   - En el 15, poner «código muerto, quitado en `62bd06f`».
   - En el 24 y el 32, enlazar a F-037.
   - Comprobación: `grep -c PENDIENTE progress/mutacion_F-023.md` tiene que dar 0. Se puede hacer con un script.
2. **`progress/impl_F-023.md`, «Evidencias» (línea 135 y siguientes).**
   - Los tests de `init.sh` pasan a 8199 passed y 104 skipped, en `b3d3352`.
   - La cobertura pasa a 99,8 % (1439/1442).
   - El tiempo de la suite pasa a 5224 s.
   - En la fila de mutación, «22 equivalentes **aceptados por el humano el 2026-12-24**», en vez de «pendientes de
     aceptación».
3. **`progress/impl_F-023.md`, líneas 145-146 y 170-172.** El informe dice «ningún cambio de producción» y «No lo quito»,
   pero después `840ad7e` quitó esa guarda y `62bd06f` quitó los defectos de `PlanFila`. Hay que anotar los dos commits de
   producción posteriores a la revisión 1, con su motivo. El informe tiene que seguir dentro de las 220 líneas.

## Observaciones (no bloquean)

- **O1.** F-037 está declarada con rigor `estandar`, pero cambia el contrato público de un endpoint que escribe en
  producción. Según `rigor.json`, eso es `critico`. Lo decide el humano.
- **O2.** Hay dos tests nuevos con `pytest.raises(ValidationError)` que no miran `loc` (están en el detalle).
- **O3.** Antes de `done`: `ARNES_SIN_CACHE=1 bash harness/init.sh` completo (T24), `azure-apps` (condición 4) y el
  merge de `c66210e`. Al desplegar, la clave `mcp-sigrid` va en esta ruta y hay que avisar a Fermín.
- **Automejora** propuesta en el detalle: que C4 bis exija el análisis dentro del informe generado, y que `init.sh` avise
  de los `PENDIENTE`.
