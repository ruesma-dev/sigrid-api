<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## Feature activa: F-020 · alta de un comparativo con sus ofertas (`in_review`: CR2 y campaña hechos, 2026-11-29)

Spec **v4 aprobada por el humano el 2026-11-26** (`specs/F-020-alta-comparativo/`, D1-D23 decididas en `design.md` §10). Rama
`feature/F-020-alta-comparativo`, sin push. Principio del humano: la API registra lo que manda la app, valida formato, existencia,
cuadre y duplicados, y **no calcula ni elige**. Mediciones en `progress/explore_F-020.md` (M78-M98, solo lecturas).

- **Implementer, 2026-11-26:** hechas T0-T14, T16, T17 y T21 (un commit por tarea; informe en `progress/impl_F-020.md`).
  T0 con `progress/esquema_F-020.json` (lo trajo el humano: `dco` = `DCA_COLUMNAS`, `dcopro` 71, `rac` 16). Ninguna
  lectura más contra Sigrid, ninguna escritura ni previa contra lo desplegado.
- `azure-apps/sigrid_api.md` actualizado en commits aparte (sin push); los SHA, en `progress/impl_F-020.md`.
- **Revisión 1 (`progress/review_F-020.md`): CHANGES_REQUESTED.** Aplicados los siete cambios CR1.1-CR1.7, uno por commit
  con su test en rojo antes; detalle en `progress/impl_F-020.md` §«Ciclo de revisión 1». V9 desaparece: el ente es solo
  de la empresa (R20, M116).
- **APPROVED** del reviewer principal sobre `27eea2c` (`d4e85b5`). T15: dos intentos sin veredicto (4 workers, base sin
  terminar; 2 workers, matada por memoria) y dos pasadas con `--workers 1 --con-seleccion --timeout 2400` (detalle en
  `progress/mutacion_F-020.md` y `impl_F-020.md`).
- **Pasada de evidencias (2026-11-28): CHANGES_REQUESTED** (`progress/review_F-020.md`, `aa3095d`; anexo
  `review_F-020_evidencias.md`). Campaña: 196/203 en la pasada 2; el reviewer rejuzgó los 196 muertos y recalculó la muestra: cuadra.
  `ff07820` es código muerto de verdad. Cuatro equivalentes se sostienen (statements :522, use case :402 y :558, models :89) y los
  acepta o no el humano. **Statements :213 NO es equivalente:** con importes desde ~10^50 EUR la ruta da 500 en vez de 400 (el modelo
  no acota magnitudes). **Espera decisión del humano:** (a) acotar o no lanzar, con test RED y campaña repetida, o (b) aceptar la
  limitación por escrito. Es el último ciclo de los dos. Sin `init.sh` del reviewer (campaña de F-025 viva en su worktree).
- **Humano, 2026-11-28: opción (a).** Implementer: cota de 10^12 en el modelo (`ee4b7a2`, R24c, `bad175f`), `sigrid_api.md`
  §8.12 (`azure-apps` `f197953`, sin push), :213 corregido. **Pasada 3 de la campaña** (`788c8da`): 192/204, 11
  supervivientes + 1 timeout, cerrados (8 con test en `04a3828`, timeout muerto a mano); T15 marcada. **Equivalentes que
  acepta o no el humano en la PARADA 2:** statements :213 (dentro de la cota), :522, use case :402 y :558, models :89.
- **Pasada 2 de evidencias (2026-11-29): APPROVED** sobre `7fed69f` (`547a8cd`): `init.sh` del reviewer en verde (6.528 passed),
  campaña recalculada idéntica (609 → 339 → 204), los 192 muertos rejuzgados, ataque a la cota sin ningún 500. **`human_review`:
  PARADA 2 presentada; espera el OK del humano**, que incluye aceptar por escrito los cinco equivalentes (statements :213 dentro
  de la cota y :522; use case :402 y :558; models :89). Recomendados sin hacer: statements :183 es un sexto equivalente por
  invariante; los enteros (`ente`, `necesidad`…) no tienen techo. Los commits de `azure-apps` (`19062db`, `96f023e`, `f197953`)
  ya están en `origin/main`.
- **MANUAL, del humano:** T18 (despliegue con la llave cerrada y previas) y T19 (grabación de prueba, solo con su
  autorización expresa). Comandos y consultas en `specs/F-020-alta-comparativo/verificacion_manual.md` §0-§3.
- **F-024** (lanzar las firmas desde la app, `pending`): exploración en `progress/explore_F-024.md` (M99-M107). Correo con diez
  preguntas a quien administra Sigrid enviado el 2026-11-26 y **contestado el 2026-11-27** (resumen al final de ese fichero): la
  spec ya puede escribirse cuando el humano la comprometa. Falta analizar el script `Comp_Docs.xjs` que adjuntó: el conector no lo
  lee y el humano tiene que guardarlo en disco.

## Avisos abiertos

Las dos facturas de prueba de F-008, `FR26/11425` y `FRGG26/2772`, tienen pagos en PDT a **2026-12-02** (82,84 y 12,1). Lo lleva
negocio (Financiero las anula en el escritorio o bloquea los pagos); desde la API no se puede (anular borra filas).

## Llaves y avisos que esperan al humano

