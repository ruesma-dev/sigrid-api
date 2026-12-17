Revisión completa (pasada 1, principal) de `dev` (merge-base `ea710e5`) a `b19b181`, rama `feature/F-023-presupuesto-obra`

# F-023 · Revisión del reviewer (`critico`)

**Veredicto: APROBADO CONDICIONADO.** El código de producción no tiene defectos bloqueantes. Las condiciones son
cuatro: los cambios de tests de «Antes de la campaña», la campaña de mutación, `init.sh` en verde con `.env` y T0 antes de
cualquier `commit:true`. Si falla una, el veredicto pasa a CAMBIOS REQUERIDOS sin otra revisión.

**Nivel de rigor:** `critico`, declarado en `features.json`, sin `rigor.local.json`. Exige fase RED, cobertura ≥ 90 %,
mutación exigida (uno por línea, 60 % de los candidatos acotado a [100, 300], 0 supervivientes sin aceptación del humano)
y MANUAL con su comando. La capa e2e es informativa: N/A, porque no hay `harness/servicios.json`.

**Cómo se revisó (por la máquina cargada).** No se ejecutaron `init.sh`, la suite entera ni la campaña. Sí: los 14
ficheros nuevos de F-023 (**320 passed en 13,48 s**); ruta y ajustes de las demás features más
`test_documentos_del_arnes.py` (19 ficheros, porque F-023 toca `function_app.py` y `settings.py`: **445 passed**); la
cobertura de los 5 módulos nuevos con los tests de F-023; y 10 mutantes a mano sobre una copia (`git archive`) en el
scratchpad. `git status` sigue limpio.

## Foco: seguridad e integridad de Sigrid

