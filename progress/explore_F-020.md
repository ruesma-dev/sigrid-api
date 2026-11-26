<!-- progress/explore_F-020.md -->
# F-020 · Medición en producción del comparativo de ofertas (solo lecturas)

Medido el 2026-11-24 por `POST /api/sql/read` de la API desplegada (base `ruesma`), con agregados y `TOP`; `truncated` falso en
todas las consultas usadas (una de perfil con `TOP 2000` salió truncada y se rehízo agregada). **Ninguna escritura ni previa de
dominio.** Una lectura que unía `dbo.log` sin filtro de fecha la cortó el balanceador (230 s) y **no se relanzó** (aviso de
F-013); se repitió con `log.fec` acotado. Scripts en el scratchpad del spec-author, fuera del repositorio. Sin CIF, nombres de
proveedores reales ni usuarios: solo `ide`, códigos y los nombres de los proveedores ficticios, que son una convención interna.
Numeración a continuación de [`explore_F-008.md`](explore_F-008.md) y su enmienda (M77). Diccionario:
[`azure-apps/sigrid_tablas.md`](../../azure-apps/sigrid_tablas.md) (`com`, `comlin`, `comprv`, `dco`, `dcopro`, `dnc`, `dncpro`, `ref`).

«Muestra» = comparativos `con.tip 46`, `emp 1`, `fec` ≥ 20261001 y `cod` sin letra final (446 comparativos, 4.096 líneas, 1.552
ofertas, 14.526 líneas de oferta). «2026» = lo mismo desde 20260101 (2.347 comparativos). Los valores son los de hoy, no los del
alta: lo que cambia después (estado, icono, contrato) se separa con el `log`.

**Lo principal:** toda línea de comparativo apunta a una línea del **documento de necesidades de compra** de la obra (`dnc`,
`tip 36`, uno por obra): **202.493 de 202.493** `comlin` de la historia tienen `dncproide` ≠ 0. Y esas líneas de necesidad salen
del presupuesto de coste (cantidad = rendimiento × medición de la partida en el 74 %). La UI no crea un comparativo «desde
partidas»: lo crea **eligiendo líneas de la DNC**.

## M78 · Tipos, series y estados

- **Volumen:** `tip 46` 20.265 en `emp 1` (y 557 en 25, 27 y 31, hasta 2021); `tip 12` 72.480 en `emp 1`. En 2026 solo `emp 1`.
- **`sercon`:** `tip 46` → `<OBR>` (ide 199, `estini` 0), `COM<AÑO2>/` (114) y `COMINST<AÑO2>/` (198, `estini` 100, instalaciones);
  `tip 12` → `OC<año2>/` (112).
- **Código del comparativo en 2026:** `<cod de la DNC>_NNNN` en **2.257 de 2.347 (96 %)**: 2.022 sin letra y 235 revisiones con letra
  (`_0101A`, siempre con `com.comide` = el original); `COM26/` 11 y `COMINST26/` 79. El `cod` de la DNC es `<obra>.0`
  (`0730.0`), así que el comparativo es `0730.0_0005`: **los 2.022 sin letra empiezan por `<dnc.cod>_` y llevan 4 cifras**. Por DNC
  hay huecos (517 en 191 DNC; 83 sin huecos): se numera con `MAX` + 1, no rellenando.
- **Código de la oferta:** `OC<aa>/` + 4 cifras, `aa` del año de `con.fec` (7.733 de 2026, 0 fuera de su año). Máximos: OC24/9142,
  OC25/8250, OC26/8653 (hoy). Un `cod` borrado se reutiliza: el `log` muestra `OC26/8646` dado de alta, dado de baja (`ope 2`) y
  vuelto a dar de alta por otro usuario cuatro minutos después.
- **`conest` 46:** 1 CURS «EN ELABORACIÓN», 2 VAL, 3 PGER, 4 APCOM, 5 APR, 6 REJG, 7 RECOM, 11-71 los de UTE, 100-107 y 121-161 los
  de instalaciones, 110 APROBADO. En 2026: 1 → 127, 2 → 46, 3 → 17, 5 → 2.123, 6 → 3, 7 → 19, 100-103 → 12. **Ninguno en 0.**
