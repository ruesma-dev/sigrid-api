Revisión completa (pasada 1) · encargo 4 de 4: C3 bis, C3 ter y C3 quater · sigrid-api HEAD `be2acb1`, azure-apps `0acccac`

# F-026 · Review del ecosistema (documentos de fuera, registro fiel, documento del ecosistema)

**Veredicto parcial: CHANGES_REQUESTED**, por un solo motivo (H1): §8.13 de `sigrid_api.md` no documenta 5 de los 8 códigos
de aviso del código. Arreglo solo documental en `azure-apps` (commit aparte): no toca `sigrid-api` ni invalida los encargos 1-3.

**Nivel:** `critico` (declarado; disparadores 2 y 4 de `design.md`). Sin `init.sh` ni suite, por orden del líder: solo
lecturas, cálculo puro con `python -I -B` y `git ls-remote`. `git status` queda limpio en los dos repositorios, salvo este informe.

## C3 bis: los documentos que entran de fuera son seguros → N/A (justificado)

N/A: la rama no añade ni modifica nada en `docs/referencia/` (`git diff --name-only dev...HEAD -- docs/referencia` sale
vacío), y `git log --diff-filter=A dev..HEAD` no trae ningún `.pdf`, `.docx`, `.xlsx`, `.pptx`, `.msg`, `.eml` ni imagen. Tampoco
están en el árbol, y las capturas de la rejilla que cita M116 no entraron. Aun así ejecuté el barrido de datos sensibles que pide
el encargo sobre las **líneas añadidas**: 1.394 de `dev...HEAD` (en `progress/`, `specs/`, `docs/`, `CLAUDE.md`, `BACKLOG.md`,
`harness/features.json` y `local.settings.sample.json`) y 141 de `0acccac`.

| Patrón | Resultado |
|---|---|
| Correos `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` · IPv4 · GUID `8-4-4-4-12` hex | 0 · 0 · 0 |
| CIF `[A-HJNPQRSUVW]-?\d{7}[0-9A-J]`, NIF `\d{8}-?[A-Z]`, NIE `[XYZ]\d{7}[A-Z]` | 0 |
| Secretos `password\|pwd\|secret\|token\|apikey\|x-functions-key\|code=\|AccountKey\|SharedAccess\|Server=\|Uid=\|BEGIN … KEY` | Solo los marcadores `$SIGRID_API_FUNCTION_KEY` y `$SIGRID_API_KEY_PLANIFICACION` de `verificacion_manual.md` y texto en prosa |
| Cadenas tipo clave `[A-Za-z0-9+/=_-]{40,}` · hosts (`azurewebsites`, `https://`, `rg-`, `func-`, `tenant`) | Solo rutas e identificadores · 0 |
| Importes (`€`, `\d{1,3}(\.\d{3})+,\d{2}`) | 2 en M116 (19.280,82 y −54.409,65): presupuesto de coste del capítulo 11 de OBRA PRUEBA 5, no son precios de proveedor |
| Nombres de persona (dos palabras con mayúscula) | Solo uno, en la descripción de **F-020** en `BACKLOG.md` y `features.json`, que ya estaba en `dev` desde `ed707dd` (2026-11-24): no lo introduce F-026 (O3) |

En `azure-apps` (`0acccac`) no aparece nada sensible: ni CIF, ni personas, ni importes de proveedor, ni secretos, ni IP.

## C3 ter: lo que se registra de una conversación es fiel → aplica

Aplica porque `requirements.md`, `design.md` §11, `explore_F-026.md` (M116-M117) y `spec_F-026_v6.md` atribuyen decisiones y
citas al humano y a `datamart-arnes`.

- [x] **Fecha y origen.** D1-D17 llevan «(humano, fecha)» (`design.md:225-241`). M116 dice «hecho por el humano en el escritorio,
  17:45-17:48; medido por el líder solo con `sql/read`». La cita «las fases no se mueven…» se atribuye al humano el 2026-12-09.
  M117 lleva «(el humano)» con fecha y hora, y la respuesta de `datamart-arnes`, fecha y alcance («sobre su código»).