| Comprobación | Resultado |
|---|---|
| Interruptor cerrado por defecto | [x] `SIGRID_PRESUPUESTO_WRITE_ENABLED` vale `False` en `config/settings.py:224` y `"false"` en la muestra. Se comprueba en la ruta después de validar y antes del caso de uso (`function_app.py`, `_exigir_escritura_de_presupuesto`), y otra vez en `_exigir_llaves`, antes de leer: llave propia, `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales y `ALLOWED_WRITE_DATABASES` (si está vacía, no abre). Lo cubren los tests `r4_*` y `r40_*`. El mutante M2 (llaves movidas detrás de la lectura de `usu`) sale MUERTO |
| `commit` false por defecto | [x] `Field(default=False, strict=True)`. Sin `commit`, el doble falla si se abre la transacción (`r3`) |
| SQL parametrizado | [x] Todo son constantes con `?`. `{marcas}` y `{valores}` solo se rellenan con `?`, y las columnas son constantes. Cada sentencia pasa `DatabaseReferenceGuard` (`r33_todas_las_sentencias_pasan_el_guardia`). No hay ningún valor concatenado |
| Ningún `DELETE` | [x] No hay `DELETE` en el código. «Borrar el desglose» es un `UPDATE` (`EE_BORRAR_MED`: `med = NULL, haymed = 0`, con filtro `obride`/`amb`/`fas`), no un borrado físico. El doble rechaza cualquier SQL con `DELETE`, y `r35_*` lo verifica en las constantes |
| `infrastructure/security/` | [x] No se toca: el diff no tiene ficheros ahí. Solo **importa** `DatabaseReferenceGuard`, como F-020 y F-026 |
| Applocks y relectura | [x] El repositorio toma `SIGRID_PRESUP_<obr>` y `SIGRID_PLANIF_<obr>` (excluye F-026). Los applocks `IDE_obrparpar`, `IDE_obrparpre` e `IDE_log` se toman justo antes de su `MAX`, y el `log` va el último. Se relee con `UPDLOCK, HOLDLOCK` y se rehace el plan; la relectura campo a campo antes del COMMIT revierte con `filas_afectadas_inesperadas`. M1 (applock después del MAX) sale MUERTO; **M3 sobrevive** (ver abajo) |
| Solo ámbito de trabajo y fase 0 | [x] El modelo solo admite `ambito` 3, 5 o 7 y `fase` 0. Los `UPDATE` de `obrparpre` filtran `obride`, `amb` (el pedido) y `fas` (`FASE`=0). El `INSERT` lleva `fas` literal `0` y `amb` del conjunto {pedido} ∪ vacías ⊂ {3, 5, 7} con cabecera abierta: nunca 8, 9 ni 11. No escribe en `planif`, `obrfasamb` ni `obramb`. En `dncpro` solo cambia `can` (`WHERE dncide`). Los nodos existentes solo cambian `res`, `unimed` y `tex` |

## Checkpoints

**C1.** El primer punto queda **PENDIENTE (condición 1)**: no ejecuté `init.sh` por orden del líder. Según el implementer,
su único KO es `Falta .env` (7576 passed, 47 skipped). Segundo punto `[x]`: los 7 ficheros base existen.

**C2.** `[x]`. Solo F-023 está activa en esta rama (F-013 `blocked`). La rama es la de la feature y está al día con `dev`.
`current.md` trae solo la sección de F-023. Ninguna `done` nueva.
*Observación:* F-021 avanza en otro worktree. La regla de «una activa» la arbitra el líder.

**C3.** `[x]`:

- **Hexagonal:** el dominio solo importa `pydantic`. Que `application` importe el guardia es el patrón ya existente.
- **Primera línea con ruta:** en todos los `.py` nuevos.
- **Limpieza:** sin `print`, sin TODO y sin secretos; la única clave es `"clave-de-prueba"`, en un doble. Sin dependencias
  nuevas.
- **Base `ruesma`:** sí. `ruesma_rep` no se toca.
- **`con`/extensión:** N/A. No escribe `con` ni extensiones; lee `con` 42 por `JOIN obr`.
- **«Nada se recalcula solo»:** sí. Campo 4 de `des`, `dncpro.can`, precio de COSTE y avisos `importe_planificado_cambia` y
  `proporcionales_por_recalcular`.
- **Estados:** N/A. No hay estados `conest`; `act` y `est` de `obrfasamb` se comparan como F-026.
- **Truncado:** se comprueba en cada lectura (`ValueError`).

**C3 bis:** N/A, el diff no toca `docs/referencia/`.

**C3 ter:** `[x]`. Las decisiones del humano llevan fecha (2026-12-16) en la tabla §11 del design, y lo recomendado va
separado de lo decidido.

**C3 quater:** **PENDIENTE (condición 4)**. La spec dice «sí» a la frontera. El texto en `progress/azure-apps_F-023.md`
coincide con §10: ruta, 4 App Settings, `obrparpar`, `obrparpre`, `dncpro.can` y `log`. Aún no hay commit en `azure-apps`
(lo aplica el líder): falta su SHA en `impl` y comprobar que toca solo `sigrid_api.md` y `presupuesto.yaml`.

**C4.**

- `[x]` **Trazabilidad:** R1-R40 tienen `test_f023_rN_*` y todos pasan.
  - R16 (desglose nuevo) está suspendido por D5b (a), con test de rechazo `test_f023_r5_d5b_el_contrato_no_admite_medicion_desglose`.
    Mal numerado: es R16, no R5.
  - R41 (documentos): `ARCHITECTURE.md` y `CLAUDE.md` están hechos; `azure-apps` va con la condición 4.
- `[x]` **Sin red ni BBDD:** sin red, sin BBDD y con el entorno aislado en `test_f023_settings`.
- `[x]` **MANUAL listadas:** T0, T22 y T23, con sus comandos en `specs/F-023-presupuesto-obra/verificacion_manual.md` (sin
  secretos). `current.md` debería enlazar ese fichero (cambio menor).
- `[x]` **Dobles contra el original:** el arnés no trae comprobador automático, así que lo crucé a mano.
  - Lo que llama producción existe en el original con los mismos nombres: `execute_read_query`,
    `run_in_write_transaction(database, timeout_seconds, applock_resources, applock_timeout_ms, max_retries, work)`,
    `cursor.execute(sql, *params)`, `fetchall`, `connection.timeout`, y los 8 ajustes de `Ajustes`, que existen en
    `Settings`.
  - Riesgo, no defecto: el doble acepta `**kwargs` y aceptaría un nombre mal escrito. Es el mismo patrón de F-020 y F-026.

**C4 bis:**

- `[x]` **Nivel:** `critico`.
- `[x]` **Fase RED:** el informe pega la traza real de T1 a T17, comando y primer error; en T16 y T17 el fallo es de
  comportamiento.
- `[x]` **Cobertura, provisional:** `init.sh` del implementer da 99,4 % (1435/1444). Mi medición independiente, solo con
  los tests de F-023, da 99 % sobre los módulos nuevos (1409 sentencias, 6 sin cubrir), coherente con esa cifra. La línea
  final de `init.sh` es la condición 1.
- `[x]` **Evidencias:** están los cuatro números y la fila e2e. La mutación consta «sin medir», con el motivo.
- **Pendiente para la pasada de evidencias:** mutación (totales, recálculo, RM1-RM6, supervivientes, workers) y RM7 (ya
  adelantado abajo).
- **Capa e2e:** N/A.

**C4 ter:** N/A, no existe `harness/rutas_sensibles.json`.

**C5.** **PENDIENTE (condición 3).**

- **Tareas:** T0, T20, T21, T22, T23 y T24 siguen `[ ]`; T1-T19 tienen `[x]` y un commit cada una. T8 va dentro del
  commit de T10, declarado (D5b).
- **Árbol:** sin temporales.
- **`features.json`:** `in_review`, coherente.

Detalle (requisito → test, tabla de mutantes M1-M10 con su texto exacto, observaciones y propuestas de
automejora): [`progress/review_F-023_detalle.md`](review_F-023_detalle.md).

## Antes de la campaña (obligatorio: condición 2)

Son cambios **solo de tests**. Cada uno cierra un superviviente previsible.

1. **RM7 / M3.** En `test_f023_r27_r33_ejemplo_b_confirmado` (`tests/test_f023_transaccion.py:117`), exigir
   `repo.escritas()[-1] == "tx_insert_log"` y el orden de los pasos 2-7 del design §8. Hoy solo lo comprueba el ejemplo A,
   que no tiene `dncpro`.
2. **M4, M5, M9, M10 (parámetros de la transacción).** El doble ignora `timeout_seconds`, `database` y
   `applock_timeout_ms`, en el repositorio y en `EE_APPLOCK` (`f023_dobles.py:205`, `:375`). Hay que afirmarlos contra
   `ajustes_de_escritura()` en un test de `r32`. Mejor aún: que `con_transaccion` tenga la firma keyword-only del real.
3. **M6.** Afirmar `cursor.connection.timeout == default_write_timeout_seconds` tras confirmar.
4. **M7.** Probar el filo del reloj, `limite` exacto (120,0): con `>`, a 120,0 todavía no se agota.
5. **M8 y las ramas sin cubrir:**
   - cambiar `tipo` de una línea existente (`presupuesto_textos.py:293`) y rama `303->306`, que es rendimiento ausente y
     línea sin rendimiento;
   - `update_presupuesto_use_case.py:529`: un `commit` que mezcle fila existente actualizada y fila nueva;
   - `:584`: un `commit` que solo edita nodos, sin filas;
   - `:356`: excepción genérica relanzada;
   - `presupuesto_statements.py:1004`: guarda de `construir_log`. Es una línea defensiva: matarla con test, no quitarla
     (RM6).
6. **Elementos solo de import** (constantes SQL, `frozen=True`, decoradores). El primer mutante se cortó por esto. Antes
   de lanzar, el líder decide si la campaña excluye esas líneas o las juzga con la suite de F-023. Si no, el coste
   (2.190 s de base por mutante) hace la muestra de 100 a 300 inviable con la máquina cargada.

## Condiciones del APROBADO

1. `ARNES_SIN_CACHE=1 bash harness/init.sh` en verde con `.env`, ejecutado tras los cambios de tests.
2. Los cambios de «Antes de la campaña», con commit en la rama. Después, la campaña de mutación (T20) y la **pasada de
   evidencias** del reviewer: totales, RM1-RM6, supervivientes y RM7 (repetir M1-M3).
3. **T0 en el escritorio antes de cualquier `commit:true` (T23).** T6 y T9 se implementaron con lo medido en producción,
   antes de T0, contra el orden de `tasks.md` («T6 (tras T0)»). Si T0 contradice R11-R28, se PARA y se rehace la spec,
   como dice T0. Hasta entonces, despliegue con la llave cerrada y solo previas (T22).
4. El líder aplica `progress/azure-apps_F-023.md` en un commit aparte de `azure-apps` (`pull --rebase` antes) y anota el
   SHA en `impl` (C3 quater). Al desplegar, la clave de función `mcp-sigrid` va en esta ruta, con el aviso a Fermín
   (decisión del 2026-12-17).
