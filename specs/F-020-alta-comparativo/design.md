# F-020 · Diseño: `POST /api/sigrid/comparativo` (v4)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (escribe en producción: el SQL Server de
Sigrid, `ruesma`, tablas `con`, `com`, `comlin`, `comprv`, `dco`, `dcopro`, `rac`, `log`) y **4** (contrato público nuevo,
consumido por Compras y otras apps). Requisitos: [`requirements.md`](requirements.md). Mediciones:
[`explore_F-020.md`](../../progress/explore_F-020.md) (M78-M98).

v4 (2026-11-26): D1-D18 decididas; correcciones del humano aplicadas (precios emparejados por necesidad, cuadre medido en
`decimal`, inserción por bloques y topes medidos, idempotencia que compara contenido, empleado por oferta, margen de fechas,
numeración de tareas). Nuevas abiertas D19-D23. Lanzar las firmas es **F-024** (`pending`); F-020 deja el comparativo listo.

## 1. Respuesta corta

| Pregunta | Respuesta (medida) |
|---|---|
| ¿Qué escribe la UI al crear? | `con` 46 + `com`, `comlin` ×N; por oferta `con` 12 + `dco` + `dcopro` ×N + `comprv`; `log` `ope 1` por cada `con` (M79); «Oferta recibida» añade `rac` + `log ope 5` (M96) |
| ¿Qué manda la app? | Obra, serie, estado, fecha, resumen, actividad, tipo de contrato, empleado, `usu`; por línea necesidad, cantidad y precio de referencia; por oferta ente, forma de pago, estado, fecha, resumen, empleado, referencia, totales y, por necesidad, precio bruto, `dto`, neto, importe, IVA y cuota |
| ¿Qué pone la API? | `ide` y `cod` reservados, transacción, `log`, `rac` de R12d, `synckey`, `pos`/`numlin`, sellos de hora y lo que la UI copia de las fichas (D13). **Ningún importe** |
| ¿Qué comprueba? | Existencia y formato, estado admitido, margen de fechas, UTE, que los totales cuadran con las reglas de M95 y la idempotencia por contenido |
| ¿Cuánto tarda? | Por bloques: al tope (400 × 20, 1.200 `dcopro`) ~50 `INSERT`; objetivo < ½ `APPLOCK_TIMEOUT_MS` (R8c) |
| ¿Firmas? | No: F-024. La API no escribe `confir` ni ejecuta «Validar comparativo» |

## 2. Encaje en la arquitectura

Patrón de `sigrid/factura` (F-008): ruta con llave propia en `function_app.py`, modelo Pydantic, caso de uso que valida con
lecturas y ejecuta en `run_in_write_transaction` un trabajo reentrante, y un módulo puro de sentencias y filas. **No hereda** de
`CreateAlbaranCompraUseCase`. Importa funciones puras ya probadas: de `albaran_compra_statements` `DCA_COLUMNAS` (`dco` tiene **las
mismas 145 columnas**), `L15C_CUENTAS`, `L15D_NATURALEZA_DE_FICHA`, `naturalezas_elegidas`, `siguiente_cod`, `sellos_del_alta`,
`texto_de_dto`, `redondear_euros` (**solo para comparar**, R24) y `resolver_cascada(contrato=None, respaldo=None, …)` para banco y
dirección del `prv`; de `parte_reclamacion_statements` `CON_COLUMNAS`; de `factura_statements` `LF12_IVAS`. Infraestructura: nada
nuevo (el `INSERT` de varias filas es SQL parametrizado normal).

**Límite de microservicio:** dentro. Es escritura de dominio sobre Sigrid; la lógica de compras (qué necesidades, a quién invitar,
qué precios, IVA, descuentos e importes) es del llamante, que lee Sigrid por `sql/read`.

## 3. Ficheros a crear

