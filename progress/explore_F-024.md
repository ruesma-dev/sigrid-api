<!-- progress/explore_F-024.md -->
# F-024 · Qué escribe «Validar comparativo» al lanzar las firmas (solo lecturas)

Medido el 2026-11-26 por `POST /api/sql/read` de la API desplegada (base `ruesma`), con agregados y `TOP`; `truncated` falso en
todas y ninguna cortada por el balanceador. **Ninguna escritura ni previa de dominio.** Sin spec todavía: solo mediciones para
decidir si se puede replicar el proceso. Sin nombres de personas, usuarios ni CIF: las comparaciones de usuario se hicieron dentro
de la consulta (`usu` = `usu`) y aquí solo salen sus recuentos. Parte de M87-M90 de [`explore_F-020.md`](explore_F-020.md); la
numeración sigue a M98. Diccionario: [`azure-apps/sigrid_tablas.md`](../../azure-apps/sigrid_tablas.md) (`confir`, `deffir`,
`conpro`, `rac`, `log`, `avienv`, `usu`, `usuemp`).

Comparativos validados hace poco usados como casos (todos `emp 1`): `0729.0_0002` (con 2881776, `rac` 2657028), `0729.0_0001`
(2881566), `0697.0_0070` (2865170), `0697.0_0074` (2881500), `0730.0_0004` (2879251) y, de instalaciones, `COMINST26/0064`
(2877788) y `COMINST26/0065` (2878282).

**Lo principal:** validar es un proceso genérico de Sigrid (`conpro` + programa `comp_docs`) que **cambia `con.est`, deja una
fila de `rac` y un `log ope 5`, escribe sus incidencias en `con.tex` y crea un bloque de `confir`** (una fila por rol de la
definición `deffir`, con la oferta propuesta y su base). La firma del que valida es **otro paso**, casi siempre segundos después.
No hay contador de bloques ni avisos en tablas: `idbloque` es el `ide` de la primera fila del bloque.

## M99 · Los procesos y sus comprobaciones (`conpro`)

| ide | Proceso | `est` → `est2` | Programa | `javvar` (comprobaciones) |
|---|---|---|---|---|
| 1170 | Validar comparativo | 1 → 2 | `comp_docs` | `chq_cab_obra=2; chq_can_dco_vs_com=2; chq_lin_com_nat=1; chq_dnc=1; chq_com_dco_est=1; com_dco_est=3; chq_com_linofe_nat=1; chq_com_linofe_par=1; grabar_inci_en_tex=true` |
| 1676 | Aprobar Jefe Obra (instalaciones) | 100 → 101 | `comp_docs` | `chq_cab_obra=1; chq_sin_lineas=1; chq_lin_com_nat=1; chq_dnc=1; chq_com_linofe_nat=1; grabar_inci_en_tex=true` |
| 1622 | Oferta recibida | 1 → 3 (`tip 12`) | `Comp_Docs` | `chq_cabccvsobra=1; chq_lin_obra=1; chq_cenana_esdeobr=1; chq_lin_partida=1; chq_lin_todas_com=1; chq_lin_naturaleza=1; chq_coherencia_empresa_lin=0` |
| 639 / 1687 | CANCELACIÓN FIRMAS (5 → 1 / 5 → 100) | | `profircancela` | — |

- `perniv` (roles que pueden ejecutar): 1170 `JEFO,DCOMPRAS,COM,ADM,JGJO,DCOM`; 1676 `JEFO,DCOMPRAS,DCOM,ADM`; 639 `DIRGEN,ADM,DCOMPRAS,DCOM,COS`.
- `diajson`, `impcom`, `ijav`, `javdes`, `roldes` vacíos; `nodesa` 0 (se puede deshacer). El resto de procesos `tip 46` y `12`
  no tienen programa (`jav` vacío): solo cambian el estado.
