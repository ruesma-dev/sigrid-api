# progress/mutacion_F-023_medicion/canarios.py
# ruff: noqa  -- script de medición de F-023 T20 (progress/), no código del producto
# Instala (o retira) los canarios de F-023 T20 en el worktree. Uso: python canarios.py poner|quitar
import shutil, sys
from pathlib import Path
SP = Path(__file__).parent
C = '__import__("canario_f023").'
ST, TX, UC, CO, MO = ("application/use_cases/presupuesto_statements.py", "application/use_cases/presupuesto_textos.py",
                      "application/use_cases/update_presupuesto_use_case.py", "application/use_cases/presupuesto_compras.py",
                      "domain/models/presupuesto_models.py")
SITIOS = [  # (n, fichero, linea, original, canario)
    (1, CO, 62, "zip(lineas, factores, strict=True)", f"zip(lineas, {C}l(1, lineas, factores), strict=True)"),
    (6, ST, 381, "return self.ide is None", f"return {C}v(6, self.ide) is None"),
    (8, ST, 428, "if existente is None:", f"if {C}v(8, existente) is None:"),
    (9, ST, 437, "if padre is None:", f"if {C}v(9, padre) is None:"),
    (10, ST, 471, "if entrada.padre_codigo is not None:", f"if {C}v(10, entrada.padre_codigo) is not None:"),
    (11, ST, 515, "if resuelto is None:", f"if {C}v(11, resuelto) is None:"),
    (12, ST, 590, "assert resuelto is not None", f"assert {C}v(12, resuelto) is not None"),
    (15, ST, 719, "can_antes: Decimal = Decimal(0)", f"can_antes: Decimal = field(default_factory={C}defecto(15, True))"),
    (150, ST, 720, "pre_antes: Decimal = Decimal(0)", f"pre_antes: Decimal = field(default_factory={C}defecto(150, False))"),
    (20, ST, 834, "plan.pre = suma if suma is not None", f"plan.pre = suma if {C}cuenta(20, suma) is not None"),
    (22, ST, 1038, "if r is not None and r.ide", f"if {C}v(22, r) is not None and r.ide"),
    (23, ST, 1043, "r.ide is not None and cambios_de_nodo(r)", f"{C}v(23, r.ide) is not None and cambios_de_nodo(r)"),
    (25, ST, 1070, "if resultado.plan is not None:", f"if {C}v(25, resultado.plan) is not None:"),
    (31, TX, 244, 'tipo = "" if linea.tipo is None', f'tipo = "" if {C}v(31, linea.tipo) is None'),
    (36, TX, 325, "if linea.linea is None:", f"if {C}v(36, linea.linea) is None:"),
    (39, TX, 348, "if linea.linea is None]", f"if {C}v(39, linea.linea) is None]"),
    (41, UC, 146, "if nuevo is not None and", f"if {C}v(41, nuevo) is not None and"),
    (42, UC, 159, "None if fila is None or", f"None if {C}v(42, fila) is None or"),
    (46, UC, 588, "dict(zip(columnas, f, strict=True))", f"dict(zip(columnas, {C}l(46, columnas, f), strict=True))"),
    (51, MO, 182, "if self.linea is None and self.rendimiento", f"if {C}v(51, self.linea) is None and self.rendimiento"),
    (52, MO, 188, "return self.linea is None", f"return {C}v(52, self.linea) is None"),
    (57, MO, 242, "any(p is not None for p in padres)", f"any({C}v(57, p) is not None for p in padres)"),
    (62, MO, 303, "if nodo.ref is not None]", f"if {C}v(62, nodo.ref) is not None]"),
]
def cambiar(poner):
    porf = {}
    for n, f, ln, a, b in SITIOS: porf.setdefault(f, []).append((ln, a, b) if poner else (ln, b, a))
    for f, cambios in porf.items():
        p = Path(f); lineas = open(p, encoding="utf-8", newline="").read().split("\n")
        for ln, a, b in cambios:
            assert lineas[ln - 1].count(a) == 1, (f, ln, a, lineas[ln - 1]); lineas[ln - 1] = lineas[ln - 1].replace(a, b)
        open(p, "w", encoding="utf-8", newline="").write("\n".join(lineas))
        for pyc in (p.parent / "__pycache__").glob(p.stem + ".*.pyc"): pyc.unlink()
    if poner: shutil.copy(SP / "canario_f023.py", "canario_f023.py")
    else: Path("canario_f023.py").unlink(missing_ok=True)
    print("canarios", "puestos" if poner else "quitados", len(SITIOS))
cambiar(sys.argv[1] == "poner")
