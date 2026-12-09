<!-- progress/explore_F-026.md -->
# F-026 · Medición en producción de la planificación valorada (solo lecturas)

Medido el 2026-12-01 por `POST /api/sql/read` de la API desplegada (base `ruesma`), con agregados y `TOP`; `truncated` falso en
todas. **Ninguna escritura ni previa de dominio.** Scripts en el scratchpad del spec-author, fuera del repositorio. Sin usuarios
ni nombres: solo `ide`, códigos de obra y cifras. Numeración a continuación de [`explore_F-024.md`](explore_F-024.md) (M107).
Diccionario: [`azure-apps/sigrid_tablas.md`](../../azure-apps/sigrid_tablas.md) (`obrparpre`, `obrfasamb`, `obr`, `auxobramb`,
`rob`, `roe`). Regla de lectura: `datamart-seg-anual/etl_sigrid/domain/planif.py` y `stg.fn_explotar_planif` (F-157).

«Planificadas» = filas de `obrfasamb` de fase 0, ámbitos 3 y 7, con `plafec` > 0: **147 obras** (COSTE 147, VENTA 140).

## M108 · La unidad de periodo es el mes; `obrfasamb.planif` es el número de periodos

- `obrfasamb.planif` («Planificación temporal, periodo») **no es una unidad, es cuántos periodos** tiene la planificación: valores
  de 2 a 39 en fase 0 (media 15) y una anomalía, 311219 (obra 180902, sin cadenas). Con `plafec` = 0 vale 0 (390 de 537 COSTE).
- El nº de posiciones de `obrparpre.planif` **coincide con `obrfasamb.planif`** en 86.505 partidas de COSTE (127 obras) y 89.687
  de VENTA (133). Distinto: 69 / 698 con más posiciones (3 / 6 obras) y 5.963 / 13.450 con menos (72 / 113 obras; cadenas de
  antes de alargar o acortar la planificación). Sigrid **no reescribe** las partidas al cambiar el nº de periodos.
- No hay unidad de periodo configurable en uso: `placap`, `plapar` y `plamed` son 0, 1 o 2 (opciones de pantalla), `auxobrcin.planif`
  0 en las 4 filas, `obramb.planif` 0 en todas, `obr.tipcalpla` 0 en las 927 obras. El datamart (validado al céntimo) ancla la
  posición 1 en el **mes** de `plafec` (`date_trunc('month')`): `plafec` es día 1 en 117 de 147 y otro día en 30 (p. ej. 20260929).
- `auxobramb`: 3 = `COS` «COSTE», 7 = `PROD` «VENTA» (5 `VEN` es «CERTIFICACION»). `auxobramb.planif` («De planificación coste»)
  vale 1 solo en EST y COS, pero VENTA se planifica igual (140 obras).

## M109 · COSTE y VENTA tienen cada uno su `plafec` y su nº de periodos

Una fila de `obrfasamb` por (obra, ámbito, fase); ninguna duplicada en fase 0. De 144 obras con alguna de las dos: **133 iguales**
en `plafec` y periodos, 5 con distinto nº de periodos, 2 con distinto `plafec`, 4 con los dos distintos (0456, 0502, 0531 y 0727
tienen COSTE y no VENTA). La 0727 (`obr.ide` 2821534) tiene COSTE planificada (21 periodos desde 20260929) y VENTA sin crear.

## M110 · Formato que escribe Sigrid

Muestra aleatoria de 5.000 cadenas con algún valor > 0 (fase 0, ámbitos 3 y 7) y agregados sobre todas (196.372):
- **Punto decimal**, nunca coma (0 con coma en 196.372); sin espacios, sin exponente, sin posiciones vacías (`||`, `|` inicial o
  final: 0). Longitud máxima 419 caracteres.
- **Hasta 8 decimales, sin ceros a la derecha**: `0`, `1`, `0.5`, `0.03571429` (= 0,75/21 redondeado a 8). Decimales por valor:
  0 → 81.517; 1-7 → 7.248; 8 → 7.742; ninguno con más de 8 ni acabado en `0` tras el punto.
- **Ceros antes del primer movimiento**; **acumulado repetido en los meses intermedios sin movimiento** (1.199 de 5.000); **ceros
  después del último movimiento** (3.676 de 5.000; repetido hasta el final, solo 27). Ej. de la 0726 (creada el 2026-11-30):
  `0|0|…|0|0.5|1|0` (22 posiciones).
- **El último positivo es 1** en 4.902 de 5.000 (98 %); 98 distintos de 1 (parciales como 0,0357 o algo más de 1, p. ej.
  1,00002297); 223 con algún valor > 1; 20 + 16 de las 196.372 con signo negativo.
