# F-023 · Nota para F-031 (planificación de compras de COSTE)

El 2026-12-16 el humano sacó de F-023 la «fase B» (D20 c): alta, edición y sustitución de líneas de `dncpro`. Pasa a **F-031**
(`harness/features.json`, `pending`). Esta nota guarda lo que la v4 de F-023 ya tenía y lo que la revisión independiente
(`progress/revision_fable_F-023.md`, «Fh*n*») encontró sobre ella, para que la spec de F-031 no empiece de cero. **No es una spec:
nada de aquí está aprobado.** Las mediciones son de solo lectura (`progress/explore_F-023.md`, PR18-PR19, PR24-PR27, PR29).

## Lo que F-023 deja hecho y F-031 reutiliza

- Lectura de las líneas de una partida (`LE8`), el precio de COSTE calculado y el recálculo de `can` al cambiar la medición
  (F-023 R27, R28; `formatos.md` §3).
- Decisiones del humano que ya aplican: **D6b**, la línea se identifica por `dncpro.ide`; **D7b**, en COSTE manda el precio
  calculado con aviso `precio_recalculado`; **D21 (b)**, quitar una línea solo desde el escritorio, nunca a 0 por la API.

## Lo que salió de la v4 de F-023

- R5: la llave `SIGRID_PRESUPUESTO_COMPRAS_ENABLED`. R27: con `ide` se editan los campos que lleguen; sin `ide`, alta; con la
  `descomposicion` entera, las líneas que no vienen se quitaban a 0. Esto último ya no aplica (D21 b).
- Applock `SIGRID_IDE_dncpro`, el ejemplo C (252219, línea 195917), T0B (pasos 8 y 9 de `explore_F-023.md` §T0) y T13.
- D22, línea comprometida: no cambian producto ni naturaleza, ni el precio si está adjudicada.
- D23, columnas derivadas de un alta: las pone la API (mecánica de Sigrid).

## Columnas de un alta (v4, con las correcciones de la revisión)

| Columna | Valor propuesto | Medido |
|---|---|---|
| `ide` | `MAX(ide)` + 1 bajo applock `SIGRID_IDE_dncpro` | — |
| `dncide`, `paride` | `obr.dncide` y la partida; con `obr.dncide` 0, código `obra_sin_necesidad` (Fh22) | PR18 |
| `pos` | la mayor de la partida + 64; la numeración es del documento entero y puede chocar con la partida siguiente; el datamart ordena por (`pos`, `ide`); a medir en T0 (Fh21) | PR26 |
| `proide` | `con.ide` del `producto` (`con.tip` 3); **decidir** si se admite sin producto (4 % de las líneas no lo tiene; el glosario las da por no válidas para comprar, Fh3) | PR26 |
| `natide` | la `naturaleza` pedida o la del producto (18.764 de 20.301) | Fh3 |
| `caaide` | la cuenta `con.tip` 19 de la empresa cuyo código es centro de la obra (`obr.cenide`) + `.` + sufijo de `auxpronat.caagascod` (`MOD.<sufijo>`) de la naturaleza: 19.906 de 19.906; sin plantilla o sin cuenta, fallo `cuenta_analitica_no_encontrada`, nunca 0 (Fh3) | Fh3 |
| `cenide` | `obr.cenide` | 98,6 % |
| `canren`, `factip`, `faccan` | `rendimiento`; con `factor`, `factip` 1 y `faccan` = factor | PR19 |
| `can` | ROUND(`canren` × factor × medición COSTE f0, `obr.decc`) (Fh7) | 98,7 % |
| `pre`, `res`, `unimed`, `cod2` | lo que manda la app | — |
| `tex` | el texto, o `''` (NULL solo en 383 de 6.065, Fh15) | Fh15 |
| `tipman` | a medir en T0: 1 en 4.899 de 6.331 líneas, sin relación visible | Fh3 |
| resto | 0 o `''`; `com`, `med`, `medfijdis` NULL; nunca `adjctride`, `adjctrlin`, `entide`, `canref` ni `preref` | PR26 |

## Hallazgos de la revisión que son de F-031

- **Fh1 (a), idempotencia.** Una línea sin `ide` se empareja una a una (multiconjunto) con una línea viva de la partida de igual
  producto, naturaleza, resumen, unidad, código 2, rendimiento, factor, precio y texto. Solo se da de alta lo que no empareja. La
  respuesta devuelve el `ide` de cada línea creada.
- **Fh4, línea comprometida.** Es la que tiene `adjctride` ≠ 0 **o** está referenciada por `dncproide` desde `comlin`, `dcopro`,
  `ctrpro`, `dcppro`, `dcapro` o `dcfpro` (seis `EXISTS`). Hay 1.620 líneas no adjudicadas ni en comparativo con otro documento,
  y en el total el 64 % está adjudicado y el 67 % en un comparativo: la muestra de 9 obras que daba 20 % y 32 % no era
  representativa.
- **Fh12, campos que viajan.** `sigrid/comparativo` (F-020, `COPIA_DE_LA_NECESIDAD`) copia `proide`, `paride`, `cenide`,
  `caaide`, `unimed`, `res`, `tex` y `cod2`. Hay que medir en T0 si el escritorio propaga el cambio del código 2 o de la unidad a
  `dcopro`/`ctrpro`, y según salga congelarlos en una línea comprometida o avisar `linea_en_documentos`.
- **Fh16.** 180501 no tiene líneas adjudicadas: antes del T0 de F-031 hay que adjudicar un comparativo de prueba en 180501, o
  aceptar por escrito que solo lo cubren los unit.
- **Campo 36 y master (revisión, apartado 0.a).** Al guardar una versión del master, Sigrid copia cada línea de `dncpro` a la
  `des` de 8/11 con su `ide` en el campo 36, ordenada por (`pos`, `ide`); el campo 12 es el centro y el 13 la cuenta. T0 de F-031:
  guardar una versión tras escribir por la API y comprobar el enlace y el orden.
- **Cuadre.** El datamart cuadra `PLANIF_JO` casi al 100 % en las obras recientes (Fh11). Hay que verificarlo replicando su
  consulta sobre Sigrid, porque 180501 está congelada en el datamart.
