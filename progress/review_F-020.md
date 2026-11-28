<!-- progress/review_F-020.md -->
Revisión de evidencias desde `27eea2c` (pasada de evidencias) · delta `27eea2c`..`1b7765a`: T15 del implementer (`ca76c80`..`eba059e`) y `1b7765a` (papeleo de F-024 del líder)

**F-020 · Veredicto: CHANGES_REQUESTED** (segundo de la feature: el último ciclo que queda, según el líder).
Motivo único: **uno de los cinco «equivalentes» no lo es** (statements :213, `prec 60 → 61`), y lo que lo distingue es
un **500 con una petición que el modelo admite**, donde R24/R35 piden un 400 (§4). Todo lo demás está bien (§1-§3, §5).
`init.sh` **no se lanzó**: la campaña de F-025 sigue viva (pid 23412 y su `coverage run`, desde las 08:03) aunque
`--estado` diga «Sin campaña» (anexo §H); para rechazar no hace falta, y lo correrá la próxima pasada.

Pasada principal: **APPROVED** sobre `27eea2c` (ciclo 2 de 2, `d4e85b5`; informe: `git show d4e85b5:progress/review_F-020.md`).
Comandos, salidas y tablas de esta pasada: **`progress/review_F-020_evidencias.md`** (anexo).

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (sin `rigor.local.json`; el delta no lo toca).
Mutación exigida: uno por línea, 60 % de los candidatos en [100, 300], semilla 20261030; cero supervivientes sin la
aceptación escrita del humano. Capa e2e informativa: `CAPA E2E: N/A` y ningún requisito `(capa: e2e)`.

## Cambios requeridos

1. **`progress/mutacion_F-020.md` §1 (statements :213) y la lista de equivalentes de `impl_F-020.md`:** el análisis es
   falso. «Ningún producto ni cociente necesita 60 dígitos» no vale: `(importe / can).quantize(1E-10)` necesita las
   cifras enteras del cociente + 10, y el modelo no acota importes. Reproductor (anexo §E bis): oferta con `dto` 10,
   `precio_neto` 0,9, `importe` 5e44 y línea con `cantidad` 0,000001 (las dos válidas por R13/R19): **original →
   `decimal.InvalidOperation` → HTTP 500** «Error interno ejecutando sigrid/comparativo.» (`details.type`
   `InvalidOperation`); **mutante → 400 `ofertas_no_validas`**. Ventana: `importe / cantidad` con 51 cifras enteras. El
   análisis nuevo dice eso, con su traza, y deja de llamarlo equivalente.
2. **Cerrar el borde, decidido con el humano** (lo trae el líder), porque hoy R24 («SI no se cumple … ENTONCES fallo de
   oferta `totales_no_cuadran`») y R35 (errores de dominio, 400) fallan con entradas que el modelo deja pasar; sin
   mutante, también hay 500 desde ~10^50 € con `dto` y ~10^58 € en cualquier oferta (y una de 5·10^57 € que cuadra
   pasaría entera). Una de dos:
   - **(a) Arreglo:** test RED con el reproductor que exija 400 (por la ruta), y que ninguna entrada válida para el
     modelo acabe en `InvalidOperation`: o acotando magnitudes en el modelo (enmienda de R13/R19/R24 y §8.12 de
     `sigrid_api.md`; 400 «Solicitud invalida.» por R1) o haciendo que `fallos_de_cuadre` no lance. Toca el alcance: la
     campaña se repite (RM1; `--incremental` caerá a completa, ~10 h como esta) y :213 sale muerto o con su
     equivalencia demostrada **dentro de las cotas nuevas**.
   - **(b) Aceptación escrita del humano** en `progress/` de la limitación (500 a partir de esas magnitudes) y de :213
     como «justificado, no equivalente». Sin código ni campaña nuevos; solo el cambio 1.

## 1. Delta de producción (`ff07820`): es código muerto, no un requisito sin implementar

- **`bloquear` de `idempotencia`.** Desde el recomendado del ciclo 1 (`1433117`), `EC1_IDEMPOTENCIA = LC13_IDEMPOTENCIA`
  (el mismo objeto): el ternario devolvía lo mismo en sus dos ramas. **El diseño no pide bloqueo en EC1**: design §7.1
  dice «`EC1` repite LC13 (idempotente o conflicto sin escribir, R31)», y el `UPDLOCK, HOLDLOCK` solo lo pone en EC2
  (§7.2) y EC4-EC8 (§7.3). R31 pide «se comprueba otra vez **bajo el applock**»: es `SIGRID_REFEXT_46`, el primero de
  `APPLOCKS_COMPARATIVO`, `Exclusive` (`sql_server_repository.py:335`), tomado por el repositorio antes de llamar a
  `work`; y ningún otro caso de uso escribe `dco`. La protección la da el applock, como dice el diseño.
