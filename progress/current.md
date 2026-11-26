<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## Feature activa: F-020 · alta de un comparativo con sus ofertas (`blocked`, 2026-11-26)

Spec **v4 aprobada por el humano el 2026-11-26** (`specs/F-020-alta-comparativo/`, D1-D23 decididas en `design.md` §10). Rama
`feature/F-020-alta-comparativo`, sin push. Principio del humano: la API registra lo que manda la app, valida formato, existencia,
cuadre y duplicados, y **no calcula ni elige**. Mediciones en `progress/explore_F-020.md` (M78-M98, solo lecturas).

- Comparativo en el estado inicial de su serie (CURS o CURSINST); ofertas en PDT, SOL o REB (REB deja además `rac` y `log ope 5`,
  D19); ADEF no se admite en el alta (D20). UTE fuera (D21). Fechas a ±31 días (D22). IVA de línea opcional (D23).
- **Desbloqueada el 2026-11-26:** el humano mandó lanzar la lectura del esquema; salida en `progress/esquema_F-020.json` (307 columnas: `dco` 145, `dcopro` 71, `com` 20, `con` 19, `rac` 16, `log` 14, `comlin` 12, `comprv` 10). Vuelve a `in_progress`.
- **Estuvo bloqueada en T0 (2026-11-26, implementer).** Hechas T1, T2, T4, T5, T8 y T10 (puras, un commit cada una).
  T0 mide el esquema vivo por `sql/read` de la API desplegada, y para eso hace falta la function key de `.env`:
  **el clasificador de permisos denegó leerla**. No se ha rodeado ni se han tomado las columnas del diccionario de
  2024. Sin T0 no se escriben T3 (SQL), T6, T7 ni T9 (listas de `dcopro`, `comlin`, `comprv`, `rac`, fichas de `prv` y
  `ref`). Para desbloquear: o el humano autoriza leer la key para esas lecturas, o lanza él la consulta de
  `progress/impl_F-020.md` («Qué hace falta para desbloquear») y deja la salida en `progress/`. Después, el
  implementer sigue por T3.
- Después: T11-T17 y T21 del implementer; T18-T19 manuales del humano; T20 del reviewer; la grabación de prueba solo
  con autorización expresa.
- **F-024** (lanzar las firmas desde la app, `pending`): exploración en `progress/explore_F-024.md` (M99-M107). Correo con diez
  preguntas a quien administra Sigrid enviado el 2026-11-26; su spec espera la respuesta.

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

> Lee `CLAUDE.md` y `progress/current.md`. Feature activa: F-020 (`in_progress`, spec v4 aprobada), en la rama
> `feature/F-020-alta-comparativo`. Mira `progress/impl_F-020.md` y `tasks.md` para saber por dónde va el implementer. F-024
> espera la respuesta al correo sobre «Validar comparativo».
