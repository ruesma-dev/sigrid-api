# progress/mutacion_F-023_medicion/diferencial20.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# F-023 T20 · #20 (statements:834) de punta a punta: `_precio` de una fila nueva con el `des` real
# (precio_des sin parchear), original contra mutante. Semilla 20261224.
import random, sys
from decimal import Decimal as D
sys.path.insert(0, ".")
exec(open(sys.argv[1], encoding="utf-8").read().split("total = 0")[0])  # modulo(), res(), SUP del diferencial
from application.use_cases.presupuesto_textos import Registro, texto_des
ST = "application/use_cases/presupuesto_statements.py"
o, m = modulo(ST), modulo(ST, 20)
r = random.Random(20261224)
def reg(c):
    return Registro("~D|" + "|".join(c.get(n, "") for n in range(1, 37)) + "|")
def des_al_azar():
    filas = []
    for _ in range(r.randint(1, 5)):
        c = {3: r.choice(["0", "-0", "0.00", "-0.00", "", "5", "-5", "2.5", "-2.5", "0.004", "-0.004", "0.005", "-0.005",
                          f"{r.uniform(-50, 50):.3f}"]),
             14: r.choice(["1", "0", "-0", "0.5", "-1", "2x0.5", "0x3", "-1x-1", f"{r.uniform(-3, 3):.4f}"]),
             16: r.choice(["10", "8", ""]), 36: "0"}
        filas.append(reg(c))
    return texto_des(filas)
def salida(mod, des, decp):
    plan = mod.PlanFila(indice=0, paride=None, ide=None, nueva=True, can=D(1), pre=D(0), des=des, haydes=1,
                        can_antes=D(0), pre_antes=D(0))
    mod._precio(None, 7, mod.Obra(ide=1, cod="c", res=None, decc=3, decp=decp, decmd=2, dncide=0), plan, [])
    return (repr(float(plan.pre)), str(plan.pre) if plan.pre != 0 else "cero", plan.precio_calculado, plan.avisos)
casos = [(des_al_azar(), r.randint(0, 4)) for _ in range(200000)]
dif = ceros = negcero = 0
for des, decp in casos:
    a, b = res(salida, o, des, decp), res(salida, m, des, decp)
    suma = o.precio_des(o.leer_des(des), decp)
    ceros += suma is not None and suma == 0; negcero += suma is not None and suma == 0 and suma.is_signed()
    dif += a != b
print(f"#20 punta a punta: {len(casos)} casos, {ceros} con suma 0, {negcero} con suma -0, {dif} diferencias")
