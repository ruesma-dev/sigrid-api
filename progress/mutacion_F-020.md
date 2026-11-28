<!-- progress/mutacion_F-020.md -->
# F-020 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-020 --rama feature/F-020-alta-comparativo --workers 1
--con-seleccion --timeout 2400 --incremental` el 2026-11-28 07:35 (la cabecera de la herramienta no copia `--rama`,
`--timeout` ni `--incremental`). El `--incremental` cayó a **campaña completa** porque el delta desde la pasada 1
(`ff07820`) toca producción. Esta es la **pasada 2**; la pasada 1, al final.

## Alcance

Origen del diff: **rama** (`73d75291039d5bface0a73ff1edfc79d9700962a` .. `feature/F-020-alta-comparativo`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `application/use_cases/comparativo_statements.py` | 1009 | 247 |
| `application/use_cases/create_comparativo_use_case.py` | 783 | 241 |
| `config/settings.py` | 16 | 4 |
| `domain/models/comparativo_models.py` | 252 | 107 |
| `function_app.py` | 72 | 8 |
| **Total** | **2132** | **607** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 607 |
| Mutantes evaluados | 203 |
| Muertos | 196 |
| Supervivientes | 7 (0 podados sin ejecutar, 7 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 35379.0 s |
| SHA de HEAD medido | `ff07820b5bc39f7e9b0c054f4da47a429d923382` |
| Línea base (s) — `.` | 1152.7 |
| Media por mutante evaluado (s) | 174.3 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 607 generados → 338 candidatos, uno por línea |
| Muestreo | sí — 203 de 338 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 338 candidatos, acotado a [100, 300] |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `ff07820b5bc39f7e9b0c054f4da47a429d923382` |
| Medición del mapa (s) | `.`: 1696.4 |
| Tests en la suite | `.`: 6554 |
| Tamaño medio del subconjunto | 50.8 tests (167 mutantes) |
| Revalidados con la suite entera | 7 (2 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 701.3 (43 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `application/use_cases/comparativo_statements.py:213` [entero]

- Original: `contexto.prec = 60`
- Mutado:   `contexto.prec = 61`
- Juicio: MEDIDO

#### Análisis (corregido el 2026-11-28, CR1 de la revisión de evidencias)

> **El análisis anterior era falso.** «Ningún producto ni cociente necesita 60 dígitos» no valía:
> `(importe / can).quantize(1E-10)` pide las cifras enteras del cociente + 10, y el modelo no acotaba importes. El
> reviewer lo distinguió (anexo §E bis): `dto` 10, `precio_neto` 0,9, `importe` 5e44 y una línea de `cantidad`
> 0,000001 → **original `decimal.InvalidOperation` → HTTP 500**, mutante → 400 `ofertas_no_validas`. Mi diferencial
> solo usaba importes realistas. **No es equivalente** en el dominio de entonces. Cerrado con la **cota de 10^12**
> (CR2, `ee4b7a2`; R24c): dentro de ella el cociente mayor es 10^12 / 10^-6 = 10^18 (19 cifras + 10 ≤ 60) y la
> equivalencia se vuelve a medir en la campaña nueva (pasada 3), arriba.

### 2. `application/use_cases/comparativo_statements.py:522` [veracidad]

- Original: `if iva is None:`
- Mutado:   `if not iva:`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0 en las dos campañas. **Equivalente:** `ivas.get(...)` devuelve `None` o la tupla
> `(ide, tasa)` que arma el único productor (`create_comparativo_use_case.py:455`, siempre de dos elementos); una
> tupla de dos elementos es verdadera aunque valga `(0, 0)` (medido: `not (0, 0)` → `False`), así que `is None` y
> `not iva` separan lo mismo. Decisión: equivalente; **lo decide el humano**.

### 3. `application/use_cases/create_comparativo_use_case.py:558` [veracidad]

- Original: `if idempotente is not None:`
- Mutado:   `if idempotente:`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0, 321 passed. **Equivalente:** `_idempotencia` devuelve `None` o un
> `ComparativoResultado`, un `BaseModel` sin `__bool__` ni `__len__` (medido), cuyas instancias son siempre
> verdaderas; el camino idempotente dentro de la transacción (`test_f020_r31_*` de `test_f020_transaccion.py`) sigue
> devolviendo `idempotente` con el mutante. Decisión: equivalente; **lo decide el humano**.

### 4. `application/use_cases/create_comparativo_use_case.py:563` [booleano]

- Original: `filas = leer(cs.max_cod(emp=request.empresa, tip=tip, prefijo=prefijo, bloquear=True))`
- Mutado:   `filas = leer(cs.max_cod(emp=request.empresa, tip=tip, prefijo=prefijo, bloquear=False))`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real del doble:** CR1.r1 hizo que el cursor doble renombrase `tx_` a toda
> lectura de fuera, así que un `MAX` sin `UPDLOCK, HOLDLOCK` dentro de la transacción pasaba por EC2. Arreglo
> (`2cdb683`): el doble solo admite dentro las lecturas de la idempotencia (EC1 = LC13, LC13A-C) y falla con
> cualquier otra; test `test_f020_t15_dentro_de_la_transaccion_el_max_va_bloqueado`. RED con el mutante: `1 failed`
> · `AssertionError: Lectura de fuera dentro de la transaccion: SELECT MAX(TRY_CONVERT(int, SUBSTRING(cod, ...`.
> Decisión: **muerto con test nuevo**.

### 5. `domain/models/comparativo_models.py:89` [entero]

- Original: `return max(0, -int(exponente)) if isinstance(exponente, int) else 0`
- Mutado:   `return max(1, -int(exponente)) if isinstance(exponente, int) else 0`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0 en las dos campañas. **Equivalente, medido:** `_decimales` solo lo usa
> `_como_mucho` con topes 2, 6 y 10; el mutante solo cambia los valores con 0 decimales a 1, y 1 no pasa de ningún
> tope. Diferencial sobre **600.009 valores × 3 topes: 0 diferencias** (`dif_decimales.py`). Decisión: equivalente;
> **lo decide el humano**.

### 6. `domain/models/comparativo_models.py:158` [booleano]

- Original: `cuota_iva: float = Field(..., ge=0, strict=True)`
- Mutado:   `cuota_iva: float = Field(..., ge=0, strict=False)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** ningún test mandaba un total como texto. Test
> `test_f020_t15_totales_estrictos_y_referencia_de_una_letra` (`"cuota_iva": "6.3"` se rechaza). RED con el
> mutante: `1 failed` · `Failed: DID NOT RAISE ValidationError`. Decisión: **muerto con test nuevo** (`2cdb683`).

### 7. `domain/models/comparativo_models.py:189` [entero]

- Original: `referencia_externa: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `referencia_externa: str = Field(..., min_length=2, max_length=128)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** ningún test probaba el mínimo de `referencia_externa`. El mismo test
> admite `"X"`. RED con el mutante: `1 failed` · `ValidationError: 1 validation error for ComparativoRequest`.
> Decisión: **muerto con test nuevo** (`2cdb683`).

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `application/use_cases/comparativo_statements.py:213` | entero | superviviente | 0 |
| `application/use_cases/comparativo_statements.py:522` | veracidad | superviviente | 0 |
| `application/use_cases/create_comparativo_use_case.py:558` | veracidad | superviviente | 0 |
| `application/use_cases/create_comparativo_use_case.py:563` | booleano | superviviente | 0 |
| `domain/models/comparativo_models.py:89` | entero | superviviente | 0 |
| `domain/models/comparativo_models.py:158` | booleano | superviviente | 0 |
| `domain/models/comparativo_models.py:189` | entero | superviviente | 0 |


## Pasada 1 (`0e1ebb1`, 2026-11-26 23:38 → 2026-11-27 21:09)

Orden: `--workers 1 --con-seleccion --timeout 2400`, con 35,1 GB libres al lanzar. **205 evaluados (de 611
generados, 341 candidatos), 169 muertos, 33 supervivientes, 3 timeouts, 0 indeterminados**, 76.370,9 s (media 372,5
s por mutante; base 1.510,6 s; mapa 1.978,1 s; 27 revalidados con la suite entera, 5 murieron). Todos los no muertos
con código 0 o `timeout`: ningún `exit 5`. Dos intentos previos sin veredicto: 4 workers (`exit 3`, base sin terminar
en 2.400 s) y 2 workers con selección (matado por falta de memoria al medir el mapa).

**Reproducción a mano** de los 36 (`repro.py`, scratchpad): los 36 con exit 0 (los 3 timeouts, también: en serie
duran 5 s; fue la suite entera bajo carga). Cierre:

| Cierre | Líneas | Cómo |
|---|---|---|
| Test nuevo (31) | statements :130, :232, :239, :402, :417, :444, :528, :883, :990; use case :112, :214, :215, :274, :427, :455, :478, :528, :738; models :105, :123, :134, :171-:173, :187, :192-:194, :197-:199 | `tests/test_f020_mutacion.py` (`ca76c80`); RED: cada uno `1 failed` con el mutante aplicado (`repro2.txt`) |
| Código muerto quitado (2) | statements :952 (el `bloquear` de `idempotencia`: EC1 = LC13), use case :441 (clave `ide` de los entes, que nadie lee) | `ff07820`; el mutante deja de existir |
| Equivalente (3) | statements :522, models :89 (ver pasada 2) y use case :402 (`o.empleado is not None` → `o.empleado`: el modelo rechaza `""` y `"   "`, test `..._empleado_vacio_no_llega_al_caso_de_uso`) | **los decide el humano** |

Trazas RED de muestra (`repro2.txt`): :239 `assert [('L2', 36.0)] == [('L2', 9.0)]`; :214 `assert 202000.0 ==
2000.0`; :274 `IndexError: list index out of range`; :478 `assert [None] == ['']`; :528 (use case) `assert [(700,
700), (500, 500)] == [(700, 3), (500, 1)]`; :738 `ComparativoError: La relectura antes del COMMIT no cuadra`.
