# domain/models/presupuesto_models.py
"""
Contrato de `POST /api/sigrid/presupuesto` (F-023): el presupuesto de UNA obra
en la fase 0 de UN ambito de trabajo (3 COSTE, 5 CERTIFICACION o 7 VENTA).
El arbol (`obrparpar`) es comun a todos los ambitos; por (obra, partida,
ambito, fase) hay una fila de `obrparpre` con `can`, `pre`, `des` y `med`.

La app decide los datos de negocio (nodos, medicion, precio, descomposicion de
5 y 7); la API valida y registra la mecanica de Sigrid. Un cuerpo no valido es
400 «Solicitud invalida.» sin `codigo` (R1, R2); los fallos de negocio,
`PresupuestoError` con su `codigo` (R39).

D5b (a), mientras T0 no confirme en el escritorio el formato de `med`: el
contrato NO lleva `medicion_desglose`. Una medicion desglosada existente solo
se borra o se deja (`desglose_existente`).
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TipoNodo = Literal["capitulo", "partida"]
DesgloseExistente = Literal["borrar", "dejar"]

#: Codigos de error de dominio (R4-R8, R10, R32-R37). Conjunto cerrado.
CODIGOS_PRESUPUESTO: frozenset[str] = frozenset({
    "escritura_presupuesto_deshabilitada",
    "base_de_datos_no_permitida",
    "descomposicion_de_coste_no_disponible",
    "usuario_no_valido",
    "demasiados_nodos",
    "demasiadas_filas",
    "obra_no_encontrada",
    "fase_sin_cabecera",
    "fase_no_activa",
    "fase_cerrada",
    "nodos_no_validos",
    "bloqueo_no_disponible",
    "colision_de_clave",
    "tiempo_agotado",
    "filas_afectadas_inesperadas",
})

#: Fallos por nodo, acumulados en `nodos_no_validos` (R10).
CODIGOS_FALLO: frozenset[str] = frozenset({
    "nodo_no_encontrado",
    "no_es_partida",
    "padre_no_encontrado",
    "padre_ambiguo",
    "padre_no_es_capitulo",
    "ref_desconocida",
    "ref_circular",
    "codigo_ambiguo",
    "tipo_distinto",
    "nodo_repetido",
    "partida_sin_fila",
    "medicion_desglosada",
    "descomposicion_no_legible",
    "partida_con_formula",
    "descomposicion_de_compras",
    "linea_no_encontrada",
    "linea_no_coincide",
    "naturaleza_no_encontrada",
})

#: Avisos que no rechazan (R11-R13, R24, R27-R30).
CODIGOS_AVISO: frozenset[str] = frozenset({
    "nodo_comun_modificado",
    "nodo_en_raiz",
    "filas_vacias_omitidas",
    "lineas_ya_presentes",
    "planificacion_compras_recalculada",
    "descomposicion_no_cuadra",
    "precio_recalculado",
    "proporcionales_por_recalcular",
    "importe_planificado_cambia",
})

#: R2: cotas de formato, no de negocio.
AMBITOS = (3, 5, 7)
TIPOS_DE_LINEA = (3, 4, 8, 9, 10, 11, 13)
MAXIMO_MEDICION = 10**9
MAXIMO_PRECIO = 10**12
MAXIMO_DECIMALES = 6
MAXIMO_LINEAS = 500
_HUELLA = re.compile(r"[0-9a-f]{16}")


def _decimales(valor: float) -> int:
    """Cuantos decimales lleva `valor` tal como se escribio (`repr`), como F-020 y F-026."""
    exponente = Decimal(repr(valor)).normalize().as_tuple().exponent
    return max(0, -int(exponente)) if isinstance(exponente, int) else 0


def _numero(valor: float | None, maximo: int) -> float | None:
    """R2: |valor| <= `maximo` y como mucho 6 decimales."""
    if valor is not None and (abs(valor) > maximo or _decimales(valor) > MAXIMO_DECIMALES):
        raise ValueError("Un numero se sale de su cota o lleva mas de 6 decimales.")
    return valor


def _cp1252(valor: str | None) -> str | None:
    """R2 (Fh14): todo texto cabe en la pagina 1252 de la base."""
    if valor is not None:
        try:
            valor.encode("cp1252")
        except UnicodeEncodeError as exc:
            raise ValueError("Un texto lleva caracteres que no caben en cp1252.") from exc
    return valor


def _sin(valor: str | None, prohibidos: str) -> str | None:
    if valor is not None and any(caracter in valor for caracter in prohibidos):
        raise ValueError("Un texto lleva un caracter que no admite su campo.")
    return valor


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class LineaDesIn(_Estricto):
    """Una linea de `obrparpre.des` de VENTA o CERTIFICACION (formatos.md §2).
    `linea` y `huella` solo en `cambios_descomposicion` (R24)."""

    linea: int | None = Field(default=None, gt=0, strict=True)
    huella: str | None = None
    codigo: str | None = Field(default=None, min_length=1, max_length=24)
    resumen: str | None = Field(default=None, max_length=128)
    unidad: str | None = Field(default=None, max_length=8)
    precio: float | None = Field(default=None, strict=True)
    rendimiento: float | None = Field(default=None, strict=True)
    factor: float | None = Field(default=None, gt=0, strict=True)
    codigo_alternativo: str | None = Field(default=None, max_length=24)
    naturaleza: str | None = Field(default=None, min_length=1, max_length=24)
    texto: str | None = Field(default=None, max_length=4000)
    tipo: int | None = Field(default=None, strict=True)

    @field_validator("codigo", "resumen", "unidad", "codigo_alternativo", "naturaleza")
    @classmethod
    def _texto_de_campo(cls, valor: str | None) -> str | None:
        """Sin `|` ni `~` (separan campos y registros) ni saltos."""
        return _cp1252(_sin(valor, "|~\r\n"))

    @field_validator("texto")
    @classmethod
    def _texto_largo(cls, valor: str | None) -> str | None:
        """El campo 9 admite saltos; ni `|` ni `~`."""
        return _cp1252(_sin(valor, "|~"))

    @field_validator("huella")
    @classmethod
    def _huella(cls, valor: str | None) -> str | None:
        if valor is not None and not _HUELLA.fullmatch(valor):
            raise ValueError("La huella son 16 caracteres hexadecimales en minuscula.")
        return valor

    @field_validator("tipo")
    @classmethod
    def _tipo(cls, valor: int | None) -> int | None:
        if valor is not None and valor not in TIPOS_DE_LINEA:
            raise ValueError("El tipo de linea es 3, 4, 8, 9, 10, 11 o 13.")
        return valor

    @field_validator("precio")
    @classmethod
    def _precio(cls, valor: float | None) -> float | None:
        return _numero(valor, MAXIMO_PRECIO)

    @field_validator("rendimiento", "factor")
    @classmethod
    def _cantidad(cls, valor: float | None) -> float | None:
        return _numero(valor, MAXIMO_MEDICION)

    @model_validator(mode="after")
    def _linea_y_huella(self) -> LineaDesIn:
        if (self.linea is None) != (self.huella is None):
            raise ValueError("`linea` y `huella` van juntas.")
        if self.linea is None and self.rendimiento is None:
            raise ValueError("Una linea nueva lleva `rendimiento`.")
        return self

    @property
    def es_nueva(self) -> bool:
        return self.linea is None


#: Los campos de un nodo que son de su fila en el ambito (R14-R28).
CAMPOS_DE_FILA = ("medicion", "desglose_existente", "precio", "descomposicion", "cambios_descomposicion")


class NodoIn(_Estricto):
    """Un nodo del arbol: por `ide`, o por `codigo` bajo un padre (R9)."""

    ref: str | None = Field(default=None, min_length=1, max_length=24)
    ide: int | None = Field(default=None, gt=0, strict=True)
    codigo: str | None = Field(default=None, min_length=1, max_length=24)
    tipo: TipoNodo | None = None
    padre_ide: int | None = Field(default=None, gt=0, strict=True)
    padre_codigo: str | None = Field(default=None, min_length=1, max_length=24)
    padre_ref: str | None = Field(default=None, min_length=1, max_length=24)
    resumen: str | None = Field(default=None, min_length=1, max_length=128)
    unidad: str | None = Field(default=None, max_length=8)
    texto: str | None = Field(default=None, max_length=32000)
    medicion: float | None = Field(default=None, strict=True)
    desglose_existente: DesgloseExistente | None = None
    precio: float | None = Field(default=None, strict=True)
    descomposicion: list[LineaDesIn] | None = Field(default=None, max_length=MAXIMO_LINEAS)
    cambios_descomposicion: list[LineaDesIn] | None = Field(default=None, max_length=MAXIMO_LINEAS)

    @field_validator("ref", "codigo", "padre_codigo", "padre_ref", "resumen", "unidad", "texto")
    @classmethod
    def _textos(cls, valor: str | None) -> str | None:
        return _cp1252(valor)

    @field_validator("codigo", "padre_codigo")
    @classmethod
    def _sin_blancos_extremos(cls, valor: str | None) -> str | None:
        """Fh13: un codigo con blancos al principio o al final no se compara como la base."""
        if valor is not None and valor != valor.strip():
            raise ValueError("El codigo no lleva blancos al principio ni al final.")
        return valor

    @field_validator("medicion")
    @classmethod
    def _medicion(cls, valor: float | None) -> float | None:
        return _numero(valor, MAXIMO_MEDICION)

    @field_validator("precio")
    @classmethod
    def _precio(cls, valor: float | None) -> float | None:
        return _numero(valor, MAXIMO_PRECIO)

    @model_validator(mode="after")
    def _reglas(self) -> NodoIn:
        if (self.ide is None) == (self.codigo is None):
            raise ValueError("Cada nodo trae exactamente uno de `ide` y `codigo`.")
        padres = [self.padre_ide, self.padre_codigo, self.padre_ref]
        if self.ide is not None and (self.tipo is not None or any(p is not None for p in padres)):
            raise ValueError("Un nodo por `ide` no lleva `tipo` ni padre: no se mueve ni cambia de tipo.")
        if self.codigo is not None and (self.tipo is None or self.resumen is None):
            raise ValueError("Un nodo por `codigo` lleva `tipo` y `resumen`.")
        if sum(p is not None for p in padres) > 1:
            raise ValueError("Como mucho un padre.")
        if self.tipo == "capitulo" and self.tiene_fila:
            raise ValueError("Un capitulo no lleva nada de fila.")
        if self.medicion is not None and self.desglose_existente == "dejar":
            raise ValueError("`dejar` no va con `medicion`.")
        if self.descomposicion is not None and self.cambios_descomposicion is not None:
            raise ValueError("A lo sumo uno de `descomposicion` y `cambios_descomposicion`.")
        if any(not linea.es_nueva for linea in self.descomposicion or []):
            raise ValueError("`linea` y `huella` solo van en `cambios_descomposicion`.")
        return self

    @property
    def tiene_fila(self) -> bool:
        """Trae algo de su fila en el ambito (R14)."""
        return any(getattr(self, campo) is not None for campo in CAMPOS_DE_FILA)


class PresupuestoRequest(_Estricto):
    database: str = Field(..., min_length=1, max_length=128)
    usu: str = Field(..., min_length=1, max_length=24)
    commit: bool = Field(default=False, strict=True)
    empresa: int = Field(..., gt=0, strict=True)
    cod_obra: str = Field(..., min_length=1, max_length=24)
    ambito: int = Field(..., strict=True)
    fase: int = Field(..., strict=True)
    referencia_externa: str = Field(..., min_length=1, max_length=40)
    nodos: list[NodoIn] = Field(..., min_length=1)

    @field_validator("ambito")
    @classmethod
    def _ambito(cls, valor: int) -> int:
        """D1: los ambitos de trabajo 3 (COSTE), 5 (CERTIFICACION) y 7 (VENTA)."""
        if valor not in AMBITOS:
            raise ValueError("El ambito es 3, 5 o 7.")
        return valor

    @field_validator("fase")
    @classmethod
    def _fase(cls, valor: int) -> int:
        """D1: solo la fase 0; las fases > 0 son fotos mensuales."""
        if valor != 0:
            raise ValueError("Solo la fase 0.")
        return valor

    @field_validator("referencia_externa")
    @classmethod
    def _referencia(cls, valor: str) -> str:
        return str(_cp1252(_sin(valor, "|\r\n")))

    @field_validator("usu", "cod_obra")
    @classmethod
    def _textos(cls, valor: str) -> str:
        return str(_cp1252(valor))

    @model_validator(mode="after")
    def _refs_unicas(self) -> PresupuestoRequest:
        refs = [nodo.ref for nodo in self.nodos if nodo.ref is not None]
        if len(set(refs)) != len(refs):
            raise ValueError("Una `ref` se repite.")
        return self


class PresupuestoError(ValueError):
    """Fallo de negocio de `sigrid/presupuesto`: 400 con `details.codigo` y lo
    que lleve `details` (`nodos`; R39)."""

    codigos: ClassVar[frozenset[str]] = CODIGOS_PRESUPUESTO

    def __init__(self, mensaje: str, *, codigo: str, details: dict[str, Any] | None = None) -> None:
        if codigo not in self.codigos:
            raise ValueError(f"Codigo de presupuesto desconocido: {codigo}.")
        super().__init__(mensaje)
        self.codigo = codigo
        self.details: dict[str, Any] = dict(details or {})
