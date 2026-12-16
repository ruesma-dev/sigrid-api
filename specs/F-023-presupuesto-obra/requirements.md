# F-023 · Presupuesto de una obra: estructura, edición, medición, precio y descomposición (v2, pendiente de aprobación)

Rigor **critico**. Cifras de [`explore_F-023.md`](../../progress/explore_F-023.md) (PR1-PR22); decisiones abiertas en `design.md`
§11. **Decidido por el humano (2026-12-16):** COSTE (3), VENTA (7) y CERTIFICACIÓN (5), **solo fase 0**; el master queda fuera; en
esos ámbitos, «todo»: añadir capítulos y partidas, editar los existentes, medición, precio y descomposición completa.
`POST /api/sigrid/presupuesto` escribe en **un ámbito** (fase 0) de una obra. Principio: **la app decide los datos de negocio; la
API valida y registra** la mecánica de Sigrid (`ide`, `pos`, filas, formato, cantidades derivadas, transacción, `log`). Frontera
con F-026: F-023 **nunca** escribe `planif` ni `obrfasamb`; F-026 nunca crea nodos ni filas ni toca `can`, `pre` o `des`. La
planificación de compras (`dncpro`) queda para otra feature (D15) salvo su `can` derivada (D16). «(D*n*)» = depende de esa decisión.

## Entrada, llaves y topes

R1. CUANDO llegue `POST /api/sigrid/presupuesto`, el sistema debe validar el cuerpo con `extra="forbid"` y números estrictos; un
cuerpo no válido da 400 «Solicitud invalida.» sin eco de valores ni `codigo` (como F-020 R1 y F-026 R1). (capa: unit)
R2. SI falta o no vale: `ambito` (3, 5 o 7); `fase` (solo 0); `referencia_externa` (1-40, sin `|` ni saltos); `nodos` (1 o más);
en cada nodo, exactamente uno de `ide` (> 0) y `codigo` (1-24); con `codigo`, `tipo` (`capitulo` | `partida`), `resumen` (1-128)
y como mucho uno de `padre_ide`, `padre_codigo` y `padre_ref`; `ref` (1-24) repetida; `resumen` (1-128), `unidad` (≤ 8) o `texto`
(≤ 32.000) mal formados; en un capítulo, `unidad`, `medicion`, `precio` o `descomposicion`; en una partida nueva, falta `medicion`
o `precio` (≤ 6 decimales; |medición| ≤ 10^9, |precio| ≤ 10^12); una línea de `descomposicion` (≤ 500) con `codigo` fuera de 1-24,
`resumen` > 128, `unidad` > 8, `codigo_alternativo` > 24, `naturaleza` > 24, `texto` > 32.000, sin `precio` o `rendimiento` (≤ 6
decimales), `factor` ≤ 0, o `tipo` fuera de {3, 4, 8, 9, 10, 11, 13}; o un texto que va a `des` con `|` o `~` (y, salvo `texto`,
con CR o LF), ENTONCES 400 sin `codigo` (R1). (capa: unit)
R3. El sistema debe tratar toda petición sin `commit: true` como previa: mismas lecturas, validaciones, avisos y respuesta, sin
escribir; los nodos nuevos salen con `ide` null. (capa: unit)
R4. SI llega `commit: true` y `SIGRID_PRESUPUESTO_WRITE_ENABLED` no es verdadera, ENTONCES 400
`escritura_presupuesto_deshabilitada`, tras validar el cuerpo y antes del caso de uso. Ninguna otra llave la abre. (capa: unit)
R5. SI llega `commit: true`, ENTONCES el sistema debe exigir además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la
base en `ALLOWED_WRITE_DATABASES` (lista vacía no abre: `base_de_datos_no_permitida`). (capa: unit)
R6. SI `usu` no es un `dbo.usu.cod` existente, ENTONCES `usuario_no_valido`. (capa: unit)
R7. SI `nodos` supera `SIGRID_PRESUPUESTO_MAX_NODOS` (defecto 5.000; la 0728 tiene 2.228 nodos, PR14), ENTONCES
`demasiados_nodos`, aun en previa. (capa: unit)

## Obra y cabecera (D10)