- **`conest` 12:** 1 PDT, 2 SOL, 3 REB «Recibida», 5 REJ «Rechazada», 6 ADEF «Aceptada definitivamente».

## M79 · Lo que deja el alta en el `log` y qué no se escribe

- **`dbo.log` (`tab` `con`, `est` 1):** `ope 1` al dar de alta el comparativo y **una por oferta**; luego `ope 3` (cambios de `res`,
  `ico`), `ope 5` (procesos: «Validar comparativo»; en ofertas «Oferta recibida» 828, «Oferta rechazada» 511, «Oferta para
  adjudicar» 199, «Oferta pendiente» 96 en noviembre), `ope 24` (firma) y `ope 2` (baja). Comparativo de hoy `0721.0_0047`: solo
  `ope 1`. «Oferta recibida» es un proceso aparte: 600 de las 782 ofertas dadas de alta en noviembre, minutos después.
- **Estado al nacer:** comparativos recién dados de alta en `est` 1 CURS; sus ofertas en 1 PDT (140) o 3 REB (44, tras «Oferta
  recibida»). Una oferta con importes puede seguir en PDT (`OC26/8646`, 1,8 M€ en `est` 1).
- **`confir` (firmas):** 6 filas en 47 comparativos en CURS (las de los que volvieron atrás); aparecen al validar. Las ofertas: 0.
- **No se escriben al dar de alta** (comparativos y ofertas de noviembre): `conext` 0, `dcoproana` 0, `dcoprodes` 0, `comlinpar` 0 en
  todo 2026; `dcorec` 2 ofertas y `dcopropar` 6 de ~600 (marginales). Adjuntos `rcg`: 26 comparativos y 117 ofertas, después y a
  mano (`sigrid/concepto-grafico` no admite `tip 12` ni `46`).
- **Recálculos:** Sigrid no tiene triggers. Los totales de la oferta (`dco`) los calcula la UI al grabar (M84); el comparativo no
  tiene totales (su importe se calcula al leer: Σ `comlin.can`·`pre`). La DNC no se toca: `dncpro.comtip`/`comcod` 0 en todas;
  `adjctride`/`adjctrlin` solo con contrato (F-021).

## M80 · Cabecera `con` + `com`

Perfil de la muestra (filas con valor de 446):

- `con`: `ide`, `emp`, `tip`, `cod`, `fec`, `est`, `tiemod` 446; `res` 443; `tex` 128 e `ico` 271 (se ponen después: `log ope 3`
  «ico <= …»); `subtip`, `cee`, `fecbaj`, `delo`, `del`, `obr`, `doc`, `serie`, `hor` **0**. Igual que `CON_COLUMNAS` de F-006.
- `com`: `dncide`, `obride`, `empide` 446; `natide` 438; `cocide` 71; `fecent`/`feclim` 3, `fecsum` 1; **0** en `tex`, `comide` (solo
  revisiones), `feccon`, `prmide`, `horlim`, `pexide`, `tipsub`, `fecdiv`, `ppoide`, `fecinirec`, `fecfinrec`.
- **`com.dncide`** = la DNC de la obra: una por obra (48 de 48 obras con comparativos en 2026; ninguna obra con dos desde 2024). La
  DNC existe **antes** del primer comparativo (29 de 32 obras con primer comparativo desde 2025) o el mismo día (3).
- **`com.empide`** (`tip 43`) = el empleado del usuario que lo dio de alta (`usu.codemp`, `log ope 1`): **193 de 195** de noviembre;
  = `obr.empide` (jefe de obra) 294 de 446.
- **`com.natide` es la «actividad»** (`auxpronat`: `SM99`, `SB99`, `QA99`, `MA99`, `MA1501`…): igual a la de **todas** sus líneas en
  346 de 440 con líneas. **`com.cocide`** = tipo de contrato (`auxobrcoc`: `SM`, `SM00`, `SB00`, `MA01`…), 71 de 446.

## M81 · Líneas `comlin` y su necesidad `dncpro`

- `comlin` (4.096): `comide`, `dncproide`, `dncide` (= `com.dncide` 100 %), `pos`, `numlin` 4.096; `can` 3.940, `pre` 3.840;
  `ctride` 3.115 y `canant` 416 (después, al contratar); **0** en `rqsproide` y `dcoproide`. `pos` múltiplo de 64 y `numlin` =
  `pos`/64 en 3.918 (95,7 %). Por comparativo: 10,2 líneas de media, máximo 354; 37 de 2.347 sin líneas.
