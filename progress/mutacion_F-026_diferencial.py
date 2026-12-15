# progress/mutacion_F-026_diferencial.py
# ruff: noqa  -- script de medición de la campaña (progress/), no código del producto
"""F-026 T17 · diferencial original contra mutante de los siete supervivientes
declarados equivalentes (4, 6, 7, 8, 12, 24 y 25 de la campaña de `aec1f94`).

Uso, desde la raíz: `.venv/Scripts/python progress/mutacion_F-026_diferencial.py 46` y, aparte,
`... 7 8 12 24 25`
(así se midió: cada sección consume la semilla de las anteriores). Carga cada mutante EN MEMORIA, sin tocar el
disco, y compara resultado o excepción (tipo, mensaje y código) caso a caso.
Semilla fija 20261215: los números de `progress/mutacion_F-026.md` salen igual.
"""
import importlib.util, json, random, subprocess, sys
from decimal import Decimal
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RAIZ))
_ESTADO = subprocess.run(["git", "-C", str(RAIZ), "show", "31e0268:progress/mutacion_F-026.json"],
                         capture_output=True, encoding="utf8", check=True).stdout
SUP = [e for e in json.loads(_ESTADO)["evaluados"] if e["veredicto"] != "muerto"]
assert len(SUP) == 25
D = Decimal
def modulo(fichero, e=None):
    fuente = (RAIZ / fichero).read_text(encoding="utf8").split("\n")
    if e:
        l = fuente[e["linea"] - 1]; assert l.strip() == e["original"]
        fuente[e["linea"] - 1] = l[: len(l) - len(l.lstrip())] + e["mutado"]
    nombre = "copia_" + Path(fichero).stem + (str(e["linea"]) if e else "_orig")
    spec = importlib.util.spec_from_loader(nombre, loader=None); m = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = m; exec(compile("\n".join(fuente), nombre, "exec"), m.__dict__); return m
def res(f, *a, **k):
    try: return ("ok", repr(f(*a, **k)))
    except Exception as x: return ("exc", type(x).__name__, str(x), getattr(x, "codigo", None))
ST = "application/use_cases/planificacion_statements.py"; MO = "domain/models/planificacion_models.py"
r = random.Random(20261215)
from domain.models.planificacion_models import MesIn, PlanificacionRequest, PartidaRefIn
o = modulo(ST)
def mes(): return r.randint(2024, 2029) * 100 + r.randint(1, 12)
def cadena(n):
    c = r.random()
    if c < .1: return None
    if c < .15: return ""
    return "|".join(r.choice(["0", "0", "0", "0.5", "1", "", "-0.2", "0.25"]) for _ in range(r.randint(1, n)))
def informe(n, casos, dif, extra=""): print(f"mutante {n}: {casos} casos, {dif} diferencias {extra}", flush=True)

SECC = set(sys.argv[1:])
if '46' in SECC:
    # 4 y 6 · resolver con peticiones validadas
    COD = ["1", "2", "11.01", "x", "None", "0"]
    def arbol():
        ids = list(range(0, 9)); r.shuffle(ids)
        return [(i, r.choice([0, 1, 2, 3]), r.choice([0, 1]), r.choice(COD)) for i in ids]
    def ref(): return {"partida": r.randint(1, 10)} if r.random() < .5 else {"codigo": r.choice(COD)}
    def pet():
        paq = []
        for _ in range(r.randint(0, 3)):
            c = r.random()
            p = {"capitulo": r.randint(1, 10)} if c < .4 else {"codigo_capitulo": r.choice(COD)} if c < .8 else {"partidas": [ref() for _ in range(2)]}
            paq.append({**p, "nuevo_inicio": mes()})
        return PlanificacionRequest.model_validate({"database": "r", "usu": "u", "empresa": 1, "cod_obra": "1", "ambito": 3, "cabecera": {"fin": 202612},
            "unidad": "porcentaje", "partidas": [{**ref(), "meses": []} for _ in range(r.randint(0, 4))], "paquetes": paq})
    for n in (4, 6):
        m = modulo(ST, SUP[n - 1]); dif = 0; N = 30000; con = 0
        for _ in range(N):
            a = arbol(); conf = [x[0] for x in a if r.random() < .8]; q = pet()
            def corre(k): return k.resolver([k.Nodo(*x) for x in a], {i: k.Fila(i * 10, i, 1.0, 1.0, None) for i in conf}, q)
            x, y = res(corre, o), res(corre, m); dif += x != y; con += "codigo_fallo" in str(x)
        informe(n, N, dif, f"({con} con fallos de resolución)")


