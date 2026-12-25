<!-- BACKLOG.md -->
# Backlog

**Fichero generado por `harness/backlog.py` a partir de `harness/features.json`. No lo edites a mano**: edita el JSON y vuelve a generarlo (lo hace solo `bash harness/init.sh`).

Resumen: **35 features**, 16 abiertas y 19 terminadas. Por columna: 1 en Review, 0 en Blocked, 0 en In progress, 0 en Spec aprobada, 1 en To do, 14 en Backlog y 19 en Done.

## Review

| # | Feature | La tiene | Prioridad | Rigor | Rama |
|---|---|---|---|---|---|
| F-023 | Endpoint de dominio para escribir el presupuesto de una obra (COSTE, VENTA y CERTIFICACIÓN fase 0), con su medición y descomposición | humano | 3 | critico | `feature/F-023-presupuesto-obra` |

## Blocked

_Ninguna feature bloqueada._

## In progress

_Ninguna feature en implementación._

## Spec aprobada

_Ninguna feature con la spec lista._

## To do

| # | Feature | Prioridad | Rigor | Rama |
|---|---|---|---|---|
| F-037 | sigrid/presupuesto rechaza en la petición una línea de descompuesto con naturaleza vacía | 32 | estandar | `feature/F-037-naturaleza-vacia-presupuesto` |

## Backlog

| # | Feature | Prioridad | Rigor | Rama |
|---|---|---|---|---|
| F-001 | Test de calentamiento: el guardia de escritura rechaza una base no permitida | 1 | estandar | `feature/F-001-calentamiento` |
| F-024 | Endpoint de dominio para lanzar las firmas de un comparativo | 4 | critico | `feature/F-024-lanzar-firmas-comparativo` |
| F-021 | Endpoint de dominio para dar de alta un contrato de compra desde un comparativo, con su PDF | 5 | critico | `feature/F-021-alta-contrato` |
| F-027 | Previa de sql/write: ensayo con ROLLBACK que devuelve las filas afectadas por sentencia | 6 | critico | `feature/F-027-previa-sql-write` |
| F-032 | sql/read: el guardia detecta USE, EXEC y demás palabras vetadas pegadas a un número (1e1USE) | 7 | critico | `feature/F-032-guardia-palabras-pegadas` |
| F-017 | Partidas con el código repetido en la obra: líneas sin contrato de sigrid/proforma | 8 | critico | `feature/F-017-partidas-repetidas` |
| F-014 | Los dry-run de dominio validan la base contra ALLOWED_DATABASES | 9 | critico | `feature/F-014-dry-run-valida-base` |
| F-034 | Las previas de los endpoints de dominio devuelven el nombre del usuario de Sigrid y rechazan los usuarios desactivados | 10 | critico | `feature/F-034-usuario-activo-en-previas` |
| F-035 | sigrid/proforma comprueba el usuario de Sigrid, como el resto de endpoints de escritura | 11 | critico | `feature/F-035-proforma-comprueba-usuario` |
| F-029 | Endpoint de dominio para mover capítulos y partidas del presupuesto de una obra (cambiar padre y posición) | 23 | critico | `feature/F-029-mover-nodos-presupuesto` |
| F-031 | Endpoint de dominio para escribir la planificación de compras de COSTE fase 0 (líneas dncpro de la necesidad de la obra) | 24 | critico | `feature/F-031-planificacion-compras` |
| F-033 | Lectura de dominio de la planificación valorada de una obra: cabecera y reparto por partida, mes a mes | 30 | critico | `feature/F-033-lectura-planificacion` |
| F-036 | Lectura de dominio de los maestros que usa un comparativo: proveedor, producto y forma de pago, con su nombre | 31 | estandar | `feature/F-036-lectura-maestros-comparativo` |
| F-022 | Endpoint de dominio para cambiar el estado de un contrato de compra | 99 | critico | `feature/F-022-estado-contrato` |

## Done

| # | Feature | Cierre | OK humano | Prioridad | Rigor |
|---|---|---|---|---|---|
| F-013 | sql/read aplica timeout_seconds como tope de la consulta, no solo del login | 2026-12-23 | 2026-12-17 | 13 | critico |
| F-026 | Endpoint de dominio para escribir la planificación valorada de una obra (reparto mensual por partida, fase 0) | 2026-12-15 | 2026-12-15 | 1 | critico |
| F-020 | Endpoint de dominio para dar de alta un comparativo con sus ofertas | 2026-11-29 | 2026-11-29 | 17 | critico |
| F-025 | sigrid/albaran: IVA por línea mandado por la app y líneas que no heredan de la plantilla | 2026-11-28 | 2026-11-28 | 1 | critico |
| F-008 | Endpoint de dominio para registrar facturas de compra | 2026-11-24 | 2026-11-24 | 10 | critico |
| F-019 | Actualizar el arnés de la 1.7.8 a la 1.10.1 desde arnes-base | 2026-11-23 | 2026-11-23 | 1 | documental |
| F-015 | El modo extendido de sigrid/albaran no hereda la cabecera de una proforma y escribe la retención del contrato | 2026-11-23 | 2026-11-23 | 15 | critico |
| F-002 | Spike: viabilidad de escribir en la base documental ruesma_rep | sin fecha | sin anotar | 2 | critico |
| F-003 | El guardia de escritura debe validar tambien las bases nombradas dentro del SQL | sin fecha | sin anotar | 3 | critico |
| F-004 | Endpoint de dominio para adjuntar un documento a un concepto de Sigrid | sin fecha | sin anotar | 4 | critico |
| F-005 | concepto-grafico admite documentos sin clase de grafico, como Sigrid en contratos y albaranes | sin fecha | sin anotar | 5 | critico |
| F-006 | Endpoint de dominio para crear partes de reclamación de Posventa, en lote | sin fecha | sin anotar | 6 | critico |
| F-009 | Modo extendido de sigrid/albaran: alta idempotente de albaranes de compra del pipeline (PRE-1 de albaranes F-053) | sin fecha | sin anotar | 7 | critico |
| F-007 | Endpoint de dominio para registrar proformas | sin fecha | sin anotar | 8 | critico |
| F-016 | sigrid/proforma registra también proformas a origen, según indique el jefe de obra | sin fecha | sin anotar | 8 | critico |
| F-018 | Descuento por línea (dto) en el alta de albarán, heredado por sigrid/proforma | sin fecha | sin anotar | 9 | critico |
| F-010 | documents/read: nombres de fichero no ASCII sin 500 y localización de la fila sin ambigüedad | sin fecha | sin anotar | 10 | critico |
| F-011 | documents/read valida database contra ALLOWED_DATABASES y _connect valida el nombre de base para toda la API | sin fecha | sin anotar | 11 | critico |
| F-012 | Los 400 de validación no acaban en 500 cuando el error de pydantic trae una excepción en ctx | sin fecha | sin anotar | 12 | estandar |

## Detalle

### F-001 · Test de calentamiento: el guardia de escritura rechaza una base no permitida

estado **pendiente** · prioridad 1 · rigor `estandar` · SDD no · rama `feature/F-001-calentamiento`

Feature trivial para validar el circuito completo del arnés en este repositorio (rama, acceptance, implementer, reviewer, cierre). Anade un test unitario sobre SqlWriteGuard que fije por escrito la regla que hoy solo vive en configuracion: una peticion de escritura contra una base fuera de ALLOWED_WRITE_DATABASES (p.ej. ruesma_rep) se rechaza.