- 50 de 5.000 tienen un 0 entre positivos (`0.33|0.33|0|1`): la regla del datamart lo lee como **0 literal** («estorno»).
- 292 de 5.000 bajan entre positivos (meses negativos).

## M111 · Qué guarda Sigrid y qué más cambia al planificar

- **Solo `obrparpre.planif` (texto, tipo `text`) y la cabecera `obrfasamb.plafec` / `planif`.** No hay totales derivados en uso:
  `rob.plaproimp`, `plaresimp` y `plafecult` a 0 en las 77 filas de `rob`; `roe` vacía (`fecultpla`, `imppropla`);
  `obrparauxfas.planif` y `ppoest.planif` vacías; `obr.blofaspla` y `obr.tipcalpla` a 0 en las 927 obras.
- **`dbo.log` no anota la edición de la rejilla.** Solo las acciones de proceso, `ope 6`, `tab con`, `tip 42`, `cod` de la obra,
  texto `Acción : <nombre>` (desde 2025): «Copiar precios de la fase 0» 5.201, «Desplazar Planificación temporal» 1.397,
  «Consolidar lo realizado en la planificación temporal» 1.326, «Copiar Planificación temporal» 812, «Calcular Planificación de
  Proporcionales» 551, «Crear Planificación temporal» 473 (+134 con `est` 2), «Eliminar Planificación temporal» 281. En noviembre de
  2026 ningún `tab` distinto de `con` o vacío menciona `obr*`.
- **No se puede ver directamente qué toca la rejilla al guardar**: `obrparpre` y `obrfasamb` no tienen `tiemod` ni sello. Lo
  observable es coherente con «solo `planif`». Se propone comprobarlo en la 0404 (T0, manual).
- «Crear Planificación temporal» deja una cadena en **todas** las partidas del ámbito (0726: 1.551 de 1.551 en COSTE y VENTA, 22
  posiciones), en ceros o con reparto.

## M112 · Partidas, capítulos e importe 0 en las obras planificadas

- Partidas (`obrparpar.tip` 1) con fila de fase 0: COSTE 118.402 (26.015 sin `planif`, NULL o vacío), VENTA 114.029 (10.384). Una
  partida puede **no tener fila** en un ámbito: la 0727 tiene 1.095 en COSTE y 1.008 en VENTA. F-026 no crea filas (F-023).
- Capítulos (`tip` 0) con fila: 1.175 / 1.226, casi todos sin `planif` (35 con reparto, importe 0). Sigrid no planifica capítulos
  en uso (`placap` 0).
- **Importe 0** (`can` o `pre` 0): 36.090 partidas de COSTE, y **15.222 tienen reparto** (VENTA 31.803 y 15.555): Sigrid admite %
  sobre una partida de importe 0. Importe negativo: 491 / 1.712 (deducciones; p. ej. `pre` −75.245 en la 0726).
- `obrparpre.tipdes` 0 en todas; `impcoe` 0 o NULL en toda la fase 0 de 3 y 7 (sin coeficientes): el total de la partida es
  `ROUND(can · ROUND(pre, obr.decp), obr.deci)`, la fórmula del datamart (`06_presupuesto.sql`). `decp`/`deci`: 2/2 en 142 obras,
  3/2 en 4, 4/2 en 1.

## M113 · Fase cerrada, bloqueo y estado

- `obrfasamb.est` 2 = fase cerrada (en fases 1-3, 580 de las 581 con `est` 2 tienen `feccie`). En fase 0: 1 fila de COSTE y 4 de VENTA
  con `est` 2 (0421, 0443, 0453, 0512 sin planificación; 0655 con 20 periodos). `act` 0: 96 COSTE y 1 VENTA, ninguna con `plafec`.
  `feccie` > 0 con `est` 0 en 76 filas de fase 0 (residuo de cierres; no bloquea).
- `obr.blofaspla` («Bloqueada fase planif temporal») vale 0 en las 927 obras: **nunca se ha usado**; su significado exacto no se ve.
- Obras planificadas por estado (`conest`): CER 92, ECU 48, RED 3, TER 2, EST 1, REP 1. Ninguna de baja.

## M114 · Identificar la partida y tamaño

- 30 de las 147 obras planificadas tienen **códigos de partida repetidos** (458 códigos, 924 partidas de 123.789; 4 sin código):
  por código, la partida es ambigua en una de cada cinco obras (F-017). `obrparpar.ide` es único.
