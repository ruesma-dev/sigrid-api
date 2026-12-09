Revisión incremental desde `761aa04` (pasada 2, ciclo 1) · encargo VERIFICACIÓN Y ECOSISTEMA · sigrid-api HEAD `a993bf0`, azure-apps `4a238a5`

# F-026 · Re-revisión del ciclo 1: verificación manual, R26, `current.md` y documento del ecosistema

**Veredicto: CHANGES_REQUESTED**, por un solo motivo de forma (H1, abajo): `progress/current.md` sigue diciendo `in_progress`
en tres sitios cuando la feature está en `in_review` desde `a993bf0`. Es justo el H4 de la verificación del ciclo 0 y no se
cerró. Todo lo demás de este encargo está en verde: los 4 hallazgos del ecosistema y H1-H3 de la verificación. Se arregla
con tres palabras en `current.md` y no toca código, spec ni `azure-apps`; para volver a comprobarlo basta un `grep`.

**Nivel:** `critico` (declarado en `harness/features.json`). Este encargo cubre C2 (`current.md`), C4 (R26 y MANUAL) y
C3 quater; la mutación y RM1-RM7 quedan para la pasada de evidencias (T17).

**Qué se ejecutó y qué no.** Por orden del líder, **ni `bash harness/init.sh` ni la suite completa**, y cero llamadas a la API
o a la BBDD (el `curl` de las pruebas era una función falsa que solo hacía eco). Sí se ejecutó:
- `pytest tests/test_f026_*.py`: 644 passed y 3 skipped (los 9 ficheros de la feature dan **505 passed**, como dice `impl`);
- tres roturas de R26 sobre una copia `git archive HEAD` en el scratchpad (ya borrada);
- los fragmentos de `verificacion_manual.md` con datos falsos;
- el guardia real de `sql/write` con ajustes falsos;
- `PlanificacionRequest` sobre los ejemplos de §8.13;
- PyYAML sobre `sigrid_conocimiento/`;
- `git ls-remote` de `azure-apps`.

`git status` queda limpio en los dos repositorios.

## A) Verificación: H1-H4 de `review_F-026_verificacion.md`

| Hallazgo del ciclo 0 | Comprobación | |
|---|---|---|
| H1 · R26 sin `obra`, `ambito` ni `paquetes[].indice` | `test_f026_r26_peticion_de_ejemplo_del_diseno_combinada` (`tests/test_f026_use_case.py:325-340`) fija el conjunto exacto de claves, `obra`, `ambito`, `cabecera`, `indice`, las claves de cada paquete y partida, y los contadores. `test_f026_r26_indice_de_cada_paquete_con_uno_que_no_mueve` (`:343`) va aparte. Reproducido: **B16** (sin `"obra"`, `update_planificacion_use_case.py:174`) da 1 failed, **B22** (sin `"ambito"`, `:175`) 1 failed y **B26** (`"indice": 0`, `:196`) 2 failed. Antes, 468 passed con las tres | [x] |
| H2 · `jq` | Ya no queda ningún `jq`. Probé con datos falsos los bloques de §1 (`filas`), §2 (`planificar` y la previa dos veces), T20 11.2 (heredoc) y 11.3 (`escribir`), extraídos del `.md` tal como se ven renderizados. Resultado: `filas` ordena, da `IGUALES` con las filas en otro orden, saca el `diff` si cambian y **aborta con `AssertionError: lectura truncada`** si la lectura está truncada. La previa enviada dos veces da `IGUALES`. `--no-ensure-ascii` conserva la `Ñ`. Git Bash convierte bien `$TEMP/f026` a ruta de Windows para el Python del `.venv` | [x] |
| H3 · T20 sin ensayo y prefijos confundidos | Paso 11 en cinco subpasos. **Lectura previa:** `_restaurar` contra `_despues`, y se para si algo cambió. **Lote:** cada `UPDATE` va condicionado al valor actual (la cabecera, igual que `EP3_CABECERA`). **Ensayo:** `escribir 1`, 400 «El batch afectaria a N filas», y se relee. **Grabación:** `escribir <N>` y `total_affected_rows` = N. **`log`:** su fila se queda, nunca `DELETE`. El caso N = 1 (el ensayo grabaría) está previsto: hay que parar. Con mis datos el lote salió de 3 sentencias (cabecera y 2 partidas, una de ellas repuesta a `NULL`). `SqlWriteGuard` lo acepta con `ALLOWED_WRITE_PREFIXES=["UPDATE"]` y `ruesma`, y con `["INSERT"]` lo rechaza («solo se permiten sentencias que comiencen por INSERT»). Así que la doc describe bien que el prefijo es la **operación**, como en `settings.py:45` y `sql_write_guard.py:102`. El 400 sale de `sql_server_repository.py:175-180`, que hace ROLLBACK, a través de `function_app.py:147-152`. Las columnas que usa el script (`f[1]` = `amb`, `[4]`/`[5]` = `plafec`/`planif`, `f[4]` = cadena) coinciden con las `SELECT` de §1, y `obrfasamb.planif` es entero (`sigrid_tablas.md`), así que admite `=` | [x] |
| H4 · `current.md` desfasado | Ahora nombra F-026 en «Lo siguiente» y en «Prompt para retomar», y describe bien el ciclo 1 y el push. **Pero dice `in_progress` en las líneas 10, 179 y 224**, mientras que `features.json` y `BACKLOG.md` dicen `in_review` (`a993bf0` cambió el estado sin tocar `current.md`) | **[ ]** → H1 |