### F-023 · Endpoint de dominio para escribir el presupuesto de una obra (COSTE, VENTA y CERTIFICACIÓN fase 0), con su medición y descomposición

estado **en revisión humana** · spec aprobada el 2026-12-16 · prioridad 3 · rigor `critico` · SDD sí · rama `feature/F-023-presupuesto-obra`

Alta del 2026-11-24 a petición del humano. Llamantes: Claude y varias apps. Alcance decidido por el humano el 2026-12-16: COSTE (3), VENTA (7) y CERTIFICACIÓN (5), solo fase 0; el master y Oficina técnica quedan fuera; mover nodos es F-029; la planificación de compras de COSTE (alta y edición de líneas dncpro) es F-031 (D20 c). Crea capítulos y partidas en obrparpar (árbol común; la partida nueva lleva filas vacías solo en los ámbitos de trabajo 3, 5 y 7 fase 0 con cabecera abierta, nunca en el master ni en fases > 0), edita resumen, unidad y texto de los existentes, y escribe en obrparpre medición (total o desglosada en med, o borrar o dejar el desglose) y precio (en VENTA y CERTIFICACIÓN el de la app, con aviso si no cuadra; en COSTE el calculado desde dncpro si hay líneas). Descomposición de VENTA y CERTIFICACIÓN (obrparpre.des) entera o línea a línea por posición + huella. Al cambiar la medición en COSTE recalcula dncpro.can (solo esa columna). Común: previa por defecto y commit:true con autorización expresa; llave propia cerrada; una transacción sin DELETE con topes de filas y tiempo; reserva de ide bajo applock; idempotencia por contenido (también de las altas de línea); relectura antes del COMMIT. La spec mide en producción (solo lectura), pasó una revisión independiente (v3) y T0 mide el escritorio en OBRA PRUEBA 5. El 2026-12-01 la valorada (planificación temporal por partida) se separó a F-026.

### F-024 · Endpoint de dominio para lanzar las firmas de un comparativo

estado **pendiente** · prioridad 4 · rigor `critico` · SDD sí · rama `feature/F-024-lanzar-firmas-comparativo`

Alta del 2026-11-26 a petición del humano: Compras lanza las firmas desde su app. Equivale al proceso «Validar comparativo» del escritorio (conpro 1170, programa comp_docs): el comparativo pasa de CURS (1) a VAL (2), o de CURSINST (100) a PROJO (101) en instalaciones, y nace el bloque de firmas en confir (una fila por rol de deffir, con la oferta propuesta y su importe). Medido en F-020 (M87-M90): grabar el estado no basta, un VAL sin bloque de firmas se queda atascado. La spec mide antes en producción (solo lectura) todo lo que escribe ese proceso y pregunta a quien administra Sigrid lo que no se ve leyendo (numeración de idbloque, avisos por correo). UTE fuera de alcance. Común: previa por defecto y commit:true con autorización expresa; llave propia de activación cerrada; una transacción; reserva de ide bajo applock; idempotencia; relectura antes del COMMIT.

### F-021 · Endpoint de dominio para dar de alta un contrato de compra desde un comparativo, con su PDF

estado **pendiente** · prioridad 5 · rigor `critico` · SDD sí · rama `feature/F-021-alta-contrato`

Alta del 2026-11-24 (humano y correo de Fermín del 2026-11-20). Recibe el comparativo (o varios: ~4.000 de 19.322 contratos vienen de más de uno), la oferta adjudicada, las líneas que se contratan, las condiciones básicas (forma de pago y retención, si la hay), el PDF del contrato y una referencia externa. Escribe con (tip 44), ctr y ctrpro, el doble enlace con el comparativo (ctr.comide y comlin.ctride; el completo es comlin.ctride: 151 contratos tienen un comide que no está en comlin) y los totales recalculados como contrato-lineas. El PDF va a ruesma_rep SOLO por la vía documental de F-004 (concepto-grafico), nunca por sql/write. Abierto para la spec: si marca la oferta como adjudicada (dco con con.est 6) en la misma transacción. Depende de F-020. Común: previa por defecto y commit:true con autorización expresa; llave propia de activación cerrada; una transacción; reserva de ide (y cod de serie) bajo applock; idempotencia por referencia_externa; relectura antes del COMMIT. La spec mide antes en producción (solo lectura) qué filas escribe Sigrid al hacerlo desde la UI.

### F-027 · Previa de sql/write: ensayo con ROLLBACK que devuelve las filas afectadas por sentencia

estado **pendiente** · prioridad 6 · rigor `critico` · SDD sí · rama `feature/F-027-previa-sql-write`

Alta del 2026-12-02 a petición del humano. El humano ha decidido que mcp-sigrid admita de momento SQL libre de lectura y de escritura, por perfiles de Entra aparte (sql_lectura, sql_escritura), siempre con previa y confirmación. Hoy sql/write graba sin ensayo, así que la previa no tiene en qué apoyarse. Esta feature añade a sql/write un modo previa (por defecto o con un campo explícito, a decidir en la spec): ejecuta el lote en UNA transacción, devuelve las filas afectadas por sentencia y hace siempre ROLLBACK; la confirmación es la misma petición con commit. Se mantienen el tope max_affected_rows, el WHERE obligatorio, la lista de bases y que user_rw no tiene DELETE. La spec decide además si sql/write registra quién lanza cada sentencia (la persona que llega desde mcp-sigrid) y si se cambia el comportamiento por defecto de sql/write para los clientes actuales. La spec decide también cómo convive un INSERT libre con la reserva de ide y de código de serie de los endpoints de dominio (applocks SIGRID_IDE_<tabla> y SIGRID_SERIE_<tip>, regla S-ESC-RESERVA-IDE de azure-apps/sigrid_conocimiento): hoy sql/write no los toma y un MAX(ide)+1 libre puede chocar con un alta de la API. Cruza frontera: azure-apps/sigrid_api.md y mcp_sigrid.md.

### F-032 · sql/read: el guardia detecta USE, EXEC y demás palabras vetadas pegadas a un número (1e1USE)

estado **pendiente** · prioridad 7 · rigor `critico` · SDD sí · rama `feature/F-032-guardia-palabras-pegadas`

Alta del 2026-12-17 por decisión del humano (opción a) al cargar la clave de sql_read en mcp-sigrid (condición P2 de su F-012). Medido el 2026-12-17: infrastructure/security/sql_query_guard.py:71 busca cada palabra vetada con \b…\b, así que `1e1USE msdb` o `1e1EXEC(...)` pasan el guardia (entre el dígito y la letra no hay frontera de palabra) y SQL Server los ejecuta como dos tokens. ro_user tiene acceso a master, msdb y tempdb además de ruesma y ruesma_rep (HAS_DBACCESS, sys.databases): con USE pegado se lee msdb. mcp-sigrid ya lo bloquea en su filtro (su D7), pero aceptó por escrito (su D9) que su lista no es completa. Cambio de seguridad explícito en infrastructure/security/: la spec decide la regla (frontera que admita un dígito delante; también WAITFOR, comentarios anidados, WHILE/GOTO/DECLARE que mcp-sigrid ya veta) y mide en los consumidores actuales (datamart, albaranes, proformas, mcp-bbdd) que ninguna consulta legítima cae. Aparte, al administrador de SQL Server se le pide quitar msdb a ro_user (opción c, fuera del repo).

