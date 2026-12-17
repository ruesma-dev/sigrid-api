# F-023 · Detalle de la revisión (anexo de `progress/review_F-023.md`)

Revisión completa (pasada 1, principal) hasta `b19b181`. El veredicto y los cambios requeridos están en el
informe principal; aquí va el detalle que no cabe en su tope de 140 líneas.

## Requisito → test (resumen; todos pasan)

| Requisitos | Tests |
|---|---|
| R1, R2, R39, R40 | `test_f023_models.py` (39 de R2), `test_f023_route.py` (`r39_*`, `r40_*`), `test_f023_settings.py` |
| R3-R8 | `test_f023_use_case.py` (`r3`, `r4_*`, `r5`, `r6`, `r7_*`, `r8`), `test_f023_topes.py`, `test_f023_statements.py` (`r8_*`) |
| R9-R13 | `test_f023_resolver.py`, `test_f023_estructura.py`, `test_f023_use_case.py` (`r10_ejemplo_e`, `r12`, `r13`) |
| R11 | `test_f023_edicion.py` (8) |
| R14-R21 | `test_f023_fila.py`, `test_f023_des.py` (`r20_*`, 8) |
| R22-R26 | `test_f023_des.py` (oráculo del datamart, huella de MO01) |
| R27-R30 | `test_f023_compras.py`, `test_f023_precio.py` (12 de R28) |
| R31-R37 | `test_f023_transaccion.py`, `test_f023_route.py::test_f023_r31_cada_ejemplo_dos_veces` (A-D) |
| R38 | `test_f023_use_case.py` (`r38_ejemplo_a`/`b`) |

## Mutantes a mano (copia del scratchpad, 14 ficheros de F-023, `-x`)

| # | Original → mutado | Resultado |
|---|---|---|
| M1 | `reservar`: `bloquear(recurso)` antes del `MAX` → después (RM7) | MUERTO (1 fallo) |
| M2 | `_exigir_llaves` antes de leer `usu` → después (RM7) | MUERTO (1 fallo) |
| M3 | `ejecutar(... EE_UPDATE_COMPRAS ...)` antes del `INSERT` del `log` → después (RM7, «`log` el último») | **SOBREVIVE** (320 passed) |
| M4 | `cs.applock(recurso, settings.applock_timeout_ms)` → `cs.applock(recurso, 0)` | **SOBREVIVE** |
| M5 | `timeout_seconds=timeout,` → `timeout_seconds=1,` (`run_in_write_transaction`) | **SOBREVIVE** |
| M6 | `cursor_real.connection.timeout = timeout` → `pass` | **SOBREVIVE** |
| M7 | `if self._reloj() > self._limite:` → `>=` | **SOBREVIVE** |
| M8 | `pedidos[16] = str(linea.tipo)` → `pass` (`presupuesto_textos.py:293`) | **SOBREVIVE** |
| M9 | `database=request.database,` → `database="otra",` (transacción) | **SOBREVIVE** |
| M10 | `applock_timeout_ms=settings.applock_timeout_ms,` → `applock_timeout_ms=0,` (applocks de obra) | **SOBREVIVE** |

## Observaciones (no bloquean)

- **Documentación desfasada:**
  - `requirements.md` y `design.md` siguen titulados «v5, pendiente de aprobación».
  - R2, R16 y el acceptance de `features.json` («con detalle») no dicen que D5b (a) los suspende.
  - El aviso `nodo_en_raiz` usa la clave `codigo_nodo` (R12 dice `codigo`): falta documentarlo en el texto de
    `azure-apps`.
- **`EE_ARBOL` lee el árbol entero de la obra con `UPDLOCK, HOLDLOCK` y `TOP … ORDER BY ide`.** Con el índice (`obride`,
  `cod`), el bloqueo queda en la obra. Si el plan recorre el clúster por `ide`, los bloqueos de rango pueden alcanzar a otras
  obras. Conviene medir en T23 los bloqueos retenidos (`sys.dm_tran_locks`) además de `duracion_transaccion_ms`.
- **Valores que se reescriben sin cambiar:**
  - al editar un nodo, `res`/`unimed` NULL pasan a `''` aunque no se pidan (`_Escritura.nodos_editados`);
  - `EE_UPDATE_CANPRE` reescribe `pre` con el mismo valor cuando solo cambia `can`.

  Ninguno de los dos se ve.
- **`lineas` de la respuesta da las huellas del texto *resultante*, no del actual, si la previa trae cambios.** Para el
  `commit` cuentan las del actual: hay que documentarlo en el contrato.
- **Lecturas fuera de la lista blanca.** Las lecturas de la previa no comprueban `ALLOWED_DATABASES`, porque
  `model_construct` salta el validador. Es el patrón previo de F-020 y F-026: fuera del alcance de esta feature.

## Propuestas de automejora (para el humano; no aplicadas)

- `CHECKPOINTS.md`, C4: este repositorio no tiene el comprobador automático de dobles que el punto exige. Conviene portarlo
  desde `arnes-base`, o declarar el N/A de forma explícita.
- `tests/test_f023_{bytecode,estado,no_versionados,textos,veredicto}.py` son de la F-023 del arnés y comparten el prefijo
  `test_f023_rN_` con esta feature. Contaminan la trazabilidad y el mapa de la campaña. Propongo un prefijo propio del
  arnés (`test_arnes_*`) en `arnes-base`.
- `reviewer.md`, RM7: añadir de forma explícita «“el `log` el último” es un orden: muévase cada escritura tras el `log`»,
  que es el caso de M3.
