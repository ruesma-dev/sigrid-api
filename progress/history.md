<!-- progress/history.md -->
# Histórico del arnés

Registro append-only. El líder mueve aquí el resumen de cada feature terminada.

---

## F-002 · Spike: viabilidad de escribir en la base documental `ruesma_rep`

**Cerrada el 2026-09-03.** Rigor `critico`. Sin rama de feature: se ejecutó
como exploración de solo lectura durante la instalación del arnés, a petición
directa del humano.

**Pregunta:** ¿se puede escribir en `ruesma_rep`, y con qué garantías?

**Respuesta: sí, y sin ningún trámite previo.**

- `ruesma_rep` es `READ_WRITE`, `ONLINE`, **sin replicación** ni grupos de
  disponibilidad, en la **misma instancia** que `ruesma` y creada tres minutos
  después que ella. No es una réplica: el sufijo `_rep` es «repositorio».
- El ERP le escribe **entre 94 y 248 filas por día laborable**. Una réplica de
  solo lectura no puede recibir eso.
- **`user_rw` ya tiene permiso de `INSERT`** sobre su única tabla, `dbo.gra`.
  No hace falta `CREATE USER` ni `GRANT`.
- Tiene **una sola tabla**, con índice único por `(emp, cod)` —idempotencia
  gratis— y el binario en columna `image`.
- El motor es **SQL Server 2012**: `HASHBYTES` no admite un PDF completo, así
  que el `sha256` va calculado en Python.

**Método:** solo lecturas por `sql/read`, más tres `INSERT ... SELECT ...
WHERE 1 = 0` por `sql/write` (autorizados expresamente por el humano) que no
pueden insertar ninguna fila. Con control negativo: el mismo patrón contra
`master.dbo.spt_monitor` devuelve `229 · permiso INSERT denegado`, lo que
demuestra que el motor comprueba permisos aunque no inserte. **Ninguna fila
escrita en Sigrid.**

**Hallazgo colateral, y es el que más importa:** `SqlWriteGuard` valida el
campo `database` de la petición pero **no las bases nombradas dentro del SQL**.
La política «`ruesma_rep` no se escribe» no está aplicada de verdad. De ahí
sale **F-003**, que va antes que el endpoint.

**Informe:** [`progress/explore_ruesma_rep.md`](explore_ruesma_rep.md).
**Consecuencia:** F-003 (cerrar el guardia) y F-004 (endpoint de dominio),
decidido por el humano el 2026-09-03 frente a la alternativa de abrir
`ALLOWED_WRITE_DATABASES`.

---

---

## F-003 · El guardia valida también las bases nombradas dentro del SQL

**Cerrada el 2026-09-05.** Rigor `critico`. Rama
`feature/F-003-guardia-bases-cruzadas`, 22 commits sobre `dev`.
**Pendiente de merge a `dev`, que lo hace el humano.**

**El agujero:** `SqlWriteGuard` y `SqlQueryGuard` validaban el campo
`database` de la petición, que es la base de la **conexión**. Como en SQL
Server una sentencia salta a otra base de la misma instancia con solo
cualificar el nombre, con `database: "ruesma"` se podía escribir en
`ruesma_rep`: la política que `ALLOWED_WRITE_DATABASES` decía aplicar **no
estaba aplicada**. Medido el 2026-09-03, no supuesto.

**La solución:** `infrastructure/security/database_reference_guard.py`, un
reconocedor de nombres cualificados —no un analizador de T-SQL—. Tres o más
partes se validan contra la lista blanca; cuatro o más se rechazan siempre.
**Sin variable de entorno para desactivarlo**, a propósito: un interruptor de
seguridad configurable acaba apagado.

**Evidencias:** suite 1.262 pasan / 1 skip; cobertura 99,2 % (254/256) de las
líneas cambiadas; `ruff` con los mismos 79 avisos de deuda previa; verificador
del ecosistema con **0 rechazos** sobre 13.639 ficheros y 256 consumidores
—que es como se demostró la condición dura del humano, «nada de lo que hoy
funciona puede empezar a fallar»—; mutación con 7 supervivientes, todos
equivalentes aceptados. Detalle en `impl_F-003.md`, `mutacion_F-003.md`,
`mutacion_F-003_remuestreo.md` y los seis informes `review_F-003*`.

**Seis fallos encontrados en cuatro rondas de revisión**, tres de ellos
agujeros que dejaban pasar. **Cinco eran la misma causa:** el neutralizador y
el reconocedor leían los identificadores delimitados con reglas distintas, y
cada vez que difieren —un apóstrofo, un escape `]]`, un `--`, un salto de
línea— una referencia puede esconderse dentro de un falso identificador. Se
parchearon caso a caso durante tres rondas hasta unificarlos, y **esa
unificación debió ser el primer arreglo**. Si aparece un séptimo de la misma
familia, no se parchea: se reemplaza el reconocedor por un tokenizador propio
que recorra la sentencia una vez y clasifique cada tramo.

**Lección de método, que costó dos aceptaciones:** los supervivientes de
mutación se analizan **midiendo** —aplicando el mutante y ejecutando— y nunca
leyendo. Una aceptación de 13 quedó anulada porque cuatro análisis leídos eran
falsos. En esta sesión, dos supervivientes «nuevos» resultaron mal
clasificados por la propia campaña: uno se cuelga y otro muere en 1,9 s.

**Lo que se descubrió de la herramienta:** la campaña paralela clasifica mal
en algún caso. Se reevaluaron **en serie los 138 mutantes**, los 123 muertos
incluidos: **0 falsos muertos**. Su sesgo es pesimista —inventa supervivientes,
no los esconde—, así que ninguna línea del guardia queda dada por cubierta sin
estarlo. El diagnóstico de `harness/mutacion_paralela.py` queda como trabajo
aparte, para portar a `arnes-base`.

**T8, la verificación manual contra la API desplegada, hecha el 2026-09-05**
tras desplegar `dev`: salida del script de `albaranes-persistencia` idéntica
byte a byte antes y después, y el guardia rechazando con 400 lo que antes se
colaba. Detalle en `current.md` de esa sesión.

---

## F-004 · Endpoint de dominio `POST /api/sigrid/concepto-grafico`

**Cerrada el 2026-09-06.** Rigor `critico`. Rama
`feature/F-004-endpoint-concepto-grafico`. **Pendiente de merge a `dev`** (lo
hace el humano) y de las verificaciones manuales T18-T21 contra producción.