### F-017 · Partidas con el código repetido en la obra: líneas sin contrato de sigrid/proforma

estado **pendiente** · prioridad 8 · rigor `critico` · SDD sí · rama `feature/F-017-partidas-repetidas`

Alta del 2026-10-28 por decisión del humano (V8 de F-007, punto 3). Una línea sin contrato de sigrid/proforma con un código de partida que la obra tiene repetido entre sus imputables da 400 partida_ambigua, y la petición no admite paride. Según el humano «no debería haber». Medido el 2026-10-28 (solo lectura): 4 de las 16 obras con PROF26 — 0677 (40.04.01 y 40.04.02, partidas distintas con compras), 0672 (20.02.05), 0692 (CI.6.1-CI.6.7 en los capítulos CI.6 y CI.06) y 0404 (pruebas, presupuesto cargado 5 veces). Las líneas de contrato no se ven afectadas (llevan el paride del ctrpro). La spec decide entre detectarlo y avisar para que se corrija en Sigrid, admitir paride o una regla de desempate, con Administración.

### F-014 · Los dry-run de dominio validan la base contra ALLOWED_DATABASES

estado **pendiente** · prioridad 9 · rigor `critico` · SDD sí · rama `feature/F-014-dry-run-valida-base`

Alta del 2026-10-18 a petición del humano: residual de F-011 (progress/review_F-011_C3.md). En dry-run, sigrid/contrato-lineas, sigrid/albaran clásico y extendido y sigrid/albaran-directo conectan con request.database sin lista blanca (la de escritura solo se mira con commit). Desde F-011 un nombre fuera del patrón se rechaza en _connect, pero una base que case con él y a la que llegue ro_user (p. ej. master) se sigue leyendo con el SQL fijo de esas previas. Cambio de seguridad pequeño que toca a los consumidores de esos endpoints: avisarles antes del despliegue.

### F-034 · Las previas de los endpoints de dominio devuelven el nombre del usuario de Sigrid y rechazan los usuarios desactivados

estado **pendiente** · prioridad 10 · rigor `critico` · SDD sí · rama `feature/F-034-usuario-activo-en-previas`

