# F-026 · Planificación valorada de la fase 0: reparto mensual por partida (v6, pendiente de aprobación del humano)

Rigor **critico**. Cifras de [`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M116). Decidido por el humano (2026-12-01):
fase 0 de COSTE (ámbito 3) o de VENTA (ámbito 7), **un ámbito por petición**; por partida, un valor por mes en **% del mes** o en
**importe del mes**; la API acumula y guarda el % ACUMULADO de Sigrid (`obrparpre.planif`); con importe divide por el total de la
partida en ese ámbito. v3 (2026-12-02): D1 = (c), D3 = (b), D9 = (b), D10 = (a), el resto (a); obras CER admitidas (`design.md` §11).
v4 (2026-12-09): D4, el endpoint no crea la planificación (`planificacion_no_creada`, R11b). v5, aprobada el 2026-12-09: un
ámbito por petición (D11); R11b también al solo vaciar. **v6 (2026-12-09), tras T0 (M116): cambiar el inicio en el
escritorio solo cambia `plafec` y desplaza toda la planificación. R11d se mantiene, con su porqué corregido (el datamart lo lee
idéntico mes a mes y no lee N); operación nueva `nuevo_inicio` para mover la planificación en bloque (R11f, D12); D13 abierta.**
Principio: **la app decide el reparto; la API valida y registra**; suya es la mecánica de Sigrid (posiciones, cabecera de la
planificación, formato del texto, transacción, `log`). F-026 **no** crea la planificación, partidas, filas de `obrparpre` ni de
`obrfasamb`, ni toca medición, precio, descomposición ni master (F-023).

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/planificacion`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1). (capa: unit)
R2. SI falta `ambito` o no es el entero 3 o 7 (una lista como `[3, 7]` u otro valor no valen: un ámbito por petición, D11); llega
el campo `planificaciones` (contrato anterior); `nuevo_inicio` llega y no es `AAAAMM` (año 2000-2100, mes 1-12); `partidas` falta
o viene vacía **sin** `nuevo_inicio` (con él, puede faltar: solo se mueve el bloque); hay partidas y falta `unidad`, o `unidad` no es
`porcentaje` ni `importe`; una partida no trae **exactamente uno** de `partida` (`obrparpar.ide`, entero > 0) y `codigo`
(`obrparpar.cod`, 1-24); la petición repite una `partida` o un `codigo`; una partida repite un `mes` o trae más de 120; un `mes` no
es `AAAAMM`; o un `valor` se sale de formato (`porcentaje`: ≤ 6 decimales y |valor| ≤ 10^6; `importe`: ≤ 2 decimales y
|valor| ≤ 10^12), ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PLANIFICACION_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_planificacion_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI el número de partidas supera `SIGRID_PLANIFICACION_MAX_PARTIDAS` (defecto 8.000; máximo medido 3.361 por
obra y ámbito, M114), ENTONCES `demasiadas_partidas`, aun en previa. (capa: unit)

