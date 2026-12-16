<!-- progress/explore_F-023.md -->
# F-023 · Medición en producción del presupuesto de una obra (solo lecturas)

Medido el 2026-12-16 por `POST /api/sql/read` de la API desplegada (base `ruesma`), con agregados y `TOP`; `truncated` falso salvo
donde se dice. **Ninguna escritura ni previa de dominio.** Scripts y salidas en el scratchpad del spec-author, fuera del
repositorio. Sin usuarios ni nombres: `ide`, códigos de obra y cifras. Numeración propia `PR1`-`PR30` (presupuesto; PR15-PR21 de la spec v2, PR22-PR27 de la v3, PR28-PR29 de la v4, PR30 será T0), para no
chocar con las `M` de las specs que se redactan en paralelo. Diccionario: `azure-apps/sigrid_tablas.md` (`obrparpar`,
`obrparpre`, `obrfasamb`, `obramb`, `auxobramb`); conocimiento: `azure-apps/sigrid_conocimiento/presupuesto.yaml`
(`S-PRE-*`) y `datamart_presupuesto.yaml` (`DM-*`). Precedente: la 0728 (memoria del 2026-11-24, `S-PRE-ESCRIBIR-ESTRUCTURA`).

## PR1 · Esquema vivo

- `obrparpar` 48 columnas, `obrparpre` 22, `obrfasamb` 42, `obramb` 7 (`INFORMATION_SCHEMA`). Todas admiten NULL salvo `ide`;
  **ninguna tiene valor por defecto**: lo que no se inserta queda NULL. Ninguna de las cuatro tiene `tiemod`.
- **No hay ningún trigger en la base** (`sys.triggers`: 0 filas): nada se recalcula solo.
- Tamaños: `obrparpar.cod` 24, `res` 128, `unimed` 8, `formul` 48, `numord` 24; `tex` es `text`. `obrparpre.des`, `tex` y
  `planif` son `text`; `med` es `image`.

## PR2 · Índices

- `obrparpre_opaf` **único** (`obride`, `paride`, `amb`, `fas`); `obrfasamb_obraf` **único** (`obride`, `amb`, `fas`);
  `obramb_obrideambide` único (`obride`, `ambide`).
- `obrparpar`: solo la clave `ide` es única. (`obride`, `cod`) y (`pos`, `padide`) tienen índice **no único**.

## PR3 · Ámbitos (`auxobramb`)

1 PRO, 2 EST, 3 COS «COSTE», 4 OFE, 5 VEN «CERTIFICACION», 7 PROD «VENTA», 8 MAS «MASTER COSTE», 9 MASV «MASTER CERTIFICACION»,
10 COP «COSTE PENDIENTE», 11 MASP «MASTER VENTA», 12-15 (estudio JO, PEC, revisión de precios, producción real). `ambidedes` 0
en todos.

## PR4 · El master: versiones que nacen cerradas

- Desde enero de 2025 se han creado **750 versiones de MASTER COSTE (8) y otras tantas de MASTER VENTA (11), todas con `est` 2**
  (cerrada) y `feccie` 0; `res` «Versión n (dd/mm/aaaa)». Se crean cada mes (21-47 al mes): una por obra y cierre.
- Versiones **no cerradas** (`est` ≠ 2) en 8, 9 y 11: 26 filas en 20 obras, todas antiguas (la más reciente, 0655 de 2024-08).
  231 de 244 obras tienen todo MASTER COSTE cerrado. Cuando hay una abierta, en 11 de 19 casos no es la última versión.
- El escritorio borra versiones (`log` `ope` 42 «Eliminar versión MAS n», «… MASV n», «… MASP n»); crearlas no deja `log`.
- Las filas del master de 9 y 11 llevan `impcoe`/`impOcoe` (importe con coeficientes: p. ej. `pre` 5.420,80 e `impcoe`
  6.450,75); en 8, 0. El datamart elige la versión «ABC» por `obrfasamb.tex` (`descompuestos/03_lineas_master.sql`).

## PR5 · OBRA PRUEBA 5 (180501, `obr.ide` 1263034)