**Qué hace:** adjunta un documento a un concepto de Sigrid escribiendo tres
filas en UNA transacción local: el binario en `ruesma_rep.dbo.gra`, los
metadatos en `ruesma.dbo.gra` con **el mismo `cod` y `emp`**, y el enlace en
`ruesma.dbo.rcg`. Dry-run por defecto; `commit:true` exige dos App Settings
abiertas. Idempotencia por contenido (`sha256` en Python, motor SQL Server
2012) apoyada en el índice único `(emp, cod)`. `ALLOWED_WRITE_DATABASES` no
cambia y ningún guardia se toca: el SQL constante del endpoint se autovalida
con el `DatabaseReferenceGuard` de F-003. Vale para cualquier tipo de concepto
(reclamación, contrato, albarán): lo decide la lista blanca
`SIGRID_DOCUMENT_ALLOWED_CONTIP`.

**La regla de gobierno cambió, con aprobación del humano:** «`ruesma_rep` no
se escribe» pasa a «se escribe solo por `sigrid/concepto-grafico`, nunca por
`sql/write`», en `CLAUDE.md`, `CHECKPOINTS.md` y `docs/ARCHITECTURE.md`.

**Lo medido antes de escribir la spec, y que la cambió:** la relación entre
las dos `gra` es **solo por `(emp, cod)`**, nunca por `ide` (índice único
`gra_empcod` en las dos bases; los `ide` solo coinciden en 426 filas de 2009;
`dog.codrep` lo confirma); `vin=3` es «binario en el repositorio»; la fila
documental lleva siempre `gratipide=0` y `res=''`; ninguna columna tiene
`DEFAULT`, así que las 29 de `gra` y las 7 de `rcg` van explícitas. Informes:
`explore_F-004_mediciones.md`, `explore_F-004_relacion_gra.md`.

**Evidencias (`79c5520`):** 1.480 tests, 1 skip; cobertura 100 % (465/465);
mutación **167/167 muertos, 0 supervivientes** tras cerrar con 16 tests los
36 de la primera campaña (los 36 remedidos en serie, ninguno equivalente);
revisión en cuatro encargos, todos APROBADO (`review_F-004*.md`).

**Hallazgo colateral:** el script `diagnose_sigrid_contrato_docs.py` de
albaranes cruzaba por `ide` y devolvía documentos ajenos; corregido en el
monorepo `albaranes` (`dev`, `febce08`). La T8 de F-003 valía como
no-regresión, no como diagnóstico.

**Del arnés:** la campaña paralela produce falsos supervivientes de forma no
reproducible; pista concreta: `ResultadoSuite.verde` cuenta el `exit 5` de
pytest como suite verde. Sesgo pesimista; diagnóstico como trabajo aparte.

---

## F-005 · `concepto-grafico` admite documentos sin clase de gráfico

**Cerrada el 2026-09-06.** Rigor `critico`, `sdd: false`. Rama
`feature/F-005-grafico-sin-clase`. Pendiente de merge, despliegue y de la
prueba manual en la obra 0404 (guion en `current.md`).

**Por qué:** Sigrid adjunta los documentos de contratos (`con.tip` 44) y de
albaranes de compra (`tip` 14, tabla `dca`) **sin clase de gráfico**
(`gratipide=0` en el 99,98 % y el 100 % de los casos, medido), con las mismas
constantes que el endpoint ya escribe. F-004 exigía una clase de `auxgra`, así
que rechazaba el 0. El humano eligió admitirlo (opción 2) frente a usar la
clase 40 «DOCUMENTOS GENERALES».

**Qué cambia (7 líneas, 3 ficheros):** el guardia acepta `gratipide=0`
**solo si `0` está en `SIGRID_DOCUMENT_ALLOWED_GRATIPIDE`**, sin exigir
`auxgra` ni `fecbaj`; el caso de uso no lee `auxgra` en ese caso; el modelo
baja el suelo a 0. Nada más se relaja: ni otros guardias, ni el repositorio,
ni `ALLOWED_WRITE_DATABASES`, ni el constructor de sentencias. Sin tocar
configuración, el comportamiento es el de F-004.

**Evidencias (`cfb8048`):** 1.502 tests; cobertura 100 % (7/7); mutación
**6/6 muertos**, tras eliminar un literal que la campaña demostró muerto
(cerrado midiendo con un canario y su control negativo, no aceptando un
equivalente); dos revisiones APROBADO (`review_F-005.md`,
`review_F-005_papeleo.md`), con 3 de 6 mutantes reproducidos y el alcance
recalculado.

**Lección:** cuando un superviviente resulta código muerto, se quita el
código, no se pide aceptar el equivalente.

## F-006 · Alta en lote de partes de reclamación de Posventa

**Cerrada el 2026-09-25.** Rigor `critico`, `sdd: true`. Rama
`feature/F-006-alta-parte-reclamacion`, mergeada en `dev` (`9e552b0`),
**desplegada y verificada en producción el mismo día**: dry-run del lote de
prueba, escritura real autorizada del parte `RS26.09/0439` (obra 0626, UPV
`0626.03PORTAL 1.1.A`), ficha comprobada por el humano en Sigrid y repetición
idempotente ([`verificacion_F-006_obra0626.md`](verificacion_F-006_obra0626.md)).
Por decisión del humano, `SIGRID_RECLAMACION_WRITE_ENABLED` queda **abierta**.

**Por qué:** `postventa-incidencias` (F-040) vuelca en Sigrid las incidencias
aprobadas en su bandeja y la pasarela no sabía crear un parte. Referencia
principal: el Word interno de Posventa (`docs/referencia/postventa_pasos_crear_parte.md`),
con el manual de Sigrid como apoyo.

**Qué hace:** `POST /api/sigrid/partes-reclamacion`, lote de hasta 50 partes de
una obra, **una transacción por parte** y respuesta parte a parte; escribe `con`,
`rcp`, `rcpint`, `conext` (`RCPCLI`) y `log` como el escritorio de Sigrid
(medido en producción, `explore_F-006_modelo_parte.md`); código `RS<aa>.<mm>/NNNN`
e `ide` reservados **dentro** de la transacción bajo applock, con reintento si
choca con un alta simultánea de la UI (índice único `emp, tip, cod`); idempotencia
por referencia externa con prefijo `PVI-`; tipo `0002` y forma «Escrita» por
defecto; nace en SAT y no pasa a PTE. Dry-run por defecto e interruptor propio
`SIGRID_RECLAMACION_WRITE_ENABLED` apagado. Decisiones del humano del 2026-09-24
en `requirements.md`. F-007 (proformas) y F-008 (facturas de compra) quedan
anotadas en el backlog.

