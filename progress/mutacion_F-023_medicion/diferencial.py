# progress/mutacion_F-023_medicion/diferencial.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# F-023 T20 · diferencial original contra mutante (en memoria, sin tocar disco) de los
# supervivientes 1, 10, 20, 27, 31, 36, 39, 51, 52, 57 y 62. Semilla 20261224.
# Uso (raíz del worktree): python <este fichero>
import importlib.util, json, random, sys
from decimal import Decimal as D
from pathlib import Path
sys.path.insert(0, ".")
SUP = [e for e in json.loads(Path("progress/mutacion_F-023.json").read_text(encoding="utf-8"))["evaluados"]
       if e["veredicto"] != "muerto"]
assert len(SUP) == 62
from harness.mutacion import generar_mutantes, aplicar_mutante, _leer

def modulo(fichero, n=None):
    fuente = _leer(Path(fichero))
    if n:
        e = SUP[n - 1]; assert e["fichero"] == fichero
        m = next(m for m in generar_mutantes(fuente, {e["linea"]}, fichero)
                 if m.col == e["col"] and m.mutado == e["mutado"] and m.operador == e["operador"])
        fuente = aplicar_mutante(fuente, m)
    nombre = "copia_" + Path(fichero).stem + (f"_m{n}" if n else "_orig")
    spec = importlib.util.spec_from_loader(nombre, loader=None); mod = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = mod; exec(compile(fuente, nombre, "exec"), mod.__dict__); return mod

def res(f, *a, **k):
    try: return ("ok", repr(f(*a, **k)))
    except Exception as x: return ("exc", type(x).__name__, str(x).split("\n")[0][:200])

r = random.Random(20261224)
def comparar(n, casos, f_orig, f_mut):
    dif = 0; ej = None; ok = exc = 0
    for c in casos:
        a, b = res(f_orig, *c), res(f_mut, *c)
        ok += a[0] == "ok"; exc += a[0] == "exc"
        if a != b:
            dif += 1; ej = ej or (c, a, b)
    print(f"#{n}: {len(casos)} casos ({ok} validos, {exc} con excepcion), {dif} diferencias" + (f"; ej {ej}" if ej else ""))
    return dif

total = 0
# --- #1 compras:62 zip strict ---------------------------------------------------
CO = "application/use_cases/presupuesto_compras.py"
o, m = modulo(CO), modulo(CO, 1)
def lineas_compra(mod):
    k = r.randint(0, 6)
    return [mod.LineaCompra(ide=i, paride=1, canren=r.choice([None, 0.0, r.uniform(-5, 5), round(r.uniform(0, 3), 4)]),
                            factip=r.choice([None, 0, 1, 1, 2]), faccan=r.choice([None, 0.0, r.uniform(0, 3)]),
                            pre=r.choice([None, 0.0, r.uniform(-100, 100)]), can=None, adjctride=0) for i in range(k)]
casos = []
for _ in range(50000):
    st = r.getstate(); lo = lineas_compra(o); r.setstate(st); lm = lineas_compra(m)
    casos.append((lo, lm, r.randint(0, 6)))
dif = 0; ej = None
for lo, lm, decp in casos:
    a, b = res(o.precio_compras, lo, decp), res(m.precio_compras, lm, decp)
    if a != b: dif += 1; ej = ej or (lo, a, b)
print(f"#1: 50000 casos, {dif} diferencias"); total += dif
# --- #27 textos:67 quantize con Decimal(2).scaleb --------------------------------
TX = "application/use_cases/presupuesto_textos.py"
o, m = modulo(TX), modulo(TX, 27)
def valor():
    c = r.random()
    if c < .3: return D(r.randint(-10**9, 10**9)) / D(10) ** r.randint(0, 12)
    if c < .6: return D(repr(r.uniform(-1e6, 1e6)))
    if c < .8: return D(r.randint(-999, 999)) / D(1000) + D(5) / D(10) ** r.randint(3, 8)  # filos de 5
    return D(r.choice(["0", "-0", "0.000", "-0.005", "0.005", "1E+3", "123.4565", "-2.5", "9999999999.9995"]))
casos = [(valor(), r.randint(0, 8)) for _ in range(300000)]
total += comparar(27, casos, o.redondear, m.redondear)
# --- #20 statements:834 suma con exponente / cero con signo -----------------------
ST = "application/use_cases/presupuesto_statements.py"
os_, ms = modulo(ST), modulo(ST, 20)
def pre_final(mod, suma):
    plan = mod.PlanFila(indice=0, paride=None, ide=None, nueva=True, can=D(1), pre=D(0), des=None, haydes=0,
                        can_antes=D(0), pre_antes=D(0))
    orig_des, orig_leer = mod.precio_des, mod.leer_des
    mod.precio_des = lambda registros, decp: suma
    try:
        mod._precio(None, 7, os_.Obra(ide=1, cod="c", res=None, decc=3, decp=2, decmd=2, dncide=0), plan, [])
    finally:
        mod.precio_des = orig_des
    # Lo que sale de `pre` hacia fuera: float() en las sentencias y la comparacion por valor.
    return (float(plan.pre), plan.pre == 0, plan.precio_calculado == suma, plan.avisos)
sumas = [None] + [D(s) for s in ["0", "-0", "0.00", "-0.00", "0E-6", "0E+3", "0.000000"]] + \
        [D(r.randint(-10**6, 10**6)) / D(100) for _ in range(20000)]