R8. El sistema debe resolver `cod_obra` como `con.tip 42` de `empresa` sin baja; ninguna o más de una da `obra_no_encontrada`.
(capa: unit)
R9. El sistema debe leer la fila de `obrfasamb` (obra, `ambito`, fase 0) y rechazar: ninguna → `fase_sin_cabecera` (D10); `act` ≠
1 → `fase_no_activa`; `est` ≠ 0 → `fase_cerrada`. (capa: unit)

## Resolución de nodos (D2)

R10. El sistema debe leer el árbol de la obra (`obrparpar`: `ide`, `padide`, `tip`, `cod`, `res`, `unimed`, `tex`, `pos`, `tipcos`,
`ctride`, `caaide`) y resolver cada nodo: con `ide`, un nodo de la obra (capítulo o partida); con `codigo`, su padre (`padre_ide`:
un capítulo de la obra; `padre_codigo`: el único capítulo de la obra con ese código; `padre_ref`: otro nodo de la petición que sea
capítulo; sin padre: la raíz, `padide` 0) y, bajo ese padre, el nodo con ese código, si existe. (capa: unit)
R11. SI un nodo con `codigo` ya existe bajo su padre con el mismo `tipo`, ENTONCES el sistema debe usarlo sin crear otro (D2: clave
obra, padre y código; 0 repetidos en las obras recientes, PR8). (capa: unit)
R12. El sistema debe validar todos los nodos y acumular **todos** los fallos en `nodos_no_validos` (`details.nodos`: `{indice, ref,
codigo_fallo[, linea][, candidatos]}`): `nodo_no_encontrado` y `no_es_partida` (`ide` de un capítulo con `medicion`, `precio` o
`descomposicion`); `padre_no_encontrado`, `padre_ambiguo` (`candidatos` = sus `ide`, ≤ 20), `padre_no_es_capitulo`,
`ref_desconocida` y `ref_circular`; `codigo_ambiguo` (PR8); `tipo_distinto`; `nodo_repetido` (el mismo nodo dos veces);
`partida_sin_fila` (partida existente sin fila en el ámbito a la que llega algo de la fila sin `medicion` y `precio`); `medicion_desglosada` (R18),
`descomposicion_no_legible` (R21), `descomposicion_de_compras` (R22) y `naturaleza_no_encontrada` (R20, con `linea`). (capa: unit)

## Edición de nodos existentes (D3, D14)

R13. CUANDO un nodo existente (por `ide` o por R11) traiga `resumen`, `unidad` o `texto` distintos de los de Sigrid, el sistema debe
actualizar solo esas columnas de `obrparpar` (`res`, `unimed`, `tex`; `texto` null deja `tex` igual, `""` lo vacía a NULL) y
nada más del nodo: ni `cod`, ni padre, ni `pos`, ni herencias (D3). (capa: unit)
R14. CUANDO se edite un nodo existente, el sistema debe avisar `nodo_comun_modificado` (`indice`, `ide`, `campos`, `ambitos`: los
ámbitos con alguna fila de ese nodo, incluidos 8 y 11): el árbol es común y el cambio se ve en todos, también en las versiones
del master (D14). (capa: unit)

## Estructura nueva (D9, D12)

R15. CUANDO un nodo con `codigo` no exista, el sistema debe crear su fila de `obrparpar`: `obride`, `padide` (0 en la raíz),
`tip` (0 capítulo, 1 partida), `cod`, `res`, `tex` (el `texto` o NULL), `unimed` (la `unidad` o `''`), `haydes` (1 si la partida
llega con descomposición no vacía, si no 0), `tipcos`, `ctride` y `caaide` **copiados del padre** (0 en la raíz; PR7: 100 %,
96,8 % y 90,4 %), y **todas las demás columnas a 0 o `''`**, nunca NULL (PR1, PR7). (capa: unit)
R16. El sistema debe dar a cada nodo nuevo `pos` = la mayor `pos` de sus hermanos + 128, o 128 si no tiene, en el orden de
`nodos` (PR8: añadir al final; nunca inserta entre dos). (capa: unit)

## Filas de presupuesto (D4, D5, D6, D13)

