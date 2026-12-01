# F-026 · Planificación valorada de la fase 0: reparto mensual por partida (v1)

Rigor **critico**. Cifras de [`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M114). Decidido por el humano (2026-12-01):
fase 0 de COSTE (ámbito 3), de VENTA (ámbito 7) o de las dos según la petición; por partida, un valor por mes en **% del mes** o en
**importe del mes**; la API acumula y guarda el % ACUMULADO de Sigrid (`obrparpre.planif`), y con importe divide por el total de la
partida en ese ámbito. Principio: **la app decide el reparto; la API valida y registra**; suya es solo la mecánica de Sigrid
(posiciones, formato del texto, transacción, `log`). F-026 **no** crea partidas ni filas ni toca medición, precio, descomposición,
master ni la cabecera de la planificación (eso es F-023 o del escritorio). Las decisiones abiertas (`design.md` §11) llevan aquí la
opción **recomendada**.

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/planificacion`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1). (capa: unit)
R2. SI `planificaciones` viene vacía o trae dos bloques del mismo `ambito`; un `ambito` no es 3 ni 7; `unidad` no es `porcentaje` ni
`importe`; un bloque trae la misma `partida` dos veces o una partida el mismo `mes` dos veces o más de 120 meses; un `mes` no es
`AAAAMM` (año 2000-2100, mes 1-12); o un `valor` se sale de formato (con `porcentaje`, puntos con ≤ 6 decimales y |valor| ≤ 10^6;
con `importe`, ≤ 2 decimales y |valor| ≤ 10^12), ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PLANIFICACION_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_planificacion_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI la suma de partidas de todos los bloques supera `SIGRID_PLANIFICACION_MAX_PARTIDAS` (defecto 8.000; el máximo medido es
3.361 partidas por obra y ámbito, M114), ENTONCES `demasiadas_partidas`, aun en previa. (capa: unit)

## Obra y fase 0 de cada ámbito

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. (capa: unit)
R9. SI `obr.blofaspla` ≠ 0, ENTONCES `planificacion_bloqueada` (D6; hoy 0 en las 927 obras, M113). (capa: unit)
R10. Para cada bloque, el sistema debe leer la fila de `obrfasamb` de la obra, su `ambito` y `fas` 0, y rechazar con `details.ambito`:
ninguna fila, `plafec` ≤ 0 o `planif` ≤ 0 → `planificacion_no_creada` (se crea en el escritorio, D4); más de una → `fase_ambigua`;
`act` ≠ 1 → `fase_no_activa`; `est` ≠ 0 → `fase_cerrada` (`est` 2, M113); `planif` > 120 → `periodos_fuera_de_rango` (M108). (capa: unit)
R11. El sistema debe tomar `N` = `obrfasamb.planif` como número de periodos y el mes 1 como el `AAAAMM` de su `plafec`: el `mes` M
ocupa la posición p = 12·(año(M) − año(plafec)) + (mes(M) − mes(plafec)) + 1. Cada ámbito usa su propia fila: COSTE y VENTA
pueden tener `plafec` y `N` distintos (11 de 144 obras, M109). (capa: unit)

## Partidas: validación (D1)

R12. Cada partida se identifica por `partida` = `obrparpar.ide` (D1; códigos repetidos en 30 de 147 obras, M114). El sistema debe
validar todas y acumular **todos** los fallos en `partidas_no_validas` (`details.partidas`: `{ambito, indice, partida, codigo[, mes]
[, esperado, diferencia]}`): `partida_no_encontrada` (no es de la obra), `no_es_partida` (`tip` ≠ 1), `partida_sin_fila_en_ambito`
(sin `obrparpre` de fase 0 en ese ámbito, M112; F-026 no la crea), `mes_fuera_de_planificacion` (p < 1 o p > N, con el `mes`) y los de
R14-R16. (capa: unit)

## Conversión a % acumulado