Alta del 2026-12-23 por decisión del humano, a petición de mcp-sigrid (correo de Fermín del 23-12, punto 4, «sin prisa»). Hoy los endpoints de escritura de dominio comprueban que `usu` existe en dbo.usu, pero no que esté activo, y la previa no devuelve su nombre. mcp-sigrid lo necesita para enseñar a la persona a nombre de quién se grabará. La feature: (1) en la previa y en la grabación de todos los endpoints sigrid/* que reciben `usu`, rechazar el usuario desactivado con un código propio, igual en previa y en commit; (2) devolver en la previa el nombre del usuario. La spec mide en Sigrid qué columna marca la baja de un usuario y recorre los endpoints que reciben `usu`. Fuera: F-035 (proforma). Cruza frontera: azure-apps/sigrid_api.md y aviso a Fermín.

### F-035 · sigrid/proforma comprueba el usuario de Sigrid, como el resto de endpoints de escritura

estado **pendiente** · prioridad 11 · rigor `critico` · SDD sí · rama `feature/F-035-proforma-comprueba-usuario`

Alta del 2026-12-23 por decisión del humano, a petición de mcp-sigrid (correo de Fermín del 23-12, punto 4, «sin prisa»). sigrid/proforma no comprueba hoy el usuario `usu` contra dbo.usu, a diferencia de los demás endpoints de dominio. La feature añade esa comprobación en previa y en commit, con el mismo código de error que el resto (usuario_no_valido) y, si F-034 ya está hecha, también la de usuario desactivado. Cubre la proforma de mes y la de origen. Cruza frontera: azure-apps/sigrid_api.md y aviso a Fermín.

### F-029 · Endpoint de dominio para mover capítulos y partidas del presupuesto de una obra (cambiar padre y posición)

estado **pendiente** · prioridad 23 · rigor `critico` · SDD sí · rama `feature/F-029-mover-nodos-presupuesto`

Alta del 2026-12-16 a petición del humano, al decidir D3 de F-023: F-023 edita resumen, unidad y texto de un nodo existente, pero mover un capítulo o partida (padre, pos) en el árbol común obrparpar se registra como feature aparte. El árbol es común a todos los ámbitos y su ruta decide la categoría CD/CI/CP del datamart: la spec mide qué hace el escritorio al mover y qué lecturas se ven afectadas. Común: previa por defecto y commit:true con autorización expresa; llave propia cerrada; una transacción; idempotencia; relectura antes del COMMIT. Depende de F-023.

### F-031 · Endpoint de dominio para escribir la planificación de compras de COSTE fase 0 (líneas dncpro de la necesidad de la obra)

estado **pendiente** · prioridad 24 · rigor `critico` · SDD sí · rama `feature/F-031-planificacion-compras`

Alta del 2026-12-16 por decisión del humano (D20 (c) de F-023): la descomposición de COSTE es la planificación de compras (dncpro de obr.dncide), salvo Oficina técnica; F-023 la deja fuera y esta feature la escribe: alta, edición y sustitución de líneas (producto, naturaleza, canren, factor, cod2, precio, proveedor), identificadas por dncpro.ide. Parte de lo ya medido en F-023 (PR18-PR19, PR29, revisión independiente: regla de caaide = centro de la obra + sufijo de auxpronat.caagascod; línea comprometida = adjudicada o referenciada desde comlin, dcopro, ctrpro, dcppro, dcapro, dcfpro; quitar líneas solo desde el escritorio, D21 (b)). Necesita su T0 en el escritorio (OBRA PRUEBA 5). Previa por defecto, commit:true con autorización expresa, llave propia, una transacción, idempotencia, relectura antes del COMMIT. Depende de F-023.

### F-033 · Lectura de dominio de la planificación valorada de una obra: cabecera y reparto por partida, mes a mes

estado **pendiente** · prioridad 30 · rigor `critico` · SDD sí · rama `feature/F-033-lectura-planificacion`

Alta del 2026-12-23 por decisión del humano, tras la primera previa de la planificación desde mcp-sigrid (OBRA PRUEBA 5, 2026-12-22). La previa de sigrid/planificacion dice cómo quedará cada partida, pero no cómo estaba; mcp-sigrid propuso (21-12, su opción a) que la previa devolviera también el reparto anterior. El humano lo descarta: la API debe ser lo más agnóstica posible, con la lectura y la escritura separadas. Esta feature añade un endpoint de SOLO LECTURA que, para una obra, una fase y un ámbito (COSTE o VENTA), devuelve la cabecera de la planificación (inicio y número de meses) y el reparto de cada partida mes a mes, en porcentaje acumulado tal como lo guarda Sigrid (obrparpre.planif) y en importe. Solo dato, sin opinión: los acumulados que bajan o que no llegan al 100 % se devuelven tal cual y los detecta quien llama. Sirve para componer el antes y el después de la previa y para la lectura posterior a una grabación; sigrid/planificacion no cambia. La spec decide si devuelve una marca de versión que la escritura pueda exigir (concurrencia) y el nombre de la ruta. Lleva la clave mcp-sigrid y aviso a Fermín. Cruza frontera: azure-apps/sigrid_api.md y mcp_sigrid.md.

### F-036 · Lectura de dominio de los maestros que usa un comparativo: proveedor, producto y forma de pago, con su nombre

estado **pendiente** · prioridad 31 · rigor `estandar` · SDD sí · rama `feature/F-036-lectura-maestros-comparativo`

Alta del 2026-12-23 por decisión del humano, a petición de mcp-sigrid (correo de Fermín del 23-12, punto 4, «sin prisa»). mcp-sigrid pidió que la previa de sigrid/comparativo devolviera los nombres que resuelve (proveedor, producto y forma de pago). El humano mantiene el criterio de F-033: la API agnóstica, con la lectura y la escritura separadas, así que la previa no cambia y los nombres salen de una lectura de dominio de SOLO LECTURA que, dada una empresa y una lista de códigos de ente, producto y forma de pago, devuelve su nombre y si están dados de baja. La spec decide si va como endpoint propio o dentro de las lecturas de dominio de F-028. Lleva la clave mcp-sigrid y aviso a Fermín. Cruza frontera: azure-apps/sigrid_api.md y mcp_sigrid.md.

### F-037 · sigrid/presupuesto rechaza en la petición una línea de descompuesto con naturaleza vacía

estado **to do (comprometida)** · prioridad 32 · rigor `estandar` · SDD no · rama `feature/F-037-naturaleza-vacia-presupuesto`

Alta del 2026-12-24 por decisión del humano, a raíz del hallazgo H1 del análisis de supervivientes de F-023 (progress/mutacion_F-023_supervivientes.md). LineaDesIn.naturaleza no tiene min_length, a diferencia de codigo: con naturaleza "" la API busca cod IN ('') en auxpronat y, si no existe, falla con naturaleza_no_encontrada después de leer. Se propone rechazarla en el modelo de la petición (min_length=1), como el resto de códigos. Es un cambio de contrato de sigrid/presupuesto: los tests de F-023 test_f023_t20_naturaleza_vacia_tambien_se_busca y test_f023_t20_linea_nueva_con_naturaleza_vacia fijan el comportamiento actual y se reescriben. Requiere F-023 integrada. Cruza frontera: azure-apps/sigrid_api.md y aviso a Fermín (mcp-sigrid).

### F-022 · Endpoint de dominio para cambiar el estado de un contrato de compra

estado **pendiente** · prioridad 99 · rigor `critico` · SDD sí · rama `feature/F-022-estado-contrato`

ABSORBIDA POR F-021 (decisión del humano, 2026-12-16): el cambio de estado del contrato se hace dentro de F-021. Se queda pending y al final de la cola porque CLAUDE.md prohíbe marcar done sin init.sh en verde y APROBADO del reviewer; se cierra junto con F-021. Alta del 2026-11-24 (correo de Fermín del 2026-11-20). Recibe el contrato, el estado de destino del catálogo conest tip 44 (1 PFP, 3 EPF, 5 RFP, 6 COMD, 7 FIR, 8 TER, 9 RES), el usuario y una referencia externa. Escribe con.est y su paso en el historial de procesos de Sigrid (quién y cuándo), para que se vea igual que hecho desde Sigrid; valida que la transición sea válida. Medido en el datamart: en confir, ord vale siempre 0; fir = 0 es firma pendiente y un rol repite firma con los reenvíos. Fuera, sin alta: firma de escalón (rechazo y vuelta al anterior) y alta de proveedor desde un contacto temporal. Común: previa por defecto y commit:true con autorización expresa; llave propia de activación cerrada; una transacción; reserva de ide (y cod de serie) bajo applock; idempotencia por referencia_externa; relectura antes del COMMIT. La spec mide antes en producción (solo lectura) qué filas escribe Sigrid al hacerlo desde la UI.

### F-013 · sql/read aplica timeout_seconds como tope de la consulta, no solo del login

estado **terminada** · cerrada el 2026-12-23 · spec aprobada el 2026-12-16 · OK del humano el 2026-12-17 · prioridad 13 · rigor `critico` · SDD sí · rama `feature/F-013-sql-read-timeout`

Alta del 2026-10-18 a petición del humano (hallazgo del reviewer de F-009 T0a-bis, 2026-10-05). infrastructure/repositories/sql_server_repository.py pasa timeout_seconds a pyodbc.connect(timeout=…), que es el tiempo de login; los casos de uso de dominio sí fijan cursor.connection.timeout. Una lectura que el balanceador corta a los 230 s sigue corriendo en el SQL Server de producción (causa verosímil del 1205 y de los 121 s de M14 en F-009 T0b). Afecta a todos los consumidores de sql/read: la spec decide el tope por defecto y el máximo, y cómo responde la API cuando salta (error claro, sin filas a medias).

### F-026 · Endpoint de dominio para escribir la planificación valorada de una obra (reparto mensual por partida, fase 0)

estado **terminada** · cerrada el 2026-12-15 · spec aprobada el 2026-12-09 · OK del humano el 2026-12-15 · prioridad 1 · rigor `critico` · SDD sí · rama `feature/F-026-planificacion-valorada`

Alta del 2026-12-01 a petición del humano; se separa de F-023, que queda para estructura, presupuesto y master. Escribe la planificación temporal por partida (obrparpre.planif, % ACUMULADO por periodo separado por '|', anclado en obrfasamb.plafec) en la fase 0 de COSTE (ámbito 3) o de VENTA (ámbito 7): un ámbito por petición (decidido por el humano el 2026-12-09). Entrada (decidido por el humano): por partida, un valor por mes, en % del mes o en importe del mes; la API acumula y convierte al % acumulado que guarda Sigrid (con importe, dividiendo por el total de la partida en ese ámbito). Regla de lectura de referencia: datamart-seg-anual etl_sigrid/domain/planif.py (F-157). Común a los endpoints de dominio: previa por defecto y commit:true con autorización expresa; llave propia de activación cerrada; una transacción; relectura antes del COMMIT. La spec mide antes en producción (solo lectura) qué escribe Sigrid al guardar la planificación desde la UI: unidad de periodo de la fase, otros campos o tablas que toca, partidas no enviadas, fase bloqueada (blofaspla). Medido en T0 (2026-12-09, M116): cambiar el inicio en el escritorio solo cambia obrfasamb.plafec y desplaza toda la planificación; por decisión del humano (2026-12-09) el endpoint hace seis operaciones combinables en una petición y una transacción: mover el bloque (solo plafec, en los dos sentidos), ampliar por delante (ceros delante en todas las cadenas, R11d), alargar al final, mover un paquete (capítulo o conjunto de partidas) o una partida d meses sin mover las demás, y editar el reparto. Spec v6 aprobada por el humano el 2026-12-09.

### F-020 · Endpoint de dominio para dar de alta un comparativo con sus ofertas

estado **terminada** · cerrada el 2026-11-29 · spec aprobada el 2026-11-26 · OK del humano el 2026-11-29 · prioridad 17 · rigor `critico` · SDD sí · rama `feature/F-020-alta-comparativo`

Alta del 2026-11-24 a petición del humano y de la app de Compras (correo de Fermín González del 2026-11-20, «Compras: lista inicial de endpoints de escritura en sigrid-api», transmitido por la sesión de datamart-seg-anual). Llamantes: Claude y varias apps (la primera, Compras). Recibe la obra (empresa + código), la actividad, el tipo de contrato y las líneas (partida, unidad, cantidad y precio de referencia); los proveedores invitados, cada uno con su oferta y sus líneas; las ofertas de referencia OFICINA TÉCNICA y OBJETIVO (proveedores ficticios, azure-apps/sigrid_conocimiento, S-COM-OFERTANTE) y una referencia externa. Escribe con (tip 46), com, comlin, comprv y dco (tip 12) con sus líneas. Devuelve el ide y el código del comparativo. Medido en el datamart (2026-11-24): el proveedor de una oferta es dco.entide, no comprv.prvide. Común: previa por defecto y commit:true con autorización expresa; llave propia de activación cerrada; una transacción; reserva de ide (y cod de serie) bajo applock; idempotencia por referencia_externa; relectura antes del COMMIT. La spec mide antes en producción (solo lectura) qué filas escribe Sigrid al hacerlo desde la UI.

### F-025 · sigrid/albaran: IVA por línea mandado por la app y líneas que no heredan de la plantilla

estado **terminada** · cerrada el 2026-11-28 · spec aprobada el 2026-11-26 · OK del humano el 2026-11-28 · prioridad 1 · rigor `critico` · SDD sí · rama `feature/F-025-albaran-iva-por-linea`

Alta del 2026-11-26 a petición del humano (prioridad 1) y de la sesión de albaranes (sus F-128 y F-129), medido por ellos en producción en solo lectura. Dos defectos del alta de albaranes: (1) una línea sin vincular toma ivaide de la plantilla (L8b, la última dcapro del mismo proveedor y producto; si no hay, L8); si esa última es una previsión o proforma de cierre de mes al 0 %, el albarán entra al 0 % aunque sea al 21 %, y además pasa a ser la siguiente plantilla (caso AC26/34206, plantilla AC26/33008); (2) las líneas vinculadas parten de la plantilla L8 (la última dcapro del producto en todo Sigrid) y no limpian med ni canmed, porque _RESETEO_SIN_VINCULAR solo se aplica a las sin vincular (caso AC26/34110, que heredó el desglose de una proforma de otro proveedor). Se pide: un campo opcional de IVA por línea en LineaAlbaranIn que, si viene, mande sobre el contrato y la plantilla; que las vinculadas no hereden med, canmed ni ningún otro campo ajeno a la línea nueva; y el inventario de las columnas que se copian de la plantilla sin sobrescribir. Principio del humano: la API registra lo que manda la app y valida; no calcula ni elige. Toca el contrato con albaranes (azure-apps/sigrid_api.md §2-§4, congelado): avisar a su sesión con el contrato del campo antes de implementar. La spec comprueba el diagnóstico en el código y en producción (solo lectura) y mide el impacto en los demás clientes del endpoint (sigrid/albaran y sigrid/albaran-directo).

### F-008 · Endpoint de dominio para registrar facturas de compra

estado **terminada** · cerrada el 2026-11-24 · spec aprobada el 2026-10-30 · OK del humano el 2026-11-24 · prioridad 10 · rigor `critico` · SDD sí · rama `feature/F-008-registrar-factura`

Alta del 2026-09-24 por petición del humano, anotada sin estudiar todavía. Escritura de dominio en el ERP de producción: dry-run por defecto, commit:true solo con autorización expresa, una transacción, reserva de ide y de código de serie bajo applock, idempotencia frente a reintentos. La spec mide antes en producción (solo lectura) qué filas escribe Sigrid al hacerlo desde la UI. Relación con postventa-incidencias (F-046/F-047: coste de la posventa y vínculo de la incidencia con la proforma, el coste y la venta). Facturas de COMPRA (de proveedor, las que imputan coste): decidido por el humano el 2026-09-24. Una factura en Sigrid arrastra contabilidad y estados de los documentos de origen (albaranes, proformas): la spec decide qué recalcula el endpoint y qué deja a Sigrid, y si cabe en este microservicio.

### F-019 · Actualizar el arnés de la 1.7.8 a la 1.10.1 desde arnes-base

estado **terminada** · cerrada el 2026-11-23 · OK del humano el 2026-11-23 · prioridad 1 · rigor `documental` · SDD no · rama `feature/F-019-actualizar-arnes`

Alta del 2026-11-20 a petición del humano. instalar_arnes.ps1 -Modo actualizar: lo genérico (arnes_puro) entra sin preguntar con backup; los seis adaptados (CLAUDE.md, CHECKPOINTS.md, harness/init.sh, docs/CONVENTIONS.md, docs/referencia/README.md, .claude/settings.json) se conservan y se fusionan a mano, bloque a bloque, según los resúmenes de GUIA_INSTALACION.md desde la 1.7.16, 1.8.0, 1.9.0 y 1.10.0, conservando lo propio de sigrid-api. Sin cambios de código de la API.

### F-015 · El modo extendido de sigrid/albaran no hereda la cabecera de una proforma y escribe la retención del contrato

estado **terminada** · cerrada el 2026-11-23 · spec aprobada el 2026-10-24 · OK del humano el 2026-11-23 · prioridad 15 · rigor `critico` · SDD sí · rama `feature/F-015-albaran-plantilla-y-retencion`

Alta del 2026-10-18 a petición del humano: O1 y O2 medidos por la spec de F-007 (progress/explore_F-007.md §M10 y §M14, en la rama feature/F-007-registrar-proforma). F-009 está desplegada con SIGRID_ALBARAN_WRITE_ENABLED=true y la usará F-053 de albaranes en real: conviene cerrarla antes. O1: la plantilla de cabecera (L5 de F-009, último dca del proveedor sin filtrar serie) es una proforma PROF<aa>/ en 17 de 831 proveedores con AC26; el albarán nacería con dca.cla 141, docoritip/docoriide, ivadif y campos de facturación de la proforma. O2: F-009 no escribe dcarec; el 88,5 % de los AC26 de contratos con ctrrec la llevan (RET5: bas = totbas, cuo = round(bas·valpor, 2), dca.tot = totdoc − cuo). La spec decide de dónde sale la plantilla (solo serie AC, sercon 87) y cómo se copia la retención del contrato (ctrrec → dcarec, cueide/valpor/pos), mide los casos raros (4,6 % con cueide distinto, retenciones sobre total) y deja a verificación del humano lo que solo se ve en la UI. Toca el contrato con albaranes (§2-§4 congelado): avisar a la sesión de albaranes ANTES de cambiarlo.

### F-002 · Spike: viabilidad de escribir en la base documental ruesma_rep

estado **terminada** · sin fecha de cierre · prioridad 2 · rigor `critico` · SDD sí · rama `feature/F-002-spike-escritura-ruesma-rep`

Averiguar si es posible, y con que garantias, escribir adjuntos en ruesma_rep (base documental de Sigrid). Hoy esta deliberadamente fuera de ALLOWED_WRITE_DATABASES y solo se lee. Incluye: modelo real de las tablas documentales, permisos del usuario user_rw sobre esa base, como enlaza Sigrid un documento con su concepto, y que haria falta en la API. Prerrequisito de la propuesta docs/propuestas/2026-09-03_endpoint_adjuntar_documento.md. Solo lectura y diagnostico salvo autorizacion expresa del humano para una escritura concreta. RESUELTO el 2026-09-03: ruesma_rep es READ_WRITE, misma instancia, sin replicacion, y user_rw ya tiene INSERT sobre su unica tabla dbo.gra (medido con INSERT ... WHERE 1=0 y control negativo que devuelve 229). No hace falta ningun GRANT. Informe completo en progress/explore_ruesma_rep.md.

### F-003 · El guardia de escritura debe validar tambien las bases nombradas dentro del SQL

estado **terminada** · sin fecha de cierre · prioridad 3 · rigor `critico` · SDD sí · rama `feature/F-003-guardia-bases-cruzadas`

SqlWriteGuard valida el campo 'database' de la peticion, pero no los identificadores de base que aparecen dentro de la sentencia. Por eso hoy se puede escribir en ruesma_rep pidiendo database='ruesma' y nombrando ruesma_rep.dbo.gra en el SQL: medido el 2026-09-03. La politica de ALLOWED_WRITE_DATABASES no esta realmente aplicada. Va antes que F-004 porque F-004 depende de que la documental siga cerrada a sql/write.

### F-004 · Endpoint de dominio para adjuntar un documento a un concepto de Sigrid

estado **terminada** · sin fecha de cierre · prioridad 4 · rigor `critico` · SDD sí · rama `feature/F-004-endpoint-concepto-grafico`

Implementar POST /api/sigrid/concepto-grafico segun docs/propuestas/2026-09-03_endpoint_adjuntar_documento.md, actualizada con lo medido en F-002. Hace las tres escrituras en una sola transaccion local (binario en ruesma_rep.gra, metadatos en ruesma.gra con el mismo cod, enlace en ruesma.rcg) y no abre sql/write a la base documental. Dry-run por defecto. Lo pide postventa-incidencias F-012.

### F-005 · concepto-grafico admite documentos sin clase de grafico, como Sigrid en contratos y albaranes

estado **terminada** · sin fecha de cierre · prioridad 5 · rigor `critico` · SDD no · rama `feature/F-005-grafico-sin-clase`

Sigrid adjunta los documentos de contratos (con.tip 44) y albaranes de compra (con.tip 14, tabla dca, cod AC) SIN clase de grafico: gratipide=0 en el 99,98 % de los casos, medido el 2026-09-06. El endpoint sigrid/concepto-grafico (F-004) exige una clase de la lista blanca que exista en dbo.auxgra, asi que hoy rechaza gratipide=0. Se admite 0 como 'sin clase' SOLO cuando SIGRID_DOCUMENT_ALLOWED_GRATIPIDE lo incluya explicitamente, sin consultar auxgra ni tipaso en ese caso, y sin relajar nada mas. Decidido por el humano (opcion 2) frente a usar la clase 40 DOCUMENTOS GENERALES. Primera prueba real en la obra 0404 (CUBIERTA NAVE 14 - JOHN DEERE).

### F-006 · Endpoint de dominio para crear partes de reclamación de Posventa, en lote

estado **terminada** · sin fecha de cierre · prioridad 6 · rigor `critico` · SDD sí · rama `feature/F-006-alta-parte-reclamacion`

Alta del 2026-09-24 por petición del humano. Crear en Sigrid partes de reclamación de Posventa (con.tip 708, serie RS<aa>.<mm>/) como lo hace la UI segun docs/referencia/postventa_pasos_crear_parte.md (referencia principal) y postventa_manual_sigrid.md: desde la unidad postventa, descripcion, tipo de reclamacion, oficio e intervinientes (rcpint -> obrofc de la obra). Lo consume postventa-incidencias F-040 (volcado masivo de incidencias aprobadas). DECISIONES DEL HUMANO (2026-09-24): (1) endpoint de LOTE con tope (~50), CADA PARTE EN SU PROPIA TRANSACCION y respuesta parte a parte, reutilizando las lecturas comunes de la obra; (2) idempotencia por REFERENCIA EXTERNA que aporta quien llama, guardada en un campo de Sigrid (la spec mide cual; candidato: el 'N. Referencia Externo' del importador Excel de Sigrid, con el posible conflicto de la referencia del promotor); (3) tipo de reclamacion por defecto 0002 PRIMER LISTADO POSTVENTA, informable en la peticion. Propuesta aceptada: peticion por codigos, no por ide; interviniente que no este en los oficios de la obra -> se rechaza el parte; el parte nace en su estado inicial y NO se pasa a PTE (proceso de Sigrid que crea tareas y envia correos); codigo de serie calculado DENTRO de la transaccion bajo applock; interruptor propio apagado por defecto ademas de SIGRID_DOMAIN_WRITE_ENABLED; dry-run por defecto. Fuera: pasar a PTE, tareas, correos del portal, fotos (ya van por concepto-grafico), alta de unidades postventa u oficios de obra.

### F-009 · Modo extendido de sigrid/albaran: alta idempotente de albaranes de compra del pipeline (PRE-1 de albaranes F-053)

estado **terminada** · sin fecha de cierre · prioridad 7 · rigor `critico` · SDD sí · rama `feature/F-009-alta-albaran-compra`

Alta del 2026-10-01 a petición del líder de albaranes: PRE-1 de albaranes F-053 (alta automática en Sigrid de los albaranes aprobados). v2 con las respuestas del humano (2026-10-01): se AMPLÍA POST sigrid/albaran con un modo extendido elegido por las claves del JSON (lineas o referencia_externa; mezclado con lineas_recibidas -> 400 peticion_mixta); el modo clásico queda idéntico a hoy (incluida la suma de lineas_recibidas al mismo ctrpro), fijado por un test de caracterización escrito sobre dev antes de tocar nada; albaran-directo intacto. Modo extendido: un albarán por petición con líneas vinculadas (ctrpro; consumen medición) y sin vincular (producto por código, lista blanca MA9999), partida por línea (nunca heredada) o almacén, precio del llamante, negativas en los dos tipos (canser < 0 admitido; regla de mov/PMP medida o hipótesis A verificada con la primera devolución real), idempotencia por dca.synckey dentro de la transacción, errores con código y fallos por línea, cod reservado dentro de la transacción. Segunda llave SIGRID_ALBARAN_WRITE_ENABLED (defecto false) para el commit de los dos modos y de albaran-directo. v3 (2026-10-02) con la primera pasada de T0: regla A de devoluciones medida, con.est 1 PDT, plantilla solo del mismo proveedor, fila de alta en log con usu, producto por (emp, cod). v4 (2026-10-02): N1 = el mov se fecha en el alta sin recalcular posteriores; N2 = partida_ambigua rechaza la línea; N3 = el script de T0 se retira de la rama al cerrar T0. Antes de in_progress: repetir T0 de M3, M7, M9, M11, M13 y M14 (progress/spec_F-009.md) y retirar el script. v5 (2026-10-05): incorpora los huecos H2, H3, H10-H19, H21, H26, H27, H32 y H33 de specs/F-009-alta-albaran-compra/contrato_albaranes.md §5 y las decisiones del humano: obra solo en las empresas de SIGRID_ALBARAN_EMPRESAS_OBRA (quinta App Setting) y plantilla y con.emp de la empresa de la obra; imputable sin exigir hoja (H4); precio negativo -> fallo de línea precio_negativo (H8); almacén y centro para toda sin vincular, ficha de obra antes que alm, caaide según M16; lista de reseteo de las sin vincular; IVA de la plantilla del mismo proveedor; tolerancia de precio 0,0001; Decimal ROUND_HALF_UP; sin columnas bancarias en la respuesta; fecha futura rechazada; CIF normalizado; indice desde 0; idempotente con committed false; sin UPDATE de medición si no hay vinculadas (H31). Reglas condicionales a T0: paride opcional (M3, H17), excluir anulados (M17, H9), referencia_linea en dcapro.refent (M18, H18). Puerta dura H20: sin M9 cerrada no hay modo real. Antes de in_progress: UNA repetición de T0 con el script ampliado (--solo M3 M7 M9 M11 M13 M14 M16 M17 M18), su volcado en la spec, la retirada del script. v5.1 (2026-10-05): respuestas del humano a la v5 (progress/spec_F-009.md §v5.1): N4-N9, N11 y N12 aprobadas con la recomendación; SIN campo almacen: en Ruesma «almacén» es dejar la línea sin partida (partida ausente o null -> paride 0, nunca heredada del ctrpro ni de otra línea; almide/cenide del almacén físico en toda línea; aviso sin_partida_en_linea_con_partida en la vinculada cuyo ctrpro tiene partida); pasarla a partida al desacopiar se hace en Sigrid, fuera de la API; SIN fecha_no_valida: la API no rechaza fechas futuras (solo formato y rango; lo hace la app, H19 entero en albaranes; sustituye a N10). v6 (2026-10-05): repetición de T0 (T0b) y decisiones del humano (progress/spec_F-009.md §v6): M3 = 4.312 códigos de partida repetidos entre imputables -> paride opcional con partida (paride_no_valido; F-049 conserva el ide); M7 -> no se escribe dcapropar; M13 -> con.est 1 y fila de log con est 1 y ori 0; M18 -> referencia_linea (1-24) en dcapro.refent y devuelta en idempotente; M14 -> lista de reseteo de las sin vincular ampliada y cerrada (cod2 vacío salvo consulta a negocio); M16 -> orden del almacén confirmado y caaide de las vinculadas siempre el del ctrpro (hipótesis partida/almacén refutada). Decisiones: toda línea es vinculada o lleva un producto de la lista blanca elegido por albaranes línea a línea (despliegue ["MA9999", "QA9999"]; puerta H20 para los dos); la analítica de las sin vincular sale del producto y queda condicional a M16b, sin regla provisional. Abiertas: M9 y M11 (cortadas por tiempo), M14b (forma de pago y efecto), M16b, M17b (o T23). Precondición de in_progress: T0b-bis (--solo M9 M11 M14 M16 M17) volcada y T0c. v7 (2026-10-05): T0b-bis y decisiones del humano (progress/spec_F-009.md §v7): M9 -> mov si y solo si pro.tipmov = 1 para cualquier producto, como el escritorio (H20 cerrado, puerta dura retirada); M11 -> L8b justificada; M14 -> dcapro.prepma = mov.prepma de su mov (corrige R21; su valor, pregunta P1/M14c); M14b -> plantilla L5 se mantiene; M17b -> anular borra el con y el cod se reutiliza (H9 cerrado, R30b retirada); M16b -> sin dcaproana y analítica de las sin vincular = caa <obra>.<sufijo del caagascod de la naturaleza de la línea>, cueide del cuacomcod de esa naturaleza, condicional a M16c; campo opcional naturaleza en la sin vincular (naturaleza_no_valida; si falta, la del producto; qué manda albaranes, consulta a negocio para F-053); analitica_no_resuelta si no existe la caa; lista blanca de despliegue ["MA9999", "QA9999", "XA9999"] (contrato v6.1). v8 (2026-10-06): T0b-ter y T0b-quater, contrato v7.1 y decisiones del humano (progress/spec_F-009.md §v8): XA9999 con tipmov 1 (mov si y solo si tipmov = 1 para los tres de la lista blanca); prepma 0 en la línea sin mov; cueide = la cua del cuacomcod de la naturaleza (P3, P4) y numemp en {0, empresa} (P2); analítica de las sin vincular = caa del centro de la línea con <obra>.<caagascod sin el prefijo MOD.> (M16c/M16d; analitica_no_resuelta si no existe); naturaleza de las sin vincular por un mapeo producto -> naturaleza en la sexta App Setting SIGRID_ALBARAN_NATURALEZA_POR_PRODUCTO (defecto {}, despliegue MA9999->MA99, QA9999->QA99, XA9999->XA99; nunca del maestro; naturaleza_no_valida), con el campo opcional naturaleza de la v7 retirado (H34); vinculadas con cod2, dncide y dncproide del ctrpro (H35); mov.prepma = media ponderada global del producto, condicional a M14e. Contrato: solo se toca para actualizar consumos. v8.1 (2026-10-06, T0c; progress/spec_F-009.md §v8.1): T0b-quinquies hecha y T0 cerrada; M14e refuta la media ponderada global (2 de 34 entradas, 4 de 16 devoluciones); mov.prepma (y dcapro.prepma) = el almpma del último mov del mismo producto y almacén antes de la línea (PMP del almacén vigente en el alta, encadenado en el albarán; 0 sin mov anterior), hipótesis coherente con los datos verificada a mano en T22 y T24; fuera L12b-c, E7b sin UPDLOCK y siguiente_prepma; aprobadas por el humano: campo naturaleza retirado, cuacomcod sin una única cua -> naturaleza_no_valida y tex vacío en las sin vincular; script de T0 retirado (N3). Precondición de in_progress: aprobación del humano de la v8.1 (PARADA 1).

### F-007 · Endpoint de dominio para registrar proformas

estado **terminada** · sin fecha de cierre · prioridad 8 · rigor `critico` · SDD sí · rama `feature/F-007-registrar-proforma`

Alta del 2026-09-24 por petición del humano; spec v3 (2026-10-25) y enmienda 1 (2026-10-26). POST /api/sigrid/proforma registra UNA proforma de mes de un subcontratista —la hoja del jefe de obra ya leída y casada por el microservicio proformas (su F-005), que la llama desde su bandeja: previa antes de aprobar y grabación al aprobar— como un albarán de compra tip 14 de la serie PROF<aa>/ con dca.cla 141, solo con las partidas de MES ≠ 0: las de contrato vinculadas a su ctrpro (ctrpro_ide), las nuevas sin vincular con su producto. El contrato lo resuelve la API (obra + proveedor y, con varios, las líneas) o lo fija cod_contrato; cabecera y retención como F-015; existente si la proforma del contrato y mes ya está en Sigrid; idempotente por la referencia PRF-<id>. Reutiliza el núcleo del modo extendido de sigrid/albaran (F-009) con otro perfil, sin cambiar su conducta. Escritura de dominio en el ERP de producción: dry-run por defecto; commit:true con su propia llave SIGRID_PROFORMA_WRITE_ENABLED y autorización expresa. facturas lee lo registrado por el entref PROF<MMAA>_<cod_obra>. Contrato: specs/F-007-registrar-proforma/contrato_proformas.md.

### F-016 · sigrid/proforma registra también proformas a origen, según indique el jefe de obra

estado **terminada** · sin fecha de cierre · prioridad 8 · rigor `critico` · SDD sí · rama `feature/F-016-proforma-a-origen`

Alta del 2026-10-28 por decisión del humano (V8 de F-007): la proforma se tiene que poder registrar a origen o por meses según indique el jefe de obra en proformas; por defecto, por meses. F-007 (desplegada, solo de mes) queda como está y la petición sin el campo nuevo sigue igual. A origen (medido en progress/explore_F-007.md §M11 y §M16-M26, en la rama de F-007; diseño v2 superado): dca.docoritip 1 y docoriide = la anterior de la cadena del contrato (cadenas paralelas por partidas, serie mezclada PROF/AC), la proforma arrastra todas las líneas de la anterior (también con can 0), canorilin a la línea anterior del mismo ctrpro y canoriori acumulado. Spec v2 (cambio de alcance del humano, 2026-10-28): el modo, la anterior y qué línea continúa cada una los decide y los busca en Sigrid el llamante (proformas); la API solo registra y valida la integridad de la cadena. Cambios en el contrato con proformas: v1.2. Escritura de dominio en el ERP de producción: dry-run por defecto; commit:true con la llave SIGRID_PROFORMA_WRITE_ENABLED (y, a origen, SIGRID_PROFORMA_ORIGEN_ENABLED) y autorización expresa. Avisar a proformas (y a facturas si cambia lo que lee) antes del despliegue.

### F-018 · Descuento por línea (dto) en el alta de albarán, heredado por sigrid/proforma

estado **terminada** · sin fecha de cierre · prioridad 9 · rigor `critico` · SDD sí · rama `feature/F-018-descuento-por-linea`

Alta del 2026-10-28 a petición de la sesión albaranes (su F-110), con el sí del humano, que la fija como la siguiente feature tras F-016. Las líneas con descuento (albaranes de CECOIS, obra 0692) acaban en Sigrid con el unitario ya descontado porque sigrid/albaran (modo extendido, F-009/F-015) solo admite cantidad y precio y sv9 manda precio = importe / cantidad. Se pide lineas[].dto opcional (porcentaje 0-100, hasta 2 decimales, sin cascada): dcapro.pre = precio bruto, dcapro.dto = dto, importe de línea y totales de dca con el descuento aplicado como la UI de Sigrid; la previa devuelve dto e importe por línea; sin dto o con 0, todo igual que hoy. A decidir en la spec, midiendo antes en producción (solo lectura): formato de dcapro.dto (texto, admite cascada), tot y redondeo, impbru/totbas, precio del mov y PMP, ctrprodes y canser; en las vinculadas el ctrpro ya aporta pre/tar/dto si el precio cuadra (H14 C) y la inclinación es validar el dto de la línea contra el del ctrpro, no pisarlo; si aplica a sigrid/proforma. Al publicar el contrato, documentarlo en azure-apps/sigrid_api.md y avisar a albaranes (F-110). Decidido en la spec v1.2 (humano, P1-P11): tar bruto y pre neto = tot/can como Sigrid; la vinculada sin dto que casa por la opción C con un ctrpro con dto se escribe como Sigrid (P5, R15); sigrid/proforma no admite dto en la petición (R20) pero hereda R15 (P8 = a).

### F-010 · documents/read: nombres de fichero no ASCII sin 500 y localización de la fila sin ambigüedad

estado **terminada** · sin fecha de cierre · prioridad 10 · rigor `critico` · SDD sí · rama `feature/F-010-documents-read-nombres-y-clave`

Alta del 2026-10-16 a propuesta de datamart-seg-anual (F-139) y mcp-bbdd (F-023), que van a abrir adjuntos de Sigrid para la IA. (1) binary_file_response (interface_adapters/http/http_response_factory.py) manda X-Document-Filename sin codificar; el host de Functions rechaza la cabecera no ASCII y responde 500 con cuerpo vacío (fuera del try del handler). Reproducido por el líder el 2026-10-16 contra la API desplegada: ruesma_rep.dbo.gra ide 365617 con filename_columns [nomori] -> 500 vacío; con [cod] -> 200. Datamart midió 11.262 de 199.032 adjuntos de compras (5,7 %) afectados. sigrid-api-v2 tiene la misma línea (responses.py:62), fuera de este repo. (2) read_document hace SELECT TOP (1) ... WHERE [id_column] = ?: si la columna no es única sirve una fila cualquiera sin avisar. En gra los índices únicos son gra_indide (ide, PK) y gra_empcod (emp, cod); cod solo no tiene restricción (hoy 365.617 filas, 365.617 cod distintos, 25 emp). Propuesta del consumidor: clave compuesta opcional (key: {col: valor}, cada nombre por IdentifierGuard, AND) manteniendo id_column/id_value, y error si hay más de una fila. Actualizar azure-apps/sigrid_api.md §8.3 en el mismo trabajo.

### F-011 · documents/read valida database contra ALLOWED_DATABASES y _connect valida el nombre de base para toda la API

estado **terminada** · sin fecha de cierre · prioridad 11 · rigor `critico` · SDD sí · rama `feature/F-011-documents-read-valida-database`

Alta del 2026-10-18 a petición del humano: D6 de F-010 (progress/spec_F-010.md), confirmado por el líder en el código. POST documents/read no valida `database` contra ALLOWED_DATABASES (ni DocumentReadRequest en domain/models/sql_models.py, que solo hace strip; ni ReadDocumentUseCase; ni la ruta en function_app.py), mientras que sql/read sí lo hace con SqlQueryGuard. Además infrastructure/repositories/sql_server_repository.py _connect interpola `database` sin escapar en la cadena de conexión (DATABASE={database};), así que un valor con ';' o '=' podría añadir atributos a la cadena ODBC. Hace falta la function key para explotarlo. Consumidores conocidos (mcp-bbdd F-023, datamart F-139, albaranes-persistencia) mandan la constante ruesma_rep, ya permitida: no se rompe ninguno. Decisiones para la spec: dónde validar (modelo, caso de uso o guardia reutilizado) y si además se blinda _connect para TODOS los endpoints, lo que tocaría infraestructura compartida y quizá infrastructure/security/ (cambio de seguridad explícito). Actualizar azure-apps/sigrid_api.md §8.3 en el mismo trabajo.

### F-012 · Los 400 de validación no acaban en 500 cuando el error de pydantic trae una excepción en ctx

estado **terminada** · sin fecha de cierre · prioridad 12 · rigor `estandar` · SDD sí · rama `feature/F-012-validacion-sin-500`

Alta del 2026-10-18 a petición del humano (hallazgo de progress/review_F-011_C3.md, reproducido; previo, de F-009). En el modo extendido de sigrid/albaran un error de model_validator (p. ej. línea vinculada sin cod_contrato) deja un ValueError en `ctx` de exc.errors() y error_response falla con `TypeError: Object of type ValueError is not JSON serializable`: albaranes recibe un 500 mudo en vez del 400 con el detalle. function_app.py serializa `exc.errors()` tal cual en 9 rutas (l. 105, 143, 179, 237, 271, 330, 388, 443, 504): la spec mide en cuáles puede pasar y decide el arreglo común (exc.errors(include_context=False), un saneado único o equivalente) sin cambiar la forma de `details.validation` que leen los consumidores.
