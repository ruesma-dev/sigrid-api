<!-- progress/review_F-037.md -->
Revisión completa (pasada 1), `dev...HEAD` con HEAD `ef89d32`, más `azure-apps` `80db2df`

# F-037 · Revisión (reviewer, pasada principal y única)

## Veredicto: APPROVED, con tres condiciones de cierre

Se aprueba el contenido de la feature: código, tests, fase RED, documento del ecosistema y papeleo. **No** se aprueba el
cierre: `done` sigue prohibido hasta que se cumplan las condiciones de abajo, porque hay puntos que no he podido verificar
por los límites del encargo.

**Condiciones de cierre (bloquean `done`, no este veredicto):**

1. **`ARNES_SIN_CACHE=1 bash harness/init.sh` completo en verde** (C1 y criterio `acceptance` 6), con la línea
   `PUERTA COBERTURA` en `[OK]` y su porcentaje, o `N/A` con motivo impreso (C4 bis). Lo lanza el líder: la máquina está
   ocupada con una campaña de otro proyecto y el encargo me prohíbe lanzarlo. Si sale rojo, este APPROVED decae.
2. **Aviso a Fermín (mcp-sigrid)** (criterio `acceptance` 5, segunda mitad): retenido por orden expresa del humano
   («No envíes nada aún»). Mientras no se envíe, el criterio está incompleto.
3. **Estado en `features.json`** (C5): F-037 está en `todo` con el trabajo hecho y revisado, porque F-023 ocupa el único
   hueco activo (`human_review`). Antes de cerrar tiene que recorrer `in_review` → `human_review` → `done` cuando F-023
   salga. No he tocado ningún `status`.

## Nivel de rigor

`estandar`, declarado en la ficha (no por defecto). Exige C1–C5, C3 bis/ter si aplican, tests trazables, **fase RED** en
lo central y **cobertura** de lo cambiado; la mutación es **informativa**. Sin capa local tocada (`rigor.local.json` no
está en el diff).

Observación: el cambio altera el contrato de `sigrid/presupuesto` (un `""` que antes se buscaba ahora es 400), y el
disparador 4 de `critico` es «cambia un contrato público». Lo acepto en `estandar` porque el humano mantuvo ese nivel tras
ver la propuesta, el cambio solo **estrecha** la entrada (lo que se rechaza ahora habría fallado igual con
`naturaleza_no_encontrada` o escrito una naturaleza `''`), y hoy ningún consumidor conocido manda `""` (mcp-sigrid no
expone aún herramientas de presupuesto).

## Lo que ejecuté

| Comprobación | Resultado |
|---|---|
| `ARNES_SALIDA=corta ARNES_SALTAR_SUITES=1 bash harness/init.sh` | exit 0, ENTORNO LISTO; activa `['F-023']`; ruff 115 avisos previos; suite y cobertura **saltadas** (no vale para cerrar); TAMAÑO OK (impl 124/220); CARRIL N/A; CAPA E2E N/A; rama correcta |
| `pytest tests/test_f037_naturaleza_vacia.py tests/test_f023_mutacion.py` | **46 passed** en 6,0 s |
| RED reproducida: `domain/models/presupuesto_models.py` devuelto a su versión de `dev` y los mismos tests | **7 failed, 39 passed**: los 5 de F-037 que rechazan `""` y los 2 de F-023 reescritos. Restaurado con `git checkout --`; `git status` limpio |
| Origen del import | `domain.models.presupuesto_models` se carga del worktree, no de `sigrid-api` |
| `ruff check` sobre los tres ficheros tocados | All checks passed |
| `git -C azure-apps status -sb` | `main...origin/main [ahead 1]`: sin push |

## Checkpoints

**C1 · Arnés completo y en verde**
- [ ] `ARNES_SIN_CACHE=1 bash harness/init.sh` exit 0: **pendiente, condición de cierre 1**. Solo he visto la puerta ligera,
  que no vale para cerrar. No lo marco verificado.
- [x] Existen los ficheros base (la puerta ligera los comprueba y salió OK).

**C2 · Estado coherente**
- [x] Una sola activa: F-023 (`human_review`). F-037 en `todo` no cuenta como activa.
- [x] Prioridad: F-037 pasó de `pending` a `todo` por compromiso del humano (`1afab4a`, y `current.md` del 2026-12-25).
  Trabajar una `todo` con otra en `human_review` es la excepción ordenada por el humano; consta en `current.md`.
- [x] Rama `feature/F-037-naturaleza-vacia-presupuesto`.
- [x] `current.md` solo describe F-023 (activa) y F-037 (en curso).
- [x] Ninguna feature pasa a `done` en este diff.

**C3 · Arquitectura y convenciones**
- [x] Hexagonal: el único cambio de producción es una restricción del modelo de dominio; sin imports nuevos.
- [x] Primera línea con ruta en el test nuevo; el resto ya la tenía.
- [x] Sin `print`, sin TODOs, sin secretos, sin dependencias nuevas.
- [x] Reglas de Sigrid: N/A en sus cinco trampas, porque el cambio no añade SQL ni escrituras; reduce lecturas (el `""` ya
  no llega a `auxpronat`). Se comprobó que `_sin` y `_cp1252` rechazan en vez de transformar, así que ningún valor de
  longitud ≥ 1 puede quedar en `""` después de `min_length`.

**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: no atribuye afirmaciones a personas en ningún entregable
(la orden del humano sobre el aviso consta en `progress/`, que es papeleo de sesión).

