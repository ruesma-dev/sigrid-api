# function_app.py
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

import azure.functions as func
import pyodbc
from pydantic import ValidationError

from application.use_cases.add_contract_lines_use_case import AddContractLinesUseCase
from application.use_cases.attach_concepto_grafico_use_case import (
    AttachConceptoGraficoUseCase,
)
from application.use_cases.create_albaran_compra_use_case import CreateAlbaranCompraUseCase
from application.use_cases.create_comparativo_use_case import CreateComparativoUseCase
from application.use_cases.create_direct_albaran_use_case import CreateDirectAlbaranUseCase
from application.use_cases.create_factura_use_case import CreateFacturaUseCase
from application.use_cases.create_partes_reclamacion_use_case import (
    CreatePartesReclamacionUseCase,
)
from application.use_cases.create_proforma_use_case import CreateProformaUseCase
from application.use_cases.create_purchase_albaran_use_case import CreatePurchaseAlbaranUseCase
from application.use_cases.execute_sql_command_use_case import ExecuteSqlCommandUseCase
from application.use_cases.execute_sql_query_use_case import ExecuteSqlQueryUseCase
from application.use_cases.read_document_use_case import ReadDocumentUseCase
from application.use_cases.update_planificacion_use_case import UpdatePlanificacionUseCase
from application.use_cases.update_presupuesto_use_case import UpdatePresupuestoUseCase
from config.settings import Settings, get_settings
from domain.models.albaran_compra_models import (
    AlbaranCompraError,
    AlbaranCompraRequest,
    elegir_modo_albaran,
)
from domain.models.albaran_directo_models import AddDirectAlbaranRequest
from domain.models.albaran_domain_models import AddPurchaseAlbaranRequest
from domain.models.comparativo_models import ComparativoError, ComparativoRequest
from domain.models.concepto_grafico_models import (
    AttachConceptoGraficoRequest,
    ConceptoGraficoError,
)
from domain.models.document_models import BaseNoPermitidaError, DocumentoAmbiguoError
from domain.models.factura_models import FacturaError, FacturaRequest
from domain.models.parte_reclamacion_models import (
    CreatePartesReclamacionRequest,
    ParteReclamacionError,
)
from domain.models.planificacion_models import PlanificacionError, PlanificacionRequest
from domain.models.presupuesto_models import PresupuestoError, PresupuestoRequest
from domain.models.proforma_models import ProformaError, ProformaRequest
from domain.models.proforma_origen_models import ProformaOrigenError
from domain.models.sigrid_domain_models import AddContractLinesRequest
from domain.models.sql_models import (
    DocumentReadRequest,
    QueryTimeoutError,
    SqlReadRequest,
    SqlWriteRequest,
)
from infrastructure.repositories.sql_server_repository import SqlServerRepository
from infrastructure.security.identifier_guard import IdentifierValidationError
from infrastructure.security.sql_query_guard import QueryValidationError
from infrastructure.security.sql_write_guard import WriteValidationError
from interface_adapters.http.http_response_factory import (
    binary_file_response,
    error_response,
    json_response,
    validation_error_response,
)

logger = logging.getLogger(__name__)
app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


@lru_cache(maxsize=1)
def build_dependencies() -> tuple[
    Settings,
    SqlServerRepository,
    ExecuteSqlQueryUseCase,
    ReadDocumentUseCase,
    ExecuteSqlCommandUseCase,
    AddContractLinesUseCase,
    CreatePurchaseAlbaranUseCase,
    CreateAlbaranCompraUseCase,
]:
    settings = get_settings()
    repository = SqlServerRepository(settings)
    sql_use_case = ExecuteSqlQueryUseCase(repository, settings)
    document_use_case = ReadDocumentUseCase(repository, settings)
    command_use_case = ExecuteSqlCommandUseCase(repository, settings)
    contract_lines_use_case = AddContractLinesUseCase(repository, settings)
    albaran_use_case = CreatePurchaseAlbaranUseCase(repository, settings)
    # F-009: modo extendido de sigrid/albaran (el clasico sigue en la posicion 6).
    albaran_compra_use_case = CreateAlbaranCompraUseCase(repository, settings)
    return (
        settings, repository, sql_use_case, document_use_case,
        command_use_case, contract_lines_use_case, albaran_use_case,
        albaran_compra_use_case,
    )


