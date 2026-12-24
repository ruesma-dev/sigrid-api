# F-023 · Presupuesto de una obra: estructura, edición, medición, precio y descomposición (v5, aprobada por el humano el 2026-12-16)

Rigor **critico**. Cifras: [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR29) y la revisión independiente
(`progress/revision_fable_F-023.md`, «Fh*n*» = su hallazgo *n*); formatos: [`formatos.md`](formatos.md); decisiones: `design.md`
§11 (lo decidido por el humano, en su cabecera). **La planificación de compras de COSTE es F-031 (D20 c)**: de `dncpro`, F-023 solo
recalcula `can` (D16); lo que salió, en [`para_F-031.md`](para_F-031.md). `POST /api/sigrid/presupuesto`: **la app decide los datos
de negocio; la API valida y registra** la mecánica de Sigrid. Nunca escribe `planif` ni `obrfasamb` (F-026). Manuales: T0, T22 y T23 de `tasks.md`.

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/presupuesto`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1 y F-026 R1). (capa: unit)
R2. SI no vale alguno de: `ambito` ∈ {3, 5, 7}; `fase` = 0; `referencia_externa` (1-40, sin `|` ni saltos); `nodos` (≥ 1); nodo con
exactamente uno de `ide` (> 0) y `codigo` (1-24, sin blancos al principio ni al final, Fh13), con `codigo` también `tipo`
(`capitulo` | `partida`), `resumen` y como mucho un padre (`padre_ide`, `padre_codigo`, `padre_ref`); `ref` (1-24) única; `resumen`
1-128, `unidad` ≤ 8, `texto` ≤ 32.000; capítulo sin nada de fila; a lo sumo uno de `medicion` y `medicion_desglose`;
`desglose_existente` ∈ {`borrar`, `dejar`}, y `dejar` sin `medicion` ni `medicion_desglose`; renglón de desglose (≤ 500) con
`comentario` ≤ 64 sin `|` ni saltos y `uds`, `largo`, `ancho`, `alto`; a lo sumo uno de `descomposicion` y
`cambios_descomposicion` (≤ 500 líneas); campos de línea de `design.md` §6 con sus longitudes, `rendimiento` obligatorio en una
línea nueva, `factor` > 0, `tipo` ∈ {3, 4, 8, 9, 10, 11, 13} y textos de `des` sin `|` ni `~` (saltos solo en `texto`); **todo
texto** codificable en cp1252 (Fh14); |medición| ≤ 10^9, |precio| ≤ 10^12, ≤ 6 decimales, ENTONCES 400 sin `codigo`. (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones, avisos y respuesta, sin
escribir; lo nuevo, con `ide` null. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PRESUPUESTO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_presupuesto_deshabilitada`, tras validar y antes del caso de uso; ninguna otra llave la abre. CON `commit: true`, el
sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la base en `ALLOWED_WRITE_DATABASES`
(vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R5. SI llega `descomposicion` o `cambios_descomposicion` con `ambito` 3, ENTONCES `descomposicion_de_coste_no_disponible`, aun en
previa: en COSTE la descomposición es la planificación de compras (F-031, D20 c). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI `nodos` supera `SIGRID_PRESUPUESTO_MAX_NODOS` (defecto 10.000, D11), ENTONCES `demasiados_nodos`, aun en previa. CON
`commit: true`, SI las filas a escribir (nodos + filas de `obrparpre` + líneas de `dncpro` actualizadas) superan
`SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` (defecto 2.000 hasta medir en T23, D24, Fh5), ENTONCES `demasiadas_filas`; la previa las
devuelve en `resumen.filas_a_escribir`. (capa: unit)

## Obra, cabecera y nodos (D2, D10)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja (ninguna o varias: `obra_no_encontrada`) y leer
`obrfasamb` (obra, `ambito`, 0): ninguna → `fase_sin_cabecera`; `act` ≠ 1 → `fase_no_activa`; `est` ≠ 0 → `fase_cerrada`. (capa: unit)
R9. El sistema debe leer el árbol (`obrparpar`, con `formul`) y resolver cada nodo: con `ide`, un nodo de la obra; con `codigo`,
su padre (`padre_ide`: capítulo de la obra; `padre_codigo`: el único capítulo con ese código; `padre_ref`: un capítulo de la
petición; sin padre: la raíz) y el nodo con ese código bajo ese padre, que se usa si existe con el mismo `tipo` (D2). Los códigos
se comparan como la base: sin distinguir mayúsculas ni blancos finales (Fh14). (capa: unit)
R10. El sistema debe acumular **todos** los fallos de nodo en `nodos_no_validos` (`details.nodos`: `{indice, ref, codigo_fallo[,
linea][, candidatos]}`): `nodo_no_encontrado`, `no_es_partida`, `padre_no_encontrado`, `padre_ambiguo` (`candidatos` ≤ 20),
`padre_no_es_capitulo`, `ref_desconocida`, `ref_circular`, `codigo_ambiguo`, `tipo_distinto`, `nodo_repetido`, `partida_sin_fila`
(sin fila y sin medición), `medicion_desglosada` (R19), `descomposicion_no_legible` (R20), `partida_con_formula` (R21),
`descomposicion_de_compras` (R23), `linea_no_encontrada` y `linea_no_coincide` (R24), `naturaleza_no_encontrada` (R25). (capa: unit)

## Edición de nodos y estructura nueva (D3, D4b, D9, D14)

R11. CUANDO un nodo existente traiga `resumen`, `unidad` o `texto` distintos, el sistema debe actualizar solo `res`, `unimed`,
`tex` de `obrparpar` (`texto` con CRLF; `""` → NULL) y avisar `nodo_comun_modificado` (`indice`, `ide`, `campos`, `ambitos` con
alguna fila del nodo, master incluido): el árbol es común (D14). Al comparar, `''` = NULL y CRLF = LF (Fh14). Nunca cambia `cod`,
padre ni `pos`. (capa: unit)
R12. CUANDO un nodo no exista, el sistema debe crear su fila de `obrparpar` con `obride`, `padide` (0 en la raíz), `tip`, `cod`,
`res`, `tex`, `unimed` (o `''`), `haydes`, `tipcos`, `ctride` y `caaide` **del padre** (0 en la raíz; PR7), las demás a 0 o `''`
(nunca NULL), y `pos` = mayor `pos` de los hermanos + 128, o 128, en el orden de `nodos` (PR8); un nodo creado en la raíz da aviso
`nodo_en_raiz` (`indice`, `codigo`): la categoría CD/CI/CP del datamart sale del código de la raíz (Fh13). (capa: unit)
R13. CUANDO se cree una partida, el sistema debe crear además sus filas vacías (`formatos.md` §4) en cada ámbito de {3, 5, 7}
distinto del pedido, solo en fase 0 y solo si su `obrfasamb` existe con `act` 1 y `est` 0; las cabeceras ausentes, inactivas o
cerradas se omiten con aviso `filas_vacias_omitidas` (`ambitos`). Nunca en el master (8, 9, 11) ni en fases > 0 (D4b: fotos
cerradas). (capa: unit)

## Fila de la partida en el ámbito pedido (D5, D13)

R14. Por cada partida con algo de fila, el sistema debe escribir solo la fila (obra, partida, `ambito`, 0): nueva con las columnas
de `formatos.md` §4, o existente actualizando solo lo que difiera de `can`, `pre`, `des`, `haydes`, `med`, `haymed`. (capa: unit)
R15. CON `medicion` y fila sin desglose (`haymed` 0 o nueva), `can` = `medicion`. (capa: unit)
R16. CON `medicion_desglose`, el sistema debe escribir `med` en la forma canónica de `formatos.md` §1, `haymed` 1 y `can` = la suma
de §1, sustituyendo el desglose que hubiera (D5 i); SI el sustituido tenía renglones `P;` o `T;` con comentario o no finales,
ENTONCES aviso `desglose_con_titulos_sustituido` (Fh20). (capa: unit)
R17. CON `medicion` y `desglose_existente` `borrar` sobre `haymed` 1, `med` NULL, `haymed` 0 y `can` = `medicion` (D5 ii). (capa: unit)
R18. CON `desglose_existente` `dejar`, el sistema no debe tocar `can`, `med` ni `haymed` de la fila (D5 iii). (capa: unit)
R19. SI la fila tiene `haymed` 1, llega `medicion` distinta de `can` y no llega `desglose_existente`, ENTONCES fallo
`medicion_desglosada`: nada se pisa sin que la app lo elija. (capa: unit)
R20. CUANDO cambie `can` de una fila con `des` y no llegue descomposición que la sustituya, el sistema debe reescribir solo el
campo 4 de las líneas con rendimiento y campo 4 (`formatos.md` §2); las demás se dejan como están (Fh8); SI algún registro no es
legible según §2, ENTONCES `descomposicion_no_legible` (D13). Vale en los tres ámbitos. (capa: unit)
R21. SI llega `precio` para una partida con `obrparpar.formul` ≠ `''`, ENTONCES `partida_con_formula`; medición sí (Fh9). (capa: unit)

## Descomposición en VENTA y CERTIFICACIÓN: `obrparpre.des` (D6b, D17, D18)

R22. CON `ambito` 5 o 7 y `descomposicion`, el sistema debe sustituir el texto entero (`formatos.md` §2; `[]` → `des` NULL y
`haydes` 0; con líneas, `haydes` 1); ausente o null, `des` no cambia. Quitar líneas solo se hace así. (capa: unit)
R23. SI la `des` actual tiene alguna línea con campo 36 ≠ vacío y ≠ `0`, ENTONCES `descomposicion_de_compras`; el sistema escribe
siempre `0` en el campo 36 (D18, Fh17). (capa: unit)
R24. CON `ambito` 5 o 7 y `cambios_descomposicion`, el sistema debe localizar cada línea con `linea` por su posición (1..n; si no,
`linea_no_encontrada`) y cambiar solo los campos que lleguen: SI ya tiene esos valores, no se escribe ni se mira la huella; SI hay
que escribir y su `huella` (§2) no es la del texto actual, ENTONCES `linea_no_coincide`. Las líneas sin `linea` se añaden al final,
salvo que las últimas k líneas actuales sean ya, texto a texto, las k pedidas: entonces no se añaden y hay aviso
`lineas_ya_presentes` (`indice`, `k`), y el reintento da `sin_cambios` (D6b, Fh1). La previa devuelve `linea` y `huella` de cada
línea actual. (capa: unit)
R25. El sistema debe escribir en los campos 11 y 17 el `cod` y el `res` de `auxpronat` de la `naturaleza` pedida (ninguna o
varias: `naturaleza_no_encontrada`) y en el campo 3 de un porcentaje (tipo 4 o 13) la base acumulada, recalculada tras cualquier
cambio de las líneas anteriores (`formatos.md` §2). (capa: unit)
R26. Los números de `des` y `med` deben ir en `Decimal`, punto decimal, sin exponente ni ceros a la derecha y `-0` como `0`; los
redondeos, mitad hacia arriba a los decimales de `obr` que dice `formatos.md`. (capa: unit)

## COSTE: medición y planificación de compras (D16)

R27. CON `ambito` 3, SI cambia `can` de una partida con líneas en `dncpro` (de `obr.dncide` ≠ 0), ENTONCES el sistema debe poner en
cada una `can` = ROUND(`canren` × factor × medición nueva, `obr.decc`) (Fh7; `formatos.md` §3) y nada más (`factip` desconocido: no
se toca); aviso `planificacion_compras_recalculada` (`indice`, `lineas`, `adjudicadas`, `sin_tocar`). (capa: unit)

## Precio, avisos e idempotencia (D7b)

R28. El precio por ámbito (D7b, Fh2, Fh11): en 5 y 7, CON `precio`, se escribe el de la app y, SI difiere de la suma calculable de
las líneas tras el cambio (`formatos.md` §2), aviso `descomposicion_no_cuadra` (`indice`, `pedido`, `calculado`); sin `precio`,
una fila nueva con descomposición lleva la suma y en una existente `pre` no se toca (mismo aviso si cambió `des` y no cuadra). En 3,
SI la partida tiene líneas en `dncpro` y llega `precio`, ENTONCES se escribe el calculado (§3) y, si difiere, aviso
`precio_recalculado` (`indice`, `pedido`, `calculado`); sin líneas, el `precio` de la app. (capa: unit)
R29. SI cambia el total de VENTA (`ambito` 7) y la obra tiene partidas con `formul`, ENTONCES `proporcionales_por_recalcular`. (capa: unit)
R30. SI cambia `can` o `pre` de una fila con reparto en `planif`, ENTONCES aviso `importe_planificado_cambia`. (capa: unit)
R31. El sistema debe escribir solo lo que no existe o difiere; SI nada cambia, ENTONCES `sin_cambios` sin escribir (ni `log`).
Criterio: cada ejemplo de `design.md` §7 confirmado dos veces da `sin_cambios` la segunda, alta de línea incluida (Fh1). (capa: unit)

## Transacción (Fh5)

R32. CUANDO se confirme, el sistema debe escribir en **una transacción** con applocks en este orden: `SIGRID_PRESUP_<obr.ide>` y
`SIGRID_PLANIF_<obr.ide>` al empezar (Fh19); `SIGRID_IDE_obrparpar` y `SIGRID_IDE_obrparpre` justo antes del `MAX(ide)` de su
primer `INSERT`; `SIGRID_IDE_log` al final, antes del `log` (uno no obtenido: `bloqueo_no_disponible`); releer con `UPDLOCK,
HOLDLOCK` cabecera, árbol, filas y líneas de `dncpro`, rehacer el plan y revertir con su código SI cambió la cabecera o aparece un
fallo de R10. (capa: unit)
R33. El sistema debe reservar `ide` con `MAX(ide)` + 1 bajo `UPDLOCK, HOLDLOCK`; insertar en bloques (≤ 200 filas, ≤ 2.099
parámetros; `obrparpar` por niveles, padres antes); actualizar con `UPDATE … JOIN (VALUES …)` filtrado por `obride` (más `amb`,
`fas` en `obrparpre`; `dncide` en `dncpro`); un choque de clave repite la transacción hasta `DOMAIN_WRITE_MAX_RETRIES` y,
agotados, `colision_de_clave`. (capa: unit)
R34. SI la petición supera `SIGRID_PRESUPUESTO_SEGUNDOS` (defecto 120 < 230 s del balanceador) antes del COMMIT, ENTONCES el
sistema debe revertir con `tiempo_agotado` (D24). (capa: unit)
R35. El sistema no debe hacer `DELETE` ni `INSERT` en `dncpro`, ni escribir `planif`, `obrfasamb`, `obramb`, fases > 0, el master,
`cod`/`padide`/`pos` de un nodo existente ni otra columna de `dncpro` que `can`. (capa: unit)
R36. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como F-026 (D8; `design.md` §8): `ope` 6, `tab`
`con`, `tip` 42, `usu`, hora de Madrid y `tex` solo con códigos y cifras. (capa: unit)
R37. CUANDO se confirme, el sistema debe releer antes del COMMIT lo creado y lo cambiado (nodos, filas con `des` y `med` como
texto, `dncpro.can`, `log`) y SI no coincide, ENTONCES revertir con `filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R38. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra`, `ambito`,
`fase`, `referencia_externa`, `nodos` (`indice`, `ref`, `tipo`, `codigo`, `ide`, `padre_ide`, `nodo`: `creado` | `editado` |
`existente`, `campos_nodo`, `heredado`: `tipcos`, `ctride`, `caaide`, `fila`, `filas_vacias`: ámbitos, `campos`,
`precio_calculado`, `lineas`), `resumen` (con `filas_a_escribir` y `duracion_transaccion_ms`) y `avisos` (Fh23). (capa: unit)
R39. Los errores de dominio salen como 400 `details: {type, codigo[, nodos]}` y el de validación sin `input` ni `ctx`; nunca un eco
de la petición; la traza (obra, `usu`, ámbito, recuentos, `commit`, `estado`, códigos, duraciones, sentencias) **nunca** lleva
textos, comentarios, importes ni descomposiciones. (capa: unit)
R40. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y las llaves falsas. (capa: unit)
R41. `azure-apps/sigrid_api.md`, `sigrid_conocimiento/presupuesto.yaml`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar ruta, llaves, topes, contrato, claves, formatos, `dncpro.can`, la frontera con F-026, F-029 y F-031. (capa: unit)
