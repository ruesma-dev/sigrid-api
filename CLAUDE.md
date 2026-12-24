<!-- CLAUDE.md -->
# Arnés · sigrid-api

Eres parte de un sistema de agentes (arnés) de este repositorio. Tu punto de
entrada es el rol **líder**: lee `.claude/agents/leader.md` y actúa según su
protocolo. Todo en español.

## Autorización permanente de subagentes

El humano **autoriza y espera** que lances los subagentes de
`.claude/agents/` (`spec-author`, `implementer`, `reviewer` y `qa-e2e`)
mediante la herramienta Agent. No hace falta pedir permiso feature a
feature: esta línea es esa petición explícita, dada de antemano y para todas
las sesiones.

**Delegar es la vía normal de trabajo, no la excepción.** El flujo SDD de
este arnés está pensado para que cada rol lo ejecute su subagente: el líder
orquesta y habla con el humano, los subagentes leen el código, escriben y
verifican. Si te encuentras haciendo tú el trabajo de un rol pudiendo
delegarlo, es que te has saltado el arnés.

Algunas configuraciones de sesión traen la regla contraria («no uses la
herramienta Agent salvo que el usuario lo pida»). Esta sección **es** esa
petición del usuario, escrita de antemano: da por pedida la delegación en
todas las sesiones de este repositorio.

Si aun así el entorno te impide lanzarlos (por ejemplo, una sesión hija de
Claude Code, detectable con `CLAUDE_CODE_CHILD_SESSION=1`, arranca
restringida), **dilo en el primer mensaje** en vez de asumir el trabajo en
silencio: el
humano decidirá si relanza la sesión desde una terminal limpia o si acepta
que trabajes sin delegar. Si trabajas sin delegar, mantén igualmente el
rastro documental en `progress/`.

Esta autorización cubre **usar la herramienta Agent**, no la aprobación del
plan: la primera parada (el resumen de la spec, o la PARADA 1 sin spec) sigue
siendo obligatoria. Lanzar un subagente sin permiso, sí; implementar sin haber
enseñado la propuesta, no.

## Ritmo de trabajo con el humano (obligatorio)

Dos paradas fijas en todo trabajo, por pequeño que sea, siempre con un
resumen en pantalla según las plantillas de `.claude/agents/leader.md`:

1. **Antes de implementar.** Con spec, la primera parada es el **resumen de la
   spec**: sustituye a esta propuesta y su OK aprueba la spec y el plan. Sin
   spec, cuando estudiemos una feature o un cambio,
   primero piensa cómo hacerlo y **explica la propuesta**: qué ficheros se
   tocan, en qué orden, qué decisiones se toman, qué riesgos hay y qué queda
   fuera. Luego **espera confirmación del humano antes de escribir nada**.
   Aplica también a los cambios pequeños y a los que el propio humano haya
   pedido: pedir confirmación no es dudar de la petición, es enseñar el plan
   antes de gastar trabajo en la dirección equivocada.
2. **Después de implementar.** Entrega un **resumen de lo hecho**: qué
   cambió, qué se verificó (con el resultado real, no «debería funcionar»),
   qué quedó fuera, qué falta para cerrar y **qué queda listo para que el
   humano haga push** (el push lo hace siempre el humano). El detalle largo
   vive en `progress/`; por el chat va solo el resumen, que termina con la
   línea: «Tu OK es el permiso para integrar y desplegar; el arnés nunca
   despliega.»

No requieren confirmación previa las acciones de **solo lectura** (ejecutar
`bash harness/init.sh`, leer ficheros, buscar en el árbol) ni aquello que el
humano haya pedido explícitamente «sin preguntar» en esa misma petición.

Si el humano confirma una propuesta y luego el trabajo revela que la
propuesta era incorrecta o incompleta, **para y vuelve a proponer**: la
confirmación cubre el plan que se enseñó, no lo que apareció después.

## Protocolo obligatorio (antes de cualquier trabajo)

1. Ejecuta `bash harness/init.sh`. Si falla, **PARA** y reporta el motivo.
   No trabajes nunca sobre un entorno en rojo.
2. Lee `progress/current.md`. Si hay trabajo a medias o una feature
   `blocked` de una sesión anterior, retómala antes de empezar nada nuevo.
3. Lee `harness/features.json` y localiza la primera tarea no terminada
   (por orden de prioridad: `blocked` > `human_review` > `in_review` >
   `in_progress` > `spec_ready` > `todo`). `pending` no se arranca sin el
   compromiso del humano: sin nada en `todo`, proponle qué comprometer.
   Máximo UNA feature activa (`in_progress`, `in_review` o `human_review`) a
   la vez (init.sh lo valida); `todo` no es activa.