28 filas de `obrfasamb`: COSTE, CERTIFICACION y VENTA con fases 0-6 (`est` 0, `act` 1); master 8, 9 y 11 con v0 y v1, **todas
`est` 2** (de 2018). 44 capítulos y 189 partidas. Filas de fase 0: COSTE 184, VENTA 180, CERTIFICACION 79; master 8: 24 y 26.
`decp`/`deci` 2/2. Sirve para probar 3 y 7; **no tiene versión de master abierta**.

## PR6 · Filas por partida: dispersas

- Una partida no tiene fila en todos los ámbitos: en 0726, 0727 y 0728 conviven partidas con COSTE y VENTA, solo COSTE (0728:
  96 con COSTE y master, sin VENTA), solo VENTA y sin CERTIFICACION. Las fases > 0 de 3, 5 y 7 solo tienen las partidas que
  cambiaron ese mes (180501: 3 a 20 filas por fase frente a 184 en la 0).
- **Capítulos sin filas**: 372 de 384 capítulos creados en obras con presupuesto anterior (`ide` > 409.000) no tienen ninguna.
- Partidas añadidas a obras con presupuesto anterior (`ide` > 409.000; 2.629 en 30 obras): 30 con una sola fila (COSTE fase 0),
  32 sin ninguna; las demás ganan filas de fases y del master con los cierres de cada mes.
- En 180501, los últimos nodos (`ide` 429.534-429.543, un capítulo `05` con 3 subcapítulos y 5 partidas, creados hace poco en el
  escritorio) tienen su **única fila en VENTA fase 0**, tres de ellas con `can` y `pre` 0: la fila nace en el ámbito en que se
  crea la partida, también sin valores; los capítulos, sin fila. Hay dos `05.01` en la obra (418936 y 429535).

## PR7 · Columnas de los nodos nuevos de `obrparpar` (766 con `ide` > 428.700: 134 capítulos, 632 partidas)

- 0 o `''` en todas las columnas salvo `obride`, `padide`, `pos`, `tip`, `cod`, `res`, `tex` (NULL o `''` en capítulos; texto
  en 332 partidas), `unimed` (`''` en 168, `ud`, `u`, `m2`…), `tipcos` (0, 1, 2), `tipvis` (4 ≠ 0), `ctride`, `caaide`,
  `ramexp` (0/1), `haydes` (60 partidas), `formul` (13 `m=med(0);p=prods`) y `taride` (7). Ningún NULL salvo `tex`.
- Herencia del padre (`ide` > 400.000): `tipcos` igual al del padre en **25.784 de 25.784**; `ctride` en 24.964 (96,8 %);
  `caaide` en 23.303 (90,4 %).

## PR8 · `pos` y código

- Añadir al final: `pos` = la mayor de los hermanos + **128** (0709 `23,70`-`23,78`, 0686, 0678); primer hijo de un capítulo
  nuevo: 128 (alguno 192); insertar entre dos toma un valor intermedio (0697). (`obride`, `padide`, `pos`) repetido en 22 grupos.
- (`obride`, `padide`, `cod`) repetido: 54 grupos (117 nodos) en 27 obras antiguas, **0 en las obras con `ide` > 2.700.000**.
  (`obride`, `cod`) repetido: 5.215 grupos en 162 obras (`DM-PARTIDA-CODIGO-REPETIDO`). El código del hijo no siempre empieza
  por el del padre (`23,70` bajo `23`, `CI.01.02.02` bajo `CI.01`). 9 nodos sin código; 2.528 en la raíz (109 partidas).

## PR9 · Filas nuevas de `obrparpre`

Muestra de 75 filas de partidas recientes: `can`, `pre`; `med`, `tex`, `planif` y `des` NULL; `haymed`, `haydes`, `totinc`,
`totinc2`, `coepas`, `varest`, `tipdes`, `marseg`, `canedi` a 0; `impcoe`/`impOcoe` 0 salvo en 9 y 11. `totinc` lo pone luego
«Calcular Incurrido».

## PR10 · Descomposición (`obrparpre.des`)