**Más contrastes:**
- `docs/ARCHITECTURE.md:366-378` coincide con la v6.1 y con el código: `mes_antes_del_inicio` con `mover`, S sin las editadas
  (`planificacion_statements.py:578-606`), ampliar solo sin `mover` y la editada que no se desplaza.
- Las filas 14 (E) y 15 (G) de T19 casan con `design.md:142` y `:147`.
- La consulta del `log` (paso 8) trae las 14 columnas de `EP7_LOG`.
- El aviso del paso 4 (tildes en la relectura) y el del paso 6 (escritorio cerrado, D8) son los H3 y H4 de escritura que `impl` dejó como avisos.
- La nota de push de `current.md:28-29` es exacta: `main` de `azure-apps` va 6 por delante de `origin/main` (`b64ac27`, igual al
  remoto según `ls-remote`). Son `0acccac` y `4a238a5` de F-026, más `838c2e1`, `f0bd9a8` y `555ef44` (F-089) y `2543d9b` (F-070).

## B) Ecosistema: H1-H4 de `review_F-026_ecosistema.md` (azure-apps `4a238a5`)

| Hallazgo del ciclo 0 | Comprobación | |
|---|---|---|
| H1 · 3 de 8 avisos | La tabla «Avisos» de §8.13 (`sigrid_api.md:1820-1831`) recoge **8 de 8** códigos de `CODIGOS_AVISO` (`planificacion_models.py:58-67`). Contrasté sus campos con cada `avisos.append`: `planificacion_movida` (`statements:594`), `_adelantada` (`:625`, con las editadas incluidas en `filas_desplazadas`), `paquete_sin_reparto` (`:633`), `paquete_movido` (`:640`), `planificacion_alargada` (`:648`, la N ya ampliada), `reparto_no_suma_total` (`:845`), `lectura_datamart_distinta` (`:860`, con los tres `motivo` y `datamart` null con `mayor_250`) y `redondeo_de_planif` (`:864` + `_peor_redondeo`: `mes`, `diferencia`). Coinciden. Hay una ambigüedad menor en `paquete_movido.partidas`, que es un número (obs. O1) | [x] |
| H2 · límites de formato | El párrafo «Límites de formato» (`:1744-1751`) coincide con `planificacion_models.py`. Comprobé que: AAAAMM 2000-2100 / 1-12 (`:80-85`); meses sin repetir; `unidad` obligatoria con partidas; enteros > 0; `codigo`, `codigo_capitulo` y `cod_obra` de 1 a 24; una sola referencia por partida o paquete; con `porcentaje`, 6 decimales y 10^6; con `importe`, 2 decimales y 10^12; `extra="forbid"` en la raíz; y 400 sin `codigo` | [x] |
| H3 · ejemplos sin `cabecera` | Todos los ejemplos llevan `"cabecera": {…}`. Con `PlanificacionRequest`, A, B, C, E y G **validan**, y la forma antigua, sin `cabecera`, da 400. E y G cuadran con `design.md:142-149` (E en dos peticiones: `plafec` 20260401, N 10; G: S = octubre, d = +2, Y de 10 posiciones y X `0\|1\|0…`, `editada: true`). `mes_antes_del_inicio` aparece en el paso 1 y en la lista de errores, y el código lo tiene en `CODIGOS_PLANIFICACION` | [x] |
| H4 · `S-PRE-PLANIF-ESCRIBIR` | La regla ya no copia el contrato y dice que «vive en un solo sitio: `sigrid_api.md` §8.13». El título deja de exigir «N posiciones exactas». El `motivo` está corregido (el datamart no lee N, M116). «Ninguna de esas acciones escribe `log`» es fiel a M116 y M117 (`explore_F-026.md`: `log` vacío). Con PyYAML (Python 3.12 del sistema): 8 ficheros y 77 reglas, sin códigos repetidos, todos los `ver:` resuelven y la regla conserva los mismos campos | [x] |