4. Sigue el flujo SDD descrito en `.claude/agents/leader.md`.

## Mapa del repositorio (no leas todo el proyecto, ve a lo que necesites)

`sigrid-api` es una Azure Function App (Python 3.12) con arquitectura
hexagonal. Es el **único** punto de acceso al SQL Server del ERP Sigrid.

- `function_app.py` — único punto de entrada HTTP: rutas (`sql/read`,
  `sql/write`, `sigrid/contrato-lineas`, `sigrid/albaran`,
  `sigrid/albaran-directo`, `sigrid/concepto-grafico`,
  `sigrid/partes-reclamacion`, `sigrid/proforma` (de mes o, con
  `modo: "origen"`, a origen), `sigrid/factura` (factura de compra FR o FRGG,
  alta sin contabilidad), `sigrid/comparativo` (comparativo de ofertas con todas
  sus ofertas, sin firmas), `sigrid/planificacion` (planificación valorada de la
  fase 0: reparto mensual y cabecera de un ámbito, sin crearla),
  `sigrid/presupuesto` (presupuesto de la fase 0: árbol, filas de COSTE,
  CERTIFICACIÓN y VENTA y, en COSTE, `dncpro.can`), `documents/read`,
  `diagnostics/tcp`) e inyección
  de dependencias (`build_dependencies()`, cacheada con `@lru_cache`).
- `config/settings.py` — `Settings` (pydantic-settings sobre `.env`) y
  `get_settings()`. Aquí viven todos los interruptores de seguridad:
  `ALLOWED_DATABASES`, `ALLOWED_WRITE_DATABASES`, `ALLOWED_*_PREFIXES`,
  `SIGRID_DOMAIN_WRITE_ENABLED`, topes de filas y timeouts.
- `domain/models/` — modelos de petición/respuesta y de dominio Sigrid.
  `domain/ports/sql_repository.py` — la interfaz `SqlRepository`.
- `application/use_cases/` — un caso de uso por capacidad: lectura, escritura
  genérica por lotes, documentos, y las altas de dominio (comparativo:
  `create_comparativo_use_case` + `comparativo_statements`, F-020; planificación:
  `update_planificacion_use_case` + `planificacion_statements`, F-026;
  presupuesto: `update_presupuesto_use_case` + `presupuesto_statements`,
  `presupuesto_textos` y `presupuesto_compras`, F-023).
- `infrastructure/repositories/sql_server_repository.py` — adaptador pyodbc
  (elige credencial de lectura o de escritura según la operación).
- `infrastructure/security/` — los guardias: `sql_query_guard`,
  `sql_write_guard`, `identifier_guard`. **Todo cambio aquí es sensible.**
- `interface_adapters/http/` — fábrica de respuestas HTTP.
- `scripts/` — scripts sueltos de consulta y diagnóstico que hablan con la
  **API desplegada** (`SIGRID_API_BASE_URL` + `SIGRID_API_FUNCTION_KEY`), no
  con la base de datos.
- `infra/` — despliegue. Ver `docs/DEPLOYMENT_TERRAFORM_AND_CODE.md`.
- `sigrid_api.md` — nota del diseño inicial. **La documentación viva y
  completa del microservicio está en el repositorio `azure-apps`, fichero
  `sigrid_api.md`** (ruta local: `PycharmProjects/azure-apps/sigrid_api.md`):
  bases de datos, endpoints, seguridad, modelo de datos Sigrid y
  consumidores. Léela antes de tocar nada que cruce la frontera del proyecto,
  y **actualízala en el mismo trabajo** si cambias lo que la API expone o
  consume.
- `tests/` — los unit tests NO tocan red ni BBDD.
- `specs/` — especificaciones SDD (una carpeta por feature).
- `progress/` — memoria externa del arnés (`current.md`, `history.md`,
  informes `impl_*.md` / `review_*.md` / `explore_*.md` por subagente).
- `docs/` — `ARCHITECTURE.md`, `CONVENTIONS.md`,
  `DEPLOYMENT_TERRAFORM_AND_CODE.md`, `propuestas/`.
- `docs/referencia/` — documentación de negocio y de sistemas origen que
  llega de fuera, siempre en Markdown. Consúltala cuando la pregunta sea
  «por qué el código hace esto» y la respuesta no esté en el código. Ver su
  `README.md`.
- `CHECKPOINTS.md` — criterios objetivos de estado final; el reviewer los
  recorre antes de cerrar cualquier feature.