- **Frente a su `dncpro`:** `pre` = `dncpro.pre` **4.063 de 4.096 (99,2 %)**; `can` = `dncpro.can` 3.592 (87,7 %); misma DNC 100 %.
  La misma necesidad en otro comparativo: 371 (9 %). Es el «precio de referencia» y la «cantidad» que pide la feature.
- **De dónde salen las `dncpro`** (95.373 líneas de las DNC con comparativos de 2026): 62.463 usadas por algún comparativo y 32.910
  no; `paride` ≠ 0 en 99,99 % de las dos; producto genérico de naturaleza (`MA9999` 1444469, `QA9999` 1444470, `SB9999` 1444471,
  `SM9999` 1444472) en el 52 % de las usadas; nodos padre (`nivpad`) 3. De las 1.674 usadas en noviembre: `can` = `canren` ×
  medición de su partida en COSTE fase 0 en **1.236 (74 %)**; `cod2` (código del descompuesto) 99 %. **La DNC se genera del
  presupuesto**; cota superior de líneas «nuevas» al hacer el comparativo: 600 de 1.674 (36 %) apuntan a una `dncpro` más nueva que
  cualquiera usada antes (no distingue creada con el comparativo de creada en la DNC justo antes).
- Perfil de `dncpro` usadas en noviembre (de 1.674): `proide`, `pos`, `res`, `cenide`, `paride`, `natide` 100 %; `cod2` 1.657,
  `canren` 1.630, `caaide` 1.612, `can` 1.619, `pre` 1.516, `tipman` 1.492, `unimed` 1.450, `tex` 970, `canref`/`preref` ~880,
  `factip`/`faccan` 603, `entide` 252.

## M82 · Proveedores `comprv` y quién es el proveedor de la oferta

- `comprv` (1.552 de la muestra): `comide`, `pos`, `docide` 100 %; `prvide` 622; `refide` 873; **0** en `shrlst`, `tabtec`,
  `fecndaenv`, `fecndarec`. `pos` múltiplo de 64 en 7.119 de 7.616 de 2026. Ofertas por comparativo: 3,5 de media, máximo 19.
- **El proveedor es `dco.entide`**: un `prv` (`tip 5`, `= comprv.prvide`) o una **referencia** (`ref`, `con.tip 40`, serie
  «Referencias», `= comprv.refide`). 2026: 3.178 ofertas de `prv` (167 sin `prvide` en `comprv`) y 4.433 de `ref` (193 sin
  `refide`); ninguna con los dos. **Hay que mirar `dco.entide`, no `comprv.prvide`.**
- **Ficticios** (OBJETIVO, OFICINA TÉCNICA, PLANIFICACIÓN, ABC): son `ref` `tip 40` sin CIF. En 2026, 1.233 de 2.297 comparativos con
  oferta llevan OBJETIVO, 805 OFICINA TÉCNICA y 970 PLANIFICACIÓN; 22 con dos OBJETIVO. **No hay uno canónico:** 14 `ref` OBJETIVO y
  11 OFICINA TÉCNICA con ≥ 10 usos; los más usados, OBJETIVO **2077512** (`05449`, 239 comparativos, 20 obras) y OFICINA TÉCNICA
  **2597879** (`PROM005`, 217, 13 obras). Por obra tampoco: solo 8 de 28 obras usan un único OBJETIVO desde julio. Se reconocen por
  nombre (normalizando mayúsculas y tildes), como hacen `scripts/comparativos.py` y `datamart-seg-anual` (`fn_familia_ficticia`).
- **Proveedores sin ficha:** 1.356 ofertas de `ref` no ficticias en 2026 (45 % de los comparativos): 97 con CIF, 258 enlazadas a un
  `prv` (`ref.prvide`) y 51 cuyo CIF está en `prv` de la empresa. Invitar a quien aún no es proveedor es habitual.
- **Orden:** los ficticios van primero (`pos` 64, 128, 192: PLANIFICACIÓN, OFICINA TÉCNICA, OBJETIVO) y luego los invitados.

