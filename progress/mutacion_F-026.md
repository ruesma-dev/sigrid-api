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

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test intentaba retocar un `Fila`; lo leído y resuelto es lo que se compara con la relectura de dentro de la transacción (R22) y no puede cambiar por el camino. Test `test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable[fila]`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE FrozenInstanceError · 1 failed`. **Muerto con test nuevo**.

### 2. `application/use_cases/planificacion_statements.py:197` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test intentaba retocar un `Editada`; lo leído y resuelto es lo que se compara con la relectura de dentro de la transacción (R22) y no puede cambiar por el camino. Test `test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable[editada]`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE FrozenInstanceError · 1 failed`. **Muerto con test nuevo**.

### 3. `application/use_cases/planificacion_statements.py:217` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test intentaba retocar un `PaqueteResuelto`; lo leído y resuelto es lo que se compara con la relectura de dentro de la transacción (R22) y no puede cambiar por el camino. Test `test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable[paquete]`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE FrozenInstanceError · 1 failed`. **Muerto con test nuevo**.

### 4. `application/use_cases/planificacion_statements.py:303` [veracidad]

- Original: `if ref.partida is not None:`
- Mutado:   `if ref.partida:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 30000 casos, 0 diferencias (27003 con fallos de resolución). **Por qué:** solo difiere con `ref.partida == 0`, y `PartidaRefIn.partida` es `gt=0, strict=True` (`test_f026_r2_partida_xor_codigo[partida 0]`); `resolver` solo recibe la petición validada por la ruta (ninguna `PartidaRefIn` se construye en producción sin validar: `grep model_construct` solo da `SqlReadRequest`). **Decisión: equivalente por invariante**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 5. `application/use_cases/planificacion_statements.py:315` [veracidad]

- Original: `if ide is not None:`
- Mutado:   `if ide:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** `capitulo(0, None)` tomaba el 0 por «sin ide» y buscaba el código `None`. Test `test_f026_t17_capitulo_cero_es_un_ide_y_no_un_codigo_ausente`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `assert None == Nodo(0, 0, 0, 'RAIZ') · 1 failed`. **Muerto con test nuevo**.

### 6. `application/use_cases/planificacion_statements.py:364` [veracidad]

- Original: `if capitulo is None:`
- Mutado:   `if not capitulo:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 30000 casos, 0 diferencias (26943 con fallos de resolución). **Por qué:** `capitulo` es `Nodo | None` y `Nodo` es un dataclass sin `__bool__` ni `__len__`: toda instancia es verdadera, así que `is None` y `not` coinciden para cualquier valor. **Decisión: equivalente estricto**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 7. `application/use_cases/planificacion_statements.py:632` [veracidad]

- Original: `if p.inicio is None:`
- Mutado:   `if not p.inicio:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 100000 casos, 52 diferencias (1419 con nuevo_inicio fuera de dominio, 42775 sin reparto, 26001 con paquete movido, 21381 con excepción; diferencias dentro del dominio: 0, fuera: 52). **Por qué:** `p.inicio` es `None` o el `nuevo_inicio` del paquete, un `AAAAMM` que el validador `_mes` deja en 200001-210012 (`test_f026_r2_meses_aaaamm`, también para `paquetes`): nunca 0. Las 52 diferencias son TODAS de casos con un `nuevo_inicio` fuera de dominio (0, -1 o 12, metidos a propósito en el 1 % de los paquetes; 0 diferencias dentro del dominio) y aun ahí, en los ejemplos que imprime, los dos fallan: el original con `ValueError` de `desplazar`, el mutante con `periodos_fuera_de_rango`. **Decisión: equivalente por invariante**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 8. `application/use_cases/planificacion_statements.py:679` [entero]

