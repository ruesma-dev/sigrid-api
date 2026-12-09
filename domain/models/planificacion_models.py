# domain/models/planificacion_models.py
"""
Contrato de `POST /api/sigrid/planificacion` (F-026): la planificacion valorada
de la fase 0 de UNA obra en UN ambito (3 COSTE o 7 VENTA, D11), con seis
operaciones combinables en una peticion (design §6-§7): mover el bloque
(`cabecera.inicio` `mover`), ampliar por delante (`ampliar`), alargar
(`cabecera.fin`), mover paquetes (capitulo o partidas, `paquetes`) y editar el
reparto (`partidas` + `unidad`).

La app decide el reparto y las fechas; la API valida y registra la mecanica de
Sigrid. Un cuerpo no valido es 400 «Solicitud invalida.» sin `codigo` (R1, R2);
los fallos de negocio, `PlanificacionError` con su `codigo` (R27).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Unidad = Literal["porcentaje", "importe"]
ModoInicio = Literal["mover", "ampliar"]

#: Codigos de error de la planificacion (design §6, R4-R25). Conjunto cerrado.
CODIGOS_PLANIFICACION: frozenset[str] = frozenset({
    "escritura_planificacion_deshabilitada",
    "base_de_datos_no_permitida",
    "usuario_no_valido",
    "demasiadas_partidas",
    "obra_no_encontrada",
    "planificacion_bloqueada",
    "fase_sin_cabecera",
    "fase_ambigua",
    "fase_no_activa",
    "fase_cerrada",
    "planificacion_no_creada",
    "partidas_no_validas",
    "periodos_fuera_de_rango",
    "mes_antes_del_inicio",
    "planificacion_modificada",
    "filas_afectadas_inesperadas",
    "colision_de_clave",
})

#: Fallos por partida o capitulo, acumulados en `partidas_no_validas` (R12, R14).
CODIGOS_FALLO: frozenset[str] = frozenset({
    "partida_no_encontrada",
    "capitulo_no_encontrado",
    "partida_ambigua",
    "capitulo_ambiguo",
    "no_es_partida",
    "no_es_capitulo",
    "partida_repetida",
    "partida_sin_fila_en_ambito",
    "total_partida_cero",
})

#: Avisos que no rechazan (R11c-R11g, R15, R16, R19).
CODIGOS_AVISO: frozenset[str] = frozenset({
    "planificacion_movida",
    "planificacion_adelantada",
    "planificacion_alargada",
    "paquete_movido",
    "paquete_sin_reparto",
    "reparto_no_suma_total",
    "lectura_datamart_distinta",
    "redondeo_de_planif",
})

#: R2: cotas de formato, no de negocio (constantes, R29).
MAXIMO_PORCENTAJE = 10**6
MAXIMO_IMPORTE = 10**12
DECIMALES_PORCENTAJE = 6
DECIMALES_IMPORTE = 2
MAXIMO_MESES = 120
ANIO_MINIMO = 2000
ANIO_MAXIMO = 2100


def _mes_aaaamm(valor: int) -> int:
    """R2: `AAAAMM` con anio 2000-2100 y mes 1-12."""
    anio, mes = divmod(valor, 100)
    if not (ANIO_MINIMO <= anio <= ANIO_MAXIMO and 1 <= mes <= 12):
        raise ValueError("El mes va como AAAAMM (anio 2000-2100, mes 1-12).")
    return valor


def _decimales(valor: float) -> int:
    """Cuantos decimales lleva `valor` tal como se escribio (`repr`), como F-020."""
    exponente = Decimal(repr(valor)).normalize().as_tuple().exponent
    return max(0, -int(exponente)) if isinstance(exponente, int) else 0


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)


class MesIn(_Estricto):
    """Un mes de calendario del reparto con su valor del mes (no acumulado)."""

    mes: int = Field(..., strict=True)
    valor: float = Field(..., strict=True)

    @field_validator("mes")
    @classmethod
    def _mes(cls, valor: int) -> int:
        return _mes_aaaamm(valor)


class PartidaRefIn(_Estricto):
    """Una partida por su `obrparpar.ide` o por su codigo: exactamente uno (D1 (c))."""

    partida: int | None = Field(default=None, gt=0, strict=True)
    codigo: str | None = Field(default=None, min_length=1, max_length=24)

    @model_validator(mode="after")
    def _uno(self) -> PartidaRefIn:
        if (self.partida is None) == (self.codigo is None):
            raise ValueError("Cada partida trae exactamente uno de partida y codigo.")
        return self


class PartidaPlanIn(PartidaRefIn):
    """R12-R17: una partida editada con su reparto por mes (0-120 meses)."""

    meses: list[MesIn] = Field(..., max_length=MAXIMO_MESES)

    @model_validator(mode="after")
    def _meses_unicos(self) -> PartidaPlanIn:
        meses = [m.mes for m in self.meses]
        if len(set(meses)) != len(meses):
            raise ValueError("Una partida repite un mes.")
        return self


class PaqueteIn(_Estricto):
    """R11g: un capitulo (por ide o codigo) o un conjunto de partidas, con el mes
    de calendario al que pasa su primer mes con reparto (D14 (a))."""

    capitulo: int | None = Field(default=None, gt=0, strict=True)
    codigo_capitulo: str | None = Field(default=None, min_length=1, max_length=24)
    partidas: list[PartidaRefIn] | None = Field(default=None, min_length=1)
    nuevo_inicio: int = Field(..., strict=True)

    @field_validator("nuevo_inicio")
    @classmethod
    def _mes(cls, valor: int) -> int:
        return _mes_aaaamm(valor)

    @model_validator(mode="after")
    def _uno(self) -> PaqueteIn:
        elegidos = [self.capitulo is not None, self.codigo_capitulo is not None, self.partidas is not None]
        if sum(elegidos) != 1:
            raise ValueError("Cada paquete trae exactamente uno de capitulo, codigo_capitulo y partidas.")
        return self


class InicioIn(_Estricto):
    """R11f (`mover`, D12) o R11d (`ampliar`): el nombre del modo lo hace explicito."""

    modo: ModoInicio
    mes: int = Field(..., strict=True)

    @field_validator("mes")
    @classmethod
    def _mes(cls, valor: int) -> int:
        return _mes_aaaamm(valor)


class CabeceraIn(_Estricto):
    inicio: InicioIn | None = None
    fin: int | None = Field(default=None, strict=True)

    @field_validator("fin")
    @classmethod
    def _mes(cls, valor: int | None) -> int | None:
        return None if valor is None else _mes_aaaamm(valor)


class PlanificacionRequest(_Estricto):
    database: str = Field(..., min_length=1, max_length=128)
    usu: str = Field(..., min_length=1, max_length=24)
    commit: bool = Field(default=False, strict=True)
    empresa: int = Field(..., gt=0, strict=True)
    cod_obra: str = Field(..., min_length=1, max_length=24)
    ambito: int = Field(..., strict=True)
    cabecera: CabeceraIn | None = None
    paquetes: list[PaqueteIn] = Field(default_factory=list)
    unidad: Unidad | None = None
    partidas: list[PartidaPlanIn] = Field(default_factory=list)

    @field_validator("ambito")
    @classmethod
    def _ambito(cls, valor: int) -> int:
        """D11: un ambito por peticion, 3 (COSTE) o 7 (VENTA)."""
        if valor not in (3, 7):
            raise ValueError("El ambito es 3 (COSTE) o 7 (VENTA).")
        return valor

    @model_validator(mode="after")
    def _operaciones_y_valores(self) -> PlanificacionRequest:
        cabecera = self.cabecera
        operaciones = [
            cabecera is not None and cabecera.inicio is not None,
            cabecera is not None and cabecera.fin is not None,
            bool(self.partidas),
            bool(self.paquetes),
        ]
        if not any(operaciones):
            raise ValueError("La peticion no trae ninguna operacion.")
        if not self.partidas:
            return self
        if self.unidad is None:
            raise ValueError("Con partidas, la unidad es obligatoria.")
        maximo, decimales = (
            (MAXIMO_PORCENTAJE, DECIMALES_PORCENTAJE) if self.unidad == "porcentaje"
            else (MAXIMO_IMPORTE, DECIMALES_IMPORTE)
        )
        for partida in self.partidas:
            for mes in partida.meses:
                if abs(mes.valor) > maximo or _decimales(mes.valor) > decimales:
                    raise ValueError(f"Un valor se sale del formato de {self.unidad}.")
        return self

    @property
    def partidas_nombradas(self) -> int:
        """R7: las partidas que nombra la peticion (editadas y de paquetes por partidas)."""
        return len(self.partidas) + sum(len(p.partidas or []) for p in self.paquetes)


class PlanificacionError(ValueError):
    """Fallo de negocio de `sigrid/planificacion`: 400 con `details.codigo` y lo
    que lleve `details` (`partidas`; R27)."""

    codigos: ClassVar[frozenset[str]] = CODIGOS_PLANIFICACION

    def __init__(self, mensaje: str, *, codigo: str, details: dict[str, Any] | None = None) -> None:
        if codigo not in self.codigos:
            raise ValueError(f"Codigo de planificacion desconocido: {codigo}.")
        super().__init__(mensaje)
        self.codigo = codigo
        self.details: dict[str, Any] = dict(details or {})
