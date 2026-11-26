# F-025 · Requisitos (v1)

**El modo extendido de `POST /api/sigrid/albaran` acepta el IVA de cada línea, `lineas[].iva` (código del IVA en la
empresa de la obra), y registra ese IVA; y ninguna línea nueva hereda columnas de otra `dcapro`.** Lo piden albaranes
(sus F-128 y F-129) y el humano (prioridad 1): una sin vincular toma el `ivaide` de la última línea del mismo proveedor y
producto, que puede ser una previsión `PREV_` al 0 % (`AC26/34206`), y una vinculada clona la última `dcapro` del
producto en todo Sigrid, con su `med`/`canmed`, `natide` y `anexo` (`AC26/34110`). Medidas **Mn**:
[`progress/explore_F-025.md`](../../progress/explore_F-025.md) (M108-M115). Decisiones **Dn**: design §Decisiones
(abiertas). F-009, F-015, F-018, F-007 y F-016 mandan en lo que aquí no se repite. Principio del humano (2026-11-25): la
API registra lo que manda la app y valida formato, existencia, que se pueda registrar y duplicados; no elige valores de
negocio. Los R marcados «(D*n*)» siguen la opción recomendada y cambian si el humano decide otra.

## Petición

R1. El sistema debe admitir en `LineaAlbaranIn` el campo opcional `iva`: texto de 1 a 24 caracteres, recortado, con el
código de un IVA (`con.cod` de `tip` 23), en las líneas vinculadas y sin vincular. Ausente o `null` = sin IVA pedido. Un
número (`0.21`), un booleano, `""` o más de 24 caracteres dan 400 sin código (`extra="forbid"` y Pydantic, como `dto`).
(capa: unit)

R2. CUANDO alguna línea trae `iva`, el sistema debe resolver todos los códigos de la petición con UNA lectura nueva
(L18: `con` `tip` 23 de la empresa de la obra + `dbo.iva`), comparando como el ERP (sin mayúsculas ni espacios de cola,
`_clave`; M113: sin colisiones), y tomar de ella el `ivaide` y la tasa (`iva.iva`) de la línea. (capa: unit)

R3. SI el código no existe en la empresa de la obra o está de baja (`con.fecbaj` ≠ 0), ENTONCES el sistema debe dar el
fallo de línea `iva_no_valido` dentro de `lineas_no_validas`, junto a los demás fallos de la línea y de las otras
líneas, también en previa. (capa: unit)

R4. (D2) El sistema no debe exigir que el código esté en una lista de configuración: vale cualquier IVA vigente de la
empresa de la obra, también los que comparten tasa (`I21`, `I21NDED`, `I21RCC`; M113). (capa: unit)

## IVA de la línea

R5. CUANDO una línea sin vincular trae `iva`, el sistema debe escribir `dcapro.ivaide` = el resuelto en R2 y no debe
leer su plantilla (L8b ni L8) ni emitir `iva_de_otro_proveedor` ni `producto_sin_historico`. (capa: unit)

R6. CUANDO una línea vinculada trae `iva`, el sistema debe escribir ese `ivaide` en lugar del `ctrpro.ivaide`; el
`ctrpro` no se modifica. (capa: unit)

R7. (D3) SI una vinculada trae un `iva` cuyo `ivaide` no es el de su `ctrpro`, ENTONCES el sistema debe escribir el
pedido y añadir el aviso informativo de línea `iva_distinto_del_contrato`, con el código pedido y el `ivaide` del
`ctrpro` en el mensaje. Con el mismo `ivaide`, ningún aviso. (capa: unit)

R8. El sistema debe calcular `ivacuo` (por línea), `totiva`, `totdoc`, `tot` y la retención con las reglas de hoy
(F-009 R17, F-015 R13, F-018 R2) sobre la tasa del IVA escrito: el IVA pedido solo cambia la tasa que entra en esos
cálculos, no los cálculos. `mov`, PMP, `canser` y estados del contrato no dependen del IVA. (capa: unit)

R9. (D4) MIENTRAS una línea no traiga `iva`, el sistema debe resolver su IVA como hoy: vinculada, del `ctrpro`; sin
vincular, de L8b (mismo proveedor) o, sin ella, de L8 con aviso `iva_de_otro_proveedor`, y sin ninguna, 0 con aviso
`producto_sin_historico`. (capa: unit)

## Líneas sin herencia de otra `dcapro`

R10. (D5) El sistema debe construir cada `dcapro` nueva, vinculada o sin vincular, sobre una base FIJA con las 71
columnas de `dcapro` (`DCAPRO_COLUMNAS`, orden físico de M112) a su vacío del alta a mano (0, `''`, y `med` `NULL`), y
nunca sobre una fila leída: ninguna columna sale de L8 ni de L8b salvo el `ivaide` de R9 (y lo de R14). (capa: unit)