R17. Por cada partida con `medicion`, `precio` o `descomposicion`, el sistema debe escribir **solo** la fila (obra, partida,
`ambito`, 0) (D4): si no existe, la crea con `can`, `pre`, `des` y `haydes` según R19 y el resto como el escritorio (PR9: `med`,
`tex`, `planif` NULL; `haymed`, `totinc`, `totinc2`, `coepas`, `varest`, `tipdes`, `marseg`, `canedi`, `impcoe`, `impOcoe` a 0); si
existe, actualiza solo lo que difiera de `can`, `pre`, `des` y `haydes` (lo que no llega, no cambia). Capítulos sin fila. (capa: unit)
R18. SI la fila existe con `haymed` = 1 y la `medicion` pedida difiere de su `can`, ENTONCES fallo `medicion_desglosada`: no se
pisa una medición desglosada (D5; 41.201 filas de COSTE fase 0, PR11). (capa: unit)
R19. CON `descomposicion` (D6): ausente o null, `des` y `haydes` no cambian (en una fila nueva, NULL y 0); `[]`, `des` NULL y
`haydes` 0; con líneas, el texto entero sustituye al anterior y `haydes` = 1. Cada línea es `~D|` + 36 campos con `|` detrás
(37 al partir, PR10, PR17): 1 `codigo`, 2 `resumen`, 3 `precio`, 4 cantidad total (= factor × rendimiento × medición), 5 `unidad`,
7 `codigo_alternativo` («código 2», D17), 9 `texto`, 11 y 17 código y nombre de la naturaleza (R20), 14 `rendimiento` o
`<factor>x<rendimiento>` si llega `factor` (F-120 del datamart), 16 `tipo`, 36 `0`, y los demás vacíos; líneas unidas por `\n` y
`\n` final. Los números con el formato de R23. (capa: unit)
R20. CON `naturaleza` en una línea, el sistema debe buscar `auxpronat` por `cod` y escribir su `cod` (11) y su `res` (17); SI no
existe o hay más de una, ENTONCES fallo `naturaleza_no_encontrada`. Sin `naturaleza`, 11 y 17 vacíos. (capa: unit)
R21. SI cambia `can` de una fila con `des` y la petición no trae `descomposicion`, ENTONCES el sistema debe reescribir solo el
campo 4 de cada línea (= factor × rendimiento × medición nueva, con el factor de `<factor>x<rendimiento>` o 1), partiendo por
`\n~D|` y sin tocar nada más del texto, como Sigrid (PR10) (D13); SI una línea no se lee así, ENTONCES `descomposicion_no_legible`.
(capa: unit)
R22. SI la `des` actual tiene alguna línea con el campo 36 distinto de vacío y de `0` (copia de la planificación de compras,
`dncpro.ide`) y la petición trae `descomposicion`, ENTONCES fallo `descomposicion_de_compras` (D18). (capa: unit)
R23. Los números de `des` deben escribirse en `Decimal`, punto decimal, sin exponente ni ceros a la derecha, `-0` como `0`, y la
cantidad total (campo 4) redondeada a `obr.decc` decimales (3 si falta) mitad hacia arriba, como Sigrid (PR10). (capa: unit)
R24. CON `ambito` 3, SI cambia `can` de una partida con líneas en la planificación de compras de la obra (`dncpro` de
`obr.dncide` con esa `paride`), ENTONCES el sistema debe poner en cada línea `can` = `canren` × (`faccan` si `factip` = 1, si
no 1) × medición nueva, sin tocar otra columna (PR19: así está el 99,9 %) y avisar `planificacion_compras_recalculada` (`indice`,
`lineas`, `adjudicadas`) (D16, tras T0). (capa: unit)

## Avisos (no rechazan)

R25. CON descomposición con líneas, SI |`precio` − Σ factor × rendimiento × precio de línea| > 0,01, ENTONCES aviso
`descomposicion_no_cuadra` (`indice`, `esperado`, `diferencia`) y se escribe lo mandado (D7; Sigrid no lo exige, PR10). (capa: unit)
R26. SI cambia `can` o `pre` de una fila con reparto en `planif`, ENTONCES aviso `importe_planificado_cambia` (`indice`, `ide`):
el % de F-026 se conserva y el importe planificado cambia. (capa: unit)

## Idempotencia y transacción

