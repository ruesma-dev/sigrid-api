<!-- progress/impl_F-025.md -->
# F-025 · Informe del implementer

Spec v1 aprobada por el humano el 2026-11-26 (D1-D10, todas (a)). Worktree `sigrid-api-F-025`, rama
`feature/F-025-albaran-iva-por-linea`. Rigor `critico`. **Hecha la T0 (contratos)**. Faltan los acuses de las dos
sesiones, que recoge el líder, y T1-T19.

## T0 · Contratos (sin código)

- `specs/F-009-alta-albaran-compra/contrato_albaranes.md` → **v8.6**: línea de cambios (qué tiene que hacer albaranes,
  seis puntos, y qué no cambia), fila de «Fuentes cruzadas», §2.2 (fila `iva` nueva y destino de `ctrpro_ide`), §2.3
  (vinculada y sin vincular sobre base fija; caso nuevo «Línea con `iva`»), §3.2 (`producto_sin_historico` (D6),
  `iva_de_otro_proveedor` y el aviso nuevo `iva_distinto_del_contrato`), §3.3 (`iva_no_valido`), §4.2 (párrafo v8.6) y
  §4.3 («No elige IVA», «No hereda columnas de otra `dcapro`», «No recibe» corregido).
- `specs/F-007-registrar-proforma/contrato_proformas.md` → **v1.4**: resumen en la cabecera (tres puntos), §2.2 (nota:
  sin `iva`, el IVA sale como en la v1.3), §3 (viñeta v1.4: base fija, línea de contrato con `natide`/`cueide`/`anexo`
  del `ctrpro`, arrastradas igual) y §8 (párrafo v1.4).
- **Fuera de la lista de T0, por coherencia:** en el de albaranes, §3.4 (los 400 sin código de `iva`, junto a los de
  `dto`, igual que en la v8.4) y §4.1 paso 3 (la lectura del catálogo de IVA y `iva_no_valido` en el orden de
  validación). Son el mismo contenido de §2.2 y §3.3, nada nuevo; sin ellos §3.4 y §4.1 quedarían incompletos. §5 (H11,
  H15) **no** se reescribe: la línea de cambios dice que §2.3 los supera.
- Las columnas de albaranes («Origen en albaranes», «F-053») de las filas nuevas van como **propuesta** de sigrid-api,
  marcadas «a rellenar por albaranes» o «propuesta», según la regla «Quién edita qué» del contrato.
- Verificado: tablas Markdown con el mismo número de columnas en cada fila (script de recuento de `|`, sin salida de
  error) y `git show --stat` del commit sin código de producción ni tests.

## Texto para la sesión de `albaranes` (enviar tal cual)

> **sigrid-api F-025 · contrato de albaranes v8.6 (`specs/F-009-alta-albaran-compra/contrato_albaranes.md`).** Viene de
> vuestras F-128 y F-129, y lo ha aprobado el humano el 2026-11-26. Está escrito, pero **todavía no está implementado ni
> desplegado**: os avisaremos cuando lo esté.
>
> **Qué cambia en `POST /api/sigrid/albaran` (modo extendido):**
> 1. **Campo nuevo y opcional `lineas[].iva`** (§2.2), en vinculadas y sin vincular. Es el **código** del IVA (`con.cod`
>    de `tip` 23) **en la empresa de la obra** (`"I21"`, `"I10"`, `"i4"`, `"ISP21"`…), **no la tasa**. Va como texto
>    de 1 a 24 caracteres, sin distinguir mayúsculas ni espacios de cola. Vale cualquier IVA vigente de esa empresa, sin
>    lista de configuración. Manda sobre el `ctrpro` y sobre la plantilla: con `iva`, una sin vincular ya no lee la
>    plantilla, que hoy puede ser una previsión `PREV_` al 0 % (`AC26/34206`). La cuota (`iva_cuota`), `totiva`,
>    `totdoc`, `tot` y la retención se calculan con su tasa, con las reglas de siempre.
> 2. **La tasa no sirve:** en la empresa 1 toda tasa usada la comparten varios códigos vigentes (0,21 → `I21`,
>    `I21NDED`, `I21RCC`; 0,10 → `I10`, `I10NDED`, `IT10`; 0,04 → `i4`, `I4NDED`, `ia4`; 0,00 → 25 códigos, entre ellos
>    `i0`, `ISP21`, `IE21`). **La traducción tasa → código es vuestra**: vuestra regla impreso → pie → defecto da una
>    tasa, y elegir entre dos códigos de la misma tasa es una decisión de negocio. El catálogo se lee por `sql/read`
>    (`dbo.con` `tip` 23 de la empresa + `dbo.iva`, `iva.ide` = `con.ide`, tasa en `iva.iva`, con `?`).
> 3. **Fallo de línea nuevo `iva_no_valido`** (§3.3), dentro de `lineas_no_validas`, también en previa: el código no
>    existe en la empresa de la obra o está de baja.
> 4. **Aviso nuevo `iva_distinto_del_contrato`** (§3.2): vinculada con un `iva` cuyo `ivaide` no es el de su `ctrpro`.
>    Se escribe el pedido y el `ctrpro` no se toca. El mensaje trae el código pedido y el `ivaide` del contrato.
> 5. **Cambia `producto_sin_historico`**, vuestro único aviso bloqueante por defecto (`ALTA_SIGRID_AVISOS_BLOQUEANTES`):
>    sale **solo** en una sin vincular **sin `iva`** cuyo producto no tiene `dcapro` previa en la empresa. **Deja de
>    salir en las vinculadas** y en toda línea con `iva`. Con `iva` tampoco sale `iva_de_otro_proveedor`.
> 6. **Ninguna línea hereda ya columnas de otra `dcapro`** (§2.3, §4.2; sin que mandéis nada). Hoy una vinculada clona
>    la última línea del producto en todo Sigrid (`AC26/34110`: `med`/`canmed` de otra proforma). Desde ahora se
>    construye sobre una base fija con `natide`, `cueide` y `anexo` de su `ctrpro`, como la UI, `med` vacío y `canmed`
>    0. Las sin vincular dejan a su vacío las 12 columnas que heredaban.
>
> **Qué tenéis que hacer:** mandar `iva` en toda línea con vuestra traducción tasa → código; validar antes de llamar,
> porque un número (`0.21`, `21`), un booleano, `""` o más de 24 caracteres dan 400 sin código (§3.4); mapear
> `iva_no_valido`, para el que proponemos `error` si el código sale de vuestra configuración o `no_admitido` si lo
> puede elegir el usuario (sin mapear, el H25 del contrato lo lleva a `error`); mapear `iva_distinto_del_contrato`, para el que
> proponemos informativo; revisar `ALTA_SIGRID_AVISOS_BLOQUEANTES` por el cambio de `producto_sin_historico`; y poner
> al día vuestras columnas del contrato (§2.2 «Origen en albaranes» de `iva`, «F-053» de los códigos nuevos y, si hace
> falta, §2.4).
>
> **Qué NO cambia:** **sin `iva`, todo sigue como hoy**: vinculada, IVA del `ctrpro`; sin vincular, el de la última
> línea del mismo proveedor y producto o, sin ella, de otro (aviso `iva_de_otro_proveedor`). Así, las peticiones que
> tenéis guardadas y reenviáis para un `incierto` siguen valiendo. Tampoco cambian la cabecera de la petición, la
> respuesta (no gana claves: el IVA escrito va en `filas.dcapro[].ivaide` y en `iva_cuota`), `idempotente`, la
> comparación de la previa por `total` de línea (el `total` no depende del IVA), los demás códigos, el modo clásico ni
> `sigrid/albaran-directo`. Lo ya grabado no se corrige desde F-025: son las 5 líneas al 0 % de `AC26/34206` y 80
> vinculadas en 40 albaranes con columnas heredadas, y quién lo corrige desde la UI lo decide el humano.
>
> **Acuse que os pedimos:** que aceptáis la v8.6 o qué cambiaríais; si `iva` se manda en toda línea desde vuestra
> F-128/F-129, y con qué guarda hasta que despleguemos; cómo mapeáis `iva_no_valido` e `iva_distinto_del_contrato`;
> qué hacéis con `producto_sin_historico` en `ALTA_SIGRID_AVISOS_BLOQUEANTES`.