**C3 quater:**
- [x] Solo cambian documentos propios: `git show --stat 4a238a5` toca `sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml`, y los dos son de `sigrid-api` según `README.md:16` y `sigrid_conocimiento/README.md:72`. **Ningún `datamart_*.yaml` tocado**.
- [x] Va en un commit aparte y su SHA consta en `impl_F-026.md:156`.
- [x] Ningún push: el remoto sigue en `b64ac27`.
- [x] Lo que cambia coincide con la Frontera y con la v6.1.
- [x] Nada sensible en las 87 líneas añadidas: ni correos, IPv4, GUID, claves, `code=`, URLs, CIF o NIF, ni `€`.

## Hallazgos

**H1 · BAJA · bloquea por C2 (`current.md` coherente).** El estado que da `progress/current.md` no es el real:
- `:10`: «`in_progress` (ciclo 1 de CHANGES_REQUESTED)»;
- `:179`: «Activa: **F-026** (`in_progress`, …)»;
- `:224`: «F-026 activa (`in_progress`, …)».

`harness/features.json:489` y `BACKLOG.md` dicen `in_review` desde `a993bf0`, el commit del líder que pasó a `in_review` sin
tocar `current.md`. Una sesión que retome desde `current.md` buscaría trabajo de implementer, no de revisión. Es el H4 del
ciclo 0, en el mismo sitio.

**Observaciones (no bloquean):**
- **O1 · ecosistema.** En la tabla de avisos, `paquete_movido` pone «`partidas` (las desplazadas)», pero el código emite
  **cuántas** se desplazan, no una lista: `len(p.con_reparto)`, `statements:641`. En la misma sección, `paquetes[].partidas` sí es una
  lista de objetos, y un consumidor puede esperar lo mismo. Conviene escribir «`partidas` (nº de desplazadas)» la próxima vez que
  se toque §8.13 (por ejemplo, al desplegar), no ahora.
- **O2 · verificación.** Los bloques de T20 11.2 y 11.3 están sangrados 7 espacios por ir dentro de la lista. Copiados del
  `.md` en bruto, sin renderizar, el `PY` sangrado no cierra el heredoc y Python da `IndentationError`. Falla sin enviar nada
  (no se crea `restaurar.json`), pero cuesta un rato. Una línea de aviso («copiar del Markdown renderizado») o sacar esos bloques
  de la lista lo evitaría.
- **O3 · verificación.** `sql/write` admite como mucho 20 sentencias por lote (`MAX_STATEMENTS_PER_BATCH`, `settings.py:56`). El
  lote de T20 lleva unas 3 o 4 y no hay problema. Si algún día se restaurara una obra con más filas cambiadas, el guardia
  rechazaría el lote sin escribir nada y habría que partirlo.

## Cambios requeridos

1. **H1 (líder):** en `progress/current.md`, líneas 10, 179 y 224, cambiar `in_progress` por `in_review` (con «falta la
   re-revisión» o lo que toque tras este encargo). No hace falta otra pasada completa de este bloque: basta comprobar con
   `grep -n "in_progress" progress/current.md` que ya no queda ninguno referido a F-026.

## Automejora (propuesta, no aplicada)

- **P1 (`leader.md`, a `arnes-base`):** cuando el líder cambia el `status` en `features.json`, que ese mismo commit ponga al día
  la cabecera de la feature en `progress/current.md`; o que `init.sh` avise si `current.md` nombra la feature activa con otro
  estado. El desfase ha vuelto a aparecer en el mismo commit de transición (`be2acb1` en el ciclo 0 y `a993bf0` ahora), y no es
  algo que tenga que vigilar un reviewer.
