<!-- progress/review_F-020.md -->
Revisión completa (pasada 1, principal) · `dev...HEAD` = `b57a5ae`..`ef90dcf` (rama `feature/F-020-alta-comparativo`)

**F-020 · Veredicto: CHANGES_REQUESTED** (ciclo 1 de 2).

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (sin capa local `rigor.local.json`). Exige fase RED,
cobertura ≥ 90 % de lo cambiado, mutación exigida (uno por línea, 60 % acotado a [100, 300], 0 supervivientes sin OK del
humano), e2e informativa y verificaciones `MANUAL (humano)` con su comando.

**`ARNES_SIN_CACHE=1 bash harness/init.sh`: ROJO** (exit 1) sobre `ef90dcf`: `1 failed, 5484 passed` con `-x`, en
`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (arnés, F-059; no lo toca F-020). Suelto pasa (`98 passed`): tiempo
bajo carga. Los 291 de F-020 pasan. La pasada siguiente necesita init.sh entero en verde. Puertas: cobertura 100 %.

Leído en el código: módulos nuevos, ruta, ajustes, dobles y tests, contra la spec v4, M78-M98, el esquema de T0 y el adaptador.

## Cambios requeridos

1. **R31/R34 rotos en producción: una repetición idempotente da 500.** `LC13A_COMPARATIVO`
   (`application/use_cases/comparativo_statements.py:816-818`) selecciona 4 columnas (`c.ide, c.cod, c.res, m.obride`)
   y `create_comparativo_use_case.py:520` lee `cabecera[0][4]` (`dnc.ide`). El doble (`tests/f020_dobles.py:198-200`)
   devuelve 5 columnas, así que la suite pasa en verde falso. **Reproducido** en el scratchpad con un doble que devuelve
   las columnas de la SQL: `IndexError: tuple index out of range` en la previa repetida (y igual en EC1, dentro de la
   transacción). T19 §3.5 lo habría cazado ya en producción. Arreglo: `m.dncide` en LC13A y que el doble conteste
   exactamente las columnas de cada sentencia (mejor con un `assert` de aridad, ver «Automejora»).
2. **`RIGHT(cod, LEN(cod) - LEN(?))` puede fallar según el plan** (`comparativo_statements.py:826-830`, LC14 = EC2 =
   EC3, en el `SELECT` y en el `WHERE`). SQL Server da el error 536 con longitud negativa y no garantiza el orden de
   evaluación de los predicados: con un `con` de esa empresa y `tip` más corto que el prefijo, la previa o el alta pueden
   romper (500) sin cambiar el código. Usar `SUBSTRING(cod, LEN(?) + 1, 40)`, que nunca falla, como F-008 y F-009
   (`factura_statements.py:429`, `albaran_compra_statements.py:258`), también dentro del `NOT LIKE`.
3. **`precio_neto_sin_dto` (R19, T7) no existe y la desviación no está declarada.** R19: «sin `dto`, si viene, igual a
   `precio`, si no `precio_neto_sin_dto`»; T7 lo pone en `validar_ofertas` «con su índice». El código lo rechaza en el
   modelo (`domain/models/comparativo_models.py:144-145`) como 400 sin `codigo`. O se implementa como fallo de oferta
   (con `necesidad`, en `CODIGOS_OFERTA` y en §8.12 de `sigrid_api.md`), o consta el OK escrito del humano a la
   desviación y se enmiendan R19/T7.
4. **V9 relaja R20 sin medir ni preguntar.** `create_comparativo_use_case.py:443-444` admite entes con `emp` 0; R20 y
   §8.12 dicen «sin baja de la empresa». O se sigue la spec, o se mide (una lectura: `emp` de los `con` 5/40 de los
   `dco.entide` de 2026) y el humano aprueba enmendar R20 y §8.12. No se deja para T18 con la llave ya desplegada.
5. **`entres` (y `diremp1`) salen de `raz` contra la medición.** M83: en las ofertas `entres` = `con.res` del ente
   (93 %); el `prv.raz` 100 % es de F-015 (albaranes sin contrato), no de ofertas, y de `ref.raz` no hay medida. El 58 %
   de las ofertas son `ref` (ficticios incluidos) y el datamart reconoce los ficticios y nombra al proveedor por
   `dco.entres` (`datamart-seg-anual/etl_sigrid/infrastructure/postgres/sql/compras/08_comparativos.sql:84,123`): un
   `entres` vacío o distinto rompe OBJETIVO/OFICINA TÉCNICA aguas abajo. Medir (solo lectura) `dco.entres` frente a
   `con.res` y a `prv.raz`/`ref.raz`, separando `prv`, `ref` y ficticios, y copiar la que reproduce la UI (D13),
   dejando la medida en `progress/`.
6. **R8c: la traza no permite la extrapolación de T19.** (a) `sentencias` cuenta solo los `INSERT`
   (`create_comparativo_use_case.py:573`); R8c pide las sentencias de la transacción, y dentro hay además EC1, EC2-EC8
   y 7-8 relecturas. (b) La duración (`:578-598`) incluye abrir la conexión y esperar los applocks. Como **cota
   superior** vale para «< ½ `APPLOCK_TIMEOUT_MS`» (el adaptador toma los applocks y no se toca), pero la regla de
   `verificacion_manual.md` §3.3 (duración / sentencias × 60) aplicada a una grabación de 8 `INSERT` multiplica por 60
   la conexión, los applocks y las lecturas: falsa alarma casi segura. Pedido: trazar también la duración de `work`
   (de tras los applocks a antes del COMMIT), contar todas las sentencias (y los `INSERT` aparte), reescribir §3.3
   para extrapolar solo lo que crece con el tamaño, y decir en §8.12 qué incluye cada cifra.
7. **`progress/current.md`:** el título dice `in_progress` (la feature está `in_review`) y las MANUAL T18-T19 no
   apuntan a sus comandos (`specs/F-020-alta-comparativo/verificacion_manual.md` §0-§3), que C4 exige allí.

## Recomendado (no bloquea; si se toca lo de arriba, conviene aprovechar)

- EC1 con `UPDLOCK, HOLDLOCK` sobre `dco` (`comparativo_statements.py:824`) no está en el diseño (F-009: E1 = L11 sin
  pista; ya serializa `SIGRID_REFEXT_46`); sin índice en `synckey` retiene todo `dco` mientras dura el alta. Quitarla.
- EC2/EC3 con `LEFT(...) = ?` no son sargables: el `HOLDLOCK` cubre todo el `tip` de la empresa; un `LIKE` con el
  prefijo escapado (`ESCAPE`) acota el rango. T3 agrupa por el texto del `iva` (`:242`), no por `ivaide`.
- LC15A/LC15B copian L15D/L15C en vez de importarlas (design §2). §8.12 no cita `regla` ni el 400 sin `codigo` de R2.
- Para T18-T19: `bantipide` de un `ref` (UI 1, M83; API 0 por la spec); `actividad` sin filtrar `numemp`; primer
  `INSERT` multifila con `text`/`image` que mezcla `NULL` y valor entre filas (`dirdir1` de `ref` y `prv`).

## Desviaciones declaradas por el implementer

| Desviación | Juicio |
|---|---|
| `.env.example` no existe y no se creó | Aceptable: no existe ni ha existido (`git log --all`); los cinco ajustes están en `local.settings.sample.json` |
| R2 en el modelo (400 sin `codigo`) y segunda barrera `precios_no_emparejados` | Aceptable: es lo que dice R2; la barrera solo se alcanza saltándose el modelo |
| `en_bloques(tabla, …)` solo con las ocho tablas · `regla` en cada fallo de cuadre | Aceptables: endurece R32; `regla` es diagnóstico sin importes |
| IVA no leído ⇒ sin T3 ni L3 de esa oferta | Aceptable: ya cae por `iva_no_valido` y sin tasa no hay qué comparar |
| Duración alrededor de `run_in_write_transaction` | Cota superior válida para el umbral; insuficiente para T19 (cambio 6) |
| V9 (`emp` 0) · `entres` = `raz` | No aceptables sin medida ni OK (cambios 4 y 5) |
| `rac.res` constante «Oferta recibida» (design: el de `conpro`) | Aceptable: valor medido en M96; anotado |

## Puntos del humano, comprobados en el código

- **No calcula ni elige:** ningún constructor calcula un importe (`construir_dcopro`: `tar`=precio, `pre`=neto de la
  app, `tot`=importe, `ivacuo`=cuota; `construir_dco`: totales tal cual). `fallos_de_cuadre` solo compara y su
  `esperado` no sale de `validar_ofertas`. Defectos solo los decididos (empleado D9, `cocide` 0, `ivaide` 0 D23). ✓
- **D20 (b)** ADEF ⇒ `estado_no_admitido` ✓ · **D19 (a)** REB ⇒ `rac` 1622 1→3 + `log ope 5` ✓ · **D21**
  `empresa_en_ute` antes de leer la obra ✓ · **D22** ±31 días en comparativo y ofertas ✓ · **D23** ✓.
- **Precios por `necesidad`** (modelo, `emparejar_precios`, `numerar`) ✓; conflicto ✓; idempotente roto (cambio 1).
- **Transacción:** applocks en el orden de design §7 (compatible con F-008/F-009/F-006: `con` antes, `log` el último),
  bloques ≤ 2.099 parámetros y ≤ 1.000 filas, relectura antes del COMMIT, ni `UPDATE` ni `DELETE` ✓.
- **Trazas** sin textos, nombres, CIF ni importes ✓ (el `logger.exception` de la ruta es el de F-008). **Errores**:
  solo `totales_no_cuadran` lleva importes ✓. `infrastructure/security/`, puerto y adaptador sin tocar; `function_app.py`
  solo añade (72+/0−) ✓.
- **`azure-apps` `19062db`:** solo `sigrid_api.md`, commit aparte, sin push (`main` ahead 2: el otro es F-084 ajeno);
  dice lo que hace y lo que no (no calcula, no lanza firmas, no toca la DNC) ✓.

## Checkpoints

- **C1** [ ] init.sh en rojo por un test inestable de F-059 (arriba) · [x] ficheros. **C2** [x] una activa · [x] prioridad · [x] rama ·
  [x] `current.md` de la sesión (título: cambio 7) · [x] `history.md`.
- **C3** [x] hexagonal (application importa el guardia como F-008/F-009) · [x] primera línea · [x] sin prints, TODOs,
  secretos ni dependencias · [x] base `ruesma` · [x] `cod/res/fec/tip/est` en `con` · [x] nada a medias (alta
  completa, sin stock ni `canser`) · [x] estados contra `conest` (R12b); la lista admitida es D16/D20 · [x] SQL con `?`,
  `truncated` comprobado.
- **C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** [x]: las decisiones D1-D23 llevan «humano, 2026-11-26» y
  separan recomendado y decidido. **C3 quater** [x] ×4 (ver arriba).
- **C4** [x] trazabilidad (tabla abajo) · [x] sin red ni BBDD · [ ] MANUAL en `current.md` con su comando (cambio 7) ·
  [ ] **dobles fieles al original**: la fila de LC13A trae una columna que la SQL no selecciona (cambio 1); métodos y
  firmas del doble sí cuadran con `SqlServerRepository` (no hay comprobación automática en este repo: cruzado a mano).
- **C4 bis** [x] rigor `critico` declarado · [x] fase RED: trazas reales de T1-T13 (`84a1312` y el informe actual;
  T12 con 23 `NotImplementedError`, T8 con un fallo de lógica) · [x] cobertura: `PUERTA COBERTURA` 100 % de 1.005 líneas (umbral 90 %) · [x] «Evidencias»
  con tests, cobertura y tiempo; la fila de mutación, por fase · **pendiente: pasada de evidencias**: totales de
  mutación verificados, reejecución o recálculo, coste por mutante y workers, cabecera de campaña válida, RM1-RM7 y
  análisis de supervivientes · capa e2e N/A: `CAPA E2E: N/A` y ningún requisito `(capa: e2e)`.
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`. **C5** [x] un commit `F-020 Tn:` por tarea hecha · [x] árbol limpio · [x] `features.json` · `tasks.md`: T15 y T20
  pendientes por fase, T18-T19 MANUAL tras el despliegue (el choque C4/C5 de F-010, pendiente del humano).

