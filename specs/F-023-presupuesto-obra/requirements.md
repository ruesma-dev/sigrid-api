# F-023 · Presupuesto de una obra: estructura, edición, medición, precio y descomposición (v4, pendiente de aprobación)

Rigor **critico**. Cifras de [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR29); formatos exactos en
[`formatos.md`](formatos.md); decisiones en `design.md` §11. **Decidido por el humano (2026-12-16):** COSTE (3), VENTA (7) y
CERTIFICACIÓN (5), solo fase 0, master fuera; se editan `res`, `unimed`, `tex` (mover = F-029); una partida nueva lleva filas en los
mismos ámbitos y versiones que en la 0728; medición desglosada con detalle, borrado o «dejar»; descomposición entera y línea a
línea; precio calculado en COSTE y el de la app en VENTA y CERTIFICACIÓN; tope 10.000 nodos; **en COSTE la descomposición ES la planificación de compras** (`dncpro`); Oficina técnica fuera.
`POST /api/sigrid/presupuesto`: **la app decide los datos de negocio; la API valida y registra** la mecánica de Sigrid. Frontera con
F-026: F-023 nunca escribe `planif` ni `obrfasamb`. «Fase B» = alta y edición de líneas de `dncpro` (D20). «(D*n*)» = decisión.

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/presupuesto`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1 y F-026 R1). (capa: unit)
R2. SI no vale alguno de: `ambito` ∈ {3, 5, 7}; `fase` = 0; `referencia_externa` (1-40, sin `|` ni saltos); `nodos` (≥ 1); nodo con
exactamente uno de `ide` (> 0) y `codigo` (1-24), con `codigo` también `tipo` (`capitulo` | `partida`), `resumen` y como mucho un
padre (`padre_ide`, `padre_codigo`, `padre_ref`); `ref` (1-24) única; `resumen` 1-128, `unidad` ≤ 8, `texto` ≤ 32.000; capítulo con
algo de fila; a lo sumo uno de `medicion` y `medicion_desglose`; `desglose_existente` ∈ {`borrar`, `dejar`}, y `dejar` sin
`medicion` ni `medicion_desglose`; renglón de desglose (≤ 500) con `comentario` cp1252 sin `|` ni saltos y `uds`, `largo`,
`ancho`, `alto`; a lo sumo uno de `descomposicion` y `cambios_descomposicion` (≤ 500 líneas); campos de línea según el ámbito
(`design.md` §6) con sus longitudes, `factor` > 0, `tipo` ∈ {3, 4, 8, 9, 10, 11, 13} y textos de `des` sin `|` ni `~` (saltos solo
en `texto`); |medición| ≤ 10^9, |precio| ≤ 10^12, ≤ 6 decimales, ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones, avisos y respuesta, sin
escribir; lo nuevo sale con `ide` null. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PRESUPUESTO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_presupuesto_deshabilitada`, tras validar y antes del caso de uso; ninguna otra llave la abre. CON `commit: true`, el
sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la base en `ALLOWED_WRITE_DATABASES`
(vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R5. SI llega descomposición con `ambito` 3 (fase B) y `SIGRID_PRESUPUESTO_COMPRAS_ENABLED` no es verdadera, ENTONCES
`planificacion_compras_deshabilitada`, aun en previa (D20). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI `nodos` supera `SIGRID_PRESUPUESTO_MAX_NODOS` (defecto 10.000, D11), ENTONCES `demasiados_nodos`, aun en previa. (capa: unit)

## Obra, cabecera y nodos (D2, D10)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja (ninguna o varias: `obra_no_encontrada`) y leer la
fila de `obrfasamb` (obra, `ambito`, 0): ninguna → `fase_sin_cabecera`; `act` ≠ 1 → `fase_no_activa`; `est` ≠ 0 → `fase_cerrada`.
(capa: unit)
R9. El sistema debe leer el árbol (`obrparpar`) y resolver cada nodo: con `ide`, un nodo de la obra; con `codigo`, su padre
(`padre_ide`: capítulo de la obra; `padre_codigo`: el único capítulo con ese código; `padre_ref`: un capítulo de la petición; sin
padre: la raíz) y el nodo con ese código bajo ese padre, que se usa si existe con el mismo `tipo` (D2; 0 repetidos recientes, PR8).
(capa: unit)
R10. El sistema debe acumular **todos** los fallos de nodo en `nodos_no_validos` (`details.nodos`: `{indice, ref, codigo_fallo[,
linea][, candidatos]}`): `nodo_no_encontrado`, `no_es_partida`, `padre_no_encontrado`, `padre_ambiguo` (`candidatos` ≤ 20),
`padre_no_es_capitulo`, `ref_desconocida`, `ref_circular`, `codigo_ambiguo`, `tipo_distinto`, `nodo_repetido`, `partida_sin_fila`
(sin fila y sin medición), `medicion_desglosada` (R19), `descomposicion_no_legible` (R20), `descomposicion_de_compras` (R22),
`linea_no_encontrada` y `linea_no_coincide` (R23, R27), `naturaleza_no_encontrada` (R24), `producto_no_encontrado` y
`linea_comprometida` (R27). (capa: unit)

## Edición de nodos y estructura nueva (D3, D4, D9, D14)

R11. CUANDO un nodo existente traiga `resumen`, `unidad` o `texto` distintos, el sistema debe actualizar solo `res`, `unimed`,
`tex` de `obrparpar` (`texto` `""` → NULL) y avisar `nodo_comun_modificado` (`indice`, `ide`, `campos`, `ambitos` con alguna fila
del nodo, incluidos los del master): el árbol es común (D14). Nunca cambia `cod`, padre ni `pos`. (capa: unit)
R12. CUANDO un nodo no exista, el sistema debe crear su fila de `obrparpar` con `obride`, `padide` (0 en la raíz), `tip`, `cod`,
`res`, `tex`, `unimed` (o `''`), `haydes`, `tipcos`, `ctride` y `caaide` **del padre** (0 en la raíz; PR7), las demás a 0 o `''`
(nunca NULL), y `pos` = mayor `pos` de los hermanos + 128, o 128, en el orden de `nodos` (PR8). (capa: unit)
R13. CUANDO se cree una partida, el sistema debe crear además sus filas vacías (`formatos.md` §4) en los ámbitos 3, 5 y 7 fase 0
distintos del pedido y en cada versión de 8 y 11 con fila de `obrfasamb` en la obra, cerrada o no; nunca en 9 (D4b; así la 0728,
PR28). En el master solo se insertan esas filas vacías, nunca se actualiza nada. (capa: unit)

## Fila de la partida en el ámbito pedido (D5, D13)

R14. Por cada partida con algo de fila, el sistema debe escribir solo la fila (obra, partida, `ambito`, 0): nueva con las columnas
de `formatos.md` §4, o existente actualizando solo lo que difiera de `can`, `pre`, `des`, `haydes`, `med`, `haymed`. (capa: unit)
R15. CON `medicion` y fila sin desglose (`haymed` 0 o nueva), `can` = `medicion`. (capa: unit)
R16. CON `medicion_desglose`, el sistema debe escribir `med` en el formato de `formatos.md` §1, `haymed` 1 y `can` = la suma de
§1, sustituyendo el desglose que hubiera (D5 i). (capa: unit)
R17. CON `medicion` y `desglose_existente` `borrar` sobre una fila con `haymed` 1, `med` NULL, `haymed` 0 y `can` = `medicion`
(D5 ii). (capa: unit)
R18. CON `desglose_existente` `dejar`, el sistema no debe tocar `can`, `med` ni `haymed` de la fila (D5 iii). (capa: unit)
R19. SI la fila tiene `haymed` 1, llega `medicion` distinta de `can` y no llega `desglose_existente`, ENTONCES fallo
`medicion_desglosada`: nada se pisa sin que la app lo elija. (capa: unit)
R20. CUANDO cambie `can` de una fila con `des` y no llegue descomposición que la sustituya, el sistema debe reescribir solo el
campo 4 de cada línea (factor × rendimiento × medición nueva, a `obr.decc`), partiendo por `\n~D|`; SI no se lee, ENTONCES
`descomposicion_no_legible` (D13; PR10). Vale en los tres ámbitos. (capa: unit)

## Descomposición en VENTA y CERTIFICACIÓN: `obrparpre.des` (D6, D17, D18)

R21. CON `ambito` 5 o 7 y `descomposicion`, el sistema debe sustituir el texto entero (`formatos.md` §2; `[]` → `des` NULL y
`haydes` 0; con líneas, `haydes` 1); ausente o null, `des` no cambia. (capa: unit)
R22. SI la `des` actual tiene alguna línea con campo 36 ≠ vacío y ≠ `0`, ENTONCES `descomposicion_de_compras` (D18). (capa: unit)
R23. CON `ambito` 5 o 7 y `cambios_descomposicion`, el sistema debe localizar cada línea por `linea` (posición 1..n) y exigir que
su `huella` (`formatos.md` §2) sea la del texto actual de esa línea (si no, `linea_no_coincide`; posición inexistente,
`linea_no_encontrada`), cambiar solo los campos que lleguen y añadir al final las líneas sin `linea`. La previa devuelve `linea` y
`huella` de cada línea actual (D6b: `des` no tiene identificador de línea, PR29). (capa: unit)
R24. El sistema debe escribir en los campos 11 y 17 el `cod` y el `res` de `auxpronat` de la `naturaleza` pedida (ninguna o
varias: `naturaleza_no_encontrada`) y en el campo 3 de un porcentaje (tipo 4 o 13) la base acumulada (`formatos.md` §2). (capa: unit)
R25. Los números de `des` y `med` deben ir en `Decimal`, punto decimal, sin exponente ni ceros a la derecha y `-0` como `0`; los
redondeos, mitad hacia arriba a los decimales de `obr` que dice `formatos.md`. (capa: unit)

## Descomposición en COSTE: planificación de compras, `dncpro` (D15, D16, D20-D23)

R26. CON `ambito` 3, SI cambia `can` de una partida con líneas en `dncpro` (`obr.dncide`), ENTONCES el sistema debe poner en cada
una `can` = `canren` × factor × medición nueva (PR19, 99,9 %), ninguna otra columna, y avisar `planificacion_compras_recalculada`
(`indice`, `lineas`, `adjudicadas`) (D16, fase A). (capa: unit)
R27. (Fase B) CON `ambito` 3 y `descomposicion` o `cambios_descomposicion`, el sistema debe escribir líneas de `dncpro` de esa
partida: con `ide`, edita solo los campos que lleguen (línea de otra partida: `linea_no_encontrada`); sin `ide`, la da de alta con
las columnas de `formatos.md` §3 (`producto` por código en `con.tip` 3: `producto_no_encontrado`); con `descomposicion`, las
existentes que no vengan se quitan con `canren` y `can` a 0, nunca con `DELETE` (D21); SI una línea adjudicada o en un comparativo
cambia `producto` o `naturaleza`, una adjudicada cambia `precio`, o se quita una de las dos, ENTONCES `linea_comprometida` (D22).
`des` de COSTE no se escribe nunca por esta vía. (capa: unit)

## Precio, avisos e idempotencia (D7)

R28. CUANDO una partida llegue con descomposición o cambie su descomposición, el sistema debe calcular Σ importes de sus líneas
tras el cambio (`formatos.md` §2 en 5 y 7, §3 en 3) y (D7b): en 5 y 7, escribir el `precio` de la app si llega (si difiere de la
suma, aviso `descomposicion_no_cuadra` con `indice`, `calculado`, `diferencia`) y la suma si no llega; en 3, escribir la suma, y
SI llega un `precio` distinto, ENTONCES aviso `precio_recalculado` (`indice`, `pedido`, `calculado`). (capa: unit)
R29. SI cambia `can` o `pre` de una fila con reparto en `planif`, ENTONCES aviso `importe_planificado_cambia`. (capa: unit)
R30. El sistema debe escribir solo lo que no existe o difiere; SI nada cambia, ENTONCES `sin_cambios` sin escribir (ni `log`).
Criterio: cada ejemplo de `design.md` §7 confirmado dos veces da `sin_cambios` la segunda. (capa: unit)

## Transacción

R31. CUANDO se confirme, el sistema debe escribir en **una transacción** bajo `sp_getapplock` de `SIGRID_PRESUP_<obr.ide>`,
`SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre`, `SIGRID_IDE_dncpro` (fase B) y `SIGRID_IDE_log`, en ese orden; releer con
`UPDLOCK, HOLDLOCK` cabecera, árbol, filas y líneas de `dncpro`, rehacer el plan y revertir con su código SI cambió la cabecera o
aparece un fallo de R10. (capa: unit)
R32. El sistema debe reservar `ide` con `MAX(ide)` + 1 bajo `UPDLOCK, HOLDLOCK`; insertar en bloques (≤ 1.000 filas, ≤ 2.099
parámetros; `obrparpar` por niveles, padres antes); actualizar con `UPDATE … JOIN (VALUES …)` filtrado por `obride` (más `amb`,
`fas` en `obrparpre`; `dncide` en `dncpro`); un choque de clave repite la transacción hasta `DOMAIN_WRITE_MAX_RETRIES` y,
agotados, `colision_de_clave`. (capa: unit)
R33. El sistema no debe hacer `DELETE` ni escribir `planif`, `obrfasamb`, `obramb`, otras fases, el master salvo las filas vacías de
R13, `cod`/`padide`/`pos` de un nodo existente, ni en `dncpro` `adjctride`, `adjctrlin`, `entide`, `canref`, `preref`. (capa: unit)
R34. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como F-026 (D8): `ope` 6, `tab` `con`, `tip`
42, obra, `usu`, hora de Madrid y `tex` «Acción : Presupuesto (API), ámbito a, creados c, editados e, filas n, compras l, ref
<referencia_externa>»: solo códigos y cifras. (capa: unit)
R35. CUANDO se confirme, el sistema debe releer antes del COMMIT lo creado y lo cambiado (nodos, filas con `des` y `med` como
texto, líneas de `dncpro`, `log`) y SI no coincide, ENTONCES revertir con `filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R36. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra`, `ambito`,
`fase`, `referencia_externa`, `nodos` (`indice`, `ref`, `tipo`, `codigo`, `ide`, `padre_ide`, `nodo`: `creado` | `editado` |
`existente`, `campos_nodo`, `fila`, `campos`, `precio_calculado`, `lineas`: `{ide, accion}`), `resumen` y `avisos`. (capa: unit)
R37. Los errores de dominio salen como 400 `details: {type, codigo[, nodos]}` y el de validación sin `input` ni `ctx`; nunca un eco
de la petición; la traza (obra, `usu`, ámbito, recuentos, `commit`, `estado`, códigos, duraciones, sentencias) **nunca** lleva
textos, comentarios, importes ni descomposiciones. (capa: unit)
R38. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y las llaves falsas.
(capa: unit)
R39. `azure-apps/sigrid_api.md`, `sigrid_conocimiento/presupuesto.yaml`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar ruta, llaves, contrato, clave natural y de línea, formatos de `des`, `med` y `dncpro`, la frontera con F-026 y F-029, y
lo que no hace. (capa: unit)

Criterios manuales: T0 (escritorio, antes de T6), T22 (previas) y T23 (grabación) de `tasks.md`.
