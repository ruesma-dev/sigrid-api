<!-- progress/revision_fable_F-023.md -->
# F-023 · Revisión independiente de la spec v3 (`POST /api/sigrid/presupuesto`)

Revisor independiente, 2026-12-16. Revisada la **v3** (`requirements.md`, `design.md`, `formatos.md`, `tasks.md`, commit
`e46fa8b`) y `progress/explore_F-023.md` (PR1-PR27). No se ha tocado ningún fichero de `specs/` ni se ha ejecutado `init.sh` ni
tests. Durante la revisión el leader avisó de que el humano ya ha decidido D4b (c), D7b (b) y que quiere una clave de línea real
(D6b): los hallazgos siguen referidos a la v3, y donde una decisión nueva los cambia se dice.

**Con qué se ha contrastado.** (1) `datamart-seg-anual` (commit `bf8eb0a`): `stg/04_partidas.sql`, `stg/06_presupuesto.sql`,
`descompuestos/01_troceado.sql`, `02_lineas_coste.sql`, `03_lineas_master.sql`, `04_elementos.sql`, `05_cuadre.sql`,
`compras/09_comparativos_detalle.sql`, `10_necesidades.sql`, `domain/descompuestos.py`, `domain/categoria_partida.py`,
`config/tables_sigrid.yaml`, `config/diccionario/descompuestos.yaml`, `ingest_descompuestos_step.py`, el glosario
`docs/referencia/08_glosario_control_costes.md` (§1, §3, §5, §7, §8, §16, §19) y los ficheros de ventas y tesorería que leen
`obrparpar.ctride`. (2) Su diccionario publicado (MCP `bbdd-ruesma-azure`, versión 85; `descompuestos` construido el 2026-12-16
04:23 UTC). (3) `azure-apps/sigrid_conocimiento/` (`presupuesto.yaml`, `datamart_presupuesto.yaml`, `compras.yaml`). (4) El código
que la spec reutiliza (`planificacion_statements`, `update_planificacion_use_case`, `comparativo_statements`,
`concepto_grafico_statements`, `sql_server_repository.run_in_write_transaction`, `config/settings.py`). (5) **Producción, solo
lectura** por `sql/read` de la API desplegada (base `ruesma`): agregados y muestras; ninguna escritura ni previa de dominio. Los
scripts quedan fuera del repositorio (scratchpad de la sesión). Sin nombres de personas: `ide`, códigos de obra y cifras.

**Nota sobre los ámbitos.** El encargo de esta revisión decía «VENTA (5) y CERTIFICACIÓN (7)». Es al revés y la spec lo tiene
bien: `auxobramb` 5 = `VEN` «CERTIFICACION», 7 = `PROD` «VENTA» (releído hoy).

---

## 0. Destacado: cómo identifican Sigrid y el datamart cada línea de descompuesto, y cómo se hizo la 0728

Pedido expresamente por el leader para la decisión D6b («una clave de línea real, que Sigrid identifica»).

**a) Planificación de compras (`dncpro`): la clave real es `dncpro.ide`, y Sigrid la usa en todas partes.**

- Todos los documentos de compras apuntan a la línea por `dncproide` (más `dncide`): `comlin`, `dcopro` (ofertas), `ctrpro`
  (contratos), `dcppro` (pedidos), `dcapro` (albaranes), `dcfpro` (facturas). Medido hoy sobre las 299.184 líneas con partida de
  la necesidad de una obra: referenciadas desde `comlin` 201.185, `dcopro` 201.005, `ctrpro` 192.667, `dcapro` 97.185, `dcfpro`
  95.266, `dcppro` 609.
- **El propio Sigrid escribe `dncpro.ide` en el campo 36 de la «Descomposición» cuando guarda una versión del master.** Obra
  2821534, MASTER COSTE versión 2: 1.086 partidas con `des`, 2.226 líneas, las 2.226 con un `ide` en el campo 36; 2.223 son líneas
  vivas de `dncpro` de **esa misma partida** (las otras 3 ya no existen); el orden de las líneas dentro de la partida es
  (`dncpro.pos`, `dncpro.ide`) en 1.086 de 1.086 partidas; ningún `ide` repetido dentro de una partida. En esas líneas el campo 1
  es el **código del producto** (2.223 de 2.223), el 7 `dncpro.cod2` (2.222), el 11 el código de la naturaleza, **el 12 el código
  del centro y el 13 el código de la cuenta analítica** (campos que `formatos.md` §2 y PR17 no listan), el 17 el nombre de la
  naturaleza. Ejemplo literal (anónimo): `~D|SM370001|…|2700||mes||CI.01.01||||SM37|0727|0727.CDSM37||||OBRA COMPLETA
  (constructoras)|||||||||||||||||||352399|`.
- El datamart hace lo mismo: `descompuestos.lineas.dncpro_id` = `dncpro.ide` (origen `PLANIF_JO`, ordenado por `pos`, `ide`;
  `02_lineas_coste.sql`), el campo 36 del master se lee como ese mismo `ide` (`01_troceado.sql`, posición 36;
  `03_lineas_master.sql` une `raw.dncpro` por él) y compras lo llama `necesidad_linea_id`. Y avisa de que por producto no se
  puede identificar una línea (`09_comparativos_detalle.sql`: una obra usa el mismo producto para dos unidades distintas);
  PR24 lo confirma (43.568 grupos repetidos).

