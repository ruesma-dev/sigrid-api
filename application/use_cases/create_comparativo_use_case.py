# application/use_cases/create_comparativo_use_case.py
"""
Caso de uso de `POST /api/sigrid/comparativo` (F-020): alta de un comparativo
(`con` 46 + `com` + `comlin`) con todas sus ofertas (`con` 12 + `dco` +
`dcopro` + `comprv`, y la `rac` y el `log ope 5` de las que llegan en REB).

Principio: la API registra lo que manda la app y valida formato, existencia,
cuadre y duplicados. No calcula, no elige y no pone valores por defecto: solo
reserva `ide` y `cod`, abre la transaccion, escribe el `log`, comprueba la
idempotencia y copia los datos maestros de las fichas (D13).

Orden de validacion (design §6): llaves, prefijo y topes -> `usu` -> UTE ->
obra, serie, estado y fecha del comparativo, actividad, tipo de contrato y
empleado -> idempotencia -> precios por necesidad -> lineas (fallos juntos) ->
ofertas (fallos juntos, con su cuadre) -> filas puras -> previa o transaccion.
La previa solo lee: ni transaccion ni applocks; `cod` provisional.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from application.use_cases.albaran_compra_statements import (
    SellosAlbaran,
    naturalezas_elegidas,
    sellos_del_alta,
)
from application.use_cases.comparativo_statements import (
    APPLOCKS_COMPARATIVO,
    COLUMNAS_DE_ALTA,
    CONPRO_OFERTA_RECIBIDA,
    EST_OFERTA_PENDIENTE,
    ESTADO_OFERTA_RECIBIDA,
    FICHA_COMUN,
    FICHA_DEL_PRV,
    LOG_OPE_PROCESO,
    LOG_TEX_OFERTA_RECIBIDA,
    NECESIDAD,
    TABLAS_DEL_ALTA,
    TIP_COMPARATIVO,
    TIP_OFERTA,
    TIP_PROVEEDOR,
    TIPS_DE_ENTE,
    ComparativoStatements,
    LineaResuelta,
    OfertaResuelta,
    cod_comparativo,
    cods_de_ofertas,
    construir_com,
    construir_comlin,
    construir_comprv,
    construir_con,
    construir_dco,
    construir_dcopro,
    construir_log,
    construir_rac,
    emparejar_precios,
    empresa_en_ute,
    en_bloques,
    estado_admitido,
    estado_valido,
    fecha_en_margen,
    prefijo_comparativo,
    prefijo_oferta,
    validar_lineas,
    validar_ofertas,
    valor_vacio,
)
from application.use_cases.concepto_grafico_statements import hora_local_de_madrid
from domain.models.comparativo_models import (
    ComparativoError,
    ComparativoRequest,
    ComparativoResultado,
)
from domain.models.sql_models import SqlReadRequest

logger = logging.getLogger(__name__)

ENDPOINT = "sigrid/comparativo"
Lector = Callable[[tuple[str, list[Any]]], list[tuple[Any, ...]]]
_AVISO_PROVISIONAL = (
    "Previa: los cod e ide son los siguientes libres AHORA; al confirmar se reservan "
    "bajo applock y pueden cambiar."
)


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


def _entero(valor: Any) -> int:
    return int(valor or 0)


def _clave(texto: Any) -> str:
    return str(texto or "").strip().casefold()


def _unicos(valores: Sequence[Any]) -> list[Any]:
    vistos: dict[Any, None] = {}
    for valor in valores:
        vistos.setdefault(valor, None)
    return list(vistos)


@dataclass(frozen=True)
class _Obra:
    ide: int
    cenide: int
    almide: int


@dataclass
class _Contexto:
    request: ComparativoRequest
    sellos: SellosAlbaran
    obra: _Obra
    serie_cod: str
    natide: int
    cocide: int
    empide: int
    lineas: list[LineaResuelta]
    dnc_ide: int
    dnc_cod: str
    ofertas: list[OfertaResuelta]
    fichas: dict[int, dict[str, Any]]
    avisos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def prefijo(self) -> str:
        return prefijo_comparativo(self.serie_cod, self.dnc_cod, self.request.fecha)

    @property
    def prefijos_oc(self) -> list[str]:
        return [prefijo_oferta(o.oferta.fecha) for o in self.ofertas]


@dataclass
class Numeradas:
    """Las filas del alta con sus `ide`, `cod` y enlaces puestos (R30)."""

    filas: dict[str, list[dict[str, Any]]]
    cod: str
    con_ide: int
    cods_oc: list[str]
    ides_oc: list[int]
    ides_comlin: list[int]
    ides: dict[str, tuple[int, int]]


class CreateComparativoUseCase:
    def __init__(
        self,
        repository: Any,
        settings: Any,
        ahora_utc: Callable[[], datetime] = _ahora_utc,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self._repo = repository
        self._settings = settings
        self._ahora_utc = ahora_utc
        self._reloj = reloj

    # ------------------------------------------------------------------ #
    # Orquestacion y traza (R36)
    # ------------------------------------------------------------------ #
    def run(self, request: ComparativoRequest) -> dict[str, Any]:
        """Una traza por peticion: obra, prefijo, `usu`, serie, estados, `commit`,
        estado, `cod`, numero de lineas y ofertas, codigos y duraciones. NUNCA
        textos, nombres, CIF ni importes."""
        arranque = self._reloj()
        traza: dict[str, Any] = {
            "endpoint": ENDPOINT,
            "database": request.database,
            "obra": request.cod_obra,
            "prefijo": self._prefijo_de(request.referencia_externa),
            "usu": request.usu,
            "serie": request.serie,
            "estado_comparativo": request.estado,
            "estados_ofertas": [oferta.estado for oferta in request.ofertas],
            "commit": request.commit,
            "n_lineas": len(request.lineas),
            "n_ofertas": len(request.ofertas),
            "duracion_transaccion_ms": None,
            "duracion_trabajo_ms": None,
            "sentencias": None,
            "sentencias_insert": None,
        }
        try:
            resultado = self._ejecutar(request, traza)
        except ComparativoError as exc:
            fallos = [*exc.details.get("lineas", []), *exc.details.get("ofertas", [])]
            traza.update(resultado="error", codigo=exc.codigo,
                         codigos=_unicos([fallo["codigo"] for fallo in fallos]))
            self._trazar(traza, arranque)
            raise
        except Exception as exc:
            # El tipo y no el mensaje: puede citar valores de la peticion.
            traza.update(resultado="excepcion", codigo=type(exc).__name__, codigos=[])
            self._trazar(traza, arranque)
            raise
        traza.update(resultado="ok", estado=resultado.estado, cod=resultado.cod,
                     codigos=_unicos([aviso["codigo"] for aviso in resultado.avisos]))
        self._trazar(traza, arranque)
        return resultado.model_dump()

    def _trazar(self, traza: dict[str, Any], arranque: float) -> None:
        traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)
        logger.info(json.dumps(traza, ensure_ascii=False, default=str))

    def _prefijo_de(self, referencia: str) -> str | None:
        for prefijo in self._settings.sigrid_comparativo_prefijos_referencia:
            if prefijo and referencia.startswith(prefijo):
                return prefijo
        return None

    def _ejecutar(self, request: ComparativoRequest, traza: dict[str, Any]) -> ComparativoResultado:
        # 1. Llaves, prefijo y topes, sin leer la base (R4-R6, R8).
        self._comprobar_guardas(request)
        cs = ComparativoStatements(database=request.database)
        leer = self._lector(request)
        ahora = self._ahora_utc()
        hoy = hora_local_de_madrid(ahora).date()
        sellos = sellos_del_alta(ahora, None)
        emp = request.empresa

        # 2. `usu` (R7) y UTE (R9c), antes de leer la obra.
        if not leer(cs.usuario(request.usu)):
            raise ComparativoError(f"El usuario '{request.usu}' no existe en dbo.usu.",
                                   codigo="usuario_no_valido")
        if empresa_en_ute(emp, [fila[1] for fila in leer(cs.ute())]):
            raise ComparativoError(
                f"La empresa {emp} tiene circuito de UTE en sus comparativos: fuera de alcance.",
                codigo="empresa_en_ute",
            )
        # 3. Cabecera (R9-R12c).
        obra = self._obra(request, leer, cs)
        serie_cod, estini = self._serie(request, leer, cs)
        conest = [(_entero(f[0]), _entero(f[1])) for f in leer(cs.estados())]
        self._estado_y_fecha(request, conest, estini, hoy)
        natide = self._actividad(request, leer, cs)
        cocide = self._tipo_contrato(request, leer, cs)
        empleados = self._empleados(request, leer, cs)
        empide = empleados.get(_clave(request.empleado))
        if empide is None:
            raise ComparativoError(
                f"El empleado '{request.empleado}' no es un empleado sin baja de la empresa.",
                codigo="empleado_no_encontrado",
            )
        # 4. Idempotencia (R31), antes de nada que la repeticion cambiaria.
        idempotente = self._idempotencia(request, obra, leer, cs, bloquear=False)
        if idempotente is not None:
            return idempotente
        # 5. Precios por necesidad (R2; el modelo ya lo exige: segunda barrera).
        for indice, oferta in enumerate(request.ofertas):
            if emparejar_precios(request.lineas, oferta.precios) is None:
                raise ComparativoError(
                    "Los precios de una oferta no casan uno a uno con las necesidades.",
                    codigo="ofertas_no_validas",
                    details={"ofertas": [{"indice": indice, "codigo": "precios_no_emparejados",
                                          "mensaje": "Falta, sobra o se repite una necesidad."}]},
                )
        # 6. Lineas (R14-R17) y 7. ofertas (R19-R24), fallos juntos.
        lineas, avisos, dnc_cod = self._lineas(request, obra, leer, cs)
        fichas, ofertas = self._ofertas(request, leer, cs, conest, empleados, empide, hoy, lineas)
        ctx = _Contexto(
            request=request, sellos=sellos, obra=obra, serie_cod=serie_cod, natide=natide,
            cocide=cocide, empide=empide, lineas=lineas, dnc_ide=lineas[0].dncide, dnc_cod=dnc_cod,
            ofertas=ofertas, fichas=fichas, avisos=avisos,
        )
        traza["prefijo_cod"] = ctx.prefijo
        if request.commit:
            return self._escribir(ctx, cs, traza)
        return self._previa(ctx, leer, cs)

    # ------------------------------------------------------------------ #
    # Guardas sin leer la base (R4-R6, R8)
    # ------------------------------------------------------------------ #
    def _comprobar_guardas(self, request: ComparativoRequest) -> None:
        settings = self._settings
        n_lineas, n_ofertas = len(request.lineas), len(request.ofertas)
        topes = (
            (n_lineas, settings.sigrid_comparativo_max_lineas, "demasiadas_lineas", "lineas"),
            (n_ofertas, settings.sigrid_comparativo_max_ofertas, "demasiadas_ofertas", "ofertas"),
            (n_lineas * n_ofertas, settings.sigrid_comparativo_max_lineas_oferta,
             "demasiadas_lineas_de_oferta", "lineas de oferta"),
        )
        for cuantas, tope, codigo, que in topes:
            if cuantas > tope:
                raise ComparativoError(f"El comparativo trae {cuantas} {que} y el tope es {tope}.",
                                       codigo=codigo)
        if self._prefijo_de(request.referencia_externa) is None:
            raise ComparativoError(
                "La referencia externa no empieza por ningun prefijo admitido "
                "(SIGRID_COMPARATIVO_PREFIJOS_REFERENCIA).",
                codigo="referencia_no_permitida",
            )
        if not request.commit:
            return
        if not (
            settings.sigrid_comparativo_write_enabled
            and settings.sigrid_domain_write_enabled
            and settings.sql_server_write_username
            and settings.sql_server_write_password
        ):
            raise ComparativoError(
                "Escritura de comparativos desactivada: hacen falta SIGRID_COMPARATIVO_WRITE_ENABLED, "
                "SIGRID_DOMAIN_WRITE_ENABLED y credenciales de escritura.",
                codigo="escritura_comparativos_deshabilitada",
            )
        if request.database not in settings.allowed_write_databases:
            raise ComparativoError(
                f"La base '{request.database}' no esta permitida para escritura.",
                codigo="base_de_datos_no_permitida",
            )

    # ------------------------------------------------------------------ #
    # Lecturas (credenciales de lectura)
    # ------------------------------------------------------------------ #
    def _lector(self, request: ComparativoRequest) -> Lector:
        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            sql, params = sentencia
            _columnas, filas, truncado = self._repo.execute_read_query(
                SqlReadRequest.model_construct(
                    database=request.database, sql=sql, parameters=params,
                    max_rows=self._settings.max_allowed_rows,
                )
            )
            if truncado:
                raise ValueError("Una lectura llego truncada: no se da de alta el comparativo.")
            return [tuple(fila) for fila in filas]

        return leer

    def _obra(self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements) -> _Obra:
        filas = leer(cs.obra(request.empresa, request.cod_obra))
        if len(filas) != 1:
            raise ComparativoError(
                f"La obra '{request.cod_obra}' no es una obra sin baja de la empresa ({len(filas)}).",
                codigo="obra_no_encontrada",
            )
        return _Obra(ide=_entero(filas[0][0]), cenide=_entero(filas[0][1]), almide=_entero(filas[0][2]))

    def _serie(self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements) -> tuple[str, int]:
        filas = leer(cs.serie(request.serie))
        fila = filas[0] if filas else None
        valida = (
            fila is not None and _entero(fila[1]) == TIP_COMPARATIVO
            and _entero(fila[2]) in (0, request.empresa)
        )
        cod = str(fila[3] or "").strip() if fila is not None else ""
        if valida:
            try:
                prefijo_comparativo(cod, "DNC", request.fecha)
            except ValueError:
                valida = False
        if not valida or fila is None:
            raise ComparativoError(
                f"La serie {request.serie} no es una serie de comparativos de la empresa.",
                codigo="serie_no_valida",
            )
        return cod, _entero(fila[4])

    def _estado_y_fecha(
        self, request: ComparativoRequest, conest: Sequence[tuple[int, int]], estini: int, hoy: date
    ) -> None:
        if not estado_valido(TIP_COMPARATIVO, request.estado, conest):
            raise ComparativoError(f"El estado {request.estado} no es de un comparativo (conest 46).",
                                   codigo="estado_no_valido")
        if not estado_admitido(TIP_COMPARATIVO, request.estado, {"estini": estini}):
            raise ComparativoError(
                f"Un comparativo de esta serie nace en su estado inicial, no en {request.estado}.",
                codigo="estado_no_admitido",
            )
        if not fecha_en_margen(request.fecha, hoy):
            raise ComparativoError(f"La fecha {request.fecha} esta a mas de 31 dias de hoy.",
                                   codigo="fecha_fuera_de_margen")

    def _actividad(self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements) -> int:
        aptas = [f for f in leer(cs.actividad(request.actividad)) if not _entero(f[2])]
        if len(aptas) != 1:
            raise ComparativoError(f"La actividad '{request.actividad}' no es una naturaleza sin baja.",
                                   codigo="actividad_no_valida")
        return _entero(aptas[0][0])

    def _tipo_contrato(self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements) -> int:
        if request.tipo_contrato is None:
            return 0
        filas = leer(cs.tipo_contrato(request.tipo_contrato))
        if len(filas) != 1:
            raise ComparativoError(f"El tipo de contrato '{request.tipo_contrato}' no existe.",
                                   codigo="tipo_contrato_no_valido")
        return _entero(filas[0][0])

    def _empleados(self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements) -> dict[str, int]:
        cods = _unicos([request.empleado, *(o.empleado for o in request.ofertas if o.empleado is not None)])
        por_cod: dict[str, list[int]] = {}
        for fila in leer(cs.empleados(request.empresa, cods)):
            por_cod.setdefault(_clave(fila[1]), []).append(_entero(fila[0]))
        return {cod: ides[0] for cod, ides in por_cod.items() if len(ides) == 1}

    def _lineas(
        self, request: ComparativoRequest, obra: _Obra, leer: Lector, cs: ComparativoStatements
    ) -> tuple[list[LineaResuelta], list[dict[str, Any]], str]:
        ides = [linea.necesidad for linea in request.lineas]
        necesidades = {_entero(f[0]): dict(zip(NECESIDAD, f)) for f in leer(cs.necesidades(ides))}
        en_otro = {_entero(f[0]) for f in leer(cs.en_otro_comparativo(ides))}
        proides = _unicos([_entero(n["proide"]) for n in necesidades.values() if _entero(n["proide"])])
        de_ficha = {_entero(f[0]): f for f in leer(cs.naturalezas_de_ficha(proides))} if proides else {}
        validas, _origenes = naturalezas_elegidas(
            {str(p): p for p in proides}, {}, {}, de_ficha, emp=request.empresa
        )
        naturalezas = {p: validas.get(str(p)) for p in proides}
        cuacomcods = _unicos([str(f[5]).strip() for f in validas.values()])
        cuentas: dict[str, list[int]] = {}
        if cuacomcods:
            for fila in leer(cs.cuentas(request.empresa, cuacomcods)):
                cuentas.setdefault(_clave(fila[1]), []).append(_entero(fila[0]))
        resueltas, avisos = validar_lineas(
            request.lineas, necesidades, obra.ide, naturalezas=naturalezas, cuentas=cuentas,
            naturaleza_de_ficha={p: str(f[2] or "") for p, f in de_ficha.items()},
            en_otro_comparativo=en_otro,
        )
        dnc_cod = str(necesidades[resueltas[0].necesidad]["dnc_cod"] or "").strip()
        return resueltas, avisos, dnc_cod

    def _ofertas(
        self, request: ComparativoRequest, leer: Lector, cs: ComparativoStatements,
        conest: Sequence[tuple[int, int]], empleados: Mapping[str, int], empide: int, hoy: date,
        lineas: Sequence[LineaResuelta],
    ) -> tuple[dict[int, dict[str, Any]], list[OfertaResuelta]]:
        emp = request.empresa
        ides = _unicos([o.ente for o in request.ofertas])
        cons = {
            _entero(f[0]): {"ide": _entero(f[0]), "tip": _entero(f[1]), "emp": _entero(f[2]),
                            "fecbaj": _entero(f[3]), "cod": str(f[4] or "").strip(), "res": f[5]}
            for f in leer(cs.entes(ides))
        }
        # R20: el ente es de la empresa (M116: las 8.108 ofertas de 2026, ninguno con `emp` 0).
        cons = {i: c for i, c in cons.items() if c["emp"] == emp and c["tip"] in TIPS_DE_ENTE}
        fichas = self._fichas(cons, leer, cs)
        entes = {i: c for i, c in cons.items() if i in fichas}
        formas = {
            _clave(f[1]): {"ide": _entero(f[0]), "res": f[2], "formul": f[3], "efeide": _entero(f[4])}
            for f in leer(cs.formas_pago(_unicos([o.forma_pago for o in request.ofertas])))
        }
        cods_iva = _unicos([p.iva for o in request.ofertas for p in o.precios if p.iva is not None])
        ivas = {
            _clave(f[1]): (_entero(f[0]), Decimal(str(f[2] or 0)))
            for f in (leer(cs.ivas(emp, cods_iva)) if cods_iva else [])
        }
        cantidades = {linea.necesidad: Decimal(repr(linea.cantidad)) for linea in lineas}
        ofertas = validar_ofertas(
            request.ofertas, entes=entes, formas_pago=formas, ivas=ivas, conest=conest,
            empleados=empleados, empide_comparativo=empide, hoy=hoy, cantidades=cantidades,
        )
        return fichas, ofertas

    @staticmethod
    def _fichas(
        cons: Mapping[int, Mapping[str, Any]], leer: Lector, cs: ComparativoStatements
    ) -> dict[int, dict[str, Any]]:
        """R25 (D13): lo que la `dco` copia de la ficha del `prv` o del `ref`."""
        prv = [i for i, c in cons.items() if c["tip"] == TIP_PROVEEDOR]
        ref = [i for i, c in cons.items() if c["tip"] != TIP_PROVEEDOR]
        fichas: dict[int, dict[str, Any]] = {}
        columnas_prv = [*FICHA_COMUN, *FICHA_DEL_PRV]
        for filas, columnas in ((leer(cs.proveedores(prv)) if prv else [], columnas_prv),
                                (leer(cs.referencias(ref)) if ref else [], list(FICHA_COMUN))):
            for fila in filas:
                ide = _entero(fila[0])
                ficha = {col: valor_vacio("dco", col) if v is None else v for col, v in zip(columnas, fila[1:])}
                ficha["entcod"] = cons[ide]["cod"]
                # M117: la `raz` de la ficha si no esta vacia; si lo esta, el `con.res` del ente.
                if not str(ficha["entres"] or "").strip():
                    ficha["entres"] = cons[ide]["res"] or ""
                ficha["diremp1"] = ficha["entres"]
                fichas[ide] = ficha
        return fichas

    # ------------------------------------------------------------------ #
    # Idempotencia (R31)
    # ------------------------------------------------------------------ #
    def _idempotencia(
        self, request: ComparativoRequest, obra: _Obra, leer: Lector, cs: ComparativoStatements,
        *, bloquear: bool,
    ) -> ComparativoResultado | None:
        filas = leer(cs.idempotencia(request.empresa, request.referencia_externa, bloquear=bloquear))
        if not filas:
            return None
        comide = _entero(filas[0][0])
        cabecera = leer(cs.comparativo_existente(comide))
        lineas = [_entero(f[0]) for f in leer(cs.lineas_existentes(comide))]
        ofertas = leer(cs.ofertas_existentes(comide))
        diferencias: list[str] = []
        if not cabecera:
            diferencias.append("comparativo")
        else:
            if _entero(cabecera[0][3]) != obra.ide:
                diferencias.append("obra")
            if str(cabecera[0][2] or "").strip() != request.resumen:
                diferencias.append("resumen")
        if len(lineas) != len(request.lineas):
            diferencias.append("lineas")
        if len(ofertas) != len(request.ofertas):
            diferencias.append("ofertas")
        if set(lineas) != {linea.necesidad for linea in request.lineas}:
            diferencias.append("necesidades")
        if sorted(_entero(f[3]) for f in ofertas) != sorted(o.ente for o in request.ofertas):
            diferencias.append("entes")
        if diferencias:
            raise ComparativoError(
                "La referencia externa ya se uso para otro comparativo distinto: no se ha escrito nada.",
                codigo="referencia_en_conflicto", details={"diferencias": diferencias},
            )
        return ComparativoResultado(
            database=request.database, estado="idempotente", committed=False, dry_run=not request.commit,
            cod=str(cabecera[0][1] or "").strip(), con_ide=_entero(cabecera[0][0]),
            referencia_externa=request.referencia_externa, dnc={"ide": _entero(cabecera[0][4])},
            lineas=[{"indice": i, "necesidad": n} for i, n in enumerate(lineas)],
            ofertas=[{"indice": i, "cod": str(f[1] or "").strip(), "con_ide": _entero(f[0]),
                      "entide": _entero(f[3]), "estado": _entero(f[2])} for i, f in enumerate(ofertas)],
            filas={}, avisos=[],
        )

    # ------------------------------------------------------------------ #
    # Previa (R3) y escritura (R30-R33)
    # ------------------------------------------------------------------ #
    def _previa(self, ctx: _Contexto, leer: Lector, cs: ComparativoStatements) -> ComparativoResultado:
        request = ctx.request

        def maximo(tip: int, prefijo: str) -> int | None:
            filas = leer(cs.max_cod(emp=request.empresa, tip=tip, prefijo=prefijo, bloquear=False))
            return filas[0][0] if filas else None

        def peek(tabla: str) -> int:
            return self._repo.peek_next_ide(database=request.database, table=tabla)

        numeradas = numerar(ctx, maximo, peek)
        avisos = [*ctx.avisos, {"codigo": "cod_provisional", "mensaje": _AVISO_PROVISIONAL}]
        return _resultado(ctx, numeradas, estado="previsto", avisos=avisos)

    def _trabajo(self, ctx: _Contexto, cs: ComparativoStatements, cursor: Any) -> ComparativoResultado:
        """Dentro de la transaccion: EC1, EC2-EC8, EC9 y EC10-EC12 (design §7)."""
        request = ctx.request

        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            _ejecutar_sql(cursor, sentencia)
            return [tuple(fila) for fila in cursor.fetchall()]

        # EC1: R31 otra vez, bajo el applock de la referencia.
        idempotente = self._idempotencia(request, ctx.obra, leer, cs, bloquear=True)
        if idempotente is not None:
            return idempotente

        # EC2-EC8: un MAX por serie y por tabla, con UPDLOCK, HOLDLOCK.
        def maximo(tip: int, prefijo: str) -> int | None:
            filas = leer(cs.max_cod(emp=request.empresa, tip=tip, prefijo=prefijo, bloquear=True))
            return filas[0][0] if filas else None

        numeradas = numerar(ctx, maximo, lambda tabla: _contar(cursor, cs.max_ide(tabla)))
        # EC9: INSERT por bloques en el orden de R30.
        for sentencia in sentencias_del_alta(numeradas):
            _ejecutar_sql(cursor, sentencia)
        # EC10-EC12: relectura antes del COMMIT (R33).
        _releer(cursor, leer, cs, numeradas)
        return _resultado(ctx, numeradas, estado="creado", avisos=list(ctx.avisos))

    def _escribir(self, ctx: _Contexto, cs: ComparativoStatements, traza: dict[str, Any]) -> ComparativoResultado:
        request, settings = ctx.request, self._settings
        timeout = settings.default_write_timeout_seconds

        def work(cursor_real: Any) -> ComparativoResultado:
            # Reentrante: el repositorio repite `work` entero ante una clave
            # duplicada (R30). Cada intento relee, reserva y numera desde cero; el
            # instante de la peticion ya viene fijado en `ctx.sellos`. El repositorio
            # llama a `work` con los applocks ya tomados y hace el COMMIT al volver.
            cursor_real.connection.timeout = timeout
            cursor = _Contado(cursor_real)
            arranque_trabajo = self._reloj()
            try:
                return self._trabajo(ctx, cs, cursor)
            finally:
                # R8c (CR1.6): lo que crece con el tamaño, sin conexion ni applocks.
                traza["duracion_trabajo_ms"] = round((self._reloj() - arranque_trabajo) * 1000, 1)
                traza["sentencias"] = cursor.sentencias
                traza["sentencias_insert"] = cursor.inserts

        inicio = self._reloj()
        try:
            return self._repo.run_in_write_transaction(
                database=request.database,
                timeout_seconds=timeout,
                applock_resources=list(APPLOCKS_COMPARATIVO),
                applock_timeout_ms=settings.applock_timeout_ms,
                max_retries=settings.domain_write_max_retries,
                work=work,
            )
        except Exception as exc:
            if _es_colision_de_clave(exc):
                raise ComparativoError(
                    "Colision de clave repetida tras los reintentos (alta simultanea con el "
                    "escritorio): no se ha escrito nada. Reenvia la peticion.",
                    codigo="colision_de_clave",
                ) from exc
            raise
        finally:
            # R8c: del primer applock (lo toma el repositorio) al COMMIT o ROLLBACK.
            traza["duracion_transaccion_ms"] = round((self._reloj() - inicio) * 1000, 1)


class _Contado:
    """El cursor de la transaccion, contando sentencias e `INSERT` (R8c)."""

    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor
        self.sentencias = 0
        self.inserts = 0

    def execute(self, sql: str, *params: Any) -> Any:
        self.sentencias += 1
        self.inserts += sql.startswith("INSERT ")
        return self._cursor.execute(sql, *params)

    def fetchall(self) -> Any:
        return self._cursor.fetchall()

    def fetchone(self) -> Any:
        return self._cursor.fetchone()


def _ejecutar_sql(cursor: Any, sentencia: tuple[str, list[Any]]) -> None:
    cursor.execute(sentencia[0], *sentencia[1])


def _contar(cursor: Any, sentencia: tuple[str, list[Any]]) -> int:
    """Las reservas (`ISNULL(MAX) + 1`) y las cuentas (`COUNT`) son agregados sin
    GROUP BY: siempre UNA fila y nunca NULL."""
    _ejecutar_sql(cursor, sentencia)
    return int(cursor.fetchone()[0])


def _releer(cursor: Any, leer: Lector, cs: ComparativoStatements, n: Numeradas) -> None:
    """R33: cuenta por tabla y columnas clave, sin fiarse de `rowcount`."""
    filas = n.filas
    desde, hasta = n.ides["con"]
    esperadas_con = [(f["ide"], f["tip"], f["cod"], f["est"]) for f in filas["con"]]
    leidas_con = [(_entero(f[0]), _entero(f[1]), str(f[2] or "").strip(), _entero(f[3]))
                  for f in leer(cs.relectura_con(desde, hasta))]
    esperadas_dco = [(f["ide"], f["synckey"], f["impbru"], f["totbas"], f["totiva"], f["totdoc"])
                     for f in filas["dco"]]
    leidas_dco = [(_entero(f[0]), str(f[1] or ""), *(float(v or 0) for v in f[2:6]))
                  for f in leer(cs.relectura_dco(n.con_ide))]
    cuentas = [
        (_contar(cursor, cs.relectura_com(n.con_ide)), 1),
        (_contar(cursor, cs.contar_por_comide("comlin", n.con_ide)), len(filas["comlin"])),
        (_contar(cursor, cs.contar_por_comide("comprv", n.con_ide)), len(filas["comprv"])),
        (_contar(cursor, cs.contar_dcopro(n.con_ide, n.ides_oc)), len(filas["dcopro"])),
        (_contar(cursor, cs.contar_rango("log", *n.ides["log"])), len(filas["log"])),
    ]
    if filas["rac"]:
        cuentas.append((_contar(cursor, cs.contar_rango("rac", *n.ides["rac"])), len(filas["rac"])))
    if leidas_con != esperadas_con or leidas_dco != esperadas_dco or any(a != b for a, b in cuentas):
        raise ComparativoError(
            "La relectura antes del COMMIT no cuadra con lo escrito: se revierte todo.",
            codigo="filas_afectadas_inesperadas",
        )


# ---------------------------------------------------------------------- #
# Numeracion y filas (puras sobre el contexto)
# ---------------------------------------------------------------------- #

def numerar(
    ctx: _Contexto,
    maximo: Callable[[int, str], int | None],
    siguiente_ide: Callable[[str], int],
) -> Numeradas:
    """Reserva `cod` (comparativo y `OC<aa>/` de cada oferta) e `ide` (uno por
    tabla, repartidos en memoria) y monta las filas con sus enlaces (R18-R30).
    Ningun valor es un calculo de negocio: los importes son los de la peticion."""
    request, sellos = ctx.request, ctx.sellos
    cod = cod_comparativo(ctx.serie_cod, ctx.dnc_cod, request.fecha, maximo(TIP_COMPARATIVO, ctx.prefijo))
    maximos = {prefijo: maximo(TIP_OFERTA, prefijo) for prefijo in _unicos(ctx.prefijos_oc)}
    cods_oc = cods_de_ofertas([o.oferta.fecha for o in ctx.ofertas], maximos)
    base = {tabla: siguiente_ide(tabla) for tabla in ("con", "comlin", "comprv", "dcopro", "rac", "log")}
    con_ide = base["con"]
    ides_oc = [con_ide + 1 + j for j in range(len(ctx.ofertas))]
    ides_comlin = [base["comlin"] + k for k in range(len(ctx.lineas))]
    filas: dict[str, list[dict[str, Any]]] = {tabla: [] for tabla in TABLAS_DEL_ALTA}
    emp, usu, fec, hor = request.empresa, request.usu, sellos.fec_alta, sellos.hor

    filas["con"].append({**construir_con(tip=TIP_COMPARATIVO, emp=emp, res=request.resumen, fec=request.fecha,
                                         est=request.estado, tiemod=sellos.tiemod), "ide": con_ide, "cod": cod})
    filas["com"].append({**construir_com(dncide=ctx.dnc_ide, obride=ctx.obra.ide, empide=ctx.empide,
                                         natide=ctx.natide, cocide=ctx.cocide), "ide": con_ide})
    for k, (linea, ide) in enumerate(zip(ctx.lineas, ides_comlin), start=1):
        filas["comlin"].append({**construir_comlin(k=k, dncproide=linea.necesidad, dncide=linea.dncide,
                                                   can=linea.cantidad, pre=linea.precio_referencia),
                                "ide": ide, "comide": con_ide})
    ide_dcopro, ide_rac = base["dcopro"], base["rac"]
    logs: list[dict[str, Any]] = [{**construir_log(emp=emp, tip=TIP_COMPARATIVO, usu=usu, fec=fec, hor=hor),
                                   "cod": cod}]
    procesos: list[dict[str, Any]] = []
    for j, (resuelta, ide_oc, cod_oc) in enumerate(zip(ctx.ofertas, ides_oc, cods_oc), start=1):
        oferta = resuelta.oferta
        filas["con"].append({**construir_con(tip=TIP_OFERTA, emp=emp, res=oferta.resumen, fec=oferta.fecha,
                                             est=oferta.estado, tiemod=sellos.tiemod),
                             "ide": ide_oc, "cod": cod_oc})
        filas["dco"].append({**construir_dco(
            entide=oferta.ente, entref=oferta.referencia_oferta or "", pago=resuelta.forma_pago,
            empide=resuelta.empide, ficha=ctx.fichas[oferta.ente], obride=ctx.obra.ide,
            cenide=ctx.obra.cenide, almide=ctx.obra.almide, cocide=ctx.cocide, hor=hor,
            synckey=request.referencia_externa, totales=oferta.totales.model_dump(),
        ), "ide": ide_oc, "comide": con_ide})
        precios = emparejar_precios(request.lineas, oferta.precios) or {}
        for k, (linea, comlin_ide) in enumerate(zip(ctx.lineas, ides_comlin), start=1):
            filas["dcopro"].append({**construir_dcopro(
                linea=linea, precio=precios[linea.necesidad], ivaide=resuelta.ivaides[linea.necesidad],
                almide=ctx.obra.almide, k=k,
            ), "ide": ide_dcopro, "docide": ide_oc, "comide": con_ide, "comlinide": comlin_ide})
            ide_dcopro += 1
        filas["comprv"].append({**construir_comprv(tip_ente=resuelta.ente["tip"], entide=oferta.ente, k=j),
                                "ide": base["comprv"] + j - 1, "comide": con_ide, "docide": ide_oc})
        logs.append({**construir_log(emp=emp, tip=TIP_OFERTA, usu=usu, fec=fec, hor=hor), "cod": cod_oc})
        if oferta.estado == ESTADO_OFERTA_RECIBIDA:
            # R12d (D19 (a)): lo que deja «Oferta recibida» en el escritorio.
            filas["rac"].append({**construir_rac(
                conproide=CONPRO_OFERTA_RECIBIDA, res=LOG_TEX_OFERTA_RECIBIDA, est1=EST_OFERTA_PENDIENTE,
                est2=ESTADO_OFERTA_RECIBIDA, usu=usu, fec=fec, hor=hor,
            ), "ide": ide_rac, "conide": ide_oc})
            ide_rac += 1
            procesos.append({**construir_log(emp=emp, tip=TIP_OFERTA, usu=usu, fec=fec, hor=hor,
                                             ope=LOG_OPE_PROCESO, tex=LOG_TEX_OFERTA_RECIBIDA), "cod": cod_oc})
    for n, fila in enumerate([*logs, *procesos]):
        filas["log"].append({**fila, "ide": base["log"] + n})
    for tabla, lista in filas.items():
        for fila in lista:
            assert tuple(fila) == COLUMNAS_DE_ALTA[tabla], tabla
    ides = {tabla: (base[tabla], base[tabla] + len(filas[tabla]) - 1) for tabla in base}
    ides["con"] = (con_ide, con_ide + len(ctx.ofertas))
    return Numeradas(filas=filas, cod=cod, con_ide=con_ide, cods_oc=cods_oc, ides_oc=ides_oc,
                     ides_comlin=ides_comlin, ides=ides)


def sentencias_del_alta(numeradas: Numeradas) -> list[tuple[str, list[Any]]]:
    """EC9 (R8b, R30): los `INSERT` por bloques en el orden de las tablas."""
    sentencias: list[tuple[str, list[Any]]] = []
    for tabla in TABLAS_DEL_ALTA:
        if numeradas.filas[tabla]:
            sentencias.extend(en_bloques(tabla, COLUMNAS_DE_ALTA[tabla], numeradas.filas[tabla]))
    return sentencias


def _resultado(
    ctx: _Contexto, numeradas: Numeradas, *, estado: str, avisos: list[dict[str, Any]]
) -> ComparativoResultado:
    request = ctx.request
    return ComparativoResultado(
        database=request.database, estado=estado, committed=estado == "creado",
        dry_run=not request.commit, cod=numeradas.cod, con_ide=numeradas.con_ide,
        referencia_externa=request.referencia_externa, dnc={"ide": ctx.dnc_ide, "cod": ctx.dnc_cod},
        lineas=[{"indice": l.indice, "necesidad": l.necesidad, "comlin_ide": ide}
                for l, ide in zip(ctx.lineas, numeradas.ides_comlin)],
        ofertas=[{"indice": o.indice, "cod": cod, "con_ide": ide, "entide": o.oferta.ente,
                  "estado": o.oferta.estado}
                 for o, cod, ide in zip(ctx.ofertas, numeradas.cods_oc, numeradas.ides_oc)],
        filas={tabla: len(lista) for tabla, lista in numeradas.filas.items()},
        avisos=avisos,
    )


def _es_colision_de_clave(exc: BaseException) -> bool:
    """`pyodbc.IntegrityError` sin importar `pyodbc` (como F-006, F-008 y F-009)."""
    return any(clase.__name__ == "IntegrityError" for clase in type(exc).__mro__)


__all__ = ["APPLOCKS_COMPARATIVO", "CreateComparativoUseCase", "Numeradas", "numerar"]
