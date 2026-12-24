# progress/mutacion_F-023_medicion/reevaluar.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# F-023 T20 · reevalúa con el arnés, en serie (workers=1), los supervivientes indicados (números 1..62
# del JSON de la campaña de 99616ef). Uso (raíz del worktree): python reevaluar.py 2 3 4 ...
import json, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from harness.alcance import alcance_de_feature
from harness.mutacion import (Centinela, EjecutorPytest, calcular_exclusion, ejecutar_campania, generar_mutantes, _leer)
SUP = [e for e in json.loads(Path("progress/mutacion_F-023.json").read_text(encoding="utf-8"))["evaluados"]
       if e["veredicto"] != "muerto"]
numeros = [int(a) for a in sys.argv[1:]]
mutantes = []
for n in numeros:
    e = SUP[n - 1]
    m = [m for m in generar_mutantes(_leer(Path(e["fichero"])), {e["linea"]}, e["fichero"])
         if m.col == e["col"] and m.mutado == e["mutado"] and m.operador == e["operador"]]
    assert len(m) == 1, (n, e); mutantes.append(m[0])
alcance = alcance_de_feature("F-023", base="dev", rama="feature/F-023-presupuesto-obra", raiz=".")
excluidos = calcular_exclusion(".", alcance.ficheros(), False).excluidos
centinela = Centinela(raiz=".", feature="F-023", modo="serie"); centinela.abrir()
t0 = time.time()
try:
    informe = ejecutar_campania(alcance, EjecutorPytest(raiz=".", excluidos=excluidos), timeout_s=3600, raiz=".",
                                mutantes=mutantes, eco=lambda s: print(s, flush=True), centinela=centinela,
                                timeout_fijado=True, workers=1, seleccion=True)
finally:
    centinela.cerrar()  # sin esto queda `.arnes_cache/mutacion_en_curso.json` y init.sh avisa de una campaña viva
quien = {m: n for n, m in zip(numeros, mutantes)}
print("MUERTOS", informe.muertos, "de", len(informe.mutantes_evaluados))
for nombre in ("supervivientes", "timeouts", "base_rota"):
    lista = getattr(informe, nombre)
    print(nombre.upper(), len(lista), sorted(quien.get(m, -1) for m in lista))
print(f"TIEMPO {time.time() - t0:.0f} s")
