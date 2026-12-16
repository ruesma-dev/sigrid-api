# application/use_cases/comparativo_statements.py
"""
Constructor PURO de `sigrid/comparativo` (F-020): numeracion, estados, fechas,
UTE, cuadre de los importes que manda la app e `INSERT` por bloques.

Principio del humano: la API registra lo que manda la app. Nada de este modulo
calcula un valor que se escriba: `fallos_de_cuadre` solo COMPARA y su
`esperado` es diagnostico (R24, D14). Sin E/S.

Tambien: validacion de lineas y ofertas contra lo leido (T6, T7), las filas por
lista blanca del esquema vivo de T0 (T9) y el SQL constante `LC*`/`EC*` (T3),
solo con marcadores `?` y validado con `DatabaseReferenceGuard`. Ninguna
sentencia lleva `UPDATE` ni `DELETE` ni nombra las tablas de R32.
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from types import MappingProxyType
from typing import Any

from application.use_cases.albaran_compra_statements import (
    _DCA_TEXTO,
    DCA_COLUMNAS,
    L15C_CUENTAS,
    L15D_NATURALEZA_DE_FICHA,
    redondear_euros,
    siguiente_cod,
    texto_de_dto,
)
from application.use_cases.parte_reclamacion_statements import (
    CON_COLUMNAS,
    LOG_COLUMNAS,
)
from domain.models.comparativo_models import (
    ComparativoError,
    LineaComparativoIn,
    OfertaIn,
    PrecioOfertaIn,
)
from infrastructure.security.database_reference_guard import DatabaseReferenceGuard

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


def _dec(valor: float | Decimal) -> Decimal:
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
    oferta: OfertaIn,
    cantidades: Mapping[int, Decimal],
    tasas: Mapping[str, Decimal],
    ivaides: Mapping[str, int] | None = None,
) -> list[dict[str, Any]]:
    """R24: las reglas que la oferta NO cumple, cada una con `regla`, `campo`,
    `necesidad` (si es de linea), `esperado` y `diferencia` (enviado - esperado).

    - L1 `importe` = R(`can`·neto) +- 0,01.
    - L2 con `dto`: `importe` = R(`can`·`precio`·(1 - `dto`/100)) +- 0,01 y
      |`can`·neto - `importe`| <= 0,005; con `can` 0, neto = `precio`·(1 - `dto`/100).
    - L3 `cuota_iva` = R(`importe`·tasa), exacta; sin `iva`, 0 (D23). Un IVA que
      no esta en `tasas` es `iva_no_valido` (R20) y no se cuadra aqui.
    - T1 `base` = Σ `importe`; T2 `importe_bruto` = Σ R(`can`·`precio`); T3
      `cuota_iva` = Σ por IVA de R(base del IVA·tasa), agrupando por `ivaide`
      cuando llega `ivaides` (el `cod` tal como se escribio -> `ide`); T4 `total` = `base` +
      `cuota_iva`. Exactas.

    R = al centimo, mitad hacia arriba (`ROUND_HALF_UP`), en `Decimal`. Las
    `cantidades` son las de las lineas del comparativo, por necesidad.
    """
    fallos: list[dict[str, Any]] = []
    with localcontext() as contexto:
        contexto.prec = 60
        base_por_iva: dict[Any, Decimal] = {}
        tasa_de: dict[Any, Decimal] = {}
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
            grupo = ivaides.get(precio.iva, precio.iva) if ivaides else precio.iva
            base_por_iva[grupo] = base_por_iva.get(grupo, _CERO) + importe
            tasa_de[grupo] = _dec(tasa)
            esperado = redondear_euros(importe * _dec(tasa))
            if cuota != esperado:
                fallos.append(_fallo("L3", "precios.cuota_iva", cuota, esperado, n))
        totales = oferta.totales
        base, bruto_total = _dec(totales.base), _dec(totales.importe_bruto)
        cuota_total, total = _dec(totales.cuota_iva), _dec(totales.total)
        cuotas = sum(
            (redondear_euros(b * tasa_de[grupo]) for grupo, b in base_por_iva.items()), _CERO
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



# --------------------------------------------------------------------------- #
# T7 · Ofertas (R2, R9b, R12, R12b, R12c, R19-R21, R24)
# --------------------------------------------------------------------------- #

#: R20: el ente de una oferta es un `prv` (5) o una referencia `ref` (40).
TIP_PROVEEDOR = 5
TIP_REFERENCIA = 40
TIPS_DE_ENTE: frozenset[int] = frozenset({TIP_PROVEEDOR, TIP_REFERENCIA})


@dataclass(frozen=True)
class OfertaResuelta:
    """Una oferta validada: la de la peticion y lo leido de sus fichas."""

    indice: int
    oferta: OfertaIn
    ente: Mapping[str, Any]
    forma_pago: Mapping[str, Any]
    empide: int
    ivaides: dict[int, int]


def emparejar_precios(
    lineas: Sequence[LineaComparativoIn], precios: Sequence[PrecioOfertaIn]
) -> dict[int, PrecioOfertaIn] | None:
    """R2: los precios de una oferta por `necesidad`; `None` si falta, sobra o se
    repite alguna (el modelo ya lo rechaza: esto es la segunda barrera)."""
    por_necesidad: dict[int, PrecioOfertaIn] = {}
    for precio in precios:
        if precio.necesidad in por_necesidad:
            return None
        por_necesidad[precio.necesidad] = precio
    if set(por_necesidad) != {linea.necesidad for linea in lineas}:
        return None
    return por_necesidad


def _clave(texto: Any) -> str:
    return str(texto or "").strip().casefold()


def validar_ofertas(
    ofertas: Sequence[OfertaIn],
    *,
    entes: Mapping[int, Mapping[str, Any]],
    formas_pago: Mapping[str, Mapping[str, Any]],
    ivas: Mapping[str, tuple[int, Decimal]],
    conest: Sequence[Sequence[int]],
    empleados: Mapping[str, int],
    empide_comparativo: int,
    hoy: date,
    cantidades: Mapping[int, Decimal],
) -> list[OfertaResuelta]:
    """R20: cada oferta con TODOS sus fallos (`ofertas_no_validas`, `details.ofertas`
    con `{indice, codigo, mensaje[, necesidad][, campo, esperado, diferencia]}`).
    `entes`: `con.ide` -> fila (`tip`, `fecbaj`) de la empresa; `formas_pago`,
    `ivas` y `empleados`, por `cod` en `casefold`. El mismo ente dos veces vale (M86).
    El empleado de la oferta, si no lo trae, es el del comparativo (D9)."""
    fallos: list[dict[str, Any]] = []
    resueltas: list[OfertaResuelta] = []
    for indice, oferta in enumerate(ofertas):
        propios: list[dict[str, Any]] = []

        def falla(
            codigo: str, mensaje: str, *, _propios: list[dict[str, Any]] = propios, _indice: int = indice,
            **extra: Any,
        ) -> None:
            _propios.append({"indice": _indice, "codigo": codigo, **extra, "mensaje": mensaje})

        ente = entes.get(oferta.ente)
        if ente is None or _entero(ente["tip"]) not in TIPS_DE_ENTE or _entero(ente["fecbaj"]):
            falla("ente_no_encontrado",
                  f"El ente {oferta.ente} no es un proveedor ni una referencia sin baja de la empresa.")
        forma = formas_pago.get(_clave(oferta.forma_pago))
        if forma is None:
            falla("forma_pago_no_valida", f"La forma de pago '{oferta.forma_pago}' no existe.")
        ivaides: dict[int, int] = {}
        tasas: dict[str, Decimal] = {}
        ide_de_iva: dict[str, int] = {}
        for precio in oferta.precios:
            if precio.dto is None and precio.precio_neto is not None and precio.precio_neto != precio.precio:
                falla("precio_neto_sin_dto",
                      "Sin dto, el precio neto (si viene) tiene que ser el precio.",
                      necesidad=precio.necesidad)
            if precio.iva is None:
                ivaides[precio.necesidad] = 0
                continue
            iva = ivas.get(_clave(precio.iva))
            if iva is None:
                falla("iva_no_valido", f"El IVA '{precio.iva}' no existe en la empresa.",
                      necesidad=precio.necesidad)
                continue
            ivaides[precio.necesidad] = int(iva[0])
            tasas[precio.iva] = iva[1]
            ide_de_iva[precio.iva] = int(iva[0])
        if not fecha_en_margen(oferta.fecha, hoy):
            falla("fecha_fuera_de_margen",
                  f"La fecha {oferta.fecha} esta a mas de {MARGEN_DIAS} dias de hoy.")
        empide = empide_comparativo
        if oferta.empleado is not None:
            encontrado = empleados.get(_clave(oferta.empleado))
            if encontrado is None:
                falla("empleado_no_encontrado",
                      f"El empleado '{oferta.empleado}' no es un empleado sin baja de la empresa.")
            else:
                empide = int(encontrado)
        if not estado_valido(TIP_OFERTA, oferta.estado, conest):
            falla("estado_no_valido", f"El estado {oferta.estado} no es de una oferta (conest 12).")
        elif not estado_admitido(TIP_OFERTA, oferta.estado, None):
            falla("estado_no_admitido",
                  f"Una oferta nace en PDT, SOL o REB; no en el estado {oferta.estado}.")
        for cuadre in fallos_de_cuadre(oferta, cantidades, tasas, ide_de_iva):
            falla("totales_no_cuadran", f"No cuadra {cuadre['campo']} (regla {cuadre['regla']}).",
                  **cuadre)
        if propios:
            fallos.extend(propios)
            continue
        assert ente is not None and forma is not None
        resueltas.append(OfertaResuelta(indice=indice, oferta=oferta, ente=ente, forma_pago=forma,
                                        empide=empide, ivaides=ivaides))
    if fallos:
        raise ComparativoError(
            f"{len({f['indice'] for f in fallos})} oferta(s) no validas: no se ha escrito nada.",
            codigo="ofertas_no_validas", details={"ofertas": fallos},
        )
    return resueltas


# --------------------------------------------------------------------------- #
# T9 · Filas por lista blanca (R12d, R18, R22-R29). Copian lo que llega: ninguna
# calcula un importe. Lo no nombrado, el vacio de su tipo segun T0 (0, `''` o
# NULL en `text`/`image`). Sin `ide`, `cod` ni enlaces: los pone `numerar`.
# --------------------------------------------------------------------------- #

#: R18, R22, R27 (M80): paso de `pos` entre lineas.
POS_PASO = 64

#: T0 (`progress/esquema_F-020.json`): columnas en su orden fisico.
COM_COLUMNAS: tuple[str, ...] = (
    "ide", "dncide", "obride", "empide", "natide", "cocide", "tex", "comide", "fecent", "feclim",
    "fecsum", "feccon", "prmide", "horlim", "pexide", "tipsub", "fecdiv", "ppoide", "fecinirec",
    "fecfinrec",
)
COMLIN_COLUMNAS: tuple[str, ...] = (
    "ide", "comide", "dncproide", "pos", "dncide", "ctride", "can", "pre", "rqsproide", "dcoproide",
    "canant", "numlin",
)
COMPRV_COLUMNAS: tuple[str, ...] = (
    "ide", "comide", "prvide", "refide", "pos", "docide", "shrlst", "tabtec", "fecndaenv", "fecndarec",
)
DCOPRO_COLUMNAS: tuple[str, ...] = (
    "ide", "docide", "proide", "pos", "pre", "can", "tar", "dto", "tot", "fec", "pla", "res", "tex",
    "cueide", "envide", "almide", "ivaide", "ivacuo", "reqcuo", "prepma", "lintip", "cenide", "caaide",
    "anades", "tardiv", "totdiv", "cod2", "refent", "garfec", "gardes", "unimed", "docoritip",
    "docoricod", "docoriide", "linoriide", "canser", "canfac", "cancan", "canorilin", "canoriant",
    "canoriori", "imporiant", "imporiori", "taride", "dncide", "dncproide", "comide", "comlinide",
    "obride", "paride", "natide", "parcandes", "med", "canmed", "pac", "item", "desesp", "nueusa",
    "edilin", "texcom", "anexo", "fecimp", "canped", "imporiantdiv", "imporioridiv", "ico", "ivaope",
    "vmg", "ao", "canant", "numlin",
)
RAC_COLUMNAS: tuple[str, ...] = (
    "ide", "conide", "asiide", "res", "est1", "est2", "usu", "fec", "hor", "fir", "nodesa", "tex",
    "datpro", "conproide", "conaccide", "dogide",
)

#: R30: cada tabla del alta con su lista blanca.
COLUMNAS_DE_ALTA: dict[str, tuple[str, ...]] = {
    "con": CON_COLUMNAS, "com": COM_COLUMNAS, "comlin": COMLIN_COLUMNAS, "dco": DCA_COLUMNAS,
    "dcopro": DCOPRO_COLUMNAS, "comprv": COMPRV_COLUMNAS, "rac": RAC_COLUMNAS, "log": LOG_COLUMNAS,
}

#: T0: columnas `text`/`image` (vacio NULL) y `varchar` (vacio `''`) de cada tabla.
_NULAS: dict[str, frozenset[str]] = {
    "con": frozenset({"tex"}), "com": frozenset({"tex"}), "comlin": frozenset(), "comprv": frozenset(),
    "dco": frozenset({"eiotex", "eittra", "pagtex", "pagfor", "tex", "dircon1", "dirdir1", "dircon2",
                      "dirdir2", "dircon3", "dirdir3", "emptex", "texent"}),
    "dcopro": frozenset({"tex", "med", "desesp", "texcom"}),
    "rac": frozenset({"tex"}), "log": frozenset({"tex", "err"}),
}
_TEXTOS: dict[str, frozenset[str]] = {
    "con": frozenset({"cod", "res", "ico", "delo", "del", "obr", "doc"}),
    "com": frozenset(), "comlin": frozenset(), "comprv": frozenset(),
    "dco": _DCA_TEXTO - _NULAS["dco"],
    "dcopro": frozenset({"dto", "res", "cod2", "refent", "unimed", "docoricod", "pac", "ico", "ao"}),
    "rac": frozenset({"res", "usu"}), "log": frozenset({"usu", "tab", "cod", "res"}),
}

#: R12d: proceso «Oferta recibida» (M96: `conpro` 1622, 1 PDT -> 3 REB).
CONPRO_OFERTA_RECIBIDA = 1622
EST_OFERTA_PENDIENTE = 1
LOG_OPE_ALTA = 1
LOG_OPE_PROCESO = 5
LOG_TEX_OFERTA_RECIBIDA = "Oferta recibida"
#: R25 (M83): fijas del alta de la oferta.
DCO_CLA = 0
DCO_TIPGAR = -1

#: R25 (D13): lo que la `dco` copia de la ficha del ente (y del `prv`, su cuenta,
#: banco y direccion). Nada mas.
FICHA_DEL_ENTE: frozenset[str] = frozenset({
    "entcod", "entres", "entcif", "entciftip", "entcifpai", "diremp1", "cueide", "eioide",
    "banban", "bansuc", "bandig", "bancue", "ban", "bantipide", "dirdir1",
})


def _vacia(tabla: str) -> dict[str, Any]:
    nulas, textos = _NULAS[tabla], _TEXTOS[tabla]
    return {
        columna: None if columna in nulas else "" if columna in textos else 0
        for columna in COLUMNAS_DE_ALTA[tabla]
    }


def _con_valores(tabla: str, **valores: Any) -> dict[str, Any]:
    fila = _vacia(tabla)
    ajenas = set(valores) - set(fila)
    if ajenas:
        raise ValueError(f"{tabla} no tiene las columnas {sorted(ajenas)}.")
    fila.update(valores)
    return fila


def construir_con(*, tip: int, emp: int, res: str, fec: int, est: int, tiemod: float) -> dict[str, Any]:
    """R26, R28: `con` del comparativo (46) o de la oferta (12); `cod` al numerar."""
    return _con_valores("con", ide=None, emp=emp, tip=tip, cod=None, res=res, fec=fec, est=est,
                        tiemod=tiemod)


def construir_com(*, dncide: int, obride: int, empide: int, natide: int, cocide: int) -> dict[str, Any]:
    """R29: `com` con la DNC, la obra, el empleado, la actividad y el tipo de contrato."""
    return _con_valores("com", ide=None, dncide=dncide, obride=obride, empide=empide, natide=natide,
                        cocide=cocide)


def construir_comlin(*, k: int, dncproide: int, dncide: int, can: float, pre: float) -> dict[str, Any]:
    """R18: la linea k (1..N) del comparativo: `pos` 64·k, `numlin` k, `can` y `pre` tal cual."""
    return _con_valores("comlin", ide=None, comide=None, dncproide=dncproide, dncide=dncide,
                        pos=POS_PASO * k, numlin=k, can=can, pre=pre)


def construir_dco(
    *, entide: int, entref: str, pago: Mapping[str, Any], empide: int, ficha: Mapping[str, Any],
    obride: int, cenide: int, almide: int, cocide: int, hor: int, synckey: str,
    totales: Mapping[str, float],
) -> dict[str, Any]:
    """R24b, R25: la cabecera de la oferta por lista blanca. Los totales, TAL COMO
    LLEGAN (`impbru`, `totbas` = `impnet`, `totiva`, `totdoc` = `tot` = `totpag`)."""
    ajenas = set(ficha) - FICHA_DEL_ENTE
    if ajenas:
        raise ValueError(f"La ficha del ente no aporta {sorted(ajenas)}.")
    fila = _con_valores("dco", **dict(ficha))
    fila.update(
        ide=None, comide=None, cla=DCO_CLA, tipgar=DCO_TIPGAR, entide=entide, entref=entref,
        pagide=pago["ide"], pagtex=pago["res"], pagfor=pago["formul"], efeide=pago["efeide"],
        empide=empide, obride=obride, cenide=cenide, almide=almide, cocide=cocide, hor=hor,
        synckey=synckey, impbru=totales["importe_bruto"], totbas=totales["base"],
        impnet=totales["base"], totiva=totales["cuota_iva"], totdoc=totales["total"],
        tot=totales["total"], totpag=totales["total"],
    )
    return fila


def construir_dcopro(
    *, linea: LineaResuelta, precio: PrecioOfertaIn, ivaide: int, almide: int, k: int
) -> dict[str, Any]:
    """R22, R23: la linea de la oferta para la linea k del comparativo, sin
    recalcular: `can` de la `comlin`, `tar` el bruto, `pre` el neto que manda la
    app, `dto` en texto de Sigrid, `tot` el importe y `ivacuo` la cuota."""
    return _con_valores(
        "dcopro", ide=None, docide=None, comide=None, comlinide=None, **linea.copia,
        can=linea.cantidad, tar=precio.precio, pre=precio.neto,
        dto=texto_de_dto(precio.dto) if precio.dto is not None else "", tot=precio.importe,
        ivacuo=precio.cuota_iva, ivaide=ivaide, natide=linea.natide, cueide=linea.cueide,
        prepma=linea.prepma, almide=almide, obride=linea.obride, dncide=linea.dncide,
        dncproide=linea.necesidad, pos=POS_PASO * k, numlin=k,
    )


def construir_comprv(*, tip_ente: int, entide: int, k: int) -> dict[str, Any]:
    """R27: el ente k-esimo del comparativo: `prvide` (un `prv`) o `refide` (un `ref`)."""
    if tip_ente not in TIPS_DE_ENTE:
        raise ValueError(f"El ente es de tip {tip_ente}: ni prv ni ref.")
    return _con_valores(
        "comprv", ide=None, comide=None, docide=None, pos=POS_PASO * k,
        prvide=entide if tip_ente == TIP_PROVEEDOR else 0,
        refide=entide if tip_ente == TIP_REFERENCIA else 0,
    )


def construir_rac(
    *, conproide: int, res: str, est1: int, est2: int, usu: str, fec: int, hor: int
) -> dict[str, Any]:
    """R12d (D19 (a), M96): lo que deja el proceso que pone el estado."""
    return _con_valores("rac", ide=None, conide=None, conproide=conproide, res=res, est1=est1,
                        est2=est2, usu=usu, fec=fec, hor=hor)


def construir_log(
    *, emp: int, tip: int, usu: str, fec: int, hor: int, ope: int = LOG_OPE_ALTA, tex: str | None = None
) -> dict[str, Any]:
    """R30, R12d (M79, M96): `ope 1` por cada `con`, `ope 5` por proceso; `tab` `con`,
    `ori` 0, `est` 1, `res` vacio. `cod` al numerar."""
    return _con_valores("log", ide=None, emp=emp, ori=0, ope=ope, fec=fec, hor=hor, usu=usu,
                        tab="con", tip=tip, cod=None, tex=tex, est=1)


# --------------------------------------------------------------------------- #
# T3 · SQL (design §6-§7). Solo marcadores `?`; ningun literal. Lecturas LC* (en
# previa y antes de la transaccion) y EC* (dentro, con UPDLOCK, HOLDLOCK). Sin
# UPDATE ni DELETE: el alta solo inserta (EC9, `en_bloques`).
# --------------------------------------------------------------------------- #

TIP_DNC = 36
TIP_OBRA = 42
TIP_EMPLEADO = 43
TIP_IVA = 23
#: R28: `LEFT(cod, LEN(prefijo)) = prefijo` y el sufijo, solo cifras (sin `LIKE`
#: sobre el `cod` de la DNC, que puede traer `_` o `%`).
SUFIJO_NO_NUMERICO = "%[^0-9]%"
#: EC4-EC8: las tablas con su propio `MAX(ide)` (`com` y `dco` usan el `ide` del `con`).
TABLAS_CON_IDE: tuple[str, ...] = ("con", "comlin", "comprv", "dcopro", "rac", "log")

#: Columnas de cada necesidad (LC7), en orden: R14-R16, R23 y la DNC.
NECESIDAD: tuple[str, ...] = (
    "ide", "dncide", "obride", "dnc_cod", "proide", "pro_cod", "paride", "nivpad", "adjctride",
    "cenide", "caaide", "unimed", "res", "tex", "cod2", "prepma",
)
#: Ficha del ente (LC9P y LC9R) -> columna de la `dco` (R25, D13). Mismas columnas
#: que F-015 (`DCA_IDENTIDAD`): `raz`, `cif`, `tipcif`, `cifpai`. `entres` es la
#: `raz` si no esta vacia y, si lo esta, el `con.res` del ente (M117, CR1.5).
FICHA_COMUN: dict[str, str] = {
    "entres": "raz", "entcif": "cif", "entciftip": "tipcif", "entcifpai": "cifpai",
}
#: Solo del `prv` (R25): cuenta, IVA intracomunitario, banco y direccion (`prv.dir`).
FICHA_DEL_PRV: dict[str, str] = {
    "cueide": "cueide", "eioide": "eioide", "banban": "banban", "bansuc": "bansuc",
    "bandig": "bandig", "bancue": "bancue", "ban": "ban", "bantipide": "bantipide", "dirdir1": "dir",
}


def _marcadores(n: int) -> str:
    return "(" + ", ".join(["?"] * n) + ")"


def _lista(columnas: Sequence[str], alias: str) -> str:
    return ", ".join(f"{alias}.{columna}" for columna in columnas)


class ComparativoStatements:
    """El SQL de `sigrid/comparativo`: cada metodo devuelve `(sql, params)`."""

    LC1_USUARIO = "SELECT TOP (1) cod FROM dbo.usu WHERE cod = ?"
    LC16_UTE = "SELECT ide, empstr FROM dbo.conpro WHERE tip = ? AND ISNULL(empstr, ?) <> ?"
    LC2_OBRA = (
        "SELECT c.ide, o.cenide, o.almide FROM dbo.con c JOIN dbo.obr o ON o.ide = c.ide "
        "WHERE c.tip = ? AND c.emp = ? AND c.cod = ? AND c.fecbaj = ?"
    )
    LC3_SERIE = "SELECT ide, tip, emp, cod, estini FROM dbo.sercon WHERE ide = ?"
    LC4_ACTIVIDAD = "SELECT ide, cod, fecbaj FROM dbo.auxpronat WHERE cod = ?"
    LC5_TIPO_CONTRATO = "SELECT ide, cod FROM dbo.auxobrcoc WHERE cod = ?"
    LC6_EMPLEADOS = (
        "SELECT ide, cod FROM dbo.con WHERE tip = ? AND emp = ? AND fecbaj = ? AND cod IN {marcadores}"
    )
    LC7_NECESIDADES = (
        "SELECT p.ide, p.dncide, d.obride, dc.cod, p.proide, pc.cod, p.paride, p.nivpad, p.adjctride, "
        "p.cenide, p.caaide, p.unimed, p.res, p.tex, p.cod2, ISNULL(r.prepma, ?) "
        "FROM dbo.dncpro p JOIN dbo.dnc d ON d.ide = p.dncide JOIN dbo.con dc ON dc.ide = d.ide "
        "LEFT JOIN dbo.pro r ON r.ide = p.proide LEFT JOIN dbo.con pc ON pc.ide = p.proide "
        "WHERE p.ide IN {marcadores}"
    )
    LC8_EN_OTRO_COMPARATIVO = "SELECT DISTINCT dncproide FROM dbo.comlin WHERE dncproide IN {marcadores}"
    LC9_ENTES = "SELECT ide, tip, emp, fecbaj, cod, res FROM dbo.con WHERE ide IN {marcadores}"
    LC9P_PROVEEDORES = (
        f"SELECT v.ide, {_lista([*FICHA_COMUN.values(), *FICHA_DEL_PRV.values()], 'v')} "
        "FROM dbo.prv v WHERE v.ide IN {marcadores}"
    )
    LC9R_REFERENCIAS = (
        f"SELECT r.ide, {_lista(list(FICHA_COMUN.values()), 'r')} FROM dbo.ref r WHERE r.ide IN {{marcadores}}"
    )
    LC10_FORMAS_PAGO = "SELECT ide, cod, res, formul, efeide FROM dbo.auxpag WHERE cod IN {marcadores}"
    LC11_IVAS = (
        "SELECT c.ide, c.cod, i.iva FROM dbo.con c JOIN dbo.iva i ON i.ide = c.ide "
        "WHERE c.tip = ? AND c.emp = ? AND c.cod IN {marcadores}"
    )
    LC12_ESTADOS = "SELECT tip, est FROM dbo.conest WHERE tip IN (?, ?)"
    # Las de F-008 (L15D y L15C), importadas: una sola copia de la SQL.
    LC15A_NATURALEZA_DE_FICHA = L15D_NATURALEZA_DE_FICHA
    LC15B_CUENTAS = L15C_CUENTAS
    LC13_IDEMPOTENCIA = (
        "SELECT TOP (1) d.comide FROM dbo.dco d JOIN dbo.con c ON c.ide = d.ide "
        "WHERE c.emp = ? AND c.tip = ? AND d.synckey = ? ORDER BY d.ide"
    )
    LC13A_COMPARATIVO = (
        "SELECT c.ide, c.cod, c.res, m.obride, m.dncide FROM dbo.con c JOIN dbo.com m ON m.ide = c.ide "
        "WHERE c.ide = ?"
    )
    LC13B_LINEAS = "SELECT dncproide FROM dbo.comlin WHERE comide = ? ORDER BY pos, ide"
    LC13C_OFERTAS = (
        "SELECT c.ide, c.cod, c.est, d.entide FROM dbo.dco d JOIN dbo.con c ON c.ide = d.ide "
        "WHERE d.comide = ? ORDER BY c.ide"
    )
    #: EC1 = LC13: corre bajo el applock de la referencia, que ya serializa el alta;
    #: un UPDLOCK, HOLDLOCK sobre `dco` solo alargaria los bloqueos de otras altas.
    EC1_IDEMPOTENCIA = LC13_IDEMPOTENCIA

    LC14_MAX_COD = (
        "SELECT MAX(TRY_CONVERT(int, SUBSTRING(cod, LEN(?) + 1, 40))) FROM dbo.con "
        "WHERE emp = ? AND tip = ? AND LEFT(cod, LEN(?)) = ? AND LEN(cod) >= LEN(?) + ? "
        "AND SUBSTRING(cod, LEN(?) + 1, 40) NOT LIKE ?"
    )
    LC15_MAX_COD = LC14_MAX_COD
    EC2_MAX_COD = LC14_MAX_COD.replace("FROM dbo.con ", "FROM dbo.con WITH (UPDLOCK, HOLDLOCK) ")
    EC3_MAX_COD = EC2_MAX_COD
    EC_IDE: Mapping[str, str] = MappingProxyType({
        tabla: f"SELECT ISNULL(MAX(ide), 0) + 1 FROM dbo.{tabla} WITH (UPDLOCK, HOLDLOCK)"
        for tabla in TABLAS_CON_IDE
    })
    EC10_CON = "SELECT ide, tip, cod, est FROM dbo.con WHERE ide BETWEEN ? AND ? ORDER BY ide"
    EC10_COM = "SELECT COUNT(*) FROM dbo.com WHERE ide = ?"
    EC11_POR_COMIDE: Mapping[str, str] = MappingProxyType({
        tabla: f"SELECT COUNT(*) FROM dbo.{tabla} WHERE comide = ?" for tabla in ("comlin", "comprv")
    })
    EC11_DCO = (
        "SELECT ide, synckey, impbru, totbas, totiva, totdoc FROM dbo.dco WHERE comide = ? ORDER BY ide"
    )
    EC11_DCOPRO = (
        "SELECT COUNT(*) FROM dbo.dcopro WHERE comide = ? AND comlinide > ? AND docide IN {marcadores}"
    )
    EC12_RANGO: Mapping[str, str] = MappingProxyType({
        tabla: f"SELECT COUNT(*) FROM dbo.{tabla} WHERE ide BETWEEN ? AND ?" for tabla in ("rac", "log")
    })

    def __init__(self, *, database: str) -> None:
        self.database = database.strip()
        for sql in self.todas_las_sentencias():
            self._validar(sql)

    def _validar(self, sql: str) -> str:
        DatabaseReferenceGuard.validate(sql, allowed=[self.database], contexto="escritura")
        return sql

    def _con_lista(self, plantilla: str, valores: Sequence[Any]) -> str:
        if not valores:
            raise ValueError("Lista vacia: no hay nada que buscar con IN.")
        return self._validar(plantilla.format(marcadores=_marcadores(len(valores))))

    @classmethod
    def todas_las_sentencias(cls) -> tuple[str, ...]:
        """Todas las constantes, las de `IN` con un solo marcador (T3, T15)."""
        uno = _marcadores(1)
        con_lista = (
            cls.LC6_EMPLEADOS, cls.LC7_NECESIDADES, cls.LC8_EN_OTRO_COMPARATIVO, cls.LC9_ENTES,
            cls.LC9P_PROVEEDORES, cls.LC9R_REFERENCIAS, cls.LC10_FORMAS_PAGO, cls.LC11_IVAS,
            cls.LC15A_NATURALEZA_DE_FICHA, cls.LC15B_CUENTAS, cls.EC11_DCOPRO,
        )
        return (
            cls.LC1_USUARIO, cls.LC16_UTE, cls.LC2_OBRA, cls.LC3_SERIE, cls.LC4_ACTIVIDAD,
            cls.LC5_TIPO_CONTRATO, cls.LC12_ESTADOS, cls.LC13_IDEMPOTENCIA, cls.LC13A_COMPARATIVO,
            cls.LC13B_LINEAS, cls.LC13C_OFERTAS, cls.LC14_MAX_COD, cls.EC1_IDEMPOTENCIA, cls.EC2_MAX_COD,
            *cls.EC_IDE.values(), cls.EC10_CON, cls.EC10_COM, *cls.EC11_POR_COMIDE.values(),
            cls.EC11_DCO, *cls.EC12_RANGO.values(),
            *(plantilla.format(marcadores=uno) for plantilla in con_lista),
        )

    # --- Lecturas --------------------------------------------------------------------

    def usuario(self, usu: str) -> tuple[str, list[Any]]:
        return self.LC1_USUARIO, [usu]

    def ute(self) -> tuple[str, list[Any]]:
        return self.LC16_UTE, [TIP_COMPARATIVO, "", ""]

    def obra(self, emp: int, cod: str) -> tuple[str, list[Any]]:
        return self.LC2_OBRA, [TIP_OBRA, emp, cod, 0]

    def serie(self, ide: int) -> tuple[str, list[Any]]:
        return self.LC3_SERIE, [ide]

    def actividad(self, cod: str) -> tuple[str, list[Any]]:
        return self.LC4_ACTIVIDAD, [cod]

    def tipo_contrato(self, cod: str) -> tuple[str, list[Any]]:
        return self.LC5_TIPO_CONTRATO, [cod]

    def empleados(self, emp: int, cods: Sequence[str]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC6_EMPLEADOS, cods), [TIP_EMPLEADO, emp, 0, *cods]

    def necesidades(self, ides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC7_NECESIDADES, ides), [0, *ides]

    def en_otro_comparativo(self, ides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC8_EN_OTRO_COMPARATIVO, ides), list(ides)

    def naturalezas_de_ficha(self, proides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC15A_NATURALEZA_DE_FICHA, proides), list(proides)

    def cuentas(self, emp: int, cods: Sequence[str]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC15B_CUENTAS, cods), [emp, *cods]

    def entes(self, ides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC9_ENTES, ides), list(ides)

    def proveedores(self, ides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC9P_PROVEEDORES, ides), list(ides)

    def referencias(self, ides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC9R_REFERENCIAS, ides), list(ides)

    def formas_pago(self, cods: Sequence[str]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC10_FORMAS_PAGO, cods), list(cods)

    def ivas(self, emp: int, cods: Sequence[str]) -> tuple[str, list[Any]]:
        return self._con_lista(self.LC11_IVAS, cods), [TIP_IVA, emp, *cods]

    def estados(self) -> tuple[str, list[Any]]:
        return self.LC12_ESTADOS, [TIP_COMPARATIVO, TIP_OFERTA]

    def idempotencia(self, emp: int, synckey: str) -> tuple[str, list[Any]]:
        """LC13 fuera y EC1 dentro de la transaccion: la misma sentencia (EC1 = LC13)."""
        return self.LC13_IDEMPOTENCIA, [emp, TIP_OFERTA, synckey]

    def comparativo_existente(self, ide: int) -> tuple[str, list[Any]]:
        return self.LC13A_COMPARATIVO, [ide]

    def lineas_existentes(self, comide: int) -> tuple[str, list[Any]]:
        return self.LC13B_LINEAS, [comide]

    def ofertas_existentes(self, comide: int) -> tuple[str, list[Any]]:
        return self.LC13C_OFERTAS, [comide]

    def max_cod(self, *, emp: int, tip: int, prefijo: str, bloquear: bool) -> tuple[str, list[Any]]:
        """LC14/LC15 (previa) y EC2/EC3 (dentro): el mayor sufijo numerico de
        `prefijo` + al menos `CIFRAS_SERIE` cifras en la empresa y el `tip`."""
        sql = self.EC2_MAX_COD if bloquear else self.LC14_MAX_COD
        return sql, [prefijo, emp, tip, prefijo, prefijo, prefijo, CIFRAS_SERIE, prefijo, SUFIJO_NO_NUMERICO]

    # --- Dentro de la transaccion ----------------------------------------------------

    def max_ide(self, tabla: str) -> tuple[str, list[Any]]:
        return self.EC_IDE[tabla], []

    def relectura_con(self, desde: int, hasta: int) -> tuple[str, list[Any]]:
        return self.EC10_CON, [desde, hasta]

    def relectura_com(self, ide: int) -> tuple[str, list[Any]]:
        return self.EC10_COM, [ide]

    def contar_por_comide(self, tabla: str, comide: int) -> tuple[str, list[Any]]:
        if tabla not in self.EC11_POR_COMIDE:
            raise ValueError(f"{tabla} no se cuenta por comide.")
        return self.EC11_POR_COMIDE[tabla], [comide]

    def relectura_dco(self, comide: int) -> tuple[str, list[Any]]:
        return self.EC11_DCO, [comide]

    def contar_dcopro(self, comide: int, docides: Sequence[int]) -> tuple[str, list[Any]]:
        return self._con_lista(self.EC11_DCOPRO, docides), [comide, 0, *docides]

    def contar_rango(self, tabla: str, desde: int, hasta: int) -> tuple[str, list[Any]]:
        if tabla not in self.EC12_RANGO:
            raise ValueError(f"{tabla} no se cuenta por rango de ide.")
        return self.EC12_RANGO[tabla], [desde, hasta]


#: Design §7: applocks en orden fijo, compatible con F-008/F-009 (`con` antes que
#: las lineas y `log` el ultimo).
APPLOCKS_COMPARATIVO: tuple[str, ...] = (
    "SIGRID_REFEXT_46", "SIGRID_SERIE_46", "SIGRID_SERIE_12", "SIGRID_IDE_con", "SIGRID_IDE_comlin",
    "SIGRID_IDE_comprv", "SIGRID_IDE_dcopro", "SIGRID_IDE_rac", "SIGRID_IDE_log",
)


def valor_vacio(tabla: str, columna: str) -> Any:
    """El vacio del tipo de `columna` segun T0: `NULL` en `text`/`image`, `''` en
    `varchar` y 0 en los numeros. Para un dato de ficha que llega `NULL`."""
    return _vacia(tabla)[columna]
