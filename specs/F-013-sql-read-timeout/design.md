# F-013 · Diseño: plazo de la consulta en `sql/read` (v1, 2026-12-16, pendiente de aprobar)

**Rigor: `critico`.** Disparador **4** de «Niveles de rigor» (`CHECKPOINTS.md`): cambia el **contrato público** de
`POST /api/sql/read` (respuesta nueva 504 y tope efectivo de la consulta), que consumen `datamart-seg-anual`, albaranes,
proformas, facturas, retenciones, finanzas-remesas, postventa-incidencias, los scripts y, en cuanto lo publique, mcp-sigrid
(`azure-apps/sigrid_api.md` §10). No escribe en producción. Requisitos: [`requirements.md`](requirements.md).

## 1. Respuesta corta

| Pregunta | Respuesta |
|---|---|
| ¿Qué falla hoy? | `timeout_seconds` solo llega a `pyodbc.connect(timeout=…)` (login). La consulta no tiene plazo y sigue en el SQL Server cuando el balanceador corta a los 230 s |
| ¿Qué cambia? | `execute_read_query` fija `connection.timeout` (plazo de consulta) **antes** de crear el cursor, y traduce el `HYT00`/`HYT01` de pyodbc a `QueryTimeoutError` |
| Tope por defecto | `DEFAULT_QUERY_TIMEOUT_SECONDS`, 30 s, el de hoy (D1) |
| Tope máximo | Nuevo `QUERY_TIMEOUT_CEILING_SECONDS` = **200 s**, por debajo del corte de 230 s. Recorta, no rechaza: el datamart sigue mandando 230 sin 400 (D2) |
| Respuesta al saltar | **504** `{ok:false, error, details:{type:"QueryTimeoutError", timeout_seconds}}`, sin filas (D3) |
| ¿Y los clientes actuales? | Éxito idéntico; validación (`MAX_QUERY_TIMEOUT_SECONDS`) idéntica. Lo único nuevo: una consulta de más de 200 s, o de más de su `timeout_seconds`, ahora se cancela y devuelve 504 en vez de seguir (§9, riesgo R-a) |

## 2. Encaje en la arquitectura

Todo el cambio vive en el adaptador (`infrastructure/repositories/sql_server_repository.py`), que es quien conoce pyodbc; el
dominio solo gana una excepción sin dependencias (`QueryTimeoutError`) y la ruta `sql/read` de `function_app.py` la traduce a
HTTP, como hace ya con `QueryValidationError`. El caso de uso `ExecuteSqlQueryUseCase` no cambia: la excepción lo atraviesa. No se
toca `infrastructure/security/`.

El tope se calcula en el repositorio (y no en el caso de uso) porque `execute_read_query` lo llaman también **siete casos de uso de
dominio** con `SqlReadRequest.model_construct(...)` sin `timeout_seconds` (concepto-gráfico, albarán extendido, comparativo,
factura, partes, albarán clásico y planificación): así las protege a todas sin tocarlas (D4).

## 3. Ficheros a crear

| Fichero | Qué |
|---|---|
| `tests/test_f013_repositorio.py` | R1-R3, R7-R10: `monkeypatch` de `adaptador.pyodbc.connect` (patrón de `tests/test_f011_repositorio.py`) con una conexión falsa que registra el orden `timeout = …` / `cursor()` y un cursor que lanza `pyodbc.OperationalError("HYT00", …)` en `execute` o en `fetchmany` |
| `tests/test_f013_settings.py` | R4, R6: defecto 200, límites 1 y 229 aceptados, 0 y 230 rechazados |
| `tests/test_f013_rutas.py` | R5, R11-R16: la ruta `sql_read` con `build_dependencies` doblado (patrón de `tests/test_f012_rutas.py`), y R16 sobre `UpdatePlanificacionUseCase` con `tests/f026_dobles.py` |

## 4. Ficheros a modificar

