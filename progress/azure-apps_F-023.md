Aplicado en azure-apps 1877cd0 el 2026-12-24

# F-023 · Texto listo para `azure-apps` (lo aplica el líder al integrar)

El implementer **no ha tocado** `C:\Users\pgris\PycharmProjects\azure-apps` (clon compartido, regla del encargo).
Aquí está el texto de cada cambio, listo para pegar. Protocolo al aplicarlo (CLAUDE.md): `git -C ../azure-apps pull --rebase`
antes; solo `sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml`; commit aparte `F-023: sigrid/presupuesto (§4, §7.6, §8,
§8.14, §10) y reglas S-PRE de escritura del presupuesto`; el push lo hace el humano. Estado a poner: «implementada en su rama,
pendiente de revisión y de despliegue» (cámbiese si al aplicarlo ya está desplegada).

## 1. `sigrid_api.md` §4 — filas nuevas de la tabla de configuración (tras `SIGRID_PLANIFICACION_MAX_PARTIDAS`)

```markdown
| `SIGRID_PRESUPUESTO_WRITE_ENABLED` | false | **F-023 (pendiente de revisión y de despliegue).** Llave propia del **commit** de `sigrid/presupuesto`, comprobada en la ruta tras validar el cuerpo y antes del caso de uso (y otra vez en el caso de uso antes de leer); ninguna otra la abre. Cerrada, 400 `escritura_presupuesto_deshabilitada`; la previa no la mira. El commit exige además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales de escritura y la base en `ALLOWED_WRITE_DATABASES`. Se desplegará `false`. |
| `SIGRID_PRESUPUESTO_MAX_NODOS` | 10.000 | **F-023.** Tope de nodos de una petición; por encima, `demasiados_nodos`, también en previa. |
| `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` | 2.000 | **F-023.** Tope de filas a escribir (nodos creados y editados, filas de `obrparpre` y líneas de `dncpro`) **solo al confirmar**: la previa lo devuelve en `resumen.filas_a_escribir`. Por encima, `demasiadas_filas`. Provisional hasta medir `duracion_transaccion_ms` con un cuerpo realista (T23, D24). |
| `SIGRID_PRESUPUESTO_SEGUNDOS` | 120 | **F-023.** Tope de la petición antes del COMMIT (por debajo de los 230 s del balanceador): pasado, ROLLBACK y `tiempo_agotado`. |
```

## 2. `sigrid_api.md` §7.6 — fila nueva (tras la de `sigrid/planificacion`)

```markdown
| `sigrid/presupuesto` (F-023, pendiente de despliegue) | En **una** transacción, applocks `SIGRID_PRESUP_<obr.ide>` y `SIGRID_PLANIF_<obr.ide>` (excluye a F-026 sobre la misma obra) y, justo antes de su `MAX(ide)` + 1, `SIGRID_IDE_obrparpar`, `SIGRID_IDE_obrparpre` y `SIGRID_IDE_log`: relee con `UPDLOCK, HOLDLOCK` cabeceras, árbol, filas y líneas de `dncpro` y rehace el plan; `UPDATE` de `res`, `unimed` y `tex` de los nodos editados; `INSERT` de `obrparpar` por niveles (padres antes; `pos` = mayor de los hermanos + 128; `tipcos`, `ctride` y `caaide` del padre); `UPDATE` de `can`, `pre`, `des`, `haydes` (y `med` NULL, `haymed` 0 al borrar un desglose) solo de lo que cambia; `INSERT` de `obrparpre` (la fila pedida y las **vacías** de cada partida nueva en los otros ámbitos de trabajo con cabecera de fase 0 abierta); en COSTE, `UPDATE` de **solo** `dncpro.can` = `ROUND(canren × factor × medición, obr.decc)` (también en las adjudicadas, como el escritorio); en 3, al cambiar la medición, el campo 4 de cada línea de `des` se recalcula; un `log` `ope` 6 «Acción : Presupuesto (API)» el último; relectura antes del COMMIT. **No** borra, ni mueve nodos (`cod`, `padide`, `pos`), ni toca `planif`, `obrfasamb`, el master (8, 9, 11), fases > 0, ni otra columna de `dncpro`; ningún `DELETE` ni `INSERT` en `dncpro`. |
```

