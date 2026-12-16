<!-- progress/review_F-020_evidencias.md -->
# F-020 · Anexo de la pasada 2 de evidencias (reviewer, 2026-11-29)

Detalle de `progress/review_F-020.md`. El anexo de la pasada 1 (recálculo de la pasada 2 de la campaña, rejuzgado de sus
196 muertos, el borde de :213 de §E bis, RM6 y RM7 en `ff07820`) sigue en `git show aa3095d:progress/review_F-020_evidencias.md`.

Todo lo mutado se hizo en **dos copias desechables** del scratchpad sacadas con `git archive 7fed69f` (`copia3`, solo
para el rejuzgado; `copia4`, para lo demás); el árbol de trabajo no se tocó (`git status` limpio). Intérprete
`.venv/Scripts/python`; «tests de F-020» = los **ocho** `tests/test_f020_*.py` (340 en HEAD, verdes en la copia en 4,99 s),
con `-p no:cacheprovider` y `PYTHONDONTWRITEBYTECODE=1`. Nada contra Sigrid ni contra la API desplegada.

## A. La cota (`ee4b7a2`) y su fase RED, reproducida

- Diff: `MAXIMO_MAGNITUD = 10**12` y `le=MAXIMO_MAGNITUD` en `cantidad`, `precio_referencia` (R13), `precio`,
  `precio_neto`, `importe`, `cuota_iva` (R19) y los cuatro totales (R24). Nada más en producción en `aa3095d..7fed69f`.
  `dto` no lleva cota porque ya va en (0, 100). Es la única puerta: `fallos_de_cuadre` no cambia.
- RED mía: en `copia4`, quitado `, le=MAXIMO_MAGNITUD` (constante intacta) → `pytest tests/test_f020_cota.py`:
  **11 failed, 2 passed** (el reproductor por la ruta y las 10 magnitudes; pasan los dos que miran dentro de la cota).
  Restaurado: el fichero vuelve a ser byte a byte el del `git archive`. Coincide con la RED de `impl_F-020.md` §CR2.

## B. La garantía, atacada (`ataque_cota.py`, `copia4`)

**Sondas del modelo** (cantidad | precio | precio_neto con dto | importe | total):

| Entrada | Resultado |
|---|---|
| `10**12` (entero JSON), `1e12`, `999999999999.99` | admitido en los cinco (justo en la cota) |
| `10**12 + 1`, `1000000000000.0001`, `10**18` | 400 `less_than_equal` en los cinco |
| `10**400` (entero), `True`, `"1e3"` | 400 `float_type` |
| `nan`, `inf` | 400 `finite_number` (`allow_inf_nan=False`) |
| `-0.0` | admitido (es 0); `-1e-300`: 400 `greater_than_equal` |
| `5e-324` | solo `precio` lo admite (sin tope de decimales); los demás, 400 por decimales |
| `1e-7`, `1.5e-6` en `cantidad` | 400 (más de 6 decimales): la `cantidad` no nula más pequeña es 0,000001 |
| `dto` 0,01 y 99,99 | admitidos; 99,999, 5e-324, 0, -0,0 y 100: 400 |

**Producto cartesiano de extremos** (10 cantidades × 12 precios × 5 `dto` × 8 netos × 8 importes × 3 IVA, uno con
tasa de 30 cifras): **115.200 combinaciones, 97.920 admitidas por el modelo, 0 lanzan** en `fallos_de_cuadre`, 0 dan un
`json.dumps(..., allow_nan=False)` que falle, y **0 difieren** entre `prec 60` y `prec 61` (módulo mutado cargado aparte).

**Por la ruta** (prueba desechable en `copia4`, borrada después): la petición en la cota que cuadra (`importe` 10^12,
`cantidad` 10^6 y 10^12) da **200 `previsto`**, y con `commit` y el doble transaccional **200 `creado`** (relectura
de R33 cuadra con floats de 10^12); el extremo `cantidad` 0,000001 + `dto` 99,99 + neto 1e-10 + `importe` 10^12 da
**400 `ofertas_no_validas`**; `1e400` y `NaN` literales, **400** «Solicitud invalida.»; un entero de 10^30 en `cantidad`,
**400**; uno de 5.001 cifras, 400 por el `ValueError` del parser (mensaje de Python en `error`: deuda previa de la ruta);
`-0.0`, 400 de cuadre. **Ninguna respuesta 500.**

