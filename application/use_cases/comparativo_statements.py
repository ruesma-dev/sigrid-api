# application/use_cases/comparativo_statements.py
"""
Constructor PURO de `sigrid/comparativo` (F-020): numeracion, estados, fechas,
UTE, cuadre de los importes que manda la app e `INSERT` por bloques.

Principio del humano: la API registra lo que manda la app. Nada de este modulo
calcula un valor que se escriba: `fallos_de_cuadre` solo COMPARA y su
`esperado` es diagnostico (R24, D14). Sin E/S.

Pendiente de T0 (medicion del esquema vivo): el SQL constante `LC1`-`LC16` y
`EC1`-`EC12` (T3) y los constructores de filas (T9).
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Any

from application.use_cases.albaran_compra_statements import redondear_euros, siguiente_cod
from domain.models.comparativo_models import ComparativoError, LineaComparativoIn, OfertaIn

#: `con.tip` del comparativo y de la oferta.
TIP_COMPARATIVO = 46
TIP_OFERTA = 12
#: Cifras del numero de serie (M78, M86): `0730.0_0005`, `OC26/8653`, `COM26/0015`.
CIFRAS_SERIE = 4
#: R28: la serie `<OBR>` numera tras el `cod` de la DNC y un guion bajo.
SERIE_OBRA = "<OBR>"
#: El marcador del anio de dos cifras en `sercon.cod` (M78: `COM<AÑO2>/`).
_ANIO2 = re.compile(re.escape("<AÑO2>"), re.IGNORECASE)
#: R26: la serie de las ofertas (`sercon` 112, `OC<año2>/`).
PREFIJO_OFERTA = "OC"


# --------------------------------------------------------------------------- #
# T4 · Numeracion (R10, R26, R28)
# --------------------------------------------------------------------------- #


def _aa(fecha: int) -> str:
    return f"{(fecha // 10000) % 100:02d}"


def prefijo_comparativo(serie_cod: str, dnc_cod: str, fecha: int) -> str:
    """R28: el prefijo del `cod` en la serie que manda la app. `<OBR>` ->
    `<dnc.cod>_`; una serie con UN `<AÑO2>` -> ese texto con el anio de `fecha`.
    Cualquier otro patron no se sabe numerar: `ValueError` (`serie_no_valida`)."""
    patron = str(serie_cod or "").strip()
    if patron == SERIE_OBRA:
        dnc = str(dnc_cod or "").strip()
        if not dnc:
            raise ValueError("La serie <OBR> necesita el cod de la DNC.")
        return f"{dnc}_"
    if len(_ANIO2.findall(patron)) != 1 or "<" in _ANIO2.sub("", patron):
        raise ValueError(f"La serie '{patron}' no tiene un patron que se sepa numerar.")
    return _ANIO2.sub(_aa(fecha), patron)


def cod_comparativo(serie_cod: str, dnc_cod: str, fecha: int, maximo: int | None) -> str:
    """R28: prefijo + (`MAX` + 1) a 4 cifras; mas alla de 9999, mas cifras."""
    return siguiente_cod(prefijo_comparativo(serie_cod, dnc_cod, fecha), maximo, cifras=CIFRAS_SERIE)


def prefijo_oferta(fecha: int) -> str:
    """R26: `OC<aa>/` con el anio de la `fecha` de la oferta."""
    return f"{PREFIJO_OFERTA}{_aa(fecha)}/"


def cods_de_ofertas(fechas: Sequence[int], maximos: Mapping[str, int | None]) -> list[str]:
    """R26: el `cod` de cada oferta, en el orden de la peticion, seguidos dentro
    de cada `OC<aa>/` a partir de su `MAX` leido (`maximos[prefijo]`, `None` si
    la serie esta vacia). Un prefijo sin leer es un error del llamante."""
    siguientes = {prefijo: maximo or 0 for prefijo, maximo in maximos.items()}
    cods: list[str] = []
    for fecha in fechas:
        prefijo = prefijo_oferta(fecha)
        actual = siguientes[prefijo]
        cods.append(siguiente_cod(prefijo, actual, cifras=CIFRAS_SERIE))
        siguientes[prefijo] = actual + 1
    return cods


# --------------------------------------------------------------------------- #
# T5 · Estados, fechas y UTE (R9b, R9c, R12b, R12c)
# --------------------------------------------------------------------------- #

#: R12c con D20 (b): una oferta nace en 1 PDT, 2 SOL o 3 REB; ADEF (6) no.
ESTADOS_OFERTA_ADMITIDOS: frozenset[int] = frozenset({1, 2, 3})
#: R12d: el estado que deja ademas su `rac` y su `log ope 5` («Oferta recibida»).
ESTADO_OFERTA_RECIBIDA = 3
#: R12c: `sercon.estini` 0 es el primero del circuito, 1 CURS (M87).
ESTADO_INICIAL_POR_DEFECTO = 1
#: R9b, D22: dias de margen de la `fecha` frente a hoy en Madrid. No es un ajuste.
MARGEN_DIAS = 31


def estado_valido(tip: int, est: int, conest: Sequence[Sequence[int]]) -> bool:
    """R12b: `est` es un `conest.est` de ese `tip` (filas `(tip, est)`)."""
    return any(int(fila[0]) == tip and int(fila[1]) == est for fila in conest)


def estado_admitido(tip: int, est: int, serie: Mapping[str, int] | None) -> bool:
    """R12c (D16, D20 (b)): el comparativo, en el inicial de su serie
    (`sercon.estini`; 0 -> 1 CURS); la oferta, en PDT, SOL o REB."""
    if tip == TIP_COMPARATIVO:
        if serie is None:
            return False
        inicial = int(serie.get("estini") or 0) or ESTADO_INICIAL_POR_DEFECTO
        return est == inicial
    if tip == TIP_OFERTA:
        return est in ESTADOS_OFERTA_ADMITIDOS
    return False


def fecha_de(valor: int) -> date:
    return date(valor // 10000, valor // 100 % 100, valor % 100)


def fecha_en_margen(fecha: int, hoy: date) -> bool:
    """R9b (D22): |`fecha` - hoy| <= 31 dias, `hoy` inyectado (Madrid)."""
    return abs((fecha_de(fecha) - hoy).days) <= MARGEN_DIAS


def empresa_en_ute(empresa: int, empstr: Sequence[str | None]) -> bool:
    """R9c (D21): la empresa figura en el `conpro.empstr` (lista de empresas
    separadas por comas) de algun proceso `tip 46`."""
    for texto in empstr:
        for trozo in str(texto or "").split(","):
            trozo = trozo.strip()
            if trozo.isascii() and trozo.isdigit() and int(trozo) == empresa:
                return True
    return False



# --------------------------------------------------------------------------- #
# T8 · Cuadre (R24): SOLO compara. El `esperado` es diagnostico (D14) y no
# llega a ningun constructor de filas.
# --------------------------------------------------------------------------- #

#: R24 (M95): tolerancias medidas en `decimal` sobre 83.013 lineas de 2026.
#: No son ajustes: son la regla de la UI.
TOLERANCIA_LINEA = Decimal("0.01")
TOLERANCIA_NETO = Decimal("0.005")
#: R19: el neto llega con como mucho 10 decimales; con `can` 0 se compara a ellos.
_DECIMALES_NETO = Decimal("1E-10")
_CERO = Decimal(0)
_CIEN = Decimal(100)


def _dec(valor: float | int | Decimal) -> Decimal:
    """`Decimal` de lo que se escribio (`repr` del float), no de su binario."""
    return valor if isinstance(valor, Decimal) else Decimal(repr(valor))


def _fallo(regla: str, campo: str, enviado: Decimal, esperado: Decimal,
           necesidad: int | None = None) -> dict[str, Any]:
    fallo: dict[str, Any] = {"regla": regla, "campo": campo}
    if necesidad is not None:
        fallo["necesidad"] = necesidad
    fallo.update(esperado=float(esperado), diferencia=float(enviado - esperado))
    return fallo


def fallos_de_cuadre(
    oferta: OfertaIn, cantidades: Mapping[int, Decimal], tasas: Mapping[str, Decimal]
) -> list[dict[str, Any]]:
    """R24: las reglas que la oferta NO cumple, cada una con `regla`, `campo`,
    `necesidad` (si es de linea), `esperado` y `diferencia` (enviado - esperado).

    - L1 `importe` = R(`can`·neto) +- 0,01.
    - L2 con `dto`: `importe` = R(`can`·`precio`·(1 - `dto`/100)) +- 0,01 y
      |`can`·neto - `importe`| <= 0,005; con `can` 0, neto = `precio`·(1 - `dto`/100).
    - L3 `cuota_iva` = R(`importe`·tasa), exacta; sin `iva`, 0 (D23). Un IVA que
      no esta en `tasas` es `iva_no_valido` (R20) y no se cuadra aqui.
    - T1 `base` = Σ `importe`; T2 `importe_bruto` = Σ R(`can`·`precio`); T3
      `cuota_iva` = Σ por IVA de R(base del IVA·tasa); T4 `total` = `base` +
      `cuota_iva`. Exactas.

    R = al centimo, mitad hacia arriba (`ROUND_HALF_UP`), en `Decimal`. Las
    `cantidades` son las de las lineas del comparativo, por necesidad.
    """
    fallos: list[dict[str, Any]] = []
    with localcontext() as contexto:
        contexto.prec = 60
        base_por_iva: dict[str, Decimal] = {}
        suma_importes = _CERO
        suma_brutos = _CERO
        iva_desconocido = False
        for precio in oferta.precios:
            n = precio.necesidad
            can = _dec(cantidades[n])
            bruto, neto, importe = _dec(precio.precio), _dec(precio.neto), _dec(precio.importe)
            cuota = _dec(precio.cuota_iva)
            suma_importes += importe
            suma_brutos += redondear_euros(can * bruto)
            esperado = redondear_euros(can * neto)
            if abs(importe - esperado) > TOLERANCIA_LINEA:
                fallos.append(_fallo("L1", "precios.importe", importe, esperado, n))
            if precio.dto is not None:
                factor = 1 - _dec(precio.dto) / _CIEN
                esperado = redondear_euros(can * bruto * factor)
                if abs(importe - esperado) > TOLERANCIA_LINEA:
                    fallos.append(_fallo("L2", "precios.importe", importe, esperado, n))
                if can == 0:
                    exacto = (bruto * factor).quantize(_DECIMALES_NETO, rounding=ROUND_HALF_UP)
                    if neto != exacto:
                        fallos.append(_fallo("L2", "precios.precio_neto", neto, exacto, n))
                elif abs(can * neto - importe) > TOLERANCIA_NETO:
                    repartido = (importe / can).quantize(_DECIMALES_NETO, rounding=ROUND_HALF_UP)
                    fallos.append(_fallo("L2", "precios.precio_neto", neto, repartido, n))
            if precio.iva is None:
                if cuota != 0:
                    fallos.append(_fallo("L3", "precios.cuota_iva", cuota, _CERO, n))
                continue
            tasa = tasas.get(precio.iva)
            if tasa is None:
                iva_desconocido = True
                continue
            base_por_iva[precio.iva] = base_por_iva.get(precio.iva, _CERO) + importe
            esperado = redondear_euros(importe * _dec(tasa))
            if cuota != esperado:
                fallos.append(_fallo("L3", "precios.cuota_iva", cuota, esperado, n))
        totales = oferta.totales
        base, bruto_total = _dec(totales.base), _dec(totales.importe_bruto)
        cuota_total, total = _dec(totales.cuota_iva), _dec(totales.total)
        cuotas = sum(
            (redondear_euros(b * _dec(tasas[iva])) for iva, b in base_por_iva.items()), _CERO
        )
        for regla, campo, enviado, esperado in (
            ("T1", "totales.base", base, suma_importes),
            ("T2", "totales.importe_bruto", bruto_total, suma_brutos),
            ("T3", "totales.cuota_iva", cuota_total, cuotas),
            ("T4", "totales.total", total, base + cuota_total),
        ):
            if regla == "T3" and iva_desconocido:
                continue  # sin la tasa no hay cuota que comparar: ya es `iva_no_valido`
            if enviado != esperado:
                fallos.append(_fallo(regla, campo, enviado, esperado))
    return fallos


# --------------------------------------------------------------------------- #
# T10 · INSERT de varias filas por bloques (R8b)
# --------------------------------------------------------------------------- #

#: Topes de SQL Server por sentencia: 2.100 parametros (uno se deja de margen) y
#: 1.000 filas en un `VALUES` (M93).
MAX_PARAMETROS = 2099
MAX_FILAS_POR_SENTENCIA = 1000
#: R30, R32: las UNICAS tablas que escribe el alta, en su orden de insercion.
TABLAS_DEL_ALTA: tuple[str, ...] = ("con", "com", "comlin", "dco", "dcopro", "comprv", "rac", "log")


def en_bloques(
    tabla: str, columnas: Sequence[str], filas: Sequence[Mapping[str, Any]]
) -> list[tuple[str, list[Any]]]:
    """R8b: `INSERT INTO dbo.<tabla> (cols) VALUES (?, ...), (?, ...)` con
    `floor(2099 / ncols)` filas (y como mucho 1.000) por sentencia, en el orden
    de `filas` y con los parametros en el de `columnas`. Cada fila trae
    EXACTAMENTE `columnas` (lista blanca): ni una mas ni una menos."""
    if tabla not in TABLAS_DEL_ALTA:
        raise ValueError(f"El alta no escribe en dbo.{tabla}.")
    por_sentencia = min(MAX_FILAS_POR_SENTENCIA, MAX_PARAMETROS // len(columnas)) if columnas else 0
    if por_sentencia < 1:
        raise ValueError(f"{len(columnas)} columnas no caben en una sentencia.")
    esperadas = set(columnas)
    for fila in filas:
        if set(fila) != esperadas:
            raise ValueError(
                f"Una fila de {tabla} no trae sus columnas: sobran {sorted(set(fila) - esperadas)}, "
                f"faltan {sorted(esperadas - set(fila))}."
            )
    cabecera = f"INSERT INTO dbo.{tabla} ({', '.join(columnas)}) VALUES "
    marcador = "(" + ", ".join(["?"] * len(columnas)) + ")"
    bloques: list[tuple[str, list[Any]]] = []
    for desde in range(0, len(filas), por_sentencia):
        trozo = filas[desde:desde + por_sentencia]
        bloques.append((
            cabecera + ", ".join([marcador] * len(trozo)),
            [fila[columna] for fila in trozo for columna in columnas],
        ))
    return bloques



# --------------------------------------------------------------------------- #
# T6 · Lineas del comparativo (R14-R17)
# --------------------------------------------------------------------------- #

#: R23: lo que cada `dcopro` copia de su necesidad (`dncpro`), tal cual.
COPIA_DE_LA_NECESIDAD: tuple[str, ...] = (
    "proide", "paride", "cenide", "caaide", "unimed", "res", "tex", "cod2",
)


@dataclass(frozen=True)
class LineaResuelta:
    """Una linea validada: lo que manda la app y lo copiado de las fichas (D13)."""

    indice: int
    necesidad: int
    cantidad: float
    precio_referencia: float
    dncide: int
    obride: int
    natide: int
    cueide: int
    prepma: float
    copia: dict[str, Any] = field(default_factory=dict)


def _entero(valor: Any) -> int:
    return int(valor or 0)


def _fallo_linea(indice: int, necesidad: int, codigo: str, mensaje: str, **extra: Any) -> dict[str, Any]:
    return {"indice": indice, "necesidad": necesidad, "codigo": codigo, "mensaje": mensaje, **extra}


def validar_lineas(
    lineas: Sequence[LineaComparativoIn],
    necesidades: Mapping[int, Mapping[str, Any]],
    obra_ide: int,
    *,
    naturalezas: Mapping[int, Sequence[Any] | None],
    cuentas: Mapping[str, Sequence[int]],
    naturaleza_de_ficha: Mapping[int, str],
    en_otro_comparativo: frozenset[int] | set[int],
) -> tuple[list[LineaResuelta], list[dict[str, Any]]]:
    """R14-R17. `necesidades`: `dncpro.ide` -> su fila (con la `dnc` y `pro.prepma`);
    `naturalezas`: `proide` -> la fila L15A valida de `naturalezas_elegidas` (F-009) o
    `None`; `cuentas`: `cuacomcod` (casefold) -> `cua.ide` de la empresa con ese `cod`;
    `naturaleza_de_ficha`: `proide` -> `auxpronat.cod` de la ficha (para el mensaje).
    TODOS los fallos juntos en `lineas_no_validas`; luego, una sola DNC (R15).
    Avisos (R17) sin rechazar."""
    fallos: list[dict[str, Any]] = []
    avisos: list[dict[str, Any]] = []
    resueltas: list[LineaResuelta] = []
    for indice, linea in enumerate(lineas):
        n = linea.necesidad
        fila = necesidades.get(n)
        if fila is None:
            fallos.append(_fallo_linea(indice, n, "necesidad_no_encontrada",
                                       f"La necesidad {n} no es un dncpro."))
            continue
        if _entero(fila["obride"]) != obra_ide:
            fallos.append(_fallo_linea(indice, n, "necesidad_de_otra_obra",
                                       f"La necesidad {n} es de la DNC de otra obra."))
            continue
        proide = _entero(fila["proide"])
        if _entero(fila["nivpad"]) or not proide or not _entero(fila["paride"]):
            fallos.append(_fallo_linea(indice, n, "necesidad_no_comprable",
                                       f"La necesidad {n} es un nodo padre o no tiene producto o partida."))
            continue
        producto = str(fila.get("pro_cod") or "").strip()
        de_ficha = str(naturaleza_de_ficha.get(proide) or "").strip()
        naturaleza = naturalezas.get(proide)
        if naturaleza is None:
            fallos.append(_fallo_linea(
                indice, n, "naturaleza_no_valida",
                f"El producto '{producto}' no tiene una naturaleza valida en su ficha ('{de_ficha}').",
                producto=producto, naturaleza=de_ficha,
            ))
            continue
        cuacomcod = str(naturaleza[5] or "").strip()
        candidatas = list(cuentas.get(cuacomcod.casefold(), []))
        if len(candidatas) != 1:
            fallos.append(_fallo_linea(
                indice, n, "cuenta_no_resuelta",
                f"La naturaleza '{naturaleza[1]}' del producto '{producto}' no da una unica cuenta "
                f"'{cuacomcod}' en la empresa ({len(candidatas)}).",
                producto=producto, naturaleza=str(naturaleza[1] or "").strip(),
            ))
            continue
        if n in en_otro_comparativo:
            avisos.append({"indice": indice, "necesidad": n, "codigo": "necesidad_en_otro_comparativo",
                           "mensaje": f"La necesidad {n} ya esta en otro comparativo."})
        if _entero(fila["adjctride"]):
            avisos.append({"indice": indice, "necesidad": n, "codigo": "necesidad_adjudicada",
                           "mensaje": f"La necesidad {n} ya esta adjudicada a un contrato."})
        resueltas.append(LineaResuelta(
            indice=indice, necesidad=n, cantidad=linea.cantidad,
            precio_referencia=linea.precio_referencia, dncide=_entero(fila["dncide"]),
            obride=_entero(fila["obride"]), natide=_entero(naturaleza[0]), cueide=_entero(candidatas[0]),
            prepma=float(fila["prepma"] or 0),
            copia={columna: fila[columna] for columna in COPIA_DE_LA_NECESIDAD},
        ))
    if fallos:
        raise ComparativoError(
            f"{len(fallos)} linea(s) no validas: no se ha escrito nada.",
            codigo="lineas_no_validas", details={"lineas": fallos},
        )
    if len({linea.dncide for linea in resueltas}) > 1:
        raise ComparativoError(
            "Las necesidades son de mas de un documento de necesidades (DNC).",
            codigo="necesidades_de_varios_documentos",
        )
    return resueltas, avisos