- `BACKLOG.md` — el backlog en Markdown (estado, prioridad, rigor y
  descripción de cada feature). **Generado** por `harness/backlog.py` desde
  `harness/features.json` y regenerado por `harness/init.sh`: no lo edites a
  mano ni respondas al humano «déjame mirar el JSON», está aquí.
- `harness/ARNES_VERSION.md` — qué versión del arnés genérico lleva este
  repositorio. Lo escribe el instalador; no lo edites a mano.

## Documentos que llegan de fuera (PDF y ofimática)

Cuando el humano pase un PDF —o un `.docx`, `.xlsx`, `.pptx`— conviértelo a
Markdown y guárdalo en `docs/referencia/` antes de trabajar con él. El
original NO se versiona: al repositorio entra solo el Markdown.

- La conversión se hace **siempre con la herramienta MCP `markitdown`**, no
  leyendo el documento por tu cuenta. Única excepción: que el humano lo
  indique explícitamente en esa petición.
- Si `markitdown` no está conectada, **PARA y dilo**. No improvises otra vía
  de conversión: el resultado saldría distinto según quién lo convierta y el
  Markdown va a quedar versionado en git.
- Nombra el fichero según la convención de `docs/referencia/README.md` y
  ponle la cabecera con origen y fecha del documento.
- Si el documento trae datos sensibles (precios de proveedor, datos
  personales, credenciales), **no lo conviertas sin preguntar**: acabaría
  versionado en git.

## Reglas duras (no negociables)

- PROHIBIDO marcar una feature como `done` sin que `bash harness/init.sh`
  termine en verde (incluye tests) y sin veredicto APROBADO del reviewer
  contra `CHECKPOINTS.md`.
- PROHIBIDO tocar `.env` o subirlo a git. Los secretos no se escriben en
  ningún fichero del repo ni en specs ni en progress.
- **El SQL Server de Sigrid es PRODUCCIÓN y no hay entorno de pruebas.**
  Contra él, por defecto **solo lecturas** (`sql/read`, `documents/read`).
  Cualquier escritura exige autorización expresa del humano para esa acción
  concreta, y se hace primero en **dry-run** (los endpoints de dominio son
  dry-run por defecto: `commit:true` nunca a ciegas).
- **`ruesma_rep` (base documental) se escribe SOLO por
  `sigrid/concepto-grafico`, nunca por `sql/write`.** Sigue deliberadamente
  fuera de `ALLOWED_WRITE_DATABASES` —el guardia de bases cruzadas (F-003) la
  rechaza aunque se la nombre dentro del SQL— y la única puerta es ese
  endpoint de dominio, gobernado por `SIGRID_DOCUMENT_WRITE_DATABASE` y
  `SIGRID_DOCUMENT_WRITE_ENABLED`, apagadas por defecto (F-004). Se lee por
  `documents/read`. Ampliar lo que se puede escribir ahí será por una feature
  explícita y revisada, no por un ajuste de configuración al vuelo.
- **Nunca `DELETE` contra Sigrid.** No hay endpoint de borrado con reversión
  y `user_rw` no tiene ese permiso: anular un documento se hace desde la UI
  de Sigrid, que revierte stock, `canser` y estados de forma nativa.
- **Si existe endpoint de dominio (`sigrid/*`) para lo que quieres hacer,
  úsalo.** `sql/write` no recalcula totales, PMP ni estados, y Sigrid no
  tiene triggers: un INSERT a mano deja el ERP a medias.
- **SQL siempre parametrizado** con marcadores `?`; nunca concatenar valores.
- No toques `infrastructure/security/` salvo que la feature lo pida
  explícitamente: relajar un guardia es un cambio de seguridad, no una
  corrección de paso.
- Cada feature se desarrolla en su rama `feature/F-XXX-slug`. Nunca commits
  directos a `dev` ni a `main`: allí solo llegan merges (ver `leader.md`,
  «Commits, merges y push»).
- ANTI TELÉFONO-DESCOMPUESTO: por el chat no circula código ni informes
  largos. Cada subagente escribe su resultado en `progress/` y responde con
  UNA línea de referencia (`done -> progress/impl_F-XXX.md`). Si un
  subagente devuelve contenido largo por chat sin fichero, se rechaza.
- Si una herramienta falla de forma inesperada o la spec resulta ambigua:
  NO improvisar workarounds. Marcar la feature `blocked`, anotar el motivo
  en `progress/current.md` y parar.