- **F-009** (`sigrid/albaran`): llave `SIGRID_ALBARAN_WRITE_ENABLED=true` desde el 2026-10-07. Queda **T24**, en solo
  lectura cuando F-053 de albaranes esté en real: `prepma` de la primera alta y stock/PMP/`canser` de la primera
  devolución (consultas en `progress/spec_F-009.md` §Manuales). Sin respuesta aún del director de Administración y
  Control de Costes (correo del 2026-10-07) sobre la contabilización de `AC26/28916` (MA9999 → `0404.CDSB37`); la ficha
  de MA9999 tiene naturaleza `MA1501`. Contrato con albaranes §2-§4 congelado: avisar a su sesión antes de tocarlo.
- **F-007 y F-016** (`sigrid/proforma`): `SIGRID_PROFORMA_WRITE_ENABLED` y `SIGRID_PROFORMA_ORIGEN_ENABLED` cerradas.
  Abrirlas es decisión del humano, avisando a `proformas`.
- **F-018**: `albaranes` enciende `ALTA_SIGRID_ENVIAR_DTO` cuando decida.
- **F-006**: `sigrid/partes-reclamacion` abierto (`SIGRID_RECLAMACION_WRITE_ENABLED=true`). Falta dar la function key a
  Posventa (`postventa-incidencias` F-040; contrato en `azure-apps/sigrid_api.md` §8.8).

## Pendiente de decisión del humano

### Del arnés (van a `arnes-base`)

- **El instalador pisa tests propios homónimos** (`tests/**` como `arnes_puro`; F-019 perdió los 8 tests de F-004).
  Encargado en `arnes-base` el 2026-11-23 (`ENCARGO_pendiente_instalador_pisa_tests_propios_homonimos.md`,
  `48a0e7f`).
- **`harness/mutacion_paralela.py`**: supervivientes no reproducibles en F-003, F-004 y F-006 (`exit 5` de pytest
  contado como verde). La 1.10.1 trae `INDETERMINADO` (F-023 de `arnes-base`): comprobar en la próxima campaña si
  queda resuelto.
- **`harness/mutacion.py` no genera mutantes** para `not in`, literales de texto ni argumentos con nombre (F-011).
- **C4 y C5 de `CHECKPOINTS.md` chocan** con las tareas MANUAL posteriores al merge (F-010): propuesta «toda tarea `[x]`
  salvo las MANUAL de despliegue y verificación, que bloquean el `done` pero no el APROBADO».
- **Un test que construye `Settings` real debe aislar el entorno** (lección de F-004 T14c): regla en `CONVENTIONS.md`.
- Menores: `pytest-timeout` para los cuelgues; «Evidencias» con SHA y workers como regla; RM5 pide reproducir uno;
  cada trozo de revisión declara qué checkpoints deja fuera.
- Resuelto en la 1.10.1 (F-019): el hook `PostToolUse` que contaminaba la mutación ya no está.

### De configuración y de la base

- **`sql/read` no aplica `timeout_seconds` como tope de la consulta** (solo el del login): una lectura que el balanceador
  corta a 230 s sigue corriendo en producción. Es **F-013**. Mientras tanto, no relanzar una lectura justo después de un
  corte.
- **El dry-run de dominio lee cualquier base que case con el patrón** y a la que llegue `ro_user`: **F-014**.
- **`ALLOWED_DATABASES` incluye `master`** y ningún consumidor lo necesita.
- **`user_rw` tiene `UPDATE`** sobre `ruesma_rep.dbo.gra`; no se probó `DELETE`.
- El guardia de `ALLOWED_WRITE_DATABASES` vacía **falla abierto** en los casos de uso de dominio; feature propia.
- Las trazas `str(exc)` de las rutas distintas de las de F-012 vuelcan `input` de la petición; sin alta.
- `scripts/verificar_sql_ecosistema.py` copia a mano las listas blancas.
- 19.196 filas documentales sin dueño ni en `gra` ni en `dog` (~2.000/año): Sigrid parece borrar en negocio sin borrar
  en el repositorio.
- **`sigrid-api-v2`** tiene el fallo de cabecera que arregló F-010 (`interface_adapters/http/responses.py:62`): aviso
  para ese repositorio.
- En albaranes, `sigrid_api_contrato_client.py` resuelve por `cod` sin `emp` (8 `cod` repetidos entre empresas, hoy
  inocuo).

## Lo siguiente en el backlog

Activa: F-020. Detrás, en `pending`: F-024 (firmas del comparativo), F-021 (contrato con PDF), F-022 (estado del contrato), F-023
(presupuesto, valorada y master), y F-001, F-013, F-014 y F-017. Comprometer cualquiera es decisión del humano.

## Prompt para retomar

> Lee `CLAUDE.md` y `progress/current.md`. Feature activa: F-020 (`in_progress` tras CHANGES_REQUESTED, ciclo 1; spec v4 aprobada), en la rama
> `feature/F-020-alta-comparativo`. Mira `progress/impl_F-020.md` y `tasks.md` para saber por dónde va el implementer. F-024
> tiene ya la respuesta al correo sobre «Validar comparativo» (`progress/explore_F-024.md`); falta analizar `Comp_Docs.xjs`.
