# config/settings.py
from __future__ import annotations

import json
from functools import lru_cache
from typing import Annotated, Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

#: F-008 enmienda 1 (R54): largo maximo del `producto` de una clave forzada.
LARGO_MAXIMO_PRODUCTO = 24


class _ParesJson(list):
    """Los pares `(clave, valor)` de un objeto JSON, en orden y con repeticiones,
    tal como los entrega `json.loads(..., object_pairs_hook=...)`."""


class Settings(BaseSettings):
    sql_driver: str = Field(..., alias="SQL_DRIVER")
    sql_server_host: str = Field(..., alias="SQL_SERVER_HOST")
    sql_server_port: int = Field(..., alias="SQL_SERVER_PORT")

    # --- Credenciales de LECTURA (ro_user) ---
    sql_server_username: str = Field(..., alias="SQL_SERVER_USERNAME")
    sql_server_password: str = Field(..., alias="SQL_SERVER_PASSWORD")

    # --- Credenciales de ESCRITURA (user_rw); opcionales ---
    sql_server_write_username: str | None = Field(default=None, alias="SQL_SERVER_WRITE_USERNAME")
    sql_server_write_password: str | None = Field(default=None, alias="SQL_SERVER_WRITE_PASSWORD")

    default_query_timeout_seconds: int = Field(30, alias="DEFAULT_QUERY_TIMEOUT_SECONDS")
    max_query_timeout_seconds: int = Field(120, alias="MAX_QUERY_TIMEOUT_SECONDS")
    # Techo del tope de consulta de sql/read y de las lecturas de dominio (F-013 R2, R4):
    # como mucho el corte de 230 s del balanceador (decision del humano, 2026-12-16).
    # Recorta, no rechaza: la peticion se valida contra MAX_QUERY_TIMEOUT_SECONDS.
    query_timeout_ceiling_seconds: int = Field(
        230, alias="QUERY_TIMEOUT_CEILING_SECONDS", ge=1, le=230
    )

    default_max_rows: int = Field(200, alias="DEFAULT_MAX_ROWS")
    max_allowed_rows: int = Field(1000, alias="MAX_ALLOWED_ROWS")
    max_inline_binary_bytes: int = Field(65536, alias="MAX_INLINE_BINARY_BYTES")

    allowed_databases: list[str] = Field(default_factory=list, alias="ALLOWED_DATABASES")
    allowed_query_prefixes: list[str] = Field(default_factory=list, alias="ALLOWED_QUERY_PREFIXES")

    # --- Escritura generica (endpoint sql/write) ---
    allowed_write_databases: list[str] = Field(default_factory=list, alias="ALLOWED_WRITE_DATABASES")
    allowed_write_prefixes: list[str] = Field(default_factory=list, alias="ALLOWED_WRITE_PREFIXES")

    default_write_timeout_seconds: int = Field(30, alias="DEFAULT_WRITE_TIMEOUT_SECONDS")
    max_write_timeout_seconds: int = Field(120, alias="MAX_WRITE_TIMEOUT_SECONDS")

    default_max_affected_rows: int = Field(200, alias="DEFAULT_MAX_AFFECTED_ROWS")
    max_affected_rows: int = Field(1000, alias="MAX_AFFECTED_ROWS")

    # --- Batch de escritura ---
    # Numero maximo de sentencias por peticion sql/write y uso de
    # fast_executemany de pyodbc para los parameter_sets (executemany).
    max_statements_per_batch: int = Field(20, alias="MAX_STATEMENTS_PER_BATCH")
    use_fast_executemany: bool = Field(True, alias="USE_FAST_EXECUTEMANY")

    require_where_on_update_delete: bool = Field(True, alias="REQUIRE_WHERE_ON_UPDATE_DELETE")

    # --- Alta de DOMINIO en Sigrid (lineas de contrato, etc.) ---
    sigrid_domain_write_enabled: bool = Field(False, alias="SIGRID_DOMAIN_WRITE_ENABLED")
    applock_timeout_ms: int = Field(10000, alias="APPLOCK_TIMEOUT_MS")
    domain_write_max_retries: int = Field(3, alias="DOMAIN_WRITE_MAX_RETRIES")

    # Empleado (empide) por defecto en la cabecera de un albaran creado por la
    # API; sobreescribible por peticion. 2425207 = GRIS MARTINEZ, PABLO.
    sigrid_albaran_empide: int = Field(2425207, alias="SIGRID_ALBARAN_EMPIDE")

    # --- Adjuntar un documento a un concepto (endpoint sigrid/concepto-grafico) ---
    # Los siete defectos son CERRADOS: con ellos el endpoint responde
    # 'escritura_documental_deshabilitada' y ninguna lista blanca admite nada.
    # Abrirlo es un acto deliberado de configuracion, no un descuido.
    sigrid_document_write_enabled: bool = Field(False, alias="SIGRID_DOCUMENT_WRITE_ENABLED")
    # Base DOCUMENTAL (ruesma_rep). Vacia = endpoint apagado, tambien en dry-run.
    # NO se anade a ALLOWED_WRITE_DATABASES: sql/write sigue sin poder nombrarla.
    sigrid_document_write_database: str = Field("", alias="SIGRID_DOCUMENT_WRITE_DATABASE")
    sigrid_document_max_bytes: int = Field(10485760, alias="SIGRID_DOCUMENT_MAX_BYTES")
    # Firmas binarias admitidas, comparadas como bytes ASCII contra el principio
    # del fichero decodificado.
    sigrid_document_allowed_magic: list[str] = Field(
        default_factory=lambda: ["%PDF-"], alias="SIGRID_DOCUMENT_ALLOWED_MAGIC"
    )
    # Listas blancas de con.tip (tipo de concepto) y de gra.gratipide (clase de
    # grafico). Vacias = no se admite ningun concepto ni ninguna clase.
    sigrid_document_allowed_contip: list[int] = Field(
        default_factory=list, alias="SIGRID_DOCUMENT_ALLOWED_CONTIP"
    )
    sigrid_document_allowed_gratipide: list[int] = Field(
        default_factory=list, alias="SIGRID_DOCUMENT_ALLOWED_GRATIPIDE"
    )
    sigrid_document_write_timeout_seconds: int = Field(
        120, alias="SIGRID_DOCUMENT_WRITE_TIMEOUT_SECONDS"
    )

    # --- Alta de partes de reclamacion en lote (endpoint sigrid/partes-reclamacion) ---
    # Defectos CERRADOS: sin interruptor no hay commit, y con la lista de
    # prefijos vacia toda referencia externa se rechaza (tambien en dry-run).
    # En despliegue: SIGRID_RECLAMACION_PREFIJOS_REFERENCIA=["PVI-"] (Q1 de F-006).
    sigrid_reclamacion_write_enabled: bool = Field(False, alias="SIGRID_RECLAMACION_WRITE_ENABLED")
    sigrid_reclamacion_max_partes: int = Field(50, alias="SIGRID_RECLAMACION_MAX_PARTES")
    sigrid_reclamacion_prefijos_referencia: list[str] = Field(
        default_factory=list, alias="SIGRID_RECLAMACION_PREFIJOS_REFERENCIA"
    )
    # El balanceador corta a los 230 s: pasado este presupuesto no se empieza
    # ningun parte mas y los restantes vuelven como `no_procesado`.
    sigrid_reclamacion_presupuesto_segundos: int = Field(
        150, alias="SIGRID_RECLAMACION_PRESUPUESTO_SEGUNDOS"
    )

    # --- Alta de albaranes de compra, modo extendido (F-009, R10) ---
    # Los seis defectos son CERRADOS: sin interruptor no hay commit (tampoco en
    # el clasico ni en albaran-directo, R8); con los prefijos vacios toda
    # referencia se rechaza; sin productos ni naturalezas no hay lineas sin
    # vincular; sin empresas no se encuentra ninguna obra. Todo tambien en
    # dry-run. Despliegue (T19), SOLO en JSON: ["ALB-"], ["MA9999", "QA9999",
    # "XA9999"] y [1]; el forzado de naturalezas (F-008 enmienda 1), `{}` salvo excepciones.
    sigrid_albaran_write_enabled: bool = Field(False, alias="SIGRID_ALBARAN_WRITE_ENABLED")
    sigrid_albaran_prefijos_referencia: list[str] = Field(
        default_factory=list, alias="SIGRID_ALBARAN_PREFIJOS_REFERENCIA"
    )
    sigrid_albaran_productos_sin_contrato: list[str] = Field(
        default_factory=list, alias="SIGRID_ALBARAN_PRODUCTOS_SIN_CONTRATO"
    )
    sigrid_albaran_empresas_obra: list[int] = Field(
        default_factory=list, alias="SIGRID_ALBARAN_EMPRESAS_OBRA"
    )
    sigrid_albaran_max_lineas: int = Field(100, alias="SIGRID_ALBARAN_MAX_LINEAS")
    # F-008 enmienda 1 (R49, R54): naturaleza (auxpronat.cod) FORZADA de las
    # lineas sin vincular, por `"<emp>:<producto>"`; sin clave, la de la ficha
    # del producto. Sustituye a SIGRID_ALBARAN_NATURALEZA_POR_PRODUCTO, que se
    # deja de leer (si sigue en Azure, `extra="ignore"` la ignora y arranca).
    # `NoDecode`: el texto del entorno llega TAL CUAL al validador; si lo
    # decodificara pydantic-settings, un `{"A": "x", "A": "y"}` perderia la
    # clave repetida antes de que nadie pudiera rechazarlo.
    sigrid_albaran_naturaleza_forzada: Annotated[dict[str, str], NoDecode] = Field(
        default_factory=dict, alias="SIGRID_ALBARAN_NATURALEZA_FORZADA"
    )

    # --- Registro de la proforma de mes del jefe de obra (F-007, R4) ---
    # Los cinco defectos son CERRADOS, como los de albaranes: sin interruptor no
    # hay commit; con los prefijos vacios toda referencia se rechaza (tambien en
    # dry-run); sin productos ni naturalezas solo valen los productos del
    # contrato. La obra se resuelve en SIGRID_ALBARAN_EMPRESAS_OBRA. Despliegue
    # (D11), SOLO en JSON: ["PRF-"], ["SM9999", "SB9999", "SM370001"] y
    # {"SM9999": "SM99", "SB9999": "SB99", "SM370001": "SM37"}.
    sigrid_proforma_write_enabled: bool = Field(False, alias="SIGRID_PROFORMA_WRITE_ENABLED")
    sigrid_proforma_prefijos_referencia: list[str] = Field(
        default_factory=list, alias="SIGRID_PROFORMA_PREFIJOS_REFERENCIA"
    )
    sigrid_proforma_productos_sin_contrato: list[str] = Field(
        default_factory=list, alias="SIGRID_PROFORMA_PRODUCTOS_SIN_CONTRATO"
    )
    # `NoDecode` por lo mismo que el mapeo de albaranes: claves repetidas visibles.
    sigrid_proforma_naturaleza_por_producto: Annotated[dict[str, str], NoDecode] = Field(
        default_factory=dict, alias="SIGRID_PROFORMA_NATURALEZA_POR_PRODUCTO"
    )
    sigrid_proforma_max_lineas: int = Field(500, alias="SIGRID_PROFORMA_MAX_LINEAS")
    # F-016 (R4, D10): llave PROPIA del commit a origen, ademas de las de F-007.
    # Con la de proformas abierta para el mes, el modo a origen no graba hasta
    # verificarlo en la UI (V9). Defecto CERRADO.
    sigrid_proforma_origen_enabled: bool = Field(False, alias="SIGRID_PROFORMA_ORIGEN_ENABLED")

    # --- Alta de facturas de compra FR y FRGG, sin contabilidad (F-008) ---
    # Defectos CERRADOS o vacios: sin la llave no hay commit (ninguna otra la
    # abre, R4); sin prefijos toda referencia se rechaza (R6); sin productos,
    # IVAs o prefijos de cuenta no vale ninguna linea sin origen de esa clase
    # (R24-R26). La obra se resuelve en SIGRID_ALBARAN_EMPRESAS_OBRA. Despliegue
    # (design §4), SOLO en JSON: ["FAC-"], los seis productos de F-009/F-007,
    # los siete IVAs con los NDED y ["6"].
    sigrid_factura_write_enabled: bool = Field(False, alias="SIGRID_FACTURA_WRITE_ENABLED")
    sigrid_factura_prefijos_referencia: list[str] = Field(
        default_factory=list, alias="SIGRID_FACTURA_PREFIJOS_REFERENCIA"
    )
    sigrid_factura_max_lineas: int = Field(500, alias="SIGRID_FACTURA_MAX_LINEAS")
    sigrid_factura_productos_sin_origen: list[str] = Field(
        default_factory=list, alias="SIGRID_FACTURA_PRODUCTOS_SIN_ORIGEN"
    )
    # Enmienda 1 (R54): forzado por `"<emp>:<producto>"`, como el de albaranes;
    # sustituye a SIGRID_FACTURA_NATURALEZA_POR_PRODUCTO (ya no se lee).
    sigrid_factura_naturaleza_forzada: Annotated[dict[str, str], NoDecode] = Field(
        default_factory=dict, alias="SIGRID_FACTURA_NATURALEZA_FORZADA"
    )
    sigrid_factura_ivas: list[str] = Field(default_factory=list, alias="SIGRID_FACTURA_IVAS")
    sigrid_factura_cuentas_gasto_prefijos: list[str] = Field(
        default_factory=list, alias="SIGRID_FACTURA_CUENTAS_GASTO_PREFIJOS"
    )

    # --- Alta de un comparativo con sus ofertas (F-020) ---
    # Solo llave, prefijos y topes TECNICOS (R37): ningun ajuste de negocio. La
    # llave CERRADA (ninguna otra la abre, R4) y los prefijos vacios (toda
    # referencia se rechaza, tambien en previa, R6). Topes por encima del
    # maximo medido en 2026 (354 lineas, 19 ofertas, 1.030 lineas de oferta, M93).
    sigrid_comparativo_write_enabled: bool = Field(False, alias="SIGRID_COMPARATIVO_WRITE_ENABLED")
    sigrid_comparativo_prefijos_referencia: list[str] = Field(
        default_factory=list, alias="SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA"
    )
    sigrid_comparativo_max_lineas: int = Field(400, alias="SIGRID_COMPARATIVO_MAX_LINEAS")
    sigrid_comparativo_max_ofertas: int = Field(20, alias="SIGRID_COMPARATIVO_MAX_OFERTAS")
    sigrid_comparativo_max_lineas_oferta: int = Field(
        1200, alias="SIGRID_COMPARATIVO_MAX_LINEAS_OFERTA"
    )

    # --- Planificacion valorada de la fase 0 (F-026) ---
    # Solo la llave y el tope TECNICO de partidas nombradas (R4, R7, R29). La
    # llave CERRADA: ninguna otra la abre. Tope por encima del maximo medido
    # (3.361 partidas por obra y ambito, M114). Tolerancias, cotas y los 120
    # periodos son constantes medidas del codigo, no ajustes.
    sigrid_planificacion_write_enabled: bool = Field(
        False, alias="SIGRID_PLANIFICACION_WRITE_ENABLED"
    )
    sigrid_planificacion_max_partidas: int = Field(8000, alias="SIGRID_PLANIFICACION_MAX_PARTIDAS")

    # --- Presupuesto de obra en fase 0 (F-023) ---
    # La llave CERRADA (R4): ninguna otra la abre. Topes hasta medir en T23 (D24):
    # previa hasta 10.000 nodos (D11), confirmacion hasta 2.000 filas a escribir
    # y 120 s de presupuesto de tiempo, por debajo de los 230 s del balanceador.
    sigrid_presupuesto_write_enabled: bool = Field(False, alias="SIGRID_PRESUPUESTO_WRITE_ENABLED")
    sigrid_presupuesto_max_nodos: int = Field(10000, alias="SIGRID_PRESUPUESTO_MAX_NODOS")
    sigrid_presupuesto_max_filas_commit: int = Field(2000, alias="SIGRID_PRESUPUESTO_MAX_FILAS_COMMIT")
    sigrid_presupuesto_segundos: int = Field(120, alias="SIGRID_PRESUPUESTO_SEGUNDOS")

    model_config = SettingsConfigDict(
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator(
        "allowed_databases",
        "allowed_query_prefixes",
        "allowed_write_databases",
        "allowed_write_prefixes",
        "sigrid_document_allowed_magic",
        "sigrid_reclamacion_prefijos_referencia",
        "sigrid_albaran_prefijos_referencia",
        "sigrid_albaran_productos_sin_contrato",
        "sigrid_proforma_prefijos_referencia",
        "sigrid_proforma_productos_sin_contrato",
        "sigrid_factura_prefijos_referencia",
        "sigrid_factura_productos_sin_origen",
        "sigrid_factura_ivas",
        "sigrid_factura_cuentas_gasto_prefijos",
        "sigrid_comparativo_prefijos_referencia",
        mode="before",
    )
    @classmethod
    def parse_string_list(cls, value: Any) -> list[str]:
        if value is None:
            return []

        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]

        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []

            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        return [str(item).strip() for item in parsed if str(item).strip()]
                except Exception:
                    pass

            return [item.strip() for item in raw.split(",") if item.strip()]

        raise ValueError(f"Formato no soportado para lista: {value!r}")

    @field_validator(
        "sigrid_document_allowed_contip",
        "sigrid_document_allowed_gratipide",
        "sigrid_albaran_empresas_obra",
        mode="before",
    )
    @classmethod
    def parse_int_list(cls, value: Any) -> list[int]:
        """
        Lista blanca de enteros, en JSON (`[708]`) o en CSV (`708,707`), como
        `parse_string_list` pero exigiendo enteros.

        Ante un valor que no se entiende NO degrada a lista vacia: falla al
        arrancar. Una lista blanca mal escrita que quedara en `[]` cerraria la
        puerta, si; pero una que quedara a medias la abriria a medias sin que
        nadie se enterase, y ese es el fallo que no se puede permitir.
        """
        if value is None:
            return []

        if isinstance(value, list):
            crudos = [str(item).strip() for item in value]
        elif isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = None
                if not isinstance(parsed, list):
                    raise ValueError(f"Formato no soportado para lista de enteros: {value!r}")
                crudos = [str(item).strip() for item in parsed]
            else:
                crudos = [item.strip() for item in raw.split(",")]
        else:
            # ValueError y no TypeError a proposito: pydantic convierte el
            # primero en un ValidationError legible y deja escapar el segundo.
            raise ValueError(  # noqa: TRY004
                f"Formato no soportado para lista de enteros: {value!r}"
            )

        enteros: list[int] = []
        for crudo in crudos:
            if not crudo:
                continue
            try:
                enteros.append(int(crudo))
            except ValueError:
                raise ValueError(
                    f"'{crudo}' no es un entero: revisa la lista blanca."
                ) from None
        return enteros

    @field_validator("sigrid_proforma_naturaleza_por_producto", mode="before")
    @classmethod
    def parse_string_dict(cls, value: Any) -> dict[str, str]:
        """
        Mapeo de textos en JSON (`{"MA9999": "MA99"}`), con claves y valores
        recortados y no vacios. Vacio o ausente => `{}`.

        Como `parse_int_list`, ante lo que no entiende NO degrada a `{}`: falla
        al arrancar. CSV, lista, texto suelto, valores que no son texto, vacios
        o claves repetidas (tambien tras recortar) son un error de
        configuracion, y un mapeo a medias abriria a medias las lineas sin
        vincular sin que nadie se enterase.
        """
        if value is None:
            return {}

        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return {}
            try:
                pares = json.loads(raw, object_pairs_hook=_ParesJson)
            except json.JSONDecodeError:
                raise ValueError(
                    f"Formato no soportado para el mapeo (debe ser un objeto JSON): {value!r}"
                ) from None
            if not isinstance(pares, _ParesJson):
                # Solo un objeto JSON sale como `_ParesJson` (con sus pares en
                # orden y sin perder las claves repetidas): `[]`, una lista o
                # un texto suelto no son un mapeo.
                raise ValueError(  # noqa: TRY004 (ValueError a proposito, ver abajo)
                    f"Formato no soportado para el mapeo (debe ser un objeto JSON): {value!r}"
                )
        elif isinstance(value, dict):
            pares = list(value.items())
        else:
            # ValueError y no TypeError: pydantic lo convierte en un
            # ValidationError legible (ver `parse_int_list`).
            raise ValueError(  # noqa: TRY004
                f"Formato no soportado para el mapeo (debe ser un objeto JSON): {value!r}"
            )

        mapeo: dict[str, str] = {}
        for clave, valor in pares:
            if not isinstance(clave, str) or not isinstance(valor, str):
                raise ValueError(  # noqa: TRY004 (ValueError a proposito, ver abajo)
                    f"El mapeo solo admite textos: {clave!r}: {valor!r}."
                )
            clave_limpia, valor_limpio = clave.strip(), valor.strip()
            if not clave_limpia or not valor_limpio:
                raise ValueError(f"El mapeo no admite textos vacios: {clave!r}: {valor!r}.")
            if clave_limpia in mapeo:
                raise ValueError(f"Clave repetida en el mapeo: {clave_limpia!r}.")
            mapeo[clave_limpia] = valor_limpio
        return mapeo

    @field_validator(
        "sigrid_albaran_naturaleza_forzada",
        "sigrid_factura_naturaleza_forzada",
        mode="before",
    )
    @classmethod
    def parse_naturaleza_forzada(cls, value: Any) -> dict[str, str]:
        """
        F-008 enmienda 1 (R54): el mapeo de `parse_string_dict` (objeto JSON de
        textos no vacios, sin claves repetidas) con claves `<emp>:<producto>`:
        `emp` en cifras y > 0, normalizado (`01:X` -> `1:X`), y `producto` de
        1-24 caracteres sin espacios ni `:`. Una clave mal formada o dos que
        coinciden tras normalizar hacen fallar el arranque, como todo mapeo.
        """
        forzado: dict[str, str] = {}
        for clave, valor in cls.parse_string_dict(value).items():
            emp, separador, producto = clave.partition(":")
            if (
                not separador
                or not emp.isascii()
                or not emp.isdigit()
                or int(emp) <= 0
                or not 1 <= len(producto) <= LARGO_MAXIMO_PRODUCTO
                or ":" in producto
                or any(caracter.isspace() for caracter in producto)
            ):
                raise ValueError(
                    f"Clave de naturaleza forzada mal formada (debe ser '<emp>:<producto>'): {clave!r}."
                )
            normalizada = f"{int(emp)}:{producto}"
            if normalizada in forzado:
                raise ValueError(f"Clave repetida en el mapeo tras normalizar: {normalizada!r}.")
            forzado[normalizada] = valor
        return forzado

    @property
    def write_enabled(self) -> bool:
        return bool(
            self.sql_server_write_username
            and self.sql_server_write_password
            and self.allowed_write_prefixes
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()