**Evidencias (`98db7ef`):** 1.733 tests (231 de F-006); cobertura 100 % de 560
líneas; mutación 217/217 sobre `22e23f7` (la ronda 1 dejó 42: 6 falsos del modo
paralelo y 36 reales, cerrados) y 8/8 manuales en el arreglo M1. Revisión troceada
en cinco parciales y tres pasadas (`review_F-006*.md`), APROBADO. `azure-apps`
`7df52e9` (sin push).

**Lecciones:** trocear la revisión volvió a funcionar y cazó un error real del
guion manual: T17 apagaba `SIGRID_DOMAIN_WRITE_ENABLED`, de la que dependen los
demás endpoints de dominio. Los guiones MANUAL se revisan contra el estado
desplegado (`azure-apps`), no solo contra la spec. Una ruta nueva no debe copiar
`str(ValidationError)` al log: lleva los valores de entrada.

---

## F-009 · Modo extendido de `sigrid/albaran`: alta de albaranes de compra desde albaranes (PRE-1 de F-053)

**Cerrada el 2026-10-07, sin desplegar.** Rigor `critico`, `sdd`. Rama `feature/F-009-alta-albaran-compra`, mergeada a
`dev` con `--no-ff`. Spec v8.2 (`specs/F-009-alta-albaran-compra/`); historia de versiones en `progress/spec_F-009.md`.

**Por qué:** albaranes (F-053) tiene que dar de alta en Sigrid los albaranes de compra aprobados, con líneas que la
pasarela no sabía escribir: sin contrato, sin partida, devoluciones, producto y cuenta analítica. El contrato con
albaranes lo escribió primero su agente (33 huecos, `contrato_albaranes.md`) y es de sigrid-api: albaranes solo lo
toca para actualizar consumos (regla del humano).

**Qué hace:** `POST /api/sigrid/albaran` decide el modo por las claves del JSON (`lineas`/`referencia_externa` ⇒
extendido; mezcla ⇒ `peticion_mixta`); el clásico y `albaran-directo` siguen idénticos (test de caracterización con
dorado escrito antes del código). Un albarán por petición en UNA transacción: `con` (emp de la obra, `cod` y `ide`
reservados bajo applock, `est` 1), `dca` (plantilla del último albarán del mismo proveedor y empresa, `synckey` =
`ALB-…`), `dcapro` vinculadas (consumen medición: `ctrprodes`, `canser`, estados del contrato; `caaide`, `cod2`,
`dncide`/`dncproide` del `ctrpro`) y sin vincular (MA9999/QA9999/XA9999 elegido por albaranes; naturaleza del mapeo
MA99/QA99/XA99, nunca del maestro; analítica `<obra>.<caagascod sin MOD.>`; cuenta del `cuacomcod`; IVA de la última
línea del mismo proveedor), partida o sin partida («almacén»), `mov` si y solo si `pro.tipmov` = 1 con `prepma` = PMP
del almacén antes de la entrada, devoluciones (regla A), `log` de alta; idempotencia por `synckey`; errores con código,
también por línea; dry-run por defecto y segunda llave `SIGRID_ALBARAN_WRITE_ENABLED` (cierra también el clásico y
`albaran-directo`). Seis App Settings nuevas, defecto cerrado, solo en JSON.

**Mediciones (T0, solo lectura, cinco pasadas):** M1-M19 sobre producción decidieron cada regla (plantilla, estados,
partidas imputables, analítica, cuenta, `tipmov`, `prepma`, anulación que borra, `refent` libre, `cod2`…); las cifras en
`spec_F-009.md` §v5-§v8.1. Dos hipótesis refutadas midiendo (analítica de la partida o del almacén; media ponderada
global del producto). Consultas a negocio (director de Administración y Control de Costes) sobre `cod2`, planificación
de compras y naturalezas.

**Evidencias:** 2.370 tests; cobertura 100 % de 1.103 líneas cambiadas; mutación `critico` 481/479 sobre `8a85804`
(4 workers; la campaña previa dejó 76, **todos confirmados en serie**: 60 muertos con tests nuevos y 14 eran código
muerto, quitado), 2 equivalentes **aceptados por el humano**. Cinco lotes (A-E) con revisión troceada por lote,
APROBADO (`review_F-009*.md`). `azure-apps` `51b29a6` (sin push: no tiene remoto).

**Lecciones:**
- Medir antes de escribir reglas: la analítica, la naturaleza y el `prepma` salieron distintos de lo que parecía, y
  el maestro de MA9999 tiene la naturaleza mal (MA1501, «cerámico»).
- Las lecturas pesadas de T0 cortadas por el balanceador **siguen vivas en el servidor** (`sql/read` no fija el tope
  de la consulta): causa probable de un interbloqueo en producción. Feature propia pendiente.
- Comparar campos «Real» de Sigrid con tolerancia, nunca `== 0` (residuo binario ⇒ PMP absurdo).
- Un test que construye `Settings` (o que valida modelos que la leen) debe aislar el entorno: la campaña exporta el
  `.env` (otra vez, `92bf606`).
- Coordinación entre sesiones: el consumidor congela su referencia del contrato y el dueño avisa antes de tocar
  §2-§4.

**Queda (guion en `current.md`):** despliegue y verificación manual T19-T24 (una grabación autorizada).

---

## F-010 · `documents/read`: nombres no ASCII sin 500 y localización sin ambigüedad

**Cerrada el 2026-10-18.** Rigor `critico`. Rama `feature/F-010-documents-read-nombres-y-clave`. Propuesta de
datamart-seg-anual (F-139) y mcp-bbdd (F-023), verificada por el líder con lecturas antes de la spec.

- **El 500:** `X-Document-Filename` iba sin codificar y el host de Functions rechaza las cabeceras no ASCII (500 con
  cuerpo vacío; ~5,7 % de los adjuntos de compras, medido por datamart). Ahora va con codificación porcentual UTF-8
  de lo no ASCII, los controles y el `%`; un nombre ASCII sin `%` sale idéntico. `Content-Disposition` con
  `quote(safe="")`.
- **La ambigüedad:** `SELECT TOP (1) WHERE [id_column] = ?` servía una fila cualquiera si la columna no era única.
  Ahora `TOP (2)` y **409 `DocumentoAmbiguoError`** para toda petición, y campo opcional `key` (1-4 columnas,
  nombres por `IdentifierGuard`, valores con `?`, AND), excluyente con `id_column`/`id_value`, que siguen igual y
  con los mismos textos de error. En `gra` los únicos índices únicos son `ide` (PK) y `(emp, cod)`.
