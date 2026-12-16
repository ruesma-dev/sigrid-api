<!-- progress/review_F-020.md -->
Revisión de evidencias desde `27eea2c` (pasada 2 de evidencias, ciclo 2 de 2) · delta nuevo `aa3095d`..`7fed69f`: CR2 (`ee4b7a2`, `bad175f`), CR1 (`8f28b13`, `788c8da`), pasada 3 de la campaña (`04a3828`, `453dd70`) y cierre (`7fed69f`); `azure-apps` `f197953`. Lo de `27eea2c`..`1b7765a` lo revisó la pasada 1 y no ha cambiado.

**F-020 · Veredicto: APPROVED.** Queda una condición para cerrar, y la decide el humano, no yo: en `critico`, los
**cinco equivalentes** (§4) necesitan su aceptación escrita en la PARADA 2. Sin ella, la feature no pasa a `done`.

Pasada 1 de evidencias: **CHANGES_REQUESTED** en `aa3095d` (:213 no era equivalente: 500 con importes desde ~10^50).
Pasada principal: **APPROVED** sobre `27eea2c` (`d4e85b5`). El detalle de esta pasada (comandos, salidas, tablas) está
en **`progress/review_F-020_evidencias.md`**, reescrito; el de la pasada 1, en `git show aa3095d:progress/review_F-020_evidencias.md`.

**Nivel de rigor:** `critico`, declarado en `harness/features.json` (sin `harness/rigor.local.json`; el delta no lo
toca). Mutación: uno por línea, ⌈0,6·C⌉ en [100, 300], semilla 20261030; cero supervivientes sin aceptación escrita
del humano. Capa e2e informativa: `CAPA E2E: N/A`, ningún requisito `(capa: e2e)`.

## Los dos cambios de la pasada 1: hechos

1. **:213 corregido** en `mutacion_F-020.md` e `impl_F-020.md`: «no equivalente fuera de la cota, equivalente dentro»,
   con el reproductor y las cuentas. Es verdad (§1 y §4).
2. **Opción (a) del humano**, completa: la cota con su fase RED, la enmienda, `sigrid_api.md` y una campaña entera nueva.

## 1. Producción (`ee4b7a2`): la cota de 10^12, atacada

- **Único cambio de producción del delta.** Añade `le=MAXIMO_MAGNITUD` a `cantidad` y `precio_referencia` (R13), a
  `precio`, `precio_neto`, `importe` y `cuota_iva` (R19) y a los cuatro totales (R24). Va en el dominio, como regla de
  formato; `fallos_de_cuadre` no cambia y no hay reglas de negocio nuevas.
- **Por encima de la cota:** 400 «Solicitud invalida.» sin `codigo`, con `details.validation` en el campo (lo que piden
  R1, R2 y R24c). El reproductor de 5e44 pasa de 500 a ese 400.
- **Fase RED reproducida por mí** en una copia, quitando los `le=`: 11 failed, 2 passed, como dice el informe.
- **Ataque** (anexo §B): 115.200 combinaciones de extremos, de las que el modelo admite 97.920. Incluyen magnitudes de
  10^12, la `cantidad` mínima (0,000001), un `precio` de 5e-324, netos de 10 decimales, `dto` 0,01 y 99,99, ceros,
  `-0.0` y una tasa de IVA de 30 cifras. **0 lanzan y 0 difieren entre `prec` 60 y 61.**
- **Por la ruta, ningún 500** con enteros JSON de 10^12, 10^30 y 10^400, con `1e400` y `NaN` literales, ni con un
  10^12 que cuadra (200 en previa; 200 `creado` con commit y el doble transaccional).
- **Las cuentas del informe se sostienen.** Todo es exacto con precisión 60 salvo `importe / can`, que vale como mucho
  10^18 y cuyo `quantize(1E-10)` pide 29 cifras. El informe acota cada entrada en 19 y 23 cifras; en realidad son ≤ 17
  (el `repr` de un float): conservador, no erróneo. Con `prec 28` el peor caso sí lanza, así que `prec = 60` hace
  falta; pasarlo a 61 no cambia nada.
- **No rechaza valores legítimos:** justo 10^12 pasa en los diez campos y un céntimo más no. 10^12 € está muy por
  encima de cualquier comparativo real; solo `total` = base + IVA topa la base en ~8,3·10^11.

## 2. La enmienda: coherente

- `requirements.md` **R24c**, «(Enmienda CR2, 2026-11-28, decisión del humano)»: la lista de campos coincide con los
  diez del modelo, y remite al 400 de R1. Detalle menor: va entre R24 y R24b.
