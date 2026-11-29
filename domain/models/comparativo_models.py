# domain/models/comparativo_models.py
"""
Contrato de `POST /api/sigrid/comparativo` (F-020): alta de UN comparativo de
ofertas (`con.tip 46` + `com` + `comlin`) con TODAS sus ofertas (`con.tip 12` +
`dco` + `dcopro` + `comprv`) en una llamada.

La API registra lo que manda la app y valida formato, existencia, cuadre y
duplicados; no calcula ni elige ni pone valores por defecto. Un cuerpo no
valido es 400 «Solicitud invalida.» sin `codigo` (R1, R2); los fallos de
negocio, `ComparativoError` con su `codigo` (R35).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EstadoComparativo = Literal["previsto", "creado", "idempotente"]

#: Codigos de error del comparativo (design §6-§8). Conjunto cerrado.
CODIGOS_COMPARATIVO: frozenset[str] = frozenset({
    "escritura_comparativos_deshabilitada",
    "base_de_datos_no_permitida",
    "referencia_no_permitida",
    "usuario_no_valido",
    "demasiadas_lineas",
    "demasiadas_ofertas",
    "demasiadas_lineas_de_oferta",
    "empresa_en_ute",
    "obra_no_encontrada",
    "serie_no_valida",
    "estado_no_valido",
    "estado_no_admitido",
    "fecha_fuera_de_margen",
    "actividad_no_valida",
    "tipo_contrato_no_valido",
    "empleado_no_encontrado",
    "lineas_no_validas",
    "necesidades_de_varios_documentos",
    "ofertas_no_validas",
    "referencia_en_conflicto",
    "colision_de_clave",
    "filas_afectadas_inesperadas",
})

#: Fallos de linea, dentro de `lineas_no_validas` (R14, R16).
CODIGOS_LINEA: frozenset[str] = frozenset({
    "necesidad_no_encontrada",
    "necesidad_de_otra_obra",
    "necesidad_no_comprable",
    "naturaleza_no_valida",
    "cuenta_no_resuelta",
})

#: Fallos de oferta, dentro de `ofertas_no_validas` (R20, R24). D20 (b): sin ADEF.
CODIGOS_OFERTA: frozenset[str] = frozenset({
    "ente_no_encontrado",
    "precio_neto_sin_dto",
    "forma_pago_no_valida",
    "iva_no_valido",
    "fecha_fuera_de_margen",
    "empleado_no_encontrado",
    "estado_no_valido",
    "estado_no_admitido",
    "totales_no_cuadran",
})

#: Avisos que no rechazan (R17, R34).
CODIGOS_AVISO: frozenset[str] = frozenset({
    "necesidad_en_otro_comparativo",
    "necesidad_adjudicada",
    "cod_provisional",
})


def _fecha_real(valor: int) -> int:
    """`AAAAMMDD` de calendario (como F-008): ocho cifras y lo demas, `date`."""
    if len(str(valor)) != 8:
        raise ValueError("La fecha va como AAAAMMDD.")
    date(valor // 10000, valor // 100 % 100, valor % 100)
    return valor


#: CR2 (enmienda del 2026-11-28 a R13, R19 y R24): cota de magnitud de importes, precios,
#: totales y cantidades. Formato, no negocio: con ella el cociente mas grande del cuadre
#: (10^12 / 0,000001 = 10^18) cabe de sobra en la precision 60 de `fallos_de_cuadre`.
MAXIMO_MAGNITUD = 10**12


def _decimales(valor: float) -> int:
    """Cuantos decimales lleva `valor` tal como se escribio (`repr`)."""
    exponente = Decimal(repr(valor)).normalize().as_tuple().exponent
    return max(0, -int(exponente)) if isinstance(exponente, int) else 0


def _como_mucho(valor: float, decimales: int, que: str) -> float:
    if _decimales(valor) > decimales:
        raise ValueError(f"{que} lleva como mucho {decimales} decimales.")
    return valor


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class LineaComparativoIn(_Estricto):
    """R13: una necesidad de la DNC con su cantidad y precio de referencia."""

    necesidad: int = Field(..., ge=1, strict=True)
    cantidad: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    precio_referencia: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)

    @field_validator("cantidad", "precio_referencia")
    @classmethod
    def _seis(cls, valor: float) -> float:
        return _como_mucho(valor, 6, "La cantidad y el precio de referencia")


class PrecioOfertaIn(_Estricto):
    """R19: el precio de una oferta para UNA necesidad, tal como lo manda la app."""

    necesidad: int = Field(..., ge=1, strict=True)
    precio: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    dto: float | None = Field(default=None, gt=0, lt=100, strict=True)
    precio_neto: float | None = Field(default=None, ge=0, le=MAXIMO_MAGNITUD, strict=True)
    importe: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    iva: str | None = Field(default=None, min_length=1, max_length=24)
    cuota_iva: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)

    @field_validator("dto")
    @classmethod
    def _dto(cls, valor: float | None) -> float | None:
        return None if valor is None else _como_mucho(valor, 2, "El dto")

    @field_validator("precio_neto")
    @classmethod
    def _neto(cls, valor: float | None) -> float | None:
        return None if valor is None else _como_mucho(valor, 10, "El precio neto")

    @field_validator("importe", "cuota_iva")
    @classmethod
    def _dos(cls, valor: float) -> float:
        return _como_mucho(valor, 2, "El importe y la cuota")

    @model_validator(mode="after")
    def _neto_y_dto(self) -> PrecioOfertaIn:
        if self.dto is not None and self.precio_neto is None:
            raise ValueError("Con dto, precio_neto es obligatorio.")
        return self

    @property
    def neto(self) -> float:
        """El neto que manda la app: `precio_neto` o, sin el, `precio` (R22)."""
        return self.precio if self.precio_neto is None else self.precio_neto


class TotalesOfertaIn(_Estricto):
    """R24: los totales de la oferta, a 2 decimales."""

    importe_bruto: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    base: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    cuota_iva: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)
    total: float = Field(..., ge=0, le=MAXIMO_MAGNITUD, strict=True)

    @field_validator("importe_bruto", "base", "cuota_iva", "total")
    @classmethod
    def _dos(cls, valor: float) -> float:
        return _como_mucho(valor, 2, "Los totales")


class OfertaIn(_Estricto):
    """R19: una oferta de un `prv` o un `ref` (OBJETIVO y demas, igual, D3/D4)."""

    ente: int = Field(..., ge=1, strict=True)
    forma_pago: str = Field(..., min_length=1, max_length=24)
    estado: int = Field(..., strict=True)
    fecha: int = Field(..., strict=True)
    resumen: str = Field(..., min_length=1, max_length=128)
    empleado: str | None = Field(default=None, min_length=1, max_length=24)
    referencia_oferta: str | None = Field(default=None, max_length=128)
    totales: TotalesOfertaIn
    precios: list[PrecioOfertaIn] = Field(..., min_length=1)

    @field_validator("fecha")
    @classmethod
    def _fecha(cls, valor: int) -> int:
        return _fecha_real(valor)


class ComparativoRequest(_Estricto):
    database: str = Field(..., min_length=1, max_length=128)
    usu: str = Field(..., min_length=1, max_length=24)
    referencia_externa: str = Field(..., min_length=1, max_length=128)
    commit: bool = Field(default=False, strict=True)
    empresa: int = Field(..., gt=0, strict=True)
    cod_obra: str = Field(..., min_length=1, max_length=24)
    serie: int = Field(..., ge=1, strict=True)
    estado: int = Field(..., strict=True)
    fecha: int = Field(..., strict=True)
    resumen: str = Field(..., min_length=1, max_length=128)
    actividad: str = Field(..., min_length=1, max_length=24)
    tipo_contrato: str | None = Field(default=None, min_length=1, max_length=24)
    empleado: str = Field(..., min_length=1, max_length=24)
    lineas: list[LineaComparativoIn] = Field(..., min_length=1)
    ofertas: list[OfertaIn] = Field(..., min_length=1)

    @field_validator("fecha")
    @classmethod
    def _fecha(cls, valor: int) -> int:
        return _fecha_real(valor)

    @model_validator(mode="after")
    def _emparejados(self) -> ComparativoRequest:
        """R2: necesidades unicas y, en cada oferta, exactamente un precio por
        necesidad del comparativo, emparejado por `necesidad` (no por posicion)."""
        necesidades = [linea.necesidad for linea in self.lineas]
        if len(set(necesidades)) != len(necesidades):
            raise ValueError("Hay una necesidad repetida en lineas.")
        for indice, oferta in enumerate(self.ofertas):
            de_la_oferta = [precio.necesidad for precio in oferta.precios]
            if len(de_la_oferta) != len(set(de_la_oferta)) or set(de_la_oferta) != set(necesidades):
                raise ValueError(
                    f"ofertas[{indice}].precios no trae exactamente un precio por necesidad."
                )
        return self


class ComparativoError(ValueError):
    """Fallo de negocio de `sigrid/comparativo`: 400 con `details.codigo` y lo
    que lleve `details` (`lineas`, `ofertas`, `diferencias`; R35)."""

    codigos: ClassVar[frozenset[str]] = CODIGOS_COMPARATIVO

    def __init__(self, mensaje: str, *, codigo: str, details: dict[str, Any] | None = None) -> None:
        if codigo not in self.codigos:
            raise ValueError(f"Codigo de comparativo desconocido: {codigo}.")
        super().__init__(mensaje)
        self.codigo = codigo
        self.details: dict[str, Any] = dict(details or {})


class ComparativoResultado(BaseModel):
    """R34: la respuesta, en previa, al crear y en `idempotente`."""

    database: str
    estado: EstadoComparativo
    committed: bool
    dry_run: bool
    cod: str
    con_ide: int
    referencia_externa: str
    dnc: dict[str, Any]
    lineas: list[dict[str, Any]]
    ofertas: list[dict[str, Any]]
    filas: dict[str, Any]
    avisos: list[dict[str, Any]]
