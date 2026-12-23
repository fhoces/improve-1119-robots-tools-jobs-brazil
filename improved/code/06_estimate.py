"""Imports in five-year windows, instruments (8) to (10), first stage (Table 1), effect on employment (Tables 2 and 4), Table B.10.

  python3 code/06_estimate.py --imports inputs/imports_by_sector.csv     the private file, columns: year, municipality (6 digits),
                                                                         sector (4-digit CNAE 2.0), sh6, usd; all products, 1997 to 2014
  python3 code/06_estimate.py --imports standin                          public municipal imports, spread over the sectors of each
                                                                         municipality by their workers in 1998. NOT the paper's data: the
                                                                         difference between sectors in one place is not in it
Switches: --years 2002-2014 (years t of the regression), --pre 1993 or 1994 (first year of the earlier growth), --need-tasks yes|no (no: Table B.10,
tariffs alone as instruments, whole country), --label (name of the output).
A sector with no import of robots (or of tools, or of other inputs) in 1998 has no tariff in (8) and leaves the sample, as do cells with no worker in
1993, 1997, t or t-5. Output: out/table_<label>.csv
"""
import argparse, importlib, json, pathlib, sys
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent)); emp = importlib.import_module("05_employment")
SPEC = {1: [], 2: ["micro"], 3: ["sector"], 4: ["micro", "sector"], 5: ["cell"]}

def windows(v, years):
    """v: micro, sector, year, robot, tool in dollars. Returns log(1 + sum of the five years ending in t) for each t."""
    out = {}
    for k in ("robot", "tool"):
        w = v.pivot_table(index=["micro", "sector"], columns="year", values=k, aggfunc="sum", fill_value=0)
        out[k] = pd.DataFrame({t: np.log1p(w[[c for c in w.columns if t - 4 <= c <= t]].sum(axis=1)) for t in years})
    return out

def sector_tariffs(w98, machines, tariff):
    """equation (8): average tariff of the robots (tools, other inputs) of each sector, weighted by its 1998 imports.
    w98: sector, product (4 or 6 digits), usd, robot (1, 0, or missing for an input that is not a capital good)"""
    out = {}
    for name, sel in (("robot", w98.robot == 1), ("tool", w98.robot == 0), ("input", w98.robot.isna())):
        d = w98[sel & (w98.usd > 0)].merge(tariff, on="product"); d["x"] = d.usd * d.tariff
        g = d.groupby(["sector", "year"])[["x", "usd"]].sum(); out[name] = (g.x / g.usd).rename(name)
    return pd.concat(out.values(), axis=1).reset_index()

def demean(M, groups, tol=1e-10):
    if not groups: return M - M.mean(0)
    G = [pd.factorize(g)[0] for g in groups]; C = [np.bincount(g).astype(float) for g in G]; M = M.copy()
    for _ in range(5000):
        old = M.copy()
        for g, c in zip(G, C):
            for j in range(M.shape[1]): M[:, j] -= (np.bincount(g, M[:, j]) / c)[g]
        if np.abs(M - old).max() < tol: break
    return M

def iv(y, X, Z, W, groups, cluster):
    """two-stage least squares with absorbed effects; X endogenous, Z instruments, W controls; errors clustered. Returns b, se, n."""
    keep = np.ones(len(y), bool)
    while True:                                                             # cells seen once carry nothing (as in the usual packages)
        bad = np.zeros(len(y), bool)
        for g in groups:
            f, _ = pd.factorize(np.where(keep, g, None)); c = np.bincount(f[f >= 0], minlength=1); bad |= (f >= 0) & (c[np.maximum(f, 0)] == 1)
        if not (bad & keep).any(): break
        keep &= ~bad
    A = demean(np.column_stack([y, X, Z, W])[keep], [g[keep] for g in groups]); kx, kz = X.shape[1], Z.shape[1]
    y, X, Z, W = A[:, 0], A[:, 1:1 + kx], A[:, 1 + kx:1 + kx + kz], A[:, 1 + kx + kz:]
    W = W[:, W.std(0) > 1e-9]; R, Q = np.column_stack([X, W]), np.column_stack([Z, W])
    P = Q @ np.linalg.lstsq(Q, R, rcond=None)[0]; B = np.linalg.pinv(P.T @ R); b = B @ (P.T @ y); e = y - R @ b
    f = pd.factorize(cluster[keep])[0]; G = f.max() + 1; S = np.zeros((G, R.shape[1])); np.add.at(S, f, P * e[:, None])
    V = B @ (S.T @ S) @ B.T * G / (G - 1) * (len(y) - 1) / (len(y) - R.shape[1]); return b[:kx], np.sqrt(np.diag(V))[:kx], len(y)

