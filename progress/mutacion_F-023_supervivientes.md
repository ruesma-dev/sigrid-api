<!-- progress/mutacion_F-023_supervivientes.md -->
# F-023 T20 · Análisis de los 62 supervivientes de la campaña de mutación

Campaña de `99616ef` (`progress/mutacion_F-023.md`, commit `7cd943c`): `--workers 1 --con-seleccion --timeout 3600`,
285 evaluados, 223 muertos, **62 supervivientes**, 0 timeouts; todos juzgados con la suite entera. Análisis del
implementer, 2026-12-24, en el worktree `sigrid-api-F-023`. Nada se aceptó leyendo el código: todo mutante se aplicó y se
ejecutó.

## Resumen

| Clase | Nº | Qué se hizo |
|---|---|---|
| **Hueco real → test que lo mata** | **39** | `tests/test_f023_mutacion.py` (36 tests, `06bf98e`). Cada mutante, aplicado en disco: su test cae (`1 failed`, o 2 en el 16, 18, 38 y 50); sin mutar, `36 passed` |
| **Código muerto → quitado** | **1** | el 15: valores por defecto de `PlanFila.can_antes`/`pre_antes`, que la producción nunca usa (`62bd06f`) |
| **Equivalente demostrado midiendo (lo acepta el humano)** | **22** | 1, 6, 8, 9, 10, 11, 12, 20, 22, 23, 25, 27, 31, 36, 39, 41, 42, 46, 51, 52, 57, 62 |
| **Sin clasificar** | **0** | |
| **Hallazgos para el líder** | **1** | H1 (abajo); ninguno obliga a cambiar producción para cerrar T20 |

**Reevaluación con el arnés** (`ejecutar_campania(mutantes=…)`, `workers=1`, selección con mapa nuevo, HEAD `62bd06f`):
los 61 que quedan (el 15 ya no existe) dan **39 muertos** (los huecos, todos juzgados por su subconjunto) y **22
supervivientes**, exactamente los equivalentes de abajo, revalidados con la suite entera; 0 timeouts, 0 base rota; 5.414 s
(mapa 404 s, base 87 s). Log en `progress/mutacion_F-023_medicion/reevaluacion.log`.

Redondeos que pide T20: `presupuesto_textos.redondear` (27) es equivalente (300.000 casos, 0 diferencias: `quantize` solo
mira el exponente de `Decimal(2).scaleb(-d)`, igual que el de `Decimal(1).scaleb(-d)`); el de `presupuesto_compras` (1) es
el `strict` del `zip`, equivalente (50.000 casos). No sobrevivió ningún otro mutante de redondeo.

**`bash harness/init.sh` al cerrar (HEAD `b3d3352`): ENTORNO LISTO**, 8199 passed, 104 skipped en 5.224 s (máquina con
otras campañas), PUERTA COBERTURA 99,8 % (1439/1442), PUERTA TAMAÑO en verde. El primer intento salió rojo por dos cosas
ajenas al código: `test_f019_plugin::…sin_coverage_no_hace_nada` agotó su `timeout` de 240 s por la carga, y mi
`reevaluar.py` había dejado abierto el centinela (`.arnes_cache/mutacion_en_curso.json`, ningún mutante aplicado), que
retiré con `python -m harness.mutacion --restaurar`; el script ya lo cierra (`b3d3352`).

## Cómo se midió

- **RED de los huecos.** `mut.py N` aplica el superviviente N en disco con `harness.mutacion.aplicar_mutante` (regenerado
  con `generar_mutantes` y casado por línea, columna, operador y texto), corre `pytest tests/test_f023_mutacion.py` y
  restaura. Los 39: `EXIT 1`, con el test previsto como único caído (salvo los cuatro de dos casos). Árbol limpio después.
