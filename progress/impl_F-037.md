<!-- progress/impl_F-037.md -->
# F-037 · Informe del implementer (`estandar`, `sdd: false`)

Rama `feature/F-037-naturaleza-vacia-presupuesto` (worktree `sigrid-api-F-023`), desde `1afab4a`.

## Hecho

`sigrid/presupuesto` rechaza ahora en la validación de la petición una línea de `des` con `naturaleza: ""`, tanto en
`descomposicion` como en `cambios_descomposicion`. Lo devuelve como 400 «Solicitud invalida.» con
`details.validation[].type = string_too_short` y no lee Sigrid. Omitir el campo o mandarlo a `null` sigue valiendo.

| Commit | Qué |
|---|---|
| `7ded33c` | T1: `tests/test_f037_naturaleza_vacia.py` (fase RED) |
| `dc54e3c` | T2: `LineaDesIn.naturaleza` con `min_length=1` y los dos tests de F-023 reescritos |
| `80db2df` (en `azure-apps`) | T3: `sigrid_api.md` §8.14, en un commit aparte y **sin push** |
| (este commit) | T4: este informe y una línea en `progress/current.md` |

## Ficheros

- `domain/models/presupuesto_models.py:138`: `naturaleza: str | None = Field(default=None, min_length=1, max_length=24)`,
  igual que `codigo`.
- `tests/test_f037_naturaleza_vacia.py` (nuevo, 10 tests).
- `tests/test_f023_mutacion.py`: los dos tests de H1 reescritos (ver «Desviaciones»).
- `C:\Users\pgris\PycharmProjects\azure-apps\sigrid_api.md` §8.14: la fila «Líneas de `des`» y el párrafo del cuerpo
  inválido, las dos marcadas «F-037, pendiente de desplegar». La segunda dice que lo desplegado hoy aún admite `""`.
- No se han tocado `presupuesto_statements.py` ni `presupuesto_textos.py`.

**Otros modelos con `naturaleza`:** en la petición de `sigrid/presupuesto` solo `LineaDesIn` la lleva. `NodoIn` la recibe
únicamente a través de `descomposicion` y `cambios_descomposicion`, que son listas de `LineaDesIn`. En
`presupuesto_models.py` el resto de apariciones es el código de fallo `naturaleza_no_encontrada`. Los modelos de albarán,
comparativo y factura no tienen un campo `naturaleza` de petición: solo su código de fallo `naturaleza_no_valida`. No
hacía falta ampliar el cambio a ningún otro modelo.

## Tests por `acceptance`

| Criterio | Test |
|---|---|
| F-023 integrada en dev | `3af24b2` está en dev; la rama sale de `1afab4a` |
| `""` se rechaza al validar, sin leer Sigrid | `test_f037_linea_des_con_naturaleza_vacia_se_rechaza`, `..._en_descomposicion_se_rechaza`, `..._en_cambios_descomposicion_se_rechaza`, `test_f037_ruta_rechaza_naturaleza_vacia_sin_leer_sigrid[descomposicion / cambios]` (repositorio `Intocable`: cualquier acceso lanza) |
| Omitir y `null` siguen valiendo | `test_f037_naturaleza_omitida_o_nula_sigue_valiendo[descomposicion / cambios]`, `test_f037_naturaleza_de_un_caracter_sigue_valiendo[...]`, `test_f037_ruta_con_naturaleza_nula_si_lee_sigrid` (contraprueba: 200 y el repositorio doble sí se lee) |
| Los dos tests de F-023 reescritos | `test_f023_t20_naturaleza_vacia_no_llega_a_buscarse`, `test_f023_t20_linea_nueva_sin_naturaleza_vacia` |
| Ningún test toca la base real | todos usan los dobles de `tests/f023_dobles.py` o validan el modelo |
| `azure-apps` actualizado y aviso a Fermín | documento: `80db2df`. El aviso a Fermín **no** se ha enviado, por orden expresa |
| `bash harness/init.sh` en verde | **pendiente**: lo lanza el líder (ver «Salida de las puertas») |

## Fase RED

Los tests se escribieron antes que el cambio y se lanzaron con el modelo sin tocar:
`python -m pytest tests/test_f037_naturaleza_vacia.py -q -p no:cacheprovider`

```
FAILED tests/test_f037_naturaleza_vacia.py::test_f037_linea_des_con_naturaleza_vacia_se_rechaza
FAILED tests/test_f037_naturaleza_vacia.py::test_f037_naturaleza_vacia_en_descomposicion_se_rechaza
FAILED tests/test_f037_naturaleza_vacia.py::test_f037_naturaleza_vacia_en_cambios_descomposicion_se_rechaza
FAILED tests/test_f037_naturaleza_vacia.py::test_f037_ruta_rechaza_naturaleza_vacia_sin_leer_sigrid[_con_descomposicion-descomposicion]
FAILED tests/test_f037_naturaleza_vacia.py::test_f037_ruta_rechaza_naturaleza_vacia_sin_leer_sigrid[_con_cambios-cambios_descomposicion]
5 failed, 5 passed, 1 warning in 10.21s
```

Por qué falló cada uno: los tres de modelo dan `Failed: DID NOT RAISE ValidationError` (`test_f037_naturaleza_vacia.py:47` y
`:36`). Los dos de ruta dan `assert (500 == 400)`, con la traza `ERROR function_app:function_app.py:691 Error inesperado en
sigrid/presupuesto: AssertionError`: la petición pasaba la validación y el caso de uso llegaba a tocar el repositorio
`Intocable`. Los cinco que pasaron son los de «omitido / `null` / un carácter siguen valiendo», que ya se cumplían antes.