| Ruta | Capa | Qué |
|---|---|---|
| `domain/models/comparativo_models.py` | domain | `ComparativoRequest`, `LineaComparativoIn`, `OfertaIn`, `PrecioOfertaIn`, `TotalesOfertaIn`, `ComparativoResultado`, `ComparativoError(ValueError)` con `codigo` y `details` |
| `application/use_cases/comparativo_statements.py` | application | SQL constante `LC1`-`LC16` y `EC1`-`EC12` con `?`, validado con `DatabaseReferenceGuard`; listas blancas; constructores puros; numeración; cuadre; bloques |
| `application/use_cases/create_comparativo_use_case.py` | application | `CreateComparativoUseCase.run(request)` |
| `tests/f020_dobles.py`, `tests/test_f020_{models,settings,route,statements,use_case,transaccion}.py` | tests | `SqlRepository` doblado, sin red ni BBDD |

## 4. Ficheros a modificar

| Ruta | Cambio |
|---|---|
| `function_app.py` | Ruta `sigrid/comparativo`, `_exigir_escritura_de_comparativos` (R4), manejo de `ComparativoError` y 400 sin `input`/`ctx` (R35); usa `deps[0]`, `deps[1]` sin cambiar la tupla |
| `config/settings.py` | `SIGRID_COMPARATIVO_WRITE_ENABLED` (False), `_PREFIJOS_REFERENCIA` ([]), `_MAX_LINEAS` (400), `_MAX_OFERTAS` (20), `_MAX_LINEAS_OFERTA` (1.200). Solo llave, prefijos y topes técnicos (R37) |
| `.env.example`, `local.settings.sample.json` | Las cinco, sin valores reales |
| `docs/ARCHITECTURE.md`, `CLAUDE.md` (mapa) | Ruta, modelos, caso de uso, applocks |
| `azure-apps/sigrid_api.md` | §4, §7.6, §8.12 (nueva: qué manda el llamante, cómo lo lee de Sigrid, reglas de cuadre de R24 y `cuenta_no_resuelta`), §9.6 (DNC, `ref`, ficticios, `entide`, estados, `rac`), §10 (Compras). Commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

`infrastructure/security/*`, `domain/ports/sql_repository.py` y el adaptador; los casos de uso y modelos de F-004 a F-018
(`albaran_compra_statements`, `factura_statements` y `parte_reclamacion_statements` solo se **importan**); los ajustes
`SIGRID_ALBARAN_*`, `SIGRID_PROFORMA_*`, `SIGRID_FACTURA_*`, `APPLOCK_TIMEOUT_MS` y `SIGRID_DOCUMENT_ALLOWED_CONTIP`; `scripts/`.
`azure-apps/compras.md` es de Compras: no se toca.

## 6. Clases, funciones y filas

```python
class CreateComparativoUseCase:
    def __init__(self, repository: SqlRepository, settings: Settings, hoy: Callable[[], date] = hoy_en_madrid) -> None: ...
    def run(self, request: ComparativoRequest) -> dict[str, Any]: ...

def emparejar_precios(lineas, precios) -> dict[int, PrecioOfertaIn] | None          # R2: por necesidad; None si falta/sobra/repite
def validar_lineas(lineas, necesidades, obra_ide, fichas) -> list[LineaResuelta]       # R14-R17
def validar_ofertas(ofertas, entes, formas_pago, ivas, estados, empleados, hoy) -> list[OfertaResuelta]  # R9b, R12, R12b-c, R20
def fallos_de_cuadre(oferta, cantidades: Mapping[int, Decimal], tasas: Mapping[str, Decimal]) -> list[dict]  # R24
# Enmienda CR2 (2026-11-28): `fallos_de_cuadre` no lanza con nada que admita el modelo (R24c, cota 10^12): todo es exacto
# en precisión 60 salvo `importe / can`, de ≤ 19 cifras enteras; `quantize(1E-10)` pide 29.
def estado_admitido(tip: int, est: int, serie: Mapping | None) -> bool                # R12c
def fecha_en_margen(fecha: int, hoy: date) -> bool                                   # R9b: |fecha − hoy| ≤ 31 días
def empresa_en_ute(empresa: int, empstr: Sequence[str]) -> bool                       # R9c
def cod_comparativo(serie, dnc_cod: str, fec: int, maximo: int | None) -> str        # R28
def en_bloques(columnas: Sequence[str], filas: Sequence[Mapping]) -> list[tuple[str, list]]  # R8b
def construir_con(...), construir_com(...), construir_comlin(...), construir_dco(...), construir_dcopro(...),
    construir_comprv(...), construir_rac(...), construir_log(...)                    # copian, no calculan
```

