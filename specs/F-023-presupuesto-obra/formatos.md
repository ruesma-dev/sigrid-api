# F-023 · Formatos que escribe la API (detalle de `requirements.md` y `design.md`, v5)

Medidos en solo lectura el 2026-12-16 ([`explore_F-023.md`](../../progress/explore_F-023.md), PR7-PR10, PR17, PR22-PR29, y la
revisión independiente, `progress/revision_fable_F-023.md`, «Fh*n*»). Lo marcado «T0» lo confirma o corrige el escritorio en OBRA
PRUEBA 5 antes de implementarlo; si T0 lo contradice, se PARA. El alta de líneas de `dncpro` ya no está aquí: [`para_F-031.md`](para_F-031.md).

## 1. Medición desglosada (`obrparpre.med`, `haymed` 1) — R16-R19, R26

- Bytes cp1252 del texto; renglones con CRLF y CRLF final (3.000 de 3.000, Fh15). Un carácter fuera de cp1252 es 400 (R2).
- Cabecera `<n>|<m>||`: `n` = número de renglones detrás, incluido el final (3.000 de 3.000); `m` = máscara de columnas usadas por
  algún renglón: bit 0 uds (puesto en 2.999 de 3.000), bit 1 largo, bit 2 ancho, bit 3 alto. Asignación de los bits 1-3: **T0**.
- Renglón de medición `;0|<comentario>|<uds>|<largo>|<ancho>|<alto>||` (8 elementos al partir por `|`); valor ausente = `0`;
  números con el formato de R26. Comentario sin `|`, CR ni LF, ≤ 64 (el más largo medido).
- `P;` y `T;` son **tipos de renglón** (título o parcial), no un cierre: de 3.030 `P;` medidos, 149 llevan comentario («PLANTA
  BAJA»…) y 42 no son el último (Fh15). El contrato solo admite renglones `;0`; la API escribe la **forma canónica**: renglones
  `;0` y un `P;0||0|0|0|0||` final (lo que hacen casi todas las filas). Si el desglose que se sustituye tenía `P;`/`T;` con
  comentario o no finales, se pierden y hay aviso (R16). Si el escritorio exige otra cosa, **T0** y D5b.
- `can` = Σ de los renglones `;0` de ROUND(producto de sus valores ≠ 0, `obr.decmd`) mitad hacia arriba; renglón todo a 0 vale 0
  (VENTA 1.500 de 1.500, COSTE 1.492 de 1.500).

Ejemplo (A de `design.md` §7, cada renglón termina en CRLF): `2|7||`, `;0|Planta baja|2|5|3|0||`, `P;0||0|0|0|0||` → `can` 30.

## 2. Línea de descomposición de VENTA y CERTIFICACIÓN (`obrparpre.des`) — R20-R26

Cada línea es `~D|` + los campos 1 a 36, cada uno con `|` detrás: **38 elementos al partir por `|`** (`~D`, los campos 1-36 y una
cadena vacía; Fh6). Líneas unidas por `\n` y `\n` final. Variante antigua de 37 (sin campo 36): se lee, nunca se escribe. Literal
(línea `MO01` del ejemplo A; su huella es `171f4cd1bf2ea713`):

```
~D|MO01|Oficial|25|0.24|h|||||||||1.2x0.1||8||||||||||||||||||||0|
```

| Campo | Contenido | Campo | Contenido |
|---|---|---|---|
| 1 | `codigo` | 9 | `texto` (saltos `\n`; un `\r` de la app se quita; ni `|` ni `~`) |
| 2 | `resumen` | 11 / 17 | `auxpronat.cod` / `auxpronat.res` de la `naturaleza` |
| 3 | `precio`; en un porcentaje (tipo 4 o 13), **la base**: Σ de los importes de las líneas anteriores (766 de 766), recalculada si cambian | 12 / 13 | centro / cuenta analítica: los pone Sigrid en el master; la API los deja vacíos |
| 4 | cantidad total = factor × rendimiento × medición, a `obr.decc` | 14 | `rendimiento`, o `<factor>x<rendimiento>` sin espacios si llega `factor` |
| 5 | `unidad` | 16 | `tipo` (vacío si no llega) |
| 7 | `codigo_alternativo` («código 2») | 36 | siempre `0` (R23: es el enlace a `dncpro.ide` que leen Sigrid y el datamart) |

