# F-023 · Formatos que escribe la API (detalle de `requirements.md` y `design.md`, v4)

Medidos en solo lectura el 2026-12-16 ([`explore_F-023.md`](../../progress/explore_F-023.md), PR7-PR10, PR17, PR22-PR29). Lo
marcado «T0» lo confirma o corrige el escritorio en OBRA PRUEBA 5 antes de implementarlo; si T0 lo contradice, se PARA.

## 1. Medición desglosada (`obrparpre.med`, `haymed` 1) — R16-R19, R25

- Bytes cp1252 del texto; renglones con CRLF y CRLF final. Un carácter fuera de cp1252 en un comentario es fallo de validación.
- Cabecera `<n>|<m>||`: `n` = número de renglones detrás (incluido el de cierre); `m` = máscara de columnas usadas por algún
  renglón (bit 0 uds, siempre; bit 1 largo; bit 2 ancho; bit 3 alto). La máscara es lectura de PR22: **T0**.
- Un renglón por línea del desglose: `;0|<comentario>|<uds>|<largo>|<ancho>|<alto>||`; valor ausente = `0`; números con el formato
  de R25 (punto, sin exponente). Comentario sin `|`, CR ni LF; su largo máximo, **T0**.
- Cierre `P;0||0|0|0|0||` (4.541 renglones `P;`, todos a 0, en las 4.500 filas medidas: **T0** dice si el escritorio lo pone siempre).
- `can` = Σ ROUND(producto de los valores ≠ 0 del renglón, `obr.decmd`) mitad hacia arriba; renglón todo a 0 vale 0 (99,8 %).

## 2. Línea de descomposición de VENTA y CERTIFICACIÓN (`obrparpre.des`) — R21-R25

`~D|` + 36 campos con `|` detrás (37 al partir); líneas unidas por `\n` y `\n` final. Campos con valor (los demás vacíos):

| Campo | Contenido | Campo | Contenido |
|---|---|---|---|
| 1 | `codigo` | 9 | `texto` (admite saltos de línea; ni `|` ni `~`) |
| 2 | `resumen` | 11 / 17 | `auxpronat.cod` / `auxpronat.res` de la `naturaleza` |
| 3 | `precio`; en un porcentaje (tipo 4 o 13), **la base**: Σ de los importes de las líneas anteriores (PR25: 766 de 766) | 14 | `rendimiento`, o `<factor>x<rendimiento>` sin espacios si llega `factor` |
| 4 | cantidad total = factor × rendimiento × medición, a `obr.decc` | 16 | `tipo` (vacío si no llega) |
| 5 | `unidad` | 36 | `0` |
| 7 | `codigo_alternativo` («código 2») | | |

Importe de una línea = ROUND(factor × rendimiento × campo 3, `obr.decp`); suma de la partida = Σ importes (R28: en 5 y 7 solo se
escribe si la app no manda `precio`).

**Identidad de una línea (D6b, R23).** `des` no tiene identificador de línea (PR29). Se identifica por `linea` (posición desde 1,
como el `orden` del datamart y como se hizo en la 0728) y se controla con `huella` = los 16 primeros caracteres hexadecimales del
SHA-256 del texto de la línea en UTF-8, tal cual está en `des` (sin el `~D|` inicial ni el `\n` final). La app la recibe en la
previa o la calcula al leer `des` por `sql/read`; si otro cambió la línea entretanto, la huella no coincide.

## 3. Línea de planificación de compras (`dncpro`, COSTE fase 0) — R26-R28, fase B

| Columna | Valor en un alta | Medido |
|---|---|---|
| `ide` | `MAX(ide)` + 1 bajo applock `SIGRID_IDE_dncpro` | — |
| `dncide`, `paride` | `obr.dncide` de la obra y la partida | PR18 |
| `pos` | la mayor `pos` de las líneas de la partida + 64, o la siguiente libre del documento si no tiene (**T0**) | PR26: salto 64 en el 80 % |
| `proide` | `con.ide` del `producto` (`con.tip` 3, por código y empresa), o 0 | 96 % con producto |
| `natide` | la `naturaleza` pedida (`auxpronat`), o la del producto | 88 % = la del producto |
| `res`, `tex`, `unimed`, `cod2` | lo que manda la app | — |
| `canren`, `factip`, `faccan` | `rendimiento`; con `factor`, `factip` 1 y `faccan` = factor; sin él, 0 y 0 | PR19 |
| `can` | `canren` × factor × medición de COSTE fase 0 | 99,9 % |
| `pre` | `precio` | — |
| `cenide` | `obr.cenide` | 98,6 % |
| `caaide`, `tipman` | **T0** (solo el 1 % coincide con la cuenta de la partida; `tipman` 1 en el 77 %) | PR26 |
| resto | 0 o `''`; `tex`, `com`, `med`, `medfijdis` NULL | PR26 |

Nunca escribe `adjctride`, `adjctrlin`, `entide`, `canref`, `preref` (los ponen compras y el master). Precio de la partida = Σ
ROUND(`canren` × factor × `pre`, `obr.decp`) de sus líneas (PR25: 96,6 %). La línea se identifica por su `ide` (PR29).

## 4. Fila nueva de `obrparpar` y de `obrparpre` — R12-R14

`obrparpar`: lista blanca de R12 y las demás 0 o `''` (PR7). `obrparpre`: `can`, `pre`, `des`, `haydes`, `haymed`, `med` según
R14-R25; `tex`, `planif` NULL; `totinc`, `totinc2`, `coepas`, `varest`, `tipdes`, `marseg`, `canedi`, `impcoe`, `impOcoe` a 0 (PR9).

**Filas vacías de una partida nueva (R13, D4b; PR28, como la 0728):** una por cada (ámbito, fase) de {(3, 0), (5, 0), (7, 0)}
menos el pedido, y por cada versión `v` de 8 y de 11 con fila en `obrfasamb` de la obra (abierta o cerrada); ninguna en 9. Todas
con `can` 0, `pre` 0, `haydes` 0, `haymed` 0, `des`, `med`, `planif` y `tex` NULL y el resto a 0.
