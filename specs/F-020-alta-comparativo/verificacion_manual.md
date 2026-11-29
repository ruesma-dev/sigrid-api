# F-020 · Verificación manual (T18 y T19, las hace el humano)

Comandos exactos para verificar `POST /api/sigrid/comparativo` contra la instancia
desplegada. **Sigrid es producción:** todo lo de T18 es **previa** (`commit` ausente o
`false`) y lecturas; la única grabación (T19) necesita la autorización expresa del humano
para esa acción concreta. Sin secretos: la URL y la clave salen del entorno de quien lanza
los comandos (`SIGRID_API_BASE_URL`, `SIGRID_API_FUNCTION_KEY` para `sql/read` y la clave
de función de `sigrid/comparativo`, `SIGRID_API_KEY_COMPARATIVO`). El resultado se anota
en `progress/verificacion_F-020.md`.

Los valores entre `<>` se rellenan con la lectura del paso 1; nada de este fichero es un
dato real.

## 0. Despliegue con la llave cerrada (T18)

1. App Settings: `SIGRID_COMPARATIVO_WRITE_ENABLED=false`,
   `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA=["CMP-"]` (o el que se acuerde con Compras) y los
   tres topes sin tocar (400 / 20 / 1200). Releerlas después del despliegue:

   ```bash
   az functionapp config appsettings list -g <grupo> -n <function-app> \
     --query "[?starts_with(name,'SIGRID_COMPARATIVO')].{n:name,v:value}" -o table
   ```

2. Recuento antes de las previas (debe salir igual después):

   ```bash
   curl -s -X POST "$SIGRID_API_BASE_URL/api/sql/read?code=$SIGRID_API_FUNCTION_KEY" \
     -H "Content-Type: application/json" -d '{"database":"ruesma","sql":
     "SELECT tip, COUNT(*) FROM dbo.con WHERE tip IN (?, ?) GROUP BY tip","parameters":[46,12]}'
   ```

## 1. Datos para las previas (solo lectura)

Para cada una de las dos obras elegidas (una `<OBR>` con DNC):

```sql
-- DNC de la obra y sus necesidades comprables (proide y paride <> 0, sin nodos padre)
SELECT TOP (20) p.ide, p.can, p.pre, p.res, p.proide, p.paride, p.nivpad, p.adjctride
FROM dbo.dncpro p JOIN dbo.dnc d ON d.ide = p.dncide JOIN dbo.con c ON c.ide = d.obride
WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND p.proide <> ? AND p.paride <> ? AND p.nivpad = ?
ORDER BY p.pos;                                   -- parámetros: [42, 1, "<cod_obra>", 0, 0, 0]
-- Ofertantes: los ficticios OBJETIVO y OFICINA TÉCNICA (ref, tip 40), un prv y un ref invitado
SELECT c.ide, c.tip, c.cod, c.res FROM dbo.con c
WHERE c.tip IN (?, ?) AND c.emp = ? AND c.fecbaj = ? AND c.res LIKE ?;   -- [5, 40, 1, 0, "%OBJETIVO%"]
-- Serie, empleado, actividad e IVA
SELECT ide, cod, emp, estini FROM dbo.sercon WHERE tip = ?;               -- [46]
SELECT ide, cod FROM dbo.con WHERE tip = ? AND emp = ? AND fecbaj = ? AND cod = ?;  -- [43, 1, 0, "<empleado>"]
SELECT c.ide, c.cod, i.iva FROM dbo.con c JOIN dbo.iva i ON i.ide = c.ide WHERE c.tip = ? AND c.emp = ?; -- [23, 1]
```

**Entes (R20, CR1.4):** el ente de cada oferta es un `con` 5 o 40 **de la empresa** del
comparativo (M116: ninguna oferta de 2026 usa uno con `emp` 0). Un `ref` de otra `emp` da
`ente_no_encontrado`.

## 2. Previas (T18)

Cuerpo base (`previa.json`), con importes que cuadran (R24). Dos líneas, una oferta de
OBJETIVO sin IVA en una línea, una de OFICINA TÉCNICA con `dto`, y un `prv` con los precios
**en otro orden** que las líneas:

```json
{
  "database": "ruesma", "usu": "<usu>", "referencia_externa": "CMP-PRUEBA-0001",
  "empresa": 1, "cod_obra": "<cod_obra>", "serie": <sercon_ide_OBR>, "estado": 1,
  "fecha": <AAAAMMDD de hoy>, "resumen": "PRUEBA API comparativo", "actividad": "<auxpronat.cod>",
  "empleado": "<empleado>",
  "lineas": [{"necesidad": <dncpro_1>, "cantidad": 10.0, "precio_referencia": 5.0},
             {"necesidad": <dncpro_2>, "cantidad": 4.0, "precio_referencia": 25.0}],
  "ofertas": [
    {"ente": <ref_objetivo>, "forma_pago": "P120", "estado": 1, "fecha": <hoy>, "resumen": "OBJETIVO",
     "totales": {"importe_bruto": 150.0, "base": 150.0, "cuota_iva": 10.5, "total": 160.5},
     "precios": [{"necesidad": <dncpro_1>, "precio": 5.0, "importe": 50.0, "iva": "I21", "cuota_iva": 10.5},
                 {"necesidad": <dncpro_2>, "precio": 25.0, "importe": 100.0, "cuota_iva": 0.0}]},
    {"ente": <ref_oficina_tecnica>, "forma_pago": "P120", "estado": 3, "fecha": <hoy>, "resumen": "OFICINA TECNICA",
     "totales": {"importe_bruto": 150.0, "base": 135.0, "cuota_iva": 28.35, "total": 163.35},
     "precios": [{"necesidad": <dncpro_1>, "precio": 5.0, "dto": 10.0, "precio_neto": 4.5, "importe": 45.0,
                  "iva": "I21", "cuota_iva": 9.45},
                 {"necesidad": <dncpro_2>, "precio": 25.0, "dto": 10.0, "precio_neto": 22.5, "importe": 90.0,
                  "iva": "I21", "cuota_iva": 18.9}]},
    {"ente": <prv>, "forma_pago": "<auxpag.cod del prv>", "estado": 1, "fecha": <hoy>, "resumen": "Proveedor",
     "totales": {"importe_bruto": 148.0, "base": 148.0, "cuota_iva": 31.08, "total": 179.08},
     "precios": [{"necesidad": <dncpro_2>, "precio": 24.5, "importe": 98.0, "iva": "I21RCC", "cuota_iva": 20.58},
                 {"necesidad": <dncpro_1>, "precio": 5.0, "importe": 50.0, "iva": "I21", "cuota_iva": 10.5}]}
  ]
}
```

