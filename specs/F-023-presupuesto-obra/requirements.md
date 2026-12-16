# F-023 · Presupuesto de una obra: estructura, medición, precio y descomposición (v1, pendiente de aprobación)

Rigor **critico**. Cifras de [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR14); decisiones abiertas en `design.md`
§11 (D1-D13). `POST /api/sigrid/presupuesto` escribe, en **un ámbito y una fase** de una obra, capítulos y partidas nuevos del árbol
común (`obrparpar`) y, por partida, su fila de `obrparpre` con medición, precio y, si llega, descomposición. Principio del
humano: **la app decide los datos de negocio; la API valida y registra** la mecánica de Sigrid (`ide`, `pos`, filas, formato,
transacción, `log`). Frontera con F-026: F-023 **nunca** escribe `planif` ni `obrfasamb`; F-026 nunca crea nodos ni filas ni toca
`can`, `pre` o `des`. Los requisitos marcados «(D*n*)» dependen de la recomendación de esa decisión.

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/presupuesto`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1 y F-026 R1). (capa: unit)
R2. SI falta o no vale: `ambito` (entero de los admitidos por D1: 3, 7, 8 u 11); `fase` (entero ≥ 0, y 0 con 3 o 7);
`referencia_externa` (1-40, sin `|` ni saltos); `nodos` (1 o más); en cada nodo, exactamente uno de `ide` (> 0) y `codigo`
(1-24); con `codigo`, `tipo` (`capitulo` | `partida`) y `resumen` (1-128), y como mucho uno de `padre_ide`, `padre_codigo` y
`padre_ref`; `ref` (1-24) repetida; `unidad` (≤ 8) o `texto` (≤ 32.000) con `ide`; en un capítulo, `unidad`, `medicion`, `precio`
o `descomposicion`; en una partida, falta `medicion` o `precio` (≤ 6 decimales; |medición| ≤ 10^9, |precio| ≤ 10^12); una línea de
`descomposicion` sin `codigo` (1-24), `resumen` (≤ 128), `precio` o `rendimiento` (≤ 6 decimales), con `unidad` > 8, con `tipo`
fuera de {3, 4, 8, 9, 10, 11, 13} o más de 500 líneas; o un texto con `|`, `~`, CR o LF donde va a `des`, ENTONCES 400 sin
`codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones, avisos y respuesta, sin
escribir; los nodos nuevos salen con `ide` null. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PRESUPUESTO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_presupuesto_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI `nodos` supera `SIGRID_PRESUPUESTO_MAX_NODOS` (defecto 5.000; la 0728 tiene 2.228 nodos, PR14), ENTONCES
`demasiados_nodos`, aun en previa. (capa: unit)

## Obra, ámbito y fase (D1, D10)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`.
(capa: unit)
R9. El sistema debe leer la fila de `obrfasamb` (obra, `ambito`, `fase`) y rechazar: ninguna → `fase_sin_cabecera` (D10); `act` ≠ 1
→ `fase_no_activa`; `est` ≠ 0 → `fase_cerrada` en 3 y 7 y `version_cerrada` en 8 y 11 (PR4: hoy todas las versiones del master
nacen cerradas). (capa: unit)

## Resolución de nodos (D2, D3)

R10. El sistema debe leer el árbol de la obra (`obrparpar`: `ide`, `padide`, `tip`, `cod`, `res`, `unimed`, `pos`, `tipcos`,
`ctride`, `caaide`) y resolver cada nodo: con `ide`, un nodo de la obra que sea partida; con `codigo`, su padre (`padre_ide`: un
capítulo de la obra; `padre_codigo`: el único capítulo de la obra con ese código; `padre_ref`: otro nodo de la petición que sea
capítulo; sin padre: la raíz, `padide` 0) y, bajo ese padre, el nodo con ese código, si existe. (capa: unit)
R11. SI un nodo con `codigo` ya existe bajo su padre con el mismo `tipo`, ENTONCES el sistema debe reutilizarlo sin crear otro ni
cambiar el árbol (D2: la clave es obra, padre y código; 0 repetidos en las obras recientes, PR8); SI su `resumen` o su `unidad`
difieren, ENTONCES aviso `nodo_existente_distinto` (`indice`, `ide`, `campos`) sin escribirlos (D3). (capa: unit)
R12. El sistema debe validar todos los nodos y acumular **todos** los fallos en `nodos_no_validos` (`details.nodos`: `{indice, ref,
codigo_fallo[, candidatos]}`): `nodo_no_encontrado` y `no_es_partida` (por `ide`); `padre_no_encontrado`, `padre_ambiguo`
(`candidatos` = sus `ide`, ≤ 20), `padre_no_es_capitulo`, `ref_desconocida` y `ref_circular`; `codigo_ambiguo` (dos o más nodos
con ese padre y código, PR8); `tipo_distinto` (existe con el otro `tipo`); `nodo_repetido` (la misma partida, por `ide` o por padre
y código, dos veces); `medicion_desglosada` (R16), `descomposicion_no_legible` (R17b) y `descomposicion_de_compras` (R18).
(capa: unit)