R11. El sistema debe escribir en una vinculada lo que escribe hoy (F-009 R12, F-018) y, además, `natide`, `cueide` y
`anexo` del `ctrpro`, como la UI (M111: 100 %, 99,93 % y 100 %); `med` `NULL` y `canmed` 0 siempre. (capa: unit)

R12. El sistema debe dejar de leer L8 para las vinculadas: su `ivaide` sale del `ctrpro` o de R6, y ninguna vinculada
emite `producto_sin_historico` (D6). (capa: unit)

R13. El sistema debe escribir en una sin vincular lo que escribe hoy (F-009 R13, F-018) y las 12 columnas que hoy no
toca (`envide, reqcuo, lintip, tardiv, totdiv, gardes, cuoman, nueusa, cansub, ico, ivaope, vmg`; M112) a su vacío.
(capa: unit)

R14. La línea sin vincular con un producto del contrato de `sigrid/proforma` (F-007 R17, `del_contrato`) debe seguir
tomando `natide`, `cueide` y `caaide` de su plantilla (L8b o L8) y el IVA de su `ctrpro`; el resto de columnas, de R10.
(capa: unit)

R15. El `INSERT` de `dcapro` debe llevar exactamente las 71 columnas de `DCAPRO_COLUMNAS`, en su orden, en toda línea
nueva: el mismo texto SQL que hoy con plantilla y el de 71 columnas también sin ella (hoy, 8 más las calculadas).
(capa: unit)

## Proforma, compatibilidad y respuesta

R16. (D7) `sigrid/proforma` (de mes y a origen) debe heredar R10-R15 en sus líneas de la petición sin interruptor de
perfil (comparte el núcleo, `super()._construir`); sus líneas arrastradas (F-016 R12) no cambian. Su petición no admite
`iva` (`LineaProformaIn`, `extra="forbid"`: 400 sin código). (capa: unit)

R17. Sin `iva` en ninguna línea, una petición de hoy (F-009, F-015, F-018 y las de proforma de F-007 y F-016) debe
producir las mismas filas salvo, en `dcapro`, las columnas de R10, R11, R13 y R15, cada una solo cuando la plantilla
de hoy traía un valor distinto del nuevo; el mismo SQL salvo L8 de las vinculadas (R12); la misma respuesta salvo los
avisos de R12; y la misma traza. (capa: unit)

R18. (D9) La respuesta no debe ganar claves: el IVA escrito ya va en `filas.dcapro[].ivaide` e `iva_cuota`. En
`idempotente`, todo como hoy (L11 no cambia). (capa: unit)

R19. Los conjuntos cerrados deben ampliarse con `iva_no_valido` en `CODIGOS_LINEA` e `iva_distinto_del_contrato` en
`CODIGOS_AVISO`, y nada más. (capa: unit)

R20. La traza de la petición (F-009 R32) debe ganar `n_lineas_con_iva` solo si es > 0, nunca los códigos de IVA, las
tasas ni las cuotas. (capa: unit)

R21. El sistema debe mantener todo el SQL constante y parametrizado (`?`), con L18 validada por
`DatabaseReferenceGuard` y su lista `IN (?, …)` al generarse; L18 corre con credenciales de lectura, fuera de la
transacción, como L7. Ninguna sentencia de escritura nueva. (capa: unit)

R22. Con `commit:true`, las filas de R5-R15 deben escribirse en la transacción única de F-009 (applocks, reintento
reentrante con las mismas filas, relecturas) sin cambiar su orden ni sus sentencias salvo R15. (capa: unit)

R23. El modo clásico, `sigrid/albaran-directo`, sus modelos y `create_purchase_albaran_use_case.py`,
`create_direct_albaran_use_case.py` no deben cambiar (F-009 R4, F-015 R11; `git diff dev` vacío). (capa: unit)

## Contratos, documentación y verificación

R24. MANUAL (humano). Antes de implementar, `contrato_albaranes.md` debe pasar a la v8.6 y `contrato_proformas.md` a la v1.4 con lo de
design §Contratos, y el líder debe avisar a albaranes y a proformas.

R25. MANUAL (revisión). En el mismo trabajo deben actualizarse `azure-apps/sigrid_api.md` (§8.6, §8.10 y §9.5; commit aparte),
`docs/ARCHITECTURE.md` y el docstring de `sigrid_albaran` en `function_app.py`.

R26. MANUAL (humano). Tras el despliegue, el líder debe hacer las previas de design §V (sin vincular con `iva` del proveedor de
`AC26/34206`, vinculada del contrato de `AC26/34110`, proforma de mes) y compararlas con lo esperado; cualquier
`commit:true`, solo con autorización expresa del humano para esa llamada.
