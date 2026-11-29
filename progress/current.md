<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## F-020 cerrada (2026-11-29): falta desplegar y las verificaciones MANUAL

**Estado (2026-11-29): `done`, con el OK del humano a la PARADA 2** («ok», 2026-11-29), que **acepta los cinco equivalentes** de la
campaña: statements :213 (dentro de la cota de 10^12 y con los 6 decimales de `cantidad`) y :522; use case :402 y :558; models :89
(hoy :95). Detalle en `progress/review_F-020.md` y `progress/mutacion_F-020.md`. APPROVED del reviewer principal (`d4e85b5`) y del
de evidencias (`547a8cd`). Rama `feature/F-020-alta-comparativo`, mergeada a `dev`; **sin desplegar** (lo lanza el humano, desde
`dev`, con la llave `SIGRID_COMPARATIVO_WRITE_ENABLED` cerrada). Spec v4 aprobada el 2026-11-26 (D1-D23 en `design.md` §10).

- **Falta, MANUAL:** push y despliegue (humano); **T18** (previas sobre obras reales, sin escribir, las lanza el líder) y **T19**
  (una grabación de prueba, solo con autorización expresa del humano; el comparativo de prueba se anula en el escritorio).
  Comandos y consultas en `specs/F-020-alta-comparativo/verificacion_manual.md` §0-§3; resultado en
  `progress/verificacion_F-020.md`.
- **Recomendado sin hacer** (no bloqueaba): los enteros de la petición (`ente`, `necesidad`…) no tienen techo y no se sabe si un
  valor disparatado daría 500 contra SQL Server (no comprobable sin escribir): endurecimiento aparte. Statements :183 es un sexto
  equivalente por invariante (necesidad >= 1), matado con un test del ayudante privado: anotarlo así.
- `azure-apps/sigrid_api.md`: commits `19062db`, `96f023e` y `f197953`, ya en `origin/main`.
- **F-024** (lanzar las firmas desde la app, `pending`): exploración en `progress/explore_F-024.md` (M99-M107). Correo con diez
  preguntas a quien administra Sigrid enviado el 2026-11-26 y **contestado el 2026-11-27** (resumen al final de ese fichero): la
  spec ya puede escribirse cuando el humano la comprometa. Falta analizar el script `Comp_Docs.xjs` que adjuntó: el conector no lo
  lee y el humano tiene que guardarlo en disco, fuera de todo repositorio.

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

Ninguna activa (F-020 cerrada el 2026-11-29). En `pending`: F-024 (firmas del comparativo), F-021 (contrato con PDF), F-022 (estado
del contrato), F-023 (presupuesto, valorada y master), y F-001, F-013, F-014 y F-017. Comprometer cualquiera es decisión del humano.

## Prompt para retomar

> Lee `CLAUDE.md` y `progress/current.md`. F-020 está `done` y mergeada a `dev`, sin desplegar: faltan el push y el despliegue del
> humano (llave cerrada), T18 (previas) y T19 (grabación de prueba, solo con autorización expresa). F-024 tiene ya la respuesta al
> correo sobre «Validar comparativo» (`progress/explore_F-024.md`); falta analizar `Comp_Docs.xjs`.