- Original: `return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Mutado:   `return valor.quantize(Decimal(2).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 300000 casos, 0 diferencias. **Por qué:** `quantize` solo usa el EXPONENTE de su argumento: `Decimal(1).scaleb(-d)` y `Decimal(2).scaleb(-d)` tienen los dos exponente `-d`, así que el resultado es el mismo para todo valor y todo `d`. **Decisión: equivalente estricto**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 9. `application/use_cases/planificacion_statements.py:688` [entero]

- Original: `contexto.prec = 40`
- Mutado:   `contexto.prec = 41`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test llegaba al borde de la precisión 40 del total (design §7): con 41, un total de 41 cifras salía en vez de fallar. Test `test_f026_t17_el_total_llega_a_40_cifras_y_no_se_recorta_en_silencio`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE InvalidOperation · 1 failed`. **Muerto con test nuevo**.

### 10. `application/use_cases/planificacion_statements.py:729` [veracidad]

- Original: `return self.primera is None`
- Mutado:   `return not self.primera`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** `Reparto.vacia` se define por `primera is None`; con `primera` 0 el mutante la daba por vacía. Test `test_f026_t17_vacia_es_no_tener_primera_posicion`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `assert True is False (Reparto(primera=0, ...).vacia) · 1 failed`. **Muerto con test nuevo**.

### 11. `application/use_cases/planificacion_statements.py:854` [entero]

- Original: `datamart = lectura.get(posicion, Decimal(0))`
- Mutado:   `datamart = lectura.get(posicion, Decimal(1))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test comparaba con un texto más corto que N: una posición que el texto no trae se lee 0, no 1. Test `test_f026_t17_una_posicion_que_el_texto_no_trae_se_lee_como_cero`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Right contains one more item: {'codigo': 'lectura_datamart_distinta', ...} · 1 failed`. **Muerto con test nuevo**.

### 12. `application/use_cases/planificacion_statements.py:863` [veracidad]

- Original: `if redondeo is not None:`
- Mutado:   `if redondeo:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 60000 casos, 0 diferencias (38830 con aviso de redondeo). **Por qué:** `_peor_redondeo` devuelve `None` o un `dict` con dos claves (`mes`, `diferencia`): nunca un dict vacío, así que `is not None` y la verdad del valor coinciden siempre. **Decisión: equivalente estricto**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 13. `application/use_cases/planificacion_statements.py:874` [entero]

- Original: `contexto.prec = 40`
- Mutado:   `contexto.prec = 41`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test llegaba al borde de la precisión 40 del total (design §7): con 41, un total de 41 cifras salía en vez de fallar. Test `test_f026_t17_el_total_llega_a_40_cifras_y_no_se_recorta_en_silencio`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE InvalidOperation · 1 failed`. **Muerto con test nuevo**.

### 14. `application/use_cases/planificacion_statements.py:896` [entero]

- Original: `contexto.prec = 60`
- Mutado:   `contexto.prec = 61`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** el texto de `planif` no tenía test en el borde de su precisión 60. Test `test_f026_t17_el_texto_admite_60_cifras`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE InvalidOperation · 1 failed`. **Muerto con test nuevo**.

### 15. `application/use_cases/update_planificacion_use_case.py:68` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test intentaba retocar un `_Obra`; lo leído y resuelto es lo que se compara con la relectura de dentro de la transacción (R22) y no puede cambiar por el camino. Test `test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable[obra]`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE FrozenInstanceError · 1 failed`. **Muerto con test nuevo**.

### 16. `application/use_cases/update_planificacion_use_case.py:78` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test intentaba retocar un `Lectura`; lo leído y resuelto es lo que se compara con la relectura de dentro de la transacción (R22) y no puede cambiar por el camino. Test `test_f026_t17_lo_leido_y_lo_resuelto_es_inmutable[lectura]`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE FrozenInstanceError · 1 failed`. **Muerto con test nuevo**.

### 17. `application/use_cases/update_planificacion_use_case.py:261` [booleano]

- Original: `logger.info(json.dumps(traza, ensure_ascii=False, default=str))`
- Mutado:   `logger.info(json.dumps(traza, ensure_ascii=True, default=str))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test de la traza llevaba una letra no ASCII: con `ensure_ascii=True` la `ñ` salía como `\u00f1`. Test `test_f026_t17_la_traza_lleva_las_letras_y_no_sus_escapes`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `assert '"usu": "muñoz"' in '{... "usu": "mu\\u00f1oz" ...}' · 1 failed`. **Muerto con test nuevo**.

### 18. `application/use_cases/update_planificacion_use_case.py:569` [entero]

- Original: `arbol = [Nodo(ide=int(f[0]), padide=int(f[1] or 0), tip=int(f[2] or 0), cod=str(f[3] or ""))`
- Mutado:   `arbol = [Nodo(ide=int(f[0]), padide=int(f[1] or 1), tip=int(f[2] or 0), cod=str(f[3] or ""))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún árbol de los tests traía un `padide` NULL: con `or 1` colgaba del capítulo de ide 1. Test `test_f026_t17_un_padide_nulo_cuelga_de_la_raiz_y_no_del_capitulo_1`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Left contains one more item: 'planificacion_alargada' · 1 failed`. **Muerto con test nuevo**.

### 19. `domain/models/planificacion_models.py:113` [entero]

- Original: `partida: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `partida: int | None = Field(default=None, gt=1, strict=True)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test mandaba la partida de ide 1. Test `test_f026_t17_una_partida_con_ide_1_vale`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Input should be greater than 1 [type=greater_than, input_value=1] · 1 failed`. **Muerto con test nuevo**.

### 20. `domain/models/planificacion_models.py:140` [booleano]

- Original: `capitulo: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `capitulo: int | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test mandaba el capítulo como texto, decimal o booleano. Test `test_f026_t17_el_capitulo_es_un_entero_estricto`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `[200] Failed: DID NOT RAISE ValidationError · 1 failed`. **Muerto con test nuevo**.

### 21. `domain/models/planificacion_models.py:141` [entero]

- Original: `codigo_capitulo: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `codigo_capitulo: str | None = Field(default=None, min_length=2, max_length=24)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test mandaba un código de capítulo de un carácter. Test `test_f026_t17_codigo_de_capitulo_de_un_caracter`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `String should have at least 2 characters [input_value='1'] · 1 failed`. **Muerto con test nuevo**.

### 22. `domain/models/planificacion_models.py:177` [veracidad]

- Original: `return None if valor is None else _mes_aaaamm(valor)`
- Mutado:   `return None if not valor else _mes_aaaamm(valor)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** con otra operación en la petición, un `fin` 0 se aceptaba y se perdía en silencio. Test `test_f026_t17_fin_cero_es_un_mes_no_valido_y_no_un_fin_ausente`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `Failed: DID NOT RAISE ValidationError · 1 failed`. **Muerto con test nuevo**.

### 23. `domain/models/planificacion_models.py:181` [entero]

- Original: `database: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `database: str = Field(..., min_length=2, max_length=128)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Hueco real:** ningún test mandaba una base de un carácter. Test `test_f026_t17_base_de_un_caracter`, `tests/test_f026_mutacion.py` (`7c7bc33`). RED sobre el mutante: `String should have at least 2 characters [input_value='r'] · 1 failed`. **Muerto con test nuevo**.

### 24. `domain/models/planificacion_models.py:204` [veracidad]

- Original: `cabecera is not None and cabecera.inicio is not None,`
- Mutado:   `cabecera and cabecera.inicio is not None,`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 100000 casos, 0 diferencias (44344 válidas). **Por qué:** `cabecera` es `CabeceraIn | None` y un `BaseModel` de pydantic no define `__bool__` ni `__len__`: siempre es verdadero; el elemento de la lista pasa a ser `None` en vez de `False`, y `any()` los trata igual. **Decisión: equivalente estricto**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

### 25. `domain/models/planificacion_models.py:205` [veracidad]

- Original: `cabecera is not None and cabecera.fin is not None,`
- Mutado:   `cabecera is not None and cabecera.fin,`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano** (worktree desechable, tests `test_f026_*`): exit 0, `646 passed, 3 skipped`. **Diferencial** (`progress/mutacion_F-026_diferencial.py`, semilla 20261215, original contra mutante cargados en memoria): 100000 casos, 0 diferencias (44327 válidas). **Por qué:** tras su validador, `fin` es `None` o un `AAAAMM` entre 200001 y 210012 (el 0 lo rechaza: lo prueba ahora `test_f026_t17_fin_cero_es_un_mes_no_valido_y_no_un_fin_ausente`), y la verdad de un mes así es la de `is not None`. El diferencial manda también 0, -1, `False`, `0.0` y textos. **Decisión: equivalente por invariante**, pendiente de la aceptación escrita del humano (nivel crítico). Aplicado junto a los otros seis, la suite entera: ver «Pasada de campaña» de `impl_F-026.md`.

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

