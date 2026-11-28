<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## Feature activa: F-025 · IVA por línea en `sigrid/albaran` y líneas sin herencia de la plantilla

**Estado (2026-11-28): `in_review`, en la campaña de mutación (T12), tras el APPROVED del reviewer principal (`eecb5bd`).** Worktree `C:\Users\pgris\PycharmProjects\sigrid-api-F-025`, rama
`feature/F-025-albaran-iva-por-linea` (desde `dev`), sin push. Spec aprobada por el humano el 2026-11-26 (D1-D10, todas (a)).
T0-T11, T13-T15 y T19 hechas, un commit por tarea (`progress/impl_F-025.md`). El reviewer principal dio CHANGES_REQUESTED
(`progress/review_F-025.md`) **sin pedir cambios de código, tests, spec ni contratos**; los tres CR, hechos: CR1 (este fichero, el
líder), CR2 («Evidencias» de `impl_F-025.md` con los números reales, más los recomendados R-a y R-b) y CR3 (`init.sh` en verde).

- **Bloqueo de T12 levantado (2026-11-28, 08:05, decisión del líder):** se relanza la misma orden, sin tocar configuración, con
  la campaña de F-020 terminada y la máquina libre. Si la línea base vuelve a caer, `blocked` y decide el humano.
- **Bloqueo de T12 (2026-11-27, implementer):** `python -m harness.mutacion --feature F-025 --rama
  feature/F-025-albaran-iva-por-linea --workers 1 --con-seleccion --timeout 3600`, lanzada a las 10:48:51 con 31,6 GB libres
  de 63,5 GB y la campaña de F-020 en serie en el árbol principal; murió a las 13:19:03 (exit 3, ~2 h 30 min) sin evaluar
  ningún mutante ni escribir informe. Mensaje literal:
  `[base] mapa de `.`: SIN selección de tests, se juzga todo con la suite entera — la suite bajo coverage no salió verde (código 1)`
  / `LÍNEA BASE EN ROJO en .: la suite falla SIN mutar nada.` / `Campaña abortada sin escribir informe: sobre una base roja TODO
  mutante saldría «muerto» y el cero de supervivientes sería falso.` / `Tests que fallan sin mutar:` /
  `- tests/test_f059_ejecucion.py::test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar["C:/Users/pgris/PycharmProjects/sigrid-api/.venv/Scripts/python.exe"`.
  Es el test de tiempos del arnés que ya cayó con carga en la revisión del 2026-11-26 (no es código de F-025). `--restaurar`:
  «No hay centinela: no quedó ningún mutante aplicado»; `git status` limpio. Sin segunda variante: decide el líder o el humano.
- **CR3:** con el `.env` que puso el humano (2026-11-27), `ARNES_SIN_CACHE=1 bash harness/init.sh` en verde (09:21-10:00, con la
  campaña de F-020 corriendo en serie en el árbol principal): 6325 passed, 47 skipped, 2230,82 s; cobertura 100 % de 50 líneas;
  ningún `test_f059_*` caído. En la del reviewer (2026-11-26) cayeron tests de tiempos del arnés, que pasan sueltos y sin carga.
- Después: T12 (campaña de mutación, tras el APPROVED), reviewer de evidencias, PARADA 2, y T17-T18 tras el despliegue.
- `azure-apps`: commit `00c171b` (`sigrid_api.md`), sin push, encima de los de F-020 también sin subir.
- En el árbol principal (`sigrid-api`, rama `feature/F-020-alta-comparativo`) va en paralelo la F-020, por decisión del humano.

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
- **proformas**: v1.4 **aceptada formalmente** (confirmada por el humano en su sesión el 2026-11-27); antes, acuse técnico, sin dependencias (no leen `med`, `canmed`, `natide` ni `anexo`; avisos como conjunto
  abierto; no mandan `iva`; solo usan la previa). Piden aviso si cambia `importe_mes_no_cuadra` (R19): la v1.4 no lo toca.
- Pendiente con las dos: avisarles cuando F-025 esté desplegada (T18).

## Llaves y avisos que esperan al humano

- **Facturas de prueba de F-008** (`FR26/11425` y `FRGG26/2772`): pagos en PDT a **2026-12-02** (82,84 y 12,1). Lo lleva
  negocio: Financiero las anula en el escritorio o bloquea los pagos; desde la API no se puede (anular borra filas).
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

Activa en esta rama: F-025 (prioridad 1). En `pending`: F-001 (calentamiento), F-013 (tope real de `sql/read`), F-014 (dry-run de
dominio) y F-017 (partidas con código repetido en `sigrid/proforma`). Las F-020 a F-024 (comparativos, contrato, presupuesto y
firmas) están dadas de alta en la rama `feature/F-020-alta-comparativo` y entran en `dev` con su merge.

## Prompt para retomar

> Lee `CLAUDE.md` y `progress/current.md`. Feature en este worktree: F-025 (`in_review`, en T12, la campaña de mutación,
> relanzada el 2026-11-28 tras el APPROVED del reviewer principal). Si no hay `progress/mutacion_F-025.md`, mira si sigue viva
> (`python -m harness.mutacion --estado`) antes de nada. En el árbol principal va la F-020.