- **Decisiones del humano:** D1-D5 y D7 de `spec_F-010.md` tal cual. **D6** (no se valida `database`, que además se
  interpola en la cadena de conexión) fuera: es **F-011**.
- **Verificación:** `init.sh` 2530 passed/1 skipped; cobertura 100 % de 80 líneas cambiadas; mutación en serie 24/24
  muertos (`mutacion_F-010.md`). Revisión troceada: H1 (texto de error de `id_column`) y H2-H4 (papeleo), cerrados.
  Desplegada el 2026-10-18 desde `dev` `fc2079a`; T15 en solo lectura: 365617 por `nomori` 200, mismo fichero por
  `key`, 409 por `emp`, cabeceras ASCII idénticas (`verificacion_F-010.md`).
- **Ecosistema:** `azure-apps` `0c4cbeb` y `bdc8ec0` (§8.3). Avisadas albaranes (antes del despliegue; lee la
  cabecera: decodificar con `unquote`), mcp-bbdd y datamart. `sigrid-api-v2` tiene el mismo fallo: aviso.
- **Lección del arnés:** el hook `PostToolUse` puede falsear la mutación en serie (propuesta en `current.md`).

---

## F-011 · `documents/read` valida `database` y `_connect` valida el nombre de base para toda la API

**Cerrada el 2026-10-18.** Rigor `critico`. Rama `feature/F-011-documents-read-valida-database`. Nace del D6 de F-010.

- **El hueco:** `documents/read` no validaba `database` contra ninguna lista y `_connect` la interpolaba sin escapar
  en `DATABASE=…;` de la cadena ODBC. La spec halló que el dry-run de `contrato-lineas`, el albarán clásico,
  `albaran-directo` y el modo extendido de `sigrid/albaran` también conectan con la base de la petición sin lista
  blanca (solo se mira con `commit`).
- **Decisiones del humano:** D1 `ALLOWED_DATABASES` tal cual; D2 **A1** (`IdentifierGuard` en `_connect`, para toda la
  API, sin tocar `infrastructure/security/`); D3 400 `BaseNoPermitidaError` listando las bases; D4 sensible a
  mayúsculas. Autorizó el dry-run del paso 5 de T14.
- **Verificación:** `init.sh` 2664 passed/1 skipped; cobertura 100 % de 16 líneas; mutación 0 supervivientes (la
  herramienta solo generó 2; 23 manuales en la revisión). Revisión troceada en cinco bloques más la final: solo H1
  (`current.md` desfasado), cerrado. T12 (App Settings casan con el patrón), T13 desde `dev` `93710c4` y T14 en
  verde (`verificacion_F-011.md`).
- **Ecosistema:** `azure-apps` `7bddfd4` y `0a0a25f`. Avisados mcp, datamart, albaranes, postventa y facturas: ninguno
  cambia nada. Postventa retrasó su primera escritura de F-059 hasta T14 para no coincidir con el reinicio.
- **Queda fuera** (en `current.md`): el dry-run de dominio lee cualquier base válida a la que llegue `ro_user`; el 500
  del modo extendido de `sigrid/albaran` ante errores de `model_validator` (previo, de F-009).
- **Lecciones del arnés:** encargado en `arnes-base` quitar el hook `PostToolUse` (`9bdf828`); `harness/mutacion.py`
  apenas genera mutantes para este código (sin `not in`, literales ni argumentos con nombre). Un error del líder en
  un aviso (la base de `concepto-grafico`) lo cazó el consumidor: los avisos se contrastan con §8 antes de mandarlos.

---

## F-012 · Los 400 de validación no acaban en 500 cuando el error de pydantic trae una excepción en `ctx`

**Cerrada el 2026-10-19.** Rigor `estandar`. Rama `feature/F-012-validacion-sin-500`. Nace de `review_F-011_C3.md`.

- **El fallo:** `function_app.py` metía `exc.errors()` tal cual en `details.validation`; un `ValueError` en `ctx`
  (validadores de modelo) no se serializa y la petición acababa en 500: `sigrid/albaran` extendido (6 reglas, lo
  recoge el `except Exception`), `sql/write` y `concepto-grafico` (lo pone el host de Functions, sin cuerpo JSON).
- **Decisiones del humano:** D1 = B (`json.dumps(..., default=str)`: lo no serializable a texto, lo demás
  idéntico; `include_context=False` descartado porque quitaba `ctx` a todos y rompía el dorado de F-009); D2 =
  `validation_error_response` único en las 9 rutas; D3 = sin red global en `json_response`; D4 = documentar y avisar.
- **Verificación:** `init.sh` 2702 passed/1 skipped; cobertura 100 % (14/14); mutación serie 1/1/0 (la herramienta
  solo generó uno). Revisión: CHANGES_REQUESTED por H1-H4 (PEP 8, `current.md`, T9-T10, workers) y APROBADO en la
  pasada 2. T10: 400 `ValidationError` con `ctx.error` en texto en producción (`verificacion_F-012.md`).
- **Ecosistema:** `azure-apps` `4584469` y el commit de cierre. Albaranes avisado antes del despliegue: no cambia nada
  (en grabación el caso pasa de `incierto` a `error`, como ya prometía su contrato §3.4).
- **Lecciones:** la primera campaña corrió en paralelo con un informe que decía `--workers 1` (a `arnes-base`,
  `35b2749`). Un `!` al inicio de la segunda línea de un `! …` multilínea niega el código de salida en bash.

---

## F-007 · `POST /api/sigrid/proforma`: la proforma de mes del jefe de obra

**Cerrada el 2026-10-28, desplegada y grabada en real.** Rigor `critico`, `sdd`. Rama
`feature/F-007-registrar-proforma`, mergeada a `dev` (`0e9aa8d` y el commit de cierre). Spec v3.1, enmiendas 1 y 2
(`spec_F-007_enmienda*.md`), contrato con `proformas` **v1.1** (`specs/F-007-registrar-proforma/contrato_proformas.md`).

**Por qué:** `proformas` (su F-005) aprueba en su bandeja la hoja mensual del jefe de obra y tiene que registrarla en
Sigrid. `facturas` lee lo registrado por `entref` `PROF<MMAA>_<cod_obra>`.