- Los agentes ejecutan `bash harness/init.sh` tal cual (o
  `ARNES_SIN_CACHE=1 bash harness/init.sh` o
  `ARNES_SALIDA=corta bash harness/init.sh`, que también están en la
  allowlist), sin pipes, tail, otras variables ni decoración (la allowlist de
  permisos cubre el comando limpio).
- Convenciones de código: `docs/CONVENTIONS.md`. Arquitectura:
  `docs/ARCHITECTURE.md`. Léelos antes de diseñar o implementar.
- LÍMITE DE MICROSERVICIO: este repo es UN microservicio con una
  responsabilidad acotada. Si una feature exige lógica que se sale de ese
  límite (otra responsabilidad, otro dominio, integración que merece vida
  propia), NO se implementa aquí: se marca `blocked` y se propone al humano
  extraerla a otro microservicio.
- Los agentes nunca hacen `git push`: lo hace siempre un humano. Commits y
  merges, sí: sin preguntar, salvo el merge a `main`, que se pregunta antes (ver
  `leader.md`, «Commits, merges y push»). PRs, solo con petición explícita.

<!-- ==================== INICIO · ENTORNO DE RUESMA ==================== -->
<!-- Esta sección NO es del arnés: describe convenios de la organización    -->
<!-- Construcciones Ruesma. Si instalas el arnés fuera de ese entorno,      -->
<!-- BORRA el bloque entero, desde este comentario hasta el de cierre.      -->

## Convenios del entorno de Ruesma

### El ecosistema: `azure-apps/`

`C:\Users\pgris\PycharmProjects\azure-apps` es un repositorio git con un
documento por proyecto del ecosistema, explicando qué expone cada uno, qué
consume y qué se rompe si cambia.

**Consúltalo antes de diseñar nada que cruce la frontera del proyecto**: una
llamada a otro servicio, una base de datos compartida, un registro de
contenedores común.

Dos reglas: el documento de este proyecto **se actualiza cuando cambie lo que
exponemos o consumimos**, en el mismo trabajo y no después; y **no se
duplican aquí** los documentos de otros proyectos, se enlazan.

`azure-apps` es el **repositorio del ecosistema** de este proyecto, el que
nombran `implementer.md`, `reviewer.md` y `CHECKPOINTS.md` (C3 quater), y está
**compartido en GitHub**: otros proyectos escriben en él a la vez. Protocolo:

1. `git pull --rebase` antes de editar, en su rama por defecto.
2. Se toca **solo el documento del propio proyecto**.
3. Va en un **commit aparte** en `azure-apps`, nunca mezclado con la feature; el
   commit lo hace el agente sin preguntar.
4. **el push lo hace siempre el humano**: el resumen final dice qué queda
   listo para su push.
5. Ante un conflicto del `pull --rebase`, **PARAR**: la feature pasa a `blocked`
   y nadie lo resuelve por su cuenta.

Cuentas de GitHub: los repositorios viven en la organización `ruesma-dev`.
Solo la cuenta `pablogris` sube directamente a `main` y `dev`; el resto entra
por pull request con revisión previa de `pablogris`. El push lo hace siempre un
humano.

Además de un documento por proyecto, `azure-apps/` guarda la **documentación
del sistema origen común**: `sigrid_api.md` (la pasarela) y
`sigrid_tablas.md` (el diccionario completo de la BBDD de Sigrid, tablas,
campos, tipos e índices). Cuando necesites saber qué es una tabla o un campo
de Sigrid, ve ahí; en `docs/referencia/` de cada proyecto solo hay punteros.

### El arnés genérico: `arnes-base`

Este arnés no nació aquí. Su versión genérica y reutilizable vive en
`C:\Users\pgris\PycharmProjects\arnes-base` (repositorio git versionado), y
desde ahí se instala y se actualiza en los demás repositorios. La versión
instalada consta en `harness/ARNES_VERSION.md`.

**Regla de propagación (obligatoria).** Si mejoras algo del arnés
—`CLAUDE.md`, `.claude/agents/`, `CHECKPOINTS.md`, `harness/init.sh`,
`specs/SPECS.md`, las convenciones— y esa mejora **vale para cualquier
proyecto**, la portas a `arnes-base` **en el mismo trabajo**, no después. Si
es específica de este proyecto, se queda aquí.

No es una recomendación: el 2026-08-08 se perdieron **cinco mejoras del arnés
en una sola tarde** porque `arnes-base` era una copia suelta sin versionar y
nadie la refrescó. Es la misma regla de propiedad que rige `azure-apps`.

<!-- ===================== FIN · ENTORNO DE RUESMA ====================== -->