- [x] **Interpretación separada.** «Contra la spec v5: no hay contradicción», «Contradicción… (PARAR)» y «Coincide con R11g hacia
  adelante» son párrafos y frases propios del agente, nunca dentro de una cita.
- [x] **Lo pendiente consta.** `design.md` §9 recoge los abiertos del datamart (la pantalla que corta en N; `dncpro`, sin medir).
  M117 deja escrito que el capítulo hacia atrás no se puede medir y queda definido solo por la spec y el oráculo.
- [x] **Cifras con origen.** Cada cifra cita su M (M108-M117). Con la salvedad de H6.
- [x] **Lo no verificable lleva marca en el propio documento.** «No medido» (`dncpro`) y «pendiente de… la grabación de prueba
  (T20)» en `presupuesto.yaml`.

**Las decisiones constan fielmente** en `requirements.md:9`, `design.md:236-243`, `spec_F-026_v6.md:71` y el commit `03aa0af`:
- D13 (a), D14 (a), D15 (a), D16 (b) y D17 (a), y la opción A para adelantar: R11d se mantiene (`design.md:194`, `:228`).
- D12, mover en bloque: «(a), en los dos sentidos, idempotente, combinable y primero», en `cabecera.inicio` con
  `{modo: "mover", mes}` (el nuevo mes de inicio). Combinable con partidas (R11f y §7, ejemplo E).
- D16: «sigue siendo `partida_repetida` en dos paquetes» **no es una inferencia**. R12 ya lo decía en la v6 que vio el humano
  (`b6fbaad`), y la opción (b) solo ordena el caso «editada y en un paquete».

## C3 quater: el documento del ecosistema está al día → aplica (la Frontera responde «sí», `design.md` §10)

- [x] **Solo el documento propio.** `git show --stat 0acccac` toca solo `sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml`.
  El dueño de los dos es `sigrid-api` según la tabla del README. Ningún `datamart_*.yaml` ni el documento de otro proyecto.
- [x] **Commit aparte con su SHA en el informe.** `0acccac` solo contiene esos dos ficheros. `impl_F-026.md:26` y `:140` dan el
  SHA completo y las rutas; también lo cita `current.md:14`.
- [x] **Ningún push.** `git ls-remote origin refs/heads/main` da `b64ac27` (= `origin/main`): `0acccac` no está en el remoto (O2).
- [ ] **Lo cambiado coincide con la Frontera.** El endpoint, las tablas, los dos App Settings, el consumidor y `presupuesto.yaml`
  están. Pero `design.md:47` promete en §8.13 «contrato, operaciones y orden, conversión, **avisos**», y los avisos están
  incompletos: H1.

**Contrato de §8.13 contrastado con el código, campo a campo:**