R13. CON `unidad` `porcentaje`, el `valor` es el % del mes en puntos (12,5 = 12,5 %; D7) y el acumulado del periodo k es
A(k) = Σ valor(i ≤ k) / 100, exacto en `Decimal`. (capa: unit)
R14. CON `unidad` `importe`, el sistema debe calcular el total de la partida en ese ámbito como T = R_deci(can · R_decp(pre)), con
`decp`/`deci` de la obra (2 si faltan), los `float` de Sigrid pasados a `Decimal` con 15 cifras significativas y redondeo mitad
hacia arriba, como el datamart (`06_presupuesto.sql`, M112); y A(k) = R8(Σ importe(i ≤ k) / T), R8 = 8 decimales. SI T = 0 y algún
`valor` ≠ 0, ENTONCES fallo `total_partida_cero` (la app puede mandar `porcentaje`). (capa: unit)
R15. El reparto debe sumar el total (D3): |Σ valor − 100| ≤ 0,0001 con `porcentaje` y |Σ importe − T| ≤ 0,01 con `importe`; SI no,
fallo `reparto_no_cuadra` con `esperado` (100 o T) y `diferencia`. Una partida con `meses` vacío o todo a 0 **vacía su reparto**
(todo ceros, como 14.635 cadenas de COSTE en Sigrid, M110) y no cuenta para esta regla. (capa: unit)
R16. SI algún A(k) < 0, ENTONCES fallo `acumulado_negativo` (con el `mes`); SI algún A(k) > 2,5, ENTONCES
`acumulado_fuera_de_rango`: la regla del datamart no puede leer un acumulado negativo y descarta los de más del 250 %. (capa: unit)

## El texto de `planif`

R17. El sistema debe escribir en `obrparpre.planif` **exactamente N posiciones** separadas por `|`, en el formato de M110: `0` antes
del primer mes con `valor` ≠ 0; A(k) desde ese mes hasta el último con `valor` ≠ 0, repetido en los meses intermedios sin movimiento;
**`1` exacto en el último mes con movimiento** (absorbe la tolerancia de R15); `0` después. Cada número con como mucho 8 decimales
(mitad hacia arriba), punto decimal, sin ceros a la derecha ni exponente, `0` y `1` sin decimales y nunca `-0`. (capa: unit)
R18. El texto escrito, leído con la regla del datamart (`explotar_planif` de F-157, copiada como oráculo de test), debe dar en cada
posición el A(k) de R13-R14 redondeado a 6 decimales (el 1 tras el último movimiento y 0 antes del primero). (capa: unit)
R19. CON `unidad` `importe`, el sistema debe avisar `redondeo_de_planif` (partida, mes, diferencia) cuando |R2(T · A(k)) − Σ importe
(i ≤ k)| > 0,01 en algún mes: con 8 decimales la resolución es T · 5·10⁻⁹ (un céntimo a partir de 2 M€). No rechaza. (capa: unit)

## Partidas no enviadas, cambios e idempotencia (D2)

R20. El sistema no debe tocar las partidas que la petición no nombra (D2); la respuesta debe contar, por ámbito, `partidas_no_enviadas`
y `no_enviadas_con_reparto` (con algún valor > 0 en su `planif`), para que la app vea lo que queda. (capa: unit)
R21. El sistema debe escribir solo las filas cuyo `planif` actual (`NULL` incluido) difiera del texto nuevo. SI ninguna difiere,
ENTONCES estado `sin_cambios`, sin escribir nada (ni `log`): repetir una petición es idempotente. (capa: unit)

## Transacción