`fallos_de_cuadre` **solo compara**: devuelve `{campo, necesidad?, esperado, diferencia}` por regla incumplida; el `esperado` no
sale de la función hacia ningún constructor. Reglas y tolerancias de R24 en constantes del módulo (`TOLERANCIA_LINEA = 0.01`,
`TOLERANCIA_NETO = 0.005`), medidas en M94-M95; no son ajustes. Redondeo `ROUND_HALF_UP` (`redondear_euros`), como Sigrid en
`decimal`. Tasa de `iva.iva` (`LF12_IVAS`); `I21RCC` (887908) cuadra a 0,21 como `I21` (76 de 76 líneas).

`en_bloques` reparte las filas en sentencias `INSERT INTO dbo.<t> (cols) VALUES (?, …), (?, …)` con `floor(2099 / ncols)` filas y
como mucho 1.000 por sentencia: `dcopro` (71) 29, `dco` (145) 14, `con` (19) 110; las de `comlin`, `comprv`, `rac` y `log`, las que
den sus columnas (T0). Al tope: `dcopro` 42 sentencias, `comlin` 3, el resto 1-2 cada una.

**Petición** (`ComparativoRequest`, `extra="forbid"`, números estrictos; todo obligatorio salvo lo marcado `?`):

| Campo | Notas |
|---|---|
| `database`, `usu` (≤24), `referencia_externa` (1-128), `commit` (defecto `false`) | R3-R7 |
| `empresa` (> 0), `cod_obra` (1-24), `serie` (`sercon.ide`), `estado` (`conest.est`), `fecha` (`AAAAMMDD`), `resumen` (1-128) | R9-R10, R12b-c, R28 |
| `actividad` (`auxpronat.cod`), `tipo_contrato?` (`auxobrcoc.cod`), `empleado` (`con.cod` `tip 43`) | R11, R12 |
| `lineas` (1..N): `{necesidad, cantidad, precio_referencia}` | R13 |
| `ofertas` (1..N): `{ente, forma_pago, estado, fecha, resumen, empleado?, referencia_oferta?, totales: {importe_bruto, base, cuota_iva, total}, precios: [{necesidad, precio, dto?, precio_neto?, importe, iva?, cuota_iva}, …]}` | R19, R24 (`iva?` según D23) |

**Lecturas** (`?`, previa y commit): `LC1` `usu`; `LC16` `conpro.empstr` de `tip 46` (R9c); `LC2` obra (`con` 42 + `obr.cenide`,
`almide`); `LC3` `sercon` por `ide` (`tip`, `emp`, `cod`, `estini`); `LC4` `auxpronat` y `LC5` `auxobrcoc` por `cod`; `LC6`
empleados (`con` 43) por `cod IN`; `LC7` necesidades por `ide IN` con su `dnc` y las columnas de R23 más `pro.prepma`; `LC8`
necesidades ya en `comlin`; L15D/L15C de F-009; `LC9` entes por `ide IN` (`con` 5/40 y la ficha de `prv` o `ref`); `LC10` `auxpag`
por `cod`; `LC11` = `LF12_IVAS` (con la tasa, solo para el cuadre); `LC12` `conest` de `tip` 46 y 12; `LC13` idempotencia: la `dco`
con ese `synckey` y, de su comparativo, obra, `con.res`, cuenta de `comlin` y `comprv`, necesidades y entes; `LC14`-`LC15` `MAX` del
comparativo y de `OC<aa>/`.

