<!-- progress/verificacion_F-026.md -->
# F-026 · Verificación en producción (T19 y T20)

## Despliegue (2026-12-15)

- `dev` `840a33b` (merge de F-026), subido y publicado por el humano en `func-sigridapi-dev-huyke`. `az functionapp function
  list`: 13 funciones, con `sigrid_planificacion`.
- **`SIGRID_PLANIFICACION_WRITE_ENABLED=true` por orden expresa del humano** («la escritura debe estar activada», 2026-12-15),
  en contra de lo que pedía el guion (llave cerrada en T19). Releída con `appsettings list`: `true`.
  `SIGRID_PLANIFICACION_MAX_PARTIDAS` ausente (8000). Con la llave abierta, toda petición sin `commit` sigue siendo previa.

## T19 · previas (2026-12-15, líder, solo previas y lecturas)

Clave de host del `.env` (la misma que `sql/read`). Lecturas y respuestas guardadas fuera del repositorio (datos de obra).
Cada previa se envió **dos veces: las dos respuestas, idénticas en todas**.

- **0726** (`obr.ide` 2817778, COSTE y VENTA fase 0 desde 202610, N 22, 1551 filas por ámbito): solo la previa 1 (partida
  `29.03.05`, 40 % en 202610 y 60 % en 202612) → 200 `previsto`, `0.4|0.4|1|0|…` de 22 posiciones, sin avisos. Releída: sin cambios.
  **Por orden del humano, el resto se hizo en OBRA PRUEBA 5 y no se vuelve a usar la 0726** («es una obra real»).
- **OBRA PRUEBA 5** (180501, `obr.ide` 1263034; COSTE desde 202604 con N 9 y 184 filas; VENTA desde 202606 con N 8 y 180):

| # | Petición | Resultado | ¿Esperado? |
|---|---|---|---|
| 1 | `01.01.03`, 40 % 202604 y 60 % 202606 | `previsto`, `0.4\|0.4\|1\|0\|0\|0\|0\|0\|0` | sí |
| 2a | VENTA, importe, `01.03.02` 1000 en 202606 | `previsto`, aviso `reparto_no_suma_total` (`esperado` 690, `diferencia` 310) | sí: da T = 690 |
| 2b | VENTA, importe, 345 + 345 (202606, 202608) | `previsto`, `0.5\|0.5\|1\|0\|0\|0\|0\|0`, sin avisos | sí |
| 3 | `ambito` [3, 7] | 400 «Solicitud invalida.», sin `codigo` (`int_type` en `ambito`) | sí |
| 4 | la 1 con 40 + 50 | aviso `reparto_no_suma_total`, `diferencia` −10; `0.4\|0.4\|0.9\|…` | sí |
| 5 | `mover` 202603 y 202605 | `movida`, `meses` −1 y +1, `filas_desplazadas` 0 | sí |
| 6 | `mover` 202604 (el actual) | `sin_cambios`, `meses` 0 | sí |
| 7 | `ampliar` 202602 | `adelantada`, `plafec` 20260201, N 11, `filas_desplazadas` 175 = cadenas no vacías del ámbito (contadas: 175) | sí |
| 8 | `fin` 202703 | `alargada`, N 9 → 12 | sí |
| 9 | capítulo `CI.1` a 202606 y a 202604 (S = 202605) | `paquete_movido`, `meses` +1 y −1, 4 filas con reparto desplazadas | sí |
| 10 | paquete `01.01.01` (reparto en el mes 1) a 202603 | `adelantada` 1, `plafec` 20260301, N 10; la partida queda `1` (en marzo), `cambia` false (ejemplo F); aviso 175 / respuesta 174 (O1) | sí |
| 11 | combinado: `ampliar` 202603 + `fin` 202702 + `CI.1` a 202607 + `01.01.03` 30 % 202603 y 70 % 202701 | `acciones` [`adelantada`, `alargada`], N 12, `CI.1` +2, `01.01.03` `0.3\|…\|0.3\|1\|0`, avisos en orden | sí |
| 12 | VENTA, `05.01.01` (repetido) | 400 `partidas_no_validas`, `partida_ambigua`, `candidatos` [418937, 429536] | sí |
| 13 | obra sin planificación de VENTA | **no hecha**: pedía otra obra real (orden del humano); cubierta por los tests unitarios | N/A |
| 14 | ejemplo E: `mover` 202605 + `01.01.03` 100 % en 202604 | 400 `mes_antes_del_inicio` | sí |
| 15 | ejemplo G: capítulo `01.02` a 202609 con `01.02.02` editada (100 % en 202605) | S = 202606 solo de las no editadas, d = +3; `01.02.02` `editada: true`, `0\|1\|0…` de 9 | sí |

**Después:** cabecera y cadenas de los dos ámbitos releídas e **iguales** a las de antes (184 y 180 filas). Nada escrito.

## T20 · grabación autorizada

Pendiente de la autorización expresa del humano. OBRA PRUEBA 5 se queda en abril de 2026 con 9 periodos (decisión del humano del
2026-12-15).