- 0728, 0729 y 0731, COSTE fase 0: 640 partidas, 1.669 líneas, **todas de 37 campos** (`~D|` + 36 `|`). Campos con dato: 1
  código, 2 resumen, 3 precio, 4 cantidad total (= rendimiento × `can` en 1.585 de 1.591), 5 unidad, 9 texto largo (74), 14
  rendimiento, 16 tipo (10 en 457, 8 en 118, 4 en 114, 9 en 3, vacío en el resto) y 36 = `0` (todas). Las del master de 2018,
  35 campos. El datamart documenta de 19 a 38 campos, el 36 como enlace a `dncpro.ide` y el 14 como `factor x rendimiento`
  (`descompuestos/01_troceado.sql`; tipos: 8 mano de obra, 9 maquinaria, 10 material, 11 subcontrata, 3 otros, 4 y 13 %).
- `pre` = Σ precio × rendimiento en 573 de 640 (90 %). Sigrid no lo exige (`DM-DESCOMPUESTO-ORIGEN`).
- El campo 4 lleva como mucho 3 decimales y es rendimiento × `can` redondeado a `obr.decc` (3 en las cuatro obras medidas): 664
  de 670 líneas en la 0728, 562 de 692 en la 0729 (el resto, factor o medición cambiada después). Sugiere que el escritorio lo recalcula al cambiar la
  medición: T0 lo comprueba.
- COSTE fase 0: 83.722 filas con `haydes` 1, **38.978 de ellas con `des` NULL**; en el resto de ámbitos `haydes` 1 siempre trae
  `des`. `obrparpar.haydes` no sigue a las filas (obras > 2.700.000: 2.701 partidas con filas `haydes` 1 y la marca a 0).
- Tamaño: hasta 90.371 caracteres (media 493).

## PR11 · Medición desglosada

`haymed` 1 en 41.201 filas de COSTE fase 0 y 58.831 de VENTA; siempre con `med` (binario, formato no documentado: 253 bytes en
la 05.01.01 de 180501).

## PR12 · `log`

Editar el presupuesto no deja `log`. Procesos (`ope` 6, desde 2025): «Calcular Incurrido» 19.557, «Copiar precios de la fase 0»
5.324, «Actualizar precio basándose en incurrido» 1.716, «Copiar Datos desde otra obra» 123…; `ope` 42 «Eliminar fase n» y
«Eliminar versión …». Las dos filas de F-026 («Acción : Planificación temporal (API), …») ya están.

## PR13 · Fases de 3, 5 y 7

`fas` > 0 son fotos mensuales: COSTE 3.025 filas cerradas (256 obras) y 1.558 abiertas sin `feccie`. Fase 0 con `est` 2: 1 en
COSTE y 4 en VENTA (M113 de F-026). 190 obras con presupuesto de COSTE sin fila de `obrfasamb` de COSTE fase 0 (M115).

## PR14 · Tamaños

Hasta 26.812 nodos por obra (media 542; la 0728, 2.228); profundidad ≥ 6 niveles.

## PR15 · «Código 2» y textos del nodo (spec v2)

- Columnas `cod2` (24) en tablas `obr*`/`dnc*`: solo `dncpro`, `obreshpro` y `obrestpro`. **`obrparpar` no tiene segundo código**:
  `numord`, `codobruni` y `codcoecal` vacíos en los 10.343 nodos de las 8 obras más recientes con descomposición; `formul` en 91.
- El texto largo del nodo es `obrparpar.tex` (8.234 de 10.343); `obrparpre.tex` está vacío en las 23.691 filas de fase 0 de 3, 5 y
  7 de esas obras. `unimed` en 8.391.

## PR16 · Ámbitos y descomposición por ámbito (fase 0)

