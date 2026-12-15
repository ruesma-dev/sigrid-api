<!-- progress/current.md -->
# Trabajo en curso

Limpiado el 2026-11-23: las secciones de features cerradas están en `history.md`. Por decisión del humano
(2026-11-23), **los documentos de prueba que siguen en Sigrid ya no se persiguen**: `AC26/30670` (F-015),
`PROF26/01360` (F-007), `PROF26/01386` y `PROF26/01387` (F-016), `FR26/11425` y `FRGG26/2772` (F-008, con el aviso de
abajo), el parte `RS26.09/0439` (F-006) y el adjunto `202609060933388219.prueba` (F-004). Nadie los anula ni los borra
desde aquí.

## F-026: spec v6.1 aprobada (2026-12-09), `human_review`: T17 cerrada, falta la PARADA 2 del humano

Rama `feature/F-026-planificacion-valorada`. T0 (M116) y T0b (M117) medidos en OBRA PRUEBA 5. Spec **v6 aprobada por el humano
el 2026-12-09** (`progress/spec_F-026_v6.md`): D13 (a), D14 (a), D15 (a), D16 (b), D17 (a). Implementer: T1-T16 y T18, un
commit por tarea (`progress/impl_F-026.md`); `azure-apps` en el commit `0acccac` (sin push).

- **Spec v6.1 (2026-12-09, aprobada por el humano):** la revisión reprodujo que los ejemplos E y G rompían R21. D13 pasa a (b)
  `mes_antes_del_inicio` y el inicio del paquete se calcula sin sus editadas; criterio nuevo de R21 (cada ejemplo dos veces da
  `sin_cambios`); O1-O4 y el criterio de `features.json` resueltos. Tareas nuevas T23-T27 (código); resumen en
  `progress/spec_F-026_v6.md` §v6.1.

- **Ciclo 1 (implementer, 2026-12-09):** T23 (`mes_antes_del_inicio`), T24 (S sin las editadas), T25 (cada ejemplo dos veces da
  `sin_cambios`, con fase RED contra v6), T26 (O3 cambia código: no enviadas solo `tip` 1; R26 con el contrato entero) y T27
  (`azure-apps` `4a238a5`: §8.13 con los 8 avisos, límites de formato, ejemplos con `cabecera`, v6.1; `S-PRE-PLANIF-ESCRIBIR`
  enlaza §8.13). Escritura H1-H2: la relectura del `log` ve sus 14 columnas y no trunca. `verificacion_manual.md` sin `jq`, con
  E y G en T19 y la restauración de T20 con lectura, ensayo (tope 1) y grabación. Detalle: `progress/impl_F-026.md` «Ciclo 1».
- **Pasada de campaña (T17, 2026-12-15):** de los 25 supervivientes, 18 eran huecos reales y mueren con
  `tests/test_f026_mutacion.py`; 7 son equivalentes medidos (`progress/mutacion_F-026_diferencial.py`), **aceptados por escrito
  por el humano el 2026-12-15** («ok acepto», nivel crítico): statements :303, :364, :632, :679, :863 y modelos :204, :205. Ningún cambio
  de producción. Detalle: `progress/impl_F-026.md` «Pasada de campaña» y `progress/mutacion_F-026.md`.
- **Revisión de evidencias (2026-12-15):** APPROVED (`progress/review_F-026_evidencias_T17.md`); su O1 (la entrada 13 citaba
  otro test) la corrigió el líder con el RED reproducido (`66a43c6`, `cff0667`). O2, propuesta de automejora de C4 bis, sin aplicar.
- **Siguiente:** PARADA 2 (OK del humano para integrar y desplegar) y, tras desplegar, T19 y
  T20 (humano; comandos en `specs/F-026-planificacion-valorada/verificacion_manual.md`).
- **Push (humano):** `azure-apps` `main` va 6 por delante de `origin/main`: `0acccac` y `4a238a5` de F-026 y cuatro de otros
  proyectos (F-089 de `partes`, F-070 de `postventa`): el push los sube todos.