**Filas** (lista blanca: lo no nombrado, el vacío del tipo según T0: 0, `''` o `NULL` en `text`). Origen de cada valor: **P**
petición, **M** mecánica de la API, **F** copiado de una ficha (D13), **A** fijo del alta (medido). Ningún valor sale de un cálculo.

- `con` (`CON_COLUMNAS`): `tip` 46 / 12 (M); `cod` (M, R26, R28); `res`, `fec`, `est` (P); `tiemod` del sello (M); `ico`, `hor`,
  `tex` vacíos (A).
- `com`: `dncide` (de las necesidades), `obride`, `empide`, `natide`, `cocide` (P).
- `comlin`: `dncproide`, `can`, `pre` (P); `dncide`, `pos`, `numlin` (M).
- `dco` (`DCA_COLUMNAS`): `entide`, `entref`, `pagide`, `empide` (de la oferta o del comparativo) y los totales de R24b (P);
  `efeide`, `pagtex`, `pagfor` de la forma de pago (F); `entcod`, `entres`, `entcif`, `entciftip`, `entcifpai`, `diremp1`, y del `prv`
  `cueide`, `eioide`, banco y `dirdir1` (F); `obride`, `cenide`, `almide` de la obra (F); `comide`, `cocide`, `hor`, `synckey` (M);
  `cla` 0, `tipgar` −1 (A).
- `dcopro` (`DCOPRO_COLUMNAS`, las 71 de T0): `tar`, `pre`, `dto` (formato, D17), `tot`, `ivacuo`, `ivaide` (P, R22; `ivaide` 0 sin
  `iva`, D23); `can` de la `comlin` (P); de la necesidad y el producto (F, R23); `comide`, `comlinide`, `dncide`, `dncproide`,
  `obride`, `pos`, `numlin` (M).
- `comprv`: `prvide` o `refide` según el `tip` del ente, `docide`, `comide`, `pos` (M).
- `rac` (R12d, D19 (a)): `conide` la oferta, `conproide` 1622 / 1624, `res` el de `conpro`, `est1`/`est2` (1 → 3; 3 → 6), `usu`
  (P), `fec`/`hor` del alta (M); `asiide`, `fir`, `nodesa`, `datpro`, `conaccide`, `dogide` 0 y `tex` vacío (A, M96).
- `log`: `emp`, `ori` 0, `ope` 1 (y 5 para R12d con `tex` «Oferta recibida» / «Proceso ejecutado (Oferta para adjudicar)»), `fec`/`hor`
  del alta (M), `usu` (P), `tab` `con`, `tip`, `cod`, `res` vacío, `est` 1 (M79, M96).

**Orden de validación** (cada fallo para ahí, salvo los de línea y oferta, que se acumulan): R6-R8 → UTE (R9c) → obra, serie, estado
del comparativo y su fecha, actividad, tipo de contrato, empleado (R9-R12c) → idempotencia LC13 (R31) → emparejar precios (R2) →
líneas (R14-R17) → ofertas, con fecha, empleado, estado y cuadre (R20, R24) → construcción pura → previa o transacción.

## 7. Transacción, numeración, bloques y duración

Sin SQL de esquema ni fichero `NN_*.sql`: todo es DML parametrizado en constantes Python, en la capa application, contra `ruesma`.

`run_in_write_transaction` con un `work` reentrante. Todo lo que se puede leer y validar se hace **antes** de abrirla, para que la
transacción solo reserve e inserte. Applocks en orden fijo, compatible con F-008/F-009 (`con` antes que las líneas, `log` el
último): `SIGRID_REFEXT_46`, `SIGRID_SERIE_46`, `SIGRID_SERIE_12`, `SIGRID_IDE_con`, `SIGRID_IDE_comlin`, `SIGRID_IDE_comprv`,
`SIGRID_IDE_dcopro`, `SIGRID_IDE_rac`, `SIGRID_IDE_log`. Dentro:

1. `EC1` repite LC13 (idempotente o conflicto sin escribir, R31).
2. `EC2` `MAX` del sufijo del comparativo con `UPDLOCK, HOLDLOCK`: `con.tip` 46, `emp`, `LEFT(cod, LEN(?)) = ?` con el prefijo,
   `LEN(cod) = LEN(?) + 4` y las 4 últimas solo cifras (sin `LIKE`; fuera las revisiones con letra). `EC3`, el de `OC<aa>/` por
   cada `aa` de las ofertas. Más allá de 9999, más cifras (`siguiente_cod`).
3. `EC4`-`EC8` `MAX(ide)+1` de `con` (1 + P seguidos), `comlin`, `comprv`, `dcopro`, `rac`, `log`, con `UPDLOCK, HOLDLOCK`: una
   lectura por tabla, y los `ide` se reparten en memoria.
4. `EC9` `INSERT` por bloques (`en_bloques`, R8b) en este orden: `con`; `com`; `comlin`; `dco`; `dcopro`; `comprv`; `rac`; `log`.
5. `EC10`-`EC12` relectura antes del COMMIT (R33): cuentas por tabla (`comlin`/`comprv` por `comide`, `dcopro` por `docide IN`,
   `con`, `rac` y `log` por rango de `ide`) y columnas clave (`cod`, `est`, `synckey`, `comlinide`, totales). `NOCOUNT ON`.

**Duración (R8c).** Un reloj monótono mide del primer applock al fin; la traza lleva `duracion_transaccion_ms` y `sentencias`. Por
qué importa: mientras dura, `sigrid/albaran` y `sigrid/factura` esperan el applock `SIGRID_IDE_con` hasta `APPLOCK_TIMEOUT_MS`
(10 s) y fallan si se pasa; el `UPDLOCK, HOLDLOCK` sobre `MAX(ide)` hace esperar a los usuarios del escritorio que dan de alta
cualquier `con`. **Verificación en la grabación de prueba (T19):** se lee la traza (`duracion_transaccion_ms`, `sentencias`) y se
calcula el tiempo por sentencia; si, extrapolado a las ~60 sentencias del tope, pasa de 5 s, se bajan los topes de R8 antes de
abrir la llave, y se anota en `progress/verificacion_F-020.md`. La grabación se hace fuera de horas de oficina para no frenar a
nadie mientras se mide.

Un choque de clave (`IntegrityError` de PK) relanza el `work` hasta `DOMAIN_WRITE_MAX_RETRIES`; agotado,
`ComparativoError(colision_de_clave)`. La previa no toma applocks: `cod` provisional (`MAX`+1 leído) con aviso `cod_provisional`.

## 8. Riesgos, alternativas descartadas y fuera de alcance

- **Escritura en PRODUCCIÓN sin entorno de pruebas.** Llave cerrada y previa por defecto; grabación solo con autorización expresa
  en una obra de prueba (T19). La API no borra: un comparativo de prueba se anula en el escritorio (V5).
- **Importes de la app** (D14 (a)): entra lo que cuadra; un precio mal puesto que cuadra entra tal cual. Las reglas de R24 se
  midieron en `decimal`: la UI las cumple en el 100 % de las ofertas y en el 99,998 % de las líneas (M95); los «descuadres» de M84
  eran del `float` de la medición. El `esperado` del error es diagnóstico: nunca se graba.
- **`cuenta_no_resuelta` rechaza el comparativo entero** (0,7 % de las líneas en la UI, M84) y la app no puede arreglarlo: la
  cuenta sale de la naturaleza del producto (`auxpronat.cuacomcod`) y de las `cua` de la empresa. El fallo lleva el `cod` del
  producto y de su naturaleza; lo corrige Administración (cuenta de la naturaleza o naturaleza del producto) o la app quita esa
  línea. Va en riesgos y en §8.12 de `sigrid_api.md`.