**Las cuentas** (las de `design.md` y `impl_F-020.md`, rehechas): todas las entradas son `Decimal(repr(float))`, ≤ 17
cifras significativas. Productos: `can·precio` ≤ 34 cifras, `·(1 − dto/100)` (≤ 4 decimales) ≤ 38; `can·neto` ≤ 34 y
su resta con `importe` ≤ 40 (exponente ≥ −16, magnitud ≤ 10^24); `redondear_euros` de ≤ 10^24 pide 27; sumas de ≤ 1.200
líneas, ≤ 10^28. Todo exacto en 60. Lo único inexacto, `importe / can` con `can` ≥ 10^-6: ≤ 10^18, `quantize(1E-10)`
pide **29** cifras. Con `prec 28` (el contexto por defecto) ese extremo **sí** lanza: la línea `prec = 60` es necesaria;
subirla a 61 no cambia nada.

## C. :213 dentro de la cota: buscado construyendo (`empates_213.py`)

Doble redondeo: el cociente se redondea a 60 (o 61) cifras y luego a 10^-10 con HALF_UP; solo cambiaría el resultado
si el cociente exacto quedase a menos del error de 60 cifras (≤ 5·10^-42 con 19 cifras enteras) de un medio paso
`(k + ½)·10^-10`. Con `importe = I/100` y `can = C/10^6` enteros, `|q − t| = |2·10^14·I − (2k+1)·C| / (2·10^10·C)`:
el numerador es entero, así que es **0 (empate exacto: cabe en ≤ 30 cifras, igual en las dos)** o **≥ 1/(2·10^28) =
5·10^-29**. Construidos a propósito 176.904 cocientes pegados a un medio paso (`C` = 2^a·5^b ± 1 y 3.000 al azar hasta
10^18; `I` = el entero más cercano al empate, ≤ 10^14): **982 empates exactos, 0 diferencias** entre `prec` 60, 61 y
200; distancia mínima no nula medida 5,2·10^-21 (≥ la cota teórica). Peor caso, 10^12 / 0,000001: 29 cifras.

## D. Recálculo de la pasada 3 (C4 bis), sin ejecutar la suite (`recalc3.py`)

| Fichero | Líneas | Mutantes |
|---|---|---|
| `application/use_cases/comparativo_statements.py` | 1009 | 247 |
| `application/use_cases/create_comparativo_use_case.py` | 783 | 241 |
| `config/settings.py` | 16 | 4 |
| `domain/models/comparativo_models.py` | 258 | 109 |
| `function_app.py` | 72 | 8 |
| **Total** (origen rama, `73d7529`..rama) | **2138** | **609** → **339** candidatos → **204** = ⌈0,6·339⌉ |

La muestra recalculada es **idéntica mutante a mutante** a los 204 de `progress/mutacion_F-020.json` (0 de más, 0 de
menos); el JSON dice `fiable: true`, `criterio: codigo_1`, `sha 788c8da…`, regla y semilla del nivel, 192 muertos, 11
supervivientes y 1 timeout, como el informe. **RM1:** `788c8da..7fed69f` solo toca tests y papeleo (`git diff --stat`):
el alcance medido es el de HEAD. **Coherencia (RM2):** 162 juzgados por subconjunto + 49 con la suite entera = 211 =
204 + 7 revalidados; 204 × 201,1 = 41.024 ≈ 41.015,8 s; media con la suite entera 711,4 s frente a base 1.306,7 s
(0,54: `-x` aborta en el primer fallo); los 6 supervivientes de modelo y el timeout son líneas de importación (suite
entera), los 5 revalidados son :183, :213, :522, :558 y :156. Base verde, «Sin veredicto» 0, sin cabecera de campaña no
válida, sin podados ni indeterminados. **El `--timeout 2400` fijo quedó por debajo de 2 × base (2.613 s)**: es lo que
dio el timeout de :444 bajo carga (observación, como en la pasada 1).

## E. Rejuzgado de los 204 con solo los tests de F-020 (RM4, `rejuzgar3.py`, `copia3`)

Los **204** evaluados, uno a uno: mutante aplicado en `copia3` (reconstruido con `generar_mutantes` y casado por
fichero, línea, columna, operador, original y mutado), los ocho ficheros de F-020 con `-x`, y restaurado. Media 6,1 s,
máximo 10,2 s; `copia3` comprobada después contra `git show 7fed69f` en los cinco ficheros del alcance.

| Veredicto de la campaña | Con solo F-020 | Lectura |
|---|---|---|
| 192 muertos | **192 con código 1** | ninguna muerte fabricada por la carga de la máquina ni por un `test_f059_*` |
| 8 supervivientes cerrados con test (:183; models :113, :125, :156, :181, :201-:203) | **8 con código 1**; cae primero el test nuevo de `04a3828` que dice el informe | RED de cada uno, reproducida |
| 1 timeout (statements :444, `frozen=False`) | **código 1 en 6,3 s** (`test_f020_t15_resueltas_y_obra_inmutables`) | era carga, no cuelgue: muerto |
| 3 supervivientes (statements :213, :522; use case :558) | **código 0**, 340 passed | los equivalentes declarados |

