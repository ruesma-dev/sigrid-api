Revisión del commit de `azure-apps` 1877cd0 (C3 quater), contra la rama a HEAD 43d9a6f

# F-023 · Revisión del commit de azure-apps

**Veredicto: APPROVED.** Se cumple la condición C3 quater del APROBADO de `progress/review_F-023.md` (0db6461).
Solo lectura: ni `init.sh`, ni suites, ni campañas, ni nada contra Sigrid o la API, como pedía el encargo.

## Comprobaciones

- [x] **(1) Fiel a lo que expone y consume F-023.** Contrastado con el código de la rama, no solo con el texto de origen:
  - Llaves y topes: `config/settings.py:224-227`, con `false`, 10.000, 2.000 y 120 como en §4. La llave se comprueba dos
    veces: en la ruta tras validar el cuerpo (`function_app.py:681`, `_exigir_escritura_de_presupuesto`) y en el caso de
    uso antes de leer (`_exigir_llaves`, que exige además `SIGRID_DOMAIN_WRITE_ENABLED`, credenciales rw y
    `ALLOWED_WRITE_DATABASES`). `demasiados_nodos` salta también en previa y `demasiadas_filas` solo con `commit`
    (`presupuesto_statements.py:928-938`).
  - Ruta `sigrid/presupuesto`, POST, `AuthLevel.FUNCTION`. Cuerpo inválido: 400 «Solicitud invalida.» sin `input` ni `ctx`.
  - Catálogos: comparé por programa `CODIGOS_PRESUPUESTO`, `CODIGOS_FALLO` y `CODIGOS_AVISO` de
    `domain/models/presupuesto_models.py` con §8.14. Coinciden exactamente: 15 errores, 18 fallos y 9 avisos, sin uno de
    más ni de menos.
  - Petición: `extra="forbid"`, ámbitos 3/5/7, fase 0, `referencia_externa` 1-40 sin `|` ni saltos, resumen 1-128,
    unidad ≤ 8, texto ≤ 32.000, tipos de línea 3, 4, 8, 9, 10, 11 y 13, huella de 16 hex, `linea` y `huella` juntas, y
    `rendimiento` obligatorio en una línea nueva. Todo coincide con §8.14.
  - Respuesta: los campos de `respuesta()` (`update_presupuesto_use_case.py:132-176`) son los de §8.14.
  - Transacción (§7.6): los applocks `SIGRID_PRESUP_/SIGRID_PLANIF_<obr.ide>` y `SIGRID_IDE_obrparpar/obrparpre/log`, el
    `pos` + 128, solo `UPDATE … can` en `dncpro`, ningún `DELETE` y el `log` «Acción : Presupuesto (API)» están en el
    código.
  - Consumidores (§10): figura el consumidor previsto, y el efecto en la lectura de `datamart-seg-anual` consta sin cambio
    de contrato.
  - Contra el texto de origen (`progress/azure-apps_F-023.md`), comparado palabra a palabra: los 7 bloques entran
    completos y solo cambia el estado.
- [x] **(2) Estado.** En las cinco piezas de `sigrid_api.md` y en la cabecera del YAML dice «revisada (APROBADO del
  reviewer), pendiente de integración y de despliegue». §4 y §8.14 dicen que se desplegará con
  `SIGRID_PRESUPUESTO_WRITE_ENABLED=false`.
- [x] **(3) Alcance.** El commit toca solo `sigrid_api.md` y `sigrid_conocimiento/presupuesto.yaml`, ambos con dueño
  `sigrid-api` (README de `sigrid_conocimiento`). No toca ni `mcp_sigrid.md`, ni `datamart_seg_anual.md`, ni los
  `datamart_*.yaml`. Es un commit aparte y sin mezclas.
- [x] **(4) Sin secretos.** Busqué en las líneas añadidas IP, GUID, `password`/`secret`/`key=`/`code=`, `AccountKey` y
  dominios de Azure: ninguna aparición.
- [x] **(5) YAML.** Parsea con PyYAML (la del venv de `datamart-seg-anual`; el sistema no la tiene). Resultado:
  - ningún `codigo` repetido en la carpeta;
  - todos los `ver:` de los 8 ficheros resuelven, incluido `DM-DESCOMPUESTO-ORIGEN`, que está en `datamart_presupuesto.yaml`;
  - las 4 reglas nuevas tienen el esquema de la carpeta, con severidad y `aplica_a` válidos.
- [x] **(6) Clave `mcp-sigrid`.** No figura en la documentación de F-023, y es lo correcto: §8.12 y §8.13 solo la
  anotan («La función lleva la clave `mcp-sigrid`») una vez desplegadas, y F-023 no lo está. Queda como **paso de
  despliegue**: poner la clave en la función, avisar a Fermín con el contrato (§8.14) y, ese día, añadir la línea a §8.14
  y al consumidor `mcp-sigrid` de §10. Hoy solo lo recuerda la observación O4 de `review_F-023.md`. No está ni en `tasks.md`
  (T22), ni en `verificacion_manual.md`, ni en `current.md`: ver A1.

## Observaciones (no bloquean)

- **A1.** El paso de la clave `mcp-sigrid` y el aviso a Fermín debería constar en la lista de despliegue de T22
  (`tasks.md` o `verificacion_manual.md`), para que no dependa de que alguien relea O4.
- **A2.** `presupuesto.yaml`, `S-PRE-ESCRIBIR-PRESUPUESTO.resumen`: «medición, precio y descomposición de la fase 0 en
  COSTE (3), CERTIFICACIÓN (5) y VENTA (7)» puede leerse como si en COSTE también se escribiera la descomposición. No es
  así, y lo aclaran `S-PRE-DES-ESCRIBIR` y §8.14. Se arreglaría con «descomposición en 5 y 7» en el próximo commit del
  documento.
- **A3.** A §8.14 le faltan dos cosas que ya dicen otras secciones: el 400 «Solicitud no procesable.» de un cuerpo que no
  es JSON, y el envoltorio `ok` de la respuesta, que §8.13 sí nombra.
- **A4.** El push de `azure-apps` llevará **dos** commits: el 1877cd0 y el 7bbcf75 (F-054 de `datamart-seg-anual`, ajeno
  a F-023). Antes, `git -C C:\Users\pgris\PycharmProjects\azure-apps pull --rebase` y luego `push`.
- **A5.** Fuera de azure-apps: la cabecera de `specs/F-023-presupuesto-obra/requirements.md` sigue diciendo «v5, pendiente
  de aprobación», cuando `progress/current.md` la da por aprobada el 2026-12-16.