**Qué hace:** registra UNA proforma **de mes** como `tip 14`, serie `PROF<aa>/` (5 cifras), `dca.cla 141`, solo con
las partidas de MES ≠ 0. Las de contrato van vinculadas a su `ctrpro` (`docoritip 44`, `linoriide`), con la cuenta
analítica y el IVA del contrato. Las nuevas van sin vincular, con producto de la lista `SM9999`/`SB9999`/`SM370001`
o del contrato. El contrato lo resuelve la API (obra + proveedor y, con varios, las líneas) o lo fija
`cod_contrato`. La línea sin `ctrpro_ide` se busca por partida + precio unitario; si hay varias, `linea_ambigua` con
`candidatos`, y `proformas` desempata por la descripción (regla del humano: el producto no cuenta). Responde
`existente` si la del contrato y mes ya está (±0,05), salvo `otra_del_mes`, e `idempotente` por `PRF-<id>`. Fecha
según R18 y retención como F-015. Reutiliza el núcleo de F-009 con cinco costuras y un perfil, con los dorados de
F-009 y F-015 intactos. Llave propia `SIGRID_PROFORMA_WRITE_ENABLED` (cerrada) y cuatro App Settings más en JSON.

**Evidencias:** 3.393 tests; cobertura 100 % de 736 líneas cambiadas; mutación en serie 381 / 5 supervivientes, todos
aceptados (uno, `cifras: int = 0`, por el humano). Revisión troceada en tres pasadas, APROBADO (`review_F-007.md`).
Verificación en `verificacion_F-007.md`: dry-run de `sigrid/albaran` tras publicar; `existente` sobre las tres `AC`
reales de la 0719; `otra_del_mes` y el respaldo por partida y precio con las mismas líneas de contrato y totales a
±0,01. Grabación autorizada de una hoja sintética en la 0404: `PROF26/01360`, `creado`, repetida `idempotente`, con la
llave abierta solo durante la prueba.

**Decisiones de negocio (V8, 2026-10-28):** los productos sin contrato, confirmados. A origen o por meses según el
jefe de obra → **F-016**. Códigos de partida repetidos («no debería haber»; 4 de 16 obras) → **F-017**.

**Lecciones:**
- Los guiones de verificación deben sacar los datos de la hoja real: `9.01` frente a `09.01` y la medición de
  contrato no enviada parecían fallos de la API y eran del guion.
- El clasificador de la sesión bloquea cualquier `commit:true` contra producción, aunque la llave esté cerrada. V1
  va con la grabación autorizada.
- La 0404 de pruebas tiene el presupuesto cargado cinco veces: no sirve para probar líneas sin contrato.

**Queda (operativo, humano):** revisar `PROF26/01360` en la UI (ficha, impresión, paso a factura) y **anularla desde
la UI**; después, lecturas (sin `con` 2861898, `canser` de los `ctrpro` 258782 y 258783 a 0). La llave de proformas
sigue **cerrada**; abrirla es decisión del humano, y se avisa a `proformas`.

## F-018 · Descuento por línea (`dto`) en `sigrid/albaran`, heredado por `sigrid/proforma`

**Cerrada el 2026-10-30, desplegada y grabada en real.** Rigor `critico`, `sdd`. Rama
`feature/F-018-descuento-por-linea`, mergeada a `dev` (`6339617`). Petición de `albaranes` (su F-110). Spec v1.2 (P1-P11),
contratos v8.4 (albaranes) y v1.3 (proformas). Revisión troceada APROBADA en la pasada 3 (`review_F-018.md`).

**Qué hace:** `lineas[].dto` opcional (0-100, hasta 2 decimales) en el modo extendido: `tar` bruto, `pre` neto = `tot`/`can`,
`dto` «N,NN%», `tot` = ROUND_HALF_UP(`can`·`tar`·(1 − dto/100), 2), `impbru` bruto, `mov`/PMP al neto. La vinculada que casa
por la opción C con un `ctrpro` con dto se escribe como Sigrid (R15), también en la proforma. Sin SQL nuevo.

**Verificado:** 3.793 tests, cobertura 100 % de 102 líneas, mutación 66/66, T19 sin discrepancias y grabación real
`AC26/31378` en la 0404, revisada en la UI y anulada por el humano (`verificacion_F-018.md`). **Sin confirmar:** abrir y
cerrar la línea en la UI, y la repetición `idempotente` con `commit:true` (hecha en dry-run).

**Conocido y aceptado:** a origen, la proforma se desvía varios céntimos por línea (forma de Sigrid, contrato v1.3 §3.1); el
clásico y `albaran-directo` ignoran `dto` en silencio.

**Lecciones:**
- No restaurar un mutante sin comprobar que la campaña ha muerto: el `ps` de Git Bash no ve los python de Windows.
- Los revisores en paralelo no cambian de rama en el árbol principal.
- Una cota numérica corregida en un contrato se busca en todos los documentos hermanos.
- Un `synckey` `ALB-…` delata que un albarán «del escritorio» nació por la API.

## F-016 · Proforma a origen en `sigrid/proforma`

**Cerrada el 2026-10-30, desplegada y grabada en real.** Rigor `critico`, `sdd`. Rama `feature/F-016-proforma-a-origen`,
mergeada a `dev` (`6735a75`, desplegada el 2026-10-28). Contrato con `proformas` v1.2 (ampliado por la v1.3 de F-018).
Revisión APROBADA (`review_F-016.md`).

**Qué hace:** `modo: "origen"` con `proforma_anterior` o `primera_de_cadena` y `linea_anterior`. La API solo registra y
valida; el modo, la anterior y las continuaciones las decide `proformas`. Sin `modo`, F-007 exacta.

**Verificado:** T17 sobre dos cadenas reales sin discrepancias; T18, `PROF26/01386` y `PROF26/01387` en la 0404, con
revisión del humano en la UI (`verificacion_F-016.md`). **Llave `SIGRID_PROFORMA_ORIGEN_ENABLED` cerrada**, igual que
`SIGRID_PROFORMA_WRITE_ENABLED`: abrirlas es decisión del humano, y se avisa a `proformas`.

**Queda (operativo, humano):** las dos proformas de prueba siguen sin anular por decisión suya.

**Lecciones:**
- La cadena mezcla series: una punta puede ser `AC`; no filtrar por `PROF`.
- Abrir las llaves una a una deja probar el orden de R4 sin escribir, y el script cierra las dos pase lo que pase.

## F-019 · Actualizar el arnés de la 1.7.8 a la 1.10.1