- **Canarios en la suite entera** (equivalentes por veracidad, `strict` y el valor por defecto). En cada sitio, una llamada
  a `canario_f023` que lanza si llega **el único valor que separa original y mutante** (falso y no `None`; largos distintos
  en el `zip`; uso del defecto) y cuenta cuántas veces pasa por ahí. Suite del proyecto (sin los 104 tests del arnés, como
  la campaña): **5457 passed** en 64,5 s, **0 disparos**. Control negativo: `Resuelto(ide=0).nuevo` dispara el canario 6, y
  el del defecto de `pre_antes` dispara 5 veces (el doble de `test_f023_topes`), así que el mecanismo detecta lo que mide.
  Retirados después: `git status` limpio.
- **Diferencial original contra mutante en memoria** (semilla 20261224; el mutante se carga como módulo aparte sin tocar el
  disco): `precio_compras` 50.000 casos, `redondear` 300.000, `_precio` de punta a punta 200.000, modelo 40.000 peticiones
  al azar (2.006 válidas) y `resolver` sobre las válidas: **0 diferencias**. El corpus trae 15.141 `padre_codigo ''`, 9.856
  `ref ''`, 14.639 `padre_ide 0`, 4.749 `linea 0` y 3.156 `tipo 0`; **ninguno pasa el modelo**.
- Los scripts, en `progress/mutacion_F-023_medicion/` (`mut.py`, `canarios.py` + `canario_f023.py`, `diferencial.py`,
  `diferencial20.py`, `reevaluar.py`), para repetir la medición.

## Equivalentes, por familia (para el humano)

1. **Objeto sin `__bool__` (8, 9, 11, 12, 22, 25, 41, 42).** `x is None` → `not x` sobre un dataclass (`Nodo`,
   `Resuelto`, `PlanFila`, `NodoNuevo`) o una tupla de dos: son siempre verdaderos. Canario: 12.084-28.534 pasos por sitio,
   0 falsos.
2. **Cota del modelo (10, 31, 36, 39, 51, 52, 57, 62).** El valor que los separa (`''` con `min_length=1`, `0` con `gt=0`,
   `tipo` 0 fuera de `TIPOS_DE_LINEA`) lo rechaza el campo antes de llegar: diferencial del modelo y de `resolver`, 0
   diferencias, y el corpus que lo trae miles de veces no deja pasar ni uno.
3. **`ide` 0 (6, 23).** Solo difieren si un nodo de `obrparpar` tiene `ide` 0 (la petición no puede: `gt=0`). Canario:
   85.430 y 14.122 lecturas, ninguna 0. **Lo que no he medido**: que en Sigrid no exista ese nodo (el 0 es la raíz,
   `padide` 0). Para cerrarlo con dato, una lectura en T22: `SELECT COUNT(*) FROM dbo.obrparpar WHERE ide = 0` (espero 0).
   No la lancé contra producción sin que me lo pidieran.
4. **`zip(strict=True)` (1, 46).** Las dos secuencias salen una de la otra (`factores` de `lineas`) o del `SELECT` de 9
   columnas: canario de largos, 37 y 107 pasos, 0 distintos; diferencial del 1, 0 diferencias.
5. **Cero con otro exponente (20).** `suma if suma` cambia `Decimal('0.00')` por `Decimal(0)`: mismo valor y mismo
   `float()`, que es como sale `pre` hacia las sentencias. La única diferencia posible (`-0`) no la produce `precio_des`:
   200.000 casos, 75.861 con suma 0, ninguno `-0`, 0 diferencias.
6. **`quantize` (27).** Ver arriba.

## Hallazgos para el líder

- **H1 · `naturaleza: ""` la admite el contrato.** `LineaDesIn.naturaleza` no tiene `min_length`, a diferencia de
  `codigo`. Con `""` se busca `cod IN ('')` en `auxpronat` (LE7) y, si no existe, falla con `naturaleza_no_encontrada`.
  Los tests de los supervivientes 24 y 32 fijan el comportamiento de hoy; si se decide rechazar `""` en el modelo
  (cambio de contrato, no de T20), esos dos tests se reescriben. No lo he cambiado.