Primer test que cae, por fichero: statements 79, use case 58, mutacion 29, transaccion 24, models 7, settings 4.
**RM3:** ninguno de los declarados equivalentes sale muerto: :213, :522 y :558 sobreviven aquí y en la campaña; de los
otros dos, use case :402 entró en esta muestra con otro operador (`is not None` → `is None`, muerto, que no es el
equivalente) y models :89 (hoy :95, `_decimales` sin tocar) no entró. Los dos se sostienen en HEAD por lo medido en la
pasada 1 (código idéntico).

## F. Supervivientes y tests nuevos de la pasada 3

| Línea | Cierre del implementer | Mi juicio |
|---|---|---|
| statements :183 `necesidad is not None` → truthy | test nuevo | **De hecho equivalente** por la superficie pública: `_fallo` solo recibe `precio.necesidad` (≥ 1 por el modelo) o nada; el test lo mata llamando al ayudante privado con `0`, que no llega nunca. Aceptable como contrato del ayudante, pero no es «hueco real» |
| models :113, :125 `strict=True` → `False` | test nuevo | Conducta de R1/R2 («números estrictos»): `"9.5"` y `"10"` como texto → 400. Bien |
| models :156 neto con `precio_neto` 0 | test nuevo | Conducta: con `dto` 50, `precio` 1, neto 0, `can` 0,001 e `importe` 0 la oferta **cuadra** y el mutante escribiría `pre` 1 en vez de 0 (R22). Bien |
| models :181, :201-:203 | test nuevo | Límites del contrato (24 de `empleado` y `actividad` por la columna, `fecha` estricta, `resumen` desde 1). Bien |
| statements :213, :522; use case :558 | equivalentes | §C y pasada 1 §E: sostenidos |
| statements :444 (timeout) | muerto a mano | ver §E |

## G. RM6 y RM7 en HEAD (`rm6_rev.py`, `rm7.py`, `copia4`)

El delta no quita guardas ni mueve puertas; repetidas igualmente porque cambió la suite. **RM7: 9 de 9 en rojo** con
tests de F-020 (R4 tras construir y tras ejecutar el caso de uso: 1 failed cada una; R4-R6/R8 tras `usu`: 7; R9c tras
LC2: 4; LC13 tras líneas y tras ofertas: 2 y 2; EC1 tras EC2-EC8: 1, tras los INSERT: 2; R33 tras el COMMIT: 11).
**RM6: 3 de 3 en rojo** (`entres` sin `or ""`: 1; guarda `precio_neto is not None`: 68; `ivaides` sin agrupar: 1).
Copia restaurada y comprobada contra `git show 7fed69f` en los cinco ficheros del alcance.

## H. `init.sh` y estado de la máquina

- Antes: `python -m harness.mutacion --feature F-020 --estado` → «Sin campaña de mutación en curso»; ningún proceso de
  `harness.mutacion` de este repositorio vivo (sí la campaña F-081 de `facturas`, 2 workers, ajena).
- `ARNES_SIN_CACHE=1 bash harness/init.sh` (una vez, sobre `7fed69f` con este informe a medio escribir), **exit 0 a la
  primera**: `6528 passed, 47 skipped, 1 warning in 1082.03s`; `PUERTA COBERTURA` 100,0 % de 1.031 líneas cambiadas
  (umbral 90 %, `critico`); `PUERTA TAMAÑO` requirements 148/150, design 225/250, impl 213/220; `PUERTA CARRIL` y
  `CAPA E2E` N/A; ruff, 113 avisos de deuda previa; sin línea `CAPA LOCAL DE RIGOR`. «ENTORNO LISTO». Ningún `test_f059_*`
  cayó: no hubo repetición.
- Corrió en paralelo con el rejuzgado de §E (un proceso en serie sobre `copia3`), sin efecto visible.

## I. Comprobaciones sueltas

- `azure-apps`: `f197953` (solo `sigrid_api.md`, +2/−1, párrafo «Errores» de §8.12) está en `origin/main` (`git branch
  -r --contains`): **ya subido**, aunque `current.md` diga «sin push». La tabla de campos de §8.12 no repite la cota.
- Enteros sin techo en el modelo (`necesidad`, `ente`, `serie`, `empresa`, `estado`; también `linea` en
  `factura_models`): un `ente` de 40 nueves pasa el modelo y, con el doble, acaba en 400 `ofertas_no_validas`. Contra
  SQL Server el parámetro no cabría en `BIGINT` (pyodbc 5.2.0); qué devuelve no es verificable sin Sigrid. Fuera del delta.
- Un entero de más de 4.300 cifras: 400, pero `error` lleva el texto del `ValueError` de Python (deuda de la ruta).