## M83 · Cabecera de la oferta: `con` + `dco` (145 columnas, como `dca` y `dcf`)

- `con` de la oferta: `tip 12`, `cod` OC, `fec` (= la del comparativo 85 %), `est`, `tiemod` 100 %; `tex` 27; `ico` y el resto 0.
  **`res` = `<entres>. (<entref>)`** en 1.490 de 1.725 ofertas desde octubre (86 %; vacío entre paréntesis sin `entref`): la misma
  regla que el albarán (F-015 `construir_con`).
- `dco` con valor (de 1.552): `entide`, `entcod` (= `con.cod` del ente 100 %), `entres` (= `con.res` 93 %), `pagide`, `pagtex`,
  `pagfor`, `efeide`, `hor` (HHMMSS del alta), `cenide` (= `obr.cenide` 100 %), `empide` (= `com.empide` 93 %), `obride` y `comide`
  (100 %), `diremp1` (= `entres` 100 %), `tipgar` (−1 en 1.550), `entcifpai` 1.495, `bantipide` 1.358, `almide` 1.280 (= `obr.almide`
  cuando no es 0), `cocide` 216 (= `com.cocide` 98 %), totales 1.479, `entcif` 730, `dirdir1` 683, `cueide` 647, `eioide` 258,
  `ban*` ~230, `fecdoc` 88, `entref` 57. **`cla` 0** y **`synckey` vacío en todas**; a 0 los estados, `docori*`, `ctride`, divisa.
- **De un `prv`** (651): `entcif` = `prv.cif` 100 %, `cueide` = `prv.cueide` 100 %, `pagide` y `efeide` = los del `prv` 96 %, `ban` 76 %
  (los bancos del `prv` cambian después), `dirdir1` 100 %, `entciftip` `01`.
- **De un `ref`** (901): `pagide` **23** (`P120`, Pagaré 120) y `efeide` **7** en 901 de 901, `bantipide` 1, `cueide` 0, sin banco;
  `entcif` = `ref.cif` cuando lo hay; `entciftip` vacío casi siempre.

## M84 · Líneas de la oferta `dcopro` y totales

- **Una `dcopro` por línea del comparativo y oferta:** 14.509 de 15.015 pares (oferta, `comlin`); 501 sin ella (líneas añadidas o
  borradas después). `comlinide` ≠ 0 en 100 %.
- Frente a su `comlin` y su `dncpro` (14.539): `comide`, `dncproide`, `obride` (= la de la DNC), `paride`, `cenide` **100 %**;
  `proide` 14.537; `unimed` 14.490; `caaide` 14.383; `cod2` 14.503; `res` 14.300; `tex` (= `dncpro.tex`) 13.888; `can` = `comlin.can`
  14.212; `numlin` = `comlin.numlin` 13.545; `pos` = `comlin.pos` 11.403. **`natide` = `pro.natide` 14.522 de 14.526** (la de la
  necesidad, solo 87 %).
- **`cueide`** = la `cua` cuyo `cod` es el `auxpronat.cuacomcod` de su `natide` en **14.415 de 14.523 (99,3 %)**, como F-009 R13b.
- **IVA:** `ivaide` **777740** (`I21`, `.IVA. Normal`, 0,21) en 14.518 y 887908 (`I21RCC`) en 8; `pro.ivaide` es 0 en todos: no sale
  del producto. `ivacuo` = round(`tot` × 0,21, 2) 97,6 %. `almide` = `obr.almide` 13.318, 0 en 1.205. `prepma` = `pro.prepma` 35 %.
- **Precio y descuento:** `tot` = round(`can`·`pre`, 2) 99,1 %; sin `dto`, `tar` = `pre` 100 % (12.789); con `dto` (texto) 1.750
  (12 %), también en OBJETIVO (base de coste con % en el datamart). Precio 0 = no ofertada (369 en invitados, 303 en OT, 312 en
  OBJETIVO). OFICINA TÉCNICA con `pre` = `comlin.pre` 547 de 1.580; OBJETIVO 492 de 2.247; PLANIFICACIÓN 2.510 de 3.363: los ficticios
  **traen su propio precio**, no copian la referencia.
