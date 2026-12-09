# F-026 · Planificación valorada de la fase 0: reparto mensual por partida (v6.1, aprobada por el humano el 2026-12-09)

Rigor **critico**. Cifras de [`explore_F-026.md`](../../progress/explore_F-026.md) (M108-M117); decisiones en `design.md` §11. COSTE
(3) o VENTA (7) de la fase 0, **un ámbito por petición** (D11); la API guarda el % ACUMULADO de Sigrid (`obrparpre.planif`); no crea
la planificación (D4). **v6** (aprobada el 2026-12-09): seis operaciones combinables en una petición y una transacción: **mover el
bloque** (R11f), **ampliar por delante** (R11d), **alargar** (R11c), **mover paquetes** o una partida (R11g) y **editar** (R12-R17);
orden y ejemplos en `design.md` §7. **v6.1** (humano, 2026-12-09, tras la revisión): D13 (b) y el inicio del paquete sin sus
editadas (D16), para que todo reintento dé `sin_cambios` (R21). Principio: **la app decide el reparto y las fechas; la API valida
y registra** la mecánica de Sigrid. No crea partidas ni filas, ni toca medición, precio, descomposición ni master (F-023).

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/planificacion`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1). (capa: unit)
R2. SI falta `ambito` o no es el entero 3 o 7 (una lista u otro valor no valen, D11); llega `planificaciones` o `nuevo_inicio` en la
raíz; no llega ninguna operación (`cabecera.inicio`, `cabecera.fin`, `partidas` o `paquetes` no vacíos); `cabecera.inicio` no es
`{modo: "mover" | "ampliar", mes}`; un mes (`inicio.mes`, `fin`, `nuevo_inicio` de paquete, `mes` de reparto) no es `AAAAMM` (año
2000-2100, mes 1-12); hay `partidas` y falta `unidad` o no es `porcentaje` ni `importe`; una partida no trae **exactamente uno** de
`partida` (`obrparpar.ide` > 0) y `codigo` (1-24); un paquete no trae exactamente uno de `capitulo` (ide), `codigo_capitulo` y
`partidas` (≥ 1), más `nuevo_inicio`; una partida repite un `mes` o trae más de 120; o un `valor` se sale de formato (`porcentaje`:
≤ 6 decimales, |valor| ≤ 10^6; `importe`: ≤ 2 decimales, |valor| ≤ 10^12), ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PLANIFICACION_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_planificacion_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI las partidas nombradas (en `partidas` y en los paquetes) superan `SIGRID_PLANIFICACION_MAX_PARTIDAS` (defecto 8.000; máximo
medido 3.361 por obra y ámbito, M114), ENTONCES `demasiadas_partidas`, aun en previa. (capa: unit)

## Obra y cabecera de la planificación (D4, D6, D10, D12)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. El
estado de la obra no se mira (las CER se replanifican). (capa: unit)
R9. SI `obr.blofaspla` ≠ 0, ENTONCES `planificacion_bloqueada` (D6; hoy 0 en las 927 obras, M113). (capa: unit)
R10. El sistema debe leer la fila de `obrfasamb` de la obra, el `ambito` pedido y `fas` 0, y rechazar: ninguna → `fase_sin_cabecera`
(D10); más de una → `fase_ambigua`; `act` ≠ 1 → `fase_no_activa`; `est` ≠ 0 → `fase_cerrada` (M113). (capa: unit)
R11. Con `plafec` > 0 y `planif` > 0, el sistema debe tomar `N` = `planif` y el mes 1 = el `AAAAMM` de `plafec`; el mes M ocupa
p = 12·(año(M) − año(plafec)) + (mes(M) − mes(plafec)) + 1. Todo mes de la petición es **de calendario**, con la cabecera
ya movida (R11f); las posiciones finales, con la final. «Primer/último mes con reparto»: de una cadena, su primera/última posición
≠ 0; de una editada, su primer/último **mes editado** (con `valor` ≠ 0: uno a 0 no amplía, no alarga ni cuenta para R11f). (capa: unit)
R11b. SI la fila del ámbito tiene `plafec` ≤ 0 o `planif` ≤ 0, ENTONCES `planificacion_no_creada` sin escribir, con toda operación (D4). (capa: unit)
R11f. **Mover el bloque** (D12): CON `cabecera.inicio` `{modo: "mover", mes}`, el sistema debe poner `plafec` = día 1 de `mes`
**antes** de todo lo demás, sin tocar `N` ni cadenas (como el escritorio, M116: todo cambia m meses de calendario), y avisar
`planificacion_movida` (`inicio_anterior`, `inicio`, `meses` = m con signo); al mismo mes que `plafec`, ni mueve ni avisa. SI
además (también al mismo mes) un mes editado o un `nuevo_inicio` de paquete cae antes de `mes`, ENTONCES `mes_antes_del_inicio`
sin escribir (D13 (b)): la app manda dos peticiones, mover y luego lo demás. (capa: unit)
R11d. **Ampliar por delante**: SI `cabecera.inicio` es `{modo: "ampliar", mes}` o, sin `mover`, un mes editado o el `nuevo_inicio`
de un paquete cae antes del mes de `plafec`, ENTONCES, con d = meses del más temprano a `plafec`: `plafec` = día 1 de ese mes,
`N` += d, y **toda** cadena no vacía del ámbito y fase 0 (capítulos incluidos) con d `0` delante, para que nada cambie de mes (D2);
aviso `planificacion_adelantada` (`meses`; `filas_desplazadas` = cadenas que reciben los `0`, editadas incluidas). `ampliar` a un mes
igual o posterior al inicio: nada (nunca acorta). No imita al escritorio (M116): es la única forma de cumplir D2. (capa: unit)
R11c. **Alargar**: SI `cabecera.fin`, el último mes con movimiento de una partida editada o el último con reparto de un paquete
desplazado cae después del periodo N, ENTONCES `planif` = su posición, sin tocar cadenas (las cortas se leen igual, M115-M116), y
aviso `planificacion_alargada` (`periodos_anteriores` = N antes de alargar, ya ampliada; `periodos`; la N original va en la
cabecera, R26). `fin` dentro de N: nada (nunca acorta). (capa: unit)
R11g. **Mover paquetes** (D14): CON un paquete, el sistema debe tomar sus partidas con reparto **no editadas** en la petición (un
capítulo: sus partidas descendientes por `padide` con fila en el ámbito, nunca la fila del capítulo, M112), su inicio S = el
primer mes con reparto de cualquiera de ellas (calendario tras R11f) y d = `nuevo_inicio` − S en meses, y desplazar d posiciones la
cadena de cada una: d > 0, d `0` delante; d < 0, quitar |d| posiciones de delante, que tras R11d son siempre `0`. Tras desplazar,
los `0` finales más allá de N se quitan (se leen igual). Sin cambios en las demás (D2). `nuevo_inicio` = S → nada. Sin ninguna así
(todas sin reparto o editadas): aviso `paquete_sin_reparto`, nada. Aviso `paquete_movido` (`indice`, `inicio_anterior`, `inicio`,
`meses`, `partidas`). Una partida del paquete que se edita ni cuenta para S ni se desplaza: R17 la escribe entera (D16 (b)). (capa: unit)
R11e. SI tras R11f, R11d, R11g y R11c `N` > 120, ENTONCES `periodos_fuera_de_rango` (máximo medido 39, M108). (capa: unit)

## Partidas y paquetes (D1 (c))

R12. El sistema debe resolver cada partida (de `partidas` o de un paquete) por `partida` (su `obrparpar.ide`, de la obra) o por
`codigo` (`cod = ?` entre las de la obra con `tip` 1), y cada capítulo por `capitulo` (ide) o `codigo_capitulo` (`tip` 0), validar
todo y acumular **todos** los fallos en `partidas_no_validas` (`details.partidas`: `{lista, indice, partida | codigo | capitulo,
codigo_fallo[, mes][, esperado, diferencia][, candidatos]}`): `partida_no_encontrada`, `capitulo_no_encontrado`; `partida_ambigua`
o `capitulo_ambiguo` (código en más de uno, M114; `candidatos` = sus `ide`, ≤ 20); `no_es_partida` / `no_es_capitulo` (`tip`);
`partida_repetida` (la misma partida dos veces en `partidas`, por `ide` o código, o en dos paquetes, también vía capítulo; editada
y en un paquete **no** es repetida, D16 (b)); `partida_sin_fila_en_ambito` (sin `obrparpre` de fase 0, M112; las de un capítulo sin fila se
saltan y se cuentan); y `total_partida_cero` (R14). (capa: unit)

## Conversión a % acumulado (D3 (b), D7 (a), D9)

R13. CON `porcentaje`, el `valor` es el % del mes en puntos (D7) y A(k) = Σ valor(i ≤ k) / 100, exacto en `Decimal`. (capa: unit)
R14. CON `importe`, el total de la partida en ese ámbito es T = R_deci(can · R_decp(pre)), con `decp`/`deci` de la obra (2 si
faltan), los `float` de Sigrid a `Decimal` con 15 cifras significativas, mitad hacia arriba, como el datamart (M112);
A(k) = R8(Σ importe(i ≤ k) / T). SI T = 0 y algún `valor` ≠ 0, ENTONCES fallo `total_partida_cero`. (capa: unit)
R15. El reparto puede sumar cualquier cosa (D3 (b)). SI |Σ valor − 100| > 0,0001 (`porcentaje`) o |Σ importe − T| > 0,01 (`importe`),
ENTONCES aviso `reparto_no_suma_total` (partida, `esperado`, `suma`, `diferencia`) y se escribe el acumulado real; dentro de la
tolerancia, el último mes con movimiento se escribe `1` exacto. `meses` vacío o todo a 0 **vacía** el reparto (N ceros), sin
aviso (D3: «100 % o vacía»). (capa: unit)
R16. Ningún acumulado se rechaza (D9 (b); Sigrid tampoco, M116). SI la regla del datamart lo lee distinto de lo mandado, ENTONCES
aviso `lectura_datamart_distinta` (partida, `meses`: `{mes, acumulado, datamart, motivo}`; `datamart` según `lectura_datamart`, copia
de la regla de F-157): `negativo` (A(k) < 0: lee 0 si hay un positivo después, si no el último positivo; 0 sin positivo antes);
`cero_tras_positivo` (0 tras un positivo y sin positivo detrás: el último positivo); `mayor_250` (> 2,5: null, lo descarta). (capa: unit)

## El texto de `planif`

R17. El sistema debe escribir en el `planif` de una partida editada **exactamente N posiciones** separadas por `|`, formato de M110:
`0` antes del primer mes con movimiento; A(k) desde ese mes hasta el último, repetido en los meses intermedios sin movimiento (`1`
en el último si R15 lo pide); `0` después. Cada número con ≤ 8 decimales (mitad hacia arriba), punto decimal, sin ceros a la
derecha ni exponente, `0` y `1` sin decimales y nunca `-0`. Las desplazadas (R11d, R11g) conservan sus números. (capa: unit)
R18. Todo texto escrito, leído con la regla del datamart (`explotar_planif` de F-157, oráculo de test independiente de
`lectura_datamart`), debe dar: en una partida editada, en cada mes que mandó la app, el A(k) a 6 decimales (salvo los meses de un
aviso de R16, que dan su `datamart`); en una cadena desplazada, en cada mes, lo que daba antes en el mes − d (paquete, R11g) o en el
mismo mes (R11d), y con R11f, lo que daba en el mes − m. (capa: unit)
R19. CON `importe`, el sistema debe avisar `redondeo_de_planif` (partida, mes, diferencia) cuando |R2(T · A(k)) − Σ importe(i ≤ k)|
> 0,01 en algún mes: con 8 decimales la resolución es T · 5·10⁻⁹ (un céntimo a partir de 2 M€). (capa: unit)

## Partidas no afectadas, cambios e idempotencia (D2 (a))

R20. Una partida no editada ni en un paquete no debe cambiar de mes (D2): su cadena solo recibe los `0` de R11d; con R11f cambian
todas de mes, que es lo pedido. La respuesta cuenta `partidas_no_enviadas` y `no_enviadas_con_reparto` (solo `tip` 1, sin las filas
de capítulo) y `filas_desplazadas` (filas no editadas que se reescriben por R11d o por un paquete). (capa: unit)
R21. El sistema debe escribir solo las filas cuyo `planif` actual (`NULL` incluido) difiera del texto nuevo y la cabecera si cambia.
SI nada difiere, ENTONCES `sin_cambios`, sin escribir nada (ni `log`): toda operación es absoluta y repetir la petición es
idempotente. Criterio: cada ejemplo de `design.md` §6-§7 confirmado dos veces da `sin_cambios` la segunda, sin otra fila de
`log` (el ejemplo E da el mismo rechazo las dos). (capa: unit)

## Transacción

R22. CUANDO se confirme, el sistema debe escribir **en una transacción**, bajo `sp_getapplock` de `SIGRID_PLANIF_<obr.ide>` y
`SIGRID_IDE_log` (D5 (a)); dentro, releer con `UPDLOCK, HOLDLOCK` `obr.blofaspla`, la fila de `obrfasamb` y las de `obrparpre` del
ámbito y fase 0, y SI cambió `blofaspla`, `plafec`, `planif`, `act`, `est`, el `planif` de una partida de un paquete o (con
`importe`) el total de una partida respecto de la previa, ENTONCES revertir con `planificacion_modificada`. (capa: unit)
R23. El sistema debe escribir solo `obrfasamb.plafec` y `planif` de esa fila (`UPDATE … WHERE ide = ? AND plafec = ? AND planif =
?`) y `obrparpre.planif` con `UPDATE … FROM … JOIN (VALUES (?, ?), …)` filtrado por `obride`, `amb` y `fas` 0, ≤ 1.000 filas por
sentencia; nunca `INSERT` ni `DELETE`, ni otras columnas, fases, ámbitos, el master, `obrparpar` u `obr`. (capa: unit)
R24. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como las del escritorio (D5 (a), M111): `ope` 6,
`tab` `con`, `tip` 42, `cod` y `res` de la obra, `est` 1, `emp`, `ori` 0, `usu`, `fec`/`hor` de Madrid, `ide` = `MAX` + 1 y `tex`
«Acción : Planificación temporal (API)» con el ámbito, nº de editadas, `paquetes n` (los que mueven), `movida ±m`, `adelantada d`,
`alargada`: solo códigos y cifras, nunca cadenas ni valores. (capa: unit)
R25. CUANDO se confirme, el sistema debe releer antes del COMMIT la cabecera, el `planif` de cada fila escrita y el `log`, sin fiarse
de `rowcount`; SI no coincide letra a letra, ENTONCES revertir y `filas_afectadas_inesperadas`. Un choque de clave del `log` repite
hasta `DOMAIN_WRITE_MAX_RETRIES`; agotados, `colision_de_clave` con el ERP intacto. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R26. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`),
`ambito`, `cabecera` (`acciones`: lista ordenada de `movida`, `adelantada`, `alargada`; `plafec` y `periodos` antes y después;
`movimiento`: `{inicio_anterior, inicio_pedido, meses}` o null), `mes_inicial`, `mes_final`, `partidas_enviadas`,
`partidas_cambiadas`, `partidas_sin_cambios`, `filas_desplazadas`, `partidas_no_enviadas`, `no_enviadas_con_reparto`, `partidas`
(`partida`, `codigo`, `cambia`, `planif`), `paquetes` (`indice`, `inicio_anterior`, `inicio`, `meses`, `partidas`: `{partida,
codigo, cambia, editada, planif}`, la editada con su texto final por D16; `sin_fila`) y `avisos`. (capa: unit)
R27. Los errores de dominio salen como 400 `details: {type, codigo[, partidas]}` y el de validación sin `input` ni `ctx`; solo cifras
`esperado`/`diferencia`/`suma` y `candidatos` (`ide` de Sigrid), nunca un eco de la petición. (capa: unit)
R28. El sistema debe registrar una traza por petición (obra, `usu`, ámbito, unidad, partidas editadas, paquetes y partidas movidas,
acciones y meses de cabecera, `commit`, `estado`, códigos, filas cambiadas y desplazadas, duraciones, sentencias) y **nunca**
valores, importes ni textos de `planif`. (capa: unit)
R29. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. Tolerancias,
cotas y el tope de 120 periodos son constantes medidas, no ajustes. (capa: unit)
R30. `azure-apps/sigrid_api.md`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben documentar la ruta, la llave, el contrato, las
seis operaciones y su orden, la conversión, el formato, que no crea la planificación y que no mueve lo no afectado. (capa: unit)

Criterios manuales: T19 y T20 de `tasks.md` (T0 y T0b hechos, M116-M117). Sin preguntas abiertas: D1-D17 decididas (§11).