## Estructura nueva (D9, D12)

R13. CUANDO un nodo con `codigo` no exista, el sistema debe crear su fila de `obrparpar`: `obride`, `padide` (0 en la raíz),
`tip` (0 capítulo, 1 partida), `cod`, `res`, `tex` (el `texto` o NULL), `unimed` (la `unidad` o `''`), `haydes` (1 si la partida
llega con descomposición no vacía, si no 0), `tipcos`, `ctride` y `caaide` **copiados del padre** (0 en la raíz; PR7: 100 %,
96,8 % y 90,4 %), y **todas las demás columnas a 0 o `''`**, nunca NULL (PR1, PR7). (capa: unit)
R14. El sistema debe dar a cada nodo nuevo `pos` = la mayor `pos` de sus hermanos + 128, o 128 si no tiene, en el orden de
`nodos` (PR8: añadir al final; nunca inserta entre dos). (capa: unit)

## Filas de presupuesto (D4, D5, D6, D13)

R15. Por cada partida, el sistema debe escribir **solo** la fila (obra, partida, `ambito`, `fase`) (D4): si no existe, la crea con
`can` = `medicion`, `pre` = `precio`, `des` y `haydes` según R17 y el resto como el escritorio (PR9: `med`, `tex`, `planif` NULL;
`haymed`, `totinc`, `totinc2`, `coepas`, `varest`, `tipdes`, `marseg`, `canedi`, `impcoe`, `impOcoe` a 0); si existe, actualiza
solo lo que difiera de `can`, `pre`, `des` y `haydes`. Los capítulos no reciben fila. (capa: unit)
R16. SI la fila existe con `haymed` = 1 y la `medicion` pedida difiere de su `can`, ENTONCES fallo `medicion_desglosada`: no se
pisa una medición desglosada (D5; 41.201 filas de COSTE fase 0, PR11). (capa: unit)
R17. CON `descomposicion` (D6): ausente o null, `des` y `haydes` no cambian (en una fila nueva, NULL y 0); `[]`, `des` NULL y
`haydes` 0; con líneas, el texto entero sustituye al anterior y `haydes` = 1. Cada línea es `~D|` + 36 campos separados por `|`
(37, PR10) con 1 código, 2 resumen, 3 precio, 4 cantidad total (= rendimiento × `medicion`, como número), 5 unidad, 14
rendimiento, 16 tipo (vacío si no llega), 36 `0` y los demás vacíos; líneas unidas por `\n`, terminadas en `|` y con `\n` final.
Los números con el formato de R19. (capa: unit)
R17b. SI cambia `can` de una fila con `des` y la petición no trae `descomposicion`, ENTONCES el sistema debe reescribir solo el
campo 4 de cada línea (= factor × rendimiento × medición nueva; factor 1 si el campo 14 es un número, `a` si es `a x b`), partiendo
por `\n~D|` y sin tocar nada más del texto, como hace Sigrid (PR10) (D13); SI alguna línea no se puede leer así, ENTONCES fallo
`descomposicion_no_legible`. (capa: unit)
R18. SI la `des` actual de la fila tiene alguna línea con el campo 36 distinto de vacío y de `0` (enlace con la planificación de
compras, `dncpro.ide`) y la petición cambia la descomposición, ENTONCES fallo `descomposicion_de_compras`. (capa: unit)
R19. Los números de `des` deben escribirse en `Decimal`, punto decimal, sin exponente ni ceros a la derecha, `-0` como `0`, y la
cantidad total (campo 4) redondeada a `obr.decc` decimales (3 si falta) mitad hacia arriba, como Sigrid (PR10). (capa: unit)

## Avisos (no rechazan)

R20. CON descomposición con líneas, SI |`precio` − Σ precio × rendimiento| > 0,01, ENTONCES aviso `descomposicion_no_cuadra`
(`indice`, `esperado`, `diferencia`) y se escribe lo mandado (D7; Sigrid no lo exige, PR10). (capa: unit)
R21. SI cambia `can` o `pre` de una fila con reparto en `planif`, ENTONCES aviso `importe_planificado_cambia` (`indice`, `ide`):
el % de F-026 se conserva y el importe planificado cambia. (capa: unit)
R22. CON `ambito` 11, SI se escribe alguna fila, ENTONCES aviso `coeficientes_sin_recalcular`: `impcoe`/`impOcoe` no se tocan
(PR4). (capa: unit)