**b) Descomposición en texto (`obrparpre.des`, la de VENTA y CERTIFICACIÓN y la «Descomposición» de COSTE): no hay clave.**

- El campo 36 de una línea tecleada vale `0`: COSTE fase 0, las 4.000 filas más recientes (10 obras, 11.696 líneas), `0` en las
  11.696; VENTA fase 0 (las 1.388 filas, 5.616 líneas), `0` en 3.442 y campo inexistente en las demás (variantes antiguas). No
  hay ningún otro campo con identificador: con valor solo aparecen 1, 2, 3, 4, 5, 7, 9, 11, 14, 16, 17 y 36 (y 12 y 13 en el
  master).
- El datamart identifica esas líneas **por posición**: clave (`origen`, `obra_id`, `partida_id`, `ambito_id`, `fase_num`,
  `orden`), con `orden` = número de registro `~X|` dentro del texto (`fn_trocear`).
- **Consecuencia para D6b.** En COSTE la clave real existe y es `dncpro.ide`. En VENTA y CERTIFICACIÓN **Sigrid no identifica
  la línea**: cualquier clave que no sea la posición es inventada. No conviene «fabricarla» en el campo 36: Sigrid y el datamart
  lo leen como `dncpro.ide` (el datamart marcaría la partida `SUSTITUIDO_POR_PLANIFICACION` y uniría contra una línea de compras
  ajena; ver hallazgo 17). Lo más parecido a una clave real que se puede ofrecer en 5 y 7 es **posición + huella del contenido
  leído** (la app manda la posición y la huella de la línea, o de la `des` entera, que leyó; si ya no coincide,
  `linea_no_coincide`): es más fuerte que el `codigo` de control de la v3, que se repite en el 2 % y falta en el 4 % (PR24).

**c) La conversión de la 0728 (obra 2834536, 2026-11-24).** No usó ninguna clave de línea: cada línea de la `des` (por posición,
troceando por `\n~D|`) se convirtió en una partida. Releído hoy (nodos con `ide` > 428.000 de esa obra): código = el del capítulo
nuevo + correlativo (`01.12.13.02.24`, `.25`, …), `pos` correlativa de 1 en 1 (107804, 107805, …; no + 128), `tipcos`, `ctride`
y `caaide` a 0 (sin herencia del padre), medición = campo 4 de la línea, y **7 filas de `obrparpre` por partida**: 3/0, 5/0, 7/0,
8/0, 8/1, 11/0 y 11/1 (745 partidas en COSTE fase 0 y de 738 a 742 en cada uno de los demás; coincide con lo que anota la
memoria del 2026-11-24). La original quedó a 0 y sin `des`, y la borró después una persona en el escritorio. Es decir: la 0728 creó filas en las versiones del master que la
obra tenía entonces (dos), no en fases > 0 de 3, 5 y 7.

---

## 1. Hallazgos

### Bloqueantes

**1. La idempotencia se rompe en todas las altas de línea (bloqueante).**
*Evidencia.* R23 («añadir al final las líneas sin `linea`»), R27 («sin `ide`, la da de alta»; con `descomposicion` «las
existentes que no vengan se quitan con `canren` y `can` a 0») frente a R30 y T17 («cada ejemplo… dos veces da `sin_cambios` la
segunda»). El ejemplo C de `design.md` §7 lleva «una línea nueva con `producto`»: repetido, vuelve a darla de alta. Peor con
`descomposicion` entera en COSTE y líneas sin `ide`: la segunda llamada pone a 0 las líneas que creó la primera (ya no «vienen»,
porque la app no conoce su `ide` hasta que lee la respuesta) y crea otras tantas. En VENTA, `cambios_descomposicion` con altas
añade la línea otra vez en cada reintento. No hay `DELETE` y el balanceador corta a 230 s (reintento probable justo en las
peticiones grandes): cada reintento deja líneas duplicadas o «a cero» para siempre en el DPC.
*Enmienda.* Definir la correspondencia por contenido de las altas: (a) `dncpro`: una línea sin `ide` se empareja con una línea
viva de la partida de igual (producto, naturaleza, resumen, unidad, código 2, rendimiento, factor, precio y texto), una a una
(multiconjunto), y solo se da de alta lo que no empareja; en `descomposicion` entera solo se «quita» lo que no empareja ni por
`ide` ni por contenido; (b) `des`: una alta se considera hecha si las últimas k líneas del texto son iguales a las k que se
piden añadir. Añadir a R30 y a T17 el caso «alta de línea repetida» en los tres ámbitos y el de «sustitución entera sin `ide`
repetida»; y a la respuesta, el `ide` de cada línea creada (ya está en R36) para que la app pase a editar por `ide`.

