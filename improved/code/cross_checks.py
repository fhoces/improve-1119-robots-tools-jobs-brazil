"""Two public sources against each other: workers of the North region in 1998, and imports of chapters 82 to 90. Output: out/cross_checks.txt"""
import importlib, pathlib, sys
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent)); e, t, c = (importlib.import_module(x) for x in ("05_employment", "04_tasks", "02_classify"))
R = pathlib.Path(__file__).resolve().parents[1]; d, _ = e.one(next((R / "inputs/estab").glob("ESTB1998*")))
a = int(d.n[d.mun.str[:2].isin("11 12 13 14 15 16 17".split())].sum()); w = sum(int(t.one(R / f"inputs/rais1998/{u}1998.7z")[0].n.sum()) for u in "AC AM AP PA RO RR TO".split())
L = [f"workers on 31 December 1998, North region: {a} in the establishment file, {w} in the worker files"]; s = c.imports_state(R)
for y in (1998, 2008):
    m = pd.read_csv(R / f"inputs/trade/IMP_{y}_MUN.csv", sep=";", dtype={"SH4": str}); m = m[m.SH4.str.zfill(4).str[:2].between("82", "90")].VL_FOB.sum()
    L.append(f"imports of chapters 82 to 90 in {y}, dollars: {int(m)} by municipality, {int(s[s.year == y].usd.sum())} by state")
(R / "out/cross_checks.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
