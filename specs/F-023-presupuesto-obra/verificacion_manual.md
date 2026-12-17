# F-023 · Verificación manual (T22 y T23, las hace el humano)

Comandos para verificar `POST /api/sigrid/presupuesto` contra la instancia desplegada.
**Sigrid es producción:** todo lo de T22 es **previa** (`commit` ausente o `false`) y
lecturas; cada grabación de T23 necesita la autorización expresa del humano **para esa
acción concreta**, y solo en OBRA PRUEBA 5 (180501). **Nunca la 0726.** Sin secretos: la
URL y las claves salen del entorno de quien lanza los comandos (`SIGRID_API_BASE_URL`,
`SIGRID_API_FUNCTION_KEY` para `sql/read` y la clave de función de `sigrid/presupuesto`,
`SIGRID_API_KEY_PRESUPUESTO`). El resultado se anota en `progress/verificacion_F-023.md`.
Los valores entre `<>` salen de las lecturas; nada de este fichero es un dato real salvo
OBRA PRUEBA 5.

Las copias se guardan **fuera del repositorio** (por ejemplo en `$TEMP/f023/`): llevan
datos de obra. Los comandos son de Git Bash; para leer y comparar JSON se usa el Python
del `.venv`, lanzado desde la raíz del repositorio.

## 0. Despliegue con la llave cerrada (T22)

App Settings: `SIGRID_PRESUPUESTO_WRITE_ENABLED=false`, `SIGRID_PRESUPUESTO_MAX_NODOS=10000`,
`SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT=2000` y `SIGRID_PRESUPUESTO_SEGUNDOS=120` (o ausentes:
son los defectos). Releerlas:

```bash
az functionapp config appsettings list -g <grupo> -n <function-app> \
  --query "[?starts_with(name,'SIGRID_PRESUPUESTO')].{n:name,v:value}" -o table
```

## 1. Lecturas: árbol, filas y compras (antes y después de cada bloque)

```bash
leer() {  # $1 = SQL, $2 = parámetros JSON, $3 = fichero de salida fuera del repositorio
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sql/read?code=$SIGRID_API_FUNCTION_KEY" \
    -H "Content-Type: application/json" \
    -d "{\"database\":\"ruesma\",\"sql\":\"$1\",\"parameters\":$2,\"max_rows\":500000}" > "$3"
}
mkdir -p "$TEMP/f023"
# obr.ide, decimales y DNC de la obra (empresa 1)
leer "SELECT c.ide, o.decc, o.decp, o.dncide FROM dbo.con c JOIN dbo.obr o ON o.ide = c.ide WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND c.fecbaj = ?" \
  '[42, 1, "180501", 0]' "$TEMP/f023/obra.json"
# Cabeceras de fase 0 (T0-c: iguales antes y después de cada previa)
leer "SELECT amb, fas, act, est FROM dbo.obrfasamb WHERE obride = ? ORDER BY amb, fas" '[<obride>]' "$TEMP/f023/cabeceras_<paso>.json"
# Árbol (T0-a)
leer "SELECT ide, padide, pos, tip, cod, res, unimed, CAST(tex AS varchar(max)), tipcos, ctride, caaide, haydes, formul FROM dbo.obrparpar WHERE obride = ? ORDER BY ide" \
  '[<obride>]' "$TEMP/f023/arbol_<paso>.json"
# Filas de todos los ámbitos y fases (T0-b), con des y med como texto
leer "SELECT ide, paride, amb, fas, can, pre, haymed, CAST(med AS varbinary(max)), haydes, CAST(des AS varchar(max)), CAST(planif AS varchar(max)) FROM dbo.obrparpre WHERE obride = ? ORDER BY ide" \
  '[<obride>]' "$TEMP/f023/filas_<paso>.json"
# Líneas de compras (T0-d)
leer "SELECT ide, paride, canren, factip, faccan, pre, can, adjctride FROM dbo.dncpro WHERE dncide = ? ORDER BY ide" \
  '[<dncide>]' "$TEMP/f023/compras_<paso>.json"
# El log de la API (T0-e)
leer "SELECT TOP (20) ide, ope, fec, hor, usu, tab, tip, cod, CAST(tex AS varchar(max)) FROM dbo.log WHERE tab = ? AND tip = ? AND cod = ? ORDER BY ide DESC" \
  '["con", 42, "180501"]' "$TEMP/f023/log_<paso>.json"
```

Comparar antes y después (falla si la lectura llegó truncada):

