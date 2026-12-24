<!-- progress/mutacion_F-023.md -->
# F-023 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-023 --workers 1 --con-seleccion` el 2026-12-24 00:00.

## Alcance

Origen del diff: **rama** (`75ac2f540534e0fdd6648fe7752edb27b06c91d7` .. `feature/F-023-presupuesto-obra`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `application/use_cases/presupuesto_compras.py` | 92 | 35 |
| `application/use_cases/presupuesto_statements.py` | 1091 | 390 |
| `application/use_cases/presupuesto_textos.py` | 366 | 192 |
| `application/use_cases/update_presupuesto_use_case.py` | 647 | 190 |
| `config/settings.py` | 9 | 4 |
| `domain/models/presupuesto_models.py` | 320 | 164 |
| `function_app.py` | 73 | 8 |
| **Total** | **2598** | **983** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 983 |
| Mutantes evaluados | 285 |
| Muertos | 223 |
| Supervivientes | 62 (0 podados sin ejecutar, 62 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 19289.4 s |
| SHA de HEAD medido | `99616ef096e303fc4cf91df356fee900919e1b2a` |
| Línea base (s) — `.` | 100.6 |
| Media por mutante evaluado (s) | 67.7 |
| Timeout efectivo por mutante (s) | 3600 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 3600 |
| Workers | 1 |
| Un mutante por línea | sí — 983 generados → 474 candidatos, uno por línea |
| Muestreo | sí — 285 de 474 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 474 candidatos, acotado a [100, 300] |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `99616ef096e303fc4cf91df356fee900919e1b2a` |
| Medición del mapa (s) | `.`: 319.7 |
| Tests en la suite | `.`: 5421 |
| Tamaño medio del subconjunto | 48.9 tests (243 mutantes) |
| Revalidados con la suite entera | 47 (4 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 98.7 (89 mutantes) |
| Tests del arnés excluidos | 104 ficheros (manifiesto v1.18.0) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.
- La **línea base** se midió **sin los tests del arnés** que lista «Tests del arnés», con `--ignore`, igual que el mapa y cada juicio con la suite entera: su tiempo es el medido así, y el **timeout** por mutante se deriva de esa línea base. Esos tests no ejecutan código del proyecto y no pueden matar sus mutantes; `--con-tests-del-arnes` los vuelve a correr.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `application/use_cases/presupuesto_compras.py:62` [booleano]

- Original: `for linea, f in zip(lineas, factores, strict=True) if f is not None), Decimal(0))`
- Mutado:   `for linea, f in zip(lineas, factores, strict=False) if f is not None), Decimal(0))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF 50.000 casos de `precio_compras`, 0 dif.; canario `l`: 37 llamadas, largos siempre iguales (`factores` sale de `lineas`). **Por qué:** las dos secuencias del `zip` tienen siempre el mismo largo (una sale de la otra, o del `SELECT` de 9 columnas). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 2. `application/use_cases/presupuesto_compras.py:65` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 3. `application/use_cases/presupuesto_statements.py:226` [booleano]

- Original: `def arbol(self, obride: int, *, desde: int, pagina: int, bloqueo: bool = False) -> tuple[str, list[Any]]:`
- Mutado:   `def arbol(self, obride: int, *, desde: int, pagina: int, bloqueo: bool = True) -> tuple[str, list[Any]]:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_le4_sin_bloqueo_por_defecto` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 4. `application/use_cases/presupuesto_statements.py:338` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 5. `application/use_cases/presupuesto_statements.py:364` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 6. `application/use_cases/presupuesto_statements.py:381` [veracidad]

- Original: `return self.ide is None`
- Mutado:   `return not self.ide`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 85.430 lecturas de `ide`, 0 a 0; control negativo: `Resuelto(ide=0).nuevo` dispara el canario. **Por qué:** solo difieren si un nodo de `obrparpar` tiene `ide` 0; la petición no puede traerlo (`gt=0`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. **Lectura en Sigrid** (líder, `consultar_sigrid`, 2026-12-24 09:24, solo lectura): `SELECT COUNT(*) FROM dbo.obrparpar WHERE ide = 0` → **0 nodos con `ide` 0**; `MIN(ide)` → **1**. Cerrado con dato. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 7. `application/use_cases/presupuesto_statements.py:384` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 8. `application/use_cases/presupuesto_statements.py:428` [veracidad]

- Original: `if existente is None:`
- Mutado:   `if not existente:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 174, 0 falsos (`Nodo` sin `__bool__`/`__len__`). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 9. `application/use_cases/presupuesto_statements.py:437` [veracidad]

- Original: `if padre is None:`
- Mutado:   `if not padre:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 28.360, 0 falsos (tupla de 2). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 10. `application/use_cases/presupuesto_statements.py:471` [veracidad]

- Original: `if entrada.padre_codigo is not None:`
- Mutado:   `if entrada.padre_codigo:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 327, 0 `''`; DIF `resolver` sobre 2.006 peticiones validas, 0 dif.; el modelo rechaza las 15.141 `padre_codigo ''` del corpus. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 11. `application/use_cases/presupuesto_statements.py:515` [veracidad]

- Original: `if resuelto is None:`
- Mutado:   `if not resuelto:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 28.534, 0 falsos (`Resuelto` dataclass). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 12. `application/use_cases/presupuesto_statements.py:590` [veracidad]

- Original: `assert resuelto is not None`
- Mutado:   `assert resuelto`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 14.156, 0 falsos. **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 13. `application/use_cases/presupuesto_statements.py:639` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 14. `application/use_cases/presupuesto_statements.py:662` [veracidad]

- Original: `if entrada.unidad is not None and not _igual(existente.unimed, entrada.unidad):`
- Mutado:   `if entrada.unidad and not _igual(existente.unimed, entrada.unidad):`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_unidad_vacia_borra_la_unidad` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 15. `application/use_cases/presupuesto_statements.py:719` [entero]

- Original: `can_antes: Decimal = Decimal(0)`
- Mutado:   `can_antes: Decimal = Decimal(1)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario en la fábrica del valor por defecto durante la suite entera: 0 usos en 5.457 tests (control: el defecto de `pre_antes` sí dispara, 5 veces, solo desde `test_f023_topes`). Los dos constructores de producción pasan los dos campos. **Código muerto:** los defectos `Decimal(0)` de `PlanFila.can_antes` y `pre_antes` no los usa la producción. Decisión: **quitados** en `62bd06f` (el mutante ya no existe; la reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) juzga los 61 restantes). Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 16. `application/use_cases/presupuesto_statements.py:735` [logico]

- Original: `return (self.nueva or self.cambia_can or self.cambia_pre or self.cambia_des or self.borrar_med`
- Mutado:   `return (self.nueva or self.cambia_can and self.cambia_pre or self.cambia_des or self.borrar_med`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `2 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_cambia_con_solo_un_cambio` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 17. `application/use_cases/presupuesto_statements.py:779` [veracidad]

- Original: `if entrada.medicion is not None:`
- Mutado:   `if entrada.medicion:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_medicion_cero_es_una_medicion` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 18. `application/use_cases/presupuesto_statements.py:799` [not]

- Original: `if plan.cambia_pre and not plan.nueva:`
- Mutado:   `if plan.cambia_pre and plan.nueva:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_campo_precio_solo_en_la_fila_existente` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 19. `application/use_cases/presupuesto_statements.py:819` [veracidad]

- Original: `pedido = None if precio is None else a_decimal(precio)`
- Mutado:   `pedido = None if not precio else a_decimal(precio)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_precio_cero_es_un_precio` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 20. `application/use_cases/presupuesto_statements.py:834` [veracidad]

- Original: `plan.pre = suma if suma is not None else Decimal(0)`
- Mutado:   `plan.pre = suma if suma else Decimal(0)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF punta a punta (`_precio` con `des` real): 200.000 casos, 75.861 con suma 0, 0 con `-0`, 0 dif.; `pre` sale por `float()` y `==`; canario: 48, 0 falsos en la suite. **Por qué:** cambia `Decimal('0.00')` por `Decimal(0)`: mismo valor y mismo `float()`; el único caso distinto (`-0`) no lo produce `precio_des`. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 21. `application/use_cases/presupuesto_statements.py:886` [veracidad]

- Original: `if plan.cambia_des and (entrada.descomposicion is not None or entrada.cambios_descomposicion is not None):`
- Mutado:   `if plan.cambia_des and (entrada.descomposicion or entrada.cambios_descomposicion is not None):`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_descomposicion_vacia_vacia_el_des` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 22. `application/use_cases/presupuesto_statements.py:1038` [veracidad]

- Original: `if r is not None and r.ide is not None and r.tip == TIP_PARTIDA and r.entrada.tiene_fila]`
- Mutado:   `if r and r.ide is not None and r.tip == TIP_PARTIDA and r.entrada.tiene_fila]`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 14.204, 0 falsos. **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 23. `application/use_cases/presupuesto_statements.py:1043` [veracidad]

- Original: `return [r.ide for r in resolucion.resueltos if r is not None and r.ide is not None and cambios_de_nodo(r)]`
- Mutado:   `return [r.ide for r in resolucion.resueltos if r is not None and r.ide and cambios_de_nodo(r)]`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 14.122, 0 a 0 (ide de `obrparpar`; 0 es la raiz). **Por qué:** solo difieren si un nodo de `obrparpar` tiene `ide` 0; la petición no puede traerlo (`gt=0`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. **Lectura en Sigrid** (líder, `consultar_sigrid`, 2026-12-24 09:24, solo lectura): `SELECT COUNT(*) FROM dbo.obrparpar WHERE ide = 0` → **0 nodos con `ide` 0**; `MIN(ide)` → **1**. Cerrado con dato. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 24. `application/use_cases/presupuesto_statements.py:1050` [veracidad]

- Original: `if linea.naturaleza is not None))`
- Mutado:   `if linea.naturaleza))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_naturaleza_vacia_tambien_se_busca` (H1) (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. **H1 → F-037** (pendiente): el modelo admite hoy `naturaleza: ""`; este test fija el comportamiento de hoy y se reescribirá en F-037 si el modelo pasa a rechazarla. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 25. `application/use_cases/presupuesto_statements.py:1070` [veracidad]

- Original: `if resultado.plan is not None:`
- Mutado:   `if resultado.plan:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 14.201, 0 falsos (`PlanFila`). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 26. `application/use_cases/presupuesto_textos.py:40` [entero]

