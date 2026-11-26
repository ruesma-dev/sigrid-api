<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## F-025 · in_progress: T1-T15 hechas (2026-11-26); falta T19 (`init.sh`), luego T16 y T12

**Estado (implementer, 2026-11-26):** T1-T11 y T13-T15 hechas, un commit por tarea (T8 y T9 juntas: T9 no cambió
código), detalle en `progress/impl_F-025.md`. Suites acotadas en verde; **`bash harness/init.sh` y la suite completa
sin lanzar** (la máquina la comparte otro implementer: los lanza T19 cuando el líder lo diga). T12 (mutación) va tras
el APPROVED del reviewer. `azure-apps`: commit `00c171b` (`sigrid_api.md`), **sin push**, encima de los de F-020 y
F-064 también sin subir (`main` 5 por delante de `origin`).

**T19 lanzada (2026-11-26, 21:03-21:34): `bash harness/init.sh` en ROJO por UNA comprobación, `[KO] Falta .env —
copiar de .env.example`** (el worktree no tiene `.env`; por orden del líder no se crea ni se copia). Todo lo demás en
verde: pytest **6325 passed, 47 skipped** en 1794,43 s; `PUERTA COBERTURA` 100,0 % de 50 líneas cambiadas (umbral 90 %,
`critico`; diff desde `73d7529103`, merge-base con `dev`); `PUERTA TAMAÑO` dentro (impl 220/220); `PUERTA CARRIL` N/A;
`CAPA E2E` N/A; ruff, 114 avisos de deuda previa. Decide el líder (T19 sin marcar).

**Verificaciones MANUAL pendientes** (comandos literales en `specs/F-025-albaran-iva-por-linea/verificacion_manual.md`,
tras el despliegue que lanza el humano):
- **V1** (T17, líder): lecturas `sql/read` del catálogo de IVA de la empresa 1 y de `AC26/34206` y `AC26/34110`.
- **V2** (T17): previas sin vincular del proveedor de `AC26/34206`: con `I21` (ivaide 777740, 21 %), sin `iva` (como hoy)
  y con `I99` (`iva_no_valido`).
- **V3** (T17): previas vinculadas del contrato de `AC26/34110`: base fija (`med` vacío, `natide`/`cueide`/`anexo` del
  `ctrpro`) y con `I10` el aviso `iva_distinto_del_contrato`.
- **V4** (T17): previa de proforma de mes de la 0678 con vinculadas con `med`: ninguna con `med`.
- **V5** (T18, humano, con autorización expresa para esa escritura): grabación, `idempotente`, anulación desde la UI y
  lecturas de que no queda nada; luego aviso a albaranes y proformas.


**Acuses de T0 (2026-11-26, recogidos por el líder):**
- **albaranes** acepta la v8.6 sin cambios (aprobada por el humano en su sesión). La traducción tasa → código es suya: 21 % → `I21`
  (proveedor con criterio de caja → `I21RCC`), 10 % → `I10`, 4 % → `i4`, exento → `i0`, inversión del sujeto pasivo → `ISP21`. `iva`
  en toda línea desde el bloque B de su F-128, tras el interruptor `ALTA_SIGRID_ENVIAR_IVA` de sv9 (apagado hasta nuestro aviso de
  despliegue). `iva_no_valido` → `error`; `iva_distinto_del_contrato` → informativo; `producto_sin_historico` sigue en
  `ALTA_SIGRID_AVISOS_BLOQUEANTES`. Sus columnas del contrato las ponen al día ellos al implementar.
- **proformas**: acuse técnico de la v1.4, sin dependencias (no leen `med`, `canmed`, `natide` ni `anexo`; avisos como conjunto
  abierto; no mandan `iva`; solo usan la previa). Piden aviso si cambia `importe_mes_no_cuadra` (R19): la v1.4 no lo toca.
- Pendiente con las dos: avisarles cuando F-025 esté desplegada (T18).

### Nota anterior (T0 hecha, esperando acuses)

Spec aprobada por el humano el 2026-11-26 (D1-D10, todas (a)). **T0 hecha** por el implementer: `contrato_albaranes.md`
v8.6 y `contrato_proformas.md` v1.4, en un commit sin código. Los textos para las sesiones de `albaranes` y `proformas`
están en `progress/impl_F-025.md`. Faltan los acuses, que recoge el líder, antes de T1. Desviación anotada en el
informe: también se tocan §3.4 y §4.1 del de albaranes, por coherencia y sin contenido nuevo.

### Antecedente: spec escrita (2026-11-26)

Spec-author en el worktree `sigrid-api-F-025` (rama `feature/F-025-albaran-iva-por-linea`, desde `dev` `8594515`):
`specs/F-025-albaran-iva-por-linea/` (requirements R1-R26, design, tasks T0-T19) y mediciones M108-M115 en
`progress/explore_F-025.md` (solo lecturas por `sql/read`; una cortada por tiempo y no relanzada, partida en lecturas
pequeñas). Diagnóstico de albaranes **confirmado** en los dos casos. Hallazgo nuevo: las vinculadas también heredan
`natide` y `anexo` de la plantilla (la UI los copia del `ctrpro` en el 100 %).

Decisiones abiertas (design §Decisiones, «Decidido» vacío): **D1** forma del campo (recomendado: código del IVA, como
`sigrid/factura`; por tasa es ambiguo en toda tasa usada), **D2** sin lista blanca de IVA, **D3** aviso
`iva_distinto_del_contrato`, **D4** sin `iva` como hoy, **D5** `dcapro` sobre base fija de 71 columnas, **D6**
`producto_sin_historico` solo en sin vincular sin `iva`, **D7** la proforma lo hereda, **D8** no corregir lo grabado
(`AC26/34206`, 5 líneas al 0 %; 80 líneas vinculadas en 40 albaranes con `med`/`canmed`/`natide`/`anexo` ajenos, una
de ellas el albarán de prueba `AC26/30670`), **D9** respuesta sin claves nuevas, **D10** clásico y `albaran-directo`
intactos. Toca los contratos con albaranes (v8.6) y proformas (v1.4): T0 los escribe y el líder avisa antes de
implementar.

## Sin feature activa

F-008 cerrada el 2026-11-24 (en `history.md`). **Aviso abierto:** las dos facturas de prueba de F-008,
`FR26/11425` y `FRGG26/2772`, tienen pagos en PDT a **2026-12-02** (82,84 y 12,1). Financiero las anula en el escritorio
o bloquea los pagos; desde la API no se puede (anular borra filas).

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

Ninguna feature activa ni en `todo`. En `pending`, por prioridad: F-001 (calentamiento), F-013 (tope real de
`sql/read`), F-014 (dry-run de dominio) y F-017 (partidas con código repetido en `sigrid/proforma`). Comprometer
cualquiera es decisión del humano.

## Prompt para retomar

> Lee `CLAUDE.md` y `progress/current.md`. No hay feature activa. Aviso abierto: los pagos de `FR26/11425` y
> `FRGG26/2772` vencen el 2026-12-02 y los tiene que anular o bloquear Financiero. En `pending`: F-001, F-013, F-014 y
> F-017.