R22. CUANDO se confirme, el sistema debe escribir **todos los bloques en una transacción**, bajo `sp_getapplock` de
`SIGRID_PLANIF_<obr.ide>` y, con D5 (a), `SIGRID_IDE_log`; dentro, releer con `UPDLOCK, HOLDLOCK` `obr.blofaspla`, las filas de
`obrfasamb` y las de `obrparpre` de las partidas enviadas, y SI cambió `blofaspla`, `plafec`, `planif`, `act`, `est` o (con `importe`)
el total de alguna partida respecto de la previa, ENTONCES revertir con `planificacion_modificada` (con el `ambito`): la app reintenta.
Los textos y las filas que difieren se recalculan con lo releído. (capa: unit)
R23. El sistema debe actualizar con `UPDATE … FROM dbo.obrparpre … JOIN (VALUES (?, ?), …)` filtrado por `obride`, `amb` y `fas` 0,
como mucho 1.000 filas por sentencia, **solo la columna `planif`**; nunca `INSERT` ni `DELETE` en `obrparpre`, ni tocar `obrfasamb`,
`obrparpar`, `obr`, `can`, `pre`, `des`, `med`, otras fases ni el master. (capa: unit)
R24. DONDE D5 sea (a), CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como las acciones de
planificación del escritorio (M111): `ope` 6, `tab` `con`, `tip` 42, `cod` y `res` de la obra, `est` 1, `emp`, `ori` 0, `usu`,
`fec`/`hor` de Madrid y `tex` «Acción : Planificación temporal (API) COSTE n / VENTA m», con `ide` = `MAX` + 1 bajo el applock. (capa: unit)
R25. CUANDO se confirme, el sistema debe releer antes del COMMIT el `planif` de cada fila escrita (y el `log`) sin fiarse de `rowcount`;
SI no coincide letra a letra, ENTONCES revertir y `filas_afectadas_inesperadas`. Un choque de clave del `log` repite hasta
`DOMAIN_WRITE_MAX_RETRIES`; agotados, `colision_de_clave` con el ERP intacto. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R26. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`) y,
por ámbito, `ambito`, `plafec`, `periodos`, `mes_inicial`, `mes_final`, `partidas_enviadas`, `partidas_cambiadas`,
`partidas_sin_cambios`, `partidas_no_enviadas`, `no_enviadas_con_reparto` y `partidas` (`partida`, `cambia`, `planif`), más `avisos`. (capa: unit)
R27. Los errores de dominio deben salir como 400 `details: {type, codigo[, ambito][, partidas]}`; el 400 de validación, sin `input`
ni `ctx`. Solo `reparto_no_cuadra` lleva cifras (`esperado`, `diferencia`), de la propia petición o del presupuesto. (capa: unit)
R28. El sistema debe registrar una traza por petición (obra, `usu`, ámbitos, unidades, nº de partidas, `commit`, `estado`, códigos,
partidas cambiadas, duración total y de la transacción, sentencias) y **nunca** valores, importes ni textos de `planif`. (capa: unit)
R29. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. Las
tolerancias de R15, R16 y R19 y el tope de 120 periodos son constantes medidas, no ajustes. (capa: unit)
R30. `azure-apps/sigrid_api.md`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben documentar la ruta, la llave, el contrato, la
conversión y el formato del texto, que la planificación debe existir en Sigrid y que la API no toca lo que no se le manda. (capa: unit)

Criterios manuales: T0 (qué escribe la rejilla, antes de implementar) y T19-T20 de `tasks.md`.

## Preguntas abiertas (solo las contesta el humano; recomendación entre paréntesis)

1. **¿Qué toca el escritorio al guardar la rejilla?** No se ve: `obrparpre` y `obrfasamb` no tienen sello y el `log` no la anota
   (M111). Todo lo medido apunta a «solo `planif`». (Hacer T0 en la 0404 antes de implementar; si aparece otra escritura, la spec se
   rehace.) La 0404 no tiene planificación creada: T0 la crea en el escritorio, y la 0404 queda lista para la grabación de T20.
2. **D3: ¿el reparto debe sumar 100 %?** Sigrid admite parciales y más del 100 % (98 de 5.000 no acaban en 1, M110). (Exigirlo, con
   vaciar como salida; si la app necesita parciales, se abre después.)
3. **D4: meses fuera de la planificación.** Crear, alargar o desplazar es un proceso del escritorio (`log` «Crear / Desplazar
   Planificación temporal») cuyo efecto no se ha medido. (Rechazar con `mes_fuera_de_planificacion`.)
4. **D5: ¿anotar en `log`?** La rejilla no lo hace, las acciones de planificación sí. (Una fila `ope 6`, para saber en Sigrid quién y
   cuándo la cambió por la API.)
5. **D6: `blofaspla`** no se ha usado nunca y su significado no se ve. (Respetarlo: ≠ 0 rechaza.)
6. **Obras en estado CER** (92 de las 147 planificadas): ¿se puede replanificar una obra cerrada? (Sí: el estado de la obra lo decide
   la app; la API solo mira la fase.)