## Texto para la sesión de `proformas` (enviar tal cual)

> **sigrid-api F-025 · contrato de proformas v1.4 (`specs/F-007-registrar-proforma/contrato_proformas.md`).** Lo ha
> aprobado el humano el 2026-11-26. **Todavía no está implementado ni desplegado**: os avisaremos cuando lo esté.
>
> **Qué cambia en `POST /api/sigrid/proforma`** (de mes y a origen, sin interruptor; lo hereda del núcleo de
> `sigrid/albaran`): las líneas de vuestra petición **dejan de heredar columnas de otra `dcapro`** (§3). Una línea de
> contrato se construye sobre una base fija con `natide`, `cueide` y `anexo` de su `ctrpro`, como la UI, `med` vacío y
> `canmed` 0. Hoy copia la última línea del producto, que a menudo es **otra proforma** con su medición desglosada.
> En las líneas de contrato **ya no sale `producto_sin_historico`**. En las líneas nuevas, las columnas que la API no
> pone quedan a su vacío; con producto del contrato siguen tomando `natide`, `cueide` y `caaide` de su plantilla y el
> IVA de su `ctrpro` (F-007 R17).
>
> **Qué tenéis que hacer:** nada en la petición. Si vuestro conjunto de avisos o códigos es cerrado, tened en cuenta
> que `producto_sin_historico` ya no sale en las líneas de contrato. `iva_no_valido` e `iva_distinto_del_contrato`,
> nuevos en `sigrid/albaran`, no pueden salir en la proforma.
>
> **Qué NO cambia:** la petición sigue **sin campo `iva`** (mandarlo da 400 sin código, §2.2). El IVA de cada línea se
> resuelve como hoy. Tampoco cambian los importes, `totales`, `existente`, `idempotente`, `cadena` a origen, las líneas
> arrastradas (copia de su fila en la anterior, F-016 R12), la respuesta (sin claves nuevas; las columnas se ven en
> `filas.dcapro`) ni lo que lee `facturas` (§6). El desglose de la medición sigue siendo cosa de la UI de Sigrid.
>
> **Acuse que os pedimos:** que aceptáis la v1.4, o si alguna parte de vuestro flujo lee `med`, `canmed`, `natide` o
> `anexo` de las líneas registradas o depende de `producto_sin_historico`.

## Pendiente

- Acuses de `albaranes` y `proformas` (los recoge el líder; T0 los exige antes de T1).
- T1-T19. Fase RED y lista cerrada de tests existentes que cambian: en las tareas que los producen.

## Evidencias

T0 no lleva código ni tests: no hay suite, cobertura ni mutación que medir. No se ha ejecutado `bash harness/init.sh`
ni la suite, por orden del líder: otro agente mide en la misma máquina. Esta sección se completa con números reales en
T1-T12 y en la pasada de campaña.