@app.route(route="sql/read", methods=["POST"])
def sql_read(req: func.HttpRequest) -> func.HttpResponse:
    try:
        _, _, sql_use_case, _, _, _, _, _ = build_dependencies()
        body = req.get_json()
        request_model = SqlReadRequest.model_validate(body)
        response_model = sql_use_case.run(request_model)
        return json_response(response_model)
    except QueryTimeoutError as exc:
        # F-013 R12-R14: el servidor cancelo la consulta. Antes de ValueError y de
        # Exception; la traza lleva base y tope, nunca el SQL ni los parametros.
        logger.warning(
            "QueryTimeoutError en sql/read: base=%s tope=%s s", request_model.database, exc.timeout_seconds
        )
        return error_response(
            str(exc),
            status_code=504,
            details={"type": "QueryTimeoutError", "timeout_seconds": exc.timeout_seconds},
        )
    except QueryValidationError as exc:
        logger.warning("QueryValidationError en sql/read: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except ValidationError as exc:
        logger.warning("ValidationError en sql/read: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sql/read: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sql/read")
        return error_response(
            "Error interno ejecutando sql/read.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="sql/write", methods=["POST"])
def sql_write(req: func.HttpRequest) -> func.HttpResponse:
    try:
        _, _, _, _, command_use_case, _, _, _ = build_dependencies()
        body = req.get_json()
        request_model = SqlWriteRequest.model_validate(body)
        response_model = command_use_case.run(request_model)
        return json_response(response_model)
    except WriteValidationError as exc:
        logger.warning("WriteValidationError en sql/write: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except ValidationError as exc:
        logger.warning("ValidationError en sql/write: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sql/write: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sql/write")
        return error_response(
            "Error interno ejecutando sql/write.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="sigrid/contrato-lineas", methods=["POST"])
def sigrid_contrato_lineas(req: func.HttpRequest) -> func.HttpResponse:
    """
    Anade lineas (ctrpro) a un contrato de compra existente, localizado por
    (codigo de contrato + codigo de obra + CIF del proveedor). DRY-RUN por
    defecto (commit=false): no escribe, solo previsualiza filas y totales.
    """
    try:
        _, _, _, _, _, contract_lines_use_case, _, _ = build_dependencies()
        body = req.get_json()
        request_model = AddContractLinesRequest.model_validate(body)
        response_model = contract_lines_use_case.run(request_model)
        return json_response(response_model)
    except ValidationError as exc:
        logger.warning("ValidationError en sigrid/contrato-lineas: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/contrato-lineas: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/contrato-lineas")
        return error_response(
            "Error interno ejecutando sigrid/contrato-lineas.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="sigrid/albaran", methods=["POST"])
def sigrid_albaran(req: func.HttpRequest) -> func.HttpResponse:
    """
    Alta de UN albaran de compra (recepcion, con.tip 14). Dos modos, elegidos
    por las CLAVES del JSON antes de validar nada (F-009 R1):

    - clasico (sin `lineas` ni `referencia_externa`): albaran desde un contrato
      de compra existente, localizado por (codigo de contrato + codigo de obra +
      CIF del proveedor). Crea SOLO las lineas de `lineas_recibidas` (las que
      apuntan al mismo ctrpro se suman en una). Inserta la cabecera (con + dca),
      las lineas (dcapro), la trazabilidad contrato->albaran (ctrprodes) y los
      movimientos de stock (mov), actualiza ctrpro.canser y recalcula los
      estados estser/estfac del contrato. Sin cambios respecto a antes de F-009.
    - extendido (con `lineas` o `referencia_externa`): alta idempotente por
      `referencia_externa` con lineas vinculadas a un contrato y sin vincular,
      con o sin partida y con devoluciones (CreateAlbaranCompraUseCase). La
      cabecera (con + dca) se construye por lista blanca, sin clonar ninguna
      fila: identidad del contrato (o del proveedor por CIF), pago y banco en
      cascada contrato -> ultimo albaran del proveedor (respaldo, opcional) ->
      ficha del proveedor, y el resto calculado o fijo (F-015). Con contrato,
      su retencion (ctrrec) se escribe como UNA dcarec y dca.tot es el neto;
      una retencion que no se sabe calcular es 400 `retencion_no_soportada`.
      Cada linea admite un descuento opcional `dto` (porcentaje 0-100, como
      mucho 2 decimales; 0 o ausente = sin descuento, F-018): `precio` es
      entonces el bruto (dcapro.tar), dcapro.dto el texto de Sigrid ("40%"),
      tot = can*precio*(1-dto/100) redondeado y pre = tot/can (neto, el del mov
      y el PMP); dca.impbru suma los brutos. Una vinculada sin `dto` que casa
      con un ctrpro de dto legible copia su dto y calcula igual que Sigrid. En
      una vinculada con `dto`, cada diferencia con el ctrpro es un aviso
      (precio bruto, `dto_distinto_del_contrato`); la linea de respuesta lleva
      `dto` y `precio_bruto` solo si hay descuento.
      Cada linea admite tambien `iva` opcional (F-025): el CODIGO de un IVA
      (con.cod, tip 23) de la empresa de la obra, que se escribe tal cual en
      dcapro.ivaide; inexistente o de baja es `iva_no_valido`, y en una
      vinculada con otro IVA que su ctrpro, aviso `iva_distinto_del_contrato`.
      Sin `iva`, el de hoy (ctrpro, o la ultima linea del producto). Ninguna
      dcapro copia columnas de otra: se construyen sobre una base fija de sus
      71 columnas.
      Los fallos de negocio son 400 con `details.codigo` (y `details.lineas`
      en `lineas_no_validas`). `lineas_recibidas` junto a esas claves es
      `peticion_mixta`.

    DRY-RUN por defecto (commit=false) en los dos modos: no escribe, solo
    previsualiza. El commit exige ademas SIGRID_ALBARAN_WRITE_ENABLED (R8).
    """
    try:
        deps = build_dependencies()
        settings, albaran_use_case, albaran_compra_use_case = deps[0], deps[6], deps[7]
        body = req.get_json()
        if elegir_modo_albaran(body) == "extendido":
            return _sigrid_albaran_extendido(body, settings, albaran_compra_use_case)
        request_model = AddPurchaseAlbaranRequest.model_validate(body)
        _exigir_escritura_de_albaranes(settings, request_model.commit)
        response_model = albaran_use_case.run(request_model)
        return json_response(response_model)
    except AlbaranCompraError as exc:
        return _respuesta_albaran_compra_error(exc, "sigrid/albaran")
    except ValidationError as exc:
        logger.warning("ValidationError en sigrid/albaran: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/albaran: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/albaran")
        return error_response(
            "Error interno ejecutando sigrid/albaran.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


def _sigrid_albaran_extendido(
    body: Any, settings: Settings, use_case: CreateAlbaranCompraUseCase
) -> func.HttpResponse:
    """Modo extendido de sigrid/albaran (F-009). Su `ValidationError` se traza
    solo con donde y que fallo: `str(exc)` volcaria textos y precios de la
    peticion, y R32 no los quiere en las trazas. La respuesta, la de siempre."""
    try:
        request_model = AlbaranCompraRequest.model_validate(body)
    except ValidationError as exc:
        logger.warning(
            "ValidationError en sigrid/albaran (extendido): %s",
            [(error["loc"], error["type"]) for error in exc.errors()],
        )
        return validation_error_response(exc)
    _exigir_escritura_de_albaranes(settings, request_model.commit)
    return json_response(use_case.run(request_model))


def _exigir_escritura_de_albaranes(settings: Settings, commit: bool) -> None:
    """R8: segunda llave del commit de sigrid/albaran (los dos modos) y de
    sigrid/albaran-directo, despues de validar el modelo y ANTES del caso de
    uso. El dry-run no cambia."""
    if commit and not settings.sigrid_albaran_write_enabled:
        raise AlbaranCompraError(
            "Escritura de albaranes desactivada (SIGRID_ALBARAN_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_albaranes_deshabilitada",
        )


def _respuesta_albaran_compra_error(exc: AlbaranCompraError, ruta: str) -> func.HttpResponse:
    """R9: 400 con `details.codigo` y, en `lineas_no_validas`, `details.lineas`
    con TODAS las que fallan. Se trazan solo los codigos (R32): los mensajes
    pueden citar valores de la peticion."""
    logger.warning(
        "AlbaranCompraError en %s: codigo=%s lineas=%s",
        ruta,
        exc.codigo,
        [(fallo.indice, fallo.codigo) for fallo in exc.lineas],
    )
    details: dict[str, Any] = {"type": type(exc).__name__, "codigo": exc.codigo}
    if exc.lineas:
        details["lineas"] = [fallo.model_dump() for fallo in exc.lineas]
    # F-007 (D5): `hoja_de_varios_contratos` lleva el reparto linea -> contrato.
    reparto = getattr(exc, "reparto", None)
    if reparto:
        details["reparto"] = dict(reparto)
    return error_response(str(exc), status_code=400, details=details)


@app.route(route="sigrid/proforma", methods=["POST"])
def sigrid_proforma(req: func.HttpRequest) -> func.HttpResponse:
    """
    Alta idempotente de UNA proforma DE MES de un subcontratista (F-007): la
    hoja del jefe de obra ya leida y casada por el microservicio `proformas`.
    La API resuelve el contrato (o lo toma de `cod_contrato`), valida las
    lineas contra el, comprueba que la hoja cuadra, calcula lo registrado y,
    si la proforma del mes ya esta en Sigrid con el mismo importe, la devuelve
    `existente` sin escribir. Si no, la da de alta con el nucleo del modo
    extendido de `sigrid/albaran` como albaran de compra (con.tip 14) de la
    serie `PROF<aa>/` y `dca.cla 141`, con `entref` `PROF<MMAA>_<obra>`.

    Con `modo` `origen` (F-016) registra tambien la proforma A ORIGEN: la
    primera de su cadena (`primera_de_cadena`) o la que continua la anterior
    que manda el llamante (`proforma_anterior`, con `linea_anterior` en las
    lineas que continuan). La API registra y valida la cadena; no la busca ni
    la deduce. Sin `modo`, la proforma de mes de F-007 exacta.

    DRY-RUN por defecto (commit=false). El commit exige ademas
    SIGRID_PROFORMA_WRITE_ENABLED (R5) y, a origen,
    SIGRID_PROFORMA_ORIGEN_ENABLED (F-016 R4), comprobadas aqui y en ese orden
    antes del caso de uso. Los fallos de negocio son 400 con `details.codigo`
    (y `details.lineas`, con `candidatos`, o `details.reparto`); el cuerpo
    invalido, 400 de F-012.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        body = req.get_json()
        try:
            request_model = ProformaRequest.model_validate(body)
        except ValidationError as exc:
            # Donde y que fallo, nunca los valores: textos, nombres e importes (R33).
            logger.warning(
                "ValidationError en sigrid/proforma: %s",
                [(error["loc"], error["type"]) for error in exc.errors()],
            )
            return validation_error_response(exc)
        _exigir_escritura_de_proformas(settings, request_model.commit)
        _exigir_escritura_de_proformas_origen(settings, request_model)
        use_case = CreateProformaUseCase(repository, settings)
        return json_response(use_case.run(request_model))
    except AlbaranCompraError as exc:
        return _respuesta_albaran_compra_error(exc, "sigrid/proforma")
    except ValueError as exc:
        logger.warning("ValueError en sigrid/proforma: %s", type(exc).__name__)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/proforma")
        return error_response(
            "Error interno ejecutando sigrid/proforma.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


def _exigir_escritura_de_proformas(settings: Settings, commit: bool) -> None:
    """R5: la llave propia del commit de sigrid/proforma, despues de validar el
    modelo y ANTES del caso de uso. La de albaranes no la abre; el dry-run no
    cambia."""
    if commit and not settings.sigrid_proforma_write_enabled:
        raise ProformaError(
            "Escritura de proformas desactivada (SIGRID_PROFORMA_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_proformas_deshabilitada",
        )


def _exigir_escritura_de_proformas_origen(settings: Settings, request: ProformaRequest) -> None:
    """F-016 R4: la llave propia del commit a origen, DESPUES de la de F-007 (que
    no abre esta, ni esta aquella) y ANTES del caso de uso. Ni el dry-run ni la
    proforma de mes la miran."""
    if request.commit and request.modo == "origen" and not settings.sigrid_proforma_origen_enabled:
        raise ProformaOrigenError(
            "Escritura de proformas a origen desactivada (SIGRID_PROFORMA_ORIGEN_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_proformas_origen_deshabilitada",
        )


@app.route(route="sigrid/factura", methods=["POST"])
def sigrid_factura(req: func.HttpRequest) -> func.HttpResponse:
    """
    Alta de UNA factura de compra FR o FRGG (F-008) en su estado inicial (REC o
    RECGG), SIN contabilidad: escribe `con`, `dcf`, `dcfpro`, `dcfrec`, los
    pagos (`con` 25 + `pag`), `consii`, `dcaprodes`, `log` y las marcas de sus
    albaranes o proformas de origen. El asiento, `regiva` y `regirp` los hace
    «Contabilizar» en el escritorio. La API registra y valida; no deduce: serie,
    modo, a origen, vencimientos, cuentas y analiticas los manda el llamante.

    DRY-RUN por defecto (commit=false). El commit exige SIGRID_FACTURA_WRITE_ENABLED
    (R4), comprobada aqui despues de validar el cuerpo y antes del caso de uso;
    ninguna otra llave la abre. Los fallos de negocio son 400 con
    `details.codigo` (y lo que lleven: `lineas`, cifras); el cuerpo invalido,
    400 «Solicitud invalida.» sin eco de valores.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        body = req.get_json()
        try:
            request_model = FacturaRequest.model_validate(body)
        except ValidationError as exc:
            # Donde y que fallo, nunca los valores (R1, R46).
            logger.warning(
                "ValidationError en sigrid/factura: %s",
                [(error["loc"], error["type"]) for error in exc.errors()],
            )
            return _respuesta_factura_invalida(exc)
        _exigir_escritura_de_facturas(settings, request_model.commit)
        use_case = CreateFacturaUseCase(repository, settings)
        return json_response(use_case.run(request_model))
    except FacturaError as exc:
        return _respuesta_factura_error(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/factura: %s", type(exc).__name__)
        return error_response(str(exc), status_code=400, details={"type": type(exc).__name__})
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/factura")
        return error_response(
            "Error interno ejecutando sigrid/factura.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


def _respuesta_factura_invalida(exc: ValidationError) -> func.HttpResponse:
    """R1: el 400 «Solicitud invalida.» de F-012 SIN eco de valores: de cada error,
    donde (`loc`), que (`type`) y su mensaje (`msg`); nunca `input` ni `ctx`, que
    repetirian CIF, numero, importes o el cuerpo entero (un `model_validator`)."""
    return error_response(
        "Solicitud invalida.",
        status_code=400,
        details={
            "type": type(exc).__name__,
            "validation": [
                {"loc": list(error["loc"]), "type": error["type"], "msg": str(error["msg"])}
                for error in exc.errors()
            ],
        },
    )


def _exigir_escritura_de_facturas(settings: Settings, commit: bool) -> None:
    """R4: la llave propia del commit de sigrid/factura, despues de validar el
    cuerpo y ANTES del caso de uso. Ninguna otra la abre; la previa no la mira."""
    if commit and not settings.sigrid_factura_write_enabled:
        raise FacturaError(
            "Escritura de facturas desactivada (SIGRID_FACTURA_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_facturas_deshabilitada",
        )


def _respuesta_factura_error(exc: FacturaError) -> func.HttpResponse:
    """R44: 400 con `details.codigo` y sus detalles. Se trazan solo los codigos
    (R46): mensajes y detalles pueden citar valores de la peticion."""
    lineas = exc.details.get("lineas", []) if exc.codigo == "lineas_no_validas" else []
    logger.warning(
        "FacturaError en sigrid/factura: codigo=%s lineas=%s",
        exc.codigo,
        [(fallo["indice"], fallo["codigo"]) for fallo in lineas],
    )
    details: dict[str, Any] = {**exc.details, "type": type(exc).__name__, "codigo": exc.codigo}
    return error_response(str(exc), status_code=400, details=details)


@app.route(route="sigrid/comparativo", methods=["POST"])
def sigrid_comparativo(req: func.HttpRequest) -> func.HttpResponse:
    """
    Alta de UN comparativo de ofertas (F-020) con todas sus ofertas: `con` 46 +
    `com` + `comlin` y, por oferta, `con` 12 + `dco` + `dcopro` + `comprv`; para
    las que llegan en REB, la `rac` y el `log ope 5` de «Oferta recibida»; y el
    `log ope 1` de cada `con`. La API registra lo que manda la app (necesidades,
    entes, precios, IVA, descuentos, importes y totales) y valida existencia,
    cuadre y duplicados; no calcula ni elige. No toca la DNC ni lanza firmas.

    DRY-RUN por defecto (commit=false). El commit exige
    SIGRID_COMPARATIVO_WRITE_ENABLED (R4), comprobada aqui despues de validar el
    cuerpo y antes del caso de uso; ninguna otra llave la abre. Los errores de
    dominio son 400 con `details.codigo` (y `lineas`, `ofertas` o
    `diferencias`); el cuerpo invalido, 400 «Solicitud invalida.» sin eco.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        body = req.get_json()
        try:
            request_model = ComparativoRequest.model_validate(body)
        except ValidationError as exc:
            # Donde y que fallo, nunca los valores (R1, R35, R36).
            logger.warning(
                "ValidationError en sigrid/comparativo: %s",
                [(error["loc"], error["type"]) for error in exc.errors()],
            )
            return _respuesta_factura_invalida(exc)
        _exigir_escritura_de_comparativos(settings, request_model.commit)
        use_case = CreateComparativoUseCase(repository, settings)
        return json_response(use_case.run(request_model))
    except ComparativoError as exc:
        return _respuesta_comparativo_error(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/comparativo: %s", type(exc).__name__)
        return error_response(str(exc), status_code=400, details={"type": type(exc).__name__})
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/comparativo")
        return error_response(
            "Error interno ejecutando sigrid/comparativo.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


def _exigir_escritura_de_comparativos(settings: Settings, commit: bool) -> None:
    """R4: la llave propia del commit de sigrid/comparativo, despues de validar el
    cuerpo y ANTES del caso de uso. Ninguna otra la abre; la previa no la mira."""
    if commit and not settings.sigrid_comparativo_write_enabled:
        raise ComparativoError(
            "Escritura de comparativos desactivada (SIGRID_COMPARATIVO_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_comparativos_deshabilitada",
        )


def _respuesta_comparativo_error(exc: ComparativoError) -> func.HttpResponse:
    """R35: 400 con `details.codigo` y sus detalles. Se trazan solo los codigos
    (R36): mensajes y detalles pueden citar valores de la peticion."""
    fallos = [*exc.details.get("lineas", []), *exc.details.get("ofertas", [])]
    logger.warning(
        "ComparativoError en sigrid/comparativo: codigo=%s fallos=%s",
        exc.codigo,
        [(fallo["indice"], fallo["codigo"]) for fallo in fallos],
    )
    details: dict[str, Any] = {**exc.details, "type": type(exc).__name__, "codigo": exc.codigo}
    return error_response(str(exc), status_code=400, details=details)


@app.route(route="sigrid/planificacion", methods=["POST"])
def sigrid_planificacion(req: func.HttpRequest) -> func.HttpResponse:
    """
    Planificacion valorada de la fase 0 (F-026) de UNA obra en UN ambito (COSTE 3
    o VENTA 7): `obrparpre.planif` (el % ACUMULADO de Sigrid) y la cabecera
    `obrfasamb.plafec` / `planif`. Seis operaciones combinables, siempre en este
    orden: mover el bloque, ampliar por delante, mover paquetes (capitulo o
    partidas), alargar y editar el reparto (`porcentaje` o `importe`). La app
    decide el reparto y las fechas; la API valida y registra. No crea la
    planificacion ni filas; no mueve lo no afectado.

    DRY-RUN por defecto (commit=false). El commit exige
    SIGRID_PLANIFICACION_WRITE_ENABLED (R4), comprobada aqui despues de validar
    el cuerpo y antes del caso de uso; ninguna otra llave la abre. Los errores de
    dominio son 400 con `details.codigo` (y `partidas`); el cuerpo invalido, 400
    «Solicitud invalida.» sin eco. Las trazas nunca llevan valores ni textos.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        body = req.get_json()
        try:
            request_model = PlanificacionRequest.model_validate(body)
        except ValidationError as exc:
            # Donde y que fallo, nunca los valores (R1, R27, R28).
            logger.warning(
                "ValidationError en sigrid/planificacion: %s",
                [(error["loc"], error["type"]) for error in exc.errors()],
            )
            return _respuesta_factura_invalida(exc)
        _exigir_escritura_de_planificacion(settings, request_model.commit)
        use_case = UpdatePlanificacionUseCase(repository, settings)
        return json_response(use_case.run(request_model))
    except PlanificacionError as exc:
        return _respuesta_planificacion_error(exc)
    except ValueError as exc:
        # Cuerpo que no es JSON o lectura truncada: el tipo, no el mensaje.
        logger.warning("ValueError en sigrid/planificacion: %s", type(exc).__name__)
        return error_response("Solicitud no procesable.", status_code=400, details={"type": type(exc).__name__})
    except Exception as exc:  # noqa: BLE001  (sin traceback: su mensaje podria citar valores, R28)
        logger.error("Error inesperado en sigrid/planificacion: %s", type(exc).__name__)
        return error_response(
            "Error interno ejecutando sigrid/planificacion.",
            status_code=500,
            details={"type": type(exc).__name__},
        )


def _exigir_escritura_de_planificacion(settings: Settings, commit: bool) -> None:
    """R4: la llave propia del commit de sigrid/planificacion, despues de validar
    el cuerpo y ANTES del caso de uso. Ninguna otra la abre; la previa no la mira."""
    if commit and not settings.sigrid_planificacion_write_enabled:
        raise PlanificacionError(
            "Escritura de la planificacion desactivada (SIGRID_PLANIFICACION_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_planificacion_deshabilitada",
        )


def _respuesta_planificacion_error(exc: PlanificacionError) -> func.HttpResponse:
    """R27: 400 con `details.codigo` y sus detalles (solo cifras y `ide`). Se
    trazan solo los codigos (R28): nunca referencias ni valores de la peticion."""
    logger.warning(
        "PlanificacionError en sigrid/planificacion: codigo=%s fallos=%s",
        exc.codigo,
        [(fallo["lista"], fallo["indice"], fallo["codigo_fallo"]) for fallo in exc.details.get("partidas", [])],
    )
    details: dict[str, Any] = {**exc.details, "type": type(exc).__name__, "codigo": exc.codigo}
    return error_response(str(exc), status_code=400, details=details)


@app.route(route="sigrid/presupuesto", methods=["POST"])
def sigrid_presupuesto(req: func.HttpRequest) -> func.HttpResponse:
    """
    Presupuesto de la fase 0 (F-023) de UNA obra en UN ambito (COSTE 3,
    CERTIFICACION 5 o VENTA 7): el arbol `obrparpar` (comun a todos los
    ambitos), la fila `obrparpre` de cada partida (medicion, precio y, en 5 y 7,
    descomposicion) y, en COSTE, `dncpro.can` al cambiar la medicion. Crea y
    edita; nunca borra, ni mueve nodos, ni toca `planif`, el master o fases > 0.
    La app decide los datos; la API valida y registra la mecanica de Sigrid.

    DRY-RUN por defecto (commit=false). El commit exige
    SIGRID_PRESUPUESTO_WRITE_ENABLED (R4), comprobada aqui despues de validar el
    cuerpo y antes del caso de uso, ademas de SIGRID_DOMAIN_WRITE_ENABLED. Los
    errores de dominio son 400 con `details.codigo` (y `nodos`); el cuerpo
    invalido, 400 «Solicitud invalida.» sin eco. Las trazas nunca llevan textos
    ni importes.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        body = req.get_json()
        try:
            request_model = PresupuestoRequest.model_validate(body)
        except ValidationError as exc:
            # Donde y que fallo, nunca los valores (R39).
            logger.warning(
                "ValidationError en sigrid/presupuesto: %s",
                [(error["loc"], error["type"]) for error in exc.errors()],
            )
            return _respuesta_factura_invalida(exc)
        _exigir_escritura_de_presupuesto(settings, request_model.commit)
        use_case = UpdatePresupuestoUseCase(repository, settings)
        return json_response(use_case.run(request_model))
    except PresupuestoError as exc:
        return _respuesta_presupuesto_error(exc)
    except ValueError as exc:
        # Cuerpo que no es JSON o lectura truncada: el tipo, no el mensaje.
        logger.warning("ValueError en sigrid/presupuesto: %s", type(exc).__name__)
        return error_response("Solicitud no procesable.", status_code=400, details={"type": type(exc).__name__})
    except Exception as exc:  # noqa: BLE001  (sin traceback: su mensaje podria citar valores, R39)
        logger.error("Error inesperado en sigrid/presupuesto: %s", type(exc).__name__)
        return error_response(
            "Error interno ejecutando sigrid/presupuesto.",
            status_code=500,
            details={"type": type(exc).__name__},
        )


def _exigir_escritura_de_presupuesto(settings: Settings, commit: bool) -> None:
    """R4: la llave propia del commit de sigrid/presupuesto, despues de validar el
    cuerpo y ANTES del caso de uso. Ninguna otra la abre; la previa no la mira."""
    if commit and not settings.sigrid_presupuesto_write_enabled:
        raise PresupuestoError(
            "Escritura del presupuesto desactivada (SIGRID_PRESUPUESTO_WRITE_ENABLED=false): "
            "no se ha escrito nada.",
            codigo="escritura_presupuesto_deshabilitada",
        )


def _respuesta_presupuesto_error(exc: PresupuestoError) -> func.HttpResponse:
    """R39: 400 con `details.codigo` y sus `nodos` (indice, `ref` y codigos). Se
    trazan solo los codigos: nunca textos ni valores de la peticion."""
    logger.warning(
        "PresupuestoError en sigrid/presupuesto: codigo=%s fallos=%s",
        exc.codigo,
        [(fallo["indice"], fallo["codigo_fallo"]) for fallo in exc.details.get("nodos", [])],
    )
    details: dict[str, Any] = {**exc.details, "type": type(exc).__name__, "codigo": exc.codigo}
    return error_response(str(exc), status_code=400, details=details)


@app.route(route="sigrid/albaran-directo", methods=["POST"])
def sigrid_albaran_directo(req: func.HttpRequest) -> func.HttpResponse:
    """
    Crea un albaran de compra DIRECTO (no asociado a un contrato). El proveedor
    se resuelve por CIF, la obra por su codigo, y cada linea aporta producto +
    cantidad + precio (almacen/IVA/cuenta se heredan de la ultima dcapro del
    producto, salvo override). Inserta con + dca + dcapro + mov (NO ctrprodes,
    NO toca canser ni estados de contrato). DRY-RUN por defecto.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        use_case = CreateDirectAlbaranUseCase(repository, settings)
        body = req.get_json()
        request_model = AddDirectAlbaranRequest.model_validate(body)
        _exigir_escritura_de_albaranes(settings, request_model.commit)
        response_model = use_case.run(request_model)
        return json_response(response_model)
    except AlbaranCompraError as exc:
        return _respuesta_albaran_compra_error(exc, "sigrid/albaran-directo")
    except ValidationError as exc:
        logger.warning("ValidationError en sigrid/albaran-directo: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/albaran-directo: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/albaran-directo")
        return error_response(
            "Error interno ejecutando sigrid/albaran-directo.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="sigrid/concepto-grafico", methods=["POST"])
def sigrid_concepto_grafico(req: func.HttpRequest) -> func.HttpResponse:
    """
    Adjunta un documento a un concepto de Sigrid: escribe el binario en la base
    DOCUMENTAL, sus metadatos en la de negocio (mismo cod y mismo emp) y el
    enlace con el concepto, todo en UNA transaccion. Es la UNICA via por la que
    se escribe en la base documental: sql/write sigue sin poder nombrarla.

    DRY-RUN por defecto (commit=false): solo lecturas, con credenciales de
    lectura, y preview completo de las tres filas.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        use_case = AttachConceptoGraficoUseCase(repository, settings)
        body = req.get_json()
        request_model = AttachConceptoGraficoRequest.model_validate(body)
        response_model = use_case.run(request_model)
        return json_response(response_model)
    except ConceptoGraficoError as exc:
        logger.warning("ConceptoGraficoError en sigrid/concepto-grafico: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__, "codigo": exc.codigo},
        )
    except pyodbc.IntegrityError as exc:
        # Clave duplicada: la transaccion ya se revirtio entera (el repositorio
        # reintenta y, agotados los reintentos, propaga). El ERP quedo intacto.
        logger.warning("IntegrityError en sigrid/concepto-grafico: %s", exc)
        return error_response(
            "Colision de clave al escribir el grafico: el ERP quedo sin cambios; reintente.",
            status_code=400,
            details={"type": type(exc).__name__, "codigo": "colision_de_clave"},
        )
    except ValidationError as exc:
        logger.warning("ValidationError en sigrid/concepto-grafico: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/concepto-grafico: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/concepto-grafico")
        return error_response(
            "Error interno ejecutando sigrid/concepto-grafico.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="sigrid/partes-reclamacion", methods=["POST"])
def sigrid_partes_reclamacion(req: func.HttpRequest) -> func.HttpResponse:
    """
    Crea EN LOTE partes de reclamacion de Posventa (con.tip 708) de una obra,
    como los crea el escritorio de Sigrid: con + rcp + rcpint + conext (RCPCLI,
    la referencia externa que da la idempotencia) + la fila de alta de log.
    CADA PARTE EN SU PROPIA TRANSACCION: un parte rechazado no tumba el lote y
    la respuesta (200) va parte a parte. No pasa a PTE, ni crea tareas ni correos.

    DRY-RUN por defecto (commit=false): solo lecturas, con credenciales de
    lectura, y preview completo de las cinco filas de cada parte.
    """
    try:
        deps = build_dependencies()
        settings, repository = deps[0], deps[1]
        use_case = CreatePartesReclamacionUseCase(repository, settings)
        body = req.get_json()
        request_model = CreatePartesReclamacionRequest.model_validate(body)
        response_model = use_case.run(request_model)
        return json_response(response_model)
    except ParteReclamacionError as exc:
        logger.warning("ParteReclamacionError en sigrid/partes-reclamacion: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__, "codigo": exc.codigo},
        )
    except ValidationError as exc:
        # Solo donde y que fallo: `str(exc)` vuelca los valores de entrada
        # (descripciones, referencias) y R20 no los quiere en las trazas.
        logger.warning(
            "ValidationError en sigrid/partes-reclamacion: %s",
            [(error["loc"], error["type"]) for error in exc.errors()],
        )
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en sigrid/partes-reclamacion: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en sigrid/partes-reclamacion")
        return error_response(
            "Error interno ejecutando sigrid/partes-reclamacion.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="documents/read", methods=["POST"])
def documents_read(req: func.HttpRequest) -> func.HttpResponse:
    try:
        _, _, _, document_use_case, _, _, _, _ = build_dependencies()
        body = req.get_json()
        request_model = DocumentReadRequest.model_validate(body)
        response_model = document_use_case.run(request_model)
        return binary_file_response(
            content=response_model.content,
            content_type=response_model.content_type,
            file_name=response_model.file_name,
            disposition=request_model.disposition,
        )
    except DocumentoAmbiguoError as exc:
        # Antes que ValueError, del que hereda: la ambiguedad no es «no hay
        # binario» (F-010 R13, decision D3).
        logger.warning("DocumentoAmbiguoError en documents/read: %s", exc)
        return error_response(
            str(exc),
            status_code=409,
            details={"type": "DocumentoAmbiguoError"},
        )
    except BaseNoPermitidaError as exc:
        # Antes que ValueError, del que hereda: mcp-bbdd lee 400 + "ValueError"
        # como «sin binario» y esto es «origen no disponible» (F-011 R8).
        logger.warning("BaseNoPermitidaError en documents/read: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": "BaseNoPermitidaError"},
        )
    except IdentifierValidationError as exc:
        logger.warning("IdentifierValidationError en documents/read: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except ValidationError as exc:
        logger.warning("ValidationError en documents/read: %s", exc)
        return validation_error_response(exc)
    except ValueError as exc:
        logger.warning("ValueError en documents/read: %s", exc)
        return error_response(
            str(exc),
            status_code=400,
            details={"type": type(exc).__name__},
        )
    except Exception as exc:
        logger.exception("Error inesperado en documents/read")
        return error_response(
            "Error interno ejecutando documents/read.",
            status_code=500,
            details={"type": type(exc).__name__, "exception": str(exc)},
        )


@app.route(route="diagnostics/tcp", methods=["GET"])
def diagnostics_tcp(req: func.HttpRequest) -> func.HttpResponse:
    import socket

    host = req.params.get("host") or "192.168.14.238"
    port = int(req.params.get("port") or "49782")
    timeout = float(req.params.get("timeout") or "5")

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return func.HttpResponse(
                body=f'{{"ok": true, "host": "{host}", "port": {port}}}',
                status_code=200,
                mimetype="application/json",
            )
    except Exception as exc:
        return func.HttpResponse(
            body=f'{{"ok": false, "host": "{host}", "port": {port}, "error": "{str(exc)}"}}',
            status_code=500,
            mimetype="application/json",
        )