`auxobramb`: 1 PRO PROYECTO, 2 EST ESTUDIO, 3 COS COSTE, 4 OFE OFERTA, 5 VEN CERTIFICACION, 7 PROD VENTA, 8 MAS MASTER COSTE, 9 MASV
MASTER CERTIFICACION, 10 COP COSTE PENDIENTE, 11 MASP MASTER VENTA, 12 EST_JO ESTUDIO JEFE OBRA, 13 CER_PEC, 14 POR_REF, 15 PRO_JO
PRODUCCIÓN REAL. Filas de fase 0 con `des`: 3 → 44.546 (182 obras); 7 → 1.388 (39); 5 → 42 (13); 2 → 8.130 (669 obras con filas);
1 → 4.167; 4 → 503. En 180501, fase 0: COSTE 184 filas (5 con `des`), CERTIFICACIÓN 79, VENTA 180, ESTUDIO 99, master 8 24 y 11 6.

## PR17 · Formato de `des` por ámbito

- COSTE fase 0, 8 obras recientes y 180501 (3.515 partidas, 10.055 líneas): 37 campos al partir (10.054); **campo 36 vacío en
  todas** y campo 7 también; 9 con valor en 147; 14 en 8.857; 16 en 4.789; 11 y 17 vacíos.
- VENTA fase 0 (600 filas, 1.487 líneas): 37 campos; con valor 1, 2, 3, 4, 5, 7, 9, 11, 14, 16 y 17.
- CERTIFICACIÓN fase 0 (las 42 filas, 156 líneas): formatos viejos de 28, 18, 36 y 37 campos.
- Campos con valor en algún sitio: 1, 2, 3, 4, 5, 7, 9, 11, 14, 16, 17 y 36. El 14 es un número o `<factor>x<rendimiento>` sin
  espacios (`1.22x0.003`; datamart F-120, `etl_sigrid/domain/descompuestos.py`).

## PR18 · Planificación de compras (`dncpro`)

73 columnas (`dncide`, `paride`, `proide`, `natide`, `res`, `tex`, `unimed`, `can`, `canren`, `factip`, `faccan`, `pre`, `cod2`,
`entide`, `fec`, `adjctride`, `adjctrlin`, `gpcide`, `niv`, `medfij`, `haymed`, `med`…). 300.088 líneas, 6 sin partida, 286.165
con producto; `ambide` y `fas` a 0 en todas las de la necesidad de una obra. 180501: `obr.dncide` 1263053, 126 líneas en 66
partidas, ninguna adjudicada.

## PR19 · `dncpro.can` sigue a la medición de COSTE fase 0

En las 9 obras de PR17, 6.748 líneas con fila de COSTE fase 0: `can` = `canren` × (`faccan` si `factip` 1, si no 1) × `can` de la
partida en 6.742 (99,9 %); todas con `medfij` 0; 1.350 adjudicadas (20 %), 2.188 en un comparativo (32 %), 5.839 con `cod2` (86 %).
De las 3.515 partidas con `des`, 807 tienen además líneas de `dncpro` (las dos pestañas conviven).

## PR20 · `log` de la planificación

No hay acciones de edición de la Descomposición ni de la Planificación compras: solo procesos de comparativo (adjudicación,
rechazo) y «Copiar fecha de inicio a planificación de compras» (377). Como PR12: el escritorio no anota estas ediciones.

## PR21 · La partida 252220 de 180501

Filas en COSTE (fases 0, 1), CERTIFICACIÓN (0, 2-6), VENTA (0, 1), master 8 (0, 1) y 11 (0, 1); una línea de `dncpro`, `des` y
`planif` en COSTE fase 0. Editar su resumen se vería en todos esos ámbitos y versiones (D14).

## PR22 · La medición desglosada (`obrparpre.med`) es texto (spec v3)

4.500 filas de fase 0 con `haymed` 1 (1.500 por ámbito 3, 7 y 5, las más recientes). `med` (`image`) guarda **texto** en cp1252
(3.623 en ASCII puro, 877 con acentos), renglones separados por CRLF y CRLF final:

- Cabecera `<n>|<m>||`: `n` = número de renglones (4.500 de 4.500); `m` impar de 1 a 15 (1: 2.464, 3: 1.061, 5: 303, 15: 246,
  11: 234, 7: 181): por lo visto, máscara de las columnas en uso (bit 0 uds, 1 largo, 2 ancho, 3 alto). T0 lo confirma.