| Qué | Código | ¿Coincide? |
|---|---|---|
| Campos de la petición (`database`, `usu` ≤ 24, `commit`, `empresa`, `cod_obra`, `ambito` 3/7, `cabecera.inicio`/`fin`, `paquetes`, `unidad`, `partidas` 0-120 meses) | `planificacion_models.py:97-227` | Sí. Faltan las cotas de formato (H2) |
| Los 16 códigos de error y los 9 códigos de fallo de `partidas_no_validas` | `CODIGOS_PLANIFICACION` y `CODIGOS_FALLO` (`:25-55`) | Sí, 16/16 y 9/9 |
| Códigos de aviso | `CODIGOS_AVISO` (`:58-67`) | **No: 3 de 8** (H1) |
| Ajustes: llave `false` comprobada en la ruta tras validar; tope 8.000 que solo cuenta partidas nombradas y no capítulos; commit con `DOMAIN_WRITE`, credenciales y `ALLOWED_WRITE_DATABASES` | `settings.py:204-212`, `function_app.py:582,609-617`, `planificacion_models.py:225-227`, use case `:280-305` | Sí |
| Orden de las seis operaciones, «nunca acorta», `0` finales más allá de N, editada en un paquete | `plan_de_cabecera` (`statements:556-644`) | Sí |
| Conversión (exacta / 8 decimales, T = R_deci(can·R_decp(pre)), tolerancias 0,0001 y 0,01, `1` exacto, 2,5) | `statements:665-760`, `:681-686` | Sí |
| Respuesta: `ok`, `estado`, `cabecera` (`acciones`, antes y después, `movimiento`), contadores, `partidas`, `paquetes` (`editada`, `sin_fila`) | use case `:163-202` | Sí |
| Applocks, `UPDLOCK, HOLDLOCK` en EP1, EP2 y EP5, `UPDATE` condicionado, bloques de 1.000, `log ope 6` «Acción : Planificación temporal (API)» con solo cifras, relectura | `statements:68-92,907-963`, use case `:444-513` | Sí |
| Ejemplos A, B y C (OBRA PRUEBA 5) | Los reproduje con `plan_de_cabecera` | Sí: 20260601/N 9; 20260201/N 11 con P `0\|0\|0\|0\|0.5\|1\|0\|0\|0\|0\|0`; N 12; `fin` 202611 no hace nada |

**`presupuesto.yaml`, validado con PyYAML 6.0.3** (el `.venv` no lo trae; usé el Python 3.12 del sistema): 9 ficheros y 77
reglas en la carpeta, sin códigos repetidos, y todos los `ver:` resuelven (`DM-PLANIF-LECTURA` está en
`datamart_presupuesto.yaml` y `S-ESC-TRANSACCION-Y-RELECTURA` en `escritura.yaml`). Cada regla de `presupuesto.yaml` trae los
9 campos del README, `medido` incluido, con severidad válida y sin claves de más; el árbol coincide con `0acccac`.

**Fidelidad del YAML frente a M116 y M117:** las tres reglas son fieles (una observación en H4).
- La lectura del escritorio en `-ACUMULADO` repite los puntos 1-5 de M116: acumulado, 0 intermedio, 0 final, no valida, recorta.
- Que cambiar el inicio solo toca `plafec` y alargar solo `planif`, en `-CABECERA`, sale de los pasos 2, 3 y 3 bis de M116.
- `-ESCRIBIR` dice que el escritorio desplaza una partida con `0|` delante y que no hay «desplazar capítulo», como M117.

## Hallazgos

- **H1 · media · bloquea.** §8.13 solo nombra `reparto_no_suma_total`, `lectura_datamart_distinta` y `redondeo_de_planif`.
  Faltan `planificacion_movida`, `planificacion_adelantada`, `planificacion_alargada`, `paquete_movido` y `paquete_sin_reparto`
  (0 apariciones en `sigrid_api.md`), y la forma de todos. `paquete_sin_reparto` es la única señal de que un paquete pedido
  no se ha movido.
- **H2 · baja.** La tabla de la petición no da las cotas de R2, y sin ellas el consumidor recibe un 400 sin `codigo` y sin
  saber por qué:
  - `valor`: en `porcentaje`, ≤ 6 decimales y |valor| ≤ 10^6; en `importe`, ≤ 2 decimales y |valor| ≤ 10^12.
  - `unidad` es obligatoria si hay `partidas`.
  - `partida`, `capitulo` y `empresa` deben ser > 0, y `codigo` y `codigo_capitulo` de 1 a 24 caracteres.
  - Los meses van como AAAAMM, de 2000 a 2100, y una partida no repite mes.
- **H3 · baja.** Los ejemplos de §8.13 se escriben `{"inicio": …}` y `{"fin": …}`, sin la clave `cabecera`. Copiados en la raíz
  dan 400: lo comprobé con `PlanificacionRequest`. Hay que escribirlos `"cabecera": {…}`.