- **Totales `dco`** (1.552): `totbas` = Σ `tot` 100 %; `impnet` = `totbas` 100 %; `impbru` = Σ round(`can`·`tar`, 2) 94 %;
  **`totiva` = round(`totbas` × 0,21, 2) 97,9 %** (Σ `ivacuo` solo 72,7 %); `totdoc` = `totbas` + `totiva` 100 %; `tot` = `totdoc`
  99,7 %; `totpag` = `tot` 100 %.
- A 0 o vacío en todas: `fec`, `pla`, `envide`, `lintip`, `anades`, `docori*`, `linoriide`, `canser`, `canfac`, `cancan`, `canped`,
  `canorilin`, `canoriant`, `imporiant`, `taride`, `item`, `ivaope`, `vmg`, `ao`, `edilin`, `anexo`. `canoriori`/`imporiori` ~6 %
  (sin regla medida: se dejan a 0).

## M85 · Consumidores

- `datamart-seg-anual` (`compras.comparativos`, `comparativo_ofertas`, `comparativo_lineas`, `comparativo_oferta_lineas`,
  `comparativo_objetivo`): proveedor por `dco.entide`, ficticios por nombre, **partida por `dncpro.paride`**, importe `dco.totbas`,
  descuento por el texto `dcopro.dto`. Un comparativo de la API se ve como cualquier otro si cumple M80-M84.
- `scripts/comparativos.py` y el Power BI de comparativos: `com`, `comlin`, `comprv`, `dco`, ficticios por nombre.
- Compras (`azure-apps/compras.md`): hoy maqueta sin backend; será el primer llamante.

## Lo que no se puede medir leyendo (verificación del humano)

- **V1:** si `user_rw` puede hacer `INSERT` en `com`, `comlin`, `comprv`, `dco` y `dcopro` (en `con` y `log` ya escribe).
- **V2:** si el escritorio abre, edita y compara un comparativo de la API (cuadro comparativo, totales de las ofertas) y si
  «Validar comparativo», «Oferta recibida» y las firmas funcionan sobre él.
- **V3:** si la UI crea `dncpro` al añadir una línea dentro del comparativo (solo importa si el humano elige crear necesidades).
- **V4:** de dónde sacan la UI `pagide` 23 y `efeide` 7 de las ofertas de referencias (constantes en 901 de 901).
- **V5:** anular un comparativo de prueba se hace en el escritorio (la API no borra).

---

# v2 · Mediciones para pasar D2-D13 por el principio del humano (2026-11-25)

Mismo método (solo `sql/read`, agregados, `truncated` falso). Motivo: «la API registra lo que manda la app y valida que existe y es
coherente»; hay que saber qué es mecánica de Sigrid y qué es un valor de negocio.

## M86 · Qué es de la ficha, qué es fijo y qué no sale de ningún sitio

- **IVA de la línea de oferta:** no sale del producto (`pro.ivaide` 0 en todos) y casi nunca del ente: `prv.ivaide` informado solo en
  los 8 de `I21RCC` (criterio de caja, = el del `prv`); `ref.ivaide` 0 en todas. El resto, `I21` sin ficha que lo dé: es un valor por
  defecto que no se ve. **46 de 8.000 ofertas de 2026 (0,6 %) mezclan IVA entre líneas**: el IVA es de la línea.
- **Efecto de pago:** `dco.efeide` = `auxpag.efeide` de su `pagide` en 6.259 de 6.520 líneas de ofertas de `prv` (96 %) y en las
  8.031 de `ref` (100 %): sale de la forma de pago. La forma de pago de un `ref` no sale de su ficha (`ref.prvpagide` 0 en todas):
  `P120` (`auxpag` 23, efecto 7) es otro valor por defecto invisible. La de un `prv` es la de su ficha en el 96 %.
- **Almacén de la línea:** = `obr.almide` en 13.318 de 14.523; 0 en 1.205 sin relación con el ente (ni `prv.almide`). Sin regla.
- **Mismo ente dos veces en un comparativo:** 223 pares en 204 comparativos de 2026: la UI lo permite (ofertas revisadas).
- **Estados por serie desde 2025:** `<OBR>` 1 → 152, 2 → 55, 3 → 17, 5 → 4.105, 6 → 4, 7 → 23; `COM` 1 → 13, 5 → 4; `COMINST` 5 → 132,
  100-103 → 13, 1 y 2 → 1 cada uno. Ninguno en 0. `COMINST` (`sercon.estini` 100) tiene su circuito en 100-107; `<OBR>` y `COM`
  (`estini` 0) nacen en 1 CURS. Que `COMINST` nazca en 100 es inferencia (V6).