- **`EC1_IDEMPOTENCIA` sigue**, como alias con el nombre de design §7: entra en `todas_las_sentencias()` (guardia de
  bases) y dos tests atan EC1 = LC13 sin `UPDLOCK` (`test_f020_statements.py:824` y `:879-880`). No es código muerto.
  **La traza sigue cierta**: design §7, `docs/ARCHITECTURE.md:316-318`, `azure-apps/sigrid_api.md` §8.12, T12 de
  `tasks.md` y `verificacion_manual.md:129`.
- **Clave `ide` del dict de entes:** nadie la lee (`validar_ofertas` usa `tip` y `fecbaj`; `construir_comprv`, `tip`;
  `_fichas`, `cod` y `res`). Ninguna de las dos es una guarda (RM6 no aplica a lo quitado); los tests de F-020 pasan.

## 2. Resto del delta

- **Tests nuevos** (`tests/test_f020_mutacion.py`, 26): nombran línea y mutante, pero comprueban **conducta del
  contrato** (límites de R13/R19, ± 0,01 de L2, el `esperado`, el `cod` de la naturaleza, NULL = 0, `''` ≠ NULL, `rac`
  seguidos, reloj que no empieza en 0). Tres atan invariantes de diseño (dataclasses `frozen`, un marcador en
  `todas_las_sentencias()`, el `0` de `comlinide > ?`): funciones públicas, baratos; aceptables.
- **Doble** (`2cdb683`): dentro de la transacción solo admite las `tx_` y las cuatro de la idempotencia (EC1 = LC13,
  LC13A-C), justo lo que design §6-§7 deja dentro. **Más fiel**: lo que devuelve no cambia (aridad con `assert`), y
  antes renombraba a `tx_` cualquier lectura de fuera, lo que tapaba un `MAX` sin bloqueo (:563). El `assert` sale por
  `work`, el doble restaura el `Mundo` y el test cae.
- **Papeleo:** T15 `[x]`, `mutacion_F-020.md` (de la herramienta, completado a mano) e `impl_F-020.md` (217/220).

## 3. La campaña contra C4 bis (todo en orden salvo :213)

| Punto | Resultado |
|---|---|
| Regla del nivel | ✓ 607 → 338 (uno por línea) → 203 = ⌈0,6 · 338⌉, en [100, 300]; semilla 20261030 |
| Recálculo puro | ✓ `harness.alcance` + `generar_mutantes` + `seleccionar`: 2.132 líneas, 607, 338, 203; muestra **idéntica mutante a mutante** a la del estado (anexo §A) |
| Números entre sí y con el estado | ✓ 196 + 7; 35.379 / 203 = 174,3; 167 por subconjunto + 36 con la suite entera, que son **exactamente** los 36 de líneas que corren al importar (contados con `ast`); 36 + 7 = 43 (§B) |
| Campaña válida | ✓ sin «⚠ CAMPAÑA NO VÁLIDA», base rota 0, base verde (1.152,7 s), serie, selección validada, timeout 2.400 s ≥ 2 × base, 0 timeouts, indeterminados ni podados, criterio `codigo_1` |
| RM2 / coste | ✓ media con la suite entera 701,3 s contra base 1.152,7 s (0,61); coste por mutante 174 s |
| Muertos comprobados | 9,8 h (> 60 s): sin reejecutar la campaña; **RM4 sobre los 196 muertos** con solo tests de F-020: ✓ **196 de 196 con código 1**, en HEAD y en `ff07820` (§C) |
| RM1 | ✓ medido `ff07820…` (estado y mapa); después solo tests y papeleo: alcance de HEAD idéntico |
| Supervivientes | ✓ reproducidos por el implementer (`repro*.txt`); yo, los 7 en HEAD: 3 mueren con los tests nuevos, 4 siguen (§D) |
| Pasada 1 | 3 timeouts por un `--timeout` fijo (2.400 s) **por debajo** de 2 × su base (3.022 s); eran supervivientes, cerrados |

**¿Fabricó muertes la máquina compartida?** Solo podía en los 36 juzgados con la suite entera (34 de importación y 2
que murieron al revalidar): un `test_f059_*` que cae bajo carga da código 1. Los 160 de subconjunto, no: ese subconjunto
corrió verde sin mutar justo antes. El rejuzgado (§C) **lo descarta**.

## 4. Los cinco equivalentes (no cuatro): opinión para el humano

Son cinco: el «de `_decimales`» es models :89 y el de `fallos_de_cuadre`, statements :213. Reproducidos: :213 y :558 a
mano en el árbol; :522, :89 y :402 en la copia; todos exit 0 con los tests de F-020 (anexo §E).