## 3. `sigrid_api.md` §8 — fila nueva de la tabla de endpoints (tras `/api/sigrid/planificacion`)

```markdown
| `/api/sigrid/presupuesto` | POST | `ruesma` | Sí | F-023, **pendiente de revisión y de despliegue**. Presupuesto de la fase 0 de una obra en un ámbito (COSTE 3, CERTIFICACIÓN 5, VENTA 7): árbol, filas, descomposición en 5 y 7 y, en COSTE, `dncpro.can` (§8.14) |
```

## 4. `sigrid_api.md` §8.14 nueva (tras §8.13)

```markdown
### 8.14. `POST /api/sigrid/presupuesto`

**F-023, implementada en su rama, pendiente de revisión y de despliegue** (se desplegará con
`SIGRID_PRESUPUESTO_WRITE_ENABLED=false`). Crea y edita el **presupuesto de la fase 0** de UNA obra en UN ámbito de trabajo
(COSTE `3`, CERTIFICACIÓN `5` o VENTA `7`): el árbol `obrparpar` (común a todos los ámbitos), la fila `obrparpre` de cada
partida y, en COSTE, `dncpro.can`. Principio: **la app decide los datos de negocio; la API valida y registra** la mecánica de
Sigrid (resolver nodos y líneas, `ide`, `pos`, herencias, filas vacías, textos de `des`, cantidades derivadas, precio de COSTE,
transacción, relectura y `log`). Nunca borra ni mueve nodos; la planificación temporal es §8.13 (F-026) y la planificación de
compras (altas de `dncpro`, descomposición de COSTE) será F-031.

**Petición** (`extra="forbid"`, números estrictos, como mucho 6 decimales):

| Campo | Qué es |
|---|---|
| `database`, `usu` (un `dbo.usu.cod`), `commit` (defecto `false`), `empresa`, `cod_obra` | La obra es el `con` 42 sin baja de la empresa |
| `ambito` | `3`, `5` o `7` (nunca el master 8, 9, 11) |
| `fase` | `0` (las fases > 0 son fotos cerradas) |
| `referencia_externa` | 1-40 caracteres, sin `\|` ni saltos de línea; va al `log` |
| `nodos[]` (≥ 1, `ref` únicas) | Por `ide` (existente) o por `codigo` + `tipo` (`capitulo` / `partida`) + `resumen` bajo **un** padre: `padre_ide`, `padre_codigo` o `padre_ref` (otro nodo de la petición; un hijo puede ir antes que su padre). Sin padre, en la raíz (aviso `nodo_en_raiz`) |
| De cada nodo | `resumen` (1-128), `unidad` (≤ 8), `texto` (≤ 32.000); de cada partida, `medicion`, `desglose_existente` (`borrar` o `dejar`), `precio` y, en 5 y 7, `descomposicion` (entera) **o** `cambios_descomposicion` (por línea) |
| Líneas de `des` | `codigo`, `resumen`, `unidad`, `precio`, `rendimiento`, `factor`, `codigo_alternativo`, `naturaleza` (un `auxpronat.cod`), `texto`, `tipo` (3, 4, 8, 9, 10, 11, 13). Una línea existente se nombra por `linea` (posición desde 1) + `huella` (16 hex de SHA-256 del registro, la que devuelve la respuesta en `lineas`); sin ellas, es una línea nueva y lleva `rendimiento` |

Una medición con desglose existente (`haymed` 1) exige `desglose_existente`: `borrar` deja `med` NULL y `haymed` 0. **No** se
escribe desglose nuevo (D5b (a), hasta que T0 confirme su formato). En COSTE no se escribe descomposición:
`descomposicion_de_coste_no_disponible` (es la planificación de compras, F-031). El precio en 5 y 7 es el que manda la app; con
descomposición y sin precio, la suma de las líneas solo en fila nueva (una fila existente conserva el suyo, con aviso si no
cuadra). En COSTE el precio sale de las líneas de `dncpro` (si alguna tiene un `factip` desconocido, el de la app). Una partida
con `formul` no admite precio (`partida_con_formula`).

**Respuesta**: `estado` (`previsto`, `actualizado` o `sin_cambios`), `committed`, `dry_run`, `obra` (`cod`, `ide`), `ambito`,
`fase`, `referencia_externa`, `nodos[]` (`indice`, `ref`, `tipo`, `codigo`, `ide` — null en lo nuevo en previa —, `padre_ide`,
`nodo`: `creado`/`editado`/`existente`, `campos_nodo`, `heredado`, `fila`: `creada`/`actualizada`/`sin_cambios`/null,
`filas_vacias`: ámbitos, `campos`, `precio_calculado`, `lineas`: `linea` + `huella` en 5 y 7), `resumen` (`nodos_creados`,
`nodos_editados`, `filas_creadas`, `filas_actualizadas`, `filas_vacias`, `lineas_compras`, `filas_a_escribir`,
`duracion_transaccion_ms`) y `avisos`: `nodo_comun_modificado` (ámbitos con fila del nodo), `nodo_en_raiz`,
`filas_vacias_omitidas` (`ambitos`), `lineas_ya_presentes` (`k`), `planificacion_compras_recalculada` (`lineas`,
`adjudicadas`, `sin_tocar`), `descomposicion_no_cuadra` / `precio_recalculado` (`pedido`, `calculado`),
`proporcionales_por_recalcular` (la obra tiene partidas con fórmula y cambia VENTA) e `importe_planificado_cambia` (la fila
tiene `planif`).

**Errores** (400 con `details.codigo`): `escritura_presupuesto_deshabilitada`, `base_de_datos_no_permitida`,
`descomposicion_de_coste_no_disponible`, `usuario_no_valido`, `demasiados_nodos`, `demasiadas_filas`, `obra_no_encontrada`,
`fase_sin_cabecera`, `fase_no_activa`, `fase_cerrada`, `nodos_no_validos` (con `details.nodos`: **todos** los fallos juntos,
cada uno con `indice`, `ref`, `codigo_fallo` y, según el caso, `linea` o `candidatos`: `nodo_no_encontrado`, `no_es_partida`,
`padre_no_encontrado`, `padre_ambiguo`, `padre_no_es_capitulo`, `ref_desconocida`, `ref_circular`, `codigo_ambiguo`,
`tipo_distinto`, `nodo_repetido`, `partida_sin_fila`, `medicion_desglosada`, `descomposicion_no_legible`,
`partida_con_formula`, `descomposicion_de_compras`, `linea_no_encontrada`, `linea_no_coincide`, `naturaleza_no_encontrada`),
`bloqueo_no_disponible`, `colision_de_clave`, `tiempo_agotado` y `filas_afectadas_inesperadas`. El cuerpo inválido, 400
«Solicitud invalida.» sin `input` ni `ctx`.

**Idempotencia**: escribe solo lo que no existe o difiere; repetir la petición da `sin_cambios` sin otro `log`. Si el
balanceador corta a los 230 s y la transacción termina después, el reintento espera al applock y obtiene `sin_cambios`, o
`bloqueo_no_disponible` si la primera aún escribe.

**Transacción** (§7.6): mientras dura, el `UPDLOCK, HOLDLOCK` del `MAX(ide)` retiene el final de `obrparpar` y `obrparpre`: el
escritorio espera para dar de alta nodos en **cualquier** obra. Por eso `SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT` es bajo hasta medir.
La traza lleva obra, `usu`, ámbito, recuentos, `commit`, estado, códigos, duraciones y sentencias; nunca textos ni importes.

**Consumidor de lectura afectado:** `datamart-seg-anual` lee `obrparpar` y `obrparpre` (fase 0) sin cambio de contrato: la `des`
escrita sigue el formato `~D|` de 36 campos más el `|` final, y la categoría CD/CI/CP de un nodo nuevo sale del código de su
raíz. Las versiones del master no cambian hasta que el escritorio guarde una nueva.
```