- **Estados con proceso** (D19, D20): REB y ADEF los pone un proceso que deja `rac` y `log ope 5`; deshacer borra el `rac`, así que
  un estado sin él no se deshace (V8). ADEF en la UI solo llega tras adjudicar y «Validar comparativo» rechaza ofertas no recibidas
  (M96): un ADEF dado en el alta podría bloquear la validación en el escritorio. La oferta propuesta se manda en F-024.
- **Duración y bloqueos** (R8c): mitigados con validación fuera, una lectura de `MAX` por tabla e `INSERT` por bloques.
- **Idempotencia** (D7, R31): por `dco.synckey` y comparación de contenido. Si alguien borra **todas** las ofertas en el escritorio,
  un reintento duplicaría.
- **UTE** (D21): fuera de alcance; las de `emp 1` con `obr.tipute` (la 0694) siguen el circuito normal y se admiten.
- **`dco.almide`**: el de la obra (82 %); el 18 % a 0 no tiene regla medida (M86).
- **Fuera de alcance:** crear o tocar la DNC, añadir ofertas a un comparativo existente, revisiones (`com.comide`), PDF de ofertas,
  firmas y «Validar comparativo» (F-024), recargos (`dcorec`, 1,8 %), UTE, adjudicar y contratar (F-021), modificar o anular.

## 9. Frontera

**¿Cruza la frontera del proyecto? Sí.**

- **Endpoint nuevo** `POST /api/sigrid/comparativo` (contrato público para Compras y otras apps).
- **Tablas de Sigrid** escritas por primera vez: `com`, `comlin`, `comprv`, `dco`, `dcopro` y `rac` (además de `con` y `log`).
- **App Settings nuevas** `SIGRID_COMPARATIVO_*` (cinco), en la Function App.
- **Consumidores de lectura**: `datamart-seg-anual` (`compras.comparativos` y su detalle) y el Power BI de comparativos, sin cambio
  de contrato si las filas cumplen M80-M84.
- **Documento del ecosistema**: `azure-apps/sigrid_api.md` (§4, §7.6, §8.12, §9.6, §10), con `git pull --rebase` antes y commit
  aparte en `azure-apps`; push del humano. `compras.md` no se toca (es de Compras).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Origen de las líneas | (a) id de la necesidad (`dncpro.ide`); (b) la API crea `dncpro`; (c) las dos | (a) | (a) (humano, 2026-11-25) |