- `design.md`, nota fechada en la firma de `fallos_de_cuadre`; `tasks.md`, línea CR2 con su verificación;
  `impl_F-020.md` §CR2, RED y cuentas.
- `azure-apps/sigrid_api.md` §8.12 (`f197953`, commit aparte): un párrafo en «Errores». **Ya está en `origin/main`**,
  aunque `current.md` diga «sin push» (anexo §I).
- `verificacion_manual.md` y `ARCHITECTURE.md` no la mencionan; encaja con su nivel de detalle, porque ninguno de los
  dos lista límites de campo.

## 3. Campaña, pasada 3 (C4 bis, RM1-RM4)

| Punto | Resultado |
|---|---|
| Recálculo puro | ✓ 2.138 líneas → 609 mutantes → 339 candidatos → 204 = ⌈0,6·339⌉; la muestra es **idéntica mutante a mutante** a la de `progress/mutacion_F-020.json` (§D) |
| Estado y números | ✓ JSON versionado en `progress/`: `fiable`, `codigo_1`, 192/11/1; 162 + 49 = 204 + 7 revalidados; 204 × 201,1 ≈ 41.016 s |
| RM1 | ✓ medido en `788c8da`; después solo cambian tests y papeleo, así que el alcance es el de HEAD |
| RM2 | ✓ media con la suite entera 711,4 s frente a una base de 1.306,7 s (0,54, por `-x`) |
| Validez | ✓ base en verde, base rota 0, sin cabecera de campaña no válida; serie con selección; sin podados ni indeterminados |
| Reejecución | 11,4 h (> 60 s): **no se reejecutó entera**. En su lugar, recálculo puro + RM4 sobre los 204 |
| RM4: muertos | ✓ **192 de 192 con código 1** solo con los tests de F-020, en una copia (§E): ninguna muerte fabricada |
| Timeout :444 | ✓ muere en 6,3 s. El `--timeout 2400` fijo quedó por debajo de 2 × base (2.613 s): fue la carga, no un cuelgue |
| Supervivientes | ✓ los 8 cerrados con test mueren, y cae primero el test nuevo que dice el informe; :213, :522 y :558 siguen vivos (340 passed) |

**Tests nuevos.** Los cuatro de `04a3828` matan 8 mutantes:

- **Siete** comprueban conducta del contrato: números y `fecha` estrictos (R1, R2), límites de 24 caracteres,
  `resumen` desde 1 y el neto 0 de R22. En este último, con `dto` 50, `precio` 1, `can` 0,001 e `importe` 0 la oferta
  cuadra, y el mutante escribiría `pre` 1.
- **Uno, statements :183, está hecho a medida.** `_fallo` solo recibe `precio.necesidad` (≥ 1 por el modelo) o ninguna
  necesidad; el test lo mata llamando al ayudante privado con `necesidad=0`, que no llega nunca. Es un sexto equivalente
  presentado como «hueco real». No bloquea: recomendado 1.

Los cuatro tests de CR2 (`test_f020_cota.py`) comprueban conducta, por la ruta y por el cuadre.

## 4. Los cinco equivalentes: opinión para el humano (RM3, RM5)

| # | Mutante | Opinión |
|---|---|---|
| E1 | statements :213 `prec = 60` → `61` | **Equivalente dentro de la cota: aceptar.** Construí a propósito 176.904 cocientes pegados a un medio paso de 10^-10 (§C): 982 empates exactos y **0 diferencias** entre 60, 61 y 200. El argumento entero lo cierra: la distancia al medio paso es 0 o ≥ 5·10^-29, y el error de 60 cifras es ≤ 5·10^-42. Depende de la cota y de los 6 decimales de `cantidad`: si se relaja alguno, :213 vuelve a distinguirse |
| E2 | statements :522 `iva is None` → `not iva` | **Aceptar**: el único productor siempre arma una tupla de dos |
| E3 | use case :402 `empleado is not None` → truthy | **Aceptar**: `min_length=1` y quitar blancos lo impiden (en esta muestra entró `→ is None`, que muere) |
| E4 | use case :558 `idempotente is not None` → truthy | **Aceptar**: `BaseModel` no define `__bool__` |
| E5 | models :89 (hoy :95) `max(0` → `max(1` | **Aceptar**: el código no ha cambiado; vale lo medido en la pasada 1 |

**RM5:** reproduje E1, el que fallaba en la pasada 1; ahora se sostiene, reproducido y buscado construyendo. **RM3:**
ningún equivalente sale muerto, ni en la campaña ni en mi rejuzgado.

