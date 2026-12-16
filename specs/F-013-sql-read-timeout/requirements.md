# F-013 · `sql/read` aplica `timeout_seconds` como tope de la consulta, no solo del login (v2, 2026-12-16, aprobada; techo 230 s por decisión del humano, 2026-12-16)

Rigor **critico** (disparador 4: cambia el contrato público de `sql/read`; ver `design.md`). Decisiones abiertas D1-D5 en
`design.md` §10: los requisitos se escriben con la opción recomendada y cambian si el humano elige otra.

**El problema, en el código de hoy.** `SqlServerRepository.execute_read_query` pasa `timeout_seconds` a
`pyodbc.connect(timeout=…)`, que es el plazo de **login**. La consulta no tiene plazo: cuando el balanceador corta la petición HTTP
a los 230 s, la sentencia sigue corriendo en el SQL Server de **producción**. mcp-sigrid (SQL libre de lectura para personas) no
publicará esa herramienta sin esto.

**Lo que se sabe de pyodbc (5.2.0, la instalada).** `Connection.timeout` es el plazo de consulta (`SQL_ATTR_QUERY_TIMEOUT`) y pyodbc
lo copia al cursor **solo al crearlo** (`Cursor_New` de `src/cursor.cpp`, leído en el fuente de la etiqueta 5.2.0 el 2026-12-16):
fijarlo después de `connection.cursor()` no afecta a ese cursor. Al vencer, el driver lanza `pyodbc.OperationalError` con SQLSTATE
`HYT00` («Query timeout expired») y cancela la sentencia en el servidor.

## Plazo de la consulta

R1. CUANDO `execute_read_query` ejecute una petición, el sistema debe fijar `connection.timeout` al **tope de la consulta** de R2
**antes** de llamar a `connection.cursor()`. (capa: unit)

R2. El sistema debe calcular el tope de la consulta como `min(timeout_seconds, QUERY_TIMEOUT_CEILING_SECONDS)`; si la petición
llega sin `timeout_seconds` (las lecturas internas de los endpoints de dominio, que construyen `SqlReadRequest` con
`model_construct`), el tope debe ser `QUERY_TIMEOUT_CEILING_SECONDS` (D2 (a), D4 (a)). (capa: unit)

R3. El sistema debe seguir pasando a `pyodbc.connect(timeout=…)` el mismo valor que hoy: `timeout_seconds` de la petición o, sin
él, `DEFAULT_QUERY_TIMEOUT_SECONDS`. (capa: unit)

R4. El sistema debe leer `QUERY_TIMEOUT_CEILING_SECONDS` de la configuración, con **230** por defecto y valores válidos de 1 a 230 (humano, 2026-12-16: techo 230);
SI el valor configurado queda fuera de ese rango, ENTONCES cargar `Settings` debe fallar con un error de validación. (capa: unit)

R5. MIENTRAS `timeout_seconds` no supere `MAX_QUERY_TIMEOUT_SECONDS`, el sistema debe aceptarlo como hoy aunque supere el techo
(p. ej. 230 con `MAX_QUERY_TIMEOUT_SECONDS` = 230, lo que manda el datamart): no hay 400 nuevo, solo se recorta el tope aplicado.
SI supera `MAX_QUERY_TIMEOUT_SECONDS`, ENTONCES el 400 de validación es el de hoy, sin cambios. (capa: unit)

R6. El sistema debe mantener `DEFAULT_QUERY_TIMEOUT_SECONDS` (30 s por defecto) como tope de una petición de `sql/read` que no
mande `timeout_seconds` (D1 (a)). (capa: unit)

## Cuando la consulta agota el tope

R7. SI `cursor.execute` o `cursor.fetchmany` lanzan un `pyodbc.Error` cuyo SQLSTATE (`args[0]`) es `HYT00` o `HYT01`, ENTONCES
`execute_read_query` debe lanzar `QueryTimeoutError` con el tope aplicado y **no devolver ninguna fila** (ni las ya leídas).
(capa: unit)

R8. SI la consulta agota el tope, ENTONCES la conexión debe cerrarse igual que en el camino normal. (capa: unit)

R9. SI `cursor.execute` o `cursor.fetchmany` lanzan un `pyodbc.Error` con cualquier otro SQLSTATE (p. ej. `42S02`, o el 1205 de
víctima de interbloqueo), ENTONCES el error debe propagarse **sin convertir**, como hoy. (capa: unit)

R10. SI el plazo que vence es el de **login** (`pyodbc.connect` lanza `HYT00`), ENTONCES el error no debe convertirse en
`QueryTimeoutError`: sigue el camino de hoy (500 genérico de la ruta). (capa: unit)

R11. `QueryTimeoutError` debe vivir en `domain/models/sql_models.py`, **no** heredar de `ValueError` (para no caer en el 400 de
`except ValueError` de las rutas) y exponer `timeout_seconds` (int). (capa: unit)

## Respuesta de `sql/read`

R12. CUANDO `sql/read` reciba `QueryTimeoutError`, el sistema debe responder **504** (D3 (a)) con
`{"ok": false, "error": <mensaje>, "details": {"type": "QueryTimeoutError", "timeout_seconds": <tope>}}`, sin `columns`, `rows`,
`row_count` ni `truncated`. (capa: unit)

R13. El mensaje de R12 debe decir, en español, que la consulta superó el tope de N s, que el servidor la canceló, que no se
devuelve ninguna fila y que se acote (filtros, `TOP`, agregación en SQL) o se pagine con `OFFSET/FETCH`; no debe repetir el SQL
ni los parámetros. (capa: unit)

R14. CUANDO `sql/read` responda 504 por R12, el sistema debe trazar un `warning` con la base y el tope aplicado, **sin** el SQL
ni los parámetros. (capa: unit)

R15. La respuesta de éxito de `sql/read` debe ser idéntica a la de hoy (mismas claves, mismos valores, `truncated` igual): el
tope no añade ni quita campos. (capa: unit)

R16. Los endpoints de dominio que leen por `execute_read_query` no cambian de contrato: un `QueryTimeoutError` en sus lecturas
debe acabar igual que hoy cualquier otro error de lectura que no sea `ValueError` (sin 504 propio, D4). Se prueba en uno
representativo, `UpdatePlanificacionUseCase` (F-026): con el doble lanzando `QueryTimeoutError` y con `RuntimeError`, el
resultado es del mismo tipo. (capa: unit)

## Fuera de alcance (ver `design.md` §9)

- `sql/write` (`execute_write_command`) tampoco tiene plazo de consulta: lo resuelve **F-027**, que toca ese método (D5).
- `run_in_write_transaction` y los casos de uso de dominio fijan `cursor.connection.timeout` **después** de crear el cursor: por
  lo medido en pyodbc, ese plazo no aplica. Tampoco lo tienen `documents/read` ni los lectores auxiliares (`read_full_row`,
  `read_rows_by`, `peek_next_ide`, `locate_contract`). Se propone una feature aparte (D5).
- El plazo de login no cambia (R3).