| D2 Ente de cada oferta | (a) `con.ide` de un `prv` o `ref`; (b) `prv` por CIF; (c) solo `prv` | (a) | (a) (humano, 2026-11-26) |
| D3 OBJETIVO y OFICINA TÉCNICA | (a) ofertas más; (b) App Setting | (a) | Se fijan en la gestión de la app y llegan como ofertas más, sin ajuste (humano, 2026-11-26) |
| D4 Qué ficticios | (a) cualquiera; (b) solo dos | (a) | (a) (humano, 2026-11-26) |
| D5 Estado inicial | (a) el de Sigrid; (b) lo manda la app | (a) | (b), validado (R12b); lista en D16 (humano, 2026-11-26) |
| D6 Serie y código | (a) la app elige la serie y la API reserva el número; (b) solo `<OBR>`; (c) la app manda el código | (a) | (a) (humano, 2026-11-26) |
| D7 Clave de idempotencia | (a) `dco.synckey`; (b) `com.tex`; (c) `conext` | (a) | (a) (humano, 2026-11-26) |
| D8 Descuento | (a) la API calcula el neto; (b) solo neto | (a) | La app manda bruto, `dto?` y neto; la API registra sin recalcular (humano, 2026-11-26) |
| D9 Empleado | (a) de la app; (b) del `usu`; (c) jefe de obra | (a) | (a); por oferta opcional, con el del comparativo por defecto (humano, 2026-11-26) |
| D10 Cantidad y precio de referencia | (a) obligatorios; (b) de la necesidad | (a) | (a) (humano, 2026-11-26) |
| D11 IVA | (a) por línea de la app; (b) por oferta; (c) App Setting | (a) | (a) (humano, 2026-11-26) |
| D12 Forma de pago | (a) de la app, con efecto, texto y fórmula copiados; (b) la de la ficha | (a) | (a) (humano, 2026-11-26) |
| D13 Datos de las fichas | (a) la API los copia; (b) los manda la app | (a) | (a) (humano, 2026-11-26) |
| D14 Totales | (a) la app los manda y la API comprueba que cuadran; (b) sin comprobar | (a) | (a); el error dice campo, esperado y diferencia, solo diagnóstico (humano, 2026-11-26) |
| D15 Firmas | (a) no las lanza la API; (b) feature aparte; (c) grabar VAL | (a) y (b) | (a) en F-020; lanzarlas desde la app es F-024 (humano, 2026-11-26) |
| D16 Estados admitidos | (a) inicial de la serie; oferta PDT, SOL o REB; (b) fuera del circuito; (c) cualquiera | (a) | Comparativo en el inicial de su serie (CURS o CURSINST según la serie); oferta PDT, SOL, REB y ADEF, tras medir el proceso (→ D19, D20) (humano, 2026-11-26) |
| D17 Formato del descuento | (a) número y la API lo pasa a texto; (b) texto | (a) | (a) (humano, 2026-11-26) |
| D18 Fecha y resumen | (a) los manda la app; (b) hoy y `res` compuesto | (a) | (a) (humano, 2026-11-26) |
| D19 REB y ADEF los pone un proceso que deja `rac` + `log ope 5` (M96) | (a) la API escribe además esa fila de `rac` y ese `log` (R12d), como si se hubiera ejecutado; (b) solo `con.est` | (a): el escritorio guarda en `rac` lo ejecutado y deshacer lo borra; sin él, el documento no cuenta como procesado (V8). Lo que se escribe está medido y no tiene programa (ADEF) o sus comprobaciones ya las hace la API (REB) | (a) (humano, 2026-11-26) |
| D20 ADEF en el alta | (a) admitirla en una oferta como mucho (R12c), con D19; (b) no admitirla: la oferta propuesta se manda en F-024 (`confir.docide`) | (b): en la UI ADEF llega **después de adjudicar** (202 de 202) y «Validar comparativo» rechaza las ofertas no recibidas (M96): un ADEF en el alta podría bloquear la validación. Al validar, la propuesta es una oferta en REB | (b) no se admite ADEF en el alta; la propuesta va en F-024 (humano, 2026-11-26) |
| D21 Cómo se reconoce la UTE | (a) la empresa está en `conpro.empstr` de algún proceso `tip 46` (25, 27, 31); (b) `obr.tipute` = 1; (c) solo `emp 1` | (a): lee la configuración de Sigrid, sin ajuste; (b) rechazaría la 0694 de `emp 1` (87 comparativos en 2026, circuito normal, M97); (c) es una lista de negocio | (a) (humano, 2026-11-26) |
| D22 Margen de fechas | (a) ±31 días de hoy en Madrid; (b) año en curso o el anterior; (c) sin margen | (a): la UI pone el día del alta (1.758 de 1.759; ninguna de otro año, M98); 31 días deja holgura y cruza el año solo cerca del cambio | (a) (humano, 2026-11-26) |
| D23 Línea de oferta sin IVA | (a) `iva` opcional: sin él `ivaide` 0 y cuota 0; (b) obligatorio | (a): la UI lo admite (965 líneas de 2026, solo de `prv`, M95) y la API registra lo que manda la app | (a) (humano, 2026-11-26) |