## Obra y cabecera de la planificación (D4, D6, D10, D12)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. El
estado de la obra no se mira (las CER se replanifican). (capa: unit)
R9. SI `obr.blofaspla` ≠ 0, ENTONCES `planificacion_bloqueada` (D6; hoy 0 en las 927 obras, M113). (capa: unit)
R10. El sistema debe leer la fila de `obrfasamb` de la obra, el `ambito` pedido y `fas` 0, y rechazar:
ninguna fila → `fase_sin_cabecera` (D10 = (a): crearla es estructura, 190 obras, M115); más de una → `fase_ambigua`; `act` ≠ 1 →
`fase_no_activa`; `est` ≠ 0 → `fase_cerrada` (`est` 2, M113). (capa: unit)
R11. Con `plafec` > 0 y `planif` > 0, el sistema debe tomar `N` = `obrfasamb.planif` y el mes 1 = el `AAAAMM` de `plafec`; el `mes` M
ocupa p = 12·(año(M) − año(plafec)) + (mes(M) − mes(plafec)) + 1, con la cabecera ya movida (R11f) y ajustada (R11c-R11d). Se
usa la fila del ámbito pedido (COSTE y VENTA difieren en 11 de 144 obras, M109). Solo cuentan para la ventana los meses con
`valor` ≠ 0 («meses con movimiento»). (capa: unit)
R11b. **Sin planificación** (D4): SI la fila de `obrfasamb` del ámbito pedido tiene `plafec` ≤ 0 o `planif` ≤ 0, ENTONCES el sistema
debe rechazar con `planificacion_no_creada` y no escribir nada, traiga meses con movimiento, solo partidas vaciadas o solo
`nuevo_inicio`. El endpoint no crea la planificación: se crea en el escritorio. (capa: unit)
R11f. **Mover en bloque** (D12): CUANDO llegue `nuevo_inicio` y difiera del `AAAAMM` de `plafec` en m meses (m > 0 atrasa, m < 0
adelanta), el sistema debe poner `plafec` = día 1 de `nuevo_inicio` **antes** de interpretar los meses de las partidas, sin tocar
`N` ni ninguna cadena (como el escritorio, M116: toda la planificación cambia de mes), y avisar `planificacion_movida`
(`inicio_anterior`, `inicio`, `meses` = m). SI ya es ese mes, no cambia nada (`meses` 0, sin aviso), aunque `plafec` no sea día 1. (capa: unit)
R11c. **Alargar**: SI el último mes con movimiento cae después del periodo N, ENTONCES `planif` = su posición, sin tocar ninguna
cadena (las cortas se leen igual, M115-M116), y aviso `planificacion_alargada` (`periodos_anteriores`, `periodos`). (capa: unit)
R11d. **Adelantar**: SI el primer mes con movimiento cae antes del mes de `plafec` (ya movido por R11f, D13) en d meses, ENTONCES
`plafec` = día 1 de ese mes, `planif` += d, y **toda** cadena no vacía del ámbito y fase 0 (enviada o no, capítulos incluidos) se
escribe con d posiciones `0` delante, para que ninguna partida no enviada cambie de mes (D2 (a)); aviso `planificacion_adelantada`
(`meses`, `filas_desplazadas`). No imita al escritorio (solo cambia `plafec`, M116): es la única forma de cumplir D2. (capa: unit)
R11e. SI tras R11f y R11c-R11d `N` > 120, ENTONCES `periodos_fuera_de_rango` (máximo medido 39, M108). (capa: unit)

## Partidas (D1 (c))

R12. El sistema debe resolver cada partida por `partida` (su `obrparpar.ide`, de la obra) o por `codigo` (`obrparpar.cod = ?` entre
las de la obra con `tip` 1), validar todas y acumular **todos** los fallos en `partidas_no_validas` (`details.partidas`:
`{indice, partida | codigo, codigo_fallo[, mes][, esperado, diferencia][, candidatos]}`): `partida_no_encontrada`;
`partida_ambigua` (el código está en más de una partida, 30 de 147 obras, M114; `candidatos` = sus `ide`, como mucho 20);
`no_es_partida` (`tip` ≠ 1, o el código solo está en capítulos); `partida_repetida` (la misma partida por `ide` y por código en la
petición); `partida_sin_fila_en_ambito` (sin `obrparpre` de fase 0, M112); y `total_partida_cero` (R14). (capa: unit)

## Conversión a % acumulado (D3 (b), D7 (a), D9)

