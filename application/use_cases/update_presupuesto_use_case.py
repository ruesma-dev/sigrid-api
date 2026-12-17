# application/use_cases/update_presupuesto_use_case.py
"""
Caso de uso de `POST /api/sigrid/presupuesto` (F-023): el presupuesto de la
fase 0 de una obra en un ambito de trabajo (3 COSTE, 5 CERTIFICACION o 7
VENTA): arbol `obrparpar`, filas `obrparpre` y, en COSTE, `dncpro.can`.

Orden de design §6: tope de nodos (R7) → descomposicion en COSTE (R5) → llaves
del commit (R4) → `usu` (R6) → obra y cabeceras (R8) → arbol, filas, compras,
ambitos y naturalezas → plan con todos los fallos (R9-R30) → tope de filas con
`commit` (R7) → previa, `sin_cambios` o transaccion (R32-R37).

La app decide los datos de negocio; aqui se valida y se registra la mecanica de
Sigrid. Toda la aritmetica es de los modulos puros (`presupuesto_statements`,
`presupuesto_textos`, `presupuesto_compras`); aqui se lee, se orquesta y se
escribe.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any

from application.use_cases.presupuesto_compras import LineaCompra, linea_de
from application.use_cases.presupuesto_statements import (
    TIP_PARTIDA,
    Lectura,
    Obra,
    Plan,
    PresupuestoStatements,
    exigir_tope_de_filas,
    exigir_tope_de_nodos,
    fila_de,
    naturalezas_pedidas,
    nodo_de_fila,
    nodos_editados,
    obra_unica,
    partidas_a_leer,
    planificar,
    resolver,
    validar_cabecera,
)
from application.use_cases.presupuesto_textos import clave_naturaleza
from domain.models.presupuesto_models import PresupuestoError, PresupuestoRequest
from domain.models.sql_models import SqlReadRequest

logger = logging.getLogger(__name__)

ENDPOINT = "sigrid/presupuesto"
Lector = Callable[[tuple[str, list[Any]]], list[tuple[Any, ...]]]
#: LE4: paginas del arbol (PR14: hasta 26.812 nodos por obra).
PAGINA_ARBOL = 5000
#: LE5-LE8: como mucho tantos valores en un `IN (...)`.
BLOQUE_DE_LECTURA = 1000


def _ahora_utc() -> datetime:
    return datetime.now(UTC)


def _unicos(valores: Sequence[Any]) -> list[Any]:
    return list(dict.fromkeys(valores))


def _trozos(valores: Sequence[Any]) -> list[list[Any]]:
    return [list(valores[i:i + BLOQUE_DE_LECTURA]) for i in range(0, len(valores), BLOQUE_DE_LECTURA)]


def leer_arbol(leer: Lector, cs: PresupuestoStatements, obride: int, pagina: int, *, bloqueo: bool = False) -> list[Any]:
    """LE4 paginado por `ide`."""
    nodos: list[Any] = []
    desde = 0
    while True:
        filas = leer(cs.arbol(obride, desde=desde, pagina=pagina, bloqueo=bloqueo))
        nodos += [nodo_de_fila(f) for f in filas]
        if len(filas) < pagina:
            return nodos
        desde = int(filas[-1][0])


def leer_todo(
    leer: Lector, cs: PresupuestoStatements, request: PresupuestoRequest, obra: Obra, pagina: int, *,
    bloqueo: bool = False, ambitos: dict[int, list[int]] | None = None,
    naturalezas: dict[str, tuple[str, str]] | None = None,
) -> Lectura:
    """LE3-LE8 (o sus EE con `UPDLOCK, HOLDLOCK`). Dentro de la transaccion,
    los ambitos de cada nodo y las naturalezas se reutilizan de la previa."""
    abiertos = validar_cabecera(leer(cs.cabeceras(obra.ide, bloqueo=bloqueo)), request.ambito)
    arbol = leer_arbol(leer, cs, obra.ide, pagina, bloqueo=bloqueo)
    resolucion = resolver(arbol, request.nodos)
    partidas = partidas_a_leer(resolucion)
    filas = {}
    compras: dict[int, list[LineaCompra]] = {}
    for trozo in _trozos(partidas):
        for f in leer(cs.filas(obra.ide, request.ambito, trozo, bloqueo=bloqueo)):
            fila = fila_de(f)
            filas[fila.paride] = fila
        if request.ambito == 3 and obra.dncide:
            for f in leer(cs.compras(obra.dncide, trozo, bloqueo=bloqueo)):
                linea = linea_de(f)
                compras.setdefault(linea.paride, []).append(linea)
    if ambitos is None:
        ambitos = {}
        for trozo in _trozos(nodos_editados(resolucion)):
            for paride, amb in leer(cs.ambitos(obra.ide, trozo)):
                ambitos.setdefault(int(paride), []).append(int(amb))
    if naturalezas is None:
        naturalezas = {}
        for trozo in _trozos(naturalezas_pedidas(request.nodos)):
            encontradas: dict[str, list[tuple[str, str]]] = {}
            for cod, res in leer(cs.naturalezas(trozo)):
                encontradas.setdefault(clave_naturaleza(str(cod)), []).append((str(cod).rstrip(), str(res or "")))
            # R25: ninguna o varias es `naturaleza_no_encontrada` (no entra aqui).
            naturalezas.update({c: v[0] for c, v in encontradas.items() if len(v) == 1})
    return Lectura(abiertos=abiertos, arbol=arbol, filas=filas, compras=compras, ambitos=ambitos,
                   naturalezas=naturalezas)


def respuesta(
    request: PresupuestoRequest, obra: Obra, plan: Plan, *, estado: str, ides: dict[int, int] | None = None,
    duracion_ms: float | None = None,
) -> dict[str, Any]:
    """R38: la respuesta, igual en previa, `sin_cambios` y escritura. `ides`:
    indice de la peticion -> `ide` del nodo creado (solo tras escribir)."""
    ides = ides or {}
    nodos = []
    for resuelto in plan.resueltos:
        assert resuelto is not None
        i = resuelto.indice
        nuevo = plan.nuevos.get(i)
        fila = plan.filas.get(i)
        padre_ide = resuelto.padre_ide
        if nuevo is not None and nuevo.padre_indice is not None:
            padre_ide = ides.get(nuevo.padre_indice)
        nodos.append({
            "indice": i, "ref": resuelto.entrada.ref, "tipo": "partida" if resuelto.tip == TIP_PARTIDA else "capitulo",
            "codigo": resuelto.codigo, "ide": resuelto.ide if nuevo is None else ides.get(i),
            "padre_ide": padre_ide,
            "nodo": "creado" if nuevo else ("editado" if i in plan.ediciones else "existente"),
            "campos_nodo": list(plan.ediciones[i].campos) if i in plan.ediciones else [],
            "heredado": dict(nuevo.heredado) if nuevo else None,
            "fila": None if fila is None else ("creada" if fila.nueva else
                                               ("actualizada" if fila.cambia else "sin_cambios")),
            "filas_vacias": list(plan.vacias) if nuevo and nuevo.tip == TIP_PARTIDA else [],
            "campos": list(fila.campos) if fila else [],
            "precio_calculado": None if fila is None or fila.precio_calculado is None else float(fila.precio_calculado),
            "lineas": fila.lineas if fila else None,
        })
    filas = list(plan.filas.values())
    committed = estado == "actualizado"
    return {
        "ok": True, "estado": estado, "committed": committed, "dry_run": not committed,
        "obra": {"cod": obra.cod, "ide": obra.ide}, "ambito": request.ambito, "fase": request.fase,
        "referencia_externa": request.referencia_externa, "nodos": nodos,
        "resumen": {
            "nodos_creados": len(plan.nuevos), "nodos_editados": len(plan.ediciones),
            "filas_creadas": sum(f.nueva for f in filas),
            "filas_actualizadas": sum(f.cambia and not f.nueva for f in filas),
            "filas_vacias": plan.partidas_nuevas * len(plan.vacias),
            "lineas_compras": sum(len(f.compras) for f in filas),
            "filas_a_escribir": plan.filas_a_escribir, "duracion_transaccion_ms": duracion_ms,
        },
        "avisos": plan.avisos,
    }


class UpdatePresupuestoUseCase:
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
    # Orquestacion y traza (R39)
    # ------------------------------------------------------------------ #
    def run(self, request: PresupuestoRequest) -> dict[str, Any]:
        """Una traza por peticion: obra, `usu`, ambito, recuentos, `commit`,
        estado, codigos, duraciones y sentencias. NUNCA textos, comentarios,
        importes ni descomposiciones."""
        arranque = self._reloj()
        traza: dict[str, Any] = {
            "endpoint": ENDPOINT, "database": request.database, "obra": request.cod_obra, "usu": request.usu,
            "ambito": request.ambito, "commit": request.commit, "nodos": len(request.nodos),
            "duracion_transaccion_ms": None, "duracion_trabajo_ms": None, "sentencias": None,
        }
        try:
            resultado = self._ejecutar(request, traza, arranque)
        except PresupuestoError as exc:
            traza.update(resultado="error", codigo=exc.codigo,
                         codigos=_unicos([f["codigo_fallo"] for f in exc.details.get("nodos", [])]))
            self._trazar(traza, arranque)
            raise
        except Exception as exc:
            # El tipo y no el mensaje: puede citar valores de la peticion.
            traza.update(resultado="excepcion", codigo=type(exc).__name__, codigos=[])
            self._trazar(traza, arranque)
            raise
        resumen = resultado["resumen"]
        traza.update(
            resultado="ok", estado=resultado["estado"], nodos_creados=resumen["nodos_creados"],
            nodos_editados=resumen["nodos_editados"], filas_a_escribir=resumen["filas_a_escribir"],
            codigos=_unicos([aviso["codigo"] for aviso in resultado["avisos"]]),
        )
        self._trazar(traza, arranque)
        return resultado

    def _trazar(self, traza: dict[str, Any], arranque: float) -> None:
        traza["duracion_ms"] = round((self._reloj() - arranque) * 1000, 1)
        logger.info(json.dumps(traza, ensure_ascii=False, default=str))

    def _ejecutar(self, request: PresupuestoRequest, traza: dict[str, Any], arranque: float) -> dict[str, Any]:
        settings = self._settings
        exigir_tope_de_nodos(len(request.nodos), settings.sigrid_presupuesto_max_nodos)
        self._exigir_descomposicion_fuera_de_coste(request)
        self._exigir_llaves(request)
        cs = PresupuestoStatements(database=request.database)
        leer = self._lector(request)
        if not leer(cs.usuario(request.usu)):
            raise PresupuestoError("El usuario no existe en dbo.usu.", codigo="usuario_no_valido")
        obra = obra_unica(leer(cs.obra(request.empresa, request.cod_obra)))
        lectura = leer_todo(leer, cs, request, obra, self._pagina())
        plan = planificar(request.nodos, request.ambito, lectura, obra)
        exigir_tope_de_filas(plan.filas_a_escribir, settings.sigrid_presupuesto_max_filas_commit,
                             commit=request.commit)
        if not plan.cambia:
            return respuesta(request, obra, plan, estado="sin_cambios")
        if request.commit:
            return self._escribir(request, obra, lectura, cs, traza, arranque)
        return respuesta(request, obra, plan, estado="previsto")

    def _pagina(self) -> int:
        return min(PAGINA_ARBOL, int(self._settings.max_allowed_rows))

    # ------------------------------------------------------------------ #
    # Guardas sin leer la base (R5, R4)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _exigir_descomposicion_fuera_de_coste(request: PresupuestoRequest) -> None:
        """R5 (D20 c): en COSTE la descomposicion es la planificacion de compras (F-031)."""
        if request.ambito == 3 and any(
                n.descomposicion is not None or n.cambios_descomposicion is not None for n in request.nodos):
            raise PresupuestoError(
                "En COSTE la descomposicion es la planificacion de compras: no se escribe por aqui.",
                codigo="descomposicion_de_coste_no_disponible",
            )

    def _exigir_llaves(self, request: PresupuestoRequest) -> None:
        """R4: con `commit`, todas las llaves y la base en la lista de escritura."""
        if not request.commit:
            return
        settings = self._settings
        if not (
            settings.sigrid_presupuesto_write_enabled
            and settings.sigrid_domain_write_enabled
            and settings.sql_server_write_username
            and settings.sql_server_write_password
        ):
            raise PresupuestoError(
                "Escritura del presupuesto desactivada: hacen falta SIGRID_PRESUPUESTO_WRITE_ENABLED, "
                "SIGRID_DOMAIN_WRITE_ENABLED y credenciales de escritura.",
                codigo="escritura_presupuesto_deshabilitada",
            )
        if request.database not in settings.allowed_write_databases:
            raise PresupuestoError(
                "La base no esta permitida para escritura (ALLOWED_WRITE_DATABASES).",
                codigo="base_de_datos_no_permitida",
            )

    # ------------------------------------------------------------------ #
    # Lecturas (credenciales de lectura)
    # ------------------------------------------------------------------ #
    def _lector(self, request: PresupuestoRequest) -> Lector:
        def leer(sentencia: tuple[str, list[Any]]) -> list[tuple[Any, ...]]:
            sql, params = sentencia
            _columnas, filas, truncado = self._repo.execute_read_query(
                SqlReadRequest.model_construct(
                    database=request.database, sql=sql, parameters=params,
                    max_rows=self._settings.max_allowed_rows,
                )
            )
            if truncado:
                raise ValueError("Una lectura llego truncada: no se registra.")
            return [tuple(fila) for fila in filas]

        return leer

    # ------------------------------------------------------------------ #
    # Transaccion (R32-R37): T16
    # ------------------------------------------------------------------ #
    def _escribir(
        self, request: PresupuestoRequest, obra: Obra, lectura: Lectura, cs: PresupuestoStatements,
        traza: dict[str, Any], arranque: float,
    ) -> dict[str, Any]:
        raise NotImplementedError("La transaccion es T16.")


__all__ = ["UpdatePresupuestoUseCase", "leer_todo", "respuesta"]