R27. El sistema debe escribir solo los nodos que no existen, las columnas de nodo y las filas que difieren. SI nada cambia, ENTONCES
`sin_cambios` sin escribir nada (ni `log`): reenviar la misma petición (con la misma `referencia_externa` u otra) no duplica
capítulos ni partidas. Criterio: cada ejemplo de `design.md` §7 confirmado dos veces da `sin_cambios` la segunda. (capa: unit)
R28. CUANDO se confirme, el sistema debe escribir **en una transacción**, bajo `sp_getapplock` de `SIGRID_PRESUP_<obr.ide>`,
`SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre` y `SIGRID_IDE_log`, en ese orden; dentro, releer con `UPDLOCK, HOLDLOCK` la fila de
`obrfasamb`, el árbol, las filas de las partidas resueltas y sus líneas de `dncpro` (R24), rehacer el plan y, SI cambió la cabecera
o aparece un fallo de R12, ENTONCES revertir con ese código; lo que otro creó entre medias se usa, no se duplica. (capa: unit)
R29. El sistema debe reservar los `ide` de `obrparpar`, `obrparpre` y `log` con `MAX(ide)` + 1 bajo `UPDLOCK, HOLDLOCK`; insertar
en bloques (≤ 1.000 filas y ≤ 2.099 parámetros), `obrparpar` por niveles (padres antes que hijos) y luego `obrparpre`; y actualizar
con `UPDATE … FROM … JOIN (VALUES …)` filtrado por `obride` (y `amb`, `fas` en `obrparpre`; `dncide` en `dncpro`). Un choque de
clave repite la transacción hasta `DOMAIN_WRITE_MAX_RETRIES`; agotados, `colision_de_clave` con el ERP intacto. (capa: unit)
R30. El sistema debe escribir solo lo de R13, R15-R24 y R31: nunca `DELETE`, nunca `planif`, `med`, `haymed`, `impcoe`,
`obrfasamb`, `obramb`, otros ámbitos o fases, `cod`/`padide`/`pos` de un nodo existente, ni otra columna de `dncpro` que `can`.
(capa: unit)
R31. CUANDO se confirme con cambios, el sistema debe escribir una fila de `dbo.log` como F-026 (D8): `ope` 6, `tab` `con`, `tip`
42, `cod` y `res` de la obra, `est` 1, `emp`, `ori` 0, `usu`, `fec`/`hor` de Madrid, `ide` = `MAX` + 1 y `tex` «Acción :
Presupuesto (API), ámbito a, creados c, editados e, filas n, compras l, ref <referencia_externa>»: solo códigos y cifras. (capa: unit)
R32. CUANDO se confirme, el sistema debe releer antes del COMMIT cada nodo creado o editado, cada fila escrita (`can`, `pre`,
`haydes`, `CAST(des AS varchar(max))`), cada `dncpro.can` y el `log`, sin fiarse de `rowcount`; SI no coincide, ENTONCES revertir
y `filas_afectadas_inesperadas`. (capa: unit)

## Respuesta, traza, compatibilidad y documentación

R33. El sistema debe responder `estado` (`previsto`, `actualizado`, `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`),
`ambito`, `fase`, `referencia_externa`, `nodos` (`indice`, `ref`, `tipo`, `codigo`, `ide`, `padre_ide`, `nodo`: `creado` |
`editado` | `existente`, `campos_nodo`; `fila`: `creada` | `actualizada` | `sin_cambios` | null, `campos`), `resumen` (creados,
editados, filas creadas y actualizadas, líneas de compras recalculadas) y `avisos`. (capa: unit)
R34. Los errores de dominio salen como 400 `details: {type, codigo[, nodos]}` y el de validación sin `input` ni `ctx`; nunca un eco
de la petición (solo índices, `ref`, `ide` de Sigrid y cifras). (capa: unit)
R35. El sistema debe registrar una traza por petición (obra, `usu`, ámbito, nº de nodos, creados, editados, filas, líneas de
compras, `commit`, `estado`, códigos, duraciones, sentencias) y **nunca** resúmenes, textos, importes ni descomposiciones. (capa: unit)
R36. El sistema debe dejar sin cambios las rutas existentes y arrancar con los ajustes nuevos ausentes y la llave falsa. (capa: unit)
R37. `azure-apps/sigrid_api.md`, `sigrid_conocimiento/presupuesto.yaml`, `docs/ARCHITECTURE.md` y el mapa de `CLAUDE.md` deben
documentar la ruta, la llave, el contrato, la clave natural, el formato de `des`, la frontera con F-026 y con la planificación de
compras, y lo que no hace. (capa: unit)

Criterios manuales: T0 (escritorio, antes de T6), T21 (previas) y T22 (grabación) de `tasks.md`. Preguntas abiertas: `design.md` §11.