**2. El precio calculado en VENTA quitaría el coeficiente de las obras que lo llevan (bloqueante en la v3; resuelto si la v4
adopta D7b (b)).**
*Evidencia.* R28 y D7b (a). PR25 dice que en VENTA «solo 39 cuadran… el precio suele ser el del contrato». Medido hoy sobre las
1.388 filas de VENTA fase 0 con `des` (39 obras), con la fórmula de `formatos.md` §2: en **36 obras no hay ni una partida
legible que no cuadre** (466 cuadran); las 808 que no cuadran están **todas en 3 obras**, cada una con una razón `pre` / Σ líneas constante:
1866355 → 1,190 (622 de 680 exactas a tres decimales), 1963589 → 1,362 (103 de 111) y 1027740 → 1,268. En esas obras la fila de
`obrfasamb` de VENTA trae `oriamb` 5 u 11 (presupuesto copiado de CERTIFICACIÓN o del master) y `coepas` 0: el coeficiente no
está guardado en la fila ni en la cabecera, solo aplicado al precio. Con R28 la API escribiría `pre` un 19-36 % por debajo en
cada partida que tocase, y `stg.presupuesto.importe` (la venta de los cierres del datamart, `06_presupuesto.sql`) con él.
*Enmienda.* La de la decisión nueva (D7b (b)): en 5 y 7 la API no pisa `pre` con el calculado. Concretar: con `precio`, se
escribe el de la app y, si difiere del calculado, aviso `precio_no_cuadra_con_descomposicion` (`pedido`, `calculado`); sin
`precio`, fila nueva → el calculado; fila existente → `pre` no se toca y el mismo aviso. Corregir en PR25 y en `design.md` §9.5
la explicación («precio de contrato») por la medida (coeficiente constante por obra).

**3. `dncpro.caaide` no es «T0»: tiene regla, y es la cuenta que viaja a ofertas, contratos, albaranes y facturas (bloqueante
para la fase B).**
*Evidencia.* `formatos.md` §3 («`caaide`, `tipman`: T0; solo el 1 % coincide con la cuenta de la partida») y PR26 («origen sin
medir, quizá `auxpronat.caagascod`»). Medido hoy en las 20.301 líneas con `ide` > 340.000 que tienen naturaleza y cuenta: `caaide`
es un `con.tip` 19 y, en **19.906 de 19.906** líneas cuya naturaleza tiene `auxpronat.caagascod` de la forma `MOD.<sufijo>`, su
código es **código del centro de la obra (`obr.cenide`) + `.<sufijo>`** (`MOD.CDSM37` → `0692.CDSM37`). La naturaleza de la
línea es la del producto en 18.764. `sigrid/comparativo` (F-020) copia de la necesidad a cada `dcopro` `proide`, `paride`,
`cenide`, `caaide`, `unimed`, `res`, `tex` y `cod2` (`comparativo_statements.py`, `COPIA_DE_LA_NECESIDAD`): una cuenta a 0 o la
de la partida se propagaría a toda la cadena de compras. El glosario (§7) dice además que una línea sin naturaleza ni cuenta
analítica «no es un producto válido para planificar».
*Enmienda.* `formatos.md` §3: `caaide` = la cuenta `con.tip` 19 de la empresa cuyo código es el del centro de la obra + el
sufijo de `caagascod` de la naturaleza de la línea; si la naturaleza no tiene plantilla `MOD.` o la cuenta no existe en la
obra, fallo de línea (`cuenta_analitica_no_encontrada`), no un 0. Nueva lectura `LE` y su test. T0B lo confirma con un alta y
mide `tipman` (1 en 4.899 de 6.331 líneas recientes, sin relación visible con producto, factor ni adjudicación: es lo único
que de verdad queda por medir junto con `pos`). Decidir si se admite el alta **sin producto** (R27 «o 0»): 4 % de las líneas
no lo tienen, pero el glosario las da por no válidas para comprar.

**4. «Línea comprometida» está mal definida y mal dimensionada (bloqueante para la fase B).**
*Evidencia.* R27 y D22 solo miran `adjctride` y `comlin`. Medido hoy (299.184 líneas): **1.620 líneas** no adjudicadas ni en un
comparativo están referenciadas por otro documento (889 por una oferta `dcopro`, 134 por una línea de contrato `ctrpro`, 210 por
un albarán o una factura, el resto por pedidos); 2.339 líneas están en un contrato con `adjctride` 0; y 994 adjudicadas no
tienen `ctrpro` que las apunte. Además `design.md` §9.1 dice «el 20 % está adjudicado y el 32 % en un comparativo (PR19)»: eso es
la muestra de 9 obras recientes; en el conjunto son el **64 % y el 67 %**. En una obra en marcha la mayoría de las líneas está
comprometida, así que la «sustitución entera» de COSTE dará `linea_comprometida` casi siempre.
*Enmienda.* Comprometida = `adjctride` ≠ 0 **o** referenciada por `dncproide` desde `comlin`, `dcopro`, `ctrpro`, `dcppro`,
`dcapro` o `dcfpro` (una lectura `LE8` con seis `EXISTS`). Corregir las cifras de §9.1. Ver también el hallazgo 12 (qué campos
se congelan).

