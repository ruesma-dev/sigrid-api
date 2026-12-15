Revisión completa (pasada 1) · encargo 1 de 4 (corrección funcional contra la spec v6) · HEAD `be2acb1e7331c81d9d2ffb16aafa45121dec864f`

# F-026 · Revisión del dominio: las seis operaciones contra la spec v6

**Veredicto parcial: CAMBIOS.** El código hace, paso a paso, lo que dicen R11f, R11d, R11g, R11c y R12-R17 en el orden de
design §7, con D13 (a), D14 (a), D15 (a), D16 (b) y D17. No he encontrado ninguna desviación de esas reglas. Pero **esas reglas,
combinadas, rompen R21** («repetir la petición es idempotente»): dos familias de peticiones (los propios ejemplos **E** y **G** de
design §7) **vuelven a escribir en cada reintento**. Cada vez mueven la obra o el paquete otra vez y alargan N. La contradicción
está en la spec, y el código la hereda. Hace falta una decisión del humano antes de tocar el código. Ni el implementer ni los
tests lo detectaron: se repiten A, B, C, D y §6, pero no E, F ni G.

**Nivel de rigor:** `critico` (declarado en `features.json`). Este encargo solo cubre la corrección funcional. CHECKPOINTS, la
mutación y la transacción van en los otros encargos. No se ha ejecutado `init.sh` ni la suite completa (lo prohíbe el encargo).
Tests de F-026 de mi alcance (`cabecera`, `paquetes`, `statements`, `models`, `use_case`, `oraculo`, `transaccion`):
**435 passed** en 7,3 s. Ninguna escritura contra Sigrid. Las reproducciones usan el ERP doble `tests/f026_dobles.py` con
`escribir()` de `test_f026_transaccion.py`, es decir, la transacción completa con `commit: true` contra el `Mundo` en memoria.

## Hallazgos

### H1 · ALTA · `mover` combinado con algo que dispara R11d no es idempotente (ejemplo E, D13 (a))

`application/use_cases/planificacion_statements.py:575-578` (paso 1) y `:596-608` (paso 3). R11f es absoluto: deja `plafec` en
`inicio.mes`. R11d, con D13 (a), lo adelanta a continuación al mes editado o al `nuevo_inicio` que cae antes. En el reintento,
`plafec` ya no es `inicio.mes`, así que el paso 1 vuelve a mover m meses y el paso 3 vuelve a ampliar. Con cada reintento,
**todo lo no enviado se retrasa e meses más y N crece e**. Lo contradicen R21, design §7 («Cada paso es absoluto: repetir la
petición da `sin_cambios`») y el porqué de D14 («un reintento tras un corte no mueve dos veces»). Recuérdese que el balanceador
corta a los 230 s.

Reproducción (`repro_idempotencia.py`): la misma petición E (`mover 202605` + 11.02 al 100 % en 202604), confirmada tres veces:

```text
inicial : plafec 20260401 N 9   P 0|0|0.5|1|0|0|0|0|0
envio 1 : actualizado  N 10  P 0|0|0|0.5|1|0|0|0|0|0          (P un mes más tarde: lo pedido)
envio 2 : actualizado  N 11  P 0|0|0|0|0.5|1|0|0|0|0|0        (otro mes más; 2.ª fila de log)
envio 3 : actualizado  N 12  P 0|0|0|0|0|0.5|1|0|0|0|0|0
```

Pasa igual con `mover 202606` + paquete `[P] → 202605`: Q, X, Y y el capítulo bajan un mes por reintento y N sube 10 → 11 → 12.
También con E hacia atrás (`mover 202603` + edición en 202601): N 11 → 13, y todo baja dos meses por reintento.

### H2 · ALTA · Paquete con una partida que además se edita no es idempotente (ejemplo G, D16 (b) + D14 (a))

`planificacion_statements.py:584-591`: S es el primer mes con reparto de **todos** los miembros, editada incluida, como manda
R11g («cuenta para S»). Tras la primera petición, la editada tiene el reparto nuevo, que gana por D16 (b). En el reintento, S sale
de ese reparto, d ≠ 0, y **el resto del paquete se desplaza otra vez**. Reproducción (`repro_idempotencia.py` y
`repro_idempotencia_variantes.py`):

