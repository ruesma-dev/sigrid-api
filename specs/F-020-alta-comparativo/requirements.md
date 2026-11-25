<!-- specs/F-020-alta-comparativo/requirements.md -->
# F-020 · Alta de un comparativo de ofertas con sus ofertas (v2)

Rigor **critico**. Cifras de [`explore_F-020.md`](../../progress/explore_F-020.md) (M78-M86). v2 (2026-11-25): D1 decidida (a) y
**principio del humano**: «las líneas las pasa la app pertinente; aquí solo hacemos el endpoint que registra la info que le pasa
la app». La API **registra lo que manda el llamante y valida que existe y es coherente**; no elige, no deduce ni fija valores de
negocio. Es suyo solo lo que el llamante no puede conocer ni decidir: `ide` y `cod`, transacción, totales como la UI, `log`,
idempotencia y lo que la UI copia de las fichas al grabar (D13). Las decisiones D2-D13 (`design.md` §10) llevan aquí la opción
**recomendada**; si el humano elige otra, se reescriben antes de implementar.

## Entrada, llaves y llamantes

R1. CUANDO llegue `POST /api/sigrid/comparativo`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-008 R1). (capa: unit)
R2. SI `lineas` o `ofertas` vienen vacías; una oferta no trae exactamente un precio por línea; se repite una `necesidad`; o falta o
está fuera de rango una `cantidad`, un `precio_referencia`, un `precio` o un `dto` (R13, R19), ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_COMPARATIVO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_comparativos_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `referencia_externa` (1-128) no empieza por un prefijo de `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA`, ENTONCES
`referencia_no_permitida`; la lista vacía no admite ninguno. (capa: unit)
R7. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R8. SI `lineas` supera `SIGRID_COMPARATIVO_MAX_LINEAS` (defecto 400) u `ofertas` `SIGRID_COMPARATIVO_MAX_OFERTAS` (defecto 25),
ENTONCES `demasiadas_lineas` o `demasiadas_ofertas`, aun en previa. Son topes técnicos, no de negocio. (capa: unit)

## Cabecera: lo que manda la app y se valida

R9. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. (capa: unit)
R10. SI `serie` no es un `sercon.ide` de `tip 46` de la empresa o de todas (`emp` 0), ENTONCES `serie_no_valida` (D6). (capa: unit)
R11. SI `actividad` no es un `auxpronat.cod` sin baja, ENTONCES `actividad_no_valida`; SI viene `tipo_contrato` y no es un
`auxobrcoc.cod`, ENTONCES `tipo_contrato_no_valido`; sin él, `cocide` 0 (71 de 446 lo llevan, M80). (capa: unit)
R12. SI `empleado` no es el `cod` de un `con.tip 43` sin baja de la empresa, ENTONCES `empleado_no_encontrado` (D9). Va a
`com.empide` y a `dco.empide` de todas las ofertas (93 % en la UI, M83). (capa: unit)

## Líneas del comparativo (D1 decidida: la necesidad la manda la app)

R13. Cada línea debe traer `necesidad` (`dncpro.ide`), `cantidad` y `precio_referencia`, ≥ 0 con como mucho 6 decimales,
obligatorias (D10). (capa: unit)
R14. El sistema debe validar cada necesidad y acumular **todos** los fallos en `lineas_no_validas` (`details.lineas`:
`{indice, codigo, mensaje}`): `necesidad_no_encontrada`; `necesidad_de_otra_obra` (su `dnc.obride` no es la obra);
`necesidad_no_comprable` (nodo padre, `proide` 0 o `paride` 0, M81); y las de R16. (capa: unit)
R15. SI las necesidades son de más de una DNC, ENTONCES `necesidades_de_varios_documentos`; la DNC del comparativo
(`com.dncide`, `comlin.dncide`) es la de sus necesidades. La API no crea ni toca la DNC. (capa: unit)
R16. El sistema debe copiar de la ficha del producto de la necesidad, como la UI (D13, M84), `natide` (`pro.natide`, 99,97 %) y
`cueide` (la **única** `cua` de la empresa con el `cuacomcod` de esa naturaleza, 99,3 %, F-009 R13b); SI no hay naturaleza válida o
cuenta única, ENTONCES fallo de línea `naturaleza_no_valida` o `cuenta_no_resuelta`. (capa: unit)
R17. CUANDO una necesidad ya esté en otro comparativo o tenga `adjctride` ≠ 0, el sistema debe avisar
(`necesidad_en_otro_comparativo`, `necesidad_adjudicada`, con el índice) sin rechazarla (9 % en la UI, M81). (capa: unit)
R18. El sistema debe escribir una `comlin` por línea, en orden: `dncproide`, `dncide`, `pos` = 64·k, `numlin` = k, `can` =
`cantidad`, `pre` = `precio_referencia`; `ctride`, `canant`, `rqsproide`, `dcoproide` 0 (M81). (capa: unit)

