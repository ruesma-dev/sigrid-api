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

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 2. `application/use_cases/presupuesto_compras.py:65` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 3. `application/use_cases/presupuesto_statements.py:226` [booleano]

- Original: `def arbol(self, obride: int, *, desde: int, pagina: int, bloqueo: bool = False) -> tuple[str, list[Any]]:`
- Mutado:   `def arbol(self, obride: int, *, desde: int, pagina: int, bloqueo: bool = True) -> tuple[str, list[Any]]:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 4. `application/use_cases/presupuesto_statements.py:338` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 5. `application/use_cases/presupuesto_statements.py:364` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 6. `application/use_cases/presupuesto_statements.py:381` [veracidad]

- Original: `return self.ide is None`
- Mutado:   `return not self.ide`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 7. `application/use_cases/presupuesto_statements.py:384` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 8. `application/use_cases/presupuesto_statements.py:428` [veracidad]

- Original: `if existente is None:`
- Mutado:   `if not existente:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 9. `application/use_cases/presupuesto_statements.py:437` [veracidad]

- Original: `if padre is None:`
- Mutado:   `if not padre:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 10. `application/use_cases/presupuesto_statements.py:471` [veracidad]

- Original: `if entrada.padre_codigo is not None:`
- Mutado:   `if entrada.padre_codigo:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 11. `application/use_cases/presupuesto_statements.py:515` [veracidad]

- Original: `if resuelto is None:`
- Mutado:   `if not resuelto:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 12. `application/use_cases/presupuesto_statements.py:590` [veracidad]

- Original: `assert resuelto is not None`
- Mutado:   `assert resuelto`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 13. `application/use_cases/presupuesto_statements.py:639` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 14. `application/use_cases/presupuesto_statements.py:662` [veracidad]

- Original: `if entrada.unidad is not None and not _igual(existente.unimed, entrada.unidad):`
- Mutado:   `if entrada.unidad and not _igual(existente.unimed, entrada.unidad):`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 15. `application/use_cases/presupuesto_statements.py:719` [entero]

- Original: `can_antes: Decimal = Decimal(0)`
- Mutado:   `can_antes: Decimal = Decimal(1)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 16. `application/use_cases/presupuesto_statements.py:735` [logico]

- Original: `return (self.nueva or self.cambia_can or self.cambia_pre or self.cambia_des or self.borrar_med`
- Mutado:   `return (self.nueva or self.cambia_can and self.cambia_pre or self.cambia_des or self.borrar_med`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 17. `application/use_cases/presupuesto_statements.py:779` [veracidad]

- Original: `if entrada.medicion is not None:`
- Mutado:   `if entrada.medicion:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 18. `application/use_cases/presupuesto_statements.py:799` [not]

- Original: `if plan.cambia_pre and not plan.nueva:`
- Mutado:   `if plan.cambia_pre and plan.nueva:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 19. `application/use_cases/presupuesto_statements.py:819` [veracidad]

- Original: `pedido = None if precio is None else a_decimal(precio)`
- Mutado:   `pedido = None if not precio else a_decimal(precio)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 20. `application/use_cases/presupuesto_statements.py:834` [veracidad]

- Original: `plan.pre = suma if suma is not None else Decimal(0)`
- Mutado:   `plan.pre = suma if suma else Decimal(0)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 21. `application/use_cases/presupuesto_statements.py:886` [veracidad]

- Original: `if plan.cambia_des and (entrada.descomposicion is not None or entrada.cambios_descomposicion is not None):`
- Mutado:   `if plan.cambia_des and (entrada.descomposicion or entrada.cambios_descomposicion is not None):`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 22. `application/use_cases/presupuesto_statements.py:1038` [veracidad]

- Original: `if r is not None and r.ide is not None and r.tip == TIP_PARTIDA and r.entrada.tiene_fila]`
- Mutado:   `if r and r.ide is not None and r.tip == TIP_PARTIDA and r.entrada.tiene_fila]`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 23. `application/use_cases/presupuesto_statements.py:1043` [veracidad]

- Original: `return [r.ide for r in resolucion.resueltos if r is not None and r.ide is not None and cambios_de_nodo(r)]`
- Mutado:   `return [r.ide for r in resolucion.resueltos if r is not None and r.ide and cambios_de_nodo(r)]`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 24. `application/use_cases/presupuesto_statements.py:1050` [veracidad]

