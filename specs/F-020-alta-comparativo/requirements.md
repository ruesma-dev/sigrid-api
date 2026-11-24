<!-- specs/F-020-alta-comparativo/requirements.md -->
# F-020 · Alta de un comparativo de ofertas con sus ofertas (v1)

Rigor **critico**. Cifras de [`explore_F-020.md`](../../progress/explore_F-020.md) (M78-M85). Decisiones D1-D9 en
[`design.md`](design.md) §10: los requisitos llevan la opción **recomendada**; si el humano elige otra, se reescriben antes de
implementar. **Alta en su estado inicial**: `con` 46 + `com` + `comlin` ×N y, por oferta, `con` 12 + `dco` + `dcopro` ×N +
`comprv`, más el `log`. **La API registra y valida; no deduce**: qué líneas, qué proveedores y qué precios los manda el llamante.

## Entrada, llaves y llamantes

R1. CUANDO llegue `POST /api/sigrid/comparativo`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-008 R1). (capa: unit)
R2. SI `lineas` viene vacía; no viene ninguna oferta (ni invitada, ni `objetivo`, ni `oficina_tecnica`); una oferta no trae
exactamente un precio por línea; se repite una `necesidad`; o un `precio`, una `cantidad` o un `dto` están fuera de rango
(R14, R21), ENTONCES el sistema debe responder 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_COMPARATIVO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_comparativos_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `referencia_externa` (1-128) no empieza por un prefijo de `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA`, ENTONCES
`referencia_no_permitida`; la lista vacía no admite ninguno. (capa: unit)
R7. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R8. SI `lineas` supera `SIGRID_COMPARATIVO_MAX_LINEAS` (defecto 400) o las ofertas, contadas las ficticias,
`SIGRID_COMPARATIVO_MAX_OFERTAS` (defecto 25), ENTONCES `demasiadas_lineas` o `demasiadas_ofertas`, aun en previa. (capa: unit)

## Obra, necesidades, actividad y empleado

R9. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. (capa: unit)
R10. El sistema debe tomar el documento de necesidades de compra de la obra (`dnc.obride`, M80); SI no hay ninguno, ENTONCES
`obra_sin_necesidades`; SI hay más de uno, ENTONCES `varias_necesidades`. La API no crea DNC (D1). (capa: unit)
R11. SI `actividad` no es un `auxpronat.cod` sin baja, ENTONCES `actividad_no_valida`; SI viene `tipo_contrato` y no es un
`auxobrcoc.cod`, ENTONCES `tipo_contrato_no_valido`; sin él, `cocide` 0 (M80). (capa: unit)
R12. El sistema debe poner como empleado (`com.empide`, `dco.empide`) el `con.tip 43` de la empresa cuyo `cod` es `usu.codemp`
(M80); SI no lo hay, el `obr.empide` con aviso `empleado_de_la_obra` (D9); SI tampoco, `usuario_sin_empleado`. (capa: unit)

## Líneas del comparativo (D1: desde la DNC)

R13. El sistema debe resolver cada `lineas[i].necesidad` como `dncpro.ide` y acumular **todos** los fallos en
`lineas_no_validas` (`details.lineas`: `{indice, codigo, mensaje}`): `necesidad_no_encontrada`; `necesidad_de_otra_obra` (de otra
DNC); `necesidad_no_comprable` (nodo padre, `proide` 0 o `paride` 0). (capa: unit)
R14. El sistema debe tomar `cantidad` y `precio_referencia` de la petición o, si faltan, `dncpro.can` y `dncpro.pre` (M81); los
dos ≥ 0 con como mucho 6 decimales (R2). (capa: unit)
R15. CUANDO una necesidad ya esté en otro comparativo o tenga `adjctride` ≠ 0, el sistema debe avisar
(`necesidad_en_otro_comparativo`, `necesidad_adjudicada`, con el índice) sin rechazarla (M81: 9 %). (capa: unit)
R16. El sistema debe tomar la naturaleza de la línea de oferta de la ficha del producto (`pro.natide`, M84) y su cuenta como la
**única** `cua` de la empresa con el `cuacomcod` de esa naturaleza (F-009 R13b); SI no hay naturaleza válida o cuenta única,
ENTONCES fallo de línea `naturaleza_no_valida` o `cuenta_no_resuelta` en `lineas_no_validas`. (capa: unit)
R17. El sistema debe escribir una `comlin` por línea, en orden: `dncproide`, `dncide`, `pos` = 64·k, `numlin` = k, `can` y `pre`
de R14; `ctride`, `canant`, `rqsproide`, `dcoproide` 0. (capa: unit)

