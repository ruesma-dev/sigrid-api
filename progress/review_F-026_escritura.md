Revisión completa (pasada 1) · encargo 2 de 4: seguridad de la escritura, transacción y ruta · HEAD `be2acb1`

# F-026 · Review parcial: escritura, transacción y ruta (C4 ter, C3)

**Veredicto parcial: APPROVED** (solo este encargo; el veredicto de la feature lo da el líder al juntar los cuatro).
**Nivel de rigor:** `critico`, declarado en `harness/features.json`. Este encargo no recorre RED, cobertura ni mutación.
**Alcance leído:** `requirements.md` (R1-R5, R21-R28), `design.md` §2-§8, `impl_F-026.md`, `ARCHITECTURE.md`, `CONVENTIONS.md`,
`CLAUDE.md`; `function_app.py:562-630`, `config/settings.py:204-212`, `local.settings.sample.json`,
`update_planificacion_use_case.py` (entero), `planificacion_statements.py` (SQL, `desplazar`, plan, bloques, `log`),
`planificacion_models.py`, `tests/f026_dobles.py`, `test_f026_{transaccion,route,settings}.py`; comparado con F-020
(`sigrid_comparativo`, `create_comparativo_use_case._releer`) y con `SqlServerRepository.run_in_write_transaction`.
**Sin** `init.sh` ni la suite completa (prohibidos en este encargo) y sin tocar Sigrid.

## Respuesta corta

**No: con lo medido, el endpoint no puede dejar Sigrid a medias ni escribir lo que no debe.** Todo va en UNA transacción del
repositorio, que hace ROLLBACK ante cualquier excepción (también a mitad de los `UPDATE` por bloques, reproducido con el
repositorio REAL), relee todo lo escrito antes del COMMIT, y la previa no tiene ningún camino hacia la escritura. Hay dos
retoques menores, no bloqueantes, en la relectura del `log` (H1, H2).

## Comprobaciones (con evidencia)

| Pregunta | Resultado | Dónde / cómo |
|---|---|---|
| Llave propia cerrada por defecto | OK | `settings.py:209` `False`; muestra `"false"`; `test_f026_settings` (5 pasan) |
| R4 tras validar y antes del caso de uso; ninguna otra la abre | OK | `function_app.py:587` y `:610-618`; `test_f026_r4_*` (las otras llaves a `True` no abren) |
| R5: dominio, credenciales y `ALLOWED_WRITE_DATABASES` (vacía no abre) | OK | `update_planificacion_use_case.py:288-305`, antes de leer; `test_f026_r5_*` |
| `commit: true` nunca implícito | OK | `planificacion_models.py:182` `default=False, strict=True`; repro C1: `1`, `"true"`, `"True"`, `1.0`, `"1"` → 400 |
| La previa no escribe | OK | `_ejecutar` (`:273`) solo llama a `_escribir` con `commit`; lecturas con credencial de lectura y `autocommit`; el doble falla si la previa abre transacción |
| SQL solo con `?`, sin concatenar valores, validado por el guardia | OK | las 14 constantes pasan por `DatabaseReferenceGuard` en el constructor (`:94-101`); EP4 solo formatea `(?, ?)` (`:921-931`) |
| Ningún DELETE; DML solo EP3, EP4 y EP6 | OK | enumerado con un script: `UPDATE obrfasamb`, `UPDATE pp … obrparpre`, `INSERT INTO dbo.log`; el doble afirma `"DELETE" not in sql` |
| Columnas y filtros de R23 | OK | EP3 `SET plafec, planif WHERE ide AND plafec AND planif`; EP4 solo `planif`, filtrado por `obride`, `amb`, `fas = 0`; ≤ 1.000 filas (2.003 parámetros) |
| No escribe `ruesma_rep` | OK | solo hacia la base de `ALLOWED_WRITE_DATABASES` (que la excluye) y sin referencias cruzadas; igual que F-020 |
| No toca `infrastructure/security/` | OK | `git diff dev...HEAD --stat`: ningún fichero de `infrastructure/`; solo se importa el guardia (patrón de todos los `*_statements`) |
| Applocks en orden fijo, el del `log` el último | OK | `applocks()` `:444-446`; `test_f026_r22_applocks_en_orden…` |
| `UPDLOCK, HOLDLOCK` en EP1 (obr + obrfasamb), EP2 y EP5 | OK | SQL impreso; `test_f026_statements.py:57-88` |
| Relectura R22 antes de escribir | OK | `_trabajo` `:399-411`: cabecera entera (`ide, act, est, plafec, planif`) + `blofaspla`, `planif` de cada miembro de paquete, total con `importe`, conjunto de miembros; recalcula con lo releído |
| Relectura R25 antes del COMMIT, sin `rowcount` | OK salvo H1 | `_releer` `:494-513`: cabecera, cada fila escrita letra a letra, `log`; `rowcount` no se usa en ningún sitio |
| ROLLBACK en todo camino de error | OK | `run_in_write_transaction` `except Exception: rollback; raise`; reproducido abajo (bloque A) |
| `log` con lista blanca y solo cifras y códigos | OK | `insertar_log` exige `LOG_COLUMNAS` exacto; `texto_del_log` exige las 6 claves y las pasa por `int()`; `cod`/`res` de la obra salen de Sigrid, no de la petición |
| 400 sin eco (R27) | OK | `_respuesta_factura_invalida` (sin `input`/`ctx`); mensajes de los validadores constantes; los de `PlanificacionError` sin `usu`/`cod_obra`/`database` (más estricto que F-020, que cita la base) |
| Trazas sin valores (R28) | OK | ruta: `(loc, type)` y códigos; 500 con el tipo, sin traceback (`logger.error`, no `exception`); traza del caso de uso sin `planif` ni importes (`test_f026_r28_*`) |
| Idempotencia ante un COMMIT dudoso | OK (fortaleza) | toda operación es absoluta (R21): reintentar tras un corte da `sin_cambios`, sin segundo `log` |