def private_file(path, machines, cap, M):
    d = pd.read_csv(path, dtype={"municipality": str, "sector": str, "sh6": str}); d["micro"] = d.municipality.str[:6].map(M)
    d["robot"] = d.sh6.map(machines); ever = d.dropna(subset=["micro"])
    k = ever.dropna(subset=["robot"]); v = k.assign(r=k.usd * (k.robot == 1), t=k.usd * (k.robot == 0)).groupby(["micro", "sector", "year"], as_index=False)[["r", "t"]].sum()
    w = d[(d.year == 1998) & (d.robot.notna() | ~d.sh6.isin(cap))].groupby(["sector", "sh6"], as_index=False).usd.sum()
    w["robot"] = w.sh6.map(machines); return v.rename(columns={"r": "robot", "t": "tool"}), w.rename(columns={"sh6": "product"})

def standin(root, machines, cap, M):
    """public files: 4-digit product by municipality, split into 6 digits by the state's shares, spread over sectors by workers in 1998"""
    C2 = importlib.import_module("02_classify"); st = C2.imports_state(root); names = {}

    for m in json.loads((root / "inputs/occ/municipios.json").read_text()):
        if m.get("microrregiao"): u = m["microrregiao"]["mesorregiao"]["UF"]; names[u["nome"]] = u["sigla"]
        if m.get("microrregiao"): names[u["sigla"]] = str(u["id"])
    st["uf"] = st.state.map(names); st = st.dropna(subset=["uf"]); st["sh4"] = st.sh6.str[:4]; st["robot"] = st.sh6.map(machines)
    tot = st.groupby(["year", "uf", "sh4"]).usd.sum(); s = {}
    for k, r in (("robot", 1), ("tool", 0)): s[k] = (st[st.robot == r].groupby(["year", "uf", "sh4"]).usd.sum() / tot).fillna(0)
    share = pd.DataFrame(s).reset_index(); e98 = municipal_employment(root); val, w98 = [], None
    for y in range(1997, 2015):
        d = pd.read_csv(root / f"inputs/trade/IMP_{y}_MUN.csv", sep=";", usecols=["CO_ANO", "SH4", "SG_UF_MUN", "CO_MUN", "VL_FOB"], dtype={"SH4": str, "CO_MUN": str})
        d["mun"] = d.SG_UF_MUN.map(names).fillna("") + d.CO_MUN.str[2:6]; d = d.groupby(["SG_UF_MUN", "mun", "SH4"], as_index=False).VL_FOB.sum()
        x = d.merge(share[share.year == y], left_on=["SG_UF_MUN", "SH4"], right_on=["uf", "sh4"]); x["robot"] *= x.VL_FOB; x["tool"] *= x.VL_FOB
        x = x.groupby("mun", as_index=False)[["robot", "tool"]].sum().merge(e98, on="mun"); x["robot"] *= x.share; x["tool"] *= x.share
        x["micro"] = x.mun.map(M); x["year"] = y; val.append(x.groupby(["micro", "sector", "year"], as_index=False)[["robot", "tool"]].sum())
        if y == 1998:
            q = d.merge(e98, on="mun"); q["usd"] = q.VL_FOB * q.share; q = q.groupby(["SG_UF_MUN", "sector", "SH4"], as_index=False).usd.sum()
            z = st[st.year == y].copy(); z["f"] = z.usd / z.groupby(["uf", "sh4"]).usd.transform("sum")
            a = q.merge(z[["uf", "sh4", "sh6", "f", "robot"]].dropna(subset=["robot"]), left_on=["SG_UF_MUN", "SH4"], right_on=["uf", "sh4"]); a["usd"] *= a.f
            a = a.groupby(["sector", "sh6", "robot"], as_index=False).usd.sum().rename(columns={"sh6": "product"})
            c4 = pd.Series(sorted(cap)).str[:4].value_counts()                       # 4-digit products with no capital good are inputs
            o = q[~q.SH4.isin(set(c4.index))].groupby(["sector", "SH4"], as_index=False).usd.sum().rename(columns={"SH4": "product"}); o["robot"] = np.nan
            w98 = pd.concat([a, o])
    return pd.concat(val), w98

def municipal_employment(root):
    f = next((root / "inputs/estab").glob("ESTB1998*")); d, _ = emp.one(f); b = pd.read_csv(root / "out/bridge95_20.csv", dtype=str).set_index("cnae95").sector
    d["sector"] = d.cnae95.map(b); d["mun"] = d.mun.str[:6]; d = d.dropna(subset=["sector"]); d = d[emp.tradable(d.sector)]
    d = d.groupby(["mun", "sector"], as_index=False).n.sum(); d["share"] = d.n / d.groupby("mun").n.transform("sum"); return d[["mun", "sector", "share"]]