## GREEN

- Tras el cambio del modelo, `tests/test_f037_naturaleza_vacia.py` da **10 passed** en 9,08 s.
- Con el cambio y antes de reescribir nada, `tests/test_f023_mutacion.py` da **2 failed, 34 passed**. Fallan justo los
  dos tests de H1, con `ValidationError` en `:215` y `:76`.
- Con los dos tests reescritos, el commit `dc54e3c` da **448 passed, 1 skipped** en 213,6 s (la máquina estaba cargada) con
  `python -m pytest tests/test_f023_*.py tests/test_f037_*.py -q -p no:cacheprovider`.
- **ruff** sobre los tres ficheros tocados: `All checks passed!`. `ruff check .` sobre el repo da 115 avisos, todos
  anteriores a esta feature (el `init.sh` los trata como deuda que no bloquea). Ninguno está en los ficheros tocados.

## Salida de las puertas

- Puerta ligera `ARNES_SALIDA=corta ARNES_SALTAR_SUITES=1 bash harness/init.sh`: el resultado está en «Resultado de la puerta
  ligera», al final.
- **El `bash harness/init.sh` completo NO se ha ejecutado**: queda pendiente y lo lanza el líder. No se ha lanzado ninguna
  campaña de mutación.

## Desviaciones

| Requisito | Qué se hizo distinto | Por qué | Test que la fija | Aprobación |
|---|---|---|---|---|
| Reescribir los dos tests de F-023 al nuevo comportamiento | Ninguno de los dos se borra: se renombran y cambian de contenido. `test_f023_t20_naturaleza_vacia_tambien_se_busca` pasa a `..._no_llega_a_buscarse`: comprueba que `""` no pasa `NodoIn` y que `naturalezas_pedidas` devuelve `["M"]` en un nodo con una línea con `"M"` y otra sin naturaleza. `test_f023_t20_linea_nueva_con_naturaleza_vacia` pasa a `..._sin_naturaleza_vacia`: comprueba que `""` no pasa `LineaDesIn`, que `"M"` escribe los campos 11 y 17 que da la base y que sin naturaleza quedan vacíos | Con el contrato nuevo ya no se puede reproducir lo que fijaban los dos tests (`""` buscada y escrita) | los dos tests renombrados | pendiente |

**Consecuencia para la próxima campaña de mutación (aviso, no desviación).** Los mutantes 24 (`presupuesto_statements:1050`)
y 32 (`presupuesto_textos:250`) cambian `is not None` por una prueba de veracidad. Con `min_length=1`, `""` es la única
cadena falsa y ya no llega por el modelo, así que los dos pasan a ser **equivalentes**: los tests reescritos no pueden
matarlos y es de esperar que reaparezcan como supervivientes. No he forzado su muerte con `model_construct`, porque eso
probaría una entrada que la petición ya no admite. Hay que clasificarlos como equivalentes en esa campaña. La decide el
humano.

**Fuera del alcance:** una naturaleza en blanco (`" "`) sigue pasando el modelo, igual que un `codigo` en blanco.
`clave_naturaleza` la recorta y la busca como `""`, con `naturaleza_no_encontrada` si no existe. Si se quiere rechazar
también, sería otra decisión de contrato.

## Pendiente

- `bash harness/init.sh` completo: lo lanza el líder.
- La revisión (reviewer).
- El aviso a Fermín (mcp-sigrid): no se ha enviado, por orden expresa.
- El push de la rama y de `azure-apps` (`80db2df`, `main` va 1 commit por delante de `origin/main`) lo hace el humano.
  Primero `git -C C:\Users\pgris\PycharmProjects\azure-apps pull`, después `push`.
- El despliegue. Hasta entonces, §8.14 de `azure-apps` avisa de que lo desplegado aún admite `""`.
- `status` de F-037: sigue en `todo` y no lo he tocado.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | `tests/test_f023_*.py` + `tests/test_f037_*.py`: 448 passed, 1 skipped, 0 failed |
| Tiempo de la suite | 213,6 s, con la máquina ocupada por otra campaña |
| Cobertura de las líneas cambiadas | sin medir: sale de `PUERTA COBERTURA` del `init.sh` completo, que está pendiente |
| Mutantes | sin campaña (la decide el humano); ver el aviso sobre los mutantes 24 y 32 |
| Capa e2e | N/A: es un cambio de validación sin interfaz de usuario |

## Resultado de la puerta ligera

`ARNES_SALIDA=corta ARNES_SALTAR_SUITES=1 bash harness/init.sh` → **ENTORNO LISTO**. Activa: `['F-023']`; ruff, 115 avisos
de deuda previa; suite y PUERTA COBERTURA saltadas (portero ligero, «NO vale para cerrar»); PUERTA TAMAÑO OK (impl
118/220); PUERTA CARRIL N/A; CAPA E2E N/A; rama correcta. El que F-037 siga en `todo` no hizo fallar ninguna puerta.

## `init.sh` completo (líder, 2026-12-25)

`ARNES_SIN_CACHE=1 bash harness/init.sh` a `4d567e0`: ENTORNO LISTO, 8209 passed, 104 skipped en 3360 s. PUERTA COBERTURA
100 % (1/1 línea cambiada), PUERTA TAMAÑO en verde. Sin campaña de mutación (informativa en `estandar`; no lanzada).