## Para el reviewer de evidencias (tras el APPROVED y la campaña)

RM7 aplica (orden como requisito central): bajar un paso cada puerta y exigir rojo con tests de F-020 — R4 en la ruta
antes del caso de uso; R6/R8 antes de la primera lectura; R9c antes de LC2; LC13 antes de leer líneas y ofertas; EC1
antes de EC2/INSERT; relectura (R33) antes de volver de `work` (COMMIT). Más RM1 (SHA), RM2, RM5 (uno), RM6.

## Cobertura: requisito → test (todos pasan; nombres `test_f020_<r>_*`)

| Requisitos | Tests |
|---|---|
| R1, R2, R13, R19, R24 (formato), R34, R35 | `test_f020_models.py` (46) y `test_f020_route.py` (`r1_r2_r35_*`, `r35_*`) |
| R3, R4, R5, R6, R7, R8, R37 | `test_f020_use_case.py` (`r3_r34_*`, `r4_r5_*`, `r5_*`, `r6_*`, `r7_*`, `r8_*`), `test_f020_route.py` (`r4_*`), `test_f020_settings.py` |
| R8b, R30, R32, R33, R8c | `test_f020_statements.py` (`r8b_*`, `r32_*`), `test_f020_transaccion.py` (`r8b_*`, `r30_*`, `r32_*`, `r33_*` ×10, `r8c_*` ×2) |
| R9, R9b, R9c, R10, R11, R12, R12b, R12c, R12d | `test_f020_statements.py` (`r9b_*`, `r9c_*`, `r10_*`, `r12b_*`, `r12c_*` con D20 (b), `r12d_*`) y `test_f020_use_case.py` |
| R14-R17, R20, R21 | `test_f020_statements.py` (`r14_*`, `r15_*`, `r16_r23_*`, `r17_*`, `r20_*`), `test_f020_use_case.py`; R21: `r18_r21_r22_r23_*` |
| R18, R22-R29 | `test_f020_statements.py` (`r18_*`, `r22_*`, `r24b_r25_*`, `r26_*`, `r27_*`, `r28_*`, `r29_*`, `t0_*`) y `test_f020_transaccion.py` |
| R24 (cuadre) | `test_f020_statements.py` (`r24_*` ×14: M94/M95, `I21RCC`, un céntimo por regla, T3 por IVA) |
| R31 | `test_f020_use_case.py` (`r31_*` ×5), `test_f020_transaccion.py` (`r31_*`): **verde falso** en el idempotente (cambio 1) |
| R36 | `test_f020_use_case.py` (`r36_*` ×3), `test_f020_route.py` (`r36_*`) |
| R38 (documentación) | Sin test: revisado a mano (§4, §7.6, §8.12, §9.6, §10; `ARCHITECTURE.md`, mapa de `CLAUDE.md`) |

## Automejora (propuesta, no aplicada)

- **C4 (dobles), vale para `arnes-base`:** «(d) un doble que contesta por SQL devuelve tantas columnas como selecciona
  la sentencia» (`assert` de aridad en el `execute_read_query` y el `Cursor` dobles). Aquí era un 500 en el idempotente.
- **reviewer.md:** cruzar con la SQL del código la columna de origen que mide cada `Mxx` (caso `entres`, cambio 5).