- Los de UTE repiten el circuito con `empstr` `25,27` (1662, 11 → 21) y `31` (1703, 11 → 111).

## M100 · El bloque de `confir` que crea la validación

Filas de los siete casos (23 filas, siete bloques): una por rol de la definición, **todas en el mismo instante y con `ide`
seguidos**.

| Columna | Valor | De dónde sale |
|---|---|---|
| `conide` | el comparativo | — |
| `cod` | `COMVAL` (o `COAVAL`, M106) | `deffir.cod` |
| `rol`, `pun` | `JEFO` 2, `JG` 3, `DCOM` 6; instalaciones `JEFO` 1, `JEFINST` 2, `JG` 3, `DCOM` 7 | `deffir.roles` («ROL(peso)», separados por comas) |
| `puntot` | 6; instalaciones 7 | `deffir.puntot` |
| `estfin` | 5 | `deffir.estfin` |
| `amb` | −1 | fijo (todas las de 2025-2026) |
| `fas`, `ord`, `tipint`, `noenvcor` | 0 | `deffir` (`ord`, `tipint`, `noenvcor` 0) |
| `docide` | la **oferta propuesta** (`dco.ide`) | elegida al validar (M107) |
| `totimp` | su base | `dco.totbas` de `docide`: 7.019 de 7.437 filas de 2026 (94 %) |
| `propu` | `<entcod> - <cod de la oferta> - <nombre del ente>`, cortado a 64 | `dco.entcod`, `con.cod` de la oferta y `con.res` del ente: 7.298 de 7.437 exacto (98 %); con el patrón, 7.352 |
| `idbloque` | el `ide` de la **primera fila del bloque** | 24.352 de 24.352 bloques; `ide` seguidos en 24.351 |
| `usu`, `fec`, `hor`, `fir`, `firok`, `est`, `tipfir`, `tex` | vacíos o 0 al crear | se rellenan al firmar (M102) |
| `fecdes`, `hordes`, `fechas`, `horhas` | 0 | — |

- **Definición elegida (`deffir`):** el `cod` del proceso y la fila cuyo `estini` contiene el estado al que se llega: `COMVAL`/
  `COAVAL` ide 7/8 (`JEFO(2),JG(3),DCOM(6)`, `estini` `2,3,4`, `estfin` 5) para 2; ide 15/16 (`JEFO(1), JEFINST(2), JG(3), DCOM(7)`,
  `estini` `101,103,104,102`) para 101. `impmin`/`impmax` 0, `fil`/`filxjs` vacíos, `contip` 0: ninguna condición por importe.
- **Numeración:** `confir.ide` y `idbloque` salen del mismo `MAX(ide)` + 1 de `confir` (máximo `ide` 73.345, máximo `idbloque`
  73.343, primera fila del último bloque). **No hay contador aparte.**
- 75 filas de 2026 con `docide` 0 (bloques sin propuesta).

## M101 · Deshacer y cancelar

- **«DESHACER proceso (Validar comparativo)»** (`log ope 30`, 73 desde octubre): `con.est` vuelve a 1, **la fila de `rac` 1170
  desaparece** (0721.0_0045: un `log` «Validar comparativo», 0 `rac`), y **el bloque de `confir` se queda**, con sus firmas. La
  siguiente validación crea un bloque nuevo (0727.0_0005: tres bloques; el vigente es el de mayor `idbloque`).
- **«CANCELACIÓN FIRMAS»** (639, 5 → 1, programa `profircancela`): el bloque se queda con `pun` −1 en todas sus filas y `totimp` 0
  (0727.0_0011, bloque 72326), y deja `rac` (639, 5, 1). No se ve si toca algo más.

## M102 · La firma del que valida y el `log`

- Secuencia de los casos: `log ope 5` «Validar comparativo» (o «Aprobar Jefe Obra») → `log ope 24` «` : Firma : FIRMA DIGITAL`»
  del **mismo usuario** 14 a 52 s después → la fila del primer rol (`JEFO`) pasa a `usu`, `fec`, `hor`, `fir` 1, `est` 2, `tipfir`
  1 (y a veces `tex`). `firok` 1 solo en la firma que completa el circuito (la de `DCOM`).