| Fichero | Cambio |
|---|---|
| `config/settings.py` | Campo `query_timeout_ceiling_seconds: int = Field(200, alias="QUERY_TIMEOUT_CEILING_SECONDS", ge=1, le=229)`, junto a `max_query_timeout_seconds` |
| `local.settings.sample.json` | `"QUERY_TIMEOUT_CEILING_SECONDS": "200"` junto a `MAX_QUERY_TIMEOUT_SECONDS` (el repositorio no tiene `.env.example`) |
| `domain/models/sql_models.py` | Clase `QueryTimeoutError(Exception)` (§6) |
| `domain/ports/sql_repository.py` | Docstring de `execute_read_query`: aplica el tope de consulta y lanza `QueryTimeoutError` |
| `infrastructure/repositories/sql_server_repository.py` | `execute_read_query` (§6) y un ayudante privado `_tope_de_consulta` (gestor de contexto) reutilizable por F-027 |
| `function_app.py` | En `sql_read`, `except QueryTimeoutError` **antes** de `except ValueError` y de `except Exception` (R12-R14) |
| `tests/test_f011_repositorio.py` | `_AJUSTES` (un `SimpleNamespace`) gana `query_timeout_ceiling_seconds`: sin él, `execute_read_query` lanzaría `AttributeError` antes de conectar y su test de R13 dejaría de medir lo que mide |
| `docs/ARCHITECTURE.md` | «Acceso a datos»: el tope de consulta, el techo de 200 s y el 504 |
| `azure-apps/sigrid_api.md` | Ver §8 (Frontera); commit aparte en `azure-apps` |

## 5. Ficheros que NO se tocan

- `infrastructure/security/*` (guardias): el tope no es un guardia de contenido.
- `SqlReadRequest` y sus validadores (`domain/models/sql_models.py`): `timeout_seconds` se valida como hoy contra
  `MAX_QUERY_TIMEOUT_SECONDS` (R5); no se añade ni quita ningún campo de petición o de respuesta (R15).
- `_connect`: no cambia de firma; el plazo se fija dentro de `execute_read_query` sobre la conexión que devuelve. Así F-027 no
  choca en `_connect` (§7).
- `execute_write_command`, `run_in_write_transaction`, `read_document`, `read_full_row`, `read_rows_by`, `peek_next_ide`,
  `locate_contract`: fuera de alcance (§9, D5).
- Los casos de uso de dominio y sus rutas (R16): ni una línea.
- `ExecuteSqlQueryUseCase`: la excepción lo atraviesa sin capturarla.

## 6. Clases y funciones

**Dominio** (`domain/models/sql_models.py`):

```python
class QueryTimeoutError(Exception):
    """La consulta agoto su tope y SQL Server la cancelo; no hay filas (F-013)."""
    def __init__(self, timeout_seconds: int) -> None: ...   # guarda self.timeout_seconds; mensaje de R13
```

Hereda de `Exception`, **no** de `ValueError` (R11): las rutas capturan `ValueError` como 400 y esto no es un error de la petición.

**Infraestructura** (`SqlServerRepository`):

```python
_SQLSTATE_TOPE = frozenset({"HYT00", "HYT01"})

@contextmanager
def _tope_de_consulta(self, segundos: int) -> Iterator[None]:
    """Traduce el vencimiento del plazo de consulta (SQLSTATE HYT00/HYT01) a QueryTimeoutError."""
    try:
        yield
    except pyodbc.Error as exc:
        if exc.args and exc.args[0] in _SQLSTATE_TOPE:
            raise QueryTimeoutError(segundos) from exc
        raise
```

`execute_read_query`, en este orden:

1. `login = request.timeout_seconds or settings.default_query_timeout_seconds` (R3, como hoy).
2. `tope = min(request.timeout_seconds or techo, techo)`, con `techo = settings.query_timeout_ceiling_seconds` (R2).
3. `with self._connect(..., timeout_seconds=login, ...) as connection:` → `connection.timeout = tope` → **después**
   `cursor = connection.cursor()` (R1). El `_connect` ya cierra la conexión en `finally` (R8).
4. `execute` y `fetchmany(max_rows + 1)` **dentro** de `with self._tope_de_consulta(tope):` (R7). El ayudante envuelve solo esas
   dos llamadas: un `HYT00` de `pyodbc.connect` (login) queda fuera y no se traduce (R10).