`test_f026_transaccion.py`, `test_f026_route.py` y `test_f026_settings.py`: **75 passed** (6,7 s). `ruff` sobre los 14 ficheros
nuevos de F-026: limpio. `function_app.py` y `config/settings.py`: 5 avisos, los mismos que en `dev` (I001, BLE001/RUF010 de
`diagnostics/tcp`, S110/BLE001 de `settings.py:255`); la ruta nueva lleva su `# noqa: BLE001` justificado.

## Reproducciones (scratchpad, 26 passed)

Fichero: `C:\Users\pgris\AppData\Local\Temp\claude\90f63e28bbee5bac\5471ca9c-00bc-4e25-8ddb-45ce2c0270ac\scratchpad\test_revision_f026_escritura.py`.
Comando, desde la raíz: `.venv/Scripts/python -m pytest <ruta> -q -p no:cacheprovider --rootdir <scratchpad> --confcutdir <scratchpad>`.

- **A · repositorio REAL con `pyodbc.connect` doblado** (conexión falsa que cuenta COMMIT/ROLLBACK y devuelve el ERP a su foto
  al hacer ROLLBACK, como SQL Server):
  - A1: 1.001 partidas editadas → 2 `UPDATE`; `OperationalError` (timeout) en el **segundo** bloque, con el primero ya
    ejecutado → la excepción sube, **0 COMMIT, 1 ROLLBACK**, conexión cerrada, sin `log`.
  - A2 relectura distinta, A3 `sin_cambios` dentro, A4 `planificacion_modificada`: 0 COMMIT, 1 ROLLBACK cada uno.
  - A5: `pyodbc.IntegrityError` real en el INSERT del `log` → 4 intentos (1 + `DOMAIN_WRITE_MAX_RETRIES`), cada uno con su
    ROLLBACK, y `colision_de_clave`. A6 camino feliz: 1 COMMIT y el timeout de escritura llega a la conexión.
- **B · relectura del `log`**: ver H1-H2.
- **C · frontera**: `commit` y `ambito` estrictos (C1-C3); el 400 repite el **nombre** de una clave extra en `loc` pero no su
  valor (C4), igual que F-012/F-020.

## Decisión 7 (relectura «tolerante» del `log`): ¿abre un hueco para no ver una escritura ajena?

**No.** La fila del `log` la inserta esta transacción y queda con bloqueo exclusivo hasta el COMMIT, bajo el applock
`SIGRID_IDE_log` y con `log.ide` como índice primario único (diccionario de Sigrid: choque → `IntegrityError` → reintento):
nadie puede retocarla entre el INSERT y la relectura. Lo que la tolerancia puede tapar son solo conversiones del propio
motor, y se limita a espacios **de cola** y a la parte decimal de un número. Lo comprobado (bloque B):

- **Sí la caza** (revierte con `filas_afectadas_inesperadas`): un espacio delante en `tex`, `usu` en mayúsculas, otro entero en
  `hor`, otra `cod`, y **dos filas con el mismo `ide`** (la relectura es una lista, no la primera fila).
- **No la caza:** `hor`/`fec` no enteros (`int()` trunca), espacios de cola en `tex`, y `res`/`err` (no se releen, H1).
- `planif` y la cabecera siguen siendo letra a letra (`test_f026_r25_un_planif_releido_con_un_espacio_de_mas_revierte`).

## Hallazgos

