<!-- progress/explore_F-023.md -->
# F-023 · Medición en producción del presupuesto de una obra (solo lecturas)

Medido el 2026-12-16 por `POST /api/sql/read` de la API desplegada (base `ruesma`), con agregados y `TOP`; `truncated` falso salvo
donde se dice. **Ninguna escritura ni previa de dominio.** Scripts y salidas en el scratchpad del spec-author, fuera del
repositorio. Sin usuarios ni nombres: `ide`, códigos de obra y cifras. Numeración propia `PR1`-`PR16` (presupuesto), para no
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

## Lo que no se ve leyendo (preguntas y T0)

1. **Master «no cerrado»**: desde 2025 toda versión nace cerrada (PR4). ¿Qué versión quiere escribir el humano? → D1.
2. **Qué filas crea el escritorio al dar de alta una partida** (¿solo el ámbito y fase de la pantalla?) y si copia `tipcos`,
   `ctride` y `caaide` del padre → T0 en OBRA PRUEBA 5 (D4, D12).
3. **Texto exacto de una descomposición tecleada** (campos 6-36, tipo, factor) → T0.
4. **Medición desglosada**: qué hace el escritorio si se cambia `can` de una fila con `haymed` 1 → T0 o pregunta (D5).
5. **Cambiar la medición de una partida con descomposición**: si el escritorio reescribe el campo 4 de cada línea → T0 (D13).

## T0 · Consultas para medir el escritorio en OBRA PRUEBA 5 (180501, `obr.ide` 1263034, solo `sql/read`)

Pasos del humano en el escritorio, COSTE fase 0, anotando hora y valores: (1) capítulo `90` bajo `CD` y partida `90.01` con
unidad, medición 10 y precio 5; (2) a `90.01`, una descomposición de dos líneas (un material y una mano de obra); (3) medición de
`90.01` a 12; (4) intentar cambiar la medición de `11.01` (`haymed` 1) y anotar qué deja hacer (si cambia, dejarla como estaba).
El agente relee `MAX(ide)` de `obrparpar` justo antes (hoy 429.644) y lanza T0-a a T0-d antes del paso 1 y después de cada paso
(fotos fuera del repositorio). Si algo contradice R13-R17 (otra tabla, filas en otros ámbitos, columnas distintas), PARAR.

```sql
-- T0-a · nodos nuevos, todas las columnas
SELECT * FROM dbo.obrparpar WHERE obride = ? AND ide > ? ORDER BY ide
-- T0-b · filas de los nodos nuevos y de 11.01 (421924), en todos los ámbitos y fases
SELECT ide, paride, amb, fas, can, pre, haymed, DATALENGTH(med) AS lmed, haydes, CAST(des AS varchar(max)) AS des,
       CAST(planif AS varchar(max)) AS planif, CAST(tex AS varchar(max)) AS tex, totinc, totinc2, coepas, varest, tipdes, marseg,
       canedi, impcoe, impOcoe
FROM dbo.obrparpre WHERE obride = ? AND (paride > ? OR paride = 421924) ORDER BY paride, amb, fas
-- T0-c · huellas por ámbito y fase (lo que no se ve en T0-b) y cabeceras
SELECT amb, fas, COUNT(*) AS filas, SUM(can * pre) AS importe, SUM(CAST(CHECKSUM(CAST(des AS varchar(max))) AS bigint)) AS huella_des
FROM dbo.obrparpre WHERE obride = ? GROUP BY amb, fas ORDER BY amb, fas
-- T0-d · log de la obra desde hoy
SELECT ide, ope, tab, tip, cod, est, fec, hor, CAST(tex AS varchar(300)) AS tex FROM dbo.log
WHERE fec >= ? AND (cod = '180501' OR tab LIKE 'obr%') ORDER BY ide
```

Parámetros: `[1263034, <MAX previo>]`, `[1263034, <MAX previo>]`, `[1263034]` y `[<AAAAMMDD de hoy>]`.