| # | Mutante | Opinión |
|---|---|---|
| E1 | statements :213 `prec = 60` → `61` | **NO equivalente** (cambio 1). Con importes realistas no difiere (su diferencial: 0 de 40.000; el mío: 976.351 cocientes de > 60 cifras, 0), pero en el borde de magnitud sí, por la ruta: 500 contra 400 |
| E2 | statements :522 `iva is None` → `not iva` | **Equivalente demostrado** por el tipo: `Mapping[str, tuple[int, Decimal]]` y su único productor (use case :455) arma siempre una tupla de dos, verdadera valga lo que valga. Aceptar |
| E3 | use case :402 `o.empleado is not None` → `o.empleado` | **Equivalente demostrado**: `min_length=1` y `_Estricto` quita blancos; la ruta usa `model_validate` (no hay `model_construct` de la petición). Lo ata `test_f020_t15_empleado_vacio_no_llega_al_caso_de_uso`. Aceptar |
| E4 | use case :558 `idempotente is not None` → `idempotente` | **Equivalente demostrado**: `None` o un `ComparativoResultado`, cuya MRO (`BaseModel`, `object`) no define `__bool__` ni `__len__` (medido). Aceptar |
| E5 | models :89 `max(0, …)` → `max(1, …)` | **Equivalente demostrado**: `_decimales` es privada y solo la usa `_como_mucho` con topes 2, 6 y 10; el mutante solo cambia 0 por 1; NaN e infinitos no llegan (`allow_inf_nan=False`); magnitudes enormes dan exponente positivo, 0 contra 1, igual. Aceptar |

**RM5 (uno, elegido por mí): E1, y no se sostiene.** Su demostración se reproduce (0 de 40.000), pero solo cubre
importes de hasta 10^7. **RM3:** ningún declarado equivalente salió muerto en ninguna pasada (los dos estados).

## 5. RM6 y RM7

- **RM6:** lo quitado en `ff07820` no son guardas. Las guardas nuevas del ciclo 1, quitadas en la copia: las tres caen
  con tests de F-020 (anexo §G); los mutantes de `_Contado` mueren (`rm6b.txt`).
- **RM7:** nueve mutaciones de orden, cada puerta bajada un paso por colaborador: R4 tras construir y tras ejecutar el
  caso de uso; R4-R6/R8 tras la lectura de `usu`; R9c tras LC2; LC13 tras las líneas y tras las ofertas; EC1 tras
  EC2-EC8 y tras los `INSERT`; R33 tras el COMMIT. **Las nueve en rojo, con tests de F-020** (anexo §F).

## Checkpoints (pasada de evidencias)

- **C1** sin ejecutar (§ cabecera); ficheros del arnés [x]. **C2** [x] una activa · [x] rama · [x] `current.md`
  (desfasado: observación) · [x] `history.md`. **C3** [x] capas · [x] primera línea · [x] sin prints, TODOs ni secretos
  · [x] SQL con `?`. **C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: nada atribuido a personas en el delta.
  **C3 quater** N/A: no cambia lo que la API expone. **C4** [x] sin red ni BBDD · [x] dobles fieles (§2).
- **C4 bis** [x] rigor · [x] fase RED (trazas de T15 en `repro2.txt`) · [x] cobertura (principal) · [x] totales
  verificados · [x] supervivientes reproducidos · [x] muertos comprobados (RM4) · [x] coste · [x] cabecera válida · [x]
  RM1 · [x] RM2 · **[ ] RM5: el equivalente muestreado (E1) no lo es** · [x] RM6 · [x] RM7 · **[ ] análisis de
  supervivientes: el de :213 es falso** · [x] Evidencias (observación) · N/A capa e2e (`CAPA E2E: N/A`).
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`. **C5** [x] commits `F-020 T15: …` · [x] árbol limpio.

## Cobertura: requisito → test

Sin cambios desde la principal (su tabla, en `d4e85b5`); los 323 tests de F-020 pasan en HEAD. Los de T15 cubren R13 y
R19 (límites y `strict`), R24 (L2, T3), R16, R23 y R25 (naturaleza, `prepma`, `''`, `entres`), R30, R31 y R12d (`MAX`
bloqueado, estado de cada oferta, `rac`), R8c y R36 (reloj, traza). **R24 en el borde de magnitud: sin test** (cambio 2).

## Observaciones (no bloquean)

1. **T15 `[x]`** es condicional: «supervivientes 0 o justificados por el humano», y hay cuatro equivalentes por aceptar.
2. **El estado de la campaña** (`mutacion_F-020.json`) se movió al scratchpad: un `--incremental` no lo encontrará.
3. **«Evidencias» de `impl_F-020.md`:** dice 297 tests (son 323 con `test_f020_mutacion.py`) y no lleva los workers.
4. **`progress/current.md`** aún cuenta T15 como bloqueada; **`1b7765a`** (F-024) viaja en la rama de F-020.
5. **Centinela de F-025** borrado con la campaña viva (anexo §H): `init.sh` creería que no hay campaña.

## Automejora (propuesta, no aplicada; para `arnes-base`)

- **`harness/mutacion.py`:** guardar por mutante, en el estado, cómo se juzgó (subconjunto, suite, revalidado) y el
  primer test que cae; y avisar si `--timeout` fijo queda por debajo de 2 × la línea base.
- **`reviewer.md`, RM5:** en un equivalente «medido» con un diferencial aleatorio, probar además los **bordes del
  dominio que admite el modelo** (magnitudes, ceros, vacíos), no solo el rango realista del muestreo.