- **Formato de las otras series:** `COM26/0001`…`COM26/0015` y `COMINST26/0001`…`COMINST26/0065`: prefijo de `sercon` con el año de
  `con.fec` y 4 cifras, como `OC<aa>/` (M78).

## Verificación del humano (añadida)

- **V6:** con qué estado nace un comparativo de la serie `COMINST<AÑO2>/` en el escritorio (100 CURSINST, por `estini`).

---

# v3 · Estados, firmas, descuento y fechas (2026-11-26)

Mismo método (solo `sql/read`, agregados, `truncated` falso). Motivo: principio reforzado del humano («la API no hace cálculos,
solo coge la info de la app y la registra») y D5 decidida «el estado lo manda la app»: saber qué estado lanza las firmas y si basta
con grabarlo. Sin nombres de personas: solo `ide`, códigos y roles. Una lectura que cruzaba `log` con `con` por `cod` para comparar
`con.fec` con el día del alta la cortó el balanceador y **no se relanzó** (aviso de F-013); M92 se queda con la comparación entre
documentos.

## M87 · Estados de `conest` y estado inicial de las series

- **`conest` 12 (oferta):** 1 PDT (`edi` 0), 2 SOL (0), 3 REB (1), 5 REJ (1), 6 ADEF (1). `edi` es «Editable 0 sí 1 no».
- **`conest` 46 (comparativo):** 1 CURS (`edi` 0), 2 VAL, 3 PGER, 4 APCOM, 5 APR (`edi` 1, `compor` `ala=1`), 6 REJG, 7 RECOM; 11-71
  y 51 de UTE; 100 CURSINST, 101 PROJO, 102 PROJI, 103 PROJG, 104 APRCOM, 105-107 rechazos; 110 APROBADO (`edi` 1); 111-115 y
  121-161 de UTE con instalaciones. Todos con `edirol` ADM salvo CURS. `conest` **no tiene serie**: la relación con la serie la dan
  `sercon.estini` y los procesos.
- **`sercon.estini`:** `OC<año2>/` (112) 0; `COM<AÑO2>/` (114) 0; `<OBR>` (199) 0, con `act` 0 pese a ser la del 96 % (M78);
  `COMINST<AÑO2>/` (198, `emp` 1) **100**; `COMINSTUTE<AÑO2>/` (205, `emp` 31) 121. `estini` 0 = el primero, 1 CURS / 1 PDT (M86).

## M88 · Procesos (`conpro`): quién mueve los estados

- **Comparativo, `emp` 1:** «Validar comparativo» (ide 1170) 1 → 2, programa `comp_docs` con comprobaciones (`chq_cab_obra`,
  `chq_can_dco_vs_com`, `chq_lin_com_nat`, `chq_dnc`, `chq_com_dco_est` con `com_dco_est=3` —ofertas en REB—, naturaleza y partida
  de las líneas de oferta, `grabar_inci_en_tex`); «Aprobación Jefe Grupo» 2 → 3; «Adjudicación compras» 3 → 5; «Adjudicación» 4 → 5;
  «Adjudicación Directa Compras» 2 → 5; rechazos 2 → 6 y 3 → 7 y vuelta a 1; «CANCELACIÓN FIRMAS» 5 → 1 (`profircancela`).
  Instalaciones: «Aprobar Jefe Obra» 100 → 101 (`comp_docs`), 101 → 102 → 103 → 104 → 5. UTE (`empstr` 25, 27, 31): 11-71, 111-161.
- **Oferta:** «Oferta recibida» 1 → 3 (programa `Comp_Docs`: obra, centro, partida, naturaleza, todas las líneas del comparativo);
  «Oferta para adjudicar» 1/2/3 → 6; «Oferta rechazada» → 5; «Oferta pendiente» 3 → 1.