**5. El tamaño de la transacción no está medido y bloquea a los demás (bloqueante con D4b (c); importante sin ella).**
*Evidencia.* `design.md` §8 («~50 sentencias de `obrparpar`, ~30 de `obrparpre` (más las vacías) y ~50 `UPDATE`; la traza mide la
duración»). (i) Con ≤ 2.099 parámetros y ~10 por fila caben ~200 filas por `INSERT` (T14 lo prueba con 200 y 201): 10.000
partidas × 3 ámbitos son 30.000 filas → ~150 sentencias solo de `obrparpre`, no ~30. (ii) `run_in_write_transaction` toma
**todos** los applocks antes de `work` y los suelta en el COMMIT: `SIGRID_IDE_log` es global y lo usan albaranes, facturas,
partes, comparativos y planificación; con `APPLOCK_TIMEOUT_MS` 10.000, cualquier alta de esos endpoints que coincida con una
transacción de F-023 de más de 10 s **falla** («No se pudo obtener el bloqueo»). (iii) `MAX(ide)` con `UPDLOCK, HOLDLOCK` sobre
`obrparpar`, `obrparpre`, `dncpro` y `log` (paso 2 del diseño, al principio) retiene el final de esos índices hasta el COMMIT:
el escritorio, que inserta en `log` continuamente y en `obrparpar`/`obrparpre` de cualquier obra, espera mientras tanto. (iv) La
única duración medida es la de F-026: 9 sentencias, 213 ms (`progress/verificacion_F-026.md`); nada a 100, 1.000 ni 10.000
nodos. (v) Con la decisión nueva D4b (c) (filas en todos los ámbitos y versiones), una obra activa reciente tiene de media
**24 cabeceras de master (8, 9 y 11), máximo 72** (31 obras con `ide` > 2.500.000): una partida nueva son ~27 filas, 10.000
partidas ~270.000 filas y ~1.350 sentencias. No cabe en 230 s ni es razonable con esos bloqueos.
*Enmienda.* (a) El tope se expresa en **filas a escribir** (nodos + filas de `obrparpre` + líneas), no solo en nodos, con un
valor para `commit` medido, no supuesto; hasta medir, un tope de confirmación bajo (p. ej. 500 nodos) y el de 10.000 solo para
la previa. (b) Reservar el `ide` de `log` y escribir `log` **lo último**, y los `MAX(ide)` de cada tabla justo antes de su
primer `INSERT`, no al principio. (c) Requisito y test nuevos: la transacción se abandona con ROLLBACK y código propio
(`tiempo_agotado`) si supera un presupuesto de segundos por debajo de los 230 (precedente: `SIGRID_RECLAMACION_PRESUPUESTO_
SEGUNDOS`). (d) T23 mide `duracion_transaccion_ms` con un cuerpo de tamaño realista (≥ 500 nodos) antes de abrir el tope. (e)
Decir qué ve la app si el balanceador corta y la transacción termina después (reintento: `sin_cambios`, que depende del
hallazgo 1).

### Importantes

**6. El formato de `des` está mal contado: son 38 elementos, no 37, y la variante vigente lleva `0` en el campo 36.**
*Evidencia.* `formatos.md` §2 («`~D|` + 36 campos con `|` detrás (37 al partir)»), T9 («37 campos»), PR10 («todas de 37 campos
(`~D|` + 36 `|`)… 36 = `0` (todas)») y PR17 («37 campos al partir; **campo 36 vacío en todas**»): las dos mediciones se
contradicen y el texto de `formatos.md` es imposible (36 campos con `|` detrás dan 38 elementos al partir). Medido hoy: COSTE
fase 0 reciente, 11.696 de 11.696 líneas con **38 elementos** (`~D`, 36 campos y el vacío tras el último `|`) y campo 36 = `0`;
VENTA fase 0, 3.442 líneas de 38 con `0` y 2.030 de 37 (sin campo 36: 1.989 en una sola obra y el resto en obras antiguas);
desde la obra 1829881 en adelante solo se escribe la de 38. Literal de 180501 (252219): `~D|DEMOL|…|42|30|m3|||||||||0.15||8||||
||||||||||||||||0|` + `\n`. El datamart documenta lo mismo («38 en la sincronizada», `01_troceado.sql`).
*Enmienda.* `formatos.md` §2 con una línea literal de ejemplo y la frase «38 elementos al partir por `|`: `~D`, los campos 1 a
36 y una cadena vacía»; T9 y los tests con ese literal; corregir PR17. Añadir a la tabla los campos 12 (centro) y 13 (cuenta
analítica), que Sigrid rellena en el master (apartado 0.a), aunque la API los deje vacíos en 5 y 7.