```text
G  (cap 12 → 202610, X 100 % en 202605): envio 1 Y 0|0|0|0|0|0|0|0|0.5|1, N 10 (bien)
                                         envio 2 d=+5: Y …|0.5|1 en 2027-05/06, N 15; envio 3: N 20
G' (cap 12 → 202610, X 100 % en 202611): envio 2 d=-1: Y vuelve un mes atrás
[P, W] → 202607, W (NULL) editada en 202605: envio 1 P +1; envio 2 d=+2: P otros 2 meses
```

Comprobación de conjunto (`repro_ejemplos_dos_veces.py`): cada ejemplo confirmado dos veces da A, B, C, D, F y §6 →
`sin_cambios` (una fila de `log`); **E y G → `actualizado` las dos veces (dos filas de `log`)**.

**Opciones para el humano.** Todas cambian la spec; no las aplico yo.
- H1: (a) D13 (b) para la combinación: rechazar `mes_antes_del_inicio` cuando hay `mover` y algo cae antes del inicio movido.
  Es idempotente. (b) Mantener D13 (a), declarar en el contrato que esas peticiones **no** son idempotentes y exigir a la app
  que relea antes de reintentar. La respuesta ya da `plafec` final ≠ `inicio_pedido`.
- H2: (a) Que S se calcule **sin** las partidas editadas, que se reescriben enteras de todos modos. Así el reintento da d = 0
  salvo que todo el paquete esté editado. Cambia «cuenta para S» de R11g. (b) D16 (a): rechazar `partida_repetida` si la partida
  está editada y además en un paquete, que era la recomendación original. (c) Documentar que no es idempotente.
- En cualquier caso: un test que confirme dos veces cada ejemplo de §7 y exija `sin_cambios` en el segundo envío.

### Observaciones (BAJA, no bloquean)

- **O1.** El aviso `planificacion_alargada.periodos_anteriores` es la N tras ampliar, no la N original
  (`planificacion_statements.py:631`). Con `ampliar 202602` + `fin 202703`: la cabecera dice 9 → 14 y el aviso dice 11 → 14
  (`sondas_respuesta.py`). Es defendible, pero confunde: mejor documentarlo o usar la N original.
- **O2.** Hay dos `filas_desplazadas` con significados distintos. En la respuesta son las no editadas que cambian
  (`update_planificacion_use_case.py:180`). En el aviso de R11d son todas las cadenas no vacías, editadas incluidas. En E: 4
  frente a 5. Es la decisión 5; conviene decirlo en `sigrid_api.md` §8.13.
- **O3.** `partidas_no_enviadas` cuenta también las filas de capítulo (`:181`; con `fin` sale 6 = 5 partidas + capítulo 11).
  R20 habla de «partidas».
- **O4.** Vaciar no da `reparto_no_suma_total` (`planificacion_statements.py:824`), aunque la letra de R15 (|0 − 100| > 0,0001)
  lo pediría. Es la decisión 5, coherente con D3 («100 % o vacía»). Que conste en la spec.

## Verificado sin hallazgo (con lectura del código y sondas en el scratchpad)

- **Orden de §7:** pasos 1-5 en `plan_de_cabecera` y paso 6 en `calcular`, con la cabecera final. S y d se calculan en
  calendario tras mover. Ningún paso acorta N ni retrasa `plafec`, salvo `mover`. R11e se comprueba después del paso 5.
- **Desplazar:** hacia delante pone `0|`. Hacia atrás solo quita `0`: el paso 3 garantiza que las |d| primeras posiciones son
  cero, y el `ValueError` es inalcanzable. Los `0` finales más allá de N se quitan solo en las cadenas de paquetes. Las cadenas
  NULL o vacías no se tocan; las cortas se conservan. Los números se mantienen tal cual (R17).
- **D2/R20:** fuera de los paquetes, una fila no enviada solo cambia por los `0` de R11d, capítulos incluidos. La fila del
  capítulo nunca es miembro del paquete (M112, `descendientes` solo devuelve `tip` 1).
