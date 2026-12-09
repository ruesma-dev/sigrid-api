# F-026 · Spec v6 (2026-12-09), pendiente de aprobación del humano

Sobre la v5 aprobada el 2026-12-09. Motivo: T0 (`explore_F-026.md` M116, OBRA PRUEBA 5, 180501, COSTE fase 0) midió que **cambiar el
inicio en el escritorio solo cambia `obrfasamb.plafec`** (20260601 → 20260701 → 20260401), sin tocar N ni ninguna cadena: toda la
planificación cambia de mes. La v5 decía que R11d «imita lo medido»: era falso. Editar y alargar, como la v5. La lectura de la
rejilla de Sigrid coincide con R16-R17. Ahora la obra empieza en abril de 2026 (`plafec` 20260401, 9 periodos).

## Lo que cambia

- **R11d se mantiene (opción A del humano)**, con el porqué corregido: no imita al escritorio; es la única forma de cumplir D2 (las
  partidas no enviadas no cambian de mes). El datamart lo lee idéntico mes a mes y no lee N (respuesta de `datamart-arnes`, M116).
- **R11f nueva, mover en bloque (D12, decidida):** campo opcional `nuevo_inicio` (`AAAAMM`) → `plafec` = día 1 de ese mes, sin tocar
  N ni cadenas, como el escritorio; en los dos sentidos; mismo mes = nada (`meses` 0, sin aviso, aunque `plafec` no sea día 1).
  Aviso `planificacion_movida` (`inicio_anterior`, `inicio`, `meses` con signo).
- **Combinación** (`design.md` §7, tabla de pasos y ejemplos A-E en OBRA PRUEBA 5): 1) mover; 2) R11d sobre el inicio ya movido;
  3) R11c alargar; 4) R11e tope; las posiciones con la cabecera final. Sola o con partidas, en una transacción, con previa y
  relectura. Solo mover: `UPDATE` de la cabecera y `log`, ninguna cadena.
- **R2:** `nuevo_inicio` con formato `AAAAMM`; `partidas` puede faltar o venir vacía solo con `nuevo_inicio`; `unidad` obligatoria
  solo si hay partidas. **R11b:** también rechaza la petición que solo mueve. **R11:** posiciones con la cabecera movida y ajustada.
- **R20:** las no enviadas no cambian de cadena salvo los `0` de R11d; con `nuevo_inicio` cambian de mes en bloque (lo pedido).
- **R21:** repetir el movimiento es idempotente. **R24 (`log`):** `movida ±m`, `adelantada d`, `alargada`; solo códigos y cifras.
- **R26 (respuesta):** `cabecera.accion` pasa a `cabecera.acciones` (lista: `movida`, `adelantada`, `alargada`) y se añade
  `cabecera.movimiento` (`inicio_anterior`, `inicio_pedido`, `meses`; null sin `nuevo_inicio`). **R28 (traza):** meses movidos.
  **R30:** documentar `nuevo_inicio`.
- **Riesgos (§9):** reversibilidad revisada (un movimiento se deshace con otra petición con el inicio anterior; lo que la API no
  deshace es lo que amplían R11c-R11d); «retrasar `plafec`» sale de los descartados; nuevo riesgo «mover cambia de mes todo el
  ámbito» (solo explícito, con previa, aviso y `log`). Abiertos del datamart, sin bloquear: si la pantalla corta en N (no afecta),
  si `dncpro` toca `planif` (no medido), 180501 congelada entre semana (T20 lee el datamart tras el fin de semana).
- **Decisiones:** D2, D4 y D9 con la nota de M116; **D12** decidida; **D13 abierta** (ver abajo).
- **Tareas:** T0 marcada hecha (M116); T2, T5, T6 (`mover_inicio`, ejemplos A-E), T10, T12-T14, T18 con lo nuevo; T19 añade
  previas de mover (atrás, adelante, mismo mes, con partida antes del nuevo inicio); T20 igual, en OBRA PRUEBA 5 ya en abril.
- **Pregunta abierta 1** cerrada con M116.

## Para el humano

- **D13 (abierta):** si una partida trae un mes **antes del `nuevo_inicio`** pedido: (a) R11d sobre el inicio ya movido (el
  `plafec` final queda antes del pedido, con los dos avisos; ejemplo C de `design.md` §7); (b) rechazo `mes_antes_del_inicio` sin
  escribir. Recomendado (a): da lo mismo que mover y registrar en dos peticiones y no pierde nada.
- Contrato de respuesta: `cabecera.accion` (texto) pasa a `cabecera.acciones` (lista), por las combinaciones con `movida`.

## Estado

`harness/features.json`: F-026 de `in_progress` a `spec_ready` y sin `spec_aprobada` (la v6 necesita aprobación de nuevo; la v5
consta aprobada el 2026-12-09 en las cabeceras); descripción y un criterio de aceptación con `nuevo_inicio`; `BACKLOG.md`
regenerado. Tamaños: `requirements.md` 150 líneas, `design.md` 250 (en el tope los dos).