- Por obra planificada: hasta **3.361 partidas** (media 846) y **39 periodos** (media 15); como mucho 90.747 celdas.
- La 0404 (obra de prueba, `obr.ide` 828942) **no tiene planificación creada** (`plafec` 0 en COSTE y VENTA; 497 / 343 partidas).

## Conclusiones para la spec

1. Escribir `obrparpre.planif` con **exactamente `obrfasamb.planif` posiciones**, mes 1 = mes de `plafec`, en el formato de M110.
2. Ningún total ni otra tabla que mantener (M111), salvo lo que diga T0; el `log` es una decisión (Sigrid no anota la rejilla).
3. (v1) La planificación debía existir. **Superado el 2026-12-02 por D4 (b)**: la API la crea o la alarga (M115, T0).
4. Fase con `est` ≠ 0 o `act` ≠ 1: rechazo. `blofaspla` ≠ 0: rechazo prudente (sin casos).
5. Partida por `obrparpar.ide` (M114); `tip` 1 y con fila en el ámbito.
6. El total para convertir importes: `ROUND(can · ROUND(pre, decp), deci)` (M112).

## M115 · Crear, alargar y desplazar en Sigrid: lo que se ve sin escribir (2026-12-02, tras las decisiones del humano)

- **La fila de `obrfasamb` de fase 0 existe antes de planificar:** se da de alta con el presupuesto, junto a las de los demás
  ámbitos (`ide` contiguos: 0727 → 30500 VENTA, 30501 CERTIFICACION, 30502 COSTE; las del master 30503-30505). «Crear
  Planificación temporal» **la actualiza**: en 0713, 0726 y 0727 solo tienen `plafec` (día 1: 20260101, 20261001; o 20260929) y
  `planif` (19, 22, 21); `fec` 0, `empide` 0, `placap` 0, `plapar` 0 o 1, `plamed` 0. La 0727 tiene VENTA con fila y sin crear.
- **Sin fila:** 190 obras con presupuesto de COSTE en fase 0 no tienen fila de `obrfasamb` de COSTE fase 0 (168 EST, 17 CER, 3 ECU
  —0701 a 0717—, 2 PAR); de VENTA, 2. Esa fila lleva `oriamb`/`orifas` (de dónde salió el presupuesto: 8/1 en la 0726, 2/0 en la
  0713): es estructura, no planificación.
- **«Crear» se niega si ya hay planificación en alguna partida** (`log` `est` 2, `err` «Ya hay planificación en alguna de las
  partidas. No se puede crear.»: 134 veces) y deja cadena en todas las partidas (M111). `est` 1 = hecho, 2 = rechazado.
- **Ninguna partida tiene reparto con la cabecera sin crear** (`plafec` o `planif` ≤ 0): 0 obras, 0 partidas, en 3 y 7.
- **Cadenas más cortas que `planif` son normales:** en 181001 (16 periodos) hay cadenas de 1 a 16 posiciones, y en 221101 (13) de
  1, 2, 4 y 13; muchas acaban en su último movimiento sin ceros (`1`). Sigrid no las reescribe al alargar (M108): una cadena corta
  se lee igual (la regla del datamart arrastra el último positivo).
- **El texto del `log` no lleva parámetros** («Acción : Desplazar Planificación temporal», 41 caracteres): no dice cuántos meses ni
  en qué ámbito. Qué hace «Desplazar» con `plafec` y con las cadenas **no se puede medir leyendo**: las fases cerradas con
  planificación (78 filas en 25 obras) son copias de otra época, replanificadas, y no permiten comparar. Se mide en T0.
- **Acumulados fuera de lo que lee el datamart, en Sigrid:** cadenas con signo negativo 20 (COSTE) y 16 (VENTA) de 167.477 con
  reparto (0,02 %); con algún valor > 2,5, unas 349 y 63 (aprox., por patrón de texto). La UI los admite.

## T0 · Consultas para ver qué escribe el escritorio (0404, `obr.ide` 828942, solo `sql/read`)

Cuatro pasos del humano en el escritorio, sobre COSTE fase 0 de la 0404, anotando la hora y los parámetros de cada uno:
(1) **crear** la planificación temporal; (2) cambiar el reparto de **una partida** en la rejilla; (3) **alargarla** (más periodos al
final); (4) **desplazarla** o adelantar su fecha de inicio (si el escritorio lo permite, al menos un mes antes). El agente lanza
T0-a a T0-d **antes del paso 1 y después de cada paso** (T0-d se guarda entero, fuera del repositorio, para comparar partida a
partida). Resultado como M116. Si algo contradice la spec (otra tabla, cadenas que no se desplazan, otro `plafec`), PARAR.

