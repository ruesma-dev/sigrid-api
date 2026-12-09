# F-026 · Verificación manual (T19 y T20, las hace el humano)

Comandos para verificar `POST /api/sigrid/planificacion` contra la instancia desplegada.
**Sigrid es producción:** todo lo de T19 es **previa** (`commit` ausente o `false`) y
lecturas; la única grabación (T20) necesita la autorización expresa del humano para esa
acción concreta. Sin secretos: la URL y las claves salen del entorno de quien lanza los
comandos (`SIGRID_API_BASE_URL`, `SIGRID_API_FUNCTION_KEY` para `sql/read`, y la clave de
función de `sigrid/planificacion`, `SIGRID_API_KEY_PLANIFICACION`; y para restaurar en T20, la de
`sql/write`, `SIGRID_API_KEY_SQL_WRITE`). El resultado se anota
en `progress/verificacion_F-026.md`. Los valores entre `<>` salen de las lecturas; nada de
este fichero es un dato real salvo OBRA PRUEBA 5 (180501), la obra de prueba acordada.

Las copias de cabecera y cadenas se guardan **fuera del repositorio** (por ejemplo en
`$TEMP/f026/`): llevan datos de obra. Los comandos son de Git Bash; para leer y comparar JSON
se usa el Python del `.venv` (no hace falta `jq`), lanzado desde la raíz del repositorio.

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

Comparar antes y después (la función falla si la lectura llegó truncada):

```bash
filas() {  # $1 = fichero de una lectura; imprime sus filas, una por línea, ordenadas
  .venv/Scripts/python -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8')); \
assert d.get('truncated') is False, 'lectura truncada'; \
[print(json.dumps(f, ensure_ascii=False)) for f in sorted(d['rows'], key=str)]" "$1"
}
diff <(filas "$TEMP/f026/cadenas_3_antes.json") <(filas "$TEMP/f026/cadenas_3_despues.json") && echo IGUALES
```

## 2. Previas (T19), en una obra planificada real (p. ej. la 0726)

```bash
planificar() {  # $1 = fichero JSON con el cuerpo
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sigrid/planificacion?code=$SIGRID_API_KEY_PLANIFICACION" \
    -H "Content-Type: application/json" -d @"$1" | .venv/Scripts/python -m json.tool --no-ensure-ascii
}
```

**Cada previa se envía dos veces** y las dos respuestas deben ser iguales (la previa no
escribe): `planificar c.json > r1.txt; planificar c.json > r2.txt; diff r1.txt r2.txt && echo IGUALES`.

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
| 14 | el ejemplo E: `"cabecera": {"inicio": {"modo": "mover", "mes": <inicio + 1>}}` y una partida con todo en `<inicio>` | 400 `mes_antes_del_inicio` (D13 (b)), igual las dos veces |
| 15 | un capítulo con una de sus partidas editada (ejemplo G) | S solo de las no editadas; la editada con `editada: true` y su texto entero |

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
4. El mismo cuerpo con `"commit": true` → `estado: "actualizado"`, `committed: true`. Es la
   primera relectura letra a letra de un texto con tildes (`Acción`, `Planificación`, `ámbito`
   del `log`) en un endpoint de dominio: si el driver las devolviera de otra forma, **toda**
   grabación revertiría con `filas_afectadas_inesperadas` (fallo seguro: nunca graba mal). Si
   pasa, anotarlo y no reintentar: es un hallazgo para el implementer.
5. Relectura (paso 1, `_despues`): `plafec`/`planif` y las cadenas de las partidas enviadas
   como en la respuesta; **todas las demás cadenas iguales** que en la copia (`diff`).
6. En el escritorio: la rejilla «por mes» y «a origen» de esas partidas enseña el reparto
   mandado. **Con el escritorio cerrado en esa obra durante los pasos 3-5**: una edición guardada
   allí después de un `ampliar` de la API (que pone `0` delante de todas las cadenas) se guarda
   con la alineación vieja; lo cubre «gana el último» (D8), pero en la prueba falsearía el `diff`.
7. Repetir el paso 4 → `sin_cambios`, sin nueva fila de `log`.
8. El `log`:

   ```bash
   leer "SELECT ide, emp, ori, ope, fec, hor, usu, tab, tip, cod, res, CAST(tex AS varchar(max)), est, CAST(err AS varchar(max)) FROM dbo.log WHERE fec >= ? AND tab = ? AND tip = ? AND cod = ?" \
     '[<AAAAMMDD de hoy>, "con", 42, "180501"]' "$TEMP/f026/log.json"
   ```

   Una fila `ope` 6 con «Acción : Planificación temporal (API), ámbito 3, partidas <n>, alargada»,
   `res` el de la obra y `err` NULL. **Esta fila se queda**: nunca `DELETE` contra Sigrid.