**Cerrada el 2026-11-23** con el OK del humano. Rigor `documental`, `sdd: false`. Rama `feature/F-019-actualizar-arnes`
(`30cfcb4`..), mergeada a `dev`. Revisión APROBADA en la pasada 2 (`review_F-019.md`); informe en `impl_F-019.md`.

**Qué hizo:** `instalar_arnes.ps1 -Modo actualizar` (65 nuevos, 27 genéricos con backup en
`%LOCALAPPDATA%/arnes-base/backups/sigrid-api/20261120-215907`) y fusión a mano a tres bandas de los seis adaptados
(`CLAUDE.md`, `CHECKPOINTS.md`, `harness/init.sh`, `docs/CONVENTIONS.md`, `docs/referencia/README.md`,
`.claude/settings.json`), conservando todas las personalizaciones de `sigrid-api` (`RAMA_BASE=dev`, reglas duras de
Sigrid, bloque de Ruesma). Fuera el hook `PostToolUse`; ocho estados de flujo, carriles, mutación por muestra en
`critico`, `qa-e2e`, push siempre humano.

**Verificado:** `init.sh` completo en verde, 6188 passed y 47 skipped; `ARNES_SIN_CACHE=1` en verde (reviewer).

**Lecciones:**
- El instalador aplica `tests/**` como `arnes_puro` y pisó en silencio `tests/test_f004_settings.py`, propio (8 tests
  de F-004, entre ellos el de `ruesma_rep` fuera de `ALLOWED_WRITE_DATABASES`). Recuperados en
  `tests/test_f004_settings_concepto_grafico.py`. En una actualización, barrer «modificado que no existía en el payload
  anterior».
- `human_review` cuenta como activa: una feature con solo manuales pendientes se aparca fuera mientras otra ocupa el
  hueco.
- `current.md` desactualizado engañó al reviewer (creyó T35 pendiente): el estado se contrasta con `review_*.md` y git.


## F-015 · El modo extendido de `sigrid/albaran` no hereda la cabecera de una proforma y escribe la retención

**Cerrada el 2026-11-23** con el OK del humano. Rigor `critico`, `sdd`. Rama `feature/F-015-albaran-plantilla-y-retencion`,
mergeada a `dev` (código desplegado el 2026-10-24 desde `60db955` en `func-sigridapi-dev-huyke`). Contrato con
albaranes v8.3. Revisión APROBADA en la pasada 2 (`review_F-015.md`); informe en `impl_F-015.md`.

**Qué hace:** la cabecera del modo extendido deja de clonarse. `con` y `dca` se escriben por lista blanca (forma de pago
del contrato; el albarán anterior es solo respaldo, de la serie AC y nunca una proforma; sin él, el `prv`). Si el
contrato tiene retención, una `dcarec` (`ctrrec` → `dcarec`) y `dca.tot` = `totpag` = `totdoc` − retención; `ctrrec`
con `valpor` NULL → 400 `retencion_no_soportada`.

**Verificado:** dry-runs V1-V4 en verde tras el despliegue y grabación V5 `AC26/30670` en la 0404 (`RET5`, neto 25,52,
repetición `idempotente`), en `verificacion_F-015.md`.

**Cerrada sin:** la revisión en la UI ni la anulación de `AC26/30670`: el humano la descarta el 2026-11-23 y el albarán se
queda en Sigrid. T21 (limpieza de las ~60 altas anteriores) descartada el 2026-10-24.

**Lecciones:**
- Una feature que solo espera un trámite manual de otro departamento no debe quedarse un mes en `blocked`: se pregunta
  al humano si el trámite condiciona el cierre.

## F-008 · `POST /api/sigrid/factura`: factura de compra FR o FRGG, alta sin contabilidad

**Cerrada el 2026-11-24** con el OK del humano. Rigor `critico`, `sdd`, spec v3.2 (enmienda 1). Rama
`feature/F-008-registrar-factura`, mergeada a `dev`. Desplegada el 2026-10-31 (`18c8c20`) y la enmienda 1 el 2026-11-09
(`7b7a2e1`). Revisión APROBADA (pasada 3 y, la enmienda, pasada 2), consolidada en `review_F-008.md`.

**Qué hace:** registra una factura de compra FR (con orígenes de mes o a origen, sin origen o mixta) o FRGG, sin
contabilizar: `con`, `dcf`, `dcfpro`, `dcfrec`, `pag`, `consii`, `log` y las marcas de los orígenes, en una transacción,
con `cod` e `ide` bajo applock e idempotencia por `synckey`. Asiento, `regiva` y `regirp` los hace «Contabilizar» en el
escritorio. Llave `SIGRID_FACTURA_WRITE_ENABLED`, cerrada. Enmienda 1: la naturaleza sale de la ficha del producto (o
de `_NATURALEZA_FORZADA`) y la FR admite líneas solo con cuenta y analítica.

**Verificado** (`verificacion_F-008.md`): previas P1-P7 y PA-PC sobre datos reales con C0 igual; grabaciones G1
`FR26/11425` y G2 `FRGG26/2772` releídas; `init.sh` en verde (T25).

**Cerrada sin:** V2-V4, V6 y V7 en el escritorio ni G1 nueva, por decisión del humano. Las dos facturas siguen en
Sigrid con sus pagos en PDT a 2026-12-02: el humano pidió anularlas por la API y no se puede (anular borra filas); se
avisa a Financiero.

**Lecciones:**
- Una grabación de prueba en un circuito de pagos deja vencimientos reales: antes de grabar, quién la anula y en qué
  plazo; si no se anula, avisar antes del vencimiento.
- Anular en Sigrid es borrar (M17b de F-009): ninguna limpieza de pruebas cabe en `sql/write`.

## F-025 · IVA por línea en `sigrid/albaran` y líneas de `dcapro` sin herencia de la plantilla

**Cerrada el 2026-11-28** con el OK del humano a la PARADA 2. Rigor `critico`, `sdd`. Rama
`feature/F-025-albaran-iva-por-linea` (worktree aparte, en paralelo con F-020 por decisión del humano), mergeada a `dev`.
**Sin desplegar al cerrar.** APPROVED del reviewer principal (`eecb5bd`, ciclo 2 de 2: el primero solo pidió papeleo e `init.sh`
con `.env`) y del de evidencias (`276d4d4`).

