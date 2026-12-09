# F-026 · Spec v6 (2026-12-09), pendiente de aprobación del humano

Sobre la v5 aprobada el 2026-12-09. Dos motivos:

1. **T0** (`explore_F-026.md` M116, OBRA PRUEBA 5, 180501, COSTE fase 0): cambiar el inicio en el escritorio **solo cambia
   `obrfasamb.plafec`** (20260601 → 20260701 → 20260401), sin tocar N ni cadenas: toda la planificación cambia de mes. La v5 decía
   que R11d «imita lo medido»: era falso. Editar y alargar, como la v5; la rejilla de Sigrid lee igual que R16-R17. La obra empieza
   ahora en abril de 2026 (`plafec` 20260401, 9 periodos).
2. **Ampliación del humano (2026-12-09):** el endpoint hace **seis operaciones combinables** en una petición y una transacción, con
   previa y relectura: mover el bloque, ampliar por delante, alargar, mover un paquete (capítulo o partidas), mover una partida y
   editar el reparto.

## Contrato nuevo (`design.md` §6)

- `cabecera.inicio`: `{modo: "mover" | "ampliar", mes}`. **mover** = solo `plafec` (como el escritorio; todo cambia de mes; D12).
  **ampliar** = R11d: `plafec` antes, N += e, e `0|` delante de toda cadena no vacía (nada cambia de mes). Dos modos con nombre
  para que nunca se confundan.
- `cabecera.fin`: `AAAAMM`, alargar (R11c).
- `paquetes`: `[{capitulo | codigo_capitulo | partidas: [...], nuevo_inicio}]` (R11g). El primer mes con reparto del paquete pasa
  a `nuevo_inicio`; todas sus partidas se desplazan el mismo d (adelante: `0|` delante; atrás: se quitan `0` de delante). Capítulo
  = sus partidas descendientes por `padide` con fila en el ámbito, nunca la fila del capítulo (M112). Una partida = paquete de una.
- `partidas` + `unidad`: editar, como antes. Desaparece `nuevo_inicio` en la raíz (de la primera v6) y `cabecera.accion` pasa a
  `cabecera.acciones` (lista); la respuesta añade `movimiento` y `paquetes`.

## Orden de aplicación (`design.md` §7, tabla y ejemplos A-F en OBRA PRUEBA 5)

1 mover → 2 calcular el d de cada paquete (calendario ya movido) → 3 ampliar si algo (ampliar, `nuevo_inicio` de paquete o mes
editado) cae antes de `plafec` → 4 desplazar paquetes (atrás solo quita `0`, porque el paso 3 ya amplió) → 5 alargar si algo
pasa del final (`fin`, editados, último valor de un paquete); se quitan los `0` finales sobrantes → 6 textos de las editadas.
Nada acorta N ni retrasa `plafec` salvo `mover`. Todo es absoluto, así que repetir la petición da `sin_cambios`.

## Requisitos que cambian

R2 (validación del contrato nuevo), R7 (cuenta las partidas de paquetes), R11 (meses de calendario, primer/último mes con
reparto), R11b (toda operación), **R11f** (mover), R11d (tres disparadores, porqué corregido: es la única forma de cumplir D2; el
datamart lo lee igual mes a mes y no lee N), R11c (`fin`), **R11g nueva** (paquetes), R11e, R12 (capítulos, `capitulo_ambiguo`,
conflictos entre operaciones, `lista` en el detalle), R17-R18 (las desplazadas conservan sus números; el oráculo comprueba que se
leen igual en su mes nuevo), R20-R21, R22 (relee el `planif` de las partidas de paquetes), R24 (`log`: `paquetes n`, `movida ±m`,
`adelantada d`, `alargada`, solo cifras), R26, R28, R30. Lecturas simplificadas: `LP4` el árbol entero y `LP5` todas las filas del
ámbito (sin `IN` por trozos). Riesgos revisados: reversibilidad (mover y paquetes se deshacen con la petición inversa; lo que
amplían R11d/R11c, no), mover cambia de mes todo el ámbito (solo explícito), abiertos del datamart (pantalla que corte en N: no
afecta; `dncpro`: no medido; 180501 congelada entre semana: T20 lee tras el fin de semana). T0 hecho; T0b nuevo (si D17);
T2-T6, T10, T12-T14, T18-T19 ampliadas; T20 igual. Tamaños: 147/150 y 240/250.

## Para el humano: decisiones abiertas (recomendación)

- **D13** — un mes editado o el `nuevo_inicio` de un paquete antes del inicio ya movido (ejemplo E): **(a) ampliar sobre el
  inicio movido**, con avisos (da lo mismo que dos peticiones seguidas); (b) rechazo `mes_antes_del_inicio`.
- **D14** — cómo se mueve un paquete: **(a) `nuevo_inicio` absoluto** (idempotente: un reintento tras un corte no mueve dos
  veces; la respuesta da `meses` e `inicio_anterior` para deshacer); (b) `desplazar_meses` relativo; (c) los dos.
- **D15** — `ampliar` o `fin` que no amplían nada: **(a) no hacen nada** (idempotente, nunca acorta); (b) rechazo.
- **D16** — la misma partida en dos operaciones (editada y en un paquete, o en dos paquetes, también vía capítulo): **(a)
  rechazo `partida_repetida`**; (b) primero el paquete y luego la edición.
- **D17** — medir antes «Desplazar» del escritorio con una partida y un capítulo en OBRA PRUEBA 5 (T0b, solo lecturas del agente,
  antes de T6): **(a) sí**; (b) no. Hoy no se sabe qué escribe (M115: su `log` no lleva parámetros); el diseño no depende de ello
  (la lectura se comprueba con el oráculo), pero puede ajustar el recorte de `0`.

## Estado

`harness/features.json`: F-026 de `in_progress` a `spec_ready`, sin `spec_aprobada` (la v6 necesita aprobación; la v5 consta
aprobada el 2026-12-09 en las cabeceras); descripción y un criterio de aceptación con las seis operaciones; `BACKLOG.md`
regenerado. Commits en la rama: primera v6 (`95fecf9`, solo `nuevo_inicio`) y esta, que la sustituye.

**`bash harness/init.sh` en ROJO por un test del arnés ajeno a la spec** (la v6 no toca Python): `tests/test_f059_ejecucion.py::
test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (el nieto no llega a escribir `nieto.pid` en su timeout de 3 s), con 5.671 en
verde, puerta de tamaño en verde (147/150, 240/250) y estados en verde. Falla también suelto (4,7 s), con la máquina saturada por
varias suites de otros proyectos a la vez (`arnes-trabajo`, `partes`, `postventa`, `porcentajes`): parece carga, no regresión.
Repetir `bash harness/init.sh` con la máquina libre antes de lanzar el implementer; si sigue en rojo, es del arnés (F-059), no de
F-026.

**Aprobada por el humano el 2026-12-09** con D13 (a), D14 (a), D15 (a), D16 (b) (primero se mueve el paquete y luego la edición, que gana; sigue siendo `partida_repetida` en dos paquetes o editada dos veces) y D17 (a) (T0b antes de T6); `features.json` en `in_progress` con `spec_aprobada` 2026-12-09.
