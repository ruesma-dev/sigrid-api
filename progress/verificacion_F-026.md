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

## T20 · grabación autorizada (2026-12-15, líder)

**Autorizada por el humano en el chat** («ok», 2026-12-15) para esta acción concreta: COSTE de OBRA PRUEBA 5, `01.01.03` 40 % en
202604 y 60 % en 202606, `01.02.02` 100 % en 202605 y `fin` 202701. Sin restauración posterior (obra de pruebas, decisión del humano).

1. Copia previa releída: cabecera COSTE `plafec` 20260401, N 9; `01.01.03` `0.2|0.7|1`, `01.02.02` `0|0|0.327|0.904|1`.
2. Previa del cuerpo: `previsto`, `alargada` (N 9 → 10), las dos partidas como se esperaban; se grabó solo porque coincidía.
3. Con `commit: true`: **200 `actualizado`, `committed: true`**. La relectura del `log` con tildes (`Acción`, `Planificación`,
   `ámbito`) casó letra a letra: no revirtió.
4. Relectura: cabecera COSTE N 10 (VENTA igual); en COSTE **solo cambian las 2 filas enviadas** (`01.01.03` →
   `0.4|0.4|1|0|0|0|0|0|0|0`, `01.02.02` → `0|1|0|0|0|0|0|0|0|0`); las otras 182 y las 180 de VENTA, iguales.
5. Repetir la grabación: `sin_cambios`, `committed: false`, sin fila nueva en el `log`.
6. `log`: **una** fila, `ide` 8696358, `ope` 6, 20261215 13:22:00, `usu` `prueba`, `con`/42/`180501`, `res` «OBRA PRUEBA 5»,
   «Acción : Planificación temporal (API), ámbito 3, partidas 2, alargada», `est` 1, `err` NULL. **Se queda** (nunca `DELETE`).
7. Application Insights: `duracion_transaccion_ms` 213,1, `duracion_trabajo_ms` 109,4, 9 sentencias (2 `UPDATE` de `planif`),
   `duracion_ms` 469,7. La repetición: 311,2 ms sin transacción.

**Escritorio (2026-12-15, captura del humano de las 16:25, revisada por el líder):** «Planificación en el tiempo (por
partidas)», ámbito COSTE, fase 0, con **10 columnas, de (1) Abr 26 a (10) Ene 27**.
- `01.01.03` muestra 40 % · 40 % · 100 % (a origen): 40 % en abril, 0 % en mayo y 60 % en junio, como se pidió.
- `01.01` cuadra con sus 4 partidas: 13.752,00 · 47.832,00 · 68.400,00 (40 + 12.000 + 80 + 1.632 en abril).
- `01.02` (plegada) lleva **3.859,56 en mayo**, que es `01.02.02` al 100 % (169,95 × 22,71, leído de `obrparpre` ide 4542740);
  las otras cinco partidas de `01.02` tienen 0 en mayo.
- Del periodo 9 al 10 los acumulados se repiten (el 0 final repite el último valor). Nada fuera de lo grabado se ve alterado.

**T20 cerrada (2026-12-15, decisión del humano):** «lo importante es que se ha guardado en sigrid». El datamart no se coteja:
la foto de 180501 es del 2026-12-12 03:05 UTC (`_meta.v_frescura_obra`: congelada, «ventana», código de seis dígitos) y
todavía trae lo anterior a T20. La obra no se restaura (obra de pruebas, decisión del humano).

## Primer uso real · 0721 VENTA fase 0 (2026-12-16, líder, autorizado por el humano)

Carga de la planificación de producción del Excel de Elena Díaz (control de costes, correo del 2026-12-01 13:06,
hoja «% PROD», 24 capítulos × 18 meses). Decisiones del humano: los % de producción; **junio de 2026 a 0** y el mes 1
del Excel en julio de 2026 (alarga a 202712); el capítulo 25 PRECIOS NUEVOS (no está en el Excel) **sin tocar**.
- Cada partida de los capítulos 01-24 lleva el % mensual de su capítulo (= reparto proporcional al peso): 780
  partidas, `unidad` `porcentaje`, `cabecera.fin` 202712. Script y ficheros fuera del repositorio (scratchpad).
- Previa (dos veces iguales, y otra de control el día de la grabación): `previsto`, solo aviso
  `planificacion_alargada`. Cuadre capítulo-mes frente a PROGRAMA PROD con la regla del datamart: ≤ 0,15 €, salvo
  16 BAJA TENSION (1,71 €: en el Excel sus meses suman 10 € más que su total).
- Grabación: 200 `actualizado`, `committed` true, 780 partidas; cabecera VENTA 18 → 19 periodos, `plafec` igual.
  Relectura: 780 cadenas cambiadas, todas iguales a la previa, ninguna fuera de la petición; COSTE sin cambios.
  Repetición: `sin_cambios`. `log` 8699683 «Acción : Planificación temporal (API), ámbito 7, partidas 780, alargada»,
  `err` NULL. Copia de antes guardada fuera del repositorio.