- Original: `if linea.naturaleza is not None))`
- Mutado:   `if linea.naturaleza))`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 25. `application/use_cases/presupuesto_statements.py:1070` [veracidad]

- Original: `if resultado.plan is not None:`
- Mutado:   `if resultado.plan:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 26. `application/use_cases/presupuesto_textos.py:40` [entero]

- Original: `MINIMO_CAMPOS_LEGIBLE = 17`
- Mutado:   `MINIMO_CAMPOS_LEGIBLE = 18`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 27. `application/use_cases/presupuesto_textos.py:67` [entero]

- Original: `return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Mutado:   `return valor.quantize(Decimal(2).scaleb(-decimales), rounding=ROUND_HALF_UP)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 28. `application/use_cases/presupuesto_textos.py:101` [veracidad]

- Original: `return (a, b) if x and a is not None and b is not None else None`
- Mutado:   `return (a, b) if x and a and b is not None else None`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 29. `application/use_cases/presupuesto_textos.py:123` [entero]

- Original: `return len(elementos) - 1 - (elementos[-1] == "")`
- Mutado:   `return len(elementos) - 1 - (elementos[-2] == "")`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 30. `application/use_cases/presupuesto_textos.py:242` [entero]

- Original: `rendimiento = a_decimal(linea.rendimiento or 0)`
- Mutado:   `rendimiento = a_decimal(linea.rendimiento or 1)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 31. `application/use_cases/presupuesto_textos.py:244` [veracidad]

- Original: `tipo = "" if linea.tipo is None else str(linea.tipo)`
- Mutado:   `tipo = "" if not linea.tipo else str(linea.tipo)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 32. `application/use_cases/presupuesto_textos.py:250` [veracidad]

- Original: `if linea.naturaleza is not None:`
- Mutado:   `if linea.naturaleza:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 33. `application/use_cases/presupuesto_textos.py:290` [veracidad]

- Original: `if linea.texto is not None:`
- Mutado:   `if linea.texto:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 34. `application/use_cases/presupuesto_textos.py:294` [veracidad]

- Original: `if linea.precio is not None and not actual.es_porcentaje:`
- Mutado:   `if linea.precio and not actual.es_porcentaje:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 35. `application/use_cases/presupuesto_textos.py:301` [veracidad]

- Original: `rendimiento = a_decimal(linea.rendimiento) if linea.rendimiento is not None else (fr[1] if fr else None)`
- Mutado:   `rendimiento = a_decimal(linea.rendimiento) if linea.rendimiento else (fr[1] if fr else None)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 36. `application/use_cases/presupuesto_textos.py:325` [veracidad]

- Original: `if linea.linea is None:`
- Mutado:   `if not linea.linea:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 37. `application/use_cases/presupuesto_textos.py:344` [minmax]

- Original: `for indice in range(min(cambiadas) + 1, len(resultado)):`
- Mutado:   `for indice in range(max(cambiadas) + 1, len(resultado)):`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 38. `application/use_cases/presupuesto_textos.py:346` [logico]

- Original: `if resultado[indice].es_porcentaje and all(r.importe(decp) is not None for r in anteriores):`
- Mutado:   `if resultado[indice].es_porcentaje or all(r.importe(decp) is not None for r in anteriores):`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 39. `application/use_cases/presupuesto_textos.py:348` [veracidad]

- Original: `altas = [linea for linea in cambios if linea.linea is None]`
- Mutado:   `altas = [linea for linea in cambios if not linea.linea]`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 40. `application/use_cases/update_presupuesto_use_case.py:65` [entero]

- Original: `PAGINA_ARBOL = 5000`
- Mutado:   `PAGINA_ARBOL = 5001`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 41. `application/use_cases/update_presupuesto_use_case.py:146` [veracidad]

- Original: `if nuevo is not None and nuevo.padre_indice is not None:`
- Mutado:   `if nuevo and nuevo.padre_indice is not None:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 42. `application/use_cases/update_presupuesto_use_case.py:159` [veracidad]

- Original: `"precio_calculado": None if fila is None or fila.precio_calculado is None else float(fila.precio_calculado),`
- Mutado:   `"precio_calculado": None if not fila or fila.precio_calculado is None else float(fila.precio_calculado),`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 43. `application/use_cases/update_presupuesto_use_case.py:228` [aritmetico]

- Original: `traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)`
- Mutado:   `traza["duracion_ms"] = round((self._reloj() + arranque) * 1000, 1)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 44. `application/use_cases/update_presupuesto_use_case.py:331` [entero]