- Original: `MINIMO_CAMPOS_LEGIBLE = 17`
- Mutado:   `MINIMO_CAMPOS_LEGIBLE = 18`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_un_registro_de_17_campos_es_legible` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 27. `application/use_cases/presupuesto_textos.py:67` [entero]

- Original: `return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Mutado:   `return valor.quantize(Decimal(2).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF 300.000 casos de `redondear` (filos de 5, ceros con signo, 0-8 decimales), 0 dif.: `quantize` solo usa el exponente. **Por qué:** `quantize` solo usa el exponente de su argumento, y `Decimal(1).scaleb(-d)` y `Decimal(2).scaleb(-d)` tienen el mismo. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 28. `application/use_cases/presupuesto_textos.py:101` [veracidad]

- Original: `return (a, b) if x and a is not None and b is not None else None`
- Mutado:   `return (a, b) if x and a and b is not None else None`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_factor_cero_es_un_factor` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 29. `application/use_cases/presupuesto_textos.py:123` [entero]

- Original: `return len(elementos) - 1 - (elementos[-1] == "")`
- Mutado:   `return len(elementos) - 1 - (elementos[-2] == "")`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_campos_mira_el_ultimo_elemento` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 30. `application/use_cases/presupuesto_textos.py:242` [entero]

- Original: `rendimiento = a_decimal(linea.rendimiento or 0)`
- Mutado:   `rendimiento = a_decimal(linea.rendimiento or 1)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_linea_nueva_con_rendimiento_cero` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 31. `application/use_cases/presupuesto_textos.py:244` [veracidad]

- Original: `tipo = "" if linea.tipo is None else str(linea.tipo)`
- Mutado:   `tipo = "" if not linea.tipo else str(linea.tipo)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 226, 0 a 0; el modelo rechaza `tipo` 0 (3.156 en el corpus, 0 pasan). **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 32. `application/use_cases/presupuesto_textos.py:250` [veracidad]