## 5. RM6 y RM7

- **RM6:** el delta no quita guardas. Las tres del ciclo 1, quitadas en una copia, **caen** con tests de F-020 (§G).
- **RM7:** el delta no mueve puertas. Repetí las nueve mutaciones de orden en HEAD: **9 de 9 en rojo**, con tests de
  F-020 (§G).

## Checkpoints (pasada 2 de evidencias)

- **C1** [x] `ARNES_SIN_CACHE=1 bash harness/init.sh` verde a la primera: 6.528 passed, 47 skipped, 1.082 s (§H) ·
  [x] ficheros del arnés.
- **C2** [x] una sola feature activa · [x] rama · [x] `current.md` (salvo «sin push») · [x] `history.md`.
- **C3** [x] la cota está en el dominio · [x] primera línea con la ruta · [x] sin prints, TODOs ni secretos · [x] el
  delta no tiene SQL. **C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: nada atribuido a personas.
  **C3 quater** [x] cambia lo que la API rechaza, y §8.12 está al día en un commit aparte.
- **C4** [x] sin red ni base de datos · [x] RED reproducida.
- **C4 bis** [x] rigor · [x] fase RED · [x] cobertura al 100 % de 1.031 líneas · [x] totales recalculados · [x] 11
  supervivientes analizados · [x] muertos comprobados (RM4) · [x] coste · [x] cabecera · [x] RM1, RM2, RM3, RM5, RM6,
  RM7 · [x] «Evidencias» · N/A capa e2e. Cero supervivientes: **cinco equivalentes justificados; falta que el humano
  los acepte.**
- **C4 ter** N/A: no hay `harness/rutas_sensibles.json`. **C5** [x] commits `F-020 CR2: …` y `F-020 T15: …` · [x]
  árbol limpio (salvo este informe y el anexo).

## Cobertura: requisito → test (delta)

- **R24c** (y R1 y R35 por la ruta), en `tests/test_f020_cota.py`: `..._el_reproductor_es_400_y_no_500` (5e44 → 400),
  `..._en_la_cota_el_cuadre_contesta_sin_500` (10^12 → `ofertas_no_validas`), `..._cota_en_cada_magnitud` (los diez
  campos, en la cota y un céntimo por encima) y `..._ninguna_entrada_admitida_hace_lanzar_al_cuadre` (extremos).
- **Pasada 3**, en `tests/test_f020_mutacion.py` (`_p3_`): R1 y R2 (números y `fecha` estrictos, `resumen` desde 1),
  R19 (`empleado` ≤ 24), R22 (neto 0) y `actividad` ≤ 24.
- Lo demás no cambia desde la principal (su tabla, en `d4e85b5`). Los 340 tests de F-020 pasan.

## Recomendados (no bloquean; los decide el humano)

1. **statements :183:** que conste como «equivalente por invariante (necesidad ≥ 1), matado con un test del ayudante
   privado», o que se acepte así; pero no como «hueco real». El recuento «8 con test» lleva dentro uno de facto equivalente.
2. **Enteros sin techo** (`necesidad`, `ente`, `serie`, `empresa`, `estado`): un `ente` de 40 cifras pasa el modelo, y
   contra SQL Server no cabe en `BIGINT`. No he podido verificar sin Sigrid si eso acaba en 500. Es el mismo patrón que
   `factura_models`, así que queda fuera de esta feature: un endurecimiento transversal (`le=2**31-1`; las columnas son `Entero`).
3. **Papeleo:** `current.md` dice que `f197953` está «sin push», y ya lo está. T15 `[x]` sigue condicionada a la
   aceptación de los equivalentes. Opcional: añadir «≤ 10^12» a la tabla de campos de §8.12.

**Observaciones de la pasada 1:** resueltas: el estado de la campaña en `progress/`, «Evidencias» con 340 tests y los
workers, `current.md` al día; la campaña de F-025 ya no corre. Sigue abierta: T15 condicionada (recomendado 3).

## Automejora (propuesta, no aplicada; para `arnes-base`)

- **`harness/mutacion.py`:** avisar cuando `--timeout` quede por debajo de 2 × la línea base medida (dos campañas de
  F-020 lo han pagado), y guardar por mutante cómo se juzgó y cuál fue el primer test que cayó.
- **`reviewer.md`, RM3/RM5:** un superviviente «matado con test nuevo» con una entrada que la superficie pública no
  produce (un ayudante privado con un valor que el modelo prohíbe) se trata como **equivalente por invariante**: lo
  justifica el implementer y lo acepta el humano.