- Renglón `;0|<comentario>|<uds>|<largo>|<ancho>|<alto>||` (8 campos al partir por `|`, 16.760 de 16.760; el 7.º vacío en todos);
  1.302 renglones con un valor negativo. Cierra casi siempre un `P;0||0|0|0|0||` (4.541, todos a 0); 2 renglones `T;`.
- **Regla:** `can` = Σ de los renglones `;0` de ROUND(producto de sus valores distintos de 0, `obr.decmd`) mitad hacia arriba (un
  renglón todo a 0 vale 0): cuadra en 4.492 de 4.500 (99,8 %); los 8 restantes, redondeos intermedios no explicados.
- `obr` lleva `decr`, `decc`, `decp`, `deci`, `decmd`, `decms`, `decmu` (en 401 obras 3, 3, 2, 2, 2, 2, -1; `decmd` = 2 en todas
  las de la muestra).

## PR23 · Filas de las partidas creadas en el escritorio

Las 632 partidas con `ide` > 428.700 (28 obras), por conjunto de (ámbito, fase) con fila: 203 con 3, 5, 7 fase 0 más 8, 9, 11
fases 0-1; 136 con 3, 5, 7 fase 0 más 8 y 11; 70 con 2, 3 y 8; 39 sin ninguna; 29 con 3 y 7; 15 solo 3; 7 solo 7. Las de 8, 9 y
11 son versiones del master guardadas después. Las filas de fase 0 a cero (`can` y `pre` 0): 134 en 7, 120 en 5, 51 en 3.

## PR24 · Clave de línea

- `des` de VENTA fase 0 (1.388 partidas, 5.616 líneas): código repetido dentro de la partida en 28 (2 %), igual con el código 2;
  código vacío en 50. COSTE fase 0 (1.500): ninguno repetido, 20 vacíos. Solo la posición identifica una línea de `des`.
- `dncpro`: (necesidad, partida, producto) repetido en 43.568 grupos (178.399 líneas); (necesidad, partida, `pos`) en 27. La clave
  es `dncpro.ide`.

## PR25 · Precio de la partida desde su descomposición

- COSTE fase 0 con planificación de compras (2.448 partidas, PR17): `pre` = Σ ROUND(`canren` × factor × `pre` de línea,
  `obr.decp`) en 2.365 (96,6 %); `pre` × `can` ≈ Σ `can` × `pre` de línea (1 %) en 2.444. 380 tienen líneas adjudicadas.
- VENTA fase 0 (1.388 con `des`): la misma regla sobre `des` en 526; con porcentajes (tipos 4 y 13, 766 partidas) su campo 3 es
  **la base acumulada** de las líneas anteriores en las 766, y aun así solo 39 cuadran: en VENTA el precio suele ser el del
  contrato, no la suma. CERTIFICACIÓN: 21 de 42.

## PR26 · Columnas de una línea de `dncpro` (8 obras recientes, 6.622 líneas)

Con valor: `dncide`, `pos`, `paride` (todas); `proide` 6.337 (producto, `con.tip` 3); `res` 6.603 (≠ nombre del producto en casi
todas); `tex` 4.494; `unimed` 6.376; `can` 6.129; `pre` 6.330; `cod2` 5.737; `cenide` 6.527 (= `obr.cenide` en 6.527); `caaide`
6.233 (igual al de la partida solo en 82: origen sin medir, quizá `auxpronat.caagascod`); `canren` 6.295; `factip` 821 y `faccan`
722; `natide` 6.328 (= la del producto en 5.847); `tipman` 1 en 5.127; `canref`/`preref` ~3.400 (del master); `adjctride` y
`adjctrlin` 1.350 (los pone compras al adjudicar); `entide` 346. El resto a 0 o `''`; `tex`, `com`, `med`, `medfijdis` NULL.
`pos`: salto de 64 entre líneas seguidas de una partida en 2.810 de ~3.500 pares; la numeración es del documento entero.

## PR27 · Cabecera `dnc` y enlaces

`dnc` (15 columnas: `obride`, `empide`, `tex`, `fas`, `cenide`, `ambide`…) **sin totales**: nada que recalcular. En 180501, 42 de
las 126 líneas están en un comparativo (`comlin.dncproide`). Ninguna fila de `log` con `tab` `dnc` o `dncpro`.