```bash
curl -s -X POST "$SIGRID_API_BASE_URL/api/sigrid/comparativo?code=$SIGRID_API_KEY_COMPARATIVO" \
  -H "Content-Type: application/json" -d @previa.json
```

Esperado: 200, `estado` `previsto`, `committed` false, `cod` `<dnc.cod>_NNNN`, tres `OC<aa>/`,
`filas` con `rac` 1 y `log` 5 (4 `ope 1` + 1 `ope 5`), aviso `cod_provisional`. Repetir con:

- la segunda obra, con un `ref` invitado de la empresa y otra serie si aplica;
- `"total": 160.51` en la primera oferta → `ofertas_no_validas`, `totales_no_cuadran`,
  `campo` `totales.total`, `esperado` 160.5, `diferencia` 0.01;
- `"empresa": 31` → `empresa_en_ute`;
- `"commit": true` con la llave cerrada → `escritura_comparativos_deshabilitada`.

Después, el recuento del paso 0.2 debe ser **idéntico**.

## 3. Grabación autorizada (T19, solo con el OK expreso del humano)

1. Fuera de horas de oficina. Abrir la llave (`SIGRID_COMPARATIVO_WRITE_ENABLED=true`) y
   lanzar **una** vez el cuerpo de la previa con `"commit": true` en la obra de prueba.
2. Releer (sustituir `<con_ide>` por el de la respuesta y `<ides_oc>` por las ofertas):

   ```sql
   SELECT ide, tip, cod, est, fec, res FROM dbo.con WHERE ide BETWEEN ? AND ?;   -- [<con_ide>, <con_ide>+3]
   SELECT ide, dncide, obride, empide, natide, cocide FROM dbo.com WHERE ide = ?; -- M80
   SELECT ide, dncproide, dncide, pos, numlin, can, pre FROM dbo.comlin WHERE comide = ?;   -- M81
   SELECT ide, docide, prvide, refide, pos FROM dbo.comprv WHERE comide = ?;      -- M82
   SELECT ide, entide, entcod, entres, pagide, efeide, empide, synckey, impbru, totbas, totiva, totdoc
     FROM dbo.dco WHERE comide = ?;                                               -- M83
   SELECT docide, comlinide, can, tar, pre, dto, tot, ivaide, ivacuo, natide, cueide
     FROM dbo.dcopro WHERE comide = ? ORDER BY docide, pos;                       -- M84
   SELECT conide, conproide, res, est1, est2, usu FROM dbo.rac WHERE conide IN (?, ?, ?);  -- M96
   SELECT ope, tip, cod, tex, usu FROM dbo.log WHERE tab = ? AND cod IN (?, ?, ?, ?);      -- M79, M96
   ```

3. Duración (R8c, CR1.6). La traza de Application Insights de la petición trae cuatro cifras:
   - `duracion_transaccion_ms`: toda la llamada a `run_in_write_transaction` (conexión,
     applocks, trabajo, COMMIT y, si los hay, reintentos);
   - `duracion_trabajo_ms`: el último intento del trabajo, de tras los applocks a antes del
     COMMIT;
   - `sentencias`: todas las del trabajo (EC1, los MAX de EC2-EC8, `max_ide`, los INSERT y las
     relecturas de EC10-EC12);
   - `sentencias_insert`: solo los INSERT.

   Con el tamaño **solo crecen los INSERT** (más bloques de `dcopro` y `comlin`). Las lecturas
   del trabajo son un número fijo de sentencias, y conexión, applocks y COMMIT no dependen del
   tamaño. Extrapolación:

   ```
   fijo       = duracion_transaccion_ms - duracion_trabajo_ms
   por_insert = duracion_trabajo_ms / sentencias_insert     -- cota alta: carga las lecturas a los INSERT
   al_tope    = fijo + por_insert × INSERT_al_tope            -- design §5: dcopro 42, comlin 3, el resto 1-2 (~53)
   ```

   **Si `al_tope` pasa de 5 s, se bajan los topes de R8 antes de dejar la llave abierta**
   (design §7). Si el trabajo se reintentó (colisión de clave), se repite la prueba: la cifra
   de la transacción incluye los intentos fallidos.
4. Escritorio: abrir el comparativo (cuadro comparativo, totales de cada oferta), la oferta
   en REB (V8: ¿se puede deshacer «Oferta recibida»?), y probar «Validar comparativo» sin
   terminarlo.
5. Reintento: el mismo cuerpo otra vez → `idempotente`, sin filas nuevas; con otro
   `resumen` → `referencia_en_conflicto` con `diferencias` `["resumen"]`.
6. Anular el comparativo de prueba en el escritorio (nunca `DELETE`) y cerrar la llave.
