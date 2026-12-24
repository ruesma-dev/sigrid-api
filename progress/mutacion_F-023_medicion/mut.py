# progress/mutacion_F-023_medicion/mut.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# Aplica el superviviente N (1..62, orden del JSON) en disco, corre pytest con los argumentos dados y restaura.
# Uso: python mut.py N [args de pytest...]   (desde la raíz del worktree)
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, ".")
from harness.mutacion import generar_mutantes, aplicar_mutante, _leer, _escribir

def supervivientes():
    d = json.loads(Path("progress/mutacion_F-023.json").read_text(encoding="utf-8"))
    return [e for e in d["evaluados"] if e["veredicto"] != "muerto"]

def mutante(e):
    fuente = _leer(Path(e["fichero"]))
    for m in generar_mutantes(fuente, {e["linea"]}, e["fichero"]):
        if m.col == e["col"] and m.mutado == e["mutado"] and m.operador == e["operador"]:
            return m
    raise SystemExit(f"no encuentro el mutante {e}")

if __name__ == "__main__":
    n = int(sys.argv[1]); e = supervivientes()[n - 1]; m = mutante(e)
    ruta = Path(e["fichero"]); original = _leer(ruta)
    print(f"MUTANTE {n}: {m.descripcion()}", flush=True)
    try:
        _escribir(ruta, aplicar_mutante(original, m))
        r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *sys.argv[2:]])
    finally:
        _escribir(ruta, original)
    print(f"EXIT {r.returncode}")