## Ofertas: invitados y ficticios

R18. El sistema debe resolver cada oferta invitada por `proveedor.cif` (los `prv` sin baja de la empresa con ese CIF: ninguno,
`proveedor_no_encontrado`; varios, `proveedor_ambiguo`) **o** por `proveedor.referencia` (`con.tip 40` de la empresa sin baja:
`referencia_no_encontrada`; si su nombre es de un ficticio, `referencia_ficticia`) (D2); el mismo ente dos veces,
`proveedor_repetido`. Todos los fallos juntos en `ofertas_no_validas` (`details.ofertas`). (capa: unit)
R19. DONDE vengan `objetivo` u `oficina_tecnica`, el sistema debe usar el `ref` de esa clave en `SIGRID_COMPARATIVO_FICTICIOS`
(D3); SI falta la clave, no es un `con.tip 40` sin baja de la empresa o su nombre, sin tildes ni mayúsculas, no contiene
`OBJETIVO` u `OFICINA TECNICA`, ENTONCES `ficticio_no_configurado` con la clave. No admite otros ficticios (D4). (capa: unit)
R20. El sistema debe ordenar las ofertas `oficina_tecnica`, `objetivo` y las invitadas en el orden de la petición (M82). (capa: unit)
R21. Cada oferta debe traer en `precios` una entrada por línea, en su orden: `precio` ≥ 0 (0 = no ofertada, M84) con como mucho 6
decimales y `dto` opcional en (0, 100) con como mucho 2 decimales (D8). (capa: unit)
R22. El sistema debe construir cada `dcopro` con `can` = la de su `comlin`; sin `dto`, `tar` = `pre` = `precio`, `dto` vacío y
`tot` = round(`can`·`pre`, 2); con `dto`, la regla de F-018 (`tar` = bruto, `dto` en texto de Sigrid, `tot` =
round(`can`·`tar`·(1 − `dto`/100), 2), `pre` = `tot`/`can`, o el neto sin redondear si `can` es 0); `ivacuo` = round(`tot`·tasa,
2) con la tasa del IVA de `SIGRID_COMPARATIVO_IVA` (defecto `I21`, M84; `Decimal`, `ROUND_HALF_UP`). (capa: unit)
R23. El sistema debe copiar en cada `dcopro` de su necesidad `proide`, `paride`, `cenide`, `caaide`, `unimed`, `res`, `tex` y
`cod2`, y poner `natide` y `cueide` de R16, `almide` = `obr.almide`, `prepma` = `pro.prepma`, `obride` de la DNC, `comide`,
`comlinide`, `dncide`, `dncproide`, `pos` y `numlin` de su `comlin`; lo demás, a 0 o vacío (design §6). (capa: unit)
R24. El sistema debe calcular en cada `dco` `totbas` = Σ `tot`, `impnet` = `totbas`, `impbru` = Σ round(`can`·`tar`, 2),
`totiva` = round(`totbas`·tasa, 2), `totdoc` = `totbas` + `totiva` y `tot` = `totpag` = `totdoc` (M84). (capa: unit)
R25. El sistema debe escribir cada `dco` por lista blanca (design §6): `ent*` del ente, `diremp1` = `entres`, `cla` 0, `tipgar`
−1, `hor`, `obride`, `comide`, `cocide`, `cenide` y `almide` de la obra, `empide` (R12), `synckey` (R33); de un `prv`, su `cif`,
`cueide`, pago, efecto, banco y dirección; de un `ref`, `pagide` 23 y `efeide` 7 sin cuenta ni banco (M83). (capa: unit)
R26. El sistema debe escribir el `con` de cada oferta con `tip` 12, `cod` `OC<aa>/` + 4 cifras (`aa` del año de `con.fec`,
`MAX` + 1 en la empresa), `res` = `<entres>. (<referencia_oferta>)` a 128, `fec` = hoy en Madrid y `est` PDT (D5). (capa: unit)
R27. El sistema debe escribir una `comprv` por oferta con `prvide` (de un `prv`) o `refide` (de un `ref`), `docide`, `pos` =
64·k en el orden de R20 y `shrlst`, `tabtec`, `fecndaenv`, `fecndarec` 0. (capa: unit)