## Ofertas: todas iguales, ficticias incluidas (D2-D4)

R19. Cada oferta debe traer `ente` (`con.ide`), `forma_pago` (`auxpag.cod`), `referencia_oferta` opcional (≤128) y en `precios` una
entrada por línea, en su orden, con `precio` ≥ 0 (0 = no ofertada, M84) de como mucho 6 decimales, `iva` (`con.cod` de un `iva`) y
`dto` opcional en (0, 100) con como mucho 2 decimales (D8, D11, D12). (capa: unit)
R20. El sistema debe validar cada oferta y acumular sus fallos en `ofertas_no_validas` (`details.ofertas`): `ente_no_encontrado`
(no es un `con.tip` 5 o 40 sin baja de la empresa), `forma_pago_no_valida` (no existe o tiene baja) e `iva_no_valido` (con el
índice del precio). OBJETIVO, OFICINA TÉCNICA y cualquier otro ficticio son ofertas de un `ref` más: sin lista ni comprobación de
nombre (D3, D4). El mismo ente dos veces se admite (204 comparativos en la UI, M86). (capa: unit)
R21. El sistema debe guardar las ofertas en el orden de la petición: `comprv.pos` = 64·k. (capa: unit)
R22. El sistema debe construir cada `dcopro` con `can` = la de su `comlin`; sin `dto`, `tar` = `pre` = `precio`, `dto` vacío y
`tot` = round(`can`·`pre`, 2); con `dto`, la regla de F-018 (`tar` = bruto, `dto` en texto de Sigrid, `tot` =
round(`can`·`tar`·(1 − `dto`/100), 2), `pre` = `tot`/`can`, o el neto sin redondear si `can` es 0); `ivaide` del `iva` de la
línea e `ivacuo` = round(`tot`·tasa, 2) (`Decimal`, `ROUND_HALF_UP`). (capa: unit)
R23. El sistema debe copiar en cada `dcopro` de su necesidad `proide`, `paride`, `cenide`, `caaide`, `unimed`, `res`, `tex` y
`cod2` (≥ 98 %, M84), y poner `natide` y `cueide` de R16, `prepma` = `pro.prepma`, `almide` = `obr.almide` (D13), `obride` de la
DNC, `comide`, `comlinide`, `dncide`, `dncproide`, `pos` y `numlin` de su `comlin`; lo demás, a 0 o vacío (design §6). (capa: unit)
R24. El sistema debe calcular en cada `dco`, como la UI (M84): `totbas` = Σ `tot`, `impnet` = `totbas`, `impbru` = Σ
round(`can`·`tar`, 2), `totiva` = Σ por IVA de round(base·tasa, 2), `totdoc` = `totbas` + `totiva`, `tot` = `totpag` = `totdoc`. (capa: unit)
R25. El sistema debe escribir cada `dco` por lista blanca (design §6): de la petición `entide`, `entref` = `referencia_oferta`,
`pagide` = `forma_pago`, `empide`; de la forma de pago `efeide`, `pagtex` y `pagfor` (M86); copiado de la ficha del ente `entcod`,
`entres`, `entcif`, `entciftip`, `entcifpai`, `diremp1` = `entres` y, si es un `prv`, `cueide`, `eioide`, banco y `dirdir1` (D13);
`obride`, `comide`, `cocide`, `cenide` y `almide` de la obra; `hor`, `synckey` (R31) y totales; fijas del alta `cla` 0 y `tipgar`
−1 (M83). (capa: unit)
R26. El sistema debe escribir el `con` de cada oferta con `tip` 12, `cod` reservado en su única serie `OC<aa>/` + 4 cifras (`aa`
del año de `con.fec`, `MAX` + 1 en la empresa), `res` = `<entres>. (<referencia_oferta>)` a 128 (86 %, M83), `fec` = hoy en Madrid
y `est` el inicial de Sigrid, PDT (D5). (capa: unit)
R27. El sistema debe escribir una `comprv` por oferta con `prvide` (ente `tip 5`) o `refide` (`tip 40`), `docide`, `pos` de R21 y
`shrlst`, `tabtec`, `fecndaenv`, `fecndarec` 0 (M82). (capa: unit)

