# F-020 · Alta de un comparativo de ofertas con sus ofertas (v4)

Rigor **critico**. Cifras de [`explore_F-020.md`](../../progress/explore_F-020.md) (M78-M98). v4 (2026-11-26): D1-D18 decididas
(`design.md` §10) y nueve correcciones del humano. Principio: **la API no calcula ni elige**; registra lo que manda la app y valida
formato, existencia, que se pueda registrar y que no haya duplicados. Es suyo solo lo que el llamante no puede decidir: reservar
`ide` y `cod`, la transacción, el `log`, la idempotencia y copiar los datos maestros (D13). Todo de una vez: el comparativo con
todas sus ofertas en una llamada; añadir ofertas después queda fuera. Las abiertas D19-D23 llevan aquí la opción **recomendada**.

## Entrada, llaves y llamantes

R1. CUANDO llegue `POST /api/sigrid/comparativo`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-008 R1). (capa: unit)
R2. SI `lineas` u `ofertas` vienen vacías; se repite una `necesidad` en `lineas`; los `precios` de una oferta no traen exactamente
una entrada por necesidad del comparativo (falta, sobra o se repite: se emparejan **por `necesidad`, no por posición**); o un número
de R13, R19 o R24 o una `fecha` (R9b) faltan o están fuera de formato, ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones y respuesta, sin escribir. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_COMPARATIVO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_comparativos_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `referencia_externa` (1-128) no empieza por un prefijo de `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA`, ENTONCES
`referencia_no_permitida`; la lista vacía no admite ninguno. (capa: unit)
R7. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R8. SI `lineas` supera `SIGRID_COMPARATIVO_MAX_LINEAS` (defecto 400), `ofertas` `SIGRID_COMPARATIVO_MAX_OFERTAS` (20) o líneas ×
ofertas `SIGRID_COMPARATIVO_MAX_LINEAS_OFERTA` (1.200), ENTONCES `demasiadas_lineas`, `demasiadas_ofertas` o
`demasiadas_lineas_de_oferta`, aun en previa. Topes técnicos por encima del máximo de 2026 (354, 19 y 1.030; p99 104, 9 y 430, M93). (capa: unit)
R8b. El sistema debe escribir cada tabla con `INSERT` de varias filas, cada sentencia con como mucho 2.099 parámetros y 1.000
filas (`dcopro` 29 por sentencia, `dco` 14, `con` 110, M93), en el orden de R30. (capa: unit)
R8c. El sistema debe medir la transacción (del primer applock al COMMIT o ROLLBACK) y registrar en la traza su duración y el número
de sentencias; con los topes de R8 debe durar menos de la mitad de `APPLOCK_TIMEOUT_MS`, porque mientras dura frena a
`sigrid/albaran` y `sigrid/factura` (applocks de `con`) y a los usuarios del escritorio (`UPDLOCK, HOLDLOCK` sobre `MAX(ide)`). (capa: unit; la duración, manual T19)

## Cabecera: lo que manda la app y se valida