## 5. `sigrid_api.md` §10 — fila nueva de consumidores

```markdown
| **Presupuesto de obra** (consumidor previsto de F-023, aún sin aplicación) | `sql/read` (árbol, filas y `des` actuales del ámbito, para enseñar y calcular huellas) y `sigrid/presupuesto` (previa y, con la llave abierta, `commit:true`) | Registrar en Sigrid el presupuesto de la fase 0 que decide la app: capítulos y partidas, medición, precio y descomposición de VENTA y CERTIFICACIÓN; en COSTE, la medición (recalcula `dncpro.can`). **Afecta a la lectura** de `datamart-seg-anual` (presupuesto y descompuestos de fase 0), sin cambio de contrato |
```

## 6. `sigrid_conocimiento/presupuesto.yaml`

En la cabecera, tras el párrafo de S-PRE-PLANIF-ESCRIBIR:

```yaml
# La ESCRITURA del presupuesto de fase 0 (S-PRE-ESCRIBIR-PRESUPUESTO) es la de la
# F-023 de sigrid-api (`POST /api/sigrid/presupuesto`, spec v5), implementada y
# pendiente de revisión y de despliegue.
```

En `S-PRE-ESCRIBIR-ESTRUCTURA`, al final de `resumen`, añadir: «Desde F-023 hay endpoint de dominio:
S-PRE-ESCRIBIR-PRESUPUESTO.» y en `ver` añadir `S-PRE-ESCRIBIR-PRESUPUESTO`.

