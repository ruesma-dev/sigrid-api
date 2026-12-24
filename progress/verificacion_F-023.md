# F-023 · Verificación contra la instancia desplegada

## Despliegue (2026-12-24)

- `func azure functionapp publish func-sigridapi-dev-huyke --python` desde `dev` `3af24b2`, lanzado por el líder con
  permiso expreso del humano. La lista de funciones trae `sigrid_presupuesto` (`/api/sigrid/presupuesto`).
- App Settings: ningún `SIGRID_PRESUPUESTO_*` tras publicar (llave cerrada por defecto); `SIGRID_DOMAIN_WRITE_ENABLED`
  `true` (ya estaba).
- Claves de la función: `default` y `mcp-sigrid` (puesta por el líder con el mismo valor que en `sigrid_planificacion`,
  comprobado comparando sin imprimirla). Aviso a Fermín: pendiente.

## Previa (T22, parcial): cuerpo A reducido, en OBRA PRUEBA 5 (180501, `obr.ide` 1263034)

Cuerpo: `ambito` 7, `usu` `prueba`, `referencia_externa` `PRUEBA-F023-1`; capítulo `99` «PRUEBA F-023 API» bajo `CD`
(`ide` 252105) y partida `99.01` «PARTIDA DE PRUEBA F-023», `ud`, medición 10, precio 12,5. Sin descomposición ni
desglose. Cabeceras de fase 0 de 3, 5 y 7: `act` 1, `est` 0.

- Dos previas: HTTP 200, `previsto`, `committed` false, respuestas idénticas. `filas_a_escribir` 5 (2 nodos, 1 fila,
  2 filas vacías en 3 y 5), `heredado` 0/0/0, aviso `proporcionales_por_recalcular`.
- Lectura después: 0 nodos `99`/`99.01`, 233 nodos en la obra, último `log` de la obra sin cambio (8696358).

No se han hecho los cuerpos B-F, el 7, el 8 ni la previa grande del §2 de `verificacion_manual.md`.

## Grabación (T23, parcial), autorizada expresamente por el humano («Ok», 2026-12-24) sin T0

- Llave `SIGRID_PRESUPUESTO_WRITE_ENABLED=true` solo para esta grabación; vuelta a `false` justo después (releída).
- `commit:true` con el mismo cuerpo: HTTP 200 en 4,2 s, `actualizado`, `duracion_transaccion_ms` 238. Capítulo
  `ide` 435610, partida `ide` 435611.
- Reintento: `sin_cambios`, nada a escribir, ningún `log` nuevo.
- Relectura por la API (`consultar_sigrid`, 23:48 hora peninsular):
  - capítulo 435610: `padide` 252105, `tip` 0, `pos` 1757 (= 1629, el mayor de sus hermanos, + 128), `tipcos`,
    `ctride` y `caaide` 0, sin fila en `obrparpre`;
  - partida 435611: `padide` 435610, `tip` 1, `unimed` `ud`, `pos` 128; filas de fase 0 en 7 (`can` 10, `pre` 12,5)
    y vacías en 3 y 5 (`can` 0, `pre` 0), `haydes` y `haymed` 0; ninguna en 8, 9 ni 11;
  - `log` 8719918: `ope` 6, `usu` `prueba`, «Acción : Presupuesto (API), ámbito 7, creados 2, editados 0, filas 1,
    compras 0, ref PRUEBA-F023-1». Es el único registro nuevo de la obra.

Lo creado queda en la obra de pruebas (la API no borra). Pendiente: que el humano lo vea en el escritorio y recalcule
las proporcionales si quiere; T0; el resto de T22 y T23 (B, C, D, master, tamaño para D24).