```bash
filas() {
  .venv/Scripts/python -c "import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8')); \
assert d.get('truncated') is False, 'lectura truncada'; \
[print(json.dumps(f, ensure_ascii=False)) for f in sorted(d['rows'], key=str)]" "$1"
}
for t in cabeceras arbol filas compras log; do
  diff <(filas "$TEMP/f023/${t}_antes.json") <(filas "$TEMP/f023/${t}_despues.json") > /dev/null && echo "$t IGUALES" || echo "$t CAMBIA"
done
```

## 2. Previas (T22), todas en OBRA PRUEBA 5 y cada una **dos veces**

```bash
presupuesto() {  # $1 = fichero JSON con el cuerpo; imprime la respuesta
  curl -s -X POST "$SIGRID_API_BASE_URL/api/sigrid/presupuesto?code=$SIGRID_API_KEY_PRESUPUESTO" \
    -H "Content-Type: application/json" --data-binary "@$1"
}
```

Cuerpos (fuera del repositorio, en `$TEMP/f023/`), con `"database": "ruesma"`, `"usu": "prueba"`,
`"empresa": 1`, `"cod_obra": "180501"`, `"fase": 0` y `"referencia_externa": "PRUEBA-F023-<n>"`:

1. **A** (`ambito` 7): capítulo de prueba bajo una raíz `CD` con dos partidas, una con
   `descomposicion` de tres líneas (material, mano de obra con `factor`, un `%`). Esperado:
   `previsto`, nodos `creado` con `ide` null, `filas_vacias` [3, 5] si sus cabeceras están
   abiertas, `precio_calculado` y `lineas`.
2. **B** (`ambito` 3): una partida existente por `ide` con otra `medicion` y otro `resumen`.
   Esperado: `nodo_comun_modificado` y, si tiene compras, `planificacion_compras_recalculada`.
3. **C** (`ambito` 7): `cambios_descomposicion` de una partida con `des`: una línea nueva y
   otra existente con su `linea` + `huella` (de la respuesta de una previa anterior).
4. **D** (`ambito` 3): una partida con `haymed` 1 y otra medición, primero sin
   `desglose_existente` (`medicion_desglosada`) y luego con `"borrar"`.
5. **E**: una partida bajo un `padre_codigo` repetido (`padre_ambiguo` con `candidatos`).
6. **F**: una partida con `formul` y `precio` (`partida_con_formula`).
7. `ambito` 3 con `descomposicion`: `descomposicion_de_coste_no_disponible`.
8. `ambito` 8 y, aparte, `fase` 1: 400 «Solicitud invalida.» sin `codigo`.
9. Una previa grande (≥ 2.000 nodos bajo un capítulo de prueba): anotar
   `resumen.filas_a_escribir` y el tiempo de respuesta.

Tras cada bloque, las lecturas del §1 dan **IGUALES** (ninguna previa escribe) y la segunda
previa de cada cuerpo da lo mismo que la primera.

## 3. Grabaciones (T23): una a una, cada una con su autorización expresa

Antes de cada una: las lecturas del §1 como `antes` (la copia previa de lo afectado).
Abrir la llave solo para esa grabación y cerrarla después.

1. `commit: true` con A, B, C y D, una cada vez. Tras cada una: `estado` `actualizado`,
   `resumen.duracion_transaccion_ms`, y las lecturas como `despues`: cambia **solo** lo
   esperado (T0-a a T0-e), con un `log` `ope` 6 «Acción : Presupuesto (API), …».
2. **Reintento**: el mismo cuerpo otra vez da `sin_cambios` y ningún `log` nuevo.
3. **Escritorio**: el humano abre la obra y comprueba árbol, filas, desglose borrado,
   descomposición, precio y el DPC (las cantidades de `dncpro`).
4. **Datamart** (la 180501 está congelada, Fh16): replicar sobre las lecturas del §1 lo que
   lee el datamart: cuadre `PLANIF_JO`, troceado de la `des` escrita por `\n~D|` y la
   categoría CD/CI/CP del nodo nuevo por el código de su raíz.
5. **Master**: el humano guarda una versión del master y se comprueba que las partidas
   nuevas aparecen en ella.
6. **Tamaño**: con un cuerpo realista (≥ 500 partidas bajo un capítulo de prueba), medir
   `duracion_transaccion_ms` y proponer el valor de `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT`.

**Cómo deshacer.** Lo cambiado (B, D) se deshace reenviando por la API los valores
anteriores de la copia (`medicion`, `resumen`; el desglose borrado no vuelve: se rehace en
el escritorio si hace falta). Lo creado (A, C) no se borra por la API, que nunca borra: queda
en la obra de pruebas o lo borra el humano desde el escritorio.
