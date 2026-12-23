"""Routine and manual task content of each region and sector in 1998 (footnotes 31 and 32).

Occupation scores: O*NET 20.1. Routine: average of "Degree of Automation" and "Importance of Repeating Same Tasks". Manual: average of the
questions listed in MANUAL (the paper names none; --manual strict keeps only the one whose text names tools). Both on a 0 to 100 scale.
Path of the codes: O*NET-SOC 2010, SOC 2010, SOC 2000, ISCO-88 (IBS crosswalks), CBO 1994 (Muendler and others), the codes of the 1998 files.
Then the average over the workers of each microregion and sector on 31 December 1998, from the public worker files on hand.
Output: out/scores_cbo94.csv, out/tasks_1998.csv, out/occ_checks.txt
"""
import argparse, concurrent.futures as cf, importlib, io, json, pathlib, subprocess, sys, zipfile
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent)); emp = importlib.import_module("05_employment")
ROUTINE = [("Work Context.txt", "4.C.3.b.2", "CX"), ("Work Context.txt", "4.C.3.b.7", "CX")]
MANUAL = [("Work Context.txt", "4.C.2.d.1.g", "CX"), ("Work Activities.txt", "4.A.3.a.2", "IM"), ("Abilities.txt", "1.A.2.a.1", "IM"), ("Abilities.txt", "1.A.2.a.2", "IM")]

def occupation_scores(root, manual):
    z = zipfile.ZipFile(root / "inputs/occ/db_20_1_text.zip"); T = {}
    for f in {x[0] for x in ROUTINE + MANUAL}: T[f] = pd.read_csv(z.open(f"db_20_1_text/{f}"), sep="\t", dtype=str)
    def score(items):
        s = []
        for f, e, sc in items:
            d = T[f]; d = d[(d["Element ID"] == e) & (d["Scale ID"] == sc)]
            s.append((d.set_index("O*NET-SOC Code")["Data Value"].astype(float) - 1) / 4 * 100)
        return pd.concat(s, axis=1).mean(axis=1, skipna=False)
    o = pd.DataFrame({"routine": score(ROUTINE), "manual": score(manual)}).dropna().reset_index(names="onet")
    o["soc10"] = o.onet.str[:7].str.replace("-", ""); o = o.groupby("soc10")[["routine", "manual"]].mean().reset_index()
    tmp = root / "out/ibs"; tmp.mkdir(parents=True, exist_ok=True); subprocess.run(["bsdtar", "-xf", str(root / "inputs/occ/ibs.zip"), "-C", str(tmp), "--strip-components", "1"], check=True)
    a = pd.read_stata(tmp / "soc00_soc10.dta").astype(str); b = pd.read_stata(tmp / "isco88_soc00.dta").astype(str)
    s = o.merge(a, left_on="soc10", right_on="soc2010").groupby("soc2000")[["routine", "manual"]].mean().reset_index()
    i = s.merge(b, left_on="soc2000", right_on="soc00").groupby("isco88")[["routine", "manual"]].mean().reset_index()
    c = pd.read_csv(root / "inputs/occ/cbo-isco-conc.csv", dtype=str, encoding="latin-1"); c = c[c.iscoid.fillna("") != ""]
    c["cbo94"] = c.cboid.str.replace(r"\D", "", regex=True); c = c[c.cbo94.str.len() == 5]
    # an ISCO code of 3 digits or fewer, or one without a score, takes the average of the codes it contains
    def look(k):
        for n in range(len(k), 0, -1):
            h = i[i.isco88.str.startswith(k[:n])]
            if len(h): return h[["routine", "manual"]].mean()
        return pd.Series({"routine": float("nan"), "manual": float("nan")})
    c[["routine", "manual"]] = c.iscoid.apply(look); return c.groupby("cbo94")[["routine", "manual"]].mean().reset_index()

def one(path):
    parts, n = [], 0
    for d in emp.stream(path, {"occ": r"cbo 94.*", "cnae95": r"cnae 95 classe|clas cnae 95", "active": r"vinculo ativo 31/12", "mun": r"municipio"}):
        n += len(d); d = d[pd.to_numeric(d.active, errors="coerce") == 1]; parts.append(d.groupby(["mun", "cnae95", "occ"]).size().rename("n").reset_index())
    r = pd.concat(parts).groupby(["mun", "cnae95", "occ"], as_index=False).n.sum(); return r, n, path.name

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1])); p.add_argument("--manual", choices=["four", "strict"], default="four")
    a = p.parse_args(); root = pathlib.Path(a.root); L = []
    s = occupation_scores(root, MANUAL if a.manual == "four" else MANUAL[:1]); s.to_csv(root / "out/scores_cbo94.csv", index=False)
    with cf.ProcessPoolExecutor(3) as ex: R = list(ex.map(one, sorted((root / "inputs/rais1998").glob("*.7z"))))
    d = pd.concat([r for r, _, _ in R]); L.append(f"worker files read: {', '.join(x for _, _, x in R)}; contracts {sum(n for _, n, _ in R)}, open on 31 December {int(d.n.sum())}")
    d["occ"] = d.occ.str.strip().str.replace(r"\D", "", regex=True).str.zfill(5)
    d = d.merge(s, left_on="occ", right_on="cbo94", how="left"); L.append(f"workers whose occupation has a score: {d.n[d.routine.notna()].sum() / d.n.sum():.3f}")
    d["micro"] = d.mun.str.strip().map(emp.micro_map(root)); b = pd.read_csv(root / "out/bridge95_20.csv", dtype=str).set_index("cnae95").sector
    d["sector"] = d.cnae95.str.strip().map(b); d = d.dropna(subset=["routine", "micro", "sector"])
    for v in ("routine", "manual"): d[v] = d[v] * d.n
    g = d.groupby(["micro", "sector"])[["routine", "manual", "n"]].sum(); g["routine"] /= g.n; g["manual"] /= g.n
    g.reset_index().to_csv(root / "out/tasks_1998.csv", index=False); L.append(f"cells of region and sector with task content: {len(g)}")
    (root / "out/occ_checks.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