**Qué hace:** `lineas[].iva` opcional con el CÓDIGO del IVA de la empresa de la obra (`iva_no_valido` si no existe o no está
vigente; aviso `iva_distinto_del_contrato` en las vinculadas); `dcapro` sobre una base fija de 71 columnas, sin heredar `med`,
`canmed`, `natide` ni `anexo` de otro documento; sin `iva`, como antes salvo esas columnas; la proforma hereda la base fija sin
admitir `iva`; el clásico y `albaran-directo`, intactos. Contratos: albaranes v8.6 y proformas v1.4, aceptados por sus sesiones.

**Verificado:** `init.sh` en verde (6326 passed, 47 skipped; cobertura 100 % de 50 líneas); mutación 23 evaluados, 18 muertos, 1
hueco cerrado con test (`db74ead`) y 4 equivalentes, más uno fuera de muestra; el reviewer rejuzgó los 18 muertos.
**Equivalentes aceptados por el humano el 2026-11-28** (su OK a la PARADA 2, que los enumeraba): `use_case` :348, :944, :1398,
:1600 y :1788.

**Cerrada sin:** despliegue, V1-V5 (T17-T18) y aviso a albaranes y proformas, que quedan como guion en `current.md`. No se corrige
lo ya grabado (`AC26/34206` y 80 líneas vinculadas en 40 albaranes, D8). Recomendado sin hacer: el `assert` de `_origenes_dcapro`
por un `raise ValueError` (R-e).

**Lecciones:**
- Un worktree nuevo no trae `.env` y `init.sh` lo exige: lo pone el humano antes de la primera revisión.
- Dos pasadas pesadas a la vez tumban los tests de tiempos del arnés (`test_f059_*`): la campaña de mutación solapada con otra
  murió sin evaluar nada. Las campañas, de una en una.
- Los «equivalentes» se atacan buscando la entrada que los distinga (lección de F-020 :213), no releyendo el argumento.

## F-020 · alta de un comparativo con todas sus ofertas (`POST sigrid/comparativo`)

**Cerrada el 2026-11-29** con el OK del humano a la PARADA 2. Rigor `critico`, `sdd`. Rama `feature/F-020-alta-comparativo`
(en paralelo con F-025, que iba en un worktree aparte, por decisión del humano), mergeada a `dev`. **Sin desplegar al cerrar.**
Spec v4 aprobada el 2026-11-26 (D1-D23). APPROVED del reviewer principal (`d4e85b5`, ciclo 2 de 2: el primero pidió CR1.1-CR1.7) y
del de evidencias (`547a8cd`, pasada 2: la primera pidió acotar las magnitudes).

**Qué hace:** registra en una sola transacción el comparativo (`con` 46, `com`, `comlin`), sus ofertas (`con` 12, `dco`, `dcopro`,
`comprv`), los `rac` y los `log`, sin firmas. La app manda los datos de negocio (necesidades, ofertas, precios, descuentos, IVA,
totales, estados, serie, fechas, empleado); la API valida formato, existencia, que se pueda registrar, cuadre al céntimo
(`totales_no_cuadran` con `campo`, `esperado` y `diferencia`) y duplicados; reserva `ide` y `cod` bajo applock y copia los datos
maestros. Idempotente por `referencia_externa` (`referencia_en_conflicto` si cambia el contenido). Previa por defecto; llave propia
`SIGRID_COMPARATIVO_WRITE_ENABLED`, cerrada. Importes, precios, totales y cantidades acotados a 10^12 en valor absoluto (R24c,
400). Rechaza empresas en UTE y ofertas en «adjudicada definitiva».

**Verificado:** `init.sh` sin caché en verde, también por el reviewer (6528 passed, 47 skipped; cobertura 100 % de lo cambiado).
Mutación, pasada 3 (`--workers 1 --con-seleccion`): 609 generados, 339 candidatos, 204 evaluados, 192 muertos, 11 supervivientes y
1 timeout: 8 cerrados con test (`04a3828`), el timeout muerto a mano y los equivalentes. El reviewer recalculó la muestra, rejuzgó
los 192 muertos y atacó la cota sin conseguir ningún 500.
**Equivalentes aceptados por el humano el 2026-11-29** (su OK a la PARADA 2, que los enumeraba): statements :213 (precisión 60 o 61;
equivalente dentro de la cota y con los 6 decimales de `cantidad`) y :522; use case :402 y :558; models :89 (hoy :95).

**Cerrada sin:** despliegue, T18 (previas sobre obras reales) y T19 (grabación de prueba, solo con autorización expresa), que quedan
como guion en `current.md`. Fuera de alcance: firmas (F-024), contrato (F-021, F-022) y presupuesto (F-023). Recomendado sin hacer:
techo de los enteros de la petición (`ente`, `necesidad`…) y anotar statements :183 como equivalente por invariante.

**Lecciones:**
- Un mutante «equivalente» que depende de la magnitud de la entrada no lo es mientras la entrada no esté acotada: :213 daba 500
  desde ~10^50 EUR. Los equivalentes se atacan buscando la entrada que los distinga, y los importes se acotan en el modelo.
- En esta máquina la campaña solo termina con `--workers 1 --con-seleccion` (con 4 la línea base no acaba; con 2 muere por
  memoria), tarda de 12 a 30 horas y no tiene contador de progreso: no se estima su duración.
- Con 1 worker la campaña muta el propio árbol: ni commits ni ediciones mientras corre.
- El conector de correo no devuelve adjuntos binarios: los ficheros que mandan por correo los guarda el humano en disco.

## F-026 · planificación valorada de la fase 0 (`POST sigrid/planificacion`)

**Cerrada el 2026-12-15** con el OK del humano a la PARADA 2 («ok»). Rigor `critico`, `sdd`. Rama
`feature/F-026-planificacion-valorada`, mergeada a `dev`. **Sin desplegar al cerrar** (lo lanza el humano, con la llave
`SIGRID_PLANIFICACION_WRITE_ENABLED` cerrada). T0 (M116) y T0b (M117) medidos en OBRA PRUEBA 5 (solo lectura). Spec v6 aprobada
el 2026-12-09 (D13 (a), D14 (a), D15 (a), D16 (b), D17 (a)) y v6.1 el mismo día (D13 pasa a (b) `mes_antes_del_inicio`; el
inicio del paquete se calcula sin sus editadas; R21: cada ejemplo dos veces da `sin_cambios`).

- Seis operaciones combinables en una transacción: mover el bloque (solo `plafec`), ampliar por delante, alargar, desplazar un
  paquete (capítulo o conjunto de partidas) o una partida, y editar el reparto en % o importe del mes. Previa por defecto.