**C3 quater · Documento del ecosistema** (aplica: la ficha declara que cruza frontera)
- [x] `80db2df` solo toca `sigrid_api.md`, el documento de este proyecto.
- [x] Commit aparte en `azure-apps`; SHA y ruta en `impl_F-037.md`.
- [x] Sin push (`ahead 1`).
- [x] Coincide con lo que cambia: fila «Líneas de `des`» y párrafo del cuerpo inválido de §8.14, ambos marcados «F-037,
  pendiente de desplegar» y diciendo que lo desplegado aún admite `""`. Contrastado contra `validation_error_response`:
  `details.validation` es `exc.errors()` serializable, con `loc`/`type`/`msg`. Al desplegar hay que quitar esas marcas.

**C4 · Verificación real**
- [x] Cada criterio `acceptance` tiene test (tabla de abajo) y pasan los ejecutados.
- [x] Sin red ni BBDD: validación de modelo o ruta con `build_dependencies` parcheado; el repositorio `Intocable` lanza
  ante cualquier acceso, que es la prueba de «sin leer Sigrid».
- [x] MANUAL (humano): N/A, la feature no declara verificaciones manuales; la prueba desplegada no está en la aceptación.
- [x] Opciones repetibles: N/A, no hay argumentos de línea de órdenes.
- [x] Adaptar test de «nada cambia salvo X»: N/A; los dos tests de F-023 reescritos no son guardas de ese tipo.
- [x] MANUAL sobre algo existente: N/A, no hay.
- [x] Dobles: `Intocable` no imita ninguna clase ni declara métodos; `Repositorio` y `Ajustes` son los de
  `tests/f023_dobles.py`, ya cubiertos por la comprobación automática (OK en la puerta ligera).

**C4 bis · Rigor**
- [x] `rigor: "estandar"` declarado.
- [x] Fase RED: traza real pegada en `impl_F-037.md` (5 failed antes del modelo) y **reproducida por mí** (arriba).
- [ ] Cobertura de lo cambiado: **pendiente, condición de cierre 1** (sale del `init.sh` completo).
- [x] Mutación y sus puntos (totales, supervivientes reproducidos, muertos comprobados, coste, cabecera no válida, RM1, RM2,
  RM6, manual, análisis, PODADO): N/A por nivel, la mutación es informativa en `estandar` y no hay campaña (la decide el
  humano). Observación: falta informe de mutación, lo que no bloquea.
- [x] RM5: N/A por nivel (solo `critico`).
- [x] «Evidencias»: tests, tiempo, cobertura «sin medir, sale del init.sh completo», mutantes «sin campaña», capa e2e.
- [x] Capa e2e: N/A, `CAPA E2E: N/A` impreso por la puerta (sin `harness/servicios.json`).
- [x] Ningún N/A sin motivo.

**C4 ter** N/A: sin `harness/rutas_sensibles.json`.

**C5 · Cierre**
- [x] `tasks.md`: N/A por `sdd: false`; los commits siguen `F-037 Tn:` y `F-037:`.
- [x] Sin ficheros sin trackear.
- [ ] `features.json` refleja el estado real: **pendiente, condición de cierre 3** (`todo` con el trabajo hecho).

## Cobertura de la aceptación

| Criterio | Test / evidencia |
|---|---|
| F-023 integrada antes de empezar | `3af24b2` en `dev`; la rama sale después |
| `""` rechazada al validar, sin leer Sigrid | `test_f037_linea_des_con_naturaleza_vacia_se_rechaza`, `..._en_descomposicion_se_rechaza`, `..._en_cambios_descomposicion_se_rechaza`, `test_f037_ruta_rechaza_naturaleza_vacia_sin_leer_sigrid[x2]` |
| (contraprueba) omitir, `null` o un carácter siguen valiendo | `test_f037_naturaleza_omitida_o_nula_sigue_valiendo[x2]`, `..._de_un_caracter_sigue_valiendo[x2]`, `test_f037_ruta_con_naturaleza_nula_si_lee_sigrid` |
| Los dos tests de F-023 reescritos | `test_f023_t20_naturaleza_vacia_no_llega_a_buscarse`, `test_f023_t20_linea_nueva_sin_naturaleza_vacia` |
| Ningún test toca la base real | ver C4 |
| `azure-apps` y aviso a Fermín | `80db2df`; aviso **pendiente** (condición 2) |
| `init.sh` en verde | **pendiente** (condición 1) |

## Desviaciones

Una fila: los dos tests de F-023 se renombran además de reescribirse. La acepto: la ficha pide reescribirlos y el nombre
viejo («también se busca», «con naturaleza vacía») describía justo lo que ya no pasa. La fila tiene «Test que la fija»
(los dos renombrados). Su «Aprobación: pendiente» no bloquea en `estandar` (la aprobación escrita por fila solo se exige en
`critico`). Cruce de ficheros: los siete del diff están previstos por la ficha o son papeleo.

## Observaciones (no bloquean)

1. Los mutantes 24 (`presupuesto_statements:1050`) y 32 (`presupuesto_textos:250`) pasan a ser equivalentes: con
   `min_length=1` ya no llega ninguna cadena falsa. Razonamiento correcto; en la próxima campaña se clasifican como tales,
   sin forzarlos con `model_construct`.
2. `" "` sigue pasando el modelo, igual que un `codigo` en blanco: bien declarado fuera de alcance.
3. Tras el despliegue, quitar en §8.14 de `azure-apps` las dos marcas «pendiente de desplegar».

## Cambios requeridos

Ninguno sobre el código. Las tres condiciones de cierre de arriba siguen abiertas.