## Comparativo y transacción

R28. El sistema debe escribir el `con` del comparativo con `tip` 46, `cod` = `<dnc.cod>_` + 4 cifras (`MAX` + 1 sobre los `tip 46`
de la empresa con ese prefijo y 4 cifras exactas, sin las revisiones con letra; D6), `res` = `resumen` (1-128), `fec` = hoy en
Madrid y `est` CURS; los estados CURS (46) y PDT (12), resueltos contra `conest` (`estado_inicial_no_encontrado`). (capa: unit)
R29. El sistema debe escribir `com` con `dncide`, `obride`, `empide` (R12), `natide` (R11), `cocide` y lo demás a 0 (M80). (capa: unit)
R30. CUANDO se confirme, el sistema debe escribir en **una** transacción: `con` + `com`, `comlin` ×N y, por oferta, `con` + `dco`
+ `dcopro` ×N + `comprv`, y una fila de `dbo.log` por cada `con` (`ope` 1, `tab` `con`, `est` 1, `usu`). (capa: unit)
R31. El sistema debe reservar los dos `cod` y todos los `ide` dentro de la transacción bajo `sp_getapplock` en orden fijo (design
§7); un choque de clave repite la transacción hasta `DOMAIN_WRITE_MAX_RETRIES` y, agotados, `colision_de_clave` con el ERP
intacto. (capa: unit)
R32. El sistema no debe escribir `dnc`, `dncpro`, `confir`, `conext`, `comlinpar`, `dcorec`, `dcopropar`, `dcoproana`, `dcoprodes`
ni `rcg`, ni cambiar estados, ni crear revisiones (`com.comide`), ni ejecutar `UPDATE` ni `DELETE`. (capa: unit)

## Idempotencia, relectura, respuesta y traza

R33. El sistema debe poner `synckey` = `referencia_externa` en **todas** las `dco` del comparativo (D7). SI ya hay una `dco` de la
empresa con ese `synckey`: con la misma obra y `resumen`, `idempotente` con su `cod` e `ide` sin escribir; si no, ENTONCES
`referencia_en_conflicto`. Se comprueba otra vez bajo el applock. (capa: unit)
R34. CUANDO se confirme, el sistema debe releer antes del COMMIT cada fila escrita (cuenta por tabla y columnas clave) sin fiarse de
`rowcount`; SI no cuadra, ENTONCES revertir y `filas_afectadas_inesperadas`. (capa: unit)
R35. El sistema debe responder `estado` (`previsto`, `creado`, `idempotente`), `committed`, `dry_run`, `cod`, `con_ide`, `dnc`,
`lineas` (necesidad, partida, unidad, cantidad, precio de referencia), `ofertas` (tipo, `cod`, `con_ide`, `entide`, totales),
`filas` por tabla y `avisos` (`cod_provisional` en la previa). (capa: unit)
R36. Los errores de dominio deben salir como 400 `details: {type, codigo[, lineas][, ofertas]}`; el 400 de validación, sin `input`
ni `ctx` (sin eco de CIF ni importes). (capa: unit)
R37. El sistema debe registrar una traza por petición (obra, prefijo, `usu`, `commit`, `estado`, `cod`, nº de líneas, nº de ofertas
por tipo, códigos, duración) y **nunca** textos, nombres, CIF ni importes. (capa: unit)

## Compatibilidad y documentación

R38. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa; SI
`SIGRID_COMPARATIVO_FICTICIOS` no es un JSON con claves de {`objetivo`, `oficina_tecnica`} y enteros > 0, ENTONCES la validación de
`Settings` falla. (capa: unit)
R39. `azure-apps/sigrid_api.md` (§4, §7.6, §8.12 nueva, §9.6 y §10), `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar la ruta, los ajustes, los applocks y lo que **no** hace, en el mismo trabajo. (capa: unit)

Criterios manuales: T16-T17 de `tasks.md` (previas y una grabación autorizada; V1, V2 y V5 de `explore_F-020.md`).