- `bash harness/init.sh` dio rojo el 2026-12-09 por `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (tiempos del arnés con la
  máquina cargada), una vez al empezar.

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

## F-020 cerrada (2026-11-29) y desplegada: falta T19 (grabación de prueba)

**Estado (2026-11-29): `done`, con el OK del humano a la PARADA 2** («ok», 2026-11-29), que **acepta los cinco equivalentes** de la
campaña: statements :213 (dentro de la cota de 10^12 y con los 6 decimales de `cantidad`) y :522; use case :402 y :558; models :89
(hoy :95). Detalle en `progress/review_F-020.md` y `progress/mutacion_F-020.md`. APPROVED del reviewer principal (`d4e85b5`) y del
de evidencias (`547a8cd`). Rama `feature/F-020-alta-comparativo`, mergeada a `dev` junto con F-025 (ya desplegada); **sin desplegar** (lo lanza el humano, desde
`dev`, con la llave `SIGRID_COMPARATIVO_WRITE_ENABLED` cerrada). Spec v4 aprobada el 2026-11-26 (D1-D23 en `design.md` §10).

- **Subida y desplegada por el humano el 2026-11-29** (`dev` `633c38a`). En Azure, `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA=["CMP-"]`
  (OK del humano); la llave `SIGRID_COMPARATIVO_WRITE_ENABLED` no existe (cerrada). **T18 hecha y correcta** (previas A-E en
  `progress/verificacion_F-020.md`).
- **Falta T19:** la grabación de prueba, **autorizada por el humano el 2026-11-29** para la obra 0404 con el cuerpo de
  `verificacion_F-020.md` §3 (previa ya hecha, `0404.0_0013`). Sin grabar: el guion la pide fuera de horas de oficina. Después,
  revisión y anulación en el escritorio (humano) y marcar T19 en `tasks.md`.
- **Recomendado sin hacer** (no bloqueaba): los enteros de la petición (`ente`, `necesidad`…) no tienen techo y no se sabe si un
  valor disparatado daría 500 contra SQL Server (no comprobable sin escribir): endurecimiento aparte. Statements :183 es un sexto
  equivalente por invariante (necesidad >= 1), matado con un test del ayudante privado: anotarlo así.
- `azure-apps/sigrid_api.md`: commits `19062db`, `96f023e` y `f197953`, ya en `origin/main`.
- **F-024** (lanzar las firmas desde la app, `pending`): exploración en `progress/explore_F-024.md` (M99-M107). Correo con diez
  preguntas a quien administra Sigrid enviado el 2026-11-26 y **contestado el 2026-11-27** (resumen al final de ese fichero): la
  spec ya puede escribirse cuando el humano la comprometa. Falta analizar el script `Comp_Docs.xjs` que adjuntó: el conector no lo
  lee y el humano tiene que guardarlo en disco, fuera de todo repositorio.

## F-025 cerrada (2026-11-28) y desplegada: falta anular `AC26/34402` y el aviso a albaranes y proformas

**Estado (2026-11-28): `done`, con el OK del humano a la PARADA 2** («ok», 2026-11-28), que **acepta los cinco equivalentes** de la
campaña (`use_case` :348, :944, :1398, :1600 y el extra :1788; `progress/review_F-025.md`). APPROVED del reviewer principal
(`eecb5bd`) y del de evidencias (`276d4d4`). Mergeada a `dev` (`69776e9`), subida y **desplegada por el humano el 2026-11-28**.
**T17 hecha:** V0-V4 bien (`progress/verificacion_F-025.md`). **V5 grabada el 2026-11-29** con autorización expresa: albarán de
prueba `AC26/34402` (obra 0404, 1,21), releído e idempotente. Falta de **T18**: que el humano lo mire y lo **anule** en el
escritorio, la relectura de que no queda nada y el aviso a albaranes y proformas. Worktree `C:\Users\pgris\PycharmProjects\sigrid-api-F-025`, rama
`feature/F-025-albaran-iva-por-linea` (desde `dev`), sin push. Spec aprobada por el humano el 2026-11-26 (D1-D10, todas (a)).
T0-T16 y T19 hechas, un commit por tarea (`progress/impl_F-025.md`); los CR1-CR3 del ciclo 1, hechos.

- **T12 (2026-11-28, 08:03-11:17):** `python -m harness.mutacion --feature F-025 --rama feature/F-025-albaran-iva-por-linea
  --workers 1 --con-seleccion --timeout 3600`, con la máquina sin otra campaña (26,8 GB libres): 58 generados → 23 evaluados
  (uno por línea), **18 muertos, 5 supervivientes, 0 timeouts**, 10870,8 s. Selección degradada a suite entera (el mapa bajo
  coverage salió en rojo). Supervivientes medidos a mano: 1 hueco real cerrado con test (`db74ead`), 4 equivalentes
  demostrados; más 3 mutantes extra que pedía la revisión (2 muertos, 1 equivalente). Sin cambios de producción. Detalle en
  `progress/mutacion_F-025.md`.
- Antecedente: la primera campaña (2026-11-27, con la de F-020 a la vez) murió sin evaluar nada porque la línea base cayó en
  `test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar` (tiempos del arnés); el líder la relanzó con la máquina libre.
- Falta: T18 (V5 y el aviso a albaranes y proformas). Recomendado sin
  hacer (R-e): cambiar el `assert` de `_origenes_dcapro` por un `raise ValueError`.
- `azure-apps`: commit `00c171b` (`sigrid_api.md`), ya en `origin/main` (comprobado el 2026-11-28).

**Verificaciones MANUAL** (comandos literales en `specs/F-025-albaran-iva-por-linea/verificacion_manual.md`; V1-V4 hechas el
2026-11-28, queda V5):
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

Activa: **F-026** (`in_review`, ciclo 1 de CHANGES_REQUESTED hecho; re-revisión en curso). En `pending`: F-024 (firmas del comparativo), F-021 (contrato con PDF), F-022 (estado
del contrato), F-023 (presupuesto, valorada y master), y F-001, F-013, F-014 y F-017. Comprometer cualquiera es decisión del humano.

## Serie de albaranes de compra: asientos de enero con código antiguo (fuera de feature)

El 23-01-2026 la numeración de `AC26/` saltó al 34 mil por un código tecleado mal; los 231 albaranes se recodificaron el 26-01
al tramo `AC26/00862`-`01099`, pero **133 asientos** (`con.tip` 20, con sus `apu` y `apa`) conservaron el código antiguo. La
numeración normal ha llegado a ese tramo y los albaranes nuevos con código repetido no se contabilizan (deducido del patrón; el
mensaje de Sigrid no se ha visto). El enlace albarán-asiento va por identificador (`rac`) y está bien: solo sobra el nombre.

- **2026-11-30, con orden expresa del humano:** renombrado por `sql/write` el asiento `ide` 2682448 de `AC26/34449` a
  `AC26/00864` (el código actual de su albarán, `ide` 2682075). Ensayo previo con tope de 1 fila (ROLLBACK, 4 filas) y grabación
  con tope 4: `con` 1, `apu` 2 (`ide` 2108316 y 2108317), `apa` 1 (`ide` 694750). Releído: solo cambió `cod` en esas cuatro filas.
  Para deshacerlo, los mismos tres `UPDATE` con los códigos al revés.
- **Confirmado el 2026-11-30 (19:16):** Administración contabilizó desde el escritorio el albarán nuevo `AC26/34449`
  (`ide` 2882983), que ya tiene su asiento (`ide` 2883749) con ese mismo código. El bloqueo era el código de asiento repetido.
- **Registro de sucesos (`log`), prueba del 2026-11-30 con orden expresa del humano:** enlaza por código, no por identificador,
  y las anotaciones de enero seguían bajo `AC26/34449`. Por `sql/write` se cambió solo `cod` en cinco filas (`ide` 7873104,
  7873110 y 7874354 a `AC26/00864`; 7872918 y 7872922 a `AC25/34449`). El texto (`tex`) no se tocó.
- **Lote completo, 2026-11-30, con orden expresa del humano («lánzalo»):**
  - **Asientos:** los 132 restantes renombrados al código actual de su albarán en un lote de tres `UPDATE … FROM … JOIN (VALUES …)`
    con `WHERE` explícito (el guardia lo exige): `apa` 145, `apu` 265, `con` 132 = **542 filas**. Ensayo previo con tope 1
    (ROLLBACK, 542). Releído: solo cambió `cod`; debe y haber 824.516,00 antes y después; 132 enlaces con el mismo código en
    albarán y asiento; ningún asiento ni apunte de enero con código del tramo. Copia de antes y equivalencias, fuera del
    repositorio: `C:/Users/pgris/Documents/AC26_renombrado_asientos_enero_2026-11-30.json`.
  - **Registro:** 564 anotaciones del 23 al 26 de enero pasadas al código actual de su albarán (562 a `AC26/0…`, 2 a `AC25/34447`).
    La pertenencia se reconstruyó siguiendo el registro en orden (altas, cambios de código y bajas) y coincide con los 133
    enlaces `rac`. Los albaranes dados de baja van al último código que tuvieron (`AC26/00926`, `AC26/00862`, `AC26/01099`);
    quedan dos filas bajo `AC26/34577` (alta y baja el mismo día con ese código). Copia:
    `C:/Users/pgris/Documents/AC26_registro_sucesos_enero_2026-11-30.json`.
  - Para deshacer cualquiera de los dos, los mismos cambios al revés con las copias.
- **Contexto:** a las 19:22 del 2026-11-30 Administración forzó un salto de la numeración (`AC26/35000` y `AC26/35001`); las altas
  nuevas salen del `AC26/35002` y el tramo se quedó en `AC26/34558`.
- **Consumos de contrato (`ctrprodes`), 2026-11-30, con orden expresa del humano («hazlo»):** `docdescod` puesto al código actual
  del albarán en **625 filas de 77 albaranes** de enero, con un `UPDATE … FROM … JOIN (VALUES …)` por identificador de albarán y
  código antiguo. Ensayo previo con tope 1 (ROLLBACK, 625). Releído: solo cambió `docdescod`, la suma de cantidades es la misma y
  no queda ningún consumo con código del tramo que no sea del albarán que hoy lo tiene. Copia:
  `C:/Users/pgris/Documents/AC26_consumos_contrato_enero_2026-11-30.json`.
- **Falta:** que Administración contabilice los 50 albaranes nuevos en Comprobado del tramo (otros 42 están en Pendiente) y que
  revise un par de casos en el escritorio; se le ha dejado un correo en borrador al humano para enviárselo. Sin tocar, por no
  chocar con nada: 11 asientos antiguos (2010-2024) con código distinto del de su albarán y 147 consumos con la copia desfasada
  de otros casos (albaranes pasados de 2026 a 2025, proformas).

## Prompt para retomar

> Lee `CLAUDE.md` y `progress/current.md`. F-026 activa (`in_review`, rama `feature/F-026-planificacion-valorada`): ciclo 1
> de CHANGES_REQUESTED hecho (`progress/impl_F-026.md` «Ciclo 1»); re-revisión en curso (`progress/review_F-026_ciclo1_*.md`) y luego T17. F-020 y F-025 están `done`, en `dev` y desplegadas. F-020: T18 bien; falta T19, la
> grabación de prueba en la 0404 (autorizada el 2026-11-29, fuera de horas de oficina; `progress/verificacion_F-020.md` §3).
> F-025: el albarán de prueba `AC26/34402` espera la revisión y la anulación del humano en el escritorio; luego, aviso a albaranes
> y proformas. F-024: falta analizar `Comp_Docs.xjs` (`progress/explore_F-024.md`).