**7. `dncpro.can` se redondea a `obr.decc`; la spec lo escribe sin redondear.**
*Evidencia.* R26 y `formatos.md` §3 («`can` = `canren` × factor × medición»). Medido hoy en 20.389 líneas recientes: `can` =
ROUND(`canren` × factor × medición, `decc`) en 20.124 (98,7 %); en **4.292** el redondeo cambia el valor y solo 2 guardan el
producto sin redondear. En las adjudicadas, 7.375 de 7.492: el escritorio también las recalcula (apoya D16 (a)). El datamart
publica `can` como `cantidad_total` y `ROUND(can × pre, 2)` como `importe_total` de `PLANIF_JO`; F-020 copia la cantidad al
comparativo.
*Enmienda.* R26, R27 y `formatos.md` §3: `can` = ROUND(…, `obr.decc`), mitad hacia arriba, como el campo 4 de `des`; test con un
caso en el filo.

**8. R20 rechazaría cambiar la medición de una de cada cuatro partidas de COSTE con `des`.**
*Evidencia.* R20: «SI no se lee, ENTONCES `descomposicion_no_legible`», sin definir «no se lee». En las 4.000 filas más
recientes de COSTE fase 0 con `des`, **921 (23 %)** tienen alguna línea con el campo 14 vacío (1.476 líneas; en 1.444 el campo 4
también está vacío y hay precio): son las «~95.000 líneas con el rendimiento vacío» que documenta el datamart
(`descompuestos.yaml`, F-122). En VENTA, 1.411 líneas tienen rendimiento y el campo 4 vacío. El ejemplo B (252220) pasa por R20.
*Enmienda.* Definir: una línea sin rendimiento (campo 14 vacío) o con el campo 4 vacío **se deja como está**; «no legible» es
solo un registro que no empieza por `~X|`, con menos de 17 campos o con un campo 14 que no es número ni `a x b`. Test con las
tres formas reales.

**9. Las partidas con fórmula (`obrparpar.formul`) no aparecen en la spec.**
*Evidencia.* 8.018 nodos llevan fórmula (la más frecuente, en 272 obras); casi todas son las partidas de costes proporcionales
(`m=med(0);P=prod`, `m=med(0);p=prodS`…): su `pre` de COSTE fase 0 es la venta de la obra (obra 2887972: `pre` 493.149,15 en
todas las `CP.nn`, VENTA fase 0 = 493.149,14) y su `can` el tanto por uno. (i) R14 dejaría escribir `precio` o `medicion` sobre
una partida con fórmula, que el escritorio calcula. (ii) Cambiar `can` o `pre` en VENTA (ámbito 7) deja desfasado el precio de
todos los proporcionales de COSTE hasta que alguien los recalcule (glosario §5: «si cambia la venta prevista, hay que
recalcular los proporcionales en fase 0»); el coste CP del datamart sale de ahí.
*Enmienda.* (i) `precio` sobre un nodo con `formul` ≠ `''` → fallo de nodo `partida_con_formula` (la medición sí, es el
porcentaje). (ii) Aviso `proporcionales_por_recalcular` cuando cambie el total de VENTA y la obra tenga partidas con fórmula.
(iii) Paso nuevo en T0: cambiar una medición de VENTA en el escritorio y leer el `pre` de un `CP.nn` (¿lo recalcula solo?).

**10. Las filas vacías se crean sin mirar la cabecera del ámbito destino.**
*Evidencia.* R8 valida `obrfasamb` solo del ámbito pedido; R13 crea filas en los otros dos (y, con D4b (c), en todos). 190 obras
tienen presupuesto de COSTE sin cabecera de COSTE fase 0 (PR13) y hay fases 0 cerradas (1 en COSTE, 4 en VENTA). Con D4b (c)
hay que saber además qué es «todos»: la 0728 creó filas en 5, 7 y las dos versiones de 8 y 11 que existían (apartado 0.c), no en
las fases > 0 de 3, 5 y 7, que solo tienen las partidas que cambiaron ese mes (PR6). Y el escritorio no hace eso: sus partidas
nuevas nacen con una fila en el ámbito en que se crean y las del master llegan con la siguiente versión guardada (PR6, PR23).
*Enmienda.* R13: las filas vacías se crean solo en los (ámbito, fase) con fila de `obrfasamb`; lista cerrada de ámbitos (3, 5,
7 fase 0; con D4b (c), además cada versión existente de 8, 9 y 11) y exclusión expresa de las fases > 0 de 3, 5 y 7; decir si
una cabecera `est` 2 se salta o se escribe (el master está todo cerrado: PR4), y que el aviso lo cuente. La huella nocturna del
datamart no cambia con filas sin `des` (`ingest_descompuestos_step.py`: `DATALENGTH(des) > 0`).

**11. Un `precio` suelto sobre una partida de COSTE con planificación de compras rompe el cuadre que hoy mantiene el
escritorio.**
*Evidencia.* R28 solo recalcula «cuando llegue con descomposición o cambie su descomposición». Un nodo de COSTE con solo
`precio` y líneas vivas en `dncpro` se graba tal cual. En el datamart (`descompuestos.cuadre_partida`, `PLANIF_JO`) las obras
recientes cuadran casi al 100 % (p. ej. 2645007: 1.720 CUADRA, 0 NO_CUADRA; 2759241: 789 y 0; 2796712: 699 y 0), más que el
96,6 % de PR25: el escritorio mantiene `pre` = Σ ROUND(`canren` × factor × `pre`, `decp`) (y lo actualiza al adjudicar,
glosario §19).
*Enmienda.* En `ambito` 3, si la partida tiene líneas vivas en `dncpro` y llega `precio` distinto del calculado: manda el
calculado y aviso `precio_recalculado` (lo ya decidido en D7 (c), extendido al caso sin descomposición en la petición). T0:
intentar teclear el precio de `01.01` (252219) en el escritorio y anotar qué hace.