- Noviembre (201 validaciones, 1170 y 1676): la primera fila firmada en 169, **por el validador en 167**, en 60 s en 128 y en 5 min
  en 156. **La firma no es automática**: es un acto aparte del validador, que casi siempre la hace en seguida.
- Las firmas siguientes disparan el proceso del siguiente estado: tras la de `JG`, «Proceso ejecutado (Aprobación Jefe Grupo)»
  (2 → 3) del mismo usuario segundos antes o después; tras la de `DCOM`, «Adjudicacion compras» (3 → 5).
- `log` de la oferta: nada al validar (solo sus «Oferta recibida» previas). Las horas de `log` y `rac` no siempre siguen el orden de
  `ide` (0727.0_0011: `rac` 2654860 con hora anterior a la de 2654858).

## M103 · Incidencias en `con.tex` y qué bloquea

- Con `grabar_inci_en_tex=true`, `comp_docs` **añade a `con.tex` del comparativo** una línea por incidencia, `dd/mm/aaaa
  hh:mm:ss<TAB><texto>`, **también cuando la validación no sale**. Es un `UPDATE` de `con.tex`. 860 de 1.654 comparativos con
  texto desde 2025 llevan líneas así.
- Plantillas medidas (líneas): «En la Oferta `OC…` la cantidad del Producto `…` (x) no es la misma que en el comparativo (y)» 3.067;
  «La Oferta `OC…` no se encuentra en estado Recibida» 1.008; «DPC de la línea del comparativo sin naturaleza: n» 118; «Oferta:
  `OC…` - Producto: … Sin naturaleza» 16 y «… Sin partida» 5.
- Frente a la validación (`rac` 1170/1676 en los 10 s siguientes = el mismo intento): **cantidad** sola, 549 en el mismo intento
  (aviso: nivel 2); **no recibida**, 0 de 385 en el mismo intento (bloquea); **naturaleza** sola, 2 de 39 (bloquea casi siempre);
  **partida**, 0. Lectura: nivel 1 = bloquea, 2 = avisa; `chq_cab_obra=2` y `chq_dnc=1` no dejaron ninguna línea medible.

## M104 · Otras tablas en ese momento

- `rac`: una fila por validación (1170, `est1` 1, `est2` 2, `usu`, `fec`, `hor`; `asiide`, `dogide`, `conaccide`, `fir`, `nodesa`,
  `datpro` 0; `tex` vacío; `res` «Validar comparativo»). 199 en noviembre.
- `con` del comparativo: `est` 1 → 2 y `tex` (M103); **`tiemod` no cambia** (sigue en la última edición, antes de validar); `ico`
  igual. `com`: igual (`feccon`, `fecent`, `feclim`, `ppoide`, `tipsub` 0 en los casos). Ofertas (`con`, `dco`, `comprv`): igual.
- **Avisos y correos:** `avienv` con `contip 46` 197 en todo 2026 (frente a ~2.400 validaciones); `cor` 0 en noviembre; `logfirdoc`
  0 en 2026; `blo` vacía. Si Sigrid avisa por correo a los firmantes (`noenvcor` 0), no deja rastro en la base.

## M105 · Quién firma cada rol

- `confir` **no asigna personas**: cada fila es un rol y la firma quien lo tenga. Firmas de 2026: `JEFO` 2.303 (38 personas),
  `JG` 2.208 (14), `DCOM` 2.180 (4), `JEFINST` 51 (3); **el firmante tiene el rol en `usuemp.rol` (`emp 1`) y en `usu.rol` en el 100 %**.