5. Columnas, recorte y `truncated`, como hoy (R15). Si salta R7, la excepción sale antes de construir la tupla: no hay filas.

**Entrada HTTP** (`function_app.sql_read`): `except QueryTimeoutError as exc:` → `logger.warning("QueryTimeoutError en sql/read:
base=%s tope=%s s", request_model.database, exc.timeout_seconds)` (R14; `request_model` ya existe si se llegó a ejecutar) →
`error_response(str(exc), status_code=504, details={"type": "QueryTimeoutError", "timeout_seconds": exc.timeout_seconds})`.

Mensaje (R13), con N el tope: «La consulta supero el tope de N s y el servidor la cancelo; no se devuelve ninguna fila. Acotala
(filtros, TOP, agregacion en SQL) o pagina con OFFSET/FETCH.» (sin tildes, como el resto de mensajes del repositorio).

## 7. Superficie compartida con F-027 (previa de `sql/write`, va detrás)

| Pieza | F-013 | F-027 | Cómo no chocar |
|---|---|---|---|
| `sql_server_repository.py` | `execute_read_query`, `_tope_de_consulta`, constante `_SQLSTATE_TOPE`, import de `QueryTimeoutError` | `execute_write_command` (modo previa con ROLLBACK) | Métodos distintos. F-027 parte de `dev` con F-013 mezclada y **reutiliza** `_tope_de_consulta` y el orden `connection.timeout` antes de `cursor()` para dar plazo también a `sql/write` (hoy tampoco lo tiene) |
| `_connect` | No cambia | Si necesita cambiarlo, es suyo | F-013 no lo toca a propósito |
| `domain/models/sql_models.py` | Añade `QueryTimeoutError` al final del bloque de lectura | `SqlWriteRequest`/respuesta | Regiones distintas |
| `config/settings.py` | Un campo junto a `max_query_timeout_seconds` | Los suyos junto a los de escritura | Regiones distintas |
| `function_app.py` | Handler `sql_read` | Handler `sql_write` | Funciones distintas; F-027 puede copiar el `except QueryTimeoutError` |
| `azure-apps/sigrid_api.md` | §3.4, §4, §4.1, §6, §8.1, §12 | §8.2 (y `mcp_sigrid.md`, de su dueño) | Secciones distintas; cada una en su commit de `azure-apps` |

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí.** Cambia el contrato de `sql/read` (respuesta nueva 504 `QueryTimeoutError`; el tope de
la consulta pasa a cumplirse y queda limitado a 200 s) y añade la App Setting `QUERY_TIMEOUT_CEILING_SECONDS` (opcional: sin
fijarla vale 200). Se actualiza **`azure-apps/sigrid_api.md`**, en el mismo trabajo y en un commit aparte (protocolo de
`CLAUDE.md`: `pull --rebase` antes, solo nuestro documento, el push lo hace el humano):

- §3.4 y §4.1: el corte de 230 s ya no deja consultas vivas; el techo de 200 s manda sobre `MAX_QUERY_TIMEOUT_SECONDS` (230 en
  la instancia `dev`), que solo decide qué valor se acepta.
- §4 (tabla de variables): `QUERY_TIMEOUT_CEILING_SECONDS`.
- §6.1 (`timeout_seconds`): «tope de la **consulta** (y del login); se aplica `min(timeout_seconds, 200)`» y la respuesta 504.
- §6 (subsección nueva): el 504 `QueryTimeoutError`, que no trae filas, y qué hacer (acotar o paginar; reintentar la misma
  consulta tal cual vuelve a agotar el tope).
- §8.1 y §12 («Timeout a los ~230 s» pasa a «504 `QueryTimeoutError`»).

`mcp_sigrid.md` es de mcp-sigrid: no se toca; el líder avisa a su dueño (Fermín González) del contrato del 504. No se toca ningún
recurso de Azure; la App Setting nueva solo hace falta si el humano quiere otro valor que 200.

## 9. Riesgos, alternativas descartadas y fuera de alcance

