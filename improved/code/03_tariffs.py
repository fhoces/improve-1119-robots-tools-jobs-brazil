"""Import tariffs by product and year (World Bank TRAINS, applied most-favoured-nation, simple average of the 6-digit product).

Later product codes are brought back to the 1996 codes with the World Bank's concordances (average of the codes that map to one).
The tariff tables of a year carry the codes of the revision in force: 1996 to 2001, 2002 to 2006, 2007 to 2012, 2013 on.
Output: out/tariff96.csv (sh96, year, tariff), out/tariff_output.csv (two-digit sector, year), out/tariff_checks.txt
"""
import io, pathlib, re, subprocess, sys
import pandas as pd
CONC = {"H2": "H2_to_H1", "H3": "H3_to_H1", "H4": "H4_to_H1"}

def read_tariffs(root):
    out = []
    for f in sorted((root / "inputs/tariff").glob("*.xml")):
        t = f.read_text()
        for c, o in re.findall(r'PRODUCTCODE="(\d{6})"[^>]*><Obs ([^>]*)/>', t):
            g = dict(re.findall(r'(\w+)="([^"]*)"', o)); out.append((g["NOMENCODE"], int(g["TIME_PERIOD"]), c, float(g["OBS_VALUE"])))
    return pd.DataFrame(out, columns=["rev", "year", "sh6", "tariff"])

def concordance(root):
    out = [pd.DataFrame({"rev": ["H1"], "sh6": [None], "sh96": [None]}).iloc[:0]]
    for rev, name in CONC.items():
        z = root / f"inputs/tariff/conc_{name}.zip"
        b = subprocess.run(["bsdtar", "-xOf", str(z), "*.CSV"], capture_output=True).stdout
        d = pd.read_csv(io.BytesIO(b), dtype=str, encoding="latin-1").iloc[:, [0, 2]]; d.columns = ["sh6", "sh96"]; d.insert(0, "rev", rev); out.append(d)
    return pd.concat(out)

if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1]
    t, c = read_tariffs(root), concordance(root)
    same = t[t.rev == "H1"].assign(sh96=lambda d: d.sh6)
    later = t[t.rev != "H1"].merge(c, on=["rev", "sh6"], how="left"); lost = later.sh96.isna().mean()
    t96 = pd.concat([same, later.dropna(subset=["sh96"])]).groupby(["sh96", "year"], as_index=False).tariff.mean()
    t96.to_csv(root / "out/tariff96.csv", index=False)
    rd = lambda f: pd.read_csv(root / f"inputs/trade/{f}.csv", sep=";", encoding="latin-1", dtype=str)
    ncm = rd("NCM"); ncm["div"] = ncm.CO_ISIC_CLASSE.str.zfill(4).str[:2]
    o = t.merge(ncm[["CO_SH6", "div"]].drop_duplicates(), left_on="sh6", right_on="CO_SH6")
    o.groupby(["div", "year"], as_index=False).tariff.mean().to_csv(root / "out/tariff_output.csv", index=False)
    cap = set(ncm[ncm.CO_CGCE_N3.isin(["110", "120"])].CO_SH6); L = [f"later codes without a 1996 code: {lost:.4f}"]
    k = t[t.sh6.isin(cap)].groupby("year").tariff.mean(); L.append("capital goods, simple average by year: " + ", ".join(f"{y} {v:.1f}" for y, v in k.items()))
    m = root / "out/machines.csv"
    if m.exists():
        mm = pd.read_csv(m, dtype={"sh6": str}); x = t.merge(mm[["sh6", "robot"]], on="sh6").groupby(["year", "robot"]).tariff.mean().unstack()
        for r, n in ((1, "robots"), (0, "tools")): L.append(f"{n}, simple average by year: " + ", ".join(f"{y} {v:.1f}" for y, v in x[r].items()))
    try:
        import importlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); st = importlib.import_module("02_classify").imports_state(root)
        w = st[st.sh6.isin(cap)].groupby(["year", "sh6"], as_index=False).usd.sum().merge(t, on=["year", "sh6"]); w["x"] = w.usd * w.tariff; g = w.groupby("year")[["x", "usd"]].sum()
        L.append("capital goods of chapters 82 to 90, weighted by each year's imports: " + ", ".join(f"{y} {v:.1f}" for y, v in (g.x / g.usd).items()))
    except (FileNotFoundError, ValueError): pass
    L.append("paper: capital goods from 14 percent to an average of 8 percent (PDF page 19)")
    (root / "out/tariff_checks.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