- `JEFO`: el firmante es el jefe de la obra (`usu.codemp` = `con.cod` de `obr.empide`) en 2.034 de 2.303 (88 %); `JG` solo 75.
  En los técnicos de la obra (`obrtecint`) no se encontró a ninguno por código. Si Sigrid filtra por obra (`usu.obr`,
  `usuemp.obr`) no se ve leyendo.

## M106 · `COMVAL` frente a `COAVAL`

- Las dos definiciones son iguales salvo `tex` (las de instalaciones y UTE lo llevan). En 2026, 237 comparativos con `COAVAL` (24
  obras) y 2.016 con `COMVAL` (46 obras); ~10 % de los bloques cada mes desde 2025.
- No lo explica la serie, el importe (`COAVAL` casi siempre < 50.000 €, pero `COMVAL` también), el ente (`prv`/`ref`), `cocide` ni
  `tipgar`. `COAVAL` pasa más por «Rechazado por Dirección Compras» (30 de 237 frente a 43 de 2.016). Instalaciones usa `COAVAL` con
  `puntot` 6 en 19 bloques. Cómo elige Sigrid la definición no se ve leyendo.

## M107 · La oferta propuesta y el estado de las ofertas al validar

- Bloques de 2026 (2.461): `docide` es la oferta **más barata** no ficticia con base > 0 en 2.147 (87 %), la segunda en 166, otra
  en 52; un ficticio en 4; ninguna de las ofertas del comparativo en 96. **La elige el que valida** (no hay regla).
- Hoy esa oferta está en ADEF en 2.069 y en REB en 169: ADEF se pone **después de adjudicar** (M96 de F-020); al validar, la
  propuesta está en REB.
- Estado de las ofertas en el momento de validar (último `rac` anterior), noviembre: REB 677; PDT 5 (en 4 comparativos); sin
  `rac` previo 33, la mayoría dadas de alta después de validar. Que 5 PDT pasaran choca con M103 (no recibida bloquea): la regla
  exacta de `chq_com_dco_est` no se ve leyendo.

## Se puede replicar con lo medido

1. Cambiar `con.est` del comparativo 1 → 2 (instalaciones 100 → 101), con la fila de `rac` y el `log ope 5` «Validar comparativo»
   (o «Aprobar Jefe Obra») del proceso (M99, M104).
2. Elegir la definición de firmas por estado de llegada (`deffir.estini`) y crear el bloque: una fila por rol con `cod`, `rol`,
   `pun`, `puntot`, `estfin` de `deffir`, `amb` −1, el resto a 0, `idbloque` = `ide` de la primera fila, `MAX(ide)` + 1 bajo
   applock (M100).
3. `docide`, `totimp` (`dco.totbas`) y `propu` (`<entcod> - <cod de la oferta> - <nombre del ente>`, 64) de la oferta propuesta
   que mande la app (M100, M107).
4. Las comprobaciones que tienen texto medido: ofertas recibidas, naturaleza de las líneas y de las ofertas, partida de las
   ofertas, cantidades de oferta frente a comparativo como aviso (M103). La mayoría ya las hace F-020 al dar de alta.
5. La firma del validador como paso aparte y opcional: fila del primer rol con `usu`, `fec`, `hor`, `fir` 1, `est` 2, `tipfir` 1 y
   `log ope 24` «` : Firma : FIRMA DIGITAL`» (M102).
6. Deshacer no hace falta replicarlo: se hace en el escritorio, que borra el `rac` y deja el bloque (M101).

## No se ve leyendo: preguntas para quien administra Sigrid