**12. D22 congela producto, naturaleza y precio, pero F-020 copia también unidad, resumen, texto y código 2.**
*Evidencia.* `COPIA_DE_LA_NECESIDAD` (apartado del hallazgo 3) y glosario §19 («el código 2… viaja hasta el albarán»). R27 deja
cambiar `unidad`, `resumen`, `texto` y `codigo_alternativo` de una línea que ya está en ofertas y contratos: el DPC y los
documentos quedarían distintos, y el datamart agrupa compras por ese código alternativo.
*Enmienda.* T0B: cambiar el código 2 y la unidad de una línea que está en un comparativo y releer `dcopro`/`ctrpro` (¿el
escritorio propaga?). Según salga: congelar también esos campos en una línea comprometida, o aviso `linea_en_documentos` con el
recuento por tipo de documento.

**13. Categoría CD/CI/CP del datamart: depende del código de la raíz y de los intermedios que la API crea sin avisar.**
*Evidencia.* `stg/04_partidas.sql` y `categoria_partida.py`: la raíz se clasifica por **prefijo** (`CD…`, `CI…`, `CP…`),
numérica pura salvo `34` y `99` → CD, el resto → OTRO; un intermedio de código exactamente `CD`, `CI` o `CP` (sin puntos ni
espacios) manda sobre su subárbol. R9 permite crear nodos en la raíz y con cualquier código: un capítulo raíz `CIMENTACION`
sería coste indirecto; uno `ESTRUCTURA`, OTRO (fuera de los tres grandes); un `34` o `99`, fuera del coste directo.
*Enmienda.* Aviso `nodo_en_raiz` (con el código) al crear un nodo sin padre, y documentar la regla en `sigrid_api.md`; no es
validación de la API (es dato de negocio), pero quien llama tiene que verlo antes de confirmar. Añadir a R2: `codigo` sin
blancos al principio ni al final.

**14. Textos: falta validar cp1252 en todos, y `obrparpar.tex` usa CRLF.**
*Evidencia.* R2 solo exige cp1252 al `comentario` del desglose. La base es `Modern_Spanish_CI_AS` (página 1252): un carácter
fuera de ella en `resumen`, `unidad`, `texto` o en los campos de línea se guarda como `?` y R35 revertiría con
`filas_afectadas_inesperadas`, un código que no explica nada. Y en los 12.947 nodos más recientes, los 4.456 `tex` con salto de
línea usan **CRLF** (ninguno LF solo); 1.929 son NULL y 1.634 cadena vacía. El ejemplo de la spec manda `\n`.
*Enmienda.* R2: todos los textos, cp1252 (400 de validación). R11/R12: el `texto` del nodo se guarda con CRLF y se compara
normalizado; `''` y NULL son iguales al comparar (si no, cada reintento «cambia» el nodo y avisa). En `des` el salto del campo 9
es `\n` (medido) y un `\r` de la app se quita. Comparación de códigos como la base (sin distinguir mayúsculas ni blancos
finales: hay 39 códigos con minúsculas), o dos peticiones con `cd.01` y `CD.01` crearían dos nodos.

**15. Supuestos presentados como medidos.**
- PR17 «campo 36 vacío en todas» y «37 campos»: es `0` y son 38 (hallazgo 6).
- PR25 / `design.md` §9.5 «en VENTA el precio suele ser el del contrato»: es un coeficiente constante en 3 obras (hallazgo 2).
- `design.md` §9.1 «20 % adjudicado, 32 % en comparativo»: muestra de 9 obras; en el total, 64 % y 67 % (hallazgo 4).
- PR22 / `formatos.md` §1 «cierre `P;0||0|0|0|0||`… todos a 0»: `P;` es un **tipo de renglón** (título o parcial), no un cierre.
  En 3.000 filas medidas hoy hay 3.030 renglones `P;`: 149 llevan comentario («PLANTA CUBIERTA», «PLANTA SÓTANO»…) y 42 no son
  el último. Lo demás de PR22 se confirma: cabecera `n` = renglones en 3.000 de 3.000; máscara = columnas usadas con el bit 0
  siempre en 2.999; CRLF final en todas; `can` = suma en 1.500 de 1.500 (VENTA) y 1.492 de 1.500 (COSTE); comentario de hasta 64.
- `formatos.md` §3 «resto… `tex` NULL»: en las 6.065 líneas más recientes `tex` es NULL solo en 383; sin texto es `''`.
- R12/D9 (herencia) sí está bien medida y hoy se refuerza: en obras recientes, de 5.866 partidas con `ctride`, 5.865 llevan el
  del padre. Importa: el datamart lee `obrparpar.ctride` **propio, sin herencia** para el coeficiente de certificación
  (`ventas/06c_contraste.sql`) y para el IVA y la retención de la venta (`tesoreria/07_devengo_pendiente.sql`).