- **H4 · baja.** `S-PRE-PLANIF-ESCRIBIR` copia el contrato de seis pasos del endpoint, cuando el README dice «no es
  documentación de un endpoint» y su regla 1 que una regla vive en un solo sitio; tampoco enlaza a `sigrid_api.md` §8.13.
  Además, el título y el resumen dicen «exactamente N posiciones» como bloqueante, pero F-026 deja las desplazadas con ≤ N y
  M116.5 mide que Sigrid recorta. Y el `motivo` («lo lee el datamart con otro horizonte») choca con M116: el datamart no lee N,
  y una cadena corta se lee igual (M115).
- **H5 · baja (C3 ter).** `progress/spec_F-026_v6.md:1` sigue titulado «pendiente de aprobación del humano», aunque su línea 71
  dice que está aprobada. La sección «decisiones abiertas» no marca cada una como resuelta, y cita «ejemplos A-F» cuando son A-G.
- **H6 · baja (C3 ter).** «Opción A del humano» (`design.md:194`, `:228`; también en `95fecf9`) no dice cuál era la opción B en
  ningún documento versionado. Se entiende que A = mantener R11d, pero la alternativa no se puede rastrear.
- **O1 · observación, para el encargo de C4.** En `features.json`, F-026 tiene el criterio «…o reparto incoherente rechazados
  con código». Desde D3 (b) y D9 (b), el reparto no se rechaza: solo `total_partida_cero`. Conviene alinearlo.
- **O2 · observación, push.** La `main` local de `azure-apps` va **3 por delante** de `origin/main`: `838c2e1` y `f0bd9a8` son de
  F-089 de `partes` (otro proyecto) y el tercero es `0acccac`. El push del humano subirá los tres, y el resumen final debe decirlo.
- **O3 · observación, preexistente.** El nombre de persona de la descripción de F-020 viene de `dev` (`ed707dd`): no es de F-026.

## Cambios requeridos

1. **(H1)** En `azure-apps/sigrid_api.md` §8.13, tras «Respuesta», añadir un párrafo «Avisos (no rechazan)» con los 8 códigos y
   sus campos, tal como los emite el código:
   - `planificacion_movida` {`inicio_anterior`, `inicio`, `meses`} (`statements:579`)
   - `planificacion_adelantada` {`meses`, `filas_desplazadas`} (`:608`)
   - `paquete_sin_reparto` {`indice`} (`:616`)
   - `paquete_movido` {`indice`, `inicio_anterior`, `inicio`, `meses`, `partidas`} (`:623`)
   - `planificacion_alargada` {`periodos_anteriores`, `periodos`} (`:631`)
   - `reparto_no_suma_total` {`partida`, `esperado`, `suma`, `diferencia`} (`:828`)
   - `lectura_datamart_distinta` {`partida`, `meses`: [{`mes`, `acumulado`, `datamart`, `motivo`: `negativo` \|
     `cero_tras_positivo` \| `mayor_250`}]} (`:843`)
   - `redondeo_de_planif` {`partida`, `mes`, `diferencia`} (`:847`)

   Va en un commit aparte en `azure-apps`, con `pull --rebase` antes, y su SHA en `impl_F-026.md`.
2. **Recomendado, en el mismo commit:** H2 (una línea de cotas en la tabla de la petición), H3 (la clave `cabecera` en los
   ejemplos) y H4 (en `S-PRE-PLANIF-ESCRIBIR`, enlazar §8.13, matizar «N posiciones» y el `motivo`).
3. **Recomendado, en `sigrid-api`:** H5 (título y decisiones de `spec_F-026_v6.md`) y H6 (decir cuáles eran las opciones A y B
   en `design.md` §9). O1 queda para quien revise C4.

## Automejora (propuesta, no aplicada)

En el último checkbox de C3 quater de `CHECKPOINTS.md`, añadir «y el contrato documentado contrastado campo a campo con el
código: campos, códigos de error **y de aviso**», para que H1 sea un fallo explícito y no dependa de leer `design.md` §4.