1. ¿Qué hace exactamente `chq_cab_obra=2` en «Validar comparativo» y qué compara?
2. ¿Qué comprueba `chq_dnc=1`?
3. ¿`chq_com_dco_est=1` con `com_dco_est=3` exige que **todas** las ofertas estén en REB, o solo la propuesta? (Hubo validaciones con ofertas en PDT.)
4. ¿Los niveles de `chq_*` son 1 = bloquea y 2 = avisa?
5. ¿Cómo elige Sigrid entre `COMVAL` y `COAVAL` (o lo elige el usuario en un diálogo)?
6. ¿La oferta propuesta (`confir.docide`) se elige en un diálogo de `comp_docs`? ¿Puede quedar vacía a propósito?
7. ¿`propu` se compone siempre como `<cod ente> - <cod oferta> - <nombre>` cortado a 64, o es editable?
8. ¿«Validar comparativo» envía correos a los firmantes? ¿Desde dónde y a quién, si no queda rastro en la base?
9. ¿Una fila de rol la puede firmar cualquier usuario con ese rol, o solo el de la obra (`usu.obr`, jefe de obra, jefe de grupo)?
10. ¿La firma del que valida la lanza `comp_docs` (un diálogo al terminar) o es una acción aparte del usuario?
11. ¿Hay algo que el escritorio guarde fuera de la base (ficheros, colas, otro servidor) al validar o al firmar?
12. Si una app escribe el bloque de `confir`, la fila de `rac` y el `log` igual que el proceso, ¿el escritorio lo trata como una
    validación normal (firmar, deshacer, cancelar)?
13. ¿Las horas de `log` y `rac` las pone el puesto del usuario o el servidor?
14. ¿Qué escribe «CANCELACIÓN FIRMAS» (`profircancela`) además de `pun` −1 y `totimp` 0?

## Respuestas de quien administra Sigrid (correo del 2026-11-27)

Contestó en línea al correo del 2026-11-26 (diez preguntas; la numeración de abajo es la de aquel correo). Es su palabra, no una
medición: lo que choca con lo medido se dice.

1. **Ofertas recibidas:** para validar (VAL) tienen que estar **todas** las ofertas en REB. Las validaciones con ofertas pendientes
   que vimos (M107) serían de alguien que deshizo el proceso en la oferta después de validar: «no se debe hacer».
2. **Comprobaciones `chq_*`:** las hace un script (`Comp_Docs.xjs`) con comprobaciones de líneas, cabecera y otras, común a
   comparativos, albaranes y facturas. Lo adjuntó (unos 400 KB). **Sin analizar:** el conector de correo no devuelve ese adjunto;
   hace falta que el humano lo guarde en disco, fuera de todo repositorio. Qué significan 1 y 2 sigue sin respuesta hasta leerlo.
3. **`COMVAL` o `COAVAL`:** no reconoce esos nombres; lo que decide el circuito de aprobaciones es la **serie** (la de instalaciones,
   `COMINST`, o la del resto). Coincide con M106.
4. **Oferta propuesta:** obligatoria, de entre las ofertas del comparativo. No puede quedar vacía.
5. **Texto de la propuesta:** editable, aunque casi nadie lo cambia.
6. **Quién firma:** cualquier usuario con el rol, como en facturas; a cada jefe de obra le salen los de sus obras y firmar en otra
   dejaría registro. El sistema no lo impide.
7. **Firma del que valida:** el usuario cambia el estado y se abre una ventana de firma; el paso final es solo un cambio de estado.
8. **Correos:** Sigrid no avisa a nadie. Se quiso hacer y quedó sin hacer.
9. **Algo fuera de la base:** no entendió la pregunta. Sigue abierta.
10. **Si lo escribe una aplicación:** no lo sabe; pide que se le explique. Sigue abierta: solo se cierra con una prueba autorizada o
    hablándolo con él. Acepta una llamada de un cuarto de hora.

Para la spec de F-024: rechazar si alguna oferta no está en REB; oferta propuesta obligatoria y del propio comparativo; el texto de
la propuesta lo manda la app; el circuito sale de la serie; los avisos a los firmantes, si se quieren, son de la app. Decisión del
humano: quién consta como firmante de la validación cuando la lanza la app. Siguen sin respuesta las preguntas 13 y 14 de la lista
de arriba, que no iban en el correo.