# 7 · plan_de_cabecera, tambien con meses imposibles (0, negativos) que el modelo rechaza
from types import SimpleNamespace as NS
m = modulo(ST, SUP[6]); dif = 0; N = 100000 if '7' in SECC else 0; sin = mov = exc = fuera = 0; dentro_dif = []
for _ in range(N):
    n = r.randint(1, 14); plafec = mes() * 100 + r.randint(1, 28)
    cad = {i: cadena(n) for i in range(1, r.randint(2, 7))}
    paq = [(i, r.choice([0, -1, 12]) if r.random() < .01 else mes(), r.sample(list(cad), r.randint(0, len(cad)))) for i in range(r.randint(0, 3))]
    ini = r.choice([None, None, NS(modo="mover", mes=mes()), NS(modo="ampliar", mes=mes())])
    ed = [tuple(sorted((mes(), mes()))) for _ in range(r.randint(0, 2))]
    fin = r.choice([None, mes()]); fe = r.sample(list(cad), r.randint(0, len(cad)))
    def corre(k): return k.plan_de_cabecera(k.Cabecera(1, 1, 0, plafec, n), ini, fin, ed, paq, cad, filas_editadas=fe)
    x, y = res(corre, o), res(corre, m); dif += x != y
    if x != y:
        dentro_dif.append(not any(p[1] < 200001 for p in paq))
        if len(dentro_dif) < 3: print('EJ', paq, cad, ini, ed, fin, fe, n, plafec, '\n  O', str(x)[:300], '\n  M', str(y)[:300])
    fuera += any(p[1] < 200001 for p in paq)
    sin += "paquete_sin_reparto" in str(x); mov += "paquete_movido" in str(x); exc += x[0] == "exc"
if N: informe(7, N, dif, f"({fuera} con nuevo_inicio fuera de dominio, {sin} sin reparto, {mov} con paquete movido, {exc} con excepción; diferencias dentro del dominio: {sum(dentro_dif)}, fuera: {len(dentro_dif) - sum(dentro_dif)})")

# 8 · _redondear
m = modulo(ST, SUP[7]); dif = 0; N = 300000 if "8" in SECC else 0
for _ in range(N):
    v = D(r.randint(-10**r.randint(1, 20), 10**r.randint(1, 20))).scaleb(-r.randint(0, 22)); d = r.randint(-3, 9)
    x, y = res(o._redondear, v, d), res(m._redondear, v, d); dif += x != y
informe(8, N, dif)

# 12 · avisos_de_reparto con importe
m = modulo(ST, SUP[11]); dif = 0; N = 60000 if "12" in SECC else 0; red = 0
for _ in range(N):
    n = r.randint(1, 12); total = D(r.randint(-10**10, 10**10)) / 100; k = r.randint(0, n)
    pos = sorted(r.sample(range(n), k)); ms = []; resto = float(total)
    for j, p in enumerate(pos):
        v = round(resto if j == k - 1 and r.random() < .7 else r.uniform(-1, 1) * abs(float(total)), 2); resto = round(resto - v, 2)
        ms.append(MesIn(mes=o.mes_de_posicion(p + 1, 20260401), valor=v))
    def corre(q):
        rep = q.acumulados(ms, "importe", n, 20260401, total); t = q.texto_planif(rep.acumulados, rep.primera, rep.ultima, n, rep.dentro)
        return q.avisos_de_reparto(7, ms, rep, t, 20260401, "importe", total)
    x, y = res(corre, o), res(corre, m); dif += x != y; red += "redondeo_de_planif" in str(x)
informe(12, N, dif, f"({red} con aviso de redondeo)")

# 24 y 25 · la validacion de la peticion, valida y no valida
om = modulo(MO)
def cab():
    c = r.random()
    if c < .25: return None
    d = {}
    if r.random() < .6: d["inicio"] = r.choice([None, {"modo": "mover", "mes": mes()}, {"modo": "ampliar", "mes": r.choice([0, 202613, 200001])}])
    if r.random() < .6: d["fin"] = r.choice([None, 0, -1, mes(), 200001, 210012, 199912, "202605", False, 0.0])
    return d
for n in (24, 25):
    m = modulo(MO, SUP[n - 1]); dif = 0; N = 100000 if str(n) in SECC else 0; ok = 0
    for _ in range(N):
        d = {"database": "r", "usu": "u", "empresa": 1, "cod_obra": "1", "ambito": 3, "cabecera": cab()}
        if r.random() < .3: d["paquetes"] = [{"capitulo": 1, "nuevo_inicio": 202605}]
        if r.random() < .3: d.update(partidas=[{"partida": 1, "meses": []}], unidad="porcentaje")
        def corre(k):
            try: return ("ok", k.PlanificacionRequest.model_validate(d).model_dump())
            except Exception as x: return ("exc", [(e["loc"], e["type"], e["msg"]) for e in x.errors()])
        x, y = corre(om), corre(m); dif += x != y; ok += x[0] == "ok"
    informe(n, N, dif, f"({ok} válidas)")
