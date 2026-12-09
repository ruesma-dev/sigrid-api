# F-026 · Verificación manual (T19 y T20, las hace el humano)

Comandos para verificar `POST /api/sigrid/planificacion` contra la instancia desplegada.
**Sigrid es producción:** todo lo de T19 es **previa** (`commit` ausente o `false`) y
lecturas; la única grabación (T20) necesita la autorización expresa del humano para esa
acción concreta. Sin secretos: la URL y las claves salen del entorno de quien lanza los
comandos (`SIGRID_API_BASE_URL`, `SIGRID_API_FUNCTION_KEY` para `sql/read`, y la clave de
función de `sigrid/planificacion`, `SIGRID_API_KEY_PLANIFICACION`). El resultado se anota
en `progress/verificacion_F-026.md`. Los valores entre `<>` salen de las lecturas; nada de
este fichero es un dato real salvo OBRA PRUEBA 5 (180501), la obra de prueba acordada.

Las copias de cabecera y cadenas se guardan **fuera del repositorio** (por ejemplo en
`$TEMP/f026/`): llevan datos de obra.

## 0. Despliegue con la llave cerrada (T19)

App Settings: `SIGRID_PLANIFICACION_WRITE_ENABLED=false` y
`SIGRID_PLANIFICACION_MAX_PARTIDAS=8000` (o ausentes: son los defectos). Releerlas:

```bash
az functionapp config appsettings list -g <grupo> -n <function-app> \
  --query "[?starts_with(name,'SIGRID_PLANIFICACION')].{n:name,v:value}" -o table
```

## 1. Lecturas: cabecera, árbol y cadenas (antes y después de cada bloque)

```bash
leer() {  # $1 = SQL, $2 = parámetros JSON, $3 = fichero de salida fuera del repositorio
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sql/read?code=$SIGRID_API_FUNCTION_KEY" \
    -H "Content-Type: application/json" \
    -d "{\"database\":\"ruesma\",\"sql\":\"$1\",\"parameters\":$2,\"max_rows\":500000}" > "$3"
}
mkdir -p "$TEMP/f026"
# obr.ide de la obra (empresa 1)
leer "SELECT c.ide, o.blofaspla FROM dbo.con c JOIN dbo.obr o ON o.ide = c.ide WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND c.fecbaj = ?" \
  '[42, 1, "<cod_obra>", 0]' "$TEMP/f026/obra.json"
# Cabecera de la fase 0 en los dos ámbitos
leer "SELECT ide, amb, act, est, plafec, planif FROM dbo.obrfasamb WHERE obride = ? AND fas = ? AND amb IN (?, ?)" \
  '[<obride>, 0, 3, 7]' "$TEMP/f026/cabecera_<paso>.json"
# Cadenas del ámbito (partidas y capítulos) con su código
leer "SELECT pp.ide, pp.paride, pa.tip, pa.cod, CAST(pp.planif AS varchar(max)) FROM dbo.obrparpre pp JOIN dbo.obrparpar pa ON pa.ide = pp.paride WHERE pp.obride = ? AND pp.amb = ? AND pp.fas = ?" \
  '[<obride>, <amb>, 0]' "$TEMP/f026/cadenas_<amb>_<paso>.json"
```

Comprobar `truncated: false` en cada respuesta. Comparar antes y después:

```bash
diff <(jq -c '.rows' "$TEMP/f026/cadenas_3_antes.json") <(jq -c '.rows' "$TEMP/f026/cadenas_3_despues.json") && echo IGUALES
```

## 2. Previas (T19), en una obra planificada real (p. ej. la 0726)

```bash
planificar() {  # $1 = fichero JSON con el cuerpo
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sigrid/planificacion?code=$SIGRID_API_KEY_PLANIFICACION" \
    -H "Content-Type: application/json" -d @"$1" | jq .
}
```

Base de todos los cuerpos: `{"database": "ruesma", "usu": "prueba", "empresa": 1, "cod_obra": "<cod_obra>", "ambito": 3, …}`
(sin `commit`). Una petición por fila; anotar `estado`, `cabecera`, contadores y `avisos`:

| # | Qué se añade a la base | Esperado |
|---|---|---|
| 1 | `"unidad": "porcentaje", "partidas": [{"codigo": "<cod partida>", "meses": [{"mes": <AAAAMM>, "valor": 40}, {"mes": <AAAAMM+2>, "valor": 60}]}]` | `previsto`, `planif` de N posiciones |
| 2 | `"ambito": 7, "unidad": "importe"`, una partida con importes que sumen su total | `previsto`; total = `can · pre` redondeado |
| 3 | `"ambito": [3, 7]` | 400 «Solicitud invalida.», sin `codigo` |
| 4 | la 1 con 40 + 50 | aviso `reparto_no_suma_total` (`diferencia` −10) |
| 5 | `"cabecera": {"inicio": {"modo": "mover", "mes": <inicio − 1>}}` y otra con `<inicio + 1>` | `movimiento.meses` ∓1, `filas_desplazadas` 0 |
| 6 | `mover` al inicio actual | `sin_cambios`, `meses` 0 |
| 7 | `"cabecera": {"inicio": {"modo": "ampliar", "mes": <inicio − 2>}}` | `filas_desplazadas` = cadenas no vacías del ámbito (contarlas en la lectura) |
| 8 | `"cabecera": {"fin": <último mes + 3>}` | `periodos` + 3, `alargada` |
| 9 | `"paquetes": [{"codigo_capitulo": "<cap>", "nuevo_inicio": <S + 1>}]` y otra con `<S − 1>` | `paquete_movido`, `meses` ±1 |
| 10 | `"paquetes": [{"partidas": [{"codigo": "<partida con reparto en el primer mes>"}], "nuevo_inicio": <inicio − 1>}]` | `adelantada` 1 y la partida en su nuevo mes |
| 11 | el ejemplo combinado de `design.md` §6 con códigos de la obra | `acciones` en orden, avisos |
| 12 | una partida por un código repetido en la obra | 400 `partidas_no_validas`, `partida_ambigua` con `candidatos` |
| 13 | `"ambito": 7` en una obra sin planificación de VENTA (p. ej. la 0727) | 400 `planificacion_no_creada` |

Después: releer cabecera y cadenas (paso 1) y comprobar que son **iguales** a las de antes.

**Cotejo con la regla del datamart** (R18): para los textos de la 1, la 4 y la 9, desde la
raíz del repositorio:

```bash
.venv/Scripts/python -c "import sys; from tests.f026_oraculo_datamart import explotar_planif as e; \
[print(f.posicion_mes, f.pct_acumulado) for f in e(sys.argv[1])]" "<texto de planif de la respuesta>"
```

Cada mes enviado debe leerse con su acumulado a 6 decimales, salvo los meses de un aviso
`lectura_datamart_distinta`, que se leen con su `datamart`.

## 3. Grabación autorizada (T20): OBRA PRUEBA 5 (180501, `obr.ide` 1263034, COSTE fase 0)

Solo con la autorización expresa del humano para esta acción. Tras T0 empezaba en abril de
2026 (`plafec` 20260401, 9 periodos): **releer antes** por si cambió.

1. Copia previa (paso 1) de cabecera y cadenas del ámbito 3: `cabecera_antes.json`,
   `cadenas_3_antes.json`.
2. App Settings: `SIGRID_PLANIFICACION_WRITE_ENABLED=true` (y `SIGRID_DOMAIN_WRITE_ENABLED`,
   credenciales de escritura y `ruesma` en `ALLOWED_WRITE_DATABASES`, ya presentes).
3. Previa del cuerpo de grabación: dos o tres partidas por código con `porcentaje` y un
   `"cabecera": {"fin": <último mes + 1>}` para que además alargue. Revisar la respuesta.
4. El mismo cuerpo con `"commit": true` → `estado: "actualizado"`, `committed: true`.
5. Relectura (paso 1, `_despues`): `plafec`/`planif` y las cadenas de las partidas enviadas
   como en la respuesta; **todas las demás cadenas iguales** que en la copia (`diff`).
6. En el escritorio: la rejilla «por mes» y «a origen» de esas partidas enseña el reparto
   mandado.
7. Repetir el paso 4 → `sin_cambios`, sin nueva fila de `log`.
8. El `log`:

   ```bash
   leer "SELECT ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, est, CAST(tex AS varchar(max)) FROM dbo.log WHERE fec >= ? AND tab = ? AND tip = ? AND cod = ?" \
     '[<AAAAMMDD de hoy>, "con", 42, "180501"]' "$TEMP/f026/log.json"
   ```

   Una fila `ope` 6 con «Acción : Planificación temporal (API), ámbito 3, partidas <n>, alargada».
9. Duración: la traza de Application Insights de la petición (`duracion_transaccion_ms`,
   `sentencias`).
10. Tras la reconstrucción del fin de semana (el datamart congela 180501 entre semana):
    `stg.plan_mensual_fase0` de la obra con los mismos % e importes por mes.
11. **Restaurar** lo copiado: es escritura en producción, también con autorización expresa.
    Como `planif` y la cabecera no tienen derivados (M111), basta reponer los valores
    copiados con `UPDATE` parametrizados por `sql/write` si `ALLOWED_WRITE_PREFIXES` lo
    admite para `obrfasamb` y `obrparpre` (`UPDATE dbo.obrfasamb SET plafec = ?, planif = ?
    WHERE ide = ?` y `UPDATE dbo.obrparpre SET planif = ? WHERE ide = ?` solo para las filas
    que cambiaron); si no, desde el escritorio (rejilla y periodos). La API no sirve para
    esto: nunca acorta `planif`. Releer (paso 1) y comparar con la copia: iguales.
12. Volver a poner `SIGRID_PLANIFICACION_WRITE_ENABLED=false` si no se va a usar todavía.