def panel(root, v, w98, years, need_tasks, pre=1993):
    E = pd.read_parquet(root / "out/employment.parquet"); e = E.pivot_table(index=["micro", "sector"], columns="year", values="n"); le = np.log(e.where(e > 0))
    t96 = pd.read_csv(root / "out/tariff96.csv", dtype={"sh96": str}).rename(columns={"sh96": "product"})
    t4 = t96.assign(product=t96["product"].str[:4]).groupby(["product", "year"], as_index=False).tariff.mean()
    T = sector_tariffs(w98, None, pd.concat([t96, t4])).set_index(["sector", "year"])
    O = pd.read_csv(root / "out/tariff_output.csv", dtype={"div": str}).set_index(["div", "year"]).tariff; W = windows(v, sorted(set(years) | {t - 5 for t in years}))
    base = pd.DataFrame(index=le.index); base["pre"] = le[1997] - le[pre]; f = root / "out/tasks_1998.csv"
    if f.exists(): base = base.join(pd.read_csv(f, dtype={"micro": str, "sector": str}).set_index(["micro", "sector"])[["routine", "manual"]])
    else: base["routine"] = base["manual"] = np.nan
    rows = []
    for t in years:
        d = base.copy(); d["dy"] = le[t] - le[t - 5]; d = d.reset_index(); d["year"] = t; ix = pd.MultiIndex.from_frame(d[["micro", "sector"]])
        for k in ("robot", "tool"): d["d" + k] = (W[k][t].reindex(ix).fillna(0) - W[k][t - 5].reindex(ix).fillna(0)).to_numpy()
        for k in ("robot", "tool", "input"): d["t" + k] = [T[k].get((s, t), np.nan) - T[k].get((s, t - 5), np.nan) for s in d.sector]
        d["tout"] = [O.get((s[:2], t), np.nan) - O.get((s[:2], t - 5), np.nan) for s in d.sector]; rows.append(d)
    d = pd.concat(rows); d["zrobot"], d["ztool"] = d.routine * d.trobot, d.manual * d.ttool; d["cell"] = d.micro + "_" + d.sector
    return d.dropna(subset=["dy", "pre", "trobot", "ttool", "tinput", "tout"] + (["routine", "manual"] if need_tasks else []))

def tables(d, need_tasks):
    A = lambda c: d[c].to_numpy(float); out = []; sd = lambda M: M / M.std(0)
    Z = sd(A(["zrobot", "ztool"])) if need_tasks else sd(A(["trobot", "ttool"])); W = A(["pre", "tout", "tinput"] + (["routine", "manual"] if need_tasks else []))
    cl = d.cell.to_numpy() if need_tasks else (d.sector + "_" + d.year.astype(str)).to_numpy()
    for c, fe in SPEC.items():
        g = [d[k].to_numpy() for k in ["year"] + fe]
        for name, y, X, ZZ in (("employment", A("dy"), A(["drobot", "dtool"]), Z), ("employment, no tools", A("dy"), A(["drobot"]), Z[:, :1]),
                               ("first stage robots", A("drobot"), Z, Z), ("first stage tools", A("dtool"), Z, Z)):
            b, s, n = iv(y, X, ZZ, W, g, cl)
            for k, v in enumerate(["robot", "tool"][:len(b)]): out.append((name, c, v, b[k], s[k], n))
    return pd.DataFrame(out, columns=["outcome", "column", "variable", "coef", "se", "n"])

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1])); p.add_argument("--imports", required=True)
    p.add_argument("--years", default="2002-2014"); p.add_argument("--need-tasks", choices=["yes", "no"], default="yes"); p.add_argument("--pre", type=int, default=1993); p.add_argument("--label", default="main"); a = p.parse_args()
    root = pathlib.Path(a.root); lo, hi = map(int, a.years.split("-")); m = pd.read_csv(root / "out/machines.csv", dtype={"sh6": str}).set_index("sh6").robot
    ncm = pd.read_csv(root / "inputs/trade/NCM.csv", sep=";", encoding="latin-1", dtype=str); cap = set(ncm[ncm.CO_CGCE_N3.isin(["110", "120"])].CO_SH6); M = emp.micro_map(root)
    v, w = standin(root, m, cap, M) if a.imports == "standin" else private_file(a.imports, m, cap, M)
    d = panel(root, v, w, range(lo, hi + 1), a.need_tasks == "yes", a.pre); r = tables(d, a.need_tasks == "yes"); r["imports"] = "STAND-IN: not the data of the paper, no result" if a.imports == "standin" else "file given"; r.to_csv(root / f"out/table_{a.label}.csv", index=False)
    print(f"{len(d)} observations, {d.sector.nunique()} sectors, {d.micro.nunique()} microregions, years {lo} to {hi}, imports: {'STAND-IN' if a.imports == 'standin' else a.imports}"); print(r.round(4).to_string(index=False))