## PR28 · Filas de las partidas de la 0728 (spec v4, D4b)

0728 (`obr.ide` 2834536): cabeceras `obrfasamb` de 3, 5 y 7 fase 0 (abiertas) y de 8, 9 y 11 versiones 0 y 1 (`est` 2,
cerradas). Sus partidas con `ide` > 428.600 —las de la conversión del 2026-11-24 entre ellas— tienen fila en **3, 5 y 7 fase 0 y en 8 y 11 versiones 0 y 1**, todas igual (p. ej. 11 bajo 429047, 11 bajo
429059, 6 bajo 429071); **ninguna en 9** aunque tenga cabecera. Las filas vacías llevan `can` 0, `pre` 0, `haydes` 0, `haymed` 0,
`des`, `med`, `planif` y `tex` NULL y el resto de columnas a 0 (132 de 5, 134 de 7 y 132 de cada versión de 11 a cero; las de 11
con `impcoe` ≠ 0 son de versiones guardadas después). Igual en 252220 de 180501 (PR21) y en 136 de las 632 partidas de PR23.

## PR29 · ¿Tiene identificador una línea de descompuesto? (spec v4, D6b)

- **COSTE fase 0: sí.** Cada línea es una fila de `dncpro` con su `ide` (PR18, PR24); Sigrid la referencia desde fuera: los
  comparativos (`comlin.dncproide`) y la copia en la Descomposición o en el master (campo 36 de `des`). De 1.470 líneas de `des`
  de COSTE y del master con campo 36, los 900 `ide` comprobados existen en `dncpro` y son de **la misma partida** (900 de 900).
- **`des` (VENTA, CERTIFICACIÓN, y la Descomposición de Estudios): no.** Es texto; de sus 37 campos, solo el 36 es un `ide` y vale
  0 en las líneas que no vienen de la planificación (todas las de VENTA medidas, PR17; las 8 descomposiciones originales de la
  0728, guardadas fuera del repositorio antes de la conversión). En 15.397 líneas de 3, 7 y 8 los campos 12 y 13 solo aparecen en
  copias del master y el 12 toma 3 valores distintos: no identifican la línea. `sigrid_tablas.md` no tiene tabla hija de
  `obrparpre` con líneas (solo la referencian `obrprediv` y `obrpreincdiv`; `obrparres` son recursos).
- **El datamart** identifica la línea por `orden` = «posición de la línea dentro del descompuesto, desde 1» (y `pos, ide` de
  `dncpro` en PLANIF_JO): `pk_lineas` (`origen`, `obra_id`, `partida_id`, `ambito_id`, `fase_num`, `orden`)
  (`descompuestos.yaml`, `orden`; `02_lineas_coste.sql`).
- **La 0728** (2026-11-24) convirtió las líneas **por su orden**: en 3 de las 4 partidas convertidas, los hijos del capítulo
  nuevo ordenados por `pos` (128, 256…) tienen los resúmenes de las líneas en el mismo orden (11, 11 y 6 de 11, 11 y 6); la
  cuarta (3 líneas) no se localiza por resumen. Comparado con la copia de las originales guardada fuera del repositorio.

## Lo que dice el datamart (spec v2, D15-D19)

- **Dos pestañas en COSTE fase 0.** «Descomposición» = `obrparpre.des`; «Planificación compras» = `dncpro` de `obr.dncide`, «el
  descompuesto de la fase viva» del jefe de obra (`etl_sigrid/infrastructure/postgres/sql/descompuestos/02_lineas_coste.sql`,
  cabecera; `config/diccionario/descompuestos.yaml`, cabecera, punto 1).
- **Glosario de Control de Costes** (`docs/referencia/08_glosario_control_costes.md`): §5 «en coste fase 0, la pestaña
  "Descomposición" (el descompuesto de Estudios) pierde sentido»; §7 Oficina técnica = Estudios = master 0, «se importa a Sigrid
  al adjudicar la obra como coste de estudio y queda bloqueado, solo para consulta»; §19 el DPC «transcribe literalmente la
  planificación de compras del jefe de obra en coste fase 0» y «las mediciones se cambian en la planificación de compras».
