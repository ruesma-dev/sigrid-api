<!-- progress/mutacion_F-020.md -->
# F-020 · Campaña de mutación

Pasada 3 (tras la cota de CR2). Generado por `python -m harness.mutacion --feature F-020 --rama feature/F-020-alta-comparativo --workers 1 --con-seleccion --timeout 2400` (28,0 GB libres al lanzar) el 2026-11-29 00:35.

## Alcance

Origen del diff: **rama** (`73d75291039d5bface0a73ff1edfc79d9700962a` .. `feature/F-020-alta-comparativo`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `application/use_cases/comparativo_statements.py` | 1009 | 247 |
| `application/use_cases/create_comparativo_use_case.py` | 783 | 241 |
| `config/settings.py` | 16 | 4 |
| `domain/models/comparativo_models.py` | 258 | 109 |
| `function_app.py` | 72 | 8 |
| **Total** | **2138** | **609** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 609 |
| Mutantes evaluados | 204 |
| Muertos | 192 |
| Supervivientes | 11 (0 podados sin ejecutar, 11 medidos) |
| Timeouts | 1 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: campaña en serie, el reloj ya midió a cada mutante a solas |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 41015.8 s |
| SHA de HEAD medido | `788c8dae15a402f901c252eed8cc8948f489c275` |
| Línea base (s) — `.` | 1306.7 |
| Media por mutante evaluado (s) | 201.1 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 609 generados → 339 candidatos, uno por línea |
| Muestreo | sí — 204 de 339 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 339 candidatos, acotado a [100, 300] |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `788c8dae15a402f901c252eed8cc8948f489c275` |
| Medición del mapa (s) | `.`: 1988.9 |
| Tests en la suite | `.`: 6571 |
| Tamaño medio del subconjunto | 53.8 tests (162 mutantes) |
| Revalidados con la suite entera | 7 (2 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 711.4 (49 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `application/use_cases/comparativo_statements.py:183` [veracidad]

- Original: `if necesidad is not None:`
- Mutado:   `if necesidad:`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0, 336 passed. **Hueco real del test, no del código:** el ayudante `_fallo` mete `necesidad` cuando se la pasan; ningún test lo llamaba con 0. Test `test_f020_t15_p3_el_fallo_de_linea_lleva_su_necesidad_aunque_sea_0` (`tests/test_f020_mutacion.py` (`04a3828`)). RED con el mutante: `1 failed` · `KeyError: 'necesidad'`. Decisión: **muerto con test nuevo**.

### 2. `application/use_cases/comparativo_statements.py:213` [entero]

- Original: `contexto.prec = 60`
- Mutado:   `contexto.prec = 61`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0, 336 y 340 passed. Corrección del CR1: fuera de la cota **no** era equivalente (anexo §E bis de la revisión: `importe` 5e44 + `cantidad` 0,000001 → 500 el original, 400 el mutante). **Dentro de la cota de 10^12 (CR2, `ee4b7a2`) sí lo es, buscado con la entrada que lo distinguiría:** (1) `borde_cota.py`, 60.000 cuadres con los BORDES que admite el modelo (10^12, 0, 0,000001, netos de 10 decimales, `dto` 0,01/99,99, float mínimo): el original no lanza nunca y el mutante da lo mismo, **0 diferencias**; (2) cuentas: todo es exacto en 60 cifras salvo `importe / can`, cuyo cociente mayor es 10^18 (19 cifras enteras, `quantize(1E-10)` pide 29); el doble redondeo 60/61 solo cambiaría algo con un cociente a < 10^-41 de un medio paso de 10^-10, y con divisor ≤ 10^18 la distancia es 0 (empate exacto en las dos) o ≥ 5·10^-29. Decisión: equivalente dentro de la cota; **lo decide el humano**.

### 3. `application/use_cases/comparativo_statements.py:522` [veracidad]

- Original: `if iva is None:`
- Mutado:   `if not iva:`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0 en las tres pasadas. **Equivalente:** `ivas.get(...)` devuelve `None` o la tupla `(ide, tasa)` de dos elementos que arma el único productor (`create_comparativo_use_case.py:455`); una tupla de dos es verdadera aunque valga `(0, 0)` (medido: `not (0, 0)` → `False`). Decisión: equivalente; **lo decide el humano**.

### 4. `application/use_cases/create_comparativo_use_case.py:558` [veracidad]

- Original: `if idempotente is not None:`
- Mutado:   `if idempotente:`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0 en las dos últimas pasadas. **Equivalente:** `_idempotencia` devuelve `None` o un `ComparativoResultado`, `BaseModel` sin `__bool__` ni `__len__` (medido): siempre verdadero; el camino idempotente dentro de la transacción sigue devolviendo `idempotente` con el mutante. Decisión: equivalente; **lo decide el humano**.

### 5. `domain/models/comparativo_models.py:113` [booleano]

- Original: `precio_referencia: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)`
- Mutado:   `precio_referencia: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=False)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** ningún test mandaba `precio_referencia` como texto. Test `test_f020_t15_p3_precios_estrictos` (`tests/test_f020_mutacion.py` (`04a3828`)). RED: `1 failed` · `DID NOT RAISE ValidationError`. **Muerto con test nuevo**.

### 6. `domain/models/comparativo_models.py:125` [booleano]

- Original: `precio: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)`
- Mutado:   `precio: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=False)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** ningún test mandaba `precio` como texto. El mismo test. RED: `1 failed` · `DID NOT RAISE ValidationError`. **Muerto con test nuevo**.

### 7. `domain/models/comparativo_models.py:156` [veracidad]

- Original: `return self.precio if self.precio_neto is None else self.precio_neto`
- Mutado:   `return self.precio if not self.precio_neto else self.precio_neto`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** un `precio_neto` 0 con `dto` es el neto. Test `test_f020_t15_p3_neto_cero_es_cero` (`tests/test_f020_mutacion.py` (`04a3828`)). RED: `1 failed` · `assert 10.0 == 0.0`. **Muerto con test nuevo**.

### 8. `domain/models/comparativo_models.py:181` [entero]

- Original: `empleado: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `empleado: str | None = Field(default=None, min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** el máximo del `empleado` de la oferta. Test `test_f020_t15_p3_mas_limites_de_la_peticion` (`tests/test_f020_mutacion.py` (`04a3828`)). RED: `DID NOT RAISE ValidationError`. **Muerto con test nuevo**.

### 9. `domain/models/comparativo_models.py:201` [booleano]

- Original: `fecha: int = Field(..., strict=True)`
- Mutado:   `fecha: int = Field(..., strict=False)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** la `fecha` de la cabecera como texto. El mismo test. RED: `DID NOT RAISE ValidationError`. **Muerto con test nuevo**.

### 10. `domain/models/comparativo_models.py:202` [entero]

- Original: `resumen: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `resumen: str = Field(..., min_length=2, max_length=128)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** el mínimo del `resumen`. El mismo test. RED: `ValidationError: 1 validation error for ComparativoRequest`. **Muerto con test nuevo**.

### 11. `domain/models/comparativo_models.py:203` [entero]

- Original: `actividad: str = Field(..., min_length=1, max_length=24)`
- Mutado:   `actividad: str = Field(..., min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis

> **Reproducido a mano:** exit 0. **Hueco real:** el máximo de `actividad`. El mismo test. RED: `DID NOT RAISE ValidationError`. **Muerto con test nuevo**.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `application/use_cases/comparativo_statements.py:183` | veracidad | superviviente | 0 |
| `application/use_cases/comparativo_statements.py:213` | entero | superviviente | 0 |
| `application/use_cases/comparativo_statements.py:444` | booleano | timeout | timeout |
| `application/use_cases/comparativo_statements.py:522` | veracidad | superviviente | 0 |
| `application/use_cases/create_comparativo_use_case.py:558` | veracidad | superviviente | 0 |
| `domain/models/comparativo_models.py:113` | booleano | superviviente | 0 |
| `domain/models/comparativo_models.py:125` | booleano | superviviente | 0 |
| `domain/models/comparativo_models.py:156` | veracidad | superviviente | 0 |
| `domain/models/comparativo_models.py:181` | entero | superviviente | 0 |
| `domain/models/comparativo_models.py:201` | booleano | superviviente | 0 |
| `domain/models/comparativo_models.py:202` | entero | superviviente | 0 |
| `domain/models/comparativo_models.py:203` | entero | superviviente | 0 |

## Timeouts

Campaña sin repaso en serie: con un solo evaluador el reloj ya midió a cada mutante a solas, así que estos timeouts son suyos.

- `application/use_cases/comparativo_statements.py:444` [booleano] @dataclass(frozen=True) -> @dataclass(frozen=False)
  **No se reproduce como timeout:** a mano muere en 5,1 s y 3,1 s (`repro5.txt`, `repro6.txt`: `1 failed` · `DID NOT RAISE FrozenInstanceError`, `test_f020_t15_resueltas_y_obra_inmutables`, de la pasada 1). El reloj de 2.400 s lo agotó la carga de la máquina (campaña de `facturas` con 3 workers a la vez). Veredicto real: **muerto**.

## Pasada 2 (historia: `ff07820`, 2026-11-28, 30,8 GB libres)

`--incremental` que cayó a completa: **203 evaluados, 196 muertos, 7 supervivientes, 0 timeouts**, 35.379 s (174,3 s
por mutante; base 1.152,7 s; mapa 1.696,4 s). Reproducidos a mano los 7: use case :563, models :158 y :189 **muertos
con test nuevo** (`2cdb683`; :563 con el doble endurecido); statements :522, use case :558 y models :89
**equivalentes** (ver pasada 3 y el anexo de la revisión); statements :213 **no** era equivalente (CR1): ver arriba.

## Pasada 1 (historia) (`0e1ebb1`, 2026-11-26 23:38 → 2026-11-27 21:09)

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