- **`log` de noviembre (tip 46):** `ope 5` «Validar comparativo» 226, «Aprobación Jefe Grupo» 198, «Adjudicacion compras» 181;
  `ope 24` (firma) 516; `ope 30` (deshacer) 43, 37 de ellos de «Validar comparativo».

## M89 · Firmas: definición (`deffir`) y filas (`confir`)

- **`deffir`:** proceso `COMVAL` (y `COAVAL`, igual) con `contip` 0, roles y pesos `JEFO(2),JG(3),DCOM(6)`, `puntot` 6, `estini`
  `2,3,4` y `estfin` 5; instalaciones `JEFO(1), JEFINST(2), JG(3), DCOM(7)` con `estini` `101,103,104,102`; UTE con 21-31 y 111-161.
  Ninguna definición para la oferta (`tip 12`) y ninguna con `contip` 46.
- **`confir` en comparativos desde 2025:** `cod` COMVAL o COAVAL, una fila por rol (JEFO, JG, DCOM; JEFINST en instalaciones), todas
  con el mismo `idbloque`, `estfin` 5, `amb` −1, `docide` = una **oferta** del comparativo y `totimp` = su `dco.totbas`, `propu` =
  texto de la propuesta. 2026: 7.434 filas; `docide` es una `dco` en 7.359 y `totimp` = `totbas` en 7.016 (95 %); `propu` en todas.
  Por la tabla entera: 72.262 filas, 24.351 bloques, 22.086 conceptos (67.950 filas de `tip 46`, 3.516 de 15 y 796 de 42).
- **La oferta propuesta:** de las 708 ofertas de los comparativos validados en noviembre, las 128 en ADEF (6) están todas en
  `confir.docide`; 3 REB 264 (73 en `confir`), 5 REJ 311 (19), 1 PDT 5 (0).

## M90 · Grabar VAL no lanza las firmas: las crea el proceso

- **Comparativos de 2026 por estado y bloque de firmas:** 1 CURS 123 (29 con `confir`, los que volvieron atrás); **2 VAL 56, 54 con
  `confir`**; 3 PGER 16 de 16; 5 APR 2.126 de 2.126; 6 y 7, 22 de 22; 100-103, 5 de 12.
- **El bloque nace al validar, no al firmar:** 15 bloques de comparativos en VAL **sin ninguna firma** todavía; de los 198 validados
  en noviembre, 197 tienen `confir` (193 de los de septiembre en adelante, 3,4 filas de media, hasta 3 bloques) y en 178 la primera
  firma (`log ope 24`) llega en los 5 minutos siguientes; ninguna antes.
- **El único VAL sin bloque** de los validados en noviembre (`0678.0_0227`, ide 2868854) pasó por «Validar comparativo» y no tiene
  firmas: un VAL sin circuito existe y se queda atascado. El otro VAL sin `confir` de 2026 es una revisión (`0697.0_0010B`).
- **Conclusión:** el estado que lanza las firmas es **2 VAL** (101 PROJO en instalaciones), pero **no basta con grabarlo**: lo crea
  el proceso, que comprueba (M88), exige ofertas en REB y una propuesta (ADEF) y escribe el bloque de `confir` (una fila por rol de
  `deffir`, `idbloque`, `docide`, `propu`, `totimp`) más la firma del que valida. Quién numera `idbloque` (máximo 73.340 con 24.351
  bloques) y si avisa por correo (`noenvcor` 0) no se ve leyendo. Decisión nueva D15; lista de estados admitidos, D16.

## M91 · Formato del descuento

- `dcopro.dto` con valor en ofertas de 2026: **11.518, todos `N%`**; ninguno compuesto (`+`) ni con otra forma. Un número basta (D17).

## M92 · Fechas de los documentos

- Ofertas de comparativos desde octubre: 1.611; con la fecha de su comparativo 1.359 (84 %), **posterior 252**, anterior 0. La fecha
  de la oferta es un dato propio, no una copia (D18).

## Verificación del humano (añadida)

- **V7:** si una oferta dada de alta por la API en 3 REB (no editable, `edi` 1) se puede abrir, corregir y validar en el escritorio
  como una que pasó por «Oferta recibida», o si conviene darla en PDT y ejecutar el proceso allí (D16).