- Revisión: ciclo 1 de CHANGES_REQUESTED (T23-T27) y re-revisión APPROVED (`progress/review_F-026_ciclo1_codigo.md`,
  `149ca88`; documentación en `review_F-026_ciclo1_docs.md`). Evidencias de la campaña APPROVED
  (`progress/review_F-026_evidencias_T17.md`; O1 corregida por el líder en `66a43c6`/`cff0667`; O2, automejora de C4 bis, propuesta).
- Mutación (T17): 660 generados, 194 evaluados, 187 muertos y 7 equivalentes **aceptados por escrito por el humano el 2026-12-15**
  (statements :303, :364, :632, :679, :863; modelos :204, :205). La campaña corrió con `PYTEST_ADDOPTS` filtrando a
  `test_f026_*` porque con la suite entera la línea base caía por tests de tiempos del arnés con la máquina cargada.
- `init.sh` de cierre en verde sobre `07dfe62`: 7193 passed, 47 skipped; cobertura 100 % (976/976).
- `azure-apps/sigrid_api.md` §8.13: `0acccac`, `4a238a5`, `646c5b8`, ya en `origin/main`.
- **Pendiente tras desplegar (humano):** T19 (previas en una obra planificada real, p. ej. la 0726) y T20 (una grabación
  autorizada en OBRA PRUEBA 5, que se queda en abril de 2026 con 9 periodos por decisión del humano del 2026-12-15). Comandos en
  `specs/F-026-planificacion-valorada/verificacion_manual.md`.

**Decisiones y desviaciones del implementer (justificadas):**
- `.env.example` no existe en el repositorio (F-020 tampoco lo tiene): los ajustes nuevos van en `config/settings.py` y
  `local.settings.sample.json`; no se crea el fichero.
- `hora_local_de_madrid` se importa de `concepto_grafico_statements`, donde está definida (`albaran_compra_statements`, que cita
  design §2, solo la reexporta).
- Paso 4 (paquetes): los `0` finales más allá de N se quitan con la N vigente en el paso 4 (antes de alargar), como da el ejemplo D
  y dice R11g («Tras desplazar»); la tabla de §7 lo pinta en el paso 5: se lee igual.
- R7 cuenta solo las partidas nombradas (en `partidas` y en las listas de los paquetes); un capítulo no cuenta.
- Los miembros de un paquete son todas sus partidas resueltas con fila; solo se desplazan las que tienen reparto. Ninguna cuenta
  como «no enviada». `filas_desplazadas` = filas no editadas cuyo texto cambia; `partidas_cambiadas` / `_sin_cambios`, solo las
  editadas. Lo no numérico de una cadena cuenta como reparto (no se toca a ciegas).
- Vaciar (`meses` vacío o a 0) no da `reparto_no_suma_total`. R16 se evalúa solo en los meses enviados dentro de 1..N.
- `paquetes n` del `log` cuenta los paquetes que se movieron (d ≠ 0).
- v6.1: con `mover`, «un mes editado» es un mes con `valor` ≠ 0 (el mismo criterio que R11 y R11d); un `nuevo_inicio` antes del
  nuevo inicio rechaza aunque el paquete no tenga reparto. El rechazo vale aunque `mover` no mueva (mismo mes).
- `sin_cambios` también vale con `commit: true` (no abre transacción); si aparece dentro, una excepción interna hace ROLLBACK
  sin `log` y responde `sin_cambios`.
- Relectura del `log` (R25), sus 14 columnas (ciclo 1): enteros como `int` (un no entero se deja tal cual) y textos sin espacios de cola (una columna `char` los rellena; `hor` puede
  llegar como `Decimal`); `planif` y la cabecera, letra a letra. Si no, una relectura exacta revertiría siempre en producción.
- Los mensajes de error no repiten `usu`, `cod_obra` ni `database` (R27); el 500 de la ruta solo lleva el tipo (R28).
- `planificacion_modificada` también si cambia el conjunto de filas de un paquete o de una editada (una partida gana o pierde fila).

---

## F-013 · `sql/read` aplica `timeout_seconds` como tope de la consulta, no solo del login

**Cerrada el 2026-12-23**, tras la nocturna del datamart en verde (condición del humano del 2026-12-17). Rigor `critico`, `sdd`.
Rama `feature/F-013-sql-read-timeout`. Spec aprobada el 2026-12-16 (techo 230 s).

- Reviewer: ciclo 1 RECHAZADA (CR1 test de R6, CR2 papeleo) y ciclo 2 **APROBADA** (`progress/review_F-013.md`). Mutación 6/6
  muertos (`progress/mutacion_F-013.md`). `init.sh` en verde (7256 passed). OK del humano a la PARADA 2 el 2026-12-17, merge en
  `dev` (`a2ffe84`) y despliegue por el humano ese día.
- T12: 504 `QueryTimeoutError` con `timeout_seconds` 1, cortada en 1130 ms en el servidor. T13: §8.1 responde igual y la
  nocturna del 2026-12-22 al 23 sale entera en verde, sin timeouts ni 5xx y con 3,9 s como petición más lenta
  (`progress/verificacion_F-013.md`).
- Aviso del 504 a mcp-sigrid enviado a Fermín el 2026-12-17.

---

## F-023 · `POST /api/sigrid/presupuesto`: presupuesto de la fase 0 de una obra

**Cerrada el 2026-12-26.** Rigor `critico`, spec v5. El líder preguntó si la cerraba avisando de que las pruebas manuales
pendientes quedarían aplazadas, y el humano contestó «Ok».

- **Qué hace:** crea y edita capítulos y partidas de la fase 0 y sus filas de COSTE, CERTIFICACIÓN y VENTA, con medición y
  descomposición; previa por defecto y llave propia (`SIGRID_PRESUPUESTO_WRITE_ENABLED`, cerrada).
- **Verificado:** `init.sh` completo a `613f9d2` (8199 passed, cobertura 99,8 %), reviewer APROBADO en la pasada 3, campaña de
  285 mutantes con 62 supervivientes: 39 cerrados con tests, 1 código muerto quitado y 22 equivalentes aceptados por el humano.
- **Desplegada el 2026-12-24.** Una grabación autorizada en OBRA PRUEBA 5 (capítulo 435610, partida 435611), releída por la API.
- **Aplazado, sin hacer:** T0, el resto de T22 y T23, y la comprobación en el escritorio. Ver `progress/verificacion_F-023.md`.
- **Consecuencia:** F-037 (naturaleza vacía) sale del hallazgo H1 de su análisis de mutación.
