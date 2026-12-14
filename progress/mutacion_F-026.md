<!-- progress/mutacion_F-026.md -->
# F-026 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-026 --workers 1 --con-seleccion` el 2026-12-14 23:41.

## Alcance

Origen del diff: **rama** (`8431961d16e638395ab65452ea14cf9f1a963aec` .. `feature/F-026-planificacion-valorada`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `application/use_cases/planificacion_statements.py` | 980 | 414 |
| `application/use_cases/update_planificacion_use_case.py` | 579 | 145 |
| `config/settings.py` | 10 | 2 |
| `domain/models/planificacion_models.py` | 242 | 91 |
| `function_app.py` | 73 | 8 |
| **Total** | **1884** | **660** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 660 |
| Mutantes evaluados | 194 |
| Muertos | 169 |
| Supervivientes | 25 (0 podados sin ejecutar, 25 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 5063.7 s |
| SHA de HEAD medido | `aec1f943f4d8bec278e5f79fa461d3a6e32877f4` |
| Línea base (s) — `.` | 51.1 |
| Media por mutante evaluado (s) | 26.1 |
| Timeout efectivo por mutante (s) | 900 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 900 |
| Workers | 1 |
| Un mutante por línea | sí — 660 generados → 323 candidatos, uno por línea |
| Muestreo | sí — 194 de 323 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 323 candidatos, acotado a [100, 300] |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `aec1f943f4d8bec278e5f79fa461d3a6e32877f4` |
| Medición del mapa (s) | `.`: 128.8 |
| Tests en la suite | `.`: 649 |
| Tamaño medio del subconjunto | 70.8 tests (164 mutantes) |
| Revalidados con la suite entera | 16 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 38.1 (46 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `application/use_cases/planificacion_statements.py:186` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 2. `application/use_cases/planificacion_statements.py:197` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 3. `application/use_cases/planificacion_statements.py:217` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 4. `application/use_cases/planificacion_statements.py:303` [veracidad]

- Original: `if ref.partida is not None:`
- Mutado:   `if ref.partida:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 5. `application/use_cases/planificacion_statements.py:315` [veracidad]

- Original: `if ide is not None:`
- Mutado:   `if ide:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 6. `application/use_cases/planificacion_statements.py:364` [veracidad]

- Original: `if capitulo is None:`
- Mutado:   `if not capitulo:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 7. `application/use_cases/planificacion_statements.py:632` [veracidad]

- Original: `if p.inicio is None:`
- Mutado:   `if not p.inicio:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 8. `application/use_cases/planificacion_statements.py:679` [entero]

- Original: `return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Mutado:   `return valor.quantize(Decimal(2).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 9. `application/use_cases/planificacion_statements.py:688` [entero]

- Original: `contexto.prec = 40`
- Mutado:   `contexto.prec = 41`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 10. `application/use_cases/planificacion_statements.py:729` [veracidad]

- Original: `return self.primera is None`
- Mutado:   `return not self.primera`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 11. `application/use_cases/planificacion_statements.py:854` [entero]

- Original: `datamart = lectura.get(posicion, Decimal(0))`
- Mutado:   `datamart = lectura.get(posicion, Decimal(1))`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 12. `application/use_cases/planificacion_statements.py:863` [veracidad]

- Original: `if redondeo is not None:`
- Mutado:   `if redondeo:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 13. `application/use_cases/planificacion_statements.py:874` [entero]

- Original: `contexto.prec = 40`
- Mutado:   `contexto.prec = 41`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 14. `application/use_cases/planificacion_statements.py:896` [entero]

- Original: `contexto.prec = 60`
- Mutado:   `contexto.prec = 61`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 15. `application/use_cases/update_planificacion_use_case.py:68` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 16. `application/use_cases/update_planificacion_use_case.py:78` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 17. `application/use_cases/update_planificacion_use_case.py:261` [booleano]

- Original: `logger.info(json.dumps(traza, ensure_ascii=False, default=str))`
- Mutado:   `logger.info(json.dumps(traza, ensure_ascii=True, default=str))`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 18. `application/use_cases/update_planificacion_use_case.py:569` [entero]

- Original: `arbol = [Nodo(ide=int(f[0]), padide=int(f[1] or 0), tip=int(f[2] or 0), cod=str(f[3] or ""))`
- Mutado:   `arbol = [Nodo(ide=int(f[0]), padide=int(f[1] or 1), tip=int(f[2] or 0), cod=str(f[3] or ""))`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 19. `domain/models/planificacion_models.py:113` [entero]

- Original: `partida: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `partida: int | None = Field(default=None, gt=1, strict=True)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 20. `domain/models/planificacion_models.py:140` [booleano]

- Original: `capitulo: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `capitulo: int | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 21. `domain/models/planificacion_models.py:141` [entero]

- Original: `codigo_capitulo: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `codigo_capitulo: str | None = Field(default=None, min_length=2, max_length=24)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 22. `domain/models/planificacion_models.py:177` [veracidad]

- Original: `return None if valor is None else _mes_aaaamm(valor)`
- Mutado:   `return None if not valor else _mes_aaaamm(valor)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 23. `domain/models/planificacion_models.py:181` [entero]

- Original: `database: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `database: str = Field(..., min_length=2, max_length=128)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 24. `domain/models/planificacion_models.py:204` [veracidad]

- Original: `cabecera is not None and cabecera.inicio is not None,`
- Mutado:   `cabecera and cabecera.inicio is not None,`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 25. `domain/models/planificacion_models.py:205` [veracidad]

- Original: `cabecera is not None and cabecera.fin is not None,`
- Mutado:   `cabecera is not None and cabecera.fin,`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `application/use_cases/planificacion_statements.py:186` | booleano | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:197` | booleano | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:217` | booleano | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:303` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:315` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:364` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:632` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:679` | entero | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:688` | entero | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:729` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:854` | entero | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:863` | veracidad | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:874` | entero | superviviente | 0 |
| `application/use_cases/planificacion_statements.py:896` | entero | superviviente | 0 |
| `application/use_cases/update_planificacion_use_case.py:68` | booleano | superviviente | 0 |
| `application/use_cases/update_planificacion_use_case.py:78` | booleano | superviviente | 0 |
| `application/use_cases/update_planificacion_use_case.py:261` | booleano | superviviente | 0 |
| `application/use_cases/update_planificacion_use_case.py:569` | entero | superviviente | 0 |
| `domain/models/planificacion_models.py:113` | entero | superviviente | 0 |
| `domain/models/planificacion_models.py:140` | booleano | superviviente | 0 |
| `domain/models/planificacion_models.py:141` | entero | superviviente | 0 |
| `domain/models/planificacion_models.py:177` | veracidad | superviviente | 0 |
| `domain/models/planificacion_models.py:181` | entero | superviviente | 0 |
| `domain/models/planificacion_models.py:204` | veracidad | superviviente | 0 |
| `domain/models/planificacion_models.py:205` | veracidad | superviviente | 0 |