R13. CON `porcentaje`, el `valor` es el % del mes en puntos (D7) y A(k) = Σ valor(i ≤ k) / 100, exacto en `Decimal`. (capa: unit)
R14. CON `importe`, el total de la partida en ese ámbito es T = R_deci(can · R_decp(pre)), con `decp`/`deci` de la obra (2 si
faltan), los `float` de Sigrid pasados a `Decimal` con 15 cifras significativas y redondeo mitad hacia arriba, como el datamart
(M112); A(k) = R8(Σ importe(i ≤ k) / T), R8 = 8 decimales. SI T = 0 y algún `valor` ≠ 0, ENTONCES fallo `total_partida_cero`. (capa: unit)
R15. El reparto puede sumar cualquier cosa (D3 (b)). SI |Σ valor − 100| > 0,0001 (`porcentaje`) o |Σ importe − T| > 0,01 (`importe`),
ENTONCES aviso `reparto_no_suma_total` (partida, `esperado`, `suma`, `diferencia`) y se escribe el acumulado real; dentro
de la tolerancia, el último mes con movimiento se escribe `1` exacto. `meses` vacío o todo a 0 **vacía** el reparto (N ceros). (capa: unit)
R16. Ningún acumulado se rechaza (D9 = (b); Sigrid tampoco valida que baje, M116): se escribe tal cual. SI la regla del datamart lo
lee distinto de lo mandado, ENTONCES aviso `lectura_datamart_distinta` (partida, `meses`: `{mes, acumulado, datamart, motivo}`), con
`datamart` = lo que leerá según `lectura_datamart` (copia en producción de la regla de F-157) y `motivo`: `negativo` (A(k) < 0: lee
0 si hay un positivo después y, si no, el último positivo; 0 sin positivo antes); `cero_tras_positivo` (A(k) = 0 después de un
positivo y sin positivo detrás: lee el último positivo); `mayor_250` (A(k) > 2,5: `datamart` = null, el datamart descarta ese mes).
En Sigrid ya hay 36 cadenas con negativos y unas 412 con más de 2,5 (M115); la rejilla de Sigrid lee igual (M116). (capa: unit)

## El texto de `planif`

R17. El sistema debe escribir en `obrparpre.planif` **exactamente N posiciones** separadas por `|`, en el formato de M110: `0` antes del
primer mes con movimiento; A(k) desde ese mes hasta el último, repetido en los meses intermedios sin movimiento (`1` en el último si
R15 lo pide); `0` después. Cada número con como mucho 8 decimales (mitad hacia arriba), punto decimal, sin ceros a la derecha ni
exponente, `0` y `1` sin decimales y nunca `-0`. (capa: unit)
R18. El texto escrito (y el desplazado de R11d), leído con la regla del datamart (`explotar_planif` de F-157, copiada como oráculo de
test, independiente de `lectura_datamart`), debe dar en cada mes de calendario que mandó la app (con la cabecera final) el A(k)
redondeado a 6 decimales, **salvo** en los meses de un aviso de R16, donde debe dar exactamente su `datamart` (descartado si es null). (capa: unit)
R19. CON `importe`, el sistema debe avisar `redondeo_de_planif` (partida, mes, diferencia) cuando |R2(T · A(k)) − Σ importe(i ≤ k)|
> 0,01 en algún mes: con 8 decimales la resolución es T · 5·10⁻⁹ (un céntimo a partir de 2 M€). (capa: unit)

## Partidas no enviadas, cambios e idempotencia (D2 (a), D12)

R20. El sistema no debe cambiar la cadena de las partidas que la petición no nombra (D2) salvo los `0` delante de R11d, que las
dejan en su mes; con `nuevo_inicio` (R11f) cambian todas de mes en bloque, que es lo pedido. La respuesta debe contar
`partidas_no_enviadas` y `no_enviadas_con_reparto` (algún valor > 0 en su `planif`). (capa: unit)
R21. El sistema debe escribir solo las filas cuyo `planif` actual (`NULL` incluido) difiera del texto nuevo y la cabecera si cambia.
SI nada difiere, ENTONCES `sin_cambios`, sin escribir nada (ni `log`): repetir una petición, también la de mover, es idempotente. (capa: unit)

## Transacción