total += comparar(20, [(s,) for s in sumas], lambda s: pre_final(os_, s), lambda s: pre_final(ms, s))
# --- Modelos: 10, 51, 52, 57, 62 (y 31, 36, 39 usan la misma cota) --------------
MO = "domain/models/presupuesto_models.py"
mo = modulo(MO)
def peticion(mod, nodos):
    return mod.PresupuestoRequest.model_validate({"database": "ruesma", "usu": "prueba", "empresa": 1,
        "cod_obra": "180501", "ambito": 7, "fase": 0, "referencia_externa": "R", "nodos": nodos})
def resumen(p):  # lo que el resto del codigo lee de la peticion validada
    return [(n.ide, n.codigo, n.padre_ide, n.padre_codigo, n.padre_ref, n.ref,
             [(l.linea, l.es_nueva, l.tipo, l.rendimiento) for l in (n.descomposicion or n.cambios_descomposicion or [])])
            for n in p.nodos]
def nodo_al_azar():
    c = r.random()
    padre = r.choice([{}, {"padre_ide": r.choice([0, -1, 1, 7, "1"])}, {"padre_codigo": r.choice(["", "CD", " CD", "x" * 25])},
                      {"padre_ref": r.choice(["", "a", "b"])}, {"padre_ide": 0, "padre_codigo": ""}])
    base = {"ide": r.choice([0, 1, 13])} if c < .5 else {"codigo": r.choice(["15", ""]), "tipo": "partida", "resumen": "p"}
    if c < .5 and r.random() < .5: base.update(padre)
    if c >= .5: base.update(padre)
    if r.random() < .5: base["ref"] = r.choice(["", "a", "b", None])
    if base.get("ref") is None: base.pop("ref", None)
    lin = {"rendimiento": r.choice([None, 0.0, 1.0])} if r.random() < .5 else {}
    for k in ("linea", "huella", "tipo"):
        if r.random() < .4:
            lin[k] = {"linea": r.choice([0, 1, -1, 2]), "huella": "171f4cd1bf2ea713", "tipo": r.choice([0, 3, 4, 10, 13, 1])}[k]
    lin = {k: v for k, v in lin.items() if v is not None}
    if r.random() < .6:
        base[r.choice(["descomposicion", "cambios_descomposicion"])] = [lin]
    return base
corpus = [[nodo_al_azar() for _ in range(r.randint(1, 3))] for _ in range(40000)]
for n in (10, 51, 52, 57, 62):
    if SUP[n - 1]["fichero"] == MO:
        mm = modulo(MO, n)
        total += comparar(n, [(c,) for c in corpus], lambda c: resumen(peticion(mo, c)), lambda c: resumen(peticion(mm, c)))
print("TOTAL DIFERENCIAS", total)
# --- Cuantas veces el corpus trae el valor que separa original y mutante, y cuantas pasa el modelo ---
from domain.models.presupuesto_models import PresupuestoRequest as PR
traidos = {"padre_codigo ''": 0, "ref ''": 0, "padre_ide 0": 0, "linea 0": 0, "tipo 0": 0}
pasan = dict.fromkeys(traidos, 0)
validos = []
for c in corpus:
    for nd in c:
        lins = nd.get("descomposicion") or nd.get("cambios_descomposicion") or []
        traidos["padre_codigo ''"] += nd.get("padre_codigo") == ""; traidos["ref ''"] += nd.get("ref") == ""
        traidos["padre_ide 0"] += nd.get("padre_ide") == 0
        traidos["linea 0"] += any(l.get("linea") == 0 for l in lins); traidos["tipo 0"] += any(l.get("tipo") == 0 for l in lins)
    try:
        p = peticion(mo, c)
    except Exception:
        continue
    validos.append(p)
    for nd in p.nodos:
        lins = nd.descomposicion or nd.cambios_descomposicion or []
        pasan["padre_codigo ''"] += nd.padre_codigo == ""; pasan["ref ''"] += nd.ref == ""
        pasan["padre_ide 0"] += nd.padre_ide == 0
        pasan["linea 0"] += any(l.linea == 0 for l in lins); pasan["tipo 0"] += any(l.tipo == 0 for l in lins)
print("corpus trae:", traidos); print("pasan el modelo:", pasan, "de", len(validos), "peticiones validas")
# --- #10 statements:471 resolver con padre_codigo, sobre las peticiones validas ---------
ms10 = modulo(ST, 10)
arbol_o = [os_.Nodo(ide=i, padide=p, tip=t, cod=c, pos=128, res="r", unimed="", tex=None, formul="", tipcos=0, ctride=0,
                    caaide=0) for i, p, t, c in [(10, 0, 0, "CD"), (13, 10, 1, "15"), (14, 10, 0, "15")]]
arbol_m = [ms10.Nodo(**n.__dict__) for n in arbol_o]
def resolucion(mod, arbol, p):
    rr = mod.resolver(arbol, p.nodos)
    return ([None if x is None else (x.indice, x.tip, x.codigo, x.ide, x.padre_ide, x.padre_indice) for x in rr.resueltos],
            rr.fallos)
total += comparar(10, [(p,) for p in validos], lambda p: resolucion(os_, arbol_o, p), lambda p: resolucion(ms10, arbol_m, p))
print("TOTAL DIFERENCIAS (con #10)", total)