- **Conversión:** porcentaje exacto (≤ 6 + 2 decimales). Importe con R8 en precisión 40, T con `.15g` y `ROUND_HALF_UP`, T
  negativo y T = 0 (`total_partida_cero`, acumulado con R12). Tolerancias en `<=`: `1` exacto en el último mes con movimiento y
  `0` después. Sondas: `formato_numero` da `-0.000000004` → `0`, `0.123456785` → `0.12345679`, `1E+2` → `100`, `-0` → `0`.
- **R16/R19:** `lectura_datamart` coincide con el oráculo (tests de 2.000 casos aleatorios y cadenas reales). Los motivos son
  correctos. R19 solo se calcula con importe y T ≠ 0, en el tramo [primera, última].
- **R12:** acumula todos los fallos. `partida_repetida` por ide o código, en dos paquetes y vía capítulos anidados; editada y
  en paquete no repite (D16 (b)). Los ambiguos llevan `candidatos` (≤ 20). Las partidas de un capítulo sin fila se cuentan en
  `sin_fila`. `obrparpre` es única por (obra, partida, ámbito, fase) según el índice `opaf` de `sigrid_tablas.md`, así que
  `filas_por_paride` no pierde filas.
- **R2 (modelos):** `valor` entero se acepta y booleano no. `1e-7` se rechaza (7 decimales). `extra="forbid"` rechaza
  `nuevo_inicio` y `planificaciones` en la raíz.

## Decisiones 1-9 de `impl_F-026.md`

| # | ¿Cumple? | Nota |
|---|---|---|
| 1 | Sí | No hay `.env.example`; los ajustes están en `settings.py` y en la muestra |
| 2 | Sí | Importa la función de donde está definida |
| 3 | Sí | Coincide con el ejemplo D literal; la tabla de §7 dice «paso 5», pero la lectura es la misma |
| 4 | Sí | R7 dice «partidas nombradas». `paquetes n` = paquetes movidos: R24 no lo precisa (anotar en la spec) |
| 5 | Sí, con O2 y O4 | Lo no numérico cuenta como reparto: es lo prudente (M110: no hay casos) |
| 6 | Sí | R21: sin escribir ni `log` |
| 7 | Sí (pendiente de T20) | Es una lectura tolerante de «letra a letra», solo para el `log`; `planif` y la cabecera se comparan exactos |
| 8 | Sí | R27 |
| 9 | Sí | Más estricto que R22. El árbol (`obrparpar`) no se relee dentro, y design §8 tampoco lo pide |

## Cambios requeridos

1. **Escalar al humano H1 y H2** como contradicciones de la spec v6 (R21 frente a R11f + R11d con D13 (a), y R21 frente a R11g
   con D16 (b) y D14 (a)). Corregir `requirements.md` (R11d/R11g/R21) y `design.md` (§7 ejemplos E y G y «Cada paso es
   absoluto», §11 D13/D16) según lo que decida.
2. Implementar la decisión en `planificacion_statements.py:575-608` (H1) o `:584-591` (H2), o en el contrato si se elige
   documentar.
3. Añadir a `tests/test_f026_transaccion.py` un test parametrizado con los ejemplos A-G y §6 confirmados dos veces: el segundo
   envío tiene que dar `sin_cambios` sin otra fila de `log`, o el error o aviso que decida el humano. Hoy E y G lo incumplirían.
4. (Baja) Documentar O1-O4 en `sigrid_api.md` §8.13 o ajustar el código.

## Propuesta de automejora (para el humano)

Añadir a `reviewer.md`, en la validación contra la spec, este punto: «toda spec que prometa idempotencia trae un test que aplica
cada ejemplo del diseño dos veces por la transacción». Aquí la propiedad se daba por cierta en el texto y solo se probó en los
ejemplos que la cumplían.

Reproducciones (fuera del repositorio, se ejecutan desde la raíz con `.venv/Scripts/python -W ignore <script>`), en
`C:\Users\pgris\AppData\Local\Temp\claude\90f63e28bbee5bac\5471ca9c-00bc-4e25-8ddb-45ce2c0270ac\scratchpad\f026\`:
`repro_idempotencia.py`, `repro_idempotencia_variantes.py`, `repro_ejemplos_dos_veces.py`, `sondas.py`, `sondas_respuesta.py`.