9. Duración: la traza de Application Insights de la petición (`duracion_transaccion_ms`,
   `sentencias`).
10. Tras la reconstrucción del fin de semana (el datamart congela 180501 entre semana):
    `stg.plan_mensual_fase0` de la obra con los mismos % e importes por mes.
11. **Restaurar** lo copiado: es escritura en producción, también con autorización expresa,
    y se hace como toda escritura a mano: **leer, ensayar y grabar**, por `sql/write` (exige
    `UPDATE` entre las operaciones de `ALLOWED_WRITE_PREFIXES` y `ruesma` en
    `ALLOWED_WRITE_DATABASES`; si no, desde el escritorio, rejilla y periodos). La API no
    sirve: nunca acorta `planif`. `planif` y la cabecera no tienen derivados (M111).
    1. **Leer lo que se va a escribir**: relectura (paso 1, `_restaurar`) y comprobar que es
       igual que la `_despues` del paso 5 (`diff`); si alguien tocó la obra entre medias, parar.
    2. **Preparar el lote** con las filas que cambiaron (bloque de abajo), cada `UPDATE`
       condicionado al valor que hay ahora: así el número de filas es exacto y nada ajeno se pisa.

Los bloques de 11.2 y 11.3 van fuera de la lista y sin sangría, para que el heredoc y la función
funcionen igual copiados del Markdown en bruto que del renderizado.

```bash
.venv/Scripts/python - "$TEMP/f026" <<'PY'
import json, sys
d = sys.argv[1]
leer = lambda n: json.load(open(f"{d}/{n}.json", encoding="utf-8"))["rows"]
cab_a = next(f for f in leer("cabecera_antes") if f[1] == 3)
cab_d = next(f for f in leer("cabecera_restaurar") if f[1] == 3)
antes = {f[0]: f[4] for f in leer("cadenas_3_antes")}
ahora = {f[0]: f[4] for f in leer("cadenas_3_restaurar")}
sts = [{"sql": "UPDATE dbo.obrfasamb SET plafec = ?, planif = ? WHERE ide = ? AND plafec = ? AND planif = ?",
        "parameters": [cab_a[4], cab_a[5], cab_a[0], cab_d[4], cab_d[5]]}] if cab_a != cab_d else []
sts += [{"sql": "UPDATE dbo.obrparpre SET planif = ? WHERE ide = ? AND CAST(planif AS varchar(max)) = ?",
         "parameters": [antes[i], i, ahora[i]]} for i in sorted(ahora) if ahora[i] != antes.get(i)]
json.dump({"database": "ruesma", "statements": sts}, open(f"{d}/restaurar.json", "w", encoding="utf-8"))
print("filas esperadas:", len(sts))
PY
```

La condición `CAST(planif AS varchar(max)) = ?` casa porque cada fila que cambió tiene ahora
texto (la API nunca escribe `NULL`); la de `_antes` puede ser `NULL` y se repone tal cual. Si
`filas esperadas` es 1, el ensayo con tope 1 **grabaría**: en T20 siempre son ≥ 3 (cabecera y
las partidas editadas); si no, parar y preguntar. `sql/write` admite como mucho **20 sentencias
por lote** (`MAX_STATEMENTS_PER_BATCH`): si la restauración necesitara más, se parte el lote en
varios, cada uno con su ensayo y su grabación.

**11.3 · Ensayo** con `"max_affected_rows": 1` (lo añade la función): la API ejecuta, ve que
supera el tope y hace ROLLBACK. Debe responder 400 «El batch afectaria a N filas», con N =
`filas esperadas`:

```bash
escribir() {  # $1 = tope de filas
  .venv/Scripts/python -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8')); \
d['max_affected_rows'] = int(sys.argv[2]); print(json.dumps(d))" "$TEMP/f026/restaurar.json" "$1" | \
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sql/write?code=$SIGRID_API_KEY_SQL_WRITE" \
    -H "Content-Type: application/json" -d @- | .venv/Scripts/python -m json.tool --no-ensure-ascii
}
escribir 1
```

Releer (paso 1) y comprobar que **nada** cambió.

**11.4 · Grabación** con el tope exacto, `escribir <N>`: `committed: true` y
`total_affected_rows` = N. Releer (paso 1) y comparar con la copia `_antes`: iguales.

**11.5 ·** La fila de `log` del paso 8 **se queda** (nunca `DELETE`); la restauración por
`sql/write` no escribe otra.

12. Volver a poner `SIGRID_PLANIFICACION_WRITE_ENABLED=false` si no se va a usar todavía.