R9. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`. (capa: unit)
R9b. El comparativo y cada oferta deben traer `fecha` (`AAAAMMDD`, de calendario), que va a `con.fec` tal cual, sin defecto (D18).
SI está a más de 31 días de hoy en Madrid, ENTONCES `fecha_fuera_de_margen` (de la oferta, como fallo de R20): el año decide la
serie `OC<aa>/` y la UI pone siempre el día del alta (1.758 de 1.759, ninguna de otro año, M98) (D22). (capa: unit)
R9c. SI la `empresa` figura en `conpro.empstr` de algún proceso `tip 46` (hoy 25, 27 y 31: circuito de UTE), ENTONCES
`empresa_en_ute`, antes de leer la obra. Las UTE quedan fuera de alcance (D21, M97). (capa: unit)
R10. SI `serie` no es un `sercon.ide` de `tip 46` de la empresa o de todas (`emp` 0), ENTONCES `serie_no_valida` (D6). (capa: unit)
R11. SI `actividad` no es un `auxpronat.cod` sin baja, ENTONCES `actividad_no_valida`; SI viene `tipo_contrato` y no es un
`auxobrcoc.cod`, ENTONCES `tipo_contrato_no_valido`; sin él, `cocide` 0 (M80). (capa: unit)
R12. SI `empleado` del comparativo, o el opcional de una oferta, no es el `cod` de un `con.tip 43` sin baja de la empresa, ENTONCES
`empleado_no_encontrado` (de la oferta, fallo de R20). El del comparativo va a `com.empide`; cada `dco.empide`, el de su oferta o,
si no lo trae, el del comparativo (D9; 93 % igual en la UI, M83). (capa: unit)

## Estados (D5, D16; abiertas D19 y D20)

R12b. El comparativo debe traer `estado` (`conest.est`) y cada oferta el suyo. SI no es un `conest.est` del `tip` (46 o 12), ENTONCES
`estado_no_valido` (de la oferta, como fallo de R20). (capa: unit)
R12c. SI el estado del comparativo no es el **inicial de su serie** (`sercon.estini`; 0 → 1 CURS, 100 CURSINST en `COMINST`: la serie
que manda la app decide si es de instalaciones) o el de una oferta no es 1 PDT, 2 SOL o 3 REB, ENTONCES `estado_no_admitido` (D16).
DONDE D20 sea (a), se admite además 6 ADEF en **una** oferta como mucho (`varias_ofertas_adef`; 0 de 2.356 con dos, M96). (capa: unit)
R12d. CUANDO una oferta llegue en 3 REB (o en 6 ADEF con D20 (a)), el sistema debe escribir además lo que deja el proceso que pone ese
estado en el escritorio (D19 (a), M96): una fila de `rac` y un `log ope 5` por proceso, «Oferta recibida» (1622, 1 → 3) y, para ADEF,
«Oferta para adjudicar» (1624, 3 → 6), con el `usu` y la hora del alta. (capa: unit)

## Líneas del comparativo (D1, D10)

R13. Cada línea debe traer `necesidad` (`dncpro.ide`), `cantidad` y `precio_referencia`, ≥ 0 con como mucho 6 decimales (D10). (capa: unit)
R14. El sistema debe validar cada necesidad y acumular **todos** los fallos en `lineas_no_validas` (`details.lineas`:
`{indice, necesidad, codigo, mensaje}`): `necesidad_no_encontrada`; `necesidad_de_otra_obra`; `necesidad_no_comprable` (nodo padre,
`proide` 0 o `paride` 0, M81); y las de R16. (capa: unit)
R15. SI las necesidades son de más de una DNC, ENTONCES `necesidades_de_varios_documentos`; la DNC del comparativo
(`com.dncide`, `comlin.dncide`) es la de sus necesidades. La API no crea ni toca la DNC. (capa: unit)
R16. El sistema debe copiar de la ficha del producto, como la UI (D13, M84), `natide` (`pro.natide`) y `cueide` (la **única** `cua`
de la empresa con el `cuacomcod` de esa naturaleza, F-009 R13b); SI no hay naturaleza válida o cuenta única, ENTONCES
`naturaleza_no_valida` o `cuenta_no_resuelta`, con el `cod` del producto y de su naturaleza en el fallo. (capa: unit)
R17. CUANDO una necesidad ya esté en otro comparativo o tenga `adjctride` ≠ 0, el sistema debe avisar
(`necesidad_en_otro_comparativo`, `necesidad_adjudicada`, con el índice) sin rechazarla (9 % en la UI, M81). (capa: unit)
R18. El sistema debe escribir una `comlin` por línea, en orden: `dncproide`, `dncide`, `pos` = 64·k, `numlin` = k, `can` =
`cantidad`, `pre` = `precio_referencia`; `ctride`, `canant`, `rqsproide`, `dcoproide` 0 (M81). (capa: unit)

## Ofertas (D2-D4, D8, D11, D12, D14, D17; abierta D23)

R19. Cada oferta debe traer `ente` (`con.ide`), `forma_pago` (`auxpag.cod`), `estado`, `fecha`, `resumen` (1-128), `empleado`
opcional (R12), `referencia_oferta` opcional (≤ 128) y `precios`, uno por necesidad: `necesidad`, `precio` (bruto) ≥ 0 (0 = no
ofertada), `dto` opcional en (0, 100) con ≤ 2 decimales, `precio_neto` (obligatorio con `dto`, ≤ 10 decimales: Sigrid guarda
importe / cantidad sin redondear, M94; sin `dto`, si viene, igual a `precio`, si no `precio_neto_sin_dto`), `importe` y `cuota_iva`
(≥ 0, 2 decimales) e `iva` (`con.cod` de un `iva`), opcional DONDE D23 (a): sin él, `ivaide` 0 y `cuota_iva` 0 (M95). (capa: unit)
R20. El sistema debe validar cada oferta y acumular sus fallos en `ofertas_no_validas` (`details.ofertas`): `ente_no_encontrado`
(no es un `con.tip` 5 o 40 sin baja de la empresa), `forma_pago_no_valida`, `iva_no_valido` (con la necesidad), los de fecha (R9b),
empleado (R12), estado (R12b, R12c) y cuadre (R24). OBJETIVO, OFICINA TÉCNICA y cualquier ficticio son ofertas de un `ref` más, sin
lista ni trato especial (D3, D4). El mismo ente dos veces se admite (M86). (capa: unit)
R21. El sistema debe guardar las ofertas en el orden de la petición (`comprv.pos` = 64·k) y sus líneas en el orden de `lineas`. (capa: unit)
R22. El sistema debe escribir cada `dcopro` **sin recalcular**: `can` = la de su `comlin`, `tar` = `precio`, `pre` = `precio_neto`
(o `precio`), `dto` en el texto de Sigrid (`10%`, `1,5%`; vacío sin `dto`; `texto_de_dto`, D17), `tot` = `importe`, `ivacuo` =
`cuota_iva` e `ivaide` el de su `iva`. (capa: unit)
R23. El sistema debe copiar en cada `dcopro` de su necesidad `proide`, `paride`, `cenide`, `caaide`, `unimed`, `res`, `tex` y
`cod2`, y poner `natide` y `cueide` de R16, `prepma` = `pro.prepma`, `almide` = `obr.almide` (D13), `obride` de la DNC, `comide`,
`comlinide`, `dncide`, `dncproide`, `pos` y `numlin` de su `comlin`; lo demás, a 0 o vacío (design §6). (capa: unit)
R24. Cada oferta debe traer `totales` (`importe_bruto`, `base`, `cuota_iva`, `total`, ≥ 0, 2 decimales). SI no se cumple una de
estas reglas, medidas en `decimal` sobre 83.013 líneas y 7.628 ofertas de 2026 (M94, M95), ENTONCES fallo de oferta
`totales_no_cuadran` con `campo`, `necesidad` (si es de línea), `esperado` y `diferencia`, solo para diagnóstico (D14):
(L1) `importe` = R(`can`·`precio_neto`) ± 0,01; (L2) con `dto`, `importe` = R(`can`·`precio`·(1 − `dto`/100)) ± 0,01 y
|`can`·`precio_neto` − `importe`| ≤ 0,005 (con `can` 0, `precio_neto` = `precio`·(1 − `dto`/100)); (L3) `cuota_iva` = R(`importe`·tasa)
exacta; (T1) `base` = Σ `importe`; (T2) `importe_bruto` = Σ R(`can`·`precio`); (T3) `cuota_iva` = Σ por IVA de R(base del IVA ·
tasa); (T4) `total` = `base` + `cuota_iva`; las T, exactas. R = redondeo al céntimo, mitad hacia arriba. (capa: unit)
R24c. **(Enmienda CR2, 2026-11-28, decisión del humano.)** Las magnitudes de R13 (`cantidad`, `precio_referencia`), R19 (`precio`,
`precio_neto`, `importe`, `cuota_iva`) y R24 (los cuatro totales) deben ser ≤ 10^12; si no, 400 sin `codigo` (R1). Es formato, no
negocio: sin cota, `importe / cantidad` de más de 50 cifras enteras no cabe en el `decimal` del cuadre y la ruta daba 500
(revisión de evidencias, §E bis). Con ella el cociente mayor es 10^12 / 0,000001 = 10^18 (19 cifras + 10 decimales ≤ 60). (capa: unit)
R24b. El sistema debe escribir los totales de la `dco` tal como llegan, nunca el `esperado`: `impbru` = `importe_bruto`, `totbas` =
`impnet` = `base`, `totiva` = `cuota_iva`, `totdoc` = `tot` = `totpag` = `total` (M84). (capa: unit)
R25. El sistema debe escribir cada `dco` por lista blanca (design §6): de la petición `entide`, `entref`, `pagide`, `empide` (R12);
de la forma de pago `efeide`, `pagtex` y `pagfor`; de la ficha del ente `entcod`, `entres`, `entcif`, `entciftip`, `entcifpai`,
`diremp1` y, si es un `prv`, `cueide`, `eioide`, banco y `dirdir1` (D13); `obride`, `comide`, `cocide`, `cenide` y `almide` de la
obra; `hor`, `synckey` (R31) y R24b; fijas `cla` 0 y `tipgar` −1 (M83). (capa: unit)
R26. El sistema debe escribir el `con` de cada oferta con `tip` 12, `cod` reservado en su serie `OC<aa>/` + 4 cifras (`aa` del año
de su `fecha`, `MAX` + 1 en la empresa), `res` = `resumen`, `fec` = `fecha` y `est` = `estado`. (capa: unit)
R27. El sistema debe escribir una `comprv` por oferta con `prvide` (ente `tip 5`) o `refide` (`tip 40`), `docide`, `pos` (R21) y
`shrlst`, `tabtec`, `fecndaenv`, `fecndarec` 0 (M82). (capa: unit)

## Comparativo, transacción e idempotencia

R28. El sistema debe escribir el `con` del comparativo con `tip` 46, `cod` reservado en la `serie` (D6): `<dnc.cod>_` + 4 cifras
para `<OBR>` (sin las revisiones con letra), `<prefijo><aa>/` + 4 cifras para las demás (`aa` de su `fecha`), `MAX` + 1 en la
empresa; `res` = `resumen` (1-128), `fec` = `fecha` y `est` = `estado`. (capa: unit)
R29. El sistema debe escribir `com` con `dncide` (R15), `obride`, `empide` (R12), `natide`, `cocide` (R11) y lo demás a 0 (M80). (capa: unit)
R30. CUANDO se confirme, el sistema debe escribir en **una** transacción: `con` + `com`, `comlin`, y por oferta `con` + `dco` +
`dcopro` + `comprv`; las `rac` de R12d; y en `dbo.log` un `ope 1` por cada `con` (`tab` `con`, `est` 1, `usu`) más los `ope 5` de
R12d; con los `cod` y todos los `ide` reservados dentro bajo `sp_getapplock` en orden fijo (design §7); un choque de clave repite
hasta `DOMAIN_WRITE_MAX_RETRIES` y, agotados, `colision_de_clave` con el ERP intacto. (capa: unit)
R31. El sistema debe poner `synckey` = `referencia_externa` en **todas** las `dco` del comparativo (D7). SI ya hay una `dco` de la
empresa con ese `synckey`, el sistema debe comparar obra, `resumen`, número de líneas y de ofertas, el conjunto de necesidades y el
de entes: si todo coincide, `idempotente` con su `cod` e `ide` sin escribir; si algo difiere, `referencia_en_conflicto` con
`details.diferencias` (los nombres de lo que difiere, sin valores). Se comprueba otra vez bajo el applock. (capa: unit)
R32. El sistema no debe escribir `dnc`, `dncpro`, `confir`, `conext`, `comlinpar`, `dcorec`, `dcopropar`, `dcoproana`, `dcoprodes`
ni `rcg`, ni `rac` salvo R12d, ni ejecutar procesos ni lanzar firmas (eso es F-024), ni crear revisiones, ni `UPDATE` ni `DELETE`. (capa: unit)
R33. CUANDO se confirme, el sistema debe releer antes del COMMIT cada fila escrita (cuenta por tabla y columnas clave) sin fiarse de
`rowcount`; SI no cuadra, ENTONCES revertir y `filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R34. El sistema debe responder `estado` (`previsto`, `creado`, `idempotente`), `committed`, `dry_run`, `cod`, `con_ide`, `dnc`,
`lineas`, `ofertas` (`cod`, `con_ide`, `entide`, `estado`), `filas` por tabla y `avisos` (`cod_provisional` en la previa). (capa: unit)
R35. Los errores de dominio deben salir como 400 `details: {type, codigo[, lineas][, ofertas][, diferencias]}`; el 400 de validación,
sin `input` ni `ctx`. Solo `totales_no_cuadran` lleva importes (`esperado`, `diferencia`), los de la propia petición. (capa: unit)
R36. El sistema debe registrar una traza por petición (obra, prefijo, `usu`, `serie`, estados, `commit`, `estado`, `cod`, nº de
líneas y de ofertas, códigos, duración total, duración de la transacción y sentencias, R8c) y **nunca** textos, nombres, CIF ni importes. (capa: unit)
R37. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. No hay
ajustes de negocio: ni ficticios, ni IVA, ni estados, ni tolerancias, ni margen de fechas por configuración. (capa: unit)
R38. `azure-apps/sigrid_api.md` (§4, §7.6, §8.12 nueva, §9.6 y §10), `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar la ruta, los ajustes, los applocks y su duración, lo que manda el llamante, las reglas de cuadre de R24, lo que **no**
hace (no calcula, no lanza firmas) y qué hacer ante `cuenta_no_resuelta`, que la app no puede arreglar (design §8). (capa: unit)

Criterios manuales: T18-T19 de `tasks.md` (previas y una grabación autorizada; V1, V2, V5-V8 de `explore_F-020.md`).