- Original: `if linea.naturaleza is not None:`
- Mutado:   `if linea.naturaleza:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_linea_nueva_con_naturaleza_vacia` (H1) (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. **H1 → F-037** (pendiente): el modelo admite hoy `naturaleza: ""`; este test fija el comportamiento de hoy y se reescribirá en F-037 si el modelo pasa a rechazarla. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 33. `application/use_cases/presupuesto_textos.py:290` [veracidad]

- Original: `if linea.texto is not None:`
- Mutado:   `if linea.texto:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_cambios_a_cero_o_vacio[texto]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 34. `application/use_cases/presupuesto_textos.py:294` [veracidad]

- Original: `if linea.precio is not None and not actual.es_porcentaje:`
- Mutado:   `if linea.precio and not actual.es_porcentaje:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_cambios_a_cero_o_vacio[precio]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 35. `application/use_cases/presupuesto_textos.py:301` [veracidad]

- Original: `rendimiento = a_decimal(linea.rendimiento) if linea.rendimiento is not None else (fr[1] if fr else None)`
- Mutado:   `rendimiento = a_decimal(linea.rendimiento) if linea.rendimiento else (fr[1] if fr else None)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_cambios_a_cero_o_vacio[rendimiento]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 36. `application/use_cases/presupuesto_textos.py:325` [veracidad]

- Original: `if linea.linea is None:`
- Mutado:   `if not linea.linea:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 40, 0 a 0; el modelo rechaza `linea` 0 (`gt=0`; 4.749 en el corpus, 0 pasan). **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 37. `application/use_cases/presupuesto_textos.py:344` [minmax]

- Original: `for indice in range(min(cambiadas) + 1, len(resultado)):`
- Mutado:   `for indice in range(max(cambiadas) + 1, len(resultado)):`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_base_del_porcentaje_entre_dos_cambios` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 38. `application/use_cases/presupuesto_textos.py:346` [logico]

- Original: `if resultado[indice].es_porcentaje and all(r.importe(decp) is not None for r in anteriores):`
- Mutado:   `if resultado[indice].es_porcentaje or all(r.importe(decp) is not None for r in anteriores):`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_tras_un_cambio_solo_se_rebasan_los_porcentajes` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 39. `application/use_cases/presupuesto_textos.py:348` [veracidad]

- Original: `altas = [linea for linea in cambios if linea.linea is None]`
- Mutado:   `altas = [linea for linea in cambios if not linea.linea]`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 40, 0 a 0; idem. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 40. `application/use_cases/update_presupuesto_use_case.py:65` [entero]

- Original: `PAGINA_ARBOL = 5000`
- Mutado:   `PAGINA_ARBOL = 5001`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_pagina_del_arbol_de_5000` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 41. `application/use_cases/update_presupuesto_use_case.py:146` [veracidad]

- Original: `if nuevo is not None and nuevo.padre_indice is not None:`
- Mutado:   `if nuevo and nuevo.padre_indice is not None:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 12.084, 0 falsos (`NodoNuevo`). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 42. `application/use_cases/update_presupuesto_use_case.py:159` [veracidad]

- Original: `"precio_calculado": None if fila is None or fila.precio_calculado is None else float(fila.precio_calculado),`
- Mutado:   `"precio_calculado": None if not fila or fila.precio_calculado is None else float(fila.precio_calculado),`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario: 12.084, 0 falsos (`PlanFila`). **Por qué:** el valor es siempre un objeto sin `__bool__` ni `__len__` (dataclass o tupla de dos), así que `is None` y la veracidad coinciden. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 43. `application/use_cases/update_presupuesto_use_case.py:228` [aritmetico]

- Original: `traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)`
- Mutado:   `traza["duracion_ms"] = round((self._reloj() + arranque) * 1000, 1)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_duraciones_con_reloj_parado` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 44. `application/use_cases/update_presupuesto_use_case.py:331` [entero]

- Original: `traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 1)`
- Mutado:   `traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 2)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_trabajo_en_decimas_y_sentencias_contadas` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 45. `application/use_cases/update_presupuesto_use_case.py:359` [aritmetico]

- Original: `traza["duracion_transaccion_ms"] = round((self._reloj() - inicio) * 1000, 1)`
- Mutado:   `traza["duracion_transaccion_ms"] = round((self._reloj() + inicio) * 1000, 1)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_duraciones_con_reloj_parado` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 46. `application/use_cases/update_presupuesto_use_case.py:588` [booleano]

- Original: `releidas[int(f[0])] = dict(zip(columnas, f, strict=True))`
- Mutado:   `releidas[int(f[0])] = dict(zip(columnas, f, strict=False))`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** canario `l`: 107 filas releidas, largo siempre 9 = columnas del SELECT. **Por qué:** las dos secuencias del `zip` tienen siempre el mismo largo (una sale de la otra, o del `SELECT` de 9 columnas). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 47. `application/use_cases/update_presupuesto_use_case.py:635` [entero]

- Original: `self.sentencias += 1`
- Mutado:   `self.sentencias += 2`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_trabajo_en_decimas_y_sentencias_contadas` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 48. `domain/models/presupuesto_models.py:135` [booleano]

- Original: `rendimiento: float | None = Field(default=None, strict=True)`
- Mutado:   `rendimiento: float | None = Field(default=None, strict=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_numeros_de_la_linea_estrictos[rendimiento]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 49. `domain/models/presupuesto_models.py:136` [booleano]

- Original: `factor: float | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `factor: float | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_numeros_de_la_linea_estrictos[factor]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 50. `domain/models/presupuesto_models.py:140` [booleano]

- Original: `tipo: int | None = Field(default=None, strict=True)`
- Mutado:   `tipo: int | None = Field(default=None, strict=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `2 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_numeros_de_la_linea_estrictos[tipo]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 51. `domain/models/presupuesto_models.py:182` [veracidad]

- Original: `if self.linea is None and self.rendimiento is None:`
- Mutado:   `if not self.linea and self.rendimiento is None:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF modelo 40.000 peticiones (2.006 validas), 0 dif.; canario 1.923, 0 a 0. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 52. `domain/models/presupuesto_models.py:188` [veracidad]

- Original: `return self.linea is None`
- Mutado:   `return not self.linea`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** idem DIF, 0 dif.; canario 823, 0 a 0. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 53. `domain/models/presupuesto_models.py:199` [entero]

- Original: `ide: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `ide: int | None = Field(default=None, gt=1, strict=True)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_un_nodo_con_ide_1_vale` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 54. `domain/models/presupuesto_models.py:202` [booleano]

- Original: `padre_ide: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `padre_ide: int | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_padre_ide_estricto` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 55. `domain/models/presupuesto_models.py:203` [entero]

- Original: `padre_codigo: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `padre_codigo: str | None = Field(default=None, min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_padre_codigo_y_ref_de_24_como_mucho[padre_codigo]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 56. `domain/models/presupuesto_models.py:204` [entero]

- Original: `padre_ref: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `padre_ref: str | None = Field(default=None, min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_padre_codigo_y_ref_de_24_como_mucho[padre_ref]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 57. `domain/models/presupuesto_models.py:242` [veracidad]

- Original: `if self.ide is not None and (self.tipo is not None or any(p is not None for p in padres)):`
- Mutado:   `if self.ide is not None and (self.tipo is not None or any(p for p in padres)):`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF modelo, 0 dif. (`padre_ide` 0 y `''` caen en el campo); canario 792, 0 falsos. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 58. `domain/models/presupuesto_models.py:252` [veracidad]

- Original: `if self.descomposicion is not None and self.cambios_descomposicion is not None:`
- Mutado:   `if self.descomposicion is not None and self.cambios_descomposicion:`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_descomposicion_y_cambios_vacios_no_van_juntos` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 59. `domain/models/presupuesto_models.py:265` [entero]

- Original: `database: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `database: str = Field(..., min_length=1, max_length=129)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_largos_de_la_cabecera[database]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 60. `domain/models/presupuesto_models.py:266` [entero]

- Original: `usu: str = Field(..., min_length=1, max_length=24)`
- Mutado:   `usu: str = Field(..., min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_largos_de_la_cabecera[usu]` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 61. `domain/models/presupuesto_models.py:269` [entero]

- Original: `cod_obra: str = Field(..., min_length=1, max_length=24)`
- Mutado:   `cod_obra: str = Field(..., min_length=2, max_length=24)`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Reproducido a mano:** `mut.py` aplica este superviviente en disco y `pytest tests/test_f023_mutacion.py` da `1 failed`, con este test como único caído; sin mutar, `36 passed`; árbol limpio después. **Hueco real del test, no del código.** Test: `test_f023_t20_obra_de_un_caracter` (`tests/test_f023_mutacion.py`, `06bf98e`). La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo da muerto. Decisión: **muerto con test nuevo**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

### 62. `domain/models/presupuesto_models.py:303` [veracidad]

- Original: `refs = [nodo.ref for nodo in self.nodos if nodo.ref is not None]`
- Mutado:   `refs = [nodo.ref for nodo in self.nodos if nodo.ref]`
- Juicio: MEDIDO

#### Análisis (implementer)

> **Medido:** DIF modelo, 0 dif. (`ref ''` rechazada, 9.856 en el corpus); canario 24.281, 0 `''`. **Por qué:** el único valor que los separa (`''` con `min_length=1`, `0` con `gt=0`, `tipo` fuera de `TIPOS_DE_LINEA`) lo rechaza el modelo de la petición antes de llegar aquí. La reevaluación con el arnés en HEAD `62bd06f` (`progress/mutacion_F-023_medicion/reevaluacion.log`) lo revalida como superviviente con la suite entera. Decisión: **equivalente**, **aceptado por el humano el 2026-12-24 («ok a todo»)**. Detalle de la medición: `progress/mutacion_F-023_supervivientes.md` (T20) y `progress/mutacion_F-023_medicion/`.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `application/use_cases/presupuesto_compras.py:62` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_compras.py:65` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:226` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:338` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:364` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:381` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:384` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:428` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:437` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:471` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:515` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:590` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:639` | booleano | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:662` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:719` | entero | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:735` | logico | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:779` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:799` | not | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:819` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:834` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:886` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:1038` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:1043` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:1050` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_statements.py:1070` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:40` | entero | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:67` | entero | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:101` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:123` | entero | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:242` | entero | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:244` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:250` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:290` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:294` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:301` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:325` | veracidad | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:344` | minmax | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:346` | logico | superviviente | 0 |
| `application/use_cases/presupuesto_textos.py:348` | veracidad | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:65` | entero | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:146` | veracidad | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:159` | veracidad | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:228` | aritmetico | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:331` | entero | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:359` | aritmetico | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:588` | booleano | superviviente | 0 |
| `application/use_cases/update_presupuesto_use_case.py:635` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:135` | booleano | superviviente | 0 |
| `domain/models/presupuesto_models.py:136` | booleano | superviviente | 0 |
| `domain/models/presupuesto_models.py:140` | booleano | superviviente | 0 |
| `domain/models/presupuesto_models.py:182` | veracidad | superviviente | 0 |
| `domain/models/presupuesto_models.py:188` | veracidad | superviviente | 0 |
| `domain/models/presupuesto_models.py:199` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:202` | booleano | superviviente | 0 |
| `domain/models/presupuesto_models.py:203` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:204` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:242` | veracidad | superviviente | 0 |
| `domain/models/presupuesto_models.py:252` | veracidad | superviviente | 0 |
| `domain/models/presupuesto_models.py:265` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:266` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:269` | entero | superviviente | 0 |
| `domain/models/presupuesto_models.py:303` | veracidad | superviviente | 0 |

## Tests del arnés

Excluidos de esta campaña (104): están en el manifiesto de la v1.18.0, su contenido es el de esa versión y no importan nada del alcance. `--con-tests-del-arnes` los vuelve a correr.

- `tests/test_alcance_excluidos.py`
- `tests/test_alcance_por_servicio.py`
- `tests/test_backlog_md.py`
- `tests/test_base_de_la_puerta.py`
- `tests/test_cache_suites.py`
- `tests/test_cache_suites_init_sh.py`
- `tests/test_documentos_del_arnes.py`
- `tests/test_estados.py`
- `tests/test_f004_settings.py`
- `tests/test_f013_campania.py`
- `tests/test_f013_informe.py`
- `tests/test_f013_lectura.py`
- `tests/test_f013_precios.py`
- `tests/test_f013_textos.py`
- `tests/test_f019_informe.py`
- `tests/test_f019_mapa.py`
- `tests/test_f019_paralelo.py`
- `tests/test_f019_plugin.py`
- `tests/test_f019_plugin_en_proceso.py`
- `tests/test_f019_por_defecto.py`
- `tests/test_f019_prueba_de_verdad.py`
- `tests/test_f019_seleccion.py`
- `tests/test_f019_supervivientes.py`
- `tests/test_f019_tiempos.py`
- `tests/test_f023_bytecode.py`
- `tests/test_f023_estado.py`
- `tests/test_f023_no_versionados.py`
- `tests/test_f023_textos.py`
- `tests/test_f023_veredicto.py`
- `tests/test_f026_compila_el_payload.py`
- `tests/test_f026_informe.py`
- `tests/test_f026_operadores.py`
- `tests/test_f026_textos.py`
- `tests/test_f028_cache_de_suites.py`
- `tests/test_f028_reviewer_sin_cache.py`
- `tests/test_f040_carril.py`
- `tests/test_f040_cobertura.py`
- `tests/test_f040_init_sh.py`
- `tests/test_f040_niveles.py`
- `tests/test_f040_textos.py`
- `tests/test_f041_textos.py`
- `tests/test_f058_cobertura.py`
- `tests/test_f058_incremental.py`
- `tests/test_f058_informe.py`
- `tests/test_f058_regla.py`
- `tests/test_f058_textos.py`
- `tests/test_f059_ejecucion.py`
- `tests/test_f059_estado.py`
- `tests/test_f059_plantillas.py`
- `tests/test_f059_rigor.py`
- `tests/test_f059_servicios_e2e.py`
- `tests/test_f059_textos.py`
- `tests/test_f063_capa_local.py`
- `tests/test_f063_init_sh.py`
- `tests/test_f063_textos.py`
- `tests/test_f069_base_roja.py`
- `tests/test_f069_paralela.py`
- `tests/test_f069_pytest_real.py`
- `tests/test_f069_textos.py`
- `tests/test_f070_compatibilidad.py`
- `tests/test_f070_modelo_y_esfuerzo.py`
- `tests/test_f070_textos.py`
- `tests/test_f072_salida_corta.py`
- `tests/test_f072_textos.py`
- `tests/test_f080_exclusion.py`
- `tests/test_f080_manifiesto.py`
- `tests/test_f080_prueba_de_verdad.py`
- `tests/test_f080_textos.py`
- `tests/test_f081_campania.py`
- `tests/test_f081_estado.py`
- `tests/test_f081_evidencia.py`
- `tests/test_f081_incremental.py`
- `tests/test_f081_informe.py`
- `tests/test_f081_prueba_de_verdad.py`
- `tests/test_f081_sorteo.py`
- `tests/test_f081_textos.py`
- `tests/test_f082_declaracion.py`
- `tests/test_f082_deteccion.py`
- `tests/test_f082_estado.py`
- `tests/test_f082_textos.py`
- `tests/test_f083_textos.py`
- `tests/test_f086_init_sh.py`
- `tests/test_f086_modelos.py`
- `tests/test_f086_textos.py`
- `tests/test_init_sh_estados.py`
- `tests/test_mutacion_alcance_por_ficheros.py`
- `tests/test_mutacion_dimensionado.py`
- `tests/test_mutacion_ejecutor_raiz.py`
- `tests/test_mutacion_env_al_worktree.py`
- `tests/test_mutacion_filas_de_reloj.py`
- `tests/test_mutacion_honestidad.py`
- `tests/test_mutacion_huecos.py`
- `tests/test_mutacion_informe.py`
- `tests/test_mutacion_informe_base.py`
- `tests/test_mutacion_informe_repaso.py`
- `tests/test_mutacion_informe_trazabilidad.py`
- `tests/test_mutacion_linea_base.py`
- `tests/test_mutacion_muestreo_por_nivel.py`
- `tests/test_mutacion_operadores.py`
- `tests/test_mutacion_prueba_de_verdad.py`
- `tests/test_mutacion_repaso_timeouts.py`
- `tests/test_mutacion_sin_bytecode.py`
- `tests/test_servicios_dependencias.py`
- `tests/test_tamano.py`