## Idempotencia y transacción

R23. El sistema debe escribir solo los nodos que no existen y las filas que no existen o difieren. SI nada cambia, ENTONCES
`sin_cambios` sin escribir nada (ni `log`): reenviar la misma petición (la misma `referencia_externa` u otra) no duplica capítulos
ni partidas. Criterio: cada ejemplo de `design.md` §7 confirmado dos veces da `sin_cambios` la segunda. (capa: unit)
R24. CUANDO se confirme, el sistema debe escribir **en una transacción**, bajo `sp_getapplock` de `SIGRID_PRESUP_<obr.ide>`,
`SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre` y `SIGRID_IDE_log`, en ese orden; dentro, releer con `UPDLOCK, HOLDLOCK` la fila de
`obrfasamb`, el árbol de la obra y las filas del ámbito y fase de las partidas resueltas, rehacer el plan con lo releído y, SI
cambió la cabecera (`act`, `est`) o algún fallo de R12 aparece ahora, ENTONCES revertir con ese código; SI el plan releído difiere
del de la previa solo en nodos o filas que ya existen, se escribe el releído (lo que otro creó no se duplica). (capa: unit)
R25. El sistema debe reservar los `ide` de `obrparpar`, `obrparpre` y `log` con `MAX(ide)` + 1 bajo `UPDLOCK, HOLDLOCK` y repartirlos
en memoria; insertar en bloques de varias filas (≤ 1.000 filas y ≤ 2.099 parámetros por sentencia), primero `obrparpar` (padres
antes que hijos), luego `obrparpre`; y actualizar con `UPDATE … FROM … JOIN (VALUES …)` filtrado por `obride`, `amb` y `fas`. Un
choque de clave repite la transacción entera hasta `DOMAIN_WRITE_MAX_RETRIES`; agotados, `colision_de_clave` con el ERP intacto.
(capa: unit)
R26. El sistema debe escribir solo esas filas y columnas: nunca `DELETE`, nunca `planif`, `med`, `haymed`, `impcoe`, `obrfasamb`,
`obramb`, otros ámbitos o fases, ni columnas de un nodo existente. (capa: unit)
R27. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como las de F-026 (D8): `ope` 6, `tab` `con`,
`tip` 42, `cod` y `res` de la obra, `est` 1, `emp`, `ori` 0, `usu`, `fec`/`hor` de Madrid, `ide` = `MAX` + 1 y `tex` «Acción :
Presupuesto (API), ámbito a fase f, capítulos c, partidas p, filas n, ref <referencia_externa>»: solo códigos y cifras. (capa: unit)
R28. CUANDO se confirme, el sistema debe releer antes del COMMIT cada nodo creado (columnas de R13 y R14), cada fila escrita
(`can`, `pre`, `haydes`, `CAST(des AS varchar(max))`) y el `log`, sin fiarse de `rowcount`; SI no coincide, ENTONCES revertir y
`filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R29. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`),
`ambito`, `fase`, `referencia_externa`, `nodos` (`indice`, `ref`, `tipo`, `codigo`, `ide`, `padre_ide`, `nodo`: `creado` |
`existente`; `fila`: `creada` | `actualizada` | `sin_cambios` | null; `campos`: los de la fila que cambian), `resumen` (capítulos y
partidas creados, filas creadas y actualizadas) y `avisos`. (capa: unit)
R30. Los errores de dominio salen como 400 `details: {type, codigo[, nodos]}` y el de validación sin `input` ni `ctx`; nunca un eco
de la petición (solo índices, `ref`, `ide` de Sigrid y cifras). (capa: unit)
R31. El sistema debe registrar una traza por petición (obra, `usu`, ámbito, fase, nº de nodos, creados, filas, `commit`, `estado`,
códigos, duraciones, sentencias) y **nunca** resúmenes, textos, importes ni descomposiciones. (capa: unit)
R32. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. (capa: unit)
R33. `azure-apps/sigrid_api.md`, `sigrid_conocimiento/presupuesto.yaml`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar la ruta, la llave, el contrato, la clave natural, el formato de `des`, la frontera con F-026 y lo que no hace. (capa: unit)

Criterios manuales: T0 (escritorio, antes de T6), T20 (previas) y T21 (grabación) de `tasks.md`. Preguntas abiertas: D1-D13.