```sql
-- T0-a · cabecera (todas las fases y ámbitos, para ver si cambia algo más que COSTE fase 0)
SELECT ide, fas, amb, act, est, feccie, plafec, planif, placap, plapar, plamed, fec, empide, oriamb, orifas FROM dbo.obrfasamb WHERE obride = ? ORDER BY fas, amb
-- T0-b · cadenas por ámbito y fase (recuento, con reparto) y huellas de planif y de can·pre
SELECT amb, fas, COUNT(*) AS filas, SUM(CASE WHEN planif IS NULL OR DATALENGTH(planif) = 0 THEN 1 ELSE 0 END) AS sin_planif,
       SUM(CASE WHEN CAST(planif AS varchar(max)) LIKE '%[1-9]%' THEN 1 ELSE 0 END) AS con_reparto,
       SUM(CAST(CHECKSUM(CAST(planif AS varchar(max))) AS bigint)) AS huella_planif, SUM(can * pre) AS huella_importe
FROM dbo.obrparpre WHERE obride = ? GROUP BY amb, fas ORDER BY amb, fas
-- T0-c · log de la obra desde hoy
SELECT ide, ope, tab, tip, cod, est, fec, hor, CAST(tex AS varchar(300)) AS tex, CAST(err AS varchar(300)) AS err FROM dbo.log
WHERE fec >= ? AND (cod = '0404' OR tab LIKE 'obr%') ORDER BY ide
-- T0-d · cadena de cada fila de COSTE fase 0 (518 filas hoy, partidas y capítulos)
SELECT ide, paride, CAST(planif AS varchar(max)) AS planif FROM dbo.obrparpre WHERE obride = ? AND amb = 3 AND fas = 0 ORDER BY paride
```

Parámetros: `[828942]`, `[828942]`, `[<AAAAMMDD de hoy>]` y `[828942]`. Comprobadas contra producción (solo lectura) el 2026-12-02, las cuatro.

## M116 · T0 en OBRA PRUEBA 5 (180501, `obr.ide` 1263034, COSTE fase 0), paso 1: editar (2026-12-09)

Hecho por el humano en el escritorio, 17:45-17:48; medido por el líder solo con `sql/read` (las mismas consultas T0-a a T0-d,
fotos fuera del repositorio). Antes, a las 17:36, negocio creó la fase 6 (ámbitos 3, 5 y 7, copia de la 5, sin planificación):
ajeno a la prueba y descontado.

**Qué escribe Sigrid al editar el reparto en la rejilla:** solo `obrparpre.planif` de la partida tocada (11.01, 11.02 y 11.03:
una cadena por guardado). Nada más: cabecera `obrfasamb` (sigue `plafec` 20260601, `planif` 8), las otras 182 cadenas, VENTA,
importes, `obr.blofaspla` y `log` (0 filas) igual. Confirma M111.

| Partida | Antes | Después |
|---|---|---|
| 11.01 | `0\|0\|0\|0.49999998\|0.5\|1\|0\|0` | `0\|0\|0\|0.25\|0.12\|0.9\|1` (1.er guardado, 7 posiciones) → `0\|0\|0\|0.25\|0\|0.12\|0.5\|1` |
| 11.02 | `0\|0\|0\|1\|0\|0\|0\|0` | `0.01\|0.1\|0.25\|0.9\|0\|0\|0\|1` |
| 11.03 | `0\|0\|0\|0.0999999\|0.5\|1` | `0\|0\|0.05\|0.0999999\|0.5\|1` (sigue con 6 posiciones) |

**Cómo lo lee Sigrid** (capturas del humano de la rejilla «por mes» y «a origen»; importes del capítulo 11 recalculados a mano
con 11.01 a 11.05, cuadran al céntimo en los 8 meses):

1. La cadena es **% acumulado a origen en tanto por uno**, la teclee el usuario por mes o a origen (el escritorio deja elegir y
   convierte; lo que guarda es siempre el acumulado).
2. Un **0 intermedio** (con un valor > 0 detrás) es **0 % a origen literal**, no «sin dato»: octubre a origen del capítulo 11 es
   19.280,82 (solo 11.03 al 50 % y 11.04 al 1,1 %), y el mes sale **negativo** «por mes» (−54.409,65). La rejilla pinta ese 0
   como celda vacía: es una trampa para el usuario.
3. Un **0 final** (sin nada > 0 detrás) y las **posiciones que faltan** en una cadena corta repiten el último valor: 11.05
   (`…|1|0`) cuenta 100 % en enero y 11.03 (6 posiciones) cuenta 100 % en diciembre y enero.