**Legible (R20).** Un registro es legible si empieza por `~X|`, tiene al menos 17 campos y su campo 14 está vacío, es un número o
es `<a>x<b>` con dos números. Una línea con el campo 14 vacío o el 4 vacío (23 % de las filas recientes de COSTE tiene alguna, Fh8)
se deja como está al recalcular el campo 4.

**Importe y suma (R28).** Importe de una línea = ROUND(factor × rendimiento × campo 3, `obr.decp`). La suma de la partida es
**calculable** si todas sus líneas tienen rendimiento; si no, no hay aviso de cuadre. En 5 y 7 la suma no pisa el precio de una
fila existente: en 3 obras con coeficiente el precio es la suma × una razón constante (1,190, 1,362, 1,268; Fh2).

**Identidad de una línea (D6b, R24).** `des` no tiene identificador de línea (PR29). Se identifica por `linea` (posición desde 1,
como el `orden` del datamart y como se hizo en la 0728) y se controla con `huella` = los 16 primeros caracteres hexadecimales del
SHA-256 del texto de la línea en UTF-8, tal cual está en `des`, sin el `~D|` inicial ni el `\n` final. La app la recibe en la
previa o la calcula al leer `des` por `sql/read`. Si otro cambió la línea entretanto, la huella no coincide. Las altas sin `linea`
ya presentes al final del texto no se repiten (R24).

## 3. Planificación de compras en COSTE (`dncpro`): lo que hace F-023 — R27, R28

- **`can`** de cada línea de la partida (`dncide` = `obr.dncide`, `paride` = la partida) al cambiar la medición de COSTE fase 0 =
  ROUND(`canren` × factor × medición, `obr.decc`), mitad hacia arriba. El factor es `faccan` si `factip` 1 y 1 si `factip` 0; otro
  `factip` no se toca (cuenta en `sin_tocar`). Medido: 20.124 de 20.389 líneas recientes con el redondeo (Fh7) y 7.375 de 7.492
  adjudicadas (el escritorio también las recalcula). Ninguna otra columna; nunca altas ni `DELETE` (F-031).
- **Precio calculado de la partida** = Σ ROUND(`canren` × factor × `pre`, `obr.decp`) de sus líneas (PR25: 96,6 %; casi 100 % en
  las obras recientes, Fh11).
- La línea se identifica por `dncpro.ide` (D6b): F-023 la usa en el `UPDATE` y en la relectura; la app no la nombra.

## 4. Fila nueva de `obrparpar` y de `obrparpre` — R12-R14

`obrparpar`: lista blanca de R12 y las demás a 0 o `''` (PR7). La 0728 no es precedente de R12: puso `pos` + 1 y no heredó del
padre (Fh25). `obrparpre`: `can`, `pre`, `des`, `haydes`, `haymed`, `med` según R14-R26; `tex` y `planif` NULL; `totinc`,
`totinc2`, `coepas`, `varest`, `tipdes`, `marseg`, `canedi`, `impcoe`, `impOcoe` a 0 (PR9).

**Filas vacías de una partida nueva (R13, D4b).** Una por cada ámbito de {3, 5, 7} distinto del pedido, siempre en fase 0, cuya
fila de `obrfasamb` exista con `act` 1 y `est` 0. Las omitidas van en el aviso `filas_vacias_omitidas`. **Nunca** en 8, 9 u 11
(versiones del master: fotos cerradas, llegan con la siguiente versión que guarde el escritorio, PR23) ni en fases > 0 (PR6). Todas
con `can` 0, `pre` 0, `haydes` 0, `haymed` 0, `des`, `med`, `planif` y `tex` NULL y el resto a 0 (PR28). La huella nocturna del
datamart no cambia con filas sin `des` (Fh10).
