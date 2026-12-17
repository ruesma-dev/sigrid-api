<!-- progress/verificacion_F-013.md -->
# F-013 · Verificación tras el despliegue (2026-12-17)

Desplegada por el humano (`func azure functionapp publish func-sigridapi-dev-huyke`, `dev` `a2ffe84`).
`MAX_QUERY_TIMEOUT_SECONDS` = 230 en Azure (leído con `appsettings list`); `QUERY_TIMEOUT_CEILING_SECONDS` ausente (defecto 230).
Todo solo lectura, lanzado por el humano desde su consola.

## T12 · el tope corta la consulta (HECHA)

- Con `TOP (20000000)` la consulta acababa en ~1,3 s con `timeout_seconds` 1 (HTTP 200): demasiado ligera para probar nada.
- Con el OK del humano se subió a `TOP (200000000)`, solo con `timeout_seconds` 1 (sin la medición previa a 60 s, para no
  cargar producción 10-15 s sin necesidad).
- Resultado: **HTTP 504**, cuerpo `{"ok": false, "error": "La consulta supero el tope de 1 s y el servidor la cancelo; …
  OFFSET/FETCH.", "details": {"type": "QueryTimeoutError", "timeout_seconds": 1}}`, sin filas.
- Duración en el servidor (Application Insights, `requests`): **1130 ms** (10:56:37 UTC). El cronómetro del cliente marcó
  15,3 s porque arrancó antes de pegar el bloque por partes; no mide la petición.
- Traza (R14): `warning` «QueryTimeoutError en sql/read: base=ruesma tope=1 s», sin SQL ni parámetros.
- R-b (si el `HYT00` sale en `execute` o en `fetchmany`): no se ve en la traza; sin determinar. Ambos caminos están cubiertos
  por tests (`test_f013_r7_r8_*`).

## T13 · sin `timeout_seconds`, la respuesta no cambia (MITAD HECHA)

- Consulta de ejemplo de `sigrid_api.md` §8.1 (`SELECT TOP 5 ide, cod, res FROM dbo.con WHERE tip = ?`, `[44]`): HTTP 200,
  5 filas con las mismas claves (`ok`, `database`, `columns`, `rows`, `row_count`, `truncated`). R15 bien.
- Falta: la siguiente ejecución nocturna del datamart en verde.