- **Campo 36** = `dncpro.ide` cuando Sigrid reescribe la Descomposición con la planificación (7.866 de 42.958 partidas): esas no
  son Estudios (`SUSTITUIDO_POR_PLANIFICACION`) (`descompuestos.yaml`, cabecera, punto 3).
- **«Código 2»** = «Código alternativo»: campo 7 de `des` y `dncpro.cod2`; lo pone el jefe de obra para agrupar sus compras en el
  DPC y viaja a la compra (`descompuestos.yaml`, `codigo_alternativo`).
- Pregunta concreta al humano (D19): cuando dice «salvo en oficina técnica, que es descompuestos», ¿es la Descomposición de COSTE
  fase 0 al cargar el estudio de una obra recién adjudicada, o el ámbito 2 ESTUDIO?

## Lo que no se ve leyendo (preguntas y T0)

1. **Qué filas crea el escritorio al dar de alta una partida** y si copia `tipcos`, `ctride` y `caaide` del padre → T0 (D4, D9).
2. **Texto exacto de una descomposición tecleada** con factor, código 2, naturaleza y texto largo → T0 (R19, R20).
3. **Medición desglosada**: qué hace el escritorio si se cambia `can` con `haymed` 1 → T0 (D5).
4. **Medición nueva**: si reescribe el campo 4 de `des` (D13) y `dncpro.can` (D16) → T0.
5. **Editar resumen, unidad y texto**: qué columnas cambia (¿solo `obrparpar`?) → T0 (D3).

## T0 · Consultas para medir el escritorio en OBRA PRUEBA 5 (180501, `obr.ide` 1263034, solo `sql/read`)

Pasos del humano en el escritorio, anotando hora y valores. **Fase A:** (1) COSTE fase 0: capítulo `90` bajo `CD` y partida
`90.01` con unidad, medición 10 y precio 5 (¿qué filas de 3, 5 y 7 nacen?); (2) medición de `01.01` (252219, una línea de
planificación de compras) de 200 a 210 y vuelta a 200; (3) cambiar resumen, unidad y texto de `90.01`; (4) a `90.01`, en COSTE,
medición desglosada de dos renglones (uno con largo y ancho, otro con un negativo y un acento en el comentario), luego quitar el
desglose dejando el total; (5) en VENTA fase 0, a `90.01`, medición, una descomposición de tres líneas (material con código
alternativo, naturaleza y texto largo de dos renglones; mano de obra con factor; un porcentaje de medios auxiliares) y ver qué
precio pone; editar después la segunda línea; (6) en CERTIFICACIÓN fase 0, medición y precio a `90.01`; (7) intentar cambiar la
medición de `11.01` (421924, `haymed` 1) sin tocar el desglose. **Pasos de la revisión (v5):** (10) en VENTA fase 0, cambiar la
medición de una partida y leer el `pre` de COSTE fase 0 de una partida con fórmula de la obra, si la tiene (¿recalcula solo los
proporcionales?, Fh9); (11) teclear un precio distinto en COSTE fase 0 de `01.01` (252219, con planificación) y anotar qué hace
(Fh11). **Pasos 8 y 9 (fase B: alta de líneas de planificación y borrado de una en comparativo): pasan a F-031** (D20 c,
`specs/F-023-presupuesto-obra/para_F-031.md`). El agente relee `MAX(ide)` de `obrparpar` y de `dncpro` justo antes y lanza T0-a a
T0-e antes del paso 1 y después de cada paso (fotos fuera del repositorio). Si algo contradice R11-R28 de la v5 (otra tabla, filas
en otros ámbitos, columnas distintas), PARAR.