## Comparativo, transacción e idempotencia

R28. El sistema debe escribir el `con` del comparativo con `tip` 46, `cod` reservado en la `serie` (D6): `<dnc.cod>_` + 4 cifras
para `<OBR>` (sin las revisiones con letra), `<prefijo><aa>/` + 4 cifras para las demás, `MAX` + 1 en la empresa; `res` = `resumen`
(1-128), `fec` = hoy en Madrid y `est` el inicial de la serie (`sercon.estini`; 0 → 1 CURS, M86; D5), resuelto contra `conest`
(`estado_inicial_no_encontrado`), igual que PDT para las ofertas. (capa: unit)
R29. El sistema debe escribir `com` con `dncide` (R15), `obride`, `empide` (R12), `natide`, `cocide` (R11) y lo demás a 0 (M80). (capa: unit)
R30. CUANDO se confirme, el sistema debe escribir en **una** transacción: `con` + `com`, `comlin` ×N y, por oferta, `con` + `dco`
+ `dcopro` ×N + `comprv`, y una fila de `dbo.log` por cada `con` (`ope` 1, `tab` `con`, `est` 1, `usu`); con los dos `cod` y
todos los `ide` reservados dentro bajo `sp_getapplock` en orden fijo (design §7); un choque de clave repite hasta
`DOMAIN_WRITE_MAX_RETRIES` y, agotados, `colision_de_clave` con el ERP intacto. (capa: unit)
R31. El sistema debe poner `synckey` = `referencia_externa` en **todas** las `dco` del comparativo (D7). SI ya hay una `dco` de la
empresa con ese `synckey`: con la misma obra y `resumen`, `idempotente` con su `cod` e `ide` sin escribir; si no,
`referencia_en_conflicto`. Se comprueba otra vez bajo el applock. (capa: unit)
R32. El sistema no debe escribir `dnc`, `dncpro`, `confir`, `conext`, `comlinpar`, `dcorec`, `dcopropar`, `dcoproana`, `dcoprodes`
ni `rcg`, ni cambiar estados, ni crear revisiones (`com.comide`), ni ejecutar `UPDATE` ni `DELETE`. (capa: unit)
R33. CUANDO se confirme, el sistema debe releer antes del COMMIT cada fila escrita (cuenta por tabla y columnas clave) sin fiarse de
`rowcount`; SI no cuadra, ENTONCES revertir y `filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R34. El sistema debe responder `estado` (`previsto`, `creado`, `idempotente`), `committed`, `dry_run`, `cod`, `con_ide`, `dnc`,
`lineas`, `ofertas` (`cod`, `con_ide`, `entide`, totales), `filas` por tabla y `avisos` (`cod_provisional` en la previa). (capa: unit)
R35. Los errores de dominio deben salir como 400 `details: {type, codigo[, lineas][, ofertas]}`; el 400 de validación, sin `input`
ni `ctx` (sin eco de importes). (capa: unit)
R36. El sistema debe registrar una traza por petición (obra, prefijo, `usu`, `serie`, `commit`, `estado`, `cod`, nº de líneas y
de ofertas, códigos, duración) y **nunca** textos, nombres, CIF ni importes. (capa: unit)
R37. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. No hay
ajustes de negocio: ni ficticios ni IVA por configuración. (capa: unit)
R38. `azure-apps/sigrid_api.md` (§4, §7.6, §8.12 nueva, §9.6 y §10), `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar la ruta, los ajustes, los applocks, lo que manda el llamante y lo que **no** hace, en el mismo trabajo. (capa: unit)

Criterios manuales: T16-T17 de `tasks.md` (previas y una grabación autorizada; V1, V2, V5 y V6 de `explore_F-020.md`).
