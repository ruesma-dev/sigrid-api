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