Reglas nuevas, al final del fichero:

```yaml
  - codigo: S-PRE-ESCRIBIR-PRESUPUESTO
    titulo: El presupuesto de fase 0 se escribe por POST /api/sigrid/presupuesto, nunca por sql/write
    severidad: bloqueante
    tablas: [obrparpar, obrparpre, dncpro, log]
    aplica_a: [escribir]
    resumen: >-
      Crear y editar capítulos y partidas, medición, precio y descomposición
      de la fase 0 en COSTE (3), CERTIFICACIÓN (5) y VENTA (7) es F-023. El
      contrato vive en sigrid_api.md §8.14; aquí solo la mecánica de Sigrid
      que hay que respetar.
    regla: >-
      Un nodo nuevo hereda `tipcos`, `ctride` y `caaide` del padre (0 en la
      raíz) y lleva `pos` = mayor `pos` de sus hermanos + 128 (PR7, PR8); las
      demás columnas a 0 o '' (nunca NULL). Una partida nueva lleva su fila
      en el ámbito pedido y filas vacías (`can` 0, `pre` 0, `des`/`med` NULL)
      en los otros ámbitos de trabajo con `obrfasamb` de fase 0 `act` 1 y
      `est` 0; nunca en el master (8, 9, 11), que llega con la siguiente
      versión que guarde el escritorio, ni en fases > 0. El árbol es común:
      editar `res`, `unimed` o `tex` se ve en todos los ámbitos y en las
      versiones guardadas. La categoría CD/CI/CP del datamart sale del código
      de la raíz.
    motivo: >-
      Una partida sin su fila en un ámbito queda fuera de sus informes; un
      `pos` repetido o una herencia distinta desordena el árbol o lo saca de
      su centro de coste.
    medido: >-
      sigrid-api specs/F-023-presupuesto-obra (v5, aprobada el 2026-12-16),
      PR7-PR9, PR28; pendiente de la grabación de prueba (T23).
    ver: [S-PRE-ARBOL-PARTIDAS, S-PRE-FILA-POR-AMBITO-Y-FASE, S-PRE-ESCRIBIR-ESTRUCTURA]

  - codigo: S-PRE-DES-ESCRIBIR
    titulo: La des se escribe con 36 campos más el | final, una línea por registro, y la cantidad del campo 4 se deriva
    severidad: bloqueante
    tablas: [obrparpre]
    aplica_a: [escribir]
    resumen: >-
      Cada registro es `~D|` + los campos 1-36 seguidos cada uno de `|`
      (campo 36 = 0), terminado en `\n`; el texto largo (campo 9) admite
      saltos de línea, por eso se trocea por `\n~X|`. `haydes` = 1 si hay
      registros. Campo 4 = ROUND(rendimiento × factor × medición, obr.decc),
      mitad hacia arriba; el porcentaje (tipo 13) toma de base la suma de los
      importes anteriores.
    regla: >-
      Una línea existente se identifica por posición y huella (16 hex del
      SHA-256 del registro en UTF-8 sin `~D|`): si otro la cambió entre medias,
      `linea_no_coincide`. En COSTE (3) la descomposición es la planificación
      de compras y no se escribe por aquí (F-031); al cambiar la medición, sí
      se recalcula el campo 4 de cada línea.
    motivo: >-
      Un campo de más o de menos desplaza todos los siguientes en la lectura
      del escritorio y del datamart.
    medido: >-
      Formato medido en producción (formatos.md de la spec F-023); el
      troceado es el de datamart-seg-anual `etl_sigrid/domain/descompuestos.py`.
    ver: [S-PRE-DESCOMPOSICION-TEXTO, DM-DESCOMPUESTO-ORIGEN]

  - codigo: S-PRE-MEDICION-COMPRAS
    titulo: Cambiar la medición de COSTE recalcula dncpro.can, también en las líneas adjudicadas
    severidad: importante
    tablas: [obrparpre, dncpro]
    aplica_a: [escribir]
    resumen: >-
      Es lo que hace el escritorio (Fh7): `dncpro.can` = ROUND(canren × factor
      × medición, obr.decc), factor 1 con `factip` 0 y `faccan` con `factip`
      1; un `factip` desconocido no se toca. Solo `can`: ni altas, ni bajas,
      ni otra columna.
    regla: >-
      F-023 lo hace en la misma transacción que la medición y avisa
      (`planificacion_compras_recalculada`, con cuántas líneas, adjudicadas y
      sin tocar). Las altas de `dncpro` son F-031.
    motivo: >-
      La medición sin la planificación recalculada deja el DPC, los
      comparativos y compras pidiendo la cantidad vieja.
    medido: >-
      Escritorio (Fh7); 180501 no tiene líneas adjudicadas (PR18), ese caso
      solo lo cubren los tests.
    ver: [S-PRE-ESCRIBIR-PRESUPUESTO]

  - codigo: S-PRE-MEDICION-DESGLOSE
    titulo: Una medición con desglose (haymed 1) no se pisa sin decir qué hacer con el desglose
    severidad: importante
    tablas: [obrparpre]
    aplica_a: [escribir]
    resumen: >-
      `med` guarda el desglose como bytes; F-023 solo lo borra (`med` NULL,
      `haymed` 0) o lo deja si la medición no cambia. Escribir un desglose
      nuevo espera a que T0 confirme el formato en el escritorio (D5b).
    regla: >-
      Sin `desglose_existente`, una medición distinta sobre una fila con
      desglose es `medicion_desglosada`.
    motivo: >-
      `can` y la suma del desglose quedarían distintos y el escritorio
      enseñaría uno y calcularía con otro.
    medido: >-
      sigrid-api specs/F-023-presupuesto-obra, formatos.md §1 (3.000 filas).
    ver: [S-PRE-ESCRIBIR-PRESUPUESTO]
```
