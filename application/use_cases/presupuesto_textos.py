# application/use_cases/presupuesto_textos.py
"""
Textos de `sigrid/presupuesto` (F-023), en puro: la descomposicion de VENTA y
CERTIFICACION (`obrparpre.des`, formatos.md §2) y los numeros que se escriben
en ella (R26). Sin base ni red.

Un `des` son registros `~D|` + los campos 1 a 36, cada uno con `|` detras (38
elementos al partir por `|`), separados y terminados por `\\n`. El texto largo
(campo 9) puede llevar saltos dentro: se parte por «salto seguido de `~X|`»,
como el datamart (`descompuestos.py`). La variante antigua de 37 elementos (sin
campo 36) se lee y se conserva; nunca se escribe una linea nueva asi.

Campos (formatos.md §2): 1 codigo, 2 resumen, 3 precio (en un porcentaje, la
BASE: suma de los importes de las lineas anteriores), 4 cantidad total =
factor x rendimiento x medicion a `obr.decc`, 5 unidad, 7 codigo alternativo,
9 texto, 11 y 17 naturaleza (`auxpronat.cod` y `res`), 14 rendimiento o
`<factor>x<rendimiento>`, 16 tipo y 36 siempre `0` (el enlace a `dncpro.ide`,
D18). Importe de una linea = ROUND(factor x rendimiento x campo 3, `obr.decp`).

T0 (escritorio) aun no lo ha confirmado: es lo medido en produccion (PR10,
PR17, PR25, Fh6, Fh8) y lo que lee el datamart.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, localcontext

from domain.models.presupuesto_models import LineaDesIn

#: Campos de un registro vigente (38 elementos al partir por `|`).
CAMPOS = 36
#: R23 (D18): lo unico que la API escribe en el campo 36.
SIN_ENLACE = "0"
#: Tipos (campo 16) cuyo campo 3 es la base y su rendimiento el tanto por uno.
TIPOS_PORCENTAJE = frozenset({"4", "13"})
#: R20: un registro legible tiene al menos estos campos.
MINIMO_CAMPOS_LEGIBLE = 17
#: Cifras con que se multiplica (como el datamart, `PRECISION_PRODUCTO`).
PRECISION = 60

_INICIO = re.compile(r"~[A-Za-z]\|")
_SEPARADOR = re.compile(r"\n(?=~[A-Za-z]\|)")
_NUMERO = re.compile(r"-?([0-9]+(\.[0-9]*)?|\.[0-9]+)")


class DesNoLegible(ValueError):
    """R20: el `des` tiene un registro que no se puede leer: no se toca."""


# --------------------------------------------------------------------------- #
# Numeros (R26)
# --------------------------------------------------------------------------- #


def a_decimal(valor: float | Decimal) -> Decimal:
    """Un numero de la peticion tal como se escribio (`repr`), sin binario."""
    return valor if isinstance(valor, Decimal) else Decimal(repr(valor))


def redondear(valor: Decimal, decimales: int) -> Decimal:
    """R26: mitad hacia arriba (en valor absoluto, como `ROUND` de SQL)."""
    with localcontext() as contexto:
        contexto.prec = PRECISION
        return valor.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)


def formato_numero(valor: Decimal) -> str:
    """R26: punto decimal, sin exponente ni ceros a la derecha; `-0` es `0`."""
    with localcontext() as contexto:
        contexto.prec = PRECISION
        texto = format(valor.normalize(), "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return "0" if texto in ("-0", "") else texto


def numero(texto: str) -> Decimal | None:
    """El valor de un campo numerico, o None si no lo es."""
    return Decimal(texto) if _NUMERO.fullmatch(texto) else None


def _producto(*valores: Decimal) -> Decimal:
    with localcontext() as contexto:
        contexto.prec = PRECISION
        resultado = Decimal(1)
        for valor in valores:
            resultado *= valor
        return resultado


def factor_y_rendimiento(campo14: str) -> tuple[Decimal, Decimal] | None:
    """Campo 14: un numero es `(1, numero)`; `a x b`, `(a, b)`; vacio o raro, None."""
    solo = numero(campo14)
    if solo is not None:
        return Decimal(1), solo
    factor, x, rendimiento = campo14.partition("x")
    a, b = numero(factor), numero(rendimiento)
    return (a, b) if x and a is not None and b is not None else None


# --------------------------------------------------------------------------- #
# Registros
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Registro:
    """Una linea del `des`, sin el `\\n` final, tal cual esta en el texto."""

    texto: str

    @property
    def elementos(self) -> list[str]:
        return self.texto.split("|")

    @property
    def campos(self) -> int:
        """Campos tras `~X`, sin la cadena vacia que deja el ultimo `|`."""
        elementos = self.elementos
        return len(elementos) - 1 - (elementos[-1] == "")

    def campo(self, n: int) -> str:
        return self.elementos[n] if n <= self.campos else ""

    def con(self, cambios: Mapping[int, str]) -> Registro:
        elementos = self.elementos
        for n, valor in cambios.items():
            elementos[n] = valor
        return Registro("|".join(elementos))

    @property
    def legible(self) -> bool:
        """R20 (Fh8): empieza por `~X|`, tiene al menos 17 campos y su campo 14
        esta vacio, es un numero o es `<a>x<b>` con dos numeros."""
        if not _INICIO.match(self.texto) or self.campos < MINIMO_CAMPOS_LEGIBLE:
            return False
        campo14 = self.campo(14)
        return campo14 == "" or factor_y_rendimiento(campo14) is not None

    @property
    def es_porcentaje(self) -> bool:
        return self.campo(16) in TIPOS_PORCENTAJE

    @property
    def factor_rendimiento(self) -> tuple[Decimal, Decimal] | None:
        return factor_y_rendimiento(self.campo(14))

    def importe(self, decp: int) -> Decimal | None:
        """R28: ROUND(factor x rendimiento x campo 3, decp); None si no hay
        rendimiento o el campo 3 no es un numero (vacio cuenta como 0)."""
        fr = self.factor_rendimiento
        precio = numero(self.campo(3) or "0")
        if fr is None or precio is None:
            return None
        return redondear(_producto(fr[0], fr[1], precio), decp)


def leer_des(des: str | None) -> list[Registro]:
    """Los registros del `des`, en su orden; el `\\n` final no es un registro."""
    if not des:
        return []
    return [Registro(trozo) for trozo in _SEPARADOR.split(des.removesuffix("\n"))]


def texto_des(registros: Sequence[Registro]) -> str | None:
    """R22: cada registro con su `\\n`; sin registros, NULL."""
    return "".join(registro.texto + "\n" for registro in registros) or None


def huella(registro: Registro) -> str:
    """R24 (D6b): los 16 primeros hex del SHA-256 del registro en UTF-8, sin el
    `~X|` inicial ni el `\\n` final."""
    cuerpo = registro.texto[3:] if _INICIO.match(registro.texto) else registro.texto
    return hashlib.sha256(cuerpo.encode("utf-8")).hexdigest()[:16]


def lineas(registros: Sequence[Registro]) -> list[dict[str, object]]:
    """R24/R38: `linea` (posicion desde 1) y `huella` de cada registro."""
    return [{"linea": i, "huella": huella(registro)} for i, registro in enumerate(registros, start=1)]


def tiene_enlace_de_compras(registros: Sequence[Registro]) -> bool:
    """R23 (D18): alguna linea con campo 36 distinto de vacio y de `0`."""
    return any(registro.campo(CAMPOS) not in ("", SIN_ENLACE) for registro in registros)


def _exigir_legibles(registros: Sequence[Registro]) -> None:
    if not all(registro.legible for registro in registros):
        raise DesNoLegible("La descomposicion tiene un registro que no se puede leer.")


def _cantidad(fr: tuple[Decimal, Decimal], can: Decimal, decc: int) -> str:
    return formato_numero(redondear(_producto(fr[0], fr[1], can), decc))


def recalcular_cantidades(registros: Sequence[Registro], can: Decimal, decc: int) -> list[Registro]:
    """R20 (D13, Fh8): el campo 4 de cada linea con rendimiento y campo 4 =
    ROUND(factor x rendimiento x `can`, decc). Las lineas sin rendimiento o sin
    campo 4 se dejan como estan. Un registro no legible: `DesNoLegible`."""
    _exigir_legibles(registros)
    nuevos: list[Registro] = []
    for registro in registros:
        fr = registro.factor_rendimiento
        if fr is not None and registro.campo(4) != "":
            registro = registro.con({4: _cantidad(fr, can, decc)})
        nuevos.append(registro)
    return nuevos


def precio_des(registros: Sequence[Registro], decp: int) -> Decimal | None:
    """R28: la suma de los importes si es calculable (todas las lineas con
    rendimiento y precio numerico); si no, o sin lineas, None."""
    importes = [registro.importe(decp) for registro in registros]
    if not importes or any(importe is None for importe in importes):
        return None
    return sum((importe for importe in importes if importe is not None), Decimal(0))


# --------------------------------------------------------------------------- #
# Escribir lineas (R22, R24, R25)
# --------------------------------------------------------------------------- #


def _sin_retorno(texto: str) -> str:
    return texto.replace("\r", "")


def _base(anteriores: Sequence[Registro], decp: int) -> Decimal:
    """R25: base de un porcentaje = suma de los importes de las lineas
    anteriores (una linea sin importe calculable cuenta 0)."""
    return sum((registro.importe(decp) or Decimal(0) for registro in anteriores), Decimal(0))


def linea_nueva(
    linea: LineaDesIn, anteriores: Sequence[Registro], naturalezas: Mapping[str, tuple[str, str]], can: Decimal,
    decc: int, decp: int,
) -> Registro:
    """R22, R25: una linea nueva de 38 elementos con el campo 36 a `0`."""
    rendimiento = a_decimal(linea.rendimiento or 0)
    factor = None if linea.factor is None else a_decimal(linea.factor)
    tipo = "" if linea.tipo is None else str(linea.tipo)
    campos: dict[int, str] = {
        1: linea.codigo or "", 2: linea.resumen or "", 5: linea.unidad or "", 7: linea.codigo_alternativo or "",
        9: _sin_retorno(linea.texto or ""), 16: tipo, CAMPOS: SIN_ENLACE,
        14: formato_numero(rendimiento) if factor is None else f"{formato_numero(factor)}x{formato_numero(rendimiento)}",
    }
    if linea.naturaleza is not None:
        campos[11], campos[17] = naturalezas[clave_naturaleza(linea.naturaleza)]
    if tipo in TIPOS_PORCENTAJE:
        campos[3] = formato_numero(_base(anteriores, decp))
    else:
        campos[3] = formato_numero(a_decimal(linea.precio or 0))
    campos[4] = _cantidad((factor or Decimal(1), rendimiento), can, decc)
    return Registro("~D|" + "|".join(campos.get(n, "") for n in range(1, CAMPOS + 1)) + "|")


def clave_naturaleza(codigo: str) -> str:
    """Como `cod = ?` en la base: sin mayusculas ni blancos finales."""
    return codigo.rstrip().casefold()


def descomposicion_entera(
    lineas_in: Sequence[LineaDesIn], naturalezas: Mapping[str, tuple[str, str]], can: Decimal, decc: int, decp: int,
) -> list[Registro]:
    """R22: el texto entero, linea a linea, con la base de los porcentajes."""
    return descomposicion_sobre([], lineas_in, naturalezas, can, decc, decp)


@dataclass
class CambiosDes:
    """R24: lo que queda tras los cambios; `fallos` (posicion en la peticion,
    desde 1, y codigo) y cuantas altas ya estaban (`lineas_ya_presentes`)."""

    registros: list[Registro]
    fallos: list[tuple[int, str]] = field(default_factory=list)
    ya_presentes: int = 0


def _campos_pedidos(
    actual: Registro, linea: LineaDesIn, naturalezas: Mapping[str, tuple[str, str]]
) -> dict[int, str]:
    """Los campos que trae un cambio, ya escritos como en el `des`."""
    pedidos: dict[int, str] = {}
    for n, valor in ((1, linea.codigo), (2, linea.resumen), (5, linea.unidad), (7, linea.codigo_alternativo)):
        if valor is not None:
            pedidos[n] = valor
    if linea.texto is not None:
        pedidos[9] = _sin_retorno(linea.texto)
    if linea.tipo is not None:
        pedidos[16] = str(linea.tipo)
    if linea.precio is not None and not actual.es_porcentaje:
        pedidos[3] = formato_numero(a_decimal(linea.precio))
    if linea.naturaleza is not None:
        pedidos[11], pedidos[17] = naturalezas[clave_naturaleza(linea.naturaleza)]
    if linea.rendimiento is not None or linea.factor is not None:
        fr = actual.factor_rendimiento
        actual_factor = actual.campo(14).partition("x")[0] if "x" in actual.campo(14) else None
        rendimiento = a_decimal(linea.rendimiento) if linea.rendimiento is not None else (fr[1] if fr else None)
        factor = formato_numero(a_decimal(linea.factor)) if linea.factor is not None else actual_factor
        if rendimiento is not None:
            texto = formato_numero(rendimiento)
            pedidos[14] = texto if factor is None else f"{factor}x{texto}"
    return pedidos


def aplicar_cambios_des(
    registros: Sequence[Registro], cambios: Sequence[LineaDesIn], naturalezas: Mapping[str, tuple[str, str]],
    can: Decimal, decc: int, decp: int, *, recalcular: bool,
) -> CambiosDes:
    """R24-R25 (D6b, Fh1). Con `recalcular` (cambio `can`), antes el campo 4 de
    todas las lineas (R20). Cada cambio con `linea` cambia solo sus campos: si
    ya los tiene, no se escribe ni se mira la huella; si no, la huella tiene que
    ser la del texto actual. La base de los porcentajes detras del primer
    cambio se recalcula si todas las anteriores tienen importe. Las altas se
    anaden al final salvo que las ultimas k lineas sean ya, texto a texto, las k
    pedidas (`ya_presentes` = k)."""
    _exigir_legibles(registros)
    resultado = recalcular_cantidades(registros, can, decc) if recalcular else list(registros)
    fallos: list[tuple[int, str]] = []
    cambiadas: list[int] = []
    for posicion, linea in enumerate(cambios, start=1):
        if linea.linea is None:
            continue
        indice = linea.linea - 1
        if indice >= len(registros):
            fallos.append((posicion, "linea_no_encontrada"))
            continue
        actual = registros[indice]
        distintos = {n: v for n, v in _campos_pedidos(actual, linea, naturalezas).items() if actual.campo(n) != v}
        if not distintos:
            continue
        if linea.huella != huella(actual):
            fallos.append((posicion, "linea_no_coincide"))
            continue
        nuevo = resultado[indice].con(distintos)
        if 14 in distintos and (fr := nuevo.factor_rendimiento) is not None:
            nuevo = nuevo.con({4: _cantidad(fr, can, decc)})
        resultado[indice] = nuevo
        cambiadas.append(indice)
    if cambiadas:
        for indice in range(min(cambiadas) + 1, len(resultado)):
            anteriores = resultado[:indice]
            if resultado[indice].es_porcentaje and all(r.importe(decp) is not None for r in anteriores):
                resultado[indice] = resultado[indice].con({3: formato_numero(_base(anteriores, decp))})
    altas = [linea for linea in cambios if linea.linea is None]
    k = len(altas)
    if k and len(resultado) >= k:
        ya = descomposicion_sobre(resultado[:-k], altas, naturalezas, can, decc, decp)
        if ya == resultado[-k:]:
            return CambiosDes(registros=resultado, fallos=fallos, ya_presentes=k)
    return CambiosDes(registros=resultado + descomposicion_sobre(resultado, altas, naturalezas, can, decc, decp),
                      fallos=fallos)


def descomposicion_sobre(
    anteriores: Sequence[Registro], altas: Sequence[LineaDesIn], naturalezas: Mapping[str, tuple[str, str]],
    can: Decimal, decc: int, decp: int,
) -> list[Registro]:
    """Las altas escritas una tras otra detras de `anteriores`."""
    nuevas: list[Registro] = []
    for linea in altas:
        nuevas.append(linea_nueva(linea, [*anteriores, *nuevas], naturalezas, can, decc, decp))
    return nuevas
