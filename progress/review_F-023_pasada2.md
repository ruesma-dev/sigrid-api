<!-- progress/review_F-023_pasada2.md -->
# F-023 · Revisión 2 (evidencias): detalle

Complementa `progress/review_F-023.md`. Revisión incremental desde `b19b181` hasta `841d153`. Todo lo de aquí se ha
medido. No se ha copiado de los informes.

## Recálculo independiente de la campaña (C4 bis)

Script propio en el scratchpad (`harness.alcance.parsear_diff` + `filtrar_produccion` sobre `git diff 75ac2f5 99616ef`,
`generar_mutantes` sobre `git show 99616ef:<f>` y `seleccionar` con la regla de `critico`, semilla `20261030`):

| Fichero | Líneas (informe / mío) | Mutantes (informe / mío) |
|---|---|---|
| `presupuesto_compras.py` | 92 / 92 | 35 / 35 |
| `presupuesto_statements.py` | 1091 / 1091 | 390 / 390 |
| `presupuesto_textos.py` | 366 / 366 | 192 / 192 |
| `update_presupuesto_use_case.py` | 647 / 647 | 190 / 190 |
| `config/settings.py` | 9 / 9 | 4 / 4 |
| `presupuesto_models.py` | 320 / 320 | 164 / 164 |
| `function_app.py` | 73 / 73 | 8 / 8 |
| **Total** | **2598 / 2598** | **983 / 983** |

- **Candidatos y tope:** 474 candidatos, tope 285 (60 % de 474, entre 100 y 300). Coincide con el informe y con
  `rigor.json` (`fraccion_mutantes` 0.6, `min` 100, `max` 300, semilla `20261030`).
- **Muestra:** las 285 claves (fichero, línea, columna, operador, mutado) son **idénticas** a las del JSON (0 de diferencia).
- **Informe y JSON:** 223 muertos y 62 supervivientes en los dos. Los 62 encabezados `### N.` del `.md` coinciden en orden,
  fichero, línea, operador y texto mutado con los no muertos del JSON.
- **Tiempo:** la suma de `segundos` del JSON da 15.117 s; el resto hasta 19.289 s es el mapa (320 s), la línea base (101 s)
  y las 47 revalidaciones con la suite entera. No se ha reejecutado: la campaña pasa de 60 s y la orden del líder lo prohíbe.

## RM1-RM7

| Regla | Resultado |
|---|---|
| RM1 | **Medido:** `99616ef`. **HEAD:** `841d153`. Desde la medición, el único cambio de producción dentro del alcance es `62bd06f`: quita los defectos de `PlanFila` (`statements:719-720`), justo la línea del superviviente 15, sin mover el número de líneas. El resto son tests y papeleo. `reevaluacion.log` (arnés, HEAD `62bd06f`) vuelve a juzgar los 61 que quedan: 39 muertos, 22 supervivientes. No hace falta repetir la campaña |
| RM2 | Línea base 100,6 s y media 67,7 s (0,67 veces la base, con un 78 % de muertos y `-x`: es el caso legítimo). 285 × 67,7 = 19.294 s, que cuadra con los 19.289 s del total |
| RM3 | Muestreé dos muertos de aspecto equivalente. `statements:324` (`est == 0` → `!= 0`) y `use_case:568` (`f[0]` → `f[1]`, es decir `padide`) cambian el comportamiento. Ningún equivalente sale muerto |
| RM4 | `mut.py` en el árbol, con restauración: 43 (`- arranque` → `+`), 26 (`17` → `18`), 53 (`gt=0` → `gt=1`) y 16 (`or` → `and`). Cada uno tumba exactamente el test previsto (16: los dos casos). Sin mutar: `36 passed`. Después, `git status` limpio |
| RM5 | Elegí el 20 (`suma if suma is not None` → `suma if suma`) y lo reproduje leyendo el código y midiendo. `precio_des` suma partiendo de `Decimal(0)`, así que nunca da `-0` (`Decimal(0) + Decimal('-0.00')` = `Decimal('0.00')`). `plan.pre` solo sale por `float()` (`use_case:506, 532, 578`) y por comparaciones de valor (`statements:798, 838, 848`). Es equivalente |
| RM6 | `840ad7e` quita `if not esperadas: return` de `_releer_filas`. Es un atajo, no una defensa de datos: `_unicos([])` y `_trozos([])` dan `[]`, así que no sale ninguna sentencia. Lo fija `r37_commit_que_solo_edita_nodos` (`tx_releer_filas` ausente). `62bd06f` no quita ninguna guarda: los dos constructores de producción pasan los dos campos, y uno que falte da `TypeError` |
| RM7 | M3 (el `UPDATE` de `dncpro` detrás del `INSERT` del `log`), en una copia `git archive HEAD` del scratchpad: **cae** `test_f023_r27_r33_ejemplo_b_confirmado`, que es de F-023. M1 y M2 ya salieron muertos en la pasada 1 y su código no ha cambiado |

## Tests nuevos (`06bf98e`, `ccf6da2`..`c0eda0b`)

- **Convenciones:** primera línea con ruta, sin `print` ni TODO, y `ruff` sin avisos en los 6 ficheros tocados y en los 2 de
  producción.
- **Doble:** `run_in_write_transaction` y `con_transaccion` tienen ahora la firma keyword-only del real. Con eso queda
  cerrado el riesgo de la pasada 1, el de los `**kwargs`.
- **Ejecución:** `tests/test_f023_*.py`, **438 passed, 1 skipped** en 362 s (con la máquina cargada).
  `test_backlog_md.py` y `test_documentos_del_arnes.py`, **83 passed**.
- **Debilidad menor:** `test_f023_t20_padre_ide_estricto` y `test_f023_t20_descomposicion_y_cambios_vacios_no_van_juntos`
  usan `pytest.raises(ValidationError)` sin mirar `loc`. Hoy matan su mutante, pero mañana podrían pasar por otro campo.
  La forma buena ya está en el mismo fichero: `test_f023_t20_numeros_de_la_linea_estrictos`. No bloquea.

## Propuesta de automejora (para el humano, y para `arnes-base` si la acepta)

- **CHECKPOINTS C4 bis.** Añadir que el análisis de cada superviviente se escribe **en su sección del informe generado**,
  y que un fichero aparte solo vale como anexo enlazado desde cada sección. El motivo: `harness.mutacion.analisis_escritos`
  repone en la campaña siguiente solo lo que encuentra dentro del informe. Si el análisis vive fuera, se pierde.
- **`init.sh`.** Avisar cuando una feature `in_review` con mutación exigida tenga `#### Análisis (PENDIENTE del
  implementer)` en su `progress/mutacion_F-XXX.md`. Es barato y habría evitado este ciclo.