```sql
-- T0-a · nodos nuevos, todas las columnas
SELECT * FROM dbo.obrparpar WHERE obride = ? AND ide > ? ORDER BY ide
-- T0-b · filas de los nodos nuevos, de 01.01 (252219) y de 11.01 (421924), en todos los ámbitos y fases
SELECT ide, paride, amb, fas, can, pre, haymed, CONVERT(varchar(max), CAST(med AS varbinary(max)), 2) AS med_hex, haydes, CAST(des AS varchar(max)) AS des,
       CAST(planif AS varchar(max)) AS planif, CAST(tex AS varchar(max)) AS tex, totinc, totinc2, coepas, varest, tipdes, marseg,
       canedi, impcoe, impOcoe
FROM dbo.obrparpre WHERE obride = ? AND (paride > ? OR paride IN (252219, 421924)) ORDER BY paride, amb, fas
-- T0-c · huellas por ámbito y fase (lo que no se ve en T0-b) y cabeceras
SELECT amb, fas, COUNT(*) AS filas, SUM(can * pre) AS importe, SUM(CAST(CHECKSUM(CAST(des AS varchar(max))) AS bigint)) AS huella_des
FROM dbo.obrparpre WHERE obride = ? GROUP BY amb, fas ORDER BY amb, fas
-- T0-d · log de la obra desde hoy
SELECT ide, ope, tab, tip, cod, est, fec, hor, CAST(tex AS varchar(300)) AS tex FROM dbo.log
WHERE fec >= ? AND (cod = '180501' OR tab LIKE 'obr%') ORDER BY ide
-- T0-e · líneas de planificación de compras de 01.01 y de los nodos nuevos
SELECT d.ide, d.paride, d.pos, d.proide, d.natide, d.caaide, d.cenide, d.tipman, d.res, d.unimed, d.can, d.pre, d.canren,
       d.factip, d.faccan, d.medfij, d.cod2, d.canref, d.preref, d.adjctride, d.edi, d.numedi, DATALENGTH(d.tex) AS ltex
FROM dbo.dncpro d WHERE d.dncide = (SELECT o.dncide FROM dbo.obr o WHERE o.ide = ?) AND (d.paride = 252219 OR d.paride > ?)
ORDER BY d.paride, d.pos, d.ide
```

Parámetros: `[1263034, <MAX previo>]` (T0-a, T0-b y T0-e), `[1263034]` (T0-c) y `[<AAAAMMDD de hoy>]` (T0-d). Validadas en
solo lectura el 2026-12-16.

## Correcciones de la revisión independiente (spec v5, 2026-12-16)

`progress/revision_fable_F-023.md` (Fh*n*) releyó producción y el datamart. Lo que corrige de este fichero:

- **PR10 y PR17.** La variante vigente de `des` tiene **38 elementos** al partir por `|` (`~D`, campos 1-36 y una cadena vacía) y
  el campo 36 vale `0` (no vacío). La de 37 es antigua (Fh6). Los campos 12 y 13 del master son el centro y la cuenta analítica.
- **PR19.** `dncpro.can` = ROUND(`canren` × factor × medición, `obr.decc`): 20.124 de 20.389 líneas recientes (Fh7).
- **PR19 y design v3 §9.1.** «20 % adjudicado y 32 % en comparativo» es la muestra de 9 obras; en el total son el 64 % y el 67 %
  (Fh4, de F-031).
- **PR22.** `P;` y `T;` son tipos de renglón (título o parcial), no un cierre: 149 de 3.030 `P;` llevan comentario y 42 no son el
  último (Fh15). Lo demás se confirma en 3.000 filas: cabecera, bit 0 de la máscara, CRLF y suma.
- **PR25.** En VENTA el precio que no cuadra no es «el de contrato». Son 3 obras con una razón constante (1,190, 1,362, 1,268) y
  `coepas` 0; en las otras 36 obras cuadra todo lo legible (Fh2).
- **PR26.** `caaide` tiene regla: centro de la obra + sufijo de `auxpronat.caagascod`, 19.906 de 19.906 (Fh3, de F-031). `tex`
  de una línea sin texto es `''`, no NULL (Fh15).
- **Nuevo.** Hay 8.018 nodos con `obrparpar.formul`, sobre todo costes proporcionales (Fh9). En las 4.000 filas más recientes de
  COSTE con `des`, 921 tienen líneas sin rendimiento (Fh8). La 0728 puso `pos` + 1 y no heredó del padre (Fh25).
