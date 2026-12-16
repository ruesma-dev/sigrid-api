<!-- progress/verificacion_F-020.md -->
# F-020 · Verificación contra lo desplegado (T18 y T19)

Desplegada por el humano el 2026-11-29 desde `dev` (`633c38a`), función `sigrid_comparativo` en la lista. Guion:
`specs/F-020-alta-comparativo/verificacion_manual.md`. Todo lo de T18 son lecturas por `sql/read` y previas (`commit` false).

## §0 · App Settings

- Tras el despliegue no había ningún `SIGRID_COMPARATIVO_*` en Azure: llave de grabación **cerrada** por defecto y sin prefijos.
- Con el OK del humano (2026-11-29) se puso `SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA=["CMP-"]` y se releyó. La llave
  `SIGRID_COMPARATIVO_WRITE_ENABLED` sigue sin existir (cerrada). Topes sin tocar (400 / 20 / 1200).
- Sin prefijo, las cuatro previas daban 400 `referencia_no_permitida` (comprobado antes de ponerlo).

## §2 · Previas (T18, 2026-11-29)

Recuento de `con`: 20.840 comparativos (`tip` 46) y 74.604 ofertas (`tip` 12), **idéntico antes y después**.

| Previa | Resultado | Esperado |
|---|---|---|
| A · obra 0727, serie `<OBR>` (199), actividad `SM99`; OBJETIVO (una línea sin IVA), OFICINA TÉCNICA (`dto` 10 %, estado 3) y un `prv` con `I21RCC` y los precios en otro orden | 200 `previsto`, `committed` false; `cod` `0727.0_0053`; ofertas `OC26/8738`-`8740`; filas `con` 4, `com` 1, `comlin` 2, `dco` 3, `dcopro` 6, `comprv` 3, `rac` 1, `log` 5; aviso `cod_provisional` | igual |
| B · obra 0725, serie `COM<aa>/` (114), actividad `MA06`; el tercer ofertante es un `ref` invitado de la empresa | 200 `previsto`; `cod` `COM26/0016`; las mismas filas; aviso `cod_provisional` | igual |
| C · A con `totales.total` 160,51 en la primera oferta | 400 `ofertas_no_validas`; oferta 0: `totales_no_cuadran`, regla T4, `campo` `totales.total`, `esperado` 160,5, `diferencia` 0,01 | igual |
| D · A con `empresa` 31 | 400 `empresa_en_ute` | igual |
| E · `commit: true` con la llave cerrada (2026-11-30, cuerpo de la 0404) | 400 `escritura_comparativos_deshabilitada`; recuento igual antes y después (20.848 / 74.622) | igual |

**T18: correcta.**

## §3 · Grabación de prueba (T19)

**Autorizada expresamente por el humano el 2026-11-29**, con estos datos: obra de pruebas 0404, usuario `prueba`, referencia
`CMP-PRUEBA-F020-0404-1`, serie `<OBR>`, actividad `SM08`, necesidades 121998 y 121997, ofertas de OBJETIVO, OFICINA TÉCNICA y el
proveedor del contrato de pruebas (ficha `2643`), importes de 148 a 180.

- Previa de ese cuerpo exacto (2026-11-29): 200 `previsto`, `cod` `0404.0_0013`, las mismas filas que A; avisos
  `necesidad_en_otro_comparativo` (dos, las dos necesidades ya están en comparativos de 2020) y `cod_provisional`.
- **Sin grabar todavía.** El guion pide hacerlo fuera de horas de oficina (es la primera transacción real del endpoint, con
  applocks sobre la numeración). Pasos: abrir la llave, una sola llamada con `commit: true`, releer (M80-M84, M96), duración de la
  traza, repetición idempotente y con otro `resumen`, cerrar la llave; el humano lo revisa y lo anula en el escritorio.
