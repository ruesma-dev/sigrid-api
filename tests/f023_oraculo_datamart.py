# tests/f023_oraculo_datamart.py
# ruff: noqa  (copia literal: no se retoca el estilo del original)
"""
F-023 · oraculo de lectura del datamart para `obrparpre.des` (T9). NO es un
fichero de tests: lo importa `tests/test_f023_des.py`.

Copia LITERAL de `datamart-seg-anual/etl_sigrid/domain/descompuestos.py`, commit
`de19e9822a9bccbaf995517950da759c5d716a9e` (2026-11-23): las lineas 71-142
(`POSICIONES` a `PRECISION_PRODUCTO`) y 143-317 (el troceado, `trocear_des`),
el espejo en Python de `sql/descompuestos/01_troceado.sql`. Es independiente de
`application/use_cases/presupuesto_textos.py`: lo que la API escribe en `des`
tiene que releerse igual con esta regla (T9). Si el datamart cambia su regla,
se vuelve a copiar y se actualiza el commit de esta cabecera.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext

#: Posicion (base 0) de cada campo dentro de un registro del `des` (R13).
POSICIONES = {
    "codigo_elemento": 1,
    "descripcion": 2,
    "precio": 3,
    "cantidad_total": 4,
    "unidad": 5,
    "codigo_alternativo": 7,
    # F-168: el TEXTO LARGO del elemento (puede traer saltos de linea dentro)
    "texto_largo": 9,
    "naturaleza_codigo": 11,
    # «factor x rendimiento» o un numero (F-120): lo parte `factor_rendimiento`
    "factor_rendimiento": 14,
    "tipo_elemento_codigo": 16,
    "naturaleza": 17,
    "dncpro_id": 36,
}

#: Traduccion del tipo de elemento (campo 16), D8. **Los codigos 3 y 11 estan
#: SIN VALIDAR con Negocio**: 3 son lineas de subcontrata de obra completa y 11
#: codigos `SB...`; se publican con esta traduccion y la ficha lo dice.
TIPOS_ELEMENTO = {
    "8": "MANO_OBRA",
    "9": "MAQUINARIA",
    "10": "MATERIAL",
    "11": "SUBCONTRATA",
    "3": "OTROS",
    "4": "PORCENTAJE",
    "13": "MEDIOS_AUXILIARES",
}
TIPO_SIN_TIPO = "SIN_TIPO"
TIPO_DESCONOCIDO = "DESCONOCIDO"

#: Tipos cuyo precio es la BASE y su rendimiento el tanto por uno (0.02 = 2 %).
TIPOS_PORCENTAJE = ("4", "13")

#: Lo que es un numero en un campo del `des`. El MISMO patron que usa
#: `descompuestos.fn_num` en el SQL (lo fija un test): lo que no casa es NULL.
#: El exponente va acotado a tres cifras: `1e99999` no cabe en un NUMERIC y
#: tumbaria el build en vez de salir NULL. Se aplica con `fullmatch`: en Python
#: `$` casa antes de un salto de linea final y en PostgreSQL no (review 1 de
#: F-097).
_CUERPO_NUMERO = r"[-+]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][-+]?[0-9]{1,3})?"
PATRON_NUMERO = rf"^{_CUERPO_NUMERO}$"

#: La forma factor del campo 14 (F-120): `<numero>x<numero>` o `<numero>x`
#: (rendimiento vacio), con `x` minuscula y sin blancos dentro. El MISMO texto va
#: literal en `01_troceado.sql` (lo fija un test); cada lado se convierte con
#: `numero`, que es `fn_num`. Medido: ninguna `X` mayuscula, coma decimal, blanco
#: interno ni tres factores; lo que no casa (15 registros en 4,5 M) es NULL.
PATRON_FACTOR_RENDIMIENTO = rf"^{_CUERPO_NUMERO}x({_CUERPO_NUMERO})?$"

_NUMERO = re.compile(PATRON_NUMERO)
_FACTOR_RENDIMIENTO = re.compile(PATRON_FACTOR_RENDIMIENTO)
_ENLACE = re.compile(r"^[0-9]{1,18}$")
_SEPARADOR_REGISTROS = re.compile(r"\n(?=~[A-Z]\|)")
_INICIO_REGISTRO = re.compile(r"^~[A-Z]\|")
_COD_VIGENTE = re.compile(r"^[0-9]+$")
_CENTIMO = Decimal("0.01")

#: Tope de un importe publicado: las columnas son NUMERIC(18,2), asi que caben
#: 16 cifras enteras. Lo que tras redondear llega a 1e16 es NULL, igual que en
#: `01_troceado.sql` (review 1 de F-097): un `|` que desplaza campos puede poner
#: un numero enorme donde no toca, y eso no puede tumbar el build.
LIMITE_IMPORTE = Decimal("1e16")

#: Cifras con que el espejo multiplica (F-120, R11). PostgreSQL multiplica
#: NUMERIC de forma EXACTA; el contexto por defecto de Python (28 cifras)
#: redondearia el producto de tres numeros largos antes de `ROUND(x, 2)` y un
#: importe en el filo del medio centimo saldria distinto que en el SQL.
PRECISION_PRODUCTO = 60


# ---------------------------------------------------------------------------
# El troceado (espejo del SQL)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RegistroDes:
    """Una linea del descompuesto, como la publica `descompuestos.lineas`."""

    orden: int
    codigo_elemento: str | None
    descripcion: str | None
    precio: Decimal | None
    cantidad_total: Decimal | None
    unidad: str | None
    codigo_alternativo: str | None
    naturaleza_codigo: str | None
    rendimiento: Decimal | None
    factor: Decimal | None
    tipo_elemento_codigo: str | None
    naturaleza: str | None
    dncpro_id: int | None
    tipo_elemento: str
    importe_unitario: Decimal | None
    importe_total: Decimal | None
    es_porcentaje: bool
    porcentaje: Decimal | None
    base_porcentaje: Decimal | None
    # F-168 (R19): el campo 9, tal cual (sin limpiar: la limpieza es la de
    # `texto_largo.limpiar`, que es la que da su `texto_id`). Al final, como en
    # el `RETURNS TABLE` de `fn_trocear`.
    texto_largo: str | None

    @property
    def es_enlazado(self) -> bool:
        """Viene de la planificacion de compras: su campo 36 es un `dncpro.ide`."""
        return self.dncpro_id is not None


def numero(texto: str | None) -> Decimal | None:
    """El valor de un campo numerico, o `None` si no es un numero (R14)."""
    if texto is None:
        return None
    limpio = texto.strip(" ")
    if not _NUMERO.fullmatch(limpio):
        return None
    try:
        return Decimal(limpio)
    except InvalidOperation:  # pragma: no cover - el patron ya lo impide
        return None


def factor_rendimiento(texto: str | None) -> tuple[Decimal | None, Decimal | None]:
    """`(factor, rendimiento)` del campo 14 (F-120, R1-R5, R9).

    Un numero es `(1, numero)`; `a x b` es `(a, b)` y `a x` es `(a, None)`, cada
    lado con su signo; vacio o raro es `(None, None)`. Un factor 0 es un factor.
    """
    if texto is None:
        return None, None
    limpio = texto.strip(" ")
    solo = numero(limpio)
    if solo is not None:
        return Decimal(1), solo
    if not _FACTOR_RENDIMIENTO.fullmatch(limpio):
        return None, None
    factor, _, rendimiento = limpio.partition("x")
    return numero(factor), numero(rendimiento)


def tipo_elemento(codigo: str | None) -> str:
    """La traduccion del campo 16 (D8): vacio es SIN_TIPO y lo raro DESCONOCIDO."""
    if codigo is None or codigo == "":
        return TIPO_SIN_TIPO
    return TIPOS_ELEMENTO.get(codigo, TIPO_DESCONOCIDO)


def _texto(campos: Sequence[str], posicion: int) -> str | None:
    """Campo ausente o vacio es NULL (como `NULLIF(btrim(...), '')`)."""
    if posicion >= len(campos):
        return None
    return campos[posicion].strip(" ") or None


def _redondeo(valor: Decimal | None) -> Decimal | None:
    """`ROUND(x, 2)`, o NULL si no cabe en NUMERIC(18,2) (sin `InvalidOperation`)."""
    if valor is None or abs(valor) >= LIMITE_IMPORTE:
        return None
    redondeado = valor.quantize(_CENTIMO, rounding=ROUND_HALF_UP)
    return None if abs(redondeado) >= LIMITE_IMPORTE else redondeado


def _producto(*valores: Decimal | None) -> Decimal | None:
    """El producto EXACTO como el NUMERIC de PostgreSQL (R11), o NULL si falta uno."""
    if any(v is None for v in valores):
        return None
    with localcontext() as contexto:
        contexto.prec = PRECISION_PRODUCTO
        resultado = Decimal(1)
        for valor in valores:
            resultado *= valor
    return resultado


def _enlace(campos: Sequence[str]) -> int | None:
    crudo = campos[POSICIONES["dncpro_id"]] if len(campos) > POSICIONES["dncpro_id"] else ""
    if not _ENLACE.fullmatch(crudo):
        return None
    return int(crudo) or None


def trocear_des(des: str | None) -> tuple[RegistroDes, ...]:
    """Parte el `des` en registros y mapea cada campo por su posicion (R13)."""
    if not des:
        return ()
    registros: list[RegistroDes] = []
    for trozo in _SEPARADOR_REGISTROS.split(des.replace("\r", "")):
        if not _INICIO_REGISTRO.match(trozo):
            continue
        campos = trozo.rstrip("\n").split("|")
        precio = numero(_texto(campos, POSICIONES["precio"]))
        cantidad = numero(_texto(campos, POSICIONES["cantidad_total"]))
        factor, rendimiento = factor_rendimiento(
            _texto(campos, POSICIONES["factor_rendimiento"])
        )
        codigo_tipo = _texto(campos, POSICIONES["tipo_elemento_codigo"])
        es_porcentaje = codigo_tipo in TIPOS_PORCENTAJE
        registros.append(
            RegistroDes(
                orden=len(registros) + 1,
                codigo_elemento=_texto(campos, POSICIONES["codigo_elemento"]),
                descripcion=_texto(campos, POSICIONES["descripcion"]),
                precio=precio,
                cantidad_total=cantidad,
                unidad=_texto(campos, POSICIONES["unidad"]),
                codigo_alternativo=_texto(campos, POSICIONES["codigo_alternativo"]),
                naturaleza_codigo=_texto(campos, POSICIONES["naturaleza_codigo"]),
                rendimiento=rendimiento,
                factor=factor,
                tipo_elemento_codigo=codigo_tipo,
                naturaleza=_texto(campos, POSICIONES["naturaleza"]),
                dncpro_id=_enlace(campos),
                tipo_elemento=tipo_elemento(codigo_tipo),
                # El campo 4 ya lleva el factor: importe_total no lo repite (R7)
                importe_unitario=_redondeo(_producto(precio, factor, rendimiento)),
                importe_total=_redondeo(_producto(cantidad, precio)),
                es_porcentaje=es_porcentaje,
                # el porcentaje, sin el factor (D6); el importe, con el
                porcentaje=(
                    _producto(rendimiento, Decimal(100)) if es_porcentaje else None
                ),
                base_porcentaje=precio if es_porcentaje else None,
                texto_largo=_texto(campos, POSICIONES["texto_largo"]),
            )
        )
    return tuple(registros)


def cod_version_vigente(business_rules: Mapping) -> str:
    """El `cod` de `conext` que marca la version vigente (`business_rules.yaml`).

    Viaja como LITERAL a un SQL compuesto por texto, asi que solo se admiten
    digitos: nada que venga de un fichero editable llega a concatenarse sin
    blindar.
    """
    cod = business_rules.get("sigrid", {}).get("campos_extendidos", {}).get(
        "cod_version_master_vigente"
    )
    if not isinstance(cod, str) or not _COD_VIGENTE.fullmatch(cod):
        raise ValueError(
            f"cod_version_master_vigente tiene que ser solo digitos y es {cod!r}"
        )
    return cod