**16. Huecos de pruebas y de verificación manual.**
- **OBRA PRUEBA 5 no tiene líneas adjudicadas** (PR18) y solo 42 en un comparativo: `linea_comprometida` por adjudicación, el
  recuento `adjudicadas` de R26 y el recálculo de `can` en una adjudicada no se pueden verificar ahí. Hace falta decir cómo
  (adjudicar un comparativo de prueba en 180501 antes de T0B, o aceptar por escrito que solo lo cubren los unit).
- **180501 está congelada en el datamart** (`obras_congeladas_F025.csv`: código de seis dígitos): no habrá cotejo nocturno,
  como le pasó a T20 de F-026. T23 debe incluir consultas a Sigrid que repliquen lo que lee el datamart: cuadre `PLANIF_JO`
  (Σ ROUND(`pre` × factor × `canren`, 2) frente a ROUND(`obrparpre.pre`, 2), tolerancia 0,01), `fn_trocear` sobre la `des`
  escrita (T9 ya lo pide en unit) y la categoría del nodo nuevo.
- T0 no mide: fórmulas (hallazgo 9), precio tecleado sobre partida con planificación (11), edición de una línea ya copiada a
  ofertas (12), ni **guardar una versión del master después de escribir por la API** (¿el campo 36 de la copia apunta a las
  líneas creadas por la API y en su orden?), que es lo que alimenta `MASTER_PLANIF_JO` y el ABC.
- Faltan tests de: reintento tras alta de línea (hallazgo 1); líneas sin rendimiento (8); redondeo de `can` (7); carácter fuera
  de cp1252 y CRLF (14); cabecera ausente o cerrada en un ámbito destino (10); F-026 y F-023 a la vez sobre la misma obra; y una
  medida de duración con tamaño real (5). T22 no incluye ninguna previa grande.
- T20 (mutación): recordar la regla de la casa de medir supervivientes aplicándolos; los módulos puros nuevos (`presupuesto_
  textos`, `presupuesto_compras`) son justo donde un redondeo mutado sobrevive si no hay casos en el filo.

### Menores

**17. D18 se queda corta.** Además de rechazar una `des` de 5 o 7 con campo 36 ≠ 0, la spec debería decir que la API **nunca
escribe** en el campo 36 otra cosa que `0`: es el enlace que Sigrid y el datamart leen como `dncpro.ide` (apartado 0).

**18. `hora_local_de_madrid` no vive en `albaran_compra_statements`** (`design.md` §2): está definida en
`concepto_grafico_statements.py` y F-026 la importa de ahí. `decimal_de_sigrid` sí está en `planificacion_statements.py`.

**19. F-026 y F-023 solo se serializan por el applock global de `log`** (`applocks()` de F-026: `SIGRID_PLANIF_<obra>` y
`SIGRID_IDE_log`). Funciona, pero depende de un bloqueo que el hallazgo 5 pide retener menos tiempo: que F-023 tome también
`SIGRID_PLANIF_<obr.ide>` y la exclusión por obra no dependa del de `log`.

**20. El contrato de `medicion_desglose` no puede expresar renglones `P;` (títulos) ni `T;`**: sustituir un desglose existente
(R16) los pierde. Documentarlo, o admitir un renglón de solo comentario.

**21. `pos` de una línea nueva de `dncpro`** («la mayor de la partida + 64»): la numeración es del documento entero (PR26), así
que puede coincidir con la primera línea de la partida siguiente. El datamart ordena por (`pos`, `ide`) dentro de la partida y
no se rompe; el orden en el DPC del escritorio lo dirá T0B.

**22. Obra sin necesidad (`obr.dncide` 0).** R26 y R27 no dicen qué pasa: código propio (`obra_sin_necesidad`) para la fase B y
«nada que recalcular» en R26.

**23. Incoherencias entre ficheros.** `formatos.md` §3 se titula «R26-R28, fase B» pero la regla de `can` es de la fase A (R26);
T9 dice «37 campos» (hallazgo 6); R36 no devuelve las filas vacías creadas ni el `ctride`/`caaide` heredados (la app no ve qué
contrato le ha caído a la partida nueva); R33 prohíbe «escribir» `canref`, `preref`… y un alta los escribe a 0 (decir «distinto
de 0 en un alta, y nunca en una edición»).

**24. Regla de negocio que la API puede avisar** (glosario §5): «la medición a origen de una partida no puede superar la de
fase 0». Bajar `can` por debajo de lo ya ejecutado es decisión de la app, pero merece un aviso si el dato está a mano.

**25. La 0728 no es un buen precedente de R12** (apartado 0.c): `pos` + 1 y sin herencia. No hay nada que corregir allí (el
padre tampoco tenía contrato ni cuenta), pero `design.md` la cita como precedente y hace lo contrario; decirlo.

---

## 2. Opinión sobre las decisiones