| # | Severidad | Fichero:línea | Qué | Reproducción |
|---|---|---|---|---|
| H1 | Menor, no bloquea | `planificacion_statements.py:89-92` (EP7_LOG), `update_planificacion_use_case.py:491` (`_RELEIDAS_DEL_LOG`); el doble lo copia en `tests/f026_dobles.py:157` | Se escriben 14 columnas del `log` y se releen 12: faltan `res` y `err`. R25 dice «el `log`»; F-020 solo contaba filas, así que esto ya es más estricto, pero una diferencia en `res` pasaría. Sin riesgo práctico: `res` sale de `con.res` (misma página de códigos, ≤ 128) y `err` es NULL | `test_b1_lo_que_la_relectura_del_log_no_ve[res]` y `[err]` → `actualizado` |
| H2 | Informativa | `update_planificacion_use_case.py:516-522` (`_normalizado`) | `int(valor)` trunca: un `hor` de `100000.9` pasaría por `100000`. No hay fuente real (las columnas son enteras según el diccionario y la fila es propia), pero «tolerar el tipo» no exige truncar | `test_b1_…[hor_no_entero]`, `[fec_float]` |
| H3 | Observación para T20 | `planificacion_statements.py:914` | Es la primera relectura letra a letra de texto **no ASCII** (`Acción`, `Planificación`, `ámbito`) en un endpoint de dominio. Si el driver devolviera las tildes de otra forma, **toda** grabación revertiría (fallo seguro: nunca graba mal). T20 paso 4 (`estado: "actualizado"`) lo confirma | — (depende del driver real) |
| H4 | Riesgo de diseño aceptado (D8) | design §9 | Con el escritorio abierto en la misma obra, una edición guardada allí tras un `ampliar` de la API (que pone `0` delante de **todas** las cadenas) se guarda con la alineación vieja. Lo cubre «gana el último»; conviene decirlo en el resumen al humano | — (concurrencia con el escritorio) |

**Fuera de este encargo, igual que F-020:** la previa no compara `database` con `ALLOWED_DATABASES` (lee con la credencial de
lectura); no escribe nada.

## Cambios recomendados (no bloqueantes)

1. H1: añadir `res` y `err` a `EP7_LOG` y a `_RELEIDAS_DEL_LOG` (con el mismo `rstrip`; `err` esperado `None`) y al
   `_r_releer_log` de `tests/f026_dobles.py:157`, con un test que retoque `res` tras el INSERT y espere
   `filas_afectadas_inesperadas`.
2. H2: en `_normalizado`, no truncar: dejar el número tal cual si no es entero (`int(v) if v == int(v) else v`), con un test
   de un `hor` no entero que revierta.
3. Opcional: subir A1 a la suite (excepción en el segundo bloque, con el repositorio real), porque hoy ningún test unitario
   ejercita el ROLLBACK de `run_in_write_transaction`; el de la suite (`otra_excepcion_no_se_disfraza`) usa el doble.

## Checkpoints de este encargo

**C3 · arquitectura y convenciones**
- [x] Hexagonal: `planificacion_models` solo importa `pydantic`/`decimal`/`typing`; el caso de uso no importa infraestructura;
  `planificacion_statements` importa el guardia de `infrastructure/security`, como todos los `*_statements` (F-004…F-020).
- [x] Primera línea con la ruta en los 16 `.py` tocados o nuevos.
- [x] Sin `print`, sin TODO, sin secretos (solo `"clave-de-prueba"` en el doble de tests), sin dependencias nuevas.
- [x] Base correcta: escritura solo hacia `ALLOWED_WRITE_DATABASES` (`ruesma`); `ruesma_rep` ni se nombra.
- [x] `cod`/`res`/`tip` de la obra se leen de `con` (`LP2` con `JOIN dbo.obr`).
- [x] Nada que recalcular: `planif` y la cabecera no tienen derivados (M111, design §8); sin triggers que suplir.
- [x] Estados: `obrfasamb.act`/`est` y `log.est` no son estados de `conest` (M113, M111); el estado de la obra no se mira (R8).
- [x] SQL con `?`; agregados en SQL (`MAX(ide)`); `LP4`/`LP5` traen miles de filas a propósito (design §8) y una lectura
  truncada para antes de escribir (`:319-320`).

**C4 ter · rutas sensibles**
- N/A: el repositorio no tiene `harness/rutas_sensibles.json` (solo el `.ejemplo.json`); sin esa declaración el bloque es N/A
  por definición de `CHECKPOINTS.md`. Aun así, lo sensible se ha revisado a mano: `infrastructure/security/` intacto,
  `function_app.py` y `config/settings.py` como arriba.

## Automejora (propuesta, no aplicada)

- `CHECKPOINTS.md` C4 (o una regla del reviewer): «una relectura previa al COMMIT relee **todas** las columnas que escribe, o el
  informe del implementer lista cuáles deja fuera y por qué». H1 pasó porque el doble copia la misma lista que el código.