4. **Sigrid no valida** que el acumulado no baje: 11.01 graba 25 % → 0 → 12 % y lo enseña tal cual.
5. Sigrid no siempre escribe N posiciones: a veces recorta la cola (7 de 8) y deja intactas las cadenas cortas.

**Contra la spec v5: no hay contradicción.** R17 (repetir A(k) en los meses intermedios sin movimiento y `0` al final) da la
misma lectura en Sigrid que la cadena de Sigrid (2 y 3); R16 (no rechazar acumulados que bajan) coincide con 4; las reglas
`cero_tras_positivo`/`negativo` del datamart leen igual que Sigrid (0 intermedio = 0; 0 final = último positivo); R11c deja
intactas las cadenas cortas, que Sigrid ya lee bien (3). Escribir siempre N posiciones (R17) no cambia la lectura (5).

**Paso 2, alargar (17:58):** el humano añadió un periodo al final. Solo cambia `obrfasamb.planif` de COSTE fase 0 (ide 9171):
8 → 9; `plafec` sigue 20260601. Ninguna cadena cambia (ni las de 8 posiciones ni las cortas), VENTA fase 0 sigue con 8
periodos (cada ámbito lleva su cabecera), `log` vacío. Coincide con R11c.

**Paso 3, cambiar el inicio (18:20):** se pidió adelantar a mayo de 2026, pero el escritorio grabó `plafec` 20260601 →
**20260701** (un mes **más tarde**); `planif` sigue 9. **Ninguna cadena cambia** (las 64 con reparto, las 112 en ceros y las 9
vacías, idénticas), VENTA fase 0 igual, `log` vacío. Las cadenas son posicionales respecto a `plafec`, así que cambiar el inicio
en el escritorio **desplaza toda la planificación** en el calendario (cada reparto cae un mes más tarde): es «desplazar», no
«ampliar por delante».

**Contradicción con la spec v5 (PARAR):** R11d supone que el escritorio, al mover el inicio, desplaza las cadenas para que cada
valor siga en su mes. No lo hace. R11d sigue siendo la única forma de adelantar sin mover el reparto de las partidas no enviadas
(D2 (a)), pero ya no «imita lo medido»: es una decisión del humano. **Paso 3 bis (18:32):** el humano adelanta el inicio: `plafec` 20260701 → **20260401**, `planif` 9, **ninguna cadena cambia**.
Confirmado en los dos sentidos (el humano: «las fases no se mueven, solo cambia la fecha de inicio y eso hace que se adelante o
atrase toda la plani»). Preguntado a `datamart-arnes` cómo lo lee el datamart.

**Respuesta de `datamart-arnes` (2026-12-09, sobre su código; lo medido de cambiar el inicio es solo nuestro M116):** la
posición k es el mes `plafec` + (k−1), recalculado en cada construcción (`stg/09_plan_mensual_fase0.sql`; con dos filas de
cabecera, la de `ide` mayor); no guardan histórico de `planif` ni de `plafec` (foto del día), así que nunca vieron si algún
proceso reescribe cadenas al cambiar el inicio. No leen N: leen la cadena entera. Con R11d (adelantar `plafec` d meses y d «0|»
delante) su lectura sale idéntica mes a mes. Abierto: si la pantalla de Sigrid corta en N (R11d sube N a N+d, así que no
afecta); si la planificación de compras (`dncpro`) toca `planif` (no medido). 180501, por tener seis dígitos, se congela en el
datamart (F-025): solo se reconstruye el fin de semana.

## M117 · T0b en OBRA PRUEBA 5: desplazar una partida en el escritorio (2026-12-09, 19:34)

Cabecera COSTE fase 0 al empezar: `plafec` 20260401, `planif` 9. El humano desplaza la partida 11.01 un mes más tarde. Sigrid
reescribe **solo su cadena**, poniendo un `0|` delante (`0|0|0|0.25|0|0.12|0.5|1` → `0|0|0|0|0.25|0|0.12|0.5|1`, de 8 a 9
posiciones = N). Cabecera, las otras 184 cadenas, VENTA e importes igual; `log` vacío. Coincide con R11g hacia adelante.

**Sigrid no tiene «desplazar capítulo»** (el humano): se hace a mano partida a partida, moviendo sus %. El paso B (capítulo atrás)
no se hace: no hay operación del escritorio que medir. Mover un paquete hacia atrás (quitar `0` de delante) y el caso límite de
una partida con valor en la posición 1 quedan definidos solo por la spec v6 (R11d + R11g) y por el oráculo de lectura. T0b hecha.