**D4b (ámbitos de las filas vacías; decidido ahora (c)).** Con los datos, yo habría elegido (a): el escritorio crea la fila
solo donde se crea la partida (PR6) y las del master llegan con la siguiente versión (PR23); (c) multiplica cada partida por
~27 filas de media (hasta 75) y escribe en versiones cerradas, cuando el master 0 «es inamovible» (glosario §3). Si se mantiene
(c), que sea con las condiciones de los hallazgos 5 y 10: enumerar desde `obrfasamb`, excluir fases > 0 de 3, 5 y 7, tope por
filas y medición de la duración antes de abrirlo. Las filas a cero no cambian ninguna suma del datamart ni su huella de
versiones.

**D5b (`med` si T0 no confirma).** (a), pero con la medición de hoy el formato está prácticamente confirmado (3.000 filas:
cabecera, máscara, CRLF y suma). Lo que queda para T0 es menor: si el escritorio exige el renglón `P;` final, el largo máximo
del comentario y qué son `P;` y `T;`. Recomiendo escribir siempre la forma canónica (renglones `;0` y un `P;0||0|0|0|0||`
final) y no dejar R16 fuera salvo que T0 contradiga algo de eso.

**D6b (clave de línea).** En COSTE, `dncpro.ide`: es la clave que usa el propio Sigrid (apartado 0.a). En VENTA y CERTIFICACIÓN
no existe clave real; propongo **posición + huella** del contenido leído (de la línea, o de la `des` entera como condición
previa de la partida) en vez de posición + `codigo`: protege igual contra la línea equivocada y además contra una edición
intermedia en el escritorio. Descarto (b) y (c) (código, código + código 2: no únicos, PR24) y descarto inventar un
identificador en el campo 36.

**D7b (precio y descomposición; decidido ahora (b)).** De acuerdo, y los datos lo apoyan más de lo que decía la spec (hallazgo
2): donde no hay coeficiente el precio ya es la suma, y donde lo hay la suma sería un error. En COSTE debe seguir mandando el
calculado (hallazgo 11).

**D20 (fases).** Prefiero **(c): la fase B como feature aparte.** Argumentos: su riesgo es de otro orden (cadena de compras:
hallazgos 3, 4 y 12), tiene su propia T0B y su propia llave, y en el arnés una feature con tareas pendientes no puede pasar a
`done` y es la única activa: con (a), F-023 se queda abierta, sin poder cerrarse ni dejar sitio, hasta que se mida y apruebe la
B. Si se mantiene (a), que la spec diga cómo se cierra la fase A sin la B. Ojo: R26 (fase A) ya escribe `dncpro.can`, así que
el hallazgo 7 es de la fase A.

**D21 (quitar una línea).** **(b), o (a) solo explícito.** Una línea a cero no desaparece: sigue en el DPC, sigue contando en
`PLANIF_JO` y en `compras.necesidades.n_lineas`, y como los comparativos se crean «seleccionando las partidas» del DPC, entraría
en el siguiente comparativo como una línea de cantidad 0. Si se quiere (a), que sea por una orden expresa por línea (`quitar`)
y nunca implícita en una «sustitución entera», que además es la que rompe la idempotencia (hallazgo 1); y nunca sobre una línea
referenciada por cualquier documento (hallazgo 4).

**D22 (línea comprometida).** (a), con la definición ampliada del hallazgo 4 y con lo que mida T0B sobre unidad y código 2
(hallazgo 12). Que la medición sí cambie es correcto: el escritorio recalcula `can` también en las adjudicadas (98,4 %).

**D23 (columnas derivadas de un alta de `dncpro`).** (a): son mecánica de Sigrid. `caaide` ya tiene regla (hallazgo 3),
`cenide` = `obr.cenide`, `natide` = la del producto salvo que la app mande otra; a T0B le quedan `tipman` y `pos`. Si la cuenta
no existe para esa obra, fallo, no 0.

**Las demás.** D2 (a), siempre que se arregle el hallazgo 1. D8 (a). D9 (a): la herencia está bien medida y el `ctride` propio
es lo que lee el datamart. D10 (a), extendida a los ámbitos destino (hallazgo 10). D12 (a), con los pasos nuevos del hallazgo
16. D13 (a), con la definición del hallazgo 8. D14 (a). D16 (a), con el redondeo del hallazgo 7. D17 (a): confirmado, el campo
7 del master es `dncpro.cod2` en 2.222 de 2.223 líneas. D18 (a), más el hallazgo 17.

---

## 3. Veredicto

**Necesita v siguiente.** La estructura de la spec es buena (frontera clara con F-026 y F-029, sin `DELETE`, previa por
defecto, relectura antes del COMMIT, `med` bien descifrado), pero la v3 no se puede implementar tal como está por cinco
motivos: las altas de línea no son idempotentes (1); el precio calculado de VENTA quitaría el coeficiente en las obras que lo
llevan (2, ya reconducido por D7b (b)); la fase B escribiría una cuenta analítica sin regla y protegería mal las líneas
comprometidas (3 y 4); y el tamaño y los bloqueos de la transacción no están medidos, menos aún con D4b (c) (5). Los hallazgos
6 a 14 son correcciones concretas de formato, redondeo y validación que caben en la misma v siguiente.