- Original: `traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 1)`
- Mutado:   `traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 2)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 45. `application/use_cases/update_presupuesto_use_case.py:359` [aritmetico]

- Original: `traza["duracion_transaccion_ms"] = round((self._reloj() - inicio) * 1000, 1)`
- Mutado:   `traza["duracion_transaccion_ms"] = round((self._reloj() + inicio) * 1000, 1)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 46. `application/use_cases/update_presupuesto_use_case.py:588` [booleano]

- Original: `releidas[int(f[0])] = dict(zip(columnas, f, strict=True))`
- Mutado:   `releidas[int(f[0])] = dict(zip(columnas, f, strict=False))`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 47. `application/use_cases/update_presupuesto_use_case.py:635` [entero]

- Original: `self.sentencias += 1`
- Mutado:   `self.sentencias += 2`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 48. `domain/models/presupuesto_models.py:135` [booleano]

- Original: `rendimiento: float | None = Field(default=None, strict=True)`
- Mutado:   `rendimiento: float | None = Field(default=None, strict=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 49. `domain/models/presupuesto_models.py:136` [booleano]

- Original: `factor: float | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `factor: float | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 50. `domain/models/presupuesto_models.py:140` [booleano]

- Original: `tipo: int | None = Field(default=None, strict=True)`
- Mutado:   `tipo: int | None = Field(default=None, strict=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 51. `domain/models/presupuesto_models.py:182` [veracidad]

- Original: `if self.linea is None and self.rendimiento is None:`
- Mutado:   `if not self.linea and self.rendimiento is None:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 52. `domain/models/presupuesto_models.py:188` [veracidad]

- Original: `return self.linea is None`
- Mutado:   `return not self.linea`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 53. `domain/models/presupuesto_models.py:199` [entero]

- Original: `ide: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `ide: int | None = Field(default=None, gt=1, strict=True)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 54. `domain/models/presupuesto_models.py:202` [booleano]

- Original: `padre_ide: int | None = Field(default=None, gt=0, strict=True)`
- Mutado:   `padre_ide: int | None = Field(default=None, gt=0, strict=False)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 55. `domain/models/presupuesto_models.py:203` [entero]

- Original: `padre_codigo: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `padre_codigo: str | None = Field(default=None, min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 56. `domain/models/presupuesto_models.py:204` [entero]

- Original: `padre_ref: str | None = Field(default=None, min_length=1, max_length=24)`
- Mutado:   `padre_ref: str | None = Field(default=None, min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 57. `domain/models/presupuesto_models.py:242` [veracidad]

- Original: `if self.ide is not None and (self.tipo is not None or any(p is not None for p in padres)):`
- Mutado:   `if self.ide is not None and (self.tipo is not None or any(p for p in padres)):`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 58. `domain/models/presupuesto_models.py:252` [veracidad]

- Original: `if self.descomposicion is not None and self.cambios_descomposicion is not None:`
- Mutado:   `if self.descomposicion is not None and self.cambios_descomposicion:`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 59. `domain/models/presupuesto_models.py:265` [entero]

- Original: `database: str = Field(..., min_length=1, max_length=128)`
- Mutado:   `database: str = Field(..., min_length=1, max_length=129)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 60. `domain/models/presupuesto_models.py:266` [entero]

- Original: `usu: str = Field(..., min_length=1, max_length=24)`
- Mutado:   `usu: str = Field(..., min_length=1, max_length=25)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 61. `domain/models/presupuesto_models.py:269` [entero]

- Original: `cod_obra: str = Field(..., min_length=1, max_length=24)`
- Mutado:   `cod_obra: str = Field(..., min_length=2, max_length=24)`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

### 62. `domain/models/presupuesto_models.py:303` [veracidad]

- Original: `refs = [nodo.ref for nodo in self.nodos if nodo.ref is not None]`
- Mutado:   `refs = [nodo.ref for nodo in self.nodos if nodo.ref]`
- Juicio: MEDIDO

#### Análisis (PENDIENTE del implementer)

> Por qué ningún test lo caza: PENDIENTE.
> Decisión: ¿test nuevo o mutante equivalente justificado?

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

