# F-026 · Spec v4 (2026-12-09)

Un solo cambio de decisión del humano: **D4, el endpoint no crea la planificación**. Alargar (R11c) y adelantar (R11d) siguen igual,
con sus avisos. T0 y T20 pasan a OBRA PRUEBA 5 (180501, `obr.ide` 1263034, empresa 1, COSTE fase 0, ya planificada).

## Requisitos

- **R11b** reescrito: `plafec` ≤ 0 o `planif` ≤ 0 en la fila de `obrfasamb` del ámbito → `planificacion_no_creada` con
  `details.ambito`, traiga o no meses con movimiento; nada se escribe en ningún ámbito.
- Desaparecen el aviso `planificacion_creada` y el código `reparto_sin_cabecera` (solo existía al crear).
- **R11e**: cuenta tras R11c-R11d; fuera la frase de «vaciar sin planificación no crea nada» (ahora se rechaza).
- **R24** (`log`) y **R26** (`cabecera.accion`): fuera `creada`. **R30**: documentar que la API no crea.
- Cabecera v4 con la línea del cambio; preguntas abiertas: la 1 queda para editar, alargar y adelantar (T0 en OBRA PRUEBA 5);
  la 2 (partidas no enviadas al crear) ya no aplica.

## Diseño

- §11 **D4**: sin crear → (a) rechazo; meses fuera → (b) con aviso (humano, 2026-12-09), con el porqué. **D2**: nota de que «al
  crear» dejó de aplicar.
- §1, §2, §6 (orden de validación con R11b tras R10; un fallo de un ámbito rechaza la petición entera), §7 (fila «sin crear» de la
  tabla de ventana = rechazo), §9 (riesgos: T0 en OBRA PRUEBA 5; «partidas no enviadas al crear» sustituido por el rechazo;
  descartado crear la planificación).

## Tareas

- **T0**: tres pasos en OBRA PRUEBA 5 (editar, alargar, adelantar), sin crear; consultas T0-a a T0-d de `explore_F-026.md` con
  `obr.ide` 1263034 y `'180501'` en lugar de `'0404'` en T0-c. Valida R11c-R11d.
- **T5**: tests `test_f026_r11b_*` de `planificacion_no_creada`. **T6**: fuera crear y `reparto_sin_cabecera`.
- **T12**: `log` sin `creada`. **T13**: rechazo entero si falta en uno de los dos ámbitos, sin abrir transacción con `commit`.
- **T19**: la previa sin planificación espera `planificacion_no_creada`. **T20**: en OBRA PRUEBA 5 en lugar de la 0404.

## Lo que se interpretó (sin pregunta abierta nueva)

- «Las dos»: la spec ya decía que un fallo de ámbito (R10) para la petición entera (`design.md` §6); R11b hace lo mismo.
- R11b rechaza aunque el bloque solo vacíe partidas, porque la decisión dice «rechaza ese ámbito» sin condición.
- `progress/explore_F-026.md` no se ha tocado (sus consultas de T0 siguen con 828942 y '0404'; T0 dice qué sustituir).
- Estado de `features.json` sin cambiar.

## v5 (2026-12-09, aprobada por el humano)

Decisión nueva: **un ámbito por petición** (D11, «se pedirá de uno en uno; no graba dos a la vez»). OK del humano a que R11b
rechace también cuando la petición solo vacía partidas. Con esto la spec queda **aprobada el 2026-12-09** (cabecera de los tres
ficheros y §11 de `design.md`).

- **Contrato**: fuera la lista `planificaciones`; `ambito` (3 | 7), `unidad` y `partidas` pasan a la raíz del cuerpo. La respuesta
  también es plana (`ambito`, `cabecera`, … sin lista `ambitos`).
- **R2**: falta `ambito`, no es el entero 3 o 7, llega una lista (`[3, 7]`) o el campo `planificaciones` → 400 sin `codigo`, como
  el resto de la validación (R1); `partidas` vacía también; la repetición de partida es «en la petición».
- **R7** (nº de partidas de la petición), **R10** (la fila del ámbito pedido, sin `details.ambito`), **R11**, **R11b** (sin la
  regla «el fallo de un ámbito rechaza la petición entera»; incluye el solo vaciar), **R11c/R11d/R12/R15/R16** (avisos y fallos sin
  campo `ambito`), **R20**, **R22** (una transacción, una fila de `obrfasamb`; `planificacion_modificada` sin `ambito`), **R24**
  (el `log` lleva el ámbito), **R26** (respuesta plana), **R27** (`details` sin `ambito`), **R28** (ámbito y unidad).
- **Diseño**: §1, §6 (tabla de la petición, ejemplos de petición, respuesta y error, orden de validación), §7, §8 (`LP3` con
  `amb = ?`, `LP6`/`LP7` del ámbito), §11 con **D11** y la nota del OK en D4, y la línea de aprobación.
- **Tareas**: T2 (validación del `ambito` único, sin bloques), T5, T12, T13 (sin el rechazo entero de dos ámbitos), T19 (COSTE y
  VENTA en peticiones separadas, una con `[3, 7]`, sin planificación con meses y solo vaciando).
- **`harness/features.json`**: descripción y un criterio de F-026 decían «o de las dos» / «o las dos»; ahora «un ámbito por
  petición». Estado sin tocar; `BACKLOG.md` regenerado. El campo `spec_aprobada` sigue en 2026-12-02: no se cambió (no estaba
  en el encargo); el líder decide si pasa a 2026-12-09.

Preguntas abiertas: ninguna nueva. La 1 (qué escribe el escritorio al editar, alargar y adelantar) sigue siendo la medición de T0.
