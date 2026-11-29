# application/use_cases/create_albaran_compra_use_case.py
"""
Modo EXTENDIDO de `POST /api/sigrid/albaran` (F-009): alta idempotente de UN
albaran de compra (`con.tip 14`) con lineas vinculadas a un contrato y sin
vincular (producto de la lista blanca), con o sin partida y con devoluciones.

Flujo (design §Flujo):
1. Guardas sin leer la base (tope de lineas, prefijo, llaves de escritura).
2. Cabecera con lecturas: obra en las empresas admitidas -> contrato -> albaran
   anterior del proveedor (respaldo, opcional; F-015 R6) -> sin contrato ni
   respaldo, el `prv` por CIF (R7) -> `prv` del `entide` -> idempotencia ->
   `conest` y `usu` -> con contrato, su retencion (L16, F-015 R12, R14) ->
   `auxpag` si el pago sale del `prv`. La cabecera se construye por lista
   blanca (F-015 R1-R10), sin clonar ninguna fila.
3. Lineas, TODAS, acumulando los fallos (`lineas_no_validas`).
4. Construccion pura de las filas (`albaran_compra_statements`) y, en previa,
   numeracion provisional; en commit, UNA transaccion reentrante.

El SQL es el constante de `AlbaranCompraStatements`; aqui solo se orquesta.
Las lecturas usan credenciales de LECTURA (`execute_read_query` y los metodos
de lectura del repositorio); solo el commit abre una transaccion de escritura.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from application.use_cases.albaran_compra_statements import (
    APPLOCKS,
    EFECTOS_CON_BANCO,
    GRUPO_BANCO,
    GRUPO_PAGO,
    L16_COLUMNAS,
    ORIGEN_FORZADA,
    TIP_CONTRATO,
    AlbaranCompraStatements,
    Balance,
    FilasAlbaran,
    RetencionNoSoportada,
    SellosAlbaran,
    bruto_de_linea,
    calcular_retencion,
    clave_forzada,
    codigo_analitica,
    construir_con,
    construir_ctrprodes,
    construir_dca,
    construir_dcapro_sin_vincular,
    construir_dcapro_vinculada,
    construir_dcarec,
    construir_log,
    construir_mov,
    dto_coincide,
    dto_del_contrato,
    encadenar_balances,
    estados_contrato,
    importe_linea,
    naturalezas_elegidas,
    numerar,
    pago_del_proveedor,
    porcentaje_de_dto,
    precio_coincide,
    redondear_euros,
    resolver_cascada,
    resolver_retencion,
    sellos_del_alta,
    siguiente_cod,
    sumar_importes,
    texto_de_dto,
    usa_precio_del_contrato,
)
from domain.models.albaran_compra_models import (
    AlbaranCompraError,
    AlbaranCompraRequest,
    AlbaranCompraResponse,
    AvisoAlbaran,
    FalloLinea,
    LineaAlbaranIn,
    LineaResultado,
)
from domain.models.sql_models import SqlReadRequest

logger = logging.getLogger(__name__)

_AVISO_PROVISIONAL = (
    "DRY-RUN: no se ha escrito nada. El cod y los ide son provisionales (MAX+1 sin "
    "reservar); en el commit se reservan bajo bloqueo."
)


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


def _clave(texto: Any) -> str:
    """Codigos comparados como los compara el ERP (`Modern_Spanish_CI_AS`): sin
    mayusculas ni espacios de cola."""
    return str(texto).strip().casefold()


def _entero(valor: Any) -> int:
    return int(valor or 0)


def _r2(valor: Any) -> float:
    return round(float(valor or 0), 2)


def _aviso(codigo: str, mensaje: str) -> AvisoAlbaran:
    return AvisoAlbaran(codigo=codigo, mensaje=mensaje)


class _FalloDeLinea(Exception):
    def __init__(self, codigo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje


@dataclass(frozen=True)
class PerfilAlta:
    """
    Lo que distingue un alta `tip 14` de otra sobre el MISMO nucleo (F-007, D12,
    costura 1): la ruta de la traza, la serie y su ancho, la clase de la `dca`,
    el codigo y la clase del error de las guardas, los nombres de los campos de
    `Settings` de la llave, los prefijos, el tope de lineas, los productos sin
    contrato y sus naturalezas, si una sin vincular puede llevar un producto
    del contrato (costura 4) y como se llaman sus documentos en los mensajes.
    `PERFIL_ALBARAN` son los literales de antes.

    F-008 enmienda 1 (R49-R51): con `naturaleza_de_ficha`, `campo_naturalezas`
    es el forzado por `<emp>:<producto>` y lo no forzado sale de la ficha del
    producto; sin el (proformas, P23), el mapa por producto de siempre.
    """

    endpoint: str
    prefijo_serie: str
    cifras_serie: int
    cla: int
    codigo_llave: str
    campo_llave: str
    campo_prefijos: str
    campo_max_lineas: str
    campo_productos: str
    campo_naturalezas: str
    productos_del_contrato: bool
    error: type[AlbaranCompraError] = AlbaranCompraError
    documentos: str = "albaranes"
    naturaleza_de_ficha: bool = False


#: El modo extendido de `sigrid/albaran` tal como estaba antes de F-007.
PERFIL_ALBARAN = PerfilAlta(
    endpoint="sigrid/albaran",
    prefijo_serie="AC",
    cifras_serie=0,
    cla=0,
    codigo_llave="escritura_albaranes_deshabilitada",
    campo_llave="sigrid_albaran_write_enabled",
    campo_prefijos="sigrid_albaran_prefijos_referencia",
    campo_max_lineas="sigrid_albaran_max_lineas",
    campo_productos="sigrid_albaran_productos_sin_contrato",
    campo_naturalezas="sigrid_albaran_naturaleza_forzada",
    productos_del_contrato=False,
    naturaleza_de_ficha=True,
)


@dataclass(frozen=True)
class _Obra:
    ide: int
    emp: int
    cod: str


@dataclass(frozen=True)
class _Contrato:
    ide: int
    fila: dict[str, Any]
    lineas: dict[int, dict[str, Any]]


@dataclass
class _Cabecera:
    """Lo leido para la cabecera (F-015): obra, contrato, respaldo (la `dca` del
    albaran anterior, o `None`), el `prv` del `entide` (con el `cod` de L17 si la
    identidad sale de el) y, si el pago sale del `prv`, su `auxpag`."""

    obra: _Obra
    contrato: _Contrato | None
    entide: int
    template_ide: int
    respaldo: dict[str, Any] | None
    proveedor: dict[str, Any]
    pago_proveedor: dict[str, Any] | None = None
    # El `ctrrec` del contrato ya resuelto (F-015 R12, R14), o `None`.
    retencion: dict[str, Any] | None = None
    # Avisos de cabecera (R5): se deciden una vez, fuera de la transaccion.
    avisos: list[AvisoAlbaran] = field(default_factory=list)
    # Almacen y centro de las sin vincular (R15), resuelto una vez si hace falta.
    almacen_sin_vincular: tuple[int, int] | None = None

    @property
    def ctride(self) -> int:
        return self.contrato.ide if self.contrato else 0

    @property
    def fila_contrato(self) -> dict[str, Any] | None:
        return self.contrato.fila if self.contrato else None

    @property
    def almacen_cabecera(self) -> tuple[int, int]:
        """`dca.almide`/`cenide`: el de las sin vincular si lo hay (que es el del
        contrato cuando este lo tiene, R15) y, si no, el del contrato, como el
        clasico. Sin sin vincular siempre hay contrato (las vinculadas lo exigen)."""
        if self.almacen_sin_vincular is not None:
            return self.almacen_sin_vincular
        assert self.contrato is not None
        fila = self.contrato.fila
        return _entero(fila.get("almide")), _entero(fila.get("cenide"))


@dataclass
class _Linea:
    """Una linea ya validada, con todo lo que necesitan sus filas.

    Los `None` son «todavia sin resolver» o «no aplica», nunca un valor: nadie
    los lee asi (T16, canario en `progress/impl_F-009_loteE_mutacion.md`).
    `paride` lo pone `_resolver_lineas` tras validar la partida; `tipmov` e
    `ivaide`, `_Catalogo.completar`; `natide`, `cueide` y `caaide` solo
    existen en las sin vincular.
    """

    indice: int
    linea: LineaAlbaranIn
    proide: int
    producto: str | None
    ctrpro: dict[str, Any] | None
    almide: int
    cenide: int
    paride: int | None = None
    natide: int | None = None
    cueide: int | None = None
    caaide: int | None = None
    tipmov: int | None = None
    plantilla: dict[str, Any] | None = None
    ivaide: int | None = None
    iva: float = 0.0
    avisos: list[AvisoAlbaran] = field(default_factory=list)
    # F-007 (costura 4, R17): sin vincular con un producto del contrato; su
    # naturaleza, cuenta y analitica salen de la plantilla y su IVA, del `ctrpro`.
    del_contrato: bool = False
    # F-025 R2: `ivaide` e `iva` (la tasa) ya son los del `iva` pedido (L18).
    iva_pedido: bool = False

    @property
    def vinculada(self) -> bool:
        return self.ctrpro is not None

    @property
    def con_mov(self) -> bool:
        return self.tipmov == 1


@dataclass(frozen=True)
class _Construido:
    """Las filas de un intento, el balance de cada linea con `mov` y el aviso de
    la retencion (F-015 R16), que cita `bas` y `cuo` y por eso sale de aqui."""

    filas: FilasAlbaran
    balances: dict[int, Balance]
    totales: dict[str, float]
    avisos: list[AvisoAlbaran] = field(default_factory=list)


class CreateAlbaranCompraUseCase:
    #: F-007 (costura 1): lo que cambia de un alta `tip 14` a otra.
    perfil: PerfilAlta = PERFIL_ALBARAN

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
    # Orquestacion y traza (R32)
    # ------------------------------------------------------------------ #
    def run(self, request: AlbaranCompraRequest) -> AlbaranCompraResponse:
        """Una traza por peticion al terminar, con exito o sin el: obra,
        contrato, referencia, `commit`, `estado`, `cod`, n de lineas, codigos y
        duracion. NUNCA textos (descripciones, mensajes, `su_referencia`),
        precios, importes ni datos bancarios: solo identificadores y codigos."""
        arranque = self._reloj()
        traza: dict[str, Any] = {
            "endpoint": self.perfil.endpoint,
            "modo": "extendido",
            "database": request.database,
            "obra": request.cod_obra,
            "contrato": request.cod_contrato,
            "referencia": request.referencia_externa,
            "commit": request.commit,
            "n_lineas": len(request.lineas),
        }
        try:
            respuesta = self._ejecutar(request)
        except AlbaranCompraError as exc:
            traza.update(resultado="error", codigo=exc.codigo,
                         codigos=[fallo.codigo for fallo in exc.lineas])
            self._trazar(traza, arranque)
            raise
        except Exception as exc:
            # El tipo y no el mensaje: puede citar valores de la peticion.
            traza.update(resultado="excepcion", codigo=type(exc).__name__, codigos=[])
            self._trazar(traza, arranque)
            raise
        traza.update(
            resultado="ok",
            estado=respuesta.estado,
            cod=respuesta.cod,
            con_ide=respuesta.con_ide,
            codigos=[aviso.codigo for aviso in respuesta.avisos]
            + [aviso.codigo for linea in respuesta.lineas for aviso in linea.avisos],
        )
        if "n_retenciones" in respuesta.totales:
            # F-015 R19: cuantas, nunca `bas`, `cuo` ni `valpor` (no en `idempotente`).
            traza["n_retenciones"] = respuesta.totales["n_retenciones"]
        # F-018 R18: cuantas lineas llevan descuento, solo si alguna; nunca el
        # porcentaje, el bruto ni los importes.
        con_dto = sum(1 for linea in respuesta.lineas if linea.dto is not None)
        if con_dto:
            traza["n_lineas_con_dto"] = con_dto
        # F-025 R20: cuantas traen `iva`, solo si alguna y como `n_lineas_con_dto`;
        # nunca los codigos, las tasas ni las cuotas. De la peticion: la respuesta
        # no devuelve el `iva` (R18).
        con_iva = sum(1 for linea in request.lineas if linea.iva is not None)
        if con_iva:
            traza["n_lineas_con_iva"] = con_iva
        self._trazar(traza, arranque)
        return respuesta

    def _trazar(self, traza: dict[str, Any], arranque: float) -> None:
        traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)
        logger.info(json.dumps(traza, ensure_ascii=False, default=str))

    def _ejecutar(self, request: AlbaranCompraRequest) -> AlbaranCompraResponse:
        # 1. Guardas sin leer la base.
        self._comprobar_guardas(request)
        sentencias = AlbaranCompraStatements(database=request.database)
        # R22: un instante por peticion, fuera de cualquier transaccion.
        sellos = sellos_del_alta(
            self._ahora_utc(), request.fecha_albaran, self.perfil.prefijo_serie
        )

        # 2. Cabecera; R30 sale ya si la referencia existe.
        cabecera = self._leer_cabecera(request, sentencias)
        _c, existentes = self._leer(request, sentencias.buscar_referencia(request.referencia_externa))
        existente = self._resolver_referencia(existentes, cabecera)
        if existente is not None:
            _c, lineas_existentes = self._leer(
                request, sentencias.leer_lineas_de_albaran(int(existente[0])), muchas=True
            )
            return self._respuesta_idempotente(request, existente, lineas_existentes)
        self._comprobar_estado_y_usuario(request, sentencias)
        self._leer_retencion(request, sentencias, cabecera)
        self._completar_cabecera(request, cabecera)

        # 3-5. Lineas, construccion y previa o commit.
        lineas = self._resolver_lineas(request, sentencias, cabecera)
        if request.commit:
            return self._escribir(request, sentencias, cabecera, lineas, sellos)
        return self._previa(request, sentencias, cabecera, lineas, sellos)

    # ------------------------------------------------------------------ #
    # Guardas sin leer la base (R24, R29)
    # ------------------------------------------------------------------ #
    def _comprobar_guardas(self, request: AlbaranCompraRequest) -> None:
        """Por el perfil (F-007, costura 1): sus campos de `Settings`, el codigo
        de su llave y la clase de su error."""
        settings, perfil = self._settings, self.perfil
        error = perfil.error
        tope = getattr(settings, perfil.campo_max_lineas)
        if len(request.lineas) > tope:
            raise error(
                f"El albaran trae {len(request.lineas)} lineas y el tope es {tope}: alta a mano.",
                codigo="demasiadas_lineas",
            )
        prefijos = getattr(settings, perfil.campo_prefijos)
        if not any(request.referencia_externa.startswith(prefijo) for prefijo in prefijos):
            raise error(
                "La referencia externa no empieza por ningun prefijo admitido "
                f"({', '.join(prefijos) or 'ninguno configurado'}).",
                codigo="referencia_no_permitida",
            )
        if not request.commit:
            return
        if not (
            settings.sigrid_domain_write_enabled
            and getattr(settings, perfil.campo_llave)
            and settings.sql_server_write_username
            and settings.sql_server_write_password
        ):
            raise error(
                f"Escritura de {perfil.documentos} desactivada: hacen falta "
                f"SIGRID_DOMAIN_WRITE_ENABLED, {perfil.campo_llave.upper()} y credenciales de "
                "escritura.",
                codigo=perfil.codigo_llave,
            )
        # Una lista VACIA no abre (al contrario que el modo clasico).
        if request.database not in settings.allowed_write_databases:
            raise error(
                f"La base '{request.database}' no esta permitida para escritura.",
                codigo="base_de_datos_no_permitida",
            )

    # ------------------------------------------------------------------ #
    # Lecturas (credenciales de lectura)
    # ------------------------------------------------------------------ #
    def _leer(
        self,
        request: AlbaranCompraRequest,
        sentencia: tuple[str, list[Any]],
        *,
        muchas: bool = False,
    ) -> tuple[list[str], list[tuple[Any, ...]]]:
        """`model_construct` a proposito, como F-004 y F-006: el SQL es
        constante y los parametros los pone el caso de uso. Truncar nunca se
        ignora: una lista a medias validaria mal en silencio."""
        sql, params = sentencia
        columnas, filas, truncado = self._repo.execute_read_query(
            SqlReadRequest.model_construct(
                database=request.database,
                sql=sql,
                parameters=params,
                max_rows=self._settings.max_allowed_rows if muchas else None,
            )
        )
        if truncado:
            raise ValueError(
                "Una lectura devolvio mas filas de las que se pueden traer (truncada): "
                "no se da de alta el albaran."
            )
        return list(columnas), [tuple(fila) for fila in filas]

    def _fila_completa(self, request: AlbaranCompraRequest, tabla: str, ide: int) -> dict[str, Any] | None:
        leida = self._repo.read_full_row(database=request.database, table=tabla, ide=ide)
        if leida is None:
            return None
        columnas, valores = leida
        return dict(zip(columnas, valores))

    # ------------------------------------------------------------------ #
    # Cabecera (R11, R22)
    # ------------------------------------------------------------------ #
    def _leer_cabecera(
        self, request: AlbaranCompraRequest, sentencias: AlbaranCompraStatements
    ) -> _Cabecera:
        """F-015 R4, R6, R7: contrato -> respaldo (opcional) -> sin ambos, el `prv`
        por CIF -> el `prv` del `entide`. Nada de la `con` del albaran anterior."""
        obra = self._resolver_obra(request, sentencias)
        contrato = self._resolver_contrato(request, obra) if request.cod_contrato else None

        if contrato is not None:
            entide = _entero(contrato.fila.get("entide"))
            sentencia = sentencias.leer_plantilla_cabecera(obra.emp, entide)
        else:
            sentencia = sentencias.leer_plantilla_cabecera_por_cif(obra.emp, request.cif_proveedor)
        _columnas, filas = self._leer(request, sentencia)
        template_ide = int(filas[0][0]) if filas else 0
        respaldo = None
        if template_ide:
            respaldo = self._fila_completa(request, "dca", template_ide)
            if respaldo is None:
                raise ValueError(
                    f"No se pudo leer la plantilla de cabecera (dca del respaldo) ide={template_ide}."
                )

        cod_proveedor = None
        if contrato is None:
            if respaldo is not None:
                entide = _entero(respaldo.get("entide"))
            else:
                entide, cod_proveedor = self._proveedor_por_cif(request, sentencias, obra)
        proveedor = self._fila_completa(request, "prv", entide)
        if proveedor is None:
            raise ValueError(f"No se pudo leer el proveedor (prv) ide={entide}.")
        if cod_proveedor is not None:
            # R4: sin contrato ni respaldo, `entcod` es el `con.cod` del `prv` (L17).
            proveedor = {**proveedor, "cod": cod_proveedor}

        return _Cabecera(
            obra=obra,
            contrato=contrato,
            entide=entide,
            template_ide=template_ide,
            respaldo=respaldo,
            proveedor=proveedor,
        )

    def _proveedor_por_cif(
        self, request: AlbaranCompraRequest, sentencias: AlbaranCompraStatements, obra: _Obra
    ) -> tuple[int, str]:
        """R7 (L17): sin contrato ni respaldo por CIF, el UNICO `prv` vivo con ese
        CIF en la empresa de la obra."""
        _c, filas = self._leer(
            request, sentencias.leer_proveedor_por_cif(obra.emp, request.cif_proveedor)
        )
        if not filas:
            raise AlbaranCompraError(
                "Sin contrato ni albaran anterior del CIF, y ningun proveedor vivo con ese CIF "
                "en la empresa de la obra: alta a mano.",
                codigo="proveedor_no_encontrado",
            )
        if len(filas) > 1:
            raise AlbaranCompraError(
                f"Sin contrato ni albaran anterior del CIF, hay {len(filas)} proveedores vivos con "
                "ese CIF en la empresa de la obra: alta a mano.",
                codigo="proveedor_ambiguo",
            )
        return int(filas[0][0]), str(filas[0][1] or "").strip()

    def _completar_cabecera(self, request: AlbaranCompraRequest, cabecera: _Cabecera) -> None:
        """Tras `conest` y `usu`: el `auxpag` si el pago sale del `prv` (R3) y el
        aviso `cabecera_sin_dato` (R5, D12). `resolver_cascada` comprueba ya aqui
        las columnas de las filas leidas (R10): sin ellas no se sigue."""
        contrato = cabecera.fila_contrato
        if pago_del_proveedor(contrato, cabecera.respaldo, cabecera.proveedor):
            pagide = _entero(cabecera.proveedor.get("pagide"))
            cabecera.pago_proveedor = self._fila_completa(request, "auxpag", pagide)
            if cabecera.pago_proveedor is None:
                raise ValueError(
                    f"No se pudo leer la forma de pago del proveedor (auxpag) ide={pagide}."
                )
        valores, sin_fuente = resolver_cascada(
            contrato=contrato, respaldo=cabecera.respaldo, proveedor=cabecera.proveedor,
            pago_proveedor=cabecera.pago_proveedor,
        )
        faltan = [columna for columna in GRUPO_PAGO if columna in sin_fuente]
        if (
            not faltan
            and all(columna in sin_fuente for columna in GRUPO_BANCO)
            and self._efecto_con_banco(request, _entero(valores["efeide"]))
        ):
            faltan = list(GRUPO_BANCO)
        if faltan:
            cabecera.avisos.append(_aviso(
                "cabecera_sin_dato",
                "Ni el contrato, ni el albaran anterior, ni el proveedor traen "
                f"{', '.join(faltan)}: se escriben vacias, como el alta a mano.",
            ))

    def _leer_retencion(
        self, request: AlbaranCompraRequest, sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
    ) -> None:
        """F-015 R12, R14 (L16): con contrato, su `ctrrec`; si no se sabe calcular,
        400 `retencion_no_soportada` tambien en dry-run, antes de las lineas."""
        if cabecera.contrato is None:
            return
        _c, filas = self._leer(request, sentencias.leer_retenciones(cabecera.ctride), muchas=True)
        try:
            retencion = resolver_retencion([dict(zip(L16_COLUMNAS, fila)) for fila in filas])
        except RetencionNoSoportada as exc:
            raise AlbaranCompraError(
                f"{exc} El albaran no se puede dar de alta con la retencion del contrato: alta a mano.",
                codigo="retencion_no_soportada",
            ) from exc
        cabecera.retencion = dict(retencion) if retencion is not None else None

    def _efecto_con_banco(self, request: AlbaranCompraRequest, efeide: int) -> bool:
        """R5: el efecto escrito es de confirming o transferencia (`auxefp.cod`)."""
        if not efeide:
            return False
        efecto = self._fila_completa(request, "auxefp", efeide)
        if efecto is None or "cod" not in efecto:
            raise ValueError(f"No se pudo leer el efecto (auxefp) ide={efeide}.")
        return str(efecto["cod"] or "").strip().upper() in EFECTOS_CON_BANCO

    def _comprobar_estado_y_usuario(
        self, request: AlbaranCompraRequest, sentencias: AlbaranCompraStatements
    ) -> None:
        if not self._leer(request, sentencias.leer_estado_inicial())[1]:
            raise AlbaranCompraError(
                "El estado inicial (tip 14, est 1) no existe en dbo.conest.",
                codigo="estado_inicial_no_encontrado",
            )
        if not self._leer(request, sentencias.leer_usuario(request.usu))[1]:
            raise AlbaranCompraError(
                f"El usuario '{request.usu}' no existe en dbo.usu.", codigo="usuario_no_valido"
            )

    def _resolver_obra(
        self, request: AlbaranCompraRequest, sentencias: AlbaranCompraStatements
    ) -> _Obra:
        """H2: la obra por `(tip 42, cod)`, solo entre las empresas admitidas."""
        _columnas, filas = self._leer(request, sentencias.leer_obra(request.cod_obra))
        if not filas:
            raise AlbaranCompraError(
                f"No existe la obra '{request.cod_obra}'.", codigo="obra_no_encontrada"
            )
        empresas = self._settings.sigrid_albaran_empresas_obra
        admitidas = [fila for fila in filas if _entero(fila[1]) in empresas]
        if not admitidas:
            raise AlbaranCompraError(
                f"La obra '{request.cod_obra}' no es de ninguna empresa admitida "
                "(SIGRID_ALBARAN_EMPRESAS_OBRA).",
                codigo="obra_de_empresa_no_permitida",
            )
        if len(admitidas) > 1:
            raise AlbaranCompraError(
                f"La obra '{request.cod_obra}' existe en {len(admitidas)} empresas admitidas.",
                codigo="obra_ambigua",
            )
        ide, emp, cod = admitidas[0]
        return _Obra(ide=int(ide), emp=int(emp), cod=str(cod))

    def _resolver_contrato(self, request: AlbaranCompraRequest, obra: _Obra) -> _Contrato:
        """El localizador de siempre (contrato + obra + CIF), y solo los de ESTA obra."""
        columnas, filas = self._repo.locate_contract(
            database=request.database,
            cod_contrato=request.cod_contrato,
            cod_obra=request.cod_obra,
            cif_proveedor=request.cif_proveedor,
            contract_tip=TIP_CONTRATO,
        )
        de_la_obra = [
            fila for fila in (dict(zip(columnas, f)) for f in filas)
            if _entero(fila.get("obride")) == obra.ide
        ]
        if len(de_la_obra) > 1:
            raise AlbaranCompraError(
                f"Hay {len(de_la_obra)} contratos '{request.cod_contrato}' de la obra y el proveedor.",
                codigo="contrato_ambiguo",
            )
        contrato = self._cargar_contrato(request, int(de_la_obra[0]["ide"])) if de_la_obra else None
        if contrato is None:
            raise AlbaranCompraError(
                f"No hay un contrato '{request.cod_contrato}' de la obra '{request.cod_obra}' y ese "
                "proveedor.",
                codigo="contrato_no_encontrado",
            )
        return contrato

    def _cargar_contrato(self, request: AlbaranCompraRequest, ctride: int) -> _Contrato | None:
        """El `ctr` completo y sus `ctrpro` por `pos`, o `None` si el `ctr` no
        esta. F-007 (costura): la proforma carga asi el contrato que ya ha
        resuelto, sin volver a localizarlo por su CIF (O4)."""
        ctr = self._fila_completa(request, "ctr", ctride)
        if ctr is None:
            return None
        columnas, filas = self._repo.read_rows_by(
            database=request.database, table="ctrpro", where_column="docide",
            where_value=ctride, order_by="pos",
        )
        lineas = [dict(zip(columnas, fila)) for fila in filas]
        return _Contrato(ide=ctride, fila=ctr, lineas={int(l["ide"]): l for l in lineas})

    # ------------------------------------------------------------------ #
    # Idempotencia (R30, R30c)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _resolver_referencia(
        filas: Sequence[tuple[Any, ...]], cabecera: _Cabecera
    ) -> tuple[Any, ...] | None:
        """El albaran `tip 14` con ese `synckey` del MISMO proveedor y obra es
        este albaran; cualquier otra coincidencia es un conflicto. Anular borra
        el `con` (M17b): uno anulado no aparece."""
        if not filas:
            return None
        if (
            len(filas) == 1
            and _entero(filas[0][3]) == cabecera.entide
            and _entero(filas[0][4]) == cabecera.obra.ide
        ):
            return tuple(filas[0])
        raise AlbaranCompraError(
            f"La referencia externa ya esta en {len(filas)} albaran(es) de otro proveedor u obra: "
            f"{', '.join(str(f[1]).strip() for f in filas)}.",
            codigo="referencia_en_conflicto",
        )

    @staticmethod
    def _respuesta_idempotente(
        request: AlbaranCompraRequest,
        existente: Sequence[Any],
        lineas: Sequence[tuple[Any, ...]],
    ) -> AlbaranCompraResponse:
        """H18: lo LEIDO de Sigrid; `committed` false, `dry_run` = not commit,
        lineas por `pos` con `indice` desde 0 y `referencia_linea` de `refent`."""
        ide, cod, fec, _entide, _obride, totbas, totdoc, tot = existente
        return AlbaranCompraResponse(
            database=request.database,
            committed=False,
            dry_run=not request.commit,
            con_ide=int(ide),
            cod=str(cod).strip(),
            contrato={},
            cabecera={"fec": _entero(fec)},
            lineas=[
                LineaResultado(
                    indice=indice,
                    pos=_entero(pos),
                    referencia_linea=str(refent or "").strip(),
                    ctrpro_ide=0,
                    linoriide=0,
                    proide=_entero(proide),
                    cantidad=float(can or 0),
                    precio=float(pre or 0),
                    total=float(tot or 0),
                    iva_cuota=0.0,
                    paride=_entero(paride),
                    almide=_entero(almide),
                )
                for indice, (pos, proide, can, pre, tot, paride, almide, refent) in enumerate(lineas)
            ],
            # F-015 R18: `retenciones` = totdoc - tot, sin leer su `dcarec`.
            totales={
                "totbas": float(totbas or 0),
                "totdoc": float(totdoc or 0),
                "tot": float(tot or 0),
                "retenciones": float(
                    redondear_euros(float(totdoc or 0)) - redondear_euros(float(tot or 0))
                ),
                "n_lineas": len(lineas),
            },
            estado="idempotente",
            referencia_externa=request.referencia_externa,
        )

    # ------------------------------------------------------------------ #
    # Commit: una transaccion reentrante (R25-R28, R30)
    # ------------------------------------------------------------------ #
    def _escribir(
        self,
        request: AlbaranCompraRequest,
        sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
        lineas: list[_Linea],
        sellos: SellosAlbaran,
    ) -> AlbaranCompraResponse:
        timeout = self._settings.default_write_timeout_seconds
        emp = cabecera.obra.emp
        vinculadas = [linea for linea in lineas if linea.vinculada]
        pares = self._pares_con_mov(lineas)

        def work(cursor: Any) -> dict[str, Any]:
            # Reentrante: el repositorio repite `work` entero ante una clave
            # duplicada (R27). `lineas` no se toca: cada intento reserva `cod`,
            # `ide` y balances y construye sus filas desde cero; los sellos de
            # tiempo ya vienen fijados (R22).
            cursor.connection.timeout = timeout
            # E1: idempotencia bajo el applock de referencias, antes de reservar nada.
            _ejecutar(cursor, sentencias.buscar_referencia(request.referencia_externa))
            existente = self._resolver_referencia(list(cursor.fetchall()), cabecera)
            # F-007 (costura 3): lo que un perfil comprueba bajo el applock de
            # referencias antes de reservar nada, tambien con la fila de E1 antes
            # de su salida idempotente (el albaran, nada).
            self._comprobar_dentro(cursor, request, cabecera, existente)
            if existente is not None:
                _ejecutar(cursor, sentencias.leer_lineas_de_albaran(int(existente[0])))
                return {"idempotente": (existente, list(cursor.fetchall()))}

            # E2-E7 (R26): reservas y balances vigentes, todo bajo UPDLOCK, HOLDLOCK.
            _ejecutar(cursor, sentencias.reservar_cod(emp, sellos.prefijo))
            cod = siguiente_cod(
                sellos.prefijo, cursor.fetchone()[0], cifras=self.perfil.cifras_serie
            )
            ide_con = _reservar(cursor, sentencias.reservar_ide_con())
            ide_dcapro = _reservar(cursor, sentencias.reservar_ide_dcapro())
            ide_ctrprodes = _reservar(cursor, sentencias.reservar_ide_ctrprodes()) if vinculadas else None
            ide_mov = _reservar(cursor, sentencias.reservar_ide_mov()) if pares else None
            # E6b (F-015 R21, R22): solo con retencion; cada intento, el suyo.
            ide_dcarec = (
                _reservar(cursor, sentencias.reservar_ide_dcarec())
                if cabecera.retencion is not None else None
            )
            vigentes: dict[tuple[int, int], tuple[float, float]] = {}
            for proide, almide in pares:
                _ejecutar(cursor, sentencias.reservar_balance(proide, almide))
                fila = cursor.fetchone()
                if fila is not None:
                    vigentes[(proide, almide)] = (float(fila[0] or 0), float(fila[1] or 0))
            construido = self._construir(request, cabecera, lineas, sellos, vigentes)
            filas = numerar(
                construido.filas, cod=cod, ide_con=ide_con, ide_dcapro=ide_dcapro,
                ide_ctrprodes=ide_ctrprodes, ide_mov=ide_mov, ide_log=None,
                ide_dcarec=ide_dcarec,
            )

            # E8 (R25): con, dca, dcapro x N, ctrprodes x M, mov x K y, tras los
            # `mov`, la `dcarec` (F-015 R21; 0 o 1).
            _ejecutar(cursor, sentencias.insertar_con(filas.con))
            _ejecutar(cursor, sentencias.insertar_dca(filas.dca))
            for fila_dcapro in filas.dcapro:
                _ejecutar(cursor, sentencias.insertar_dcapro(fila_dcapro))
            for _i, fila_ctrprodes in filas.ctrprodes:
                _ejecutar(cursor, sentencias.insertar_ctrprodes(fila_ctrprodes))
            for _i, fila_mov in filas.mov:
                _ejecutar(cursor, sentencias.insertar_mov(fila_mov))
            for fila_dcarec in filas.dcarec:
                _ejecutar(cursor, sentencias.insertar_dcarec(fila_dcarec))

            # E9-E11 (R20): solo con vinculadas; sin ellas, ningun UPDATE (H31).
            estados: dict[str, Any] = {}
            if vinculadas:
                for linea in vinculadas:
                    _ejecutar(cursor, sentencias.sumar_servido(int(linea.ctrpro["ide"]),
                                                               linea.linea.cantidad))
                _ejecutar(cursor, sentencias.leer_sumas_contrato(cabecera.ctride))
                suma_can, suma_canser, suma_canfac = cursor.fetchone()
                estados = _estados(
                    cabecera.contrato.fila, float(suma_can or 0), float(suma_canser or 0),
                    float(suma_canfac or 0), sum(l.linea.cantidad for l in vinculadas),
                )
                _ejecutar(cursor, sentencias.actualizar_estados_contrato(
                    cabecera.ctride, estados["estser_after"], estados["estfac_after"]
                ))

            # E11b: la fila de alta de `log`, al final (F-006).
            ide_log = _reservar(cursor, sentencias.reservar_ide_log())
            # El `ide` de `log` se reserva al final (F-006): hasta aqui iba `None`.
            filas = replace(filas, log={**filas.log, "ide": ide_log})
            _ejecutar(cursor, sentencias.insertar_log(filas.log))

            # E12 (R28): relecturas por clave antes del COMMIT.
            for sentencia, esperadas, que in (
                (sentencias.releer_con(emp, cod), 1, "con"),
                (sentencias.releer_dca(ide_con), 1, "dca"),
                (sentencias.releer_dcapro(ide_con), len(filas.dcapro), "dcapro"),
                (sentencias.releer_mov(ide_con), len(filas.mov), "mov"),
                (sentencias.releer_ctrprodes(ide_con), len(filas.ctrprodes), "ctrprodes"),
                # F-015 R23: tantas `dcarec` como se insertaron, tambien 0.
                (sentencias.releer_dcarec(ide_con), len(filas.dcarec), "dcarec"),
                (sentencias.releer_log(ide_log), 1, "log"),
            ):
                cuantas = _reservar(cursor, sentencia)
                if cuantas != esperadas:
                    raise AlbaranCompraError(
                        f"Se esperaban {esperadas} filas de {que} y hay {cuantas}: se revierte "
                        "el albaran entero.",
                        codigo="filas_afectadas_inesperadas",
                    )
            return {"construido": replace(construido, filas=filas), "estados": estados}

        try:
            resultado = self._repo.run_in_write_transaction(
                database=request.database,
                timeout_seconds=timeout,
                applock_resources=list(APPLOCKS),
                applock_timeout_ms=self._settings.applock_timeout_ms,
                max_retries=self._settings.domain_write_max_retries,
                work=work,
            )
        except Exception as exc:
            if _es_colision_de_clave(exc):
                raise AlbaranCompraError(
                    "Colision de clave repetida tras los reintentos (alta simultanea con el "
                    "escritorio): no se ha escrito nada. Reenvialo.",
                    codigo="colision_de_clave",
                ) from exc
            raise
        if "idempotente" in resultado:
            return self._respuesta_idempotente(request, *resultado["idempotente"])
        return self._respuesta(
            request,
            cabecera,
            lineas,
            resultado["construido"],
            estado="creado",
            estados=resultado["estados"],
            avisos=[*cabecera.avisos, *resultado["construido"].avisos],
        )

    def _comprobar_dentro(
        self,
        cursor: Any,
        request: AlbaranCompraRequest,
        cabecera: _Cabecera,
        existente: tuple[Any, ...] | None,
    ) -> None:
        """F-007 (costura 3): gancho de `work` tras E1, con el applock de
        referencias tomado y antes de reservar nada; `existente` es la fila que
        ha encontrado E1 (o `None`), antes de su salida idempotente. El albaran
        no comprueba nada mas: no lee ni toca el cursor. Lo que un perfil lance
        aqui revierte la transaccion sin escribir."""

    # ------------------------------------------------------------------ #
    # Lineas (R9, R12-R17)
    # ------------------------------------------------------------------ #
    def _resolver_lineas(
        self,
        request: AlbaranCompraRequest,
        sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
    ) -> list[_Linea]:
        if any(linea.tipo == "sin_vincular" for linea in request.lineas):
            # Error de CABECERA: corta antes de mirar las lineas.
            cabecera.almacen_sin_vincular = self._almacen_sin_vincular(request, sentencias, cabecera)
        catalogo = _Catalogo(self, request, sentencias, cabecera)

        fallos: list[FalloLinea] = []
        resueltas: list[_Linea] = []
        for indice, linea in enumerate(request.lineas):
            errores: list[_FalloDeLinea] = []
            base: _Linea | None = None
            try:
                base = catalogo.resolver_origen(indice, linea)
            except _FalloDeLinea as fallo:
                errores.append(fallo)
            try:
                paride = catalogo.resolver_partida(linea)
            except _FalloDeLinea as fallo:
                errores.append(fallo)
            iva: tuple[int, float] | None = None
            try:
                iva = catalogo.resolver_iva(linea)
            except _FalloDeLinea as fallo:
                errores.append(fallo)
            if linea.precio < 0:
                errores.append(_FalloDeLinea(
                    "precio_negativo", "El precio no puede ser negativo: la devolucion va en la cantidad."
                ))
            if errores:
                fallos.extend(
                    FalloLinea(indice=indice, referencia_linea=linea.referencia_linea,
                               codigo=e.codigo, mensaje=e.mensaje)
                    for e in errores
                )
                continue
            assert base is not None
            base.paride = paride
            if iva is not None:
                # F-025 R5, R6: el pedido manda sobre el `ctrpro` y la plantilla.
                base.ivaide, base.iva = iva
                base.iva_pedido = True
            resueltas.append(base)
        if fallos:
            raise AlbaranCompraError(
                f"{len({f.indice for f in fallos})} linea(s) no validas: no se ha escrito nada.",
                codigo="lineas_no_validas",
                lineas=fallos,
            )
        catalogo.completar(resueltas)
        return resueltas

    def _almacen_sin_vincular(
        self,
        request: AlbaranCompraRequest,
        sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
    ) -> tuple[int, int]:
        """R15 (H10, H13, M16): el del contrato o, sin el, el de la ficha de obra
        y, si falta, el unico `alm` de la obra."""
        if cabecera.contrato and _entero(cabecera.contrato.fila.get("almide")):
            fila = cabecera.contrato.fila
            return _entero(fila.get("almide")), _entero(fila.get("cenide"))
        _c, ficha = self._leer(request, sentencias.leer_almacen_de_obra(cabecera.obra.ide))
        if ficha and _entero(ficha[0][0]):
            return _entero(ficha[0][0]), _entero(ficha[0][1])
        _c, almacenes = self._leer(
            request, sentencias.leer_almacenes(cabecera.obra.ide, []), muchas=True
        )
        if len(almacenes) != 1:
            raise AlbaranCompraError(
                f"La obra no tiene almacen en su ficha y tiene {len(almacenes)} almacenes: no se "
                "puede decidir el de las lineas sin vincular (alta a mano).",
                codigo="almacen_de_obra_no_resuelto",
            )
        return _entero(almacenes[0][0]), _entero(almacenes[0][2])

    # ------------------------------------------------------------------ #
    # Construccion pura de las filas (R12-R22)
    # ------------------------------------------------------------------ #
    def _construir(
        self,
        request: AlbaranCompraRequest,
        cabecera: _Cabecera,
        lineas: Sequence[_Linea],
        sellos: SellosAlbaran,
        vigentes: Mapping[tuple[int, int], tuple[float, float]],
    ) -> _Construido:
        dcapro: list[dict[str, Any]] = []
        ctrprodes: list[tuple[int, dict[str, Any]]] = []
        importes = []
        # F-018 R8: el bruto de las lineas con descuento y el `tot` de las demas.
        brutos: list[Decimal] = []
        for linea in lineas:
            datos = linea.linea
            # F-018: el `dto` pedido, solo por nombre y solo si es > 0 (D6).
            dto = datos.dto if datos.con_dto else None
            if linea.vinculada:
                fila = construir_dcapro_vinculada(
                    indice=linea.indice,
                    ctrpro=linea.ctrpro,
                    ivaide=_entero(linea.ivaide),
                    referencia_linea=datos.referencia_linea,
                    cantidad=datos.cantidad,
                    precio=datos.precio,
                    descripcion=datos.descripcion,
                    unidad=datos.unidad,
                    cod_contrato=request.cod_contrato,
                    ctride=cabecera.ctride,
                    obride=cabecera.obra.ide,
                    almide=linea.almide,
                    cenide=linea.cenide,
                    paride=linea.paride,
                    iva=linea.iva,
                    prepma=0.0,
                    dto=dto,
                )
                ctrprodes.append(
                    (linea.indice, construir_ctrprodes(ctrpro_ide=int(linea.ctrpro["ide"]),
                                                       cantidad=datos.cantidad))
                )
            else:
                fila = construir_dcapro_sin_vincular(
                    indice=linea.indice,
                    ivaide=_entero(linea.ivaide),
                    proide=linea.proide,
                    referencia_linea=datos.referencia_linea,
                    cantidad=datos.cantidad,
                    precio=datos.precio,
                    descripcion=datos.descripcion or "",
                    unidad=datos.unidad,
                    natide=linea.natide,
                    cueide=linea.cueide,
                    caaide=linea.caaide,
                    obride=cabecera.obra.ide,
                    almide=linea.almide,
                    cenide=linea.cenide,
                    paride=linea.paride,
                    iva=linea.iva,
                    prepma=0.0,
                    dto=dto,
                )
            if _con_dto_efectivo(linea):
                # F-018 (Flujo 2): los importes de la FILA; recalcularlos desde el
                # `pre` neto moveria centimos.
                importes.append((Decimal(repr(fila["tot"])), Decimal(repr(fila["ivacuo"]))))
                brutos.append(bruto_de_linea(datos.cantidad, fila["tar"]))
            else:
                # Importes del `pre` ESCRITO (opcion C): fila y totales coherentes.
                importes.append(importe_linea(datos.cantidad, fila["pre"], linea.iva))
                brutos.append(importes[-1][0])
            dcapro.append(fila)
        # R8: sin ninguna linea con descuento, `impbru` = `totbas` como antes.
        impbru = (
            float(sum(brutos, Decimal(0))) if any(_con_dto_efectivo(l) for l in lineas) else None
        )

        # R19: `mov` si y solo si `pro.tipmov` = 1, con el `pre` escrito; los
        # balances se encadenan por (producto, almacen) en el orden del albaran.
        con_mov = [linea for linea in lineas if linea.con_mov]
        balances = encadenar_balances(
            [(l.proide, l.almide, l.linea.cantidad, dcapro[l.indice]["pre"]) for l in con_mov],
            vigentes,
        )
        movimientos: list[tuple[int, dict[str, Any]]] = []
        # Sin `strict`: `encadenar_balances` da un balance por movimiento (RM6, test
        # `test_f009_r19_encadenar_devuelve_un_balance_por_movimiento`).
        for linea, balance in zip(con_mov, balances):
            # R21: `dcapro.prepma` = el `prepma` de su `mov` (0 sin `mov`).
            dcapro[linea.indice]["prepma"] = balance.prepma
            movimientos.append((
                linea.indice,
                construir_mov(
                    emp=cabecera.obra.emp,
                    entide=cabecera.entide,
                    almide=linea.almide,
                    proide=linea.proide,
                    cantidad=linea.linea.cantidad,
                    pre=dcapro[linea.indice]["pre"],
                    balance=balance,
                    sellos=sellos,
                ),
            ))

        totales = sumar_importes(importes)
        # F-015 R13, R15, R16: la retencion del contrato, sobre los totales escritos.
        dcarec: list[dict[str, Any]] = []
        avisos: list[AvisoAlbaran] = []
        cuo = Decimal(0)
        if cabecera.retencion is not None:
            bas, cuo = calcular_retencion(cabecera.retencion, totales)
            dcarec.append(construir_dcarec(cabecera.retencion, bas=bas, cuo=cuo))
            avisos.append(_aviso_retencion(cabecera.retencion, bas, cuo))
        almide, cenide = cabecera.almacen_cabecera
        dca, _sin_fuente = construir_dca(
            contrato=cabecera.fila_contrato,
            proveedor=cabecera.proveedor,
            pago_proveedor=cabecera.pago_proveedor,
            respaldo=cabecera.respaldo,
            fec=sellos.fec,
            hor=sellos.hor,
            su_referencia=request.su_referencia,
            obride=cabecera.obra.ide,
            ctride=cabecera.ctride,
            almide=almide,
            cenide=cenide,
            empide=request.empide or self._settings.sigrid_albaran_empide,
            totales=totales,
            cuo=cuo,
            referencia_externa=request.referencia_externa,
            impbru=impbru,
        )
        con = construir_con(
            emp=cabecera.obra.emp, fec=sellos.fec, entres=dca["entres"],
            su_referencia=request.su_referencia, tiemod=sellos.tiemod,
        )
        log = construir_log(emp=cabecera.obra.emp, usu=request.usu, res=con["res"], sellos=sellos)
        return _Construido(
            filas=FilasAlbaran(con=con, dca=dca, dcapro=dcapro, ctrprodes=ctrprodes,
                               mov=movimientos, log=log, dcarec=dcarec),
            balances={linea.indice: b for linea, b in zip(con_mov, balances)},
            # F-015 R17: el neto (`dca.tot`) y la retencion, 0 sin `dcarec`.
            totales={**totales, "tot": dca["tot"], "retenciones": float(cuo),
                     "n_retenciones": len(dcarec)},
            avisos=avisos,
        )

    @staticmethod
    def _pares_con_mov(lineas: Sequence[_Linea]) -> list[tuple[int, int]]:
        """(producto, almacen) de las lineas con `mov`, sin repetir y en orden."""
        return list(dict.fromkeys((l.proide, l.almide) for l in lineas if l.con_mov))

    # ------------------------------------------------------------------ #
    # Previa (R23)
    # ------------------------------------------------------------------ #
    def _previa(
        self,
        request: AlbaranCompraRequest,
        sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
        lineas: list[_Linea],
        sellos: SellosAlbaran,
    ) -> AlbaranCompraResponse:
        vigentes: dict[tuple[int, int], tuple[float, float]] = {}
        for proide, almide in self._pares_con_mov(lineas):
            _c, filas = self._leer(request, sentencias.leer_balance(proide, almide))
            if filas:
                vigentes[(proide, almide)] = (float(filas[0][0] or 0), float(filas[0][1] or 0))
        construido = self._construir(request, cabecera, lineas, sellos, vigentes)

        # L14: el cod y los ide de la previa, sin reservar.
        _c, maximo = self._leer(request, sentencias.ultimo_cod(cabecera.obra.emp, sellos.prefijo))
        # F-015 R20: la `dcarec`, solo si la hay.
        tablas = ("con", "dcapro", "ctrprodes", "mov", "log") + (
            ("dcarec",) if construido.filas.dcarec else ()
        )
        peek = {
            tabla: self._repo.peek_next_ide(database=request.database, table=tabla)
            for tabla in tablas
        }
        filas = numerar(
            construido.filas,
            cod=siguiente_cod(
                sellos.prefijo, maximo[0][0] if maximo else None, cifras=self.perfil.cifras_serie
            ),
            ide_con=peek["con"],
            ide_dcapro=peek["dcapro"],
            ide_ctrprodes=peek["ctrprodes"],
            ide_mov=peek["mov"],
            ide_log=peek["log"],
            ide_dcarec=peek.get("dcarec"),
        )
        return self._respuesta(
            request,
            cabecera,
            lineas,
            replace(construido, filas=filas),
            estado="previsto",
            estados=self._estados_previstos(cabecera, lineas),
            avisos=[
                _aviso("cod_provisional", _AVISO_PROVISIONAL), *cabecera.avisos,
                *construido.avisos,
            ],
        )

    @staticmethod
    def _estados_previstos(cabecera: _Cabecera, lineas: Sequence[_Linea]) -> dict[str, Any]:
        """R20 en la previa: las sumas leidas mas lo que servira el albaran. Sin
        vinculadas no se toca el contrato (H31)."""
        vinculadas = [l for l in lineas if l.vinculada]
        if not vinculadas or cabecera.contrato is None:
            return {}
        contrato = cabecera.contrato
        suma_can = sum(float(l.get("can") or 0) for l in contrato.lineas.values())
        suma_canser = sum(float(l.get("canser") or 0) for l in contrato.lineas.values())
        suma_canfac = sum(float(l.get("canfac") or 0) for l in contrato.lineas.values())
        servido = sum(l.linea.cantidad for l in vinculadas)
        return _estados(contrato.fila, suma_can, suma_canser + servido, suma_canfac, servido)

    # ------------------------------------------------------------------ #
    # Respuesta (R7)
    # ------------------------------------------------------------------ #
    def _respuesta(
        self,
        request: AlbaranCompraRequest,
        cabecera: _Cabecera,
        lineas: Sequence[_Linea],
        construido: _Construido,
        *,
        estado: str,
        estados: dict[str, Any],
        avisos: list[AvisoAlbaran],
    ) -> AlbaranCompraResponse:
        filas = construido.filas
        resultado: list[LineaResultado] = []
        for linea in lineas:
            fila = filas.dcapro[linea.indice]
            balance = construido.balances.get(linea.indice)
            avisos_linea = list(linea.avisos)
            if balance is not None and balance.almcan < 0:
                avisos_linea.append(_aviso(
                    "stock_negativo",
                    f"El movimiento deja el stock del producto {linea.proide} en el almacen "
                    f"{linea.almide} en negativo: se admite.",
                ))
            ctrpro_ide = int(linea.ctrpro["ide"]) if linea.ctrpro else 0
            # F-018 R16: con descuento efectivo, el porcentaje escrito y el `tar`.
            con_dto = _con_dto_efectivo(linea)
            porcentaje = porcentaje_de_dto(fila["dto"]) if con_dto else None
            resultado.append(
                LineaResultado(
                    indice=linea.indice,
                    referencia_linea=linea.linea.referencia_linea,
                    tipo=linea.linea.tipo,
                    ctrpro_ide=ctrpro_ide,
                    linoriide=ctrpro_ide,
                    proide=linea.proide,
                    producto=linea.producto,
                    res=fila.get("res"),
                    unimed=fila.get("unimed"),
                    cantidad=fila["can"],
                    precio=fila["pre"],
                    total=fila["tot"],
                    iva_cuota=fila["ivacuo"],
                    almide=linea.almide,
                    cenide=linea.cenide,
                    paride=linea.paride,
                    partida=linea.linea.partida,
                    stock_anterior=balance.stock_anterior if balance else None,
                    stock_resultante=balance.almcan if balance else None,
                    pmp_anterior=balance.pmp_anterior if balance else None,
                    pmp_resultante=balance.almpma if balance else None,
                    avisos=avisos_linea,
                    dto=float(porcentaje) if porcentaje is not None else None,
                    precio_bruto=fila["tar"] if con_dto else None,
                )
            )
        almide, _cenide = cabecera.almacen_cabecera
        return AlbaranCompraResponse(
            database=request.database,
            committed=estado == "creado",
            dry_run=not request.commit,
            con_ide=int(filas.con["ide"]),
            cod=str(filas.con["cod"]),
            contrato={
                "ctride": cabecera.ctride,
                "obride": cabecera.obra.ide,
                "cod_contrato": request.cod_contrato,
                "cod_obra": request.cod_obra,
                "cif_proveedor": request.cif_proveedor,
                "entide": cabecera.entide,
                "almide": almide,
                "template_ide": cabecera.template_ide,
            },
            cabecera=filas.dca,
            lineas=resultado,
            movimientos=[fila for _i, fila in filas.mov],
            estados_contrato=estados,
            totales={
                **construido.totales,
                "n_lineas": len(filas.dcapro),
                "n_vinculadas": len(filas.ctrprodes),
                "n_movimientos": len(filas.mov),
            },
            estado=estado,
            referencia_externa=request.referencia_externa,
            avisos=avisos,
            filas=filas.como_dict(),
        )


def _con_dto_efectivo(linea: _Linea) -> bool:
    """F-018: la linea lleva descuento si lo pide (`con_dto`, R1, R11) o si es una
    vinculada sin el que casa por la opcion C con un `ctrpro` de dto legible > 0
    y `tar` != 0 (D9, R15): la MISMA regla que decide su fila."""
    datos = linea.linea
    if datos.con_dto:
        return True
    ctrpro = linea.ctrpro
    return (
        ctrpro is not None
        and usa_precio_del_contrato(datos.cantidad, datos.precio, ctrpro.get("pre") or 0)
        and dto_del_contrato(ctrpro) is not None
    )


def _aviso_retencion(ctrrec: Mapping[str, Any], bas: Decimal, cuo: Decimal) -> AvisoAlbaran:
    """F-015 R16: informativo, con el codigo del recargo, el porcentaje, `bas` y `cuo`."""
    porcentaje = format((Decimal(repr(float(ctrrec["valpor"]))) * 100).normalize(), "f")
    return _aviso(
        "retencion_del_contrato",
        f"El contrato lleva el recargo {str(ctrrec['cod'] or '').strip()} ({porcentaje} %): "
        f"se retienen {cuo:.2f} sobre {bas:.2f} y el neto (tot) es totdoc menos la retencion.",
    )


def _ejecutar(cursor: Any, sentencia: tuple[str, list[Any]]) -> None:
    cursor.execute(sentencia[0], *sentencia[1])


def _reservar(cursor: Any, sentencia: tuple[str, list[Any]]) -> int:
    _ejecutar(cursor, sentencia)
    return int(cursor.fetchone()[0])


def _es_colision_de_clave(exc: BaseException) -> bool:
    """`pyodbc.IntegrityError` sin importar `pyodbc` en la capa de aplicacion
    (como F-006): el repositorio la propaga tal cual al agotar los reintentos."""
    return any(clase.__name__ == "IntegrityError" for clase in type(exc).__mro__)


def _estados(
    ctr: Mapping[str, Any], suma_can: float, suma_canser: float, suma_canfac: float, servido: float
) -> dict[str, Any]:
    estser, estfac = estados_contrato(suma_can, suma_canser, suma_canfac)
    return {
        "estser_before": _entero(ctr.get("estser")),
        "estfac_before": _entero(ctr.get("estfac")),
        "estser_after": estser,
        "estfac_after": estfac,
        "sum_can": _r2(suma_can),
        "sum_canser_before": _r2(suma_canser - servido),
        "sum_canser_after": _r2(suma_canser),
        "sum_canfac": _r2(suma_canfac),
    }


class _Catalogo:
    """
    Lo que se lee UNA vez para validar las lineas (partidas, productos,
    naturalezas, cuentas y analiticas: L6, L7, L15a-c, y los IVA pedidos, L18
    de F-025) y, ya validadas, lo que completa sus filas (L7b, L8/L8b, L9).
    Cada lectura de lista va con todos los codigos de la peticion a la vez.
    """

    def __init__(
        self,
        caso: CreateAlbaranCompraUseCase,
        request: AlbaranCompraRequest,
        sentencias: AlbaranCompraStatements,
        cabecera: _Cabecera,
    ) -> None:
        self._caso = caso
        self._request = request
        self._s = sentencias
        self._cab = cabecera
        settings, perfil = caso._settings, caso.perfil
        self._campo_productos = perfil.campo_productos.upper()
        self._campo_naturalezas = perfil.campo_naturalezas.upper()
        self._lista_blanca: list[str] = list(getattr(settings, perfil.campo_productos))
        self._mapeo: dict[str, str] = dict(getattr(settings, perfil.campo_naturalezas))
        # F-008 enmienda 1 (R49-R51): con ficha, `_mapeo` es el forzado
        # `<emp>:<producto>` y `_origenes` dice de donde salio cada naturaleza.
        self._de_ficha = perfil.naturaleza_de_ficha
        self._origenes: dict[str, str] = {}
        lineas = request.lineas
        self._partidas = self._agrupar(
            self._s.leer_partidas, [l.partida for l in lineas if l.partida], cabecera.obra.ide, 1
        )
        productos = [l.producto for l in lineas if l.producto is not None]
        if perfil.productos_del_contrato:
            # F-007 (costura 4, R16, R17): se leen todos; los del contrato se
            # reconocen por el `proide` de alguna de sus lineas.
            leidos = productos
        else:
            leidos = [p for p in productos if p in self._lista_blanca]
        self._productos = self._agrupar(self._s.leer_productos, leidos, cabecera.obra.emp, 1)
        self._del_contrato = self._productos_del_contrato(leidos) if perfil.productos_del_contrato else {}
        permitidos = [p for p in leidos if p in self._lista_blanca and p not in self._del_contrato]
        self._naturalezas = self._leer_naturalezas(permitidos)
        # F-025 R2 (L18): los IVA pedidos, en la empresa de la obra; sin ninguno, no se lee.
        self._ivas = self._agrupar(
            self._s.leer_ivas, [l.iva for l in lineas if l.iva is not None], cabecera.obra.emp, 1
        )

    def _productos_del_contrato(self, productos: Sequence[str]) -> dict[str, dict[str, Any]]:
        """F-007 (R17): producto -> la PRIMERA linea del contrato (por `pos`) con
        su `proide`, de la que sale el IVA. Sin contrato, ninguno."""
        contrato = self._cab.contrato
        por_proide: dict[int, dict[str, Any]] = {}
        for ctrpro in (contrato.lineas.values() if contrato else ()):
            por_proide.setdefault(_entero(ctrpro.get("proide")), ctrpro)
        resultado: dict[str, dict[str, Any]] = {}
        for producto in productos:
            filas = self._productos.get(_clave(producto), [])
            if filas and int(filas[0][0]) in por_proide:
                resultado[producto] = por_proide[int(filas[0][0])]
        return resultado

    # --- lecturas de lista -----------------------------------------------------
    def _agrupar(
        self, metodo: Callable[..., tuple[str, list[Any]]], codigos: Sequence[str], prefijo: Any,
        columna: int,
    ) -> dict[str, list[tuple[Any, ...]]]:
        """Una lectura con todos los `codigos` (sin repetir); filas por clave."""
        unicos = list(dict.fromkeys(codigos))
        if not unicos:
            return {}
        argumentos = (unicos,) if prefijo is None else (prefijo, unicos)
        _c, filas = self._caso._leer(self._request, metodo(*argumentos), muchas=True)
        agrupadas: dict[str, list[tuple[Any, ...]]] = {}
        for fila in filas:
            agrupadas.setdefault(_clave(fila[columna]), []).append(fila)
        return agrupadas

    def _leer_naturalezas(self, productos: Sequence[str]) -> dict[str, tuple[int, int, int] | str]:
        """
        R13b (H34): producto -> `(natide, cueide, caaide)` o el codigo del fallo.
        Naturaleza = UNA `auxpronat` sin baja y `numemp` en {0, empresa}; con
        `naturaleza_de_ficha` (F-008 enmienda 1, R49), la forzada para
        `<emp>:<producto>` o, si no la hay, la de la ficha del producto (L15D,
        solo con los no forzados, R53); sin el (proformas, R51), la del mapa
        por producto. Cuenta = la UNICA `cua` de su `cuacomcod` en la empresa;
        analitica = la `caa` `<obra>.<sufijo>` del centro (R15).
        """
        emp = self._cab.obra.emp
        validas = (
            self._naturalezas_de_ficha(productos, emp) if self._de_ficha
            else self._naturalezas_del_mapa(productos, emp)
        )
        cuentas = self._agrupar(
            self._s.leer_cuentas, [str(f[5]).strip() for f in validas.values()], emp, 1
        )
        con_cuenta = {
            p: (f, cuentas[_clave(str(f[5]))][0][0])
            for p, f in validas.items() if len(cuentas.get(_clave(str(f[5])), [])) == 1
        }
        codigos_caa = {p: codigo_analitica(self._cab.obra.cod, f[4]) for p, (f, _) in con_cuenta.items()}
        analiticas = self._agrupar(
            self._s.leer_analiticas, [c for c in codigos_caa.values() if c], None, 1
        )
        centro = self._cab.almacen_sin_vincular[1] if self._cab.almacen_sin_vincular else None
        resultado: dict[str, tuple[int, int, int] | str] = {}
        for producto in productos:
            if producto not in con_cuenta:
                resultado[producto] = "naturaleza_no_valida"
                continue
            nat, cueide = con_cuenta[producto]
            codigo = codigos_caa[producto]
            caas = [
                f for f in analiticas.get(_clave(codigo), []) if _entero(f[2]) == centro
            ] if codigo else []
            resultado[producto] = (
                (int(nat[0]), int(cueide), int(caas[0][0])) if len(caas) == 1 else "analitica_no_resuelta"
            )
        return resultado

    def _naturalezas_del_mapa(self, productos: Sequence[str], emp: int) -> dict[str, Sequence[Any]]:
        """El mapa por producto de siempre (proformas, R51): L15A de su `cod`."""
        mapeados = {p: self._mapeo[p] for p in productos if p in self._mapeo}
        filas = self._agrupar(self._s.leer_naturalezas, list(mapeados.values()), None, 1)
        validas: dict[str, Sequence[Any]] = {}
        for producto, cod in mapeados.items():
            candidatas = [
                f for f in filas.get(_clave(cod), [])
                if not _entero(f[3]) and _entero(f[2]) in (0, emp)
            ]
            if len(candidatas) == 1 and str(candidatas[0][5] or "").strip():
                validas[producto] = candidatas[0]
        return validas

    def _naturalezas_de_ficha(self, productos: Sequence[str], emp: int) -> dict[str, Sequence[Any]]:
        """F-008 enmienda 1 (R49, R50, R53): la regla comun `naturalezas_elegidas`
        sobre los productos existentes y sin baja (L7). L15A solo con los
        `cod` forzados y L15D solo con los `proide` no forzados."""
        proides: dict[str, int] = {}
        for producto in productos:
            filas = self._productos.get(_clave(producto), [])
            if filas and not _entero(filas[0][2]):
                proides[producto] = int(filas[0][0])
        forzados = [p for p in proides if clave_forzada(emp, p) in self._mapeo]
        por_cod = self._agrupar(
            self._s.leer_naturalezas, [self._mapeo[clave_forzada(emp, p)] for p in forzados], None, 1
        )
        sin_forzar = list(dict.fromkeys(proides[p] for p in proides if p not in forzados))
        por_proide: dict[int, tuple[Any, ...]] = {}
        if sin_forzar:
            _c, filas = self._caso._leer(
                self._request, self._s.leer_naturalezas_de_ficha(sin_forzar), muchas=True
            )
            por_proide = {int(f[0]): f for f in filas}
        validas, self._origenes = naturalezas_elegidas(proides, self._mapeo, por_cod, por_proide, emp=emp)
        return validas

    def _mensaje_naturaleza_no_valida(self, producto: str) -> str:
        """R50: el mismo codigo, diciendo si la naturaleza venia del forzado o
        de la ficha; sin ficha (proformas), el mensaje de siempre."""
        motivo = "no existe, esta de baja, es de otra empresa o su cuenta no es unica."
        if not self._de_ficha:
            return f"La naturaleza del producto '{producto}' ({self._campo_naturalezas}) {motivo}"
        if self._origenes.get(producto) == ORIGEN_FORZADA:
            return f"La naturaleza forzada del producto '{producto}' ({self._campo_naturalezas}) {motivo}"
        return f"La ficha del producto '{producto}' no trae naturaleza, o su naturaleza {motivo}"

    # --- validacion de una linea -------------------------------------------------
    def resolver_origen(self, indice: int, linea: LineaAlbaranIn) -> _Linea:
        if linea.ctrpro_ide is not None:
            return self._vinculada(indice, linea)
        return self._sin_vincular(indice, linea)

    def _vinculada(self, indice: int, linea: LineaAlbaranIn) -> _Linea:
        contrato = self._cab.contrato
        ctrpro = contrato.lineas.get(linea.ctrpro_ide) if contrato else None
        if ctrpro is None:
            raise _FalloDeLinea(
                "linea_no_es_del_contrato",
                f"La linea de contrato {linea.ctrpro_ide} no es del contrato {self._request.cod_contrato}.",
            )
        ctr = contrato.fila
        return _Linea(
            indice=indice,
            linea=linea,
            proide=_entero(ctrpro.get("proide")),
            producto=None,
            ctrpro=ctrpro,
            # R15: almacen y centro del ctrpro o, si no los tiene, del contrato.
            almide=_entero(ctrpro.get("almide") or ctr.get("almide")),
            cenide=_entero(ctrpro.get("cenide") or ctr.get("cenide")),
            ivaide=_entero(ctrpro.get("ivaide")),
        )

    def _sin_vincular(self, indice: int, linea: LineaAlbaranIn) -> _Linea:
        producto = linea.producto or ""
        ctrpro = self._del_contrato.get(producto)
        if ctrpro is None and producto not in self._lista_blanca:
            raise _FalloDeLinea(
                "producto_no_permitido",
                f"El producto '{producto}' no esta en {self._campo_productos}.",
            )
        filas = self._productos.get(_clave(producto), [])
        if not filas or _entero(filas[0][2]):
            raise _FalloDeLinea(
                "producto_no_encontrado",
                f"El producto '{producto}' no existe o esta de baja en la empresa de la obra.",
            )
        # `_resolver_lineas` lo fija antes de validar ninguna sin vincular (R15).
        assert self._cab.almacen_sin_vincular is not None
        if ctrpro is not None:
            # F-007 (R17): naturaleza, cuenta y analitica las pone `completar`
            # desde su plantilla; el IVA es el de la linea del contrato.
            almide, cenide = self._cab.almacen_sin_vincular
            return _Linea(
                indice=indice, linea=linea, proide=int(filas[0][0]), producto=producto,
                ctrpro=None, almide=almide, cenide=cenide, tipmov=_entero(filas[0][3]),
                ivaide=_entero(ctrpro.get("ivaide")), del_contrato=True,
            )
        naturaleza = self._naturalezas[producto]
        if naturaleza == "naturaleza_no_valida":
            raise _FalloDeLinea("naturaleza_no_valida", self._mensaje_naturaleza_no_valida(producto))
        if naturaleza == "analitica_no_resuelta":
            raise _FalloDeLinea(
                "analitica_no_resuelta",
                f"La obra no tiene la cuenta analitica de la naturaleza del producto '{producto}' "
                "en su centro: alta a mano.",
            )
        natide, cueide, caaide = naturaleza
        almide, cenide = self._cab.almacen_sin_vincular
        return _Linea(
            indice=indice,
            linea=linea,
            proide=int(filas[0][0]),
            producto=producto,
            ctrpro=None,
            almide=almide,
            cenide=cenide,
            natide=natide,
            cueide=cueide,
            caaide=caaide,
            tipmov=_entero(filas[0][3]),
        )

    def resolver_iva(self, linea: LineaAlbaranIn) -> tuple[int, float] | None:
        """F-025 R2-R4: el `(ivaide, tasa)` del `iva` pedido, cualquier IVA vigente
        (`con.fecbaj` = 0) de la empresa de la obra; sin `iva`, `None` (R9)."""
        if linea.iva is None:
            return None
        filas = self._ivas.get(_clave(linea.iva), [])
        if not filas or _entero(filas[0][2]):
            raise _FalloDeLinea(
                "iva_no_valido",
                f"El IVA '{linea.iva}' no existe o esta de baja en la empresa de la obra.",
            )
        return int(filas[0][0]), float(filas[0][3] or 0)

    def resolver_partida(self, linea: LineaAlbaranIn) -> int:
        """R14, R14b: la partida entre las IMPUTABLES de la obra (`tip` 1,
        `tipdes` 0, `tipvis` 0/1; no se exige hoja) o 0 sin partida, nunca la
        del `ctrpro` ni la de otra linea."""
        if linea.partida is None:
            return 0
        filas = self._partidas.get(_clave(linea.partida), [])
        imputables = [
            f for f in filas
            if _entero(f[2]) == 1 and not _entero(f[3]) and _entero(f[4]) in (0, 1)
        ]
        if linea.paride is not None:
            if any(int(f[0]) == linea.paride for f in imputables):
                return linea.paride
            raise _FalloDeLinea(
                "paride_no_valido",
                f"La partida {linea.paride} no es una imputable de la obra con el codigo '{linea.partida}'.",
            )
        if not filas:
            raise _FalloDeLinea(
                "partida_no_encontrada", f"La obra no tiene ninguna partida '{linea.partida}'."
            )
        if not imputables:
            raise _FalloDeLinea(
                "partida_no_imputable", f"La partida '{linea.partida}' de la obra no es imputable."
            )
        if len(imputables) > 1:
            raise _FalloDeLinea(
                "partida_ambigua",
                f"Hay {len(imputables)} partidas imputables '{linea.partida}' en la obra: indica paride.",
            )
        return int(imputables[0][0])

    # --- lo que completa las filas de las lineas validas ---------------------------------
    def completar(self, lineas: Sequence[_Linea]) -> None:
        caso, request, s = self._caso, self._request, self._s
        vinculadas = [l for l in lineas if l.vinculada]
        if vinculadas:
            # L7b: `mov` si y solo si `pro.tipmov` = 1 (R19).
            proides = list(dict.fromkeys(l.proide for l in vinculadas))
            _c, filas = caso._leer(request, s.leer_tipmov(proides), muchas=True)
            tipmov = {int(f[0]): _entero(f[1]) for f in filas}
            for linea in vinculadas:
                linea.tipmov = tipmov.get(linea.proide, 0)

        # F-025 R5, R12: plantilla (L8b/L8) solo para la sin vincular sin `iva` y
        # para la del contrato de la proforma (F-007 R17); nunca para vinculadas.
        plantillas: dict[tuple[int, bool], dict[str, Any] | None] = {}
        for linea in lineas:
            if linea.del_contrato or not (linea.vinculada or linea.iva_pedido):
                self._plantilla_de_linea(linea, plantillas)

        # L9 solo con los `ivaide` sin tasa: los pedidos ya la traen de L18.
        sin_tasa = [l for l in lineas if not l.iva_pedido]
        ivaides = list(dict.fromkeys(l.ivaide for l in sin_tasa if l.ivaide))
        tasas: dict[int, float] = {}
        if ivaides:
            _c, filas = caso._leer(request, s.leer_tasas_iva(ivaides), muchas=True)
            tasas = {int(f[0]): float(f[1] or 0) for f in filas}
        for linea in sin_tasa:
            if linea.ivaide and linea.ivaide not in tasas:
                raise ValueError(
                    f"El IVA {linea.ivaide} de la linea {linea.indice} "
                    f"(referencia_linea '{linea.linea.referencia_linea}') no esta en dbo.iva."
                )
            linea.iva = tasas.get(linea.ivaide, 0.0)
        self._avisos_de_contrato(lineas)

    def _plantilla_de_linea(
        self, linea: _Linea, cache: dict[tuple[int, bool], dict[str, Any] | None]
    ) -> None:
        """Sin vincular sin `iva` (H15, M11; F-025 R9): L8b del mismo proveedor
        o, sin ella, L8 con aviso; de ella solo vale el `ivaide`. La del contrato
        (F-007 R17), su naturaleza, cuenta y analitica. Las vinculadas ya no la
        leen (F-025 R12)."""
        def leer(sentencia: tuple[str, list[Any]], clave: tuple[int, bool]) -> dict[str, Any] | None:
            if clave not in cache:
                columnas, filas = self._caso._leer(self._request, sentencia)
                cache[clave] = dict(zip(columnas, filas[0])) if filas else None
            return cache[clave]

        plantilla = leer(
            self._s.leer_plantilla_linea_del_proveedor(linea.proide, self._cab.entide),
            (linea.proide, True),
        )
        if plantilla is None:
            plantilla = leer(self._s.leer_plantilla_linea(linea.proide), (linea.proide, False))
            # F-007 (R17): la del contrato no toma el IVA de la plantilla, asi que
            # no hay IVA de otro proveedor que avisar.
            if plantilla is not None and not linea.del_contrato:
                linea.avisos.append(_aviso(
                    "iva_de_otro_proveedor",
                    f"El producto {linea.producto} no tiene lineas previas de este proveedor: "
                    "IVA de la ultima de otro.",
                ))
        if plantilla is None:
            # F-007 (R17): la del contrato conserva el IVA de su linea de contrato.
            que = (
                "cuenta a 0 e IVA de su linea de contrato" if linea.del_contrato
                else "cuenta e IVA a 0"
            )
            linea.avisos.append(_aviso(
                "producto_sin_historico",
                f"El producto {linea.proide} no tiene lineas previas de albaran: {que}.",
            ))
        linea.plantilla = plantilla
        if linea.del_contrato:
            self._de_la_plantilla_del_contrato(linea)
        else:
            linea.ivaide = _entero((plantilla or {}).get("ivaide"))

    @staticmethod
    def _de_la_plantilla_del_contrato(linea: _Linea) -> None:
        """F-007 (R17, M34; enmienda 1, D1): naturaleza, cuenta y analitica de su
        plantilla de linea (L8b o L8) y el IVA de la linea del contrato, haya o
        no plantilla (F-025 R14: el resto de la fila, de la base fija). Sin
        plantilla, todo a 0 con ese IVA."""
        plantilla = linea.plantilla
        if plantilla is None:
            linea.natide = linea.cueide = linea.caaide = 0
            return
        linea.natide = _entero(plantilla.get("natide"))
        linea.cueide = _entero(plantilla.get("cueide"))
        linea.caaide = _entero(plantilla.get("caaide"))

    def _avisos_de_contrato(self, lineas: Sequence[_Linea]) -> None:
        """R16, R17 y el seguimiento del `ctrpro`, en el orden de las lineas.
        Lo servido se ACUMULA por `ctrpro` dentro del albaran."""
        servido: dict[int, float] = {}
        for linea in lineas:
            ctrpro = linea.ctrpro
            if ctrpro is None:
                continue
            datos = linea.linea
            paride_contrato = _entero(ctrpro.get("paride"))
            propios: list[AvisoAlbaran] = []
            if datos.partida is not None and linea.paride != paride_contrato:
                propios.append(_aviso(
                    "partida_distinta_del_contrato",
                    "La partida pedida no es la de la linea de contrato: se escribe la pedida y "
                    "el contrato no se toca.",
                ))
            if datos.partida is None and paride_contrato:
                propios.append(_aviso(
                    "sin_partida_en_linea_con_partida",
                    "La linea va sin partida y la de contrato tiene partida.",
                ))
            if datos.con_dto:
                # F-018 R12, R13: con `dto`, validar sin pisar (D3).
                propios.extend(_avisos_de_dto(datos, ctrpro))
            # La MISMA regla que decide la fila (opcion C).
            elif not usa_precio_del_contrato(datos.cantidad, datos.precio, ctrpro.get("pre") or 0):
                propios.append(_aviso(
                    "precio_distinto_del_contrato",
                    "El precio no es el de la linea de contrato: se escribe el pedido.",
                ))
            ide = int(ctrpro["ide"])
            servido[ide] = servido.get(ide, 0.0) + datos.cantidad
            pendiente = _r2(ctrpro.get("can")) - _r2(ctrpro.get("canser"))
            if datos.cantidad > 0 and servido[ide] > pendiente + 1e-9:
                propios.append(_aviso(
                    "supera_pendiente",
                    f"Lo servido de la linea de contrato {ide} en este albaran supera lo pendiente.",
                ))
            if datos.cantidad < 0 and _r2(float(ctrpro.get("canser") or 0) + servido[ide]) < 0:
                propios.append(_aviso(
                    "servido_negativo",
                    f"La devolucion deja lo servido de la linea de contrato {ide} en negativo: se admite.",
                ))
            ivaide_contrato = _entero(ctrpro.get("ivaide"))
            if linea.iva_pedido and linea.ivaide != ivaide_contrato:
                # F-025 R7 (D3): informativo; se escribe el pedido.
                propios.append(_aviso(
                    "iva_distinto_del_contrato",
                    f"El IVA pedido ('{datos.iva}') no es el de la linea de contrato (ivaide "
                    f"{ivaide_contrato}): se escribe el pedido y el contrato no se toca.",
                ))
            # F-025 R12: una vinculada ya no trae avisos de plantilla; los suyos son estos.
            linea.avisos.extend(propios)


def _avisos_de_dto(datos: LineaAlbaranIn, ctrpro: Mapping[str, Any]) -> list[AvisoAlbaran]:
    """F-018 R12, R13 (D3): una vinculada con `dto` escribe lo pedido y avisa de
    cada diferencia con el `ctrpro`: el bruto frente a su `tar` (H14) y el
    porcentaje frente a su `dto` (sin dto, 0; no legible, distinto)."""
    avisos: list[AvisoAlbaran] = []
    if not precio_coincide(datos.precio, ctrpro.get("tar") or 0):
        avisos.append(_aviso(
            "precio_distinto_del_contrato",
            "El precio bruto no es el de la linea de contrato (su P.Bruto): se escribe el pedido.",
        ))
    assert datos.dto is not None
    pedido = texto_de_dto(datos.dto)
    texto = ctrpro.get("dto")
    coincide = dto_coincide(datos.dto, texto)
    if coincide is None:
        avisos.append(_aviso(
            "dto_distinto_del_contrato",
            f"El descuento de la linea de contrato ('{str(texto).strip()}') no se puede leer "
            f"como un porcentaje: se escribe el pedido ({pedido}).",
        ))
    elif not coincide:
        avisos.append(_aviso(
            "dto_distinto_del_contrato",
            f"El descuento pedido ({pedido}) no es el de la linea de contrato "
            f"({texto_de_dto(porcentaje_de_dto(texto) or 0)}): se escribe el pedido.",
        ))
    return avisos