R22. CUANDO se confirme, el sistema debe escribir **en una transacción**, bajo `sp_getapplock` de
`SIGRID_PLANIF_<obr.ide>` y `SIGRID_IDE_log` (D5 (a)); dentro, releer con `UPDLOCK, HOLDLOCK` `obr.blofaspla`, la fila de
`obrfasamb` y las de `obrparpre` del ámbito y fase 0, y SI cambió `blofaspla`, `plafec`, `planif`, `act`, `est` o (con `importe`) el
total de alguna partida respecto de la previa, ENTONCES revertir con `planificacion_modificada`. (capa: unit)
R23. El sistema debe escribir solo `obrfasamb.plafec` y `obrfasamb.planif` de esa fila (`UPDATE … WHERE ide = ? AND plafec = ? AND
planif = ?`) y `obrparpre.planif` con `UPDATE … FROM … JOIN (VALUES (?, ?), …)` filtrado por `obride`, `amb` y `fas` 0, ≤ 1.000 filas
por sentencia; nunca `INSERT` ni `DELETE`, ni otras columnas, fases, ámbitos, el master, `obrparpar` u `obr`. (capa: unit)
R24. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como las acciones de planificación del escritorio
(D5 (a), M111): `ope` 6, `tab` `con`, `tip` 42, `cod` y `res` de la obra, `est` 1, `emp`, `ori` 0, `usu`, `fec`/`hor` de Madrid y `tex`
«Acción : Planificación temporal (API)» con el ámbito, nº de partidas y `movida ±m`, `adelantada d`, `alargada` según el caso:
solo códigos y cifras, nunca cadenas ni valores; `ide` = `MAX` + 1. (capa: unit)
R25. CUANDO se confirme, el sistema debe releer antes del COMMIT la cabecera, el `planif` de cada fila escrita y el `log`, sin fiarse
de `rowcount`; SI no coincide letra a letra, ENTONCES revertir y `filas_afectadas_inesperadas`. Un choque de clave del `log` repite
hasta `DOMAIN_WRITE_MAX_RETRIES`; agotados, `colision_de_clave` con el ERP intacto. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R26. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`),
`ambito`, `cabecera` (`acciones`: lista ordenada de `movida`, `adelantada`, `alargada`, vacía si ninguna; `plafec` y `periodos`
antes y después; `movimiento`: `{inicio_anterior, inicio_pedido, meses}` si llega `nuevo_inicio`, si no null), `mes_inicial`,
`mes_final`, `partidas_enviadas`, `partidas_cambiadas`, `partidas_sin_cambios`, `filas_desplazadas`, `partidas_no_enviadas`,
`no_enviadas_con_reparto` y `partidas` (`partida`, `codigo`, `cambia`, `planif`); más `avisos`. (capa: unit)
R27. Los errores de dominio deben salir como 400 `details: {type, codigo[, partidas]}`; el 400 de validación, sin `input` ni
`ctx`. Solo llevan cifras `esperado`/`diferencia`/`suma` (de la petición o del presupuesto) y `candidatos` (`ide` de Sigrid que la
app ya puede leer por `sql/read`, no un eco de la petición). (capa: unit)
R28. El sistema debe registrar una traza por petición (obra, `usu`, ámbito, unidad, nº de partidas, acciones de cabecera, meses
movidos, `commit`, `estado`, códigos, filas cambiadas y desplazadas, duraciones, sentencias) y **nunca** valores, importes ni
textos de `planif`. (capa: unit)
R29. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. Tolerancias,
cotas y el tope de 120 periodos son constantes medidas, no ajustes. (capa: unit)
R30. `azure-apps/sigrid_api.md`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben documentar la ruta, la llave, el contrato,
la conversión, el formato, que la API no crea la planificación (`planificacion_no_creada`), que la mueve en bloque con
`nuevo_inicio` (solo `plafec`, como el escritorio), que la alarga y la adelanta (con aviso) y que no cambia el reparto no enviado. (capa: unit)

Criterios manuales: T19-T20 de `tasks.md`. T0 está hecho (M116).

## Preguntas abiertas (solo las contesta el humano; recomendación entre paréntesis)

1. **Cerrada (M116, 2026-12-09):** el escritorio, al editar, escribe solo la cadena de esa partida; al alargar, solo `planif`; al
   cambiar el inicio (en los dos sentidos), solo `plafec`, sin tocar cadenas ni N. Lo que lee la rejilla coincide con R16-R17.
2. Ya no aplica (D4: el endpoint no crea la planificación). 3. **D13:** una partida con un mes antes de `nuevo_inicio`, ¿se adelanta sobre el inicio movido (R11d) o se rechaza? (R11d,
   `design.md` §7 ejemplo C).