- **R-a (compatibilidad, el principal).** Una lectura que hoy tarda entre su `timeout_seconds` (o 200 s) y 230 s y llega a tiempo
  pasará a dar 504. Candidatos: el datamart (manda 230 y pagina a 10.000 filas) y proformas (60 s, 3 intentos). Mitigación: T11,
  lectura de duraciones del datamart antes de desplegar (solo lectura, en sus propios registros); si hay páginas de más de 200 s,
  se avisa al datamart para bajar `page_size` antes del despliegue.
- **R-b (alcance del plazo ODBC).** Por la especificación ODBC, `SQL_ATTR_QUERY_TIMEOUT` cubre la ejecución; si el ODBC Driver 18
  lo aplica también a `fetch` no está medido. El diseño traduce el `HYT00` venga de `execute` o de `fetchmany` (R7). Lo que no
  cubre: serializar y enviar una respuesta enorme; por eso el techo deja 30 s de margen al balanceador. Se mide en T12.
- **R-c (reintentos de los clientes).** Proformas, facturas, finanzas-remesas y el datamart reintentan ante 5xx; un 504 se
  reintentará, como hoy el corte del balanceador, pero cada intento ya se cancela en el servidor. Se documenta en `sigrid_api.md`
  que reintentarlo tal cual no ayuda.
- **R-d (hallazgo, fuera de alcance).** pyodbc copia el plazo al cursor **al crearlo**: `cursor.connection.timeout = …` dentro de
  `work(cursor)` (concepto-gráfico, albarán extendido, comparativo, factura, partes, planificación) llega tarde y no aplica a ese
  cursor; `run_in_write_transaction` tampoco lo fija antes. Las transacciones de escritura de dominio **no tienen plazo de
  consulta** hoy. Propuesta: feature aparte (D5), no aquí: cambia el comportamiento de escrituras en producción y merece su
  propia verificación.
- **Descartado: bajar `MAX_QUERY_TIMEOUT_SECONDS` a 200** (D2 (b)): el datamart manda 230 en cada página y recibiría 400 (ya pasó
  con 300 el 2026-08-18: 31 tablas sin leer una fila). Descartado **fijar el plazo en `_connect`** para todo el adaptador:
  arrastraría `documents/read` y las escrituras, que son D5. Descartado **`SET LOCK_TIMEOUT`/`QUERY_GOVERNOR_COST_LIMIT`**: no
  limitan el tiempo de reloj; y **cancelar desde otro hilo** (`cursor.cancel()` con temporizador): más piezas para lo que el driver
  ya hace.

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Tope por defecto de `sql/read` sin `timeout_seconds` | (a) `DEFAULT_QUERY_TIMEOUT_SECONDS` = 30 s, el de hoy; (b) otro valor | (a): es el que ya usan los clientes que no lo mandan | (a), humano 2026-12-16 |
| D2 Tope máximo bajo el corte de 230 s | (a) nuevo `QUERY_TIMEOUT_CEILING_SECONDS` = 200 que **recorta** sin rechazar (compatible con el datamart); (b) bajar `MAX_QUERY_TIMEOUT_SECONDS` a 200 en la instancia (400 al datamart hasta que cambie); (c) como (a) pero con 220 | (a) | (a), humano 2026-12-16 |
| D3 Código HTTP cuando salta | (a) 504 con `details.type` `QueryTimeoutError`; (b) 400, como un error de la petición (los clientes no reintentan); (c) 408 | (a): el servidor no respondió a tiempo; `details.type` lo distingue de un 504 del balanceador | (a), humano 2026-12-16 |
| D4 Lecturas internas de los endpoints de dominio (sin `timeout_seconds`) | (a) también con tope, el techo (200 s); (b) con `DEFAULT_QUERY_TIMEOUT_SECONDS` (30 s; podría romper una lectura lenta de un alta); (c) sin tope, solo la ruta `sql/read` | (a): protege producción sin riesgo de romper un alta | (a), humano 2026-12-16 |
| D5 Plazo en `sql/write`, escrituras de dominio y lectores auxiliares (R-d) | (a) `sql/write` en F-027 y una feature nueva para `run_in_write_transaction`, `documents/read` y lectores auxiliares; (b) ampliar F-013 | (a) | (a), humano 2026-12-16 |