## Tabla por superviviente

Número = orden en `progress/mutacion_F-023.json`. «DIF» = diferencial en memoria; «canario» = suite entera con canario.

| # | Fichero:línea | Mutación | Clase | Evidencia o test | Commit |
|---|---|---|---|---|---|
| 1 | `presupuesto_compras:62` | `…factores, strict=True) if` → `…factores, strict=False) if` | equivalente (propuesto) | DIF 50.000 casos de `precio_compras`, 0 dif.; canario `l`: 37 llamadas, largos siempre iguales (`factores` sale de `lineas`) | — |
| 2 | `presupuesto_compras:65` | `@dataclass(frozen=True)` → `@dataclass(frozen=False)` | hueco | `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` | 06bf98e |
| 3 | `presupuesto_statements:226` | `…, bloqueo: bool = False) ->` → `…, bloqueo: bool = True) ->` | hueco | `test_f023_t20_le4_sin_bloqueo_por_defecto` | 06bf98e |
| 4 | `presupuesto_statements:338` | `@dataclass(frozen=True)` → `@dataclass(frozen=False)` | hueco | `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` | 06bf98e |
| 5 | `presupuesto_statements:364` | `@dataclass(frozen=True)` → `@dataclass(frozen=False)` | hueco | `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` | 06bf98e |
| 6 | `presupuesto_statements:381` | `return self.ide is None` → `return not self.ide` | equivalente (propuesto) | canario: 85.430 lecturas de `ide`, 0 a 0; control negativo: `Resuelto(ide=0).nuevo` dispara el canario | — |
| 7 | `presupuesto_statements:384` | `@dataclass(frozen=True)` → `@dataclass(frozen=False)` | hueco | `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` | 06bf98e |
| 8 | `presupuesto_statements:428` | `if existente is None:` → `if not existente:` | equivalente (propuesto) | canario: 174, 0 falsos (`Nodo` sin `__bool__`/`__len__`) | — |
| 9 | `presupuesto_statements:437` | `if padre is None:` → `if not padre:` | equivalente (propuesto) | canario: 28.360, 0 falsos (tupla de 2) | — |
| 10 | `presupuesto_statements:471` | `…trada.padre_codigo is not None:` → `…trada.padre_codigo:` | equivalente (propuesto) | canario: 327, 0 `''`; DIF `resolver` sobre 2.006 peticiones validas, 0 dif.; el modelo rechaza las 15.141 `padre_codigo ''` del corpus | — |
| 11 | `presupuesto_statements:515` | `if resuelto is None:` → `if not resuelto:` | equivalente (propuesto) | canario: 28.534, 0 falsos (`Resuelto` dataclass) | — |
| 12 | `presupuesto_statements:590` | `assert resuelto is not None` → `assert resuelto` | equivalente (propuesto) | canario: 14.156, 0 falsos | — |
| 13 | `presupuesto_statements:639` | `@dataclass(frozen=True)` → `@dataclass(frozen=False)` | hueco | `test_f023_t20_lo_leido_y_lo_resuelto_no_se_retoca` | 06bf98e |
| 14 | `presupuesto_statements:662` | `if entrada.unidad is not None and no` → `if entrada.unidad and no` | hueco | `test_f023_t20_unidad_vacia_borra_la_unidad` | 06bf98e |
| 15 | `presupuesto_statements:719` | `…Decimal = Decimal(0)` → `…Decimal = Decimal(1)` | código muerto (quitado) | canario en la fábrica del defecto: 0 usos en 5.457 tests; control: el de `pre_antes` sí dispara (5, solo el doble de topes) | 62bd06f |
| 16 | `presupuesto_statements:735` | `…r self.cambia_can or self.` → `…r self.cambia_can and self.` | hueco | `test_f023_t20_cambia_con_solo_un_cambio` (×2) | 06bf98e |
| 17 | `presupuesto_statements:779` | `…f entrada.medicion is not None:` → `…f entrada.medicion:` | hueco | `test_f023_t20_medicion_cero_es_una_medicion` | 06bf98e |
| 18 | `presupuesto_statements:799` | `…an.cambia_pre and not plan.n` → `…an.cambia_pre and plan.n` | hueco | `test_f023_t20_campo_precio_solo_en_la_fila_existente` | 06bf98e |
| 19 | `presupuesto_statements:819` | `pedido = None if precio is None else` → `pedido = None if not precio else` | hueco | `test_f023_t20_precio_cero_es_un_precio` | 06bf98e |
| 20 | `presupuesto_statements:834` | `…re = suma if suma is not None else D` → `…re = suma if suma else D` | equivalente (propuesto) | DIF punta a punta (`_precio` con `des` real): 200.000 casos, 75.861 con suma 0, 0 con `-0`, 0 dif.; `pre` sale por `float()` y `==`; canario: 48, 0 falsos en la suite | — |
| 21 | `presupuesto_statements:886` | `…da.descomposicion is not None or ent` → `…da.descomposicion or ent` | hueco | `test_f023_t20_descomposicion_vacia_vacia_el_des` | 06bf98e |
| 22 | `presupuesto_statements:1038` | `if r is not None and r.` → `if r and r.` | equivalente (propuesto) | canario: 14.204, 0 falsos | — |
| 23 | `presupuesto_statements:1043` | `…ot None and r.ide is not None and ca` → `…ot None and r.ide and ca` | equivalente (propuesto) | canario: 14.122, 0 a 0 (ide de `obrparpar`; 0 es la raiz) | — |
| 24 | `presupuesto_statements:1050` | `…f linea.naturaleza is not None))` → `…f linea.naturaleza))` | hueco | `test_f023_t20_naturaleza_vacia_tambien_se_busca` (H1) | 06bf98e |
| 25 | `presupuesto_statements:1070` | `if resultado.plan is not None:` → `if resultado.plan:` | equivalente (propuesto) | canario: 14.201, 0 falsos (`PlanFila`) | — |
| 26 | `presupuesto_textos:40` | `…CAMPOS_LEGIBLE = 17` → `…CAMPOS_LEGIBLE = 18` | hueco | `test_f023_t20_un_registro_de_17_campos_es_legible` | 06bf98e |
| 27 | `presupuesto_textos:67` | `….quantize(Decimal(1).scal` → `….quantize(Decimal(2).scal` | equivalente (propuesto) | DIF 300.000 casos de `redondear` (filos de 5, ceros con signo, 0-8 decimales), 0 dif.: `quantize` solo usa el exponente | — |
| 28 | `presupuesto_textos:101` | `…(a, b) if x and a is not None and b` → `…(a, b) if x and a and b` | hueco | `test_f023_t20_factor_cero_es_un_factor` | 06bf98e |
| 29 | `presupuesto_textos:123` | `…- 1 - (elementos[-1] == "` → `…- 1 - (elementos[-2] == "` | hueco | `test_f023_t20_campos_mira_el_ultimo_elemento` | 06bf98e |
| 30 | `presupuesto_textos:242` | `…ea.rendimiento or 0)` → `…ea.rendimiento or 1)` | hueco | `test_f023_t20_linea_nueva_con_rendimiento_cero` | 06bf98e |
| 31 | `presupuesto_textos:244` | `tipo = "" if linea.tipo is None else` → `tipo = "" if not linea.tipo else` | equivalente (propuesto) | canario: 226, 0 a 0; el modelo rechaza `tipo` 0 (3.156 en el corpus, 0 pasan) | — |
| 32 | `presupuesto_textos:250` | `…f linea.naturaleza is not None:` → `…f linea.naturaleza:` | hueco | `test_f023_t20_linea_nueva_con_naturaleza_vacia` (H1) | 06bf98e |
| 33 | `presupuesto_textos:290` | `if linea.texto is not None:` → `if linea.texto:` | hueco | `test_f023_t20_cambios_a_cero_o_vacio[texto]` | 06bf98e |
| 34 | `presupuesto_textos:294` | `if linea.precio is not None and no` → `if linea.precio and no` | hueco | `test_f023_t20_cambios_a_cero_o_vacio[precio]` | 06bf98e |
| 35 | `presupuesto_textos:301` | `…linea.rendimiento is not None else (` → `…linea.rendimiento else (` | hueco | `test_f023_t20_cambios_a_cero_o_vacio[rendimiento]` | 06bf98e |
| 36 | `presupuesto_textos:325` | `if linea.linea is None:` → `if not linea.linea:` | equivalente (propuesto) | canario: 40, 0 a 0; el modelo rechaza `linea` 0 (`gt=0`; 4.749 en el corpus, 0 pasan) | — |
| 37 | `presupuesto_textos:344` | `…indice in range(min(cambi` → `…indice in range(max(cambi` | hueco | `test_f023_t20_base_del_porcentaje_entre_dos_cambios` | 06bf98e |
| 38 | `presupuesto_textos:346` | `…ce].es_porcentaje and all(r` → `…ce].es_porcentaje or all(r` | hueco | `test_f023_t20_tras_un_cambio_solo_se_rebasan_los_porcentajes` | 06bf98e |
| 39 | `presupuesto_textos:348` | `…nea in cambios if linea.linea is None]` → `…nea in cambios if not linea.linea]` | equivalente (propuesto) | canario: 40, 0 a 0; idem | — |
| 40 | `update_presupuesto_use_case:65` | `PAGINA_ARBOL = 5000` → `PAGINA_ARBOL = 5001` | hueco | `test_f023_t20_pagina_del_arbol_de_5000` | 06bf98e |
| 41 | `update_presupuesto_use_case:146` | `if nuevo is not None and nu` → `if nuevo and nu` | equivalente (propuesto) | canario: 12.084, 0 falsos (`NodoNuevo`) | — |
| 42 | `update_presupuesto_use_case:159` | `…lculado": None if fila is None or fi` → `…lculado": None if not fila or fi` | equivalente (propuesto) | canario: 12.084, 0 falsos (`PlanFila`) | — |
| 43 | `update_presupuesto_use_case:228` | `…nd((self._reloj() - arran` → `…nd((self._reloj() + arran` | hueco | `test_f023_t20_duraciones_con_reloj_parado` | 06bf98e |
| 44 | `update_presupuesto_use_case:331` | `…_trabajo) * 1000, 1)` → `…_trabajo) * 1000, 2)` | hueco | `test_f023_t20_trabajo_en_decimas_y_sentencias_contadas` | 06bf98e |
| 45 | `update_presupuesto_use_case:359` | `…nd((self._reloj() - inici` → `…nd((self._reloj() + inici` | hueco | `test_f023_t20_duraciones_con_reloj_parado` | 06bf98e |
| 46 | `update_presupuesto_use_case:588` | `…lumnas, f, strict=True))` → `…lumnas, f, strict=False))` | equivalente (propuesto) | canario `l`: 107 filas releidas, largo siempre 9 = columnas del SELECT | — |
| 47 | `update_presupuesto_use_case:635` | `…elf.sentencias += 1` → `…elf.sentencias += 2` | hueco | `test_f023_t20_trabajo_en_decimas_y_sentencias_contadas` | 06bf98e |
| 48 | `presupuesto_models:135` | `…ault=None, strict=True)` → `…ault=None, strict=False)` | hueco | `test_f023_t20_numeros_de_la_linea_estrictos[rendimiento]` | 06bf98e |
| 49 | `presupuesto_models:136` | `…one, gt=0, strict=True)` → `…one, gt=0, strict=False)` | hueco | `test_f023_t20_numeros_de_la_linea_estrictos[factor]` | 06bf98e |
| 50 | `presupuesto_models:140` | `…ault=None, strict=True)` → `…ault=None, strict=False)` | hueco | `test_f023_t20_numeros_de_la_linea_estrictos[tipo]` (×2) | 06bf98e |
| 51 | `presupuesto_models:182` | `if self.linea is None and s` → `if not self.linea and s` | equivalente (propuesto) | DIF modelo 40.000 peticiones (2.006 validas), 0 dif.; canario 1.923, 0 a 0 | — |
| 52 | `presupuesto_models:188` | `return self.linea is None` → `return not self.linea` | equivalente (propuesto) | idem DIF, 0 dif.; canario 823, 0 a 0 | — |
| 53 | `presupuesto_models:199` | `…(default=None, gt=0, stri` → `…(default=None, gt=1, stri` | hueco | `test_f023_t20_un_nodo_con_ide_1_vale` | 06bf98e |
| 54 | `presupuesto_models:202` | `…one, gt=0, strict=True)` → `…one, gt=0, strict=False)` | hueco | `test_f023_t20_padre_ide_estricto` | 06bf98e |
| 55 | `presupuesto_models:203` | `…th=1, max_length=24)` → `…th=1, max_length=25)` | hueco | `test_f023_t20_padre_codigo_y_ref_de_24_como_mucho[padre_codigo]` | 06bf98e |
| 56 | `presupuesto_models:204` | `…th=1, max_length=24)` → `…th=1, max_length=25)` | hueco | `test_f023_t20_padre_codigo_y_ref_de_24_como_mucho[padre_ref]` | 06bf98e |
| 57 | `presupuesto_models:242` | `…not None or any(p is not None for p` → `…not None or any(p for p` | equivalente (propuesto) | DIF modelo, 0 dif. (`padre_ide` 0 y `''` caen en el campo); canario 792, 0 falsos | — |
| 58 | `presupuesto_models:252` | `…ios_descomposicion is not None:` → `…ios_descomposicion:` | hueco | `test_f023_t20_descomposicion_y_cambios_vacios_no_van_juntos` | 06bf98e |
| 59 | `presupuesto_models:265` | `…h=1, max_length=128)` → `…h=1, max_length=129)` | hueco | `test_f023_t20_largos_de_la_cabecera[database]` | 06bf98e |
| 60 | `presupuesto_models:266` | `…th=1, max_length=24)` → `…th=1, max_length=25)` | hueco | `test_f023_t20_largos_de_la_cabecera[usu]` | 06bf98e |
| 61 | `presupuesto_models:269` | `…d(..., min_length=1, max_` → `…d(..., min_length=2, max_` | hueco | `test_f023_t20_obra_de_un_caracter` | 06bf98e |
| 62 | `presupuesto_models:303` | `….nodos if nodo.ref is not None]` → `….nodos if nodo.ref]` | equivalente (propuesto) | DIF modelo, 0 dif. (`ref ''` rechazada, 9.856 en el corpus); canario 24.281, 0 `''` | — |

## Decisión del humano (2026-12-24)

- **«ok a todo»**: el humano **acepta los 22 equivalentes** de arriba.
- **Lectura en Sigrid** (líder, `consultar_sigrid`, 2026-12-24 09:24, solo lectura):
  `SELECT COUNT(*) FROM dbo.obrparpar WHERE ide = 0` → **0**; `MIN(ide)` → **1**. Los equivalentes 6 y 23 quedan
  cerrados con dato.
- **H1** se registra como **F-037** (pendiente): rechazar `naturaleza: ""` en el modelo de la petición, después de
  integrar F-023. Los tests de los supervivientes 24 y 32 se reescribirán entonces.
