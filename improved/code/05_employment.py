"""Employment on 31 December by microregion, sector (4-digit CNAE 2.0) and year, from the public RAIS establishment files, whole country.

The sector codes change. From 2006 on the files hold both codes, so each CNAE 1.0 class of 1994 to 2005 takes the CNAE 2.0 class where most of
its workers are in 2006. The 1993 file holds only the older activity code of the statistics office: it takes the CNAE 1.0 class where most of
its workers are in 1994, the one year with both. Output: out/employment.parquet (micro, sector, year, n), out/bridge95_20.csv,
out/employment_checks.txt
"""
import concurrent.futures as cf, json, pathlib, re, subprocess, sys, unicodedata
import pandas as pd
COLS = {"stock": r"estoque|qtd vinculos ativos", "mun": r"municipio", "cnae95": r"clas cnae 95|cnae 95 classe", "cnae20": r"clas cnae 20|cnae 2\.0 classe", "old": r"subativ ibge"}

def plain(s): return "".join(c for c in unicodedata.normalize("NFKD", s.lower().strip().strip('"')) if not unicodedata.combining(c))

def stream(path, cols, optional=()):
    """chunks of the named columns, read out of the archive without unpacking it to disk"""
    p = subprocess.Popen(["bsdtar", "-xOf", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    head = p.stdout.readline().decode("latin-1").rstrip("\r\n"); sep = ";" if head.count(";") >= head.count(",") else ","
    names = [plain(x) for x in head.split(sep)]; pos = {}
    for k, pat in cols.items():
        hit = [i for i, n in enumerate(names) if re.fullmatch(pat, n)]
        if hit: pos[hit[0]] = k
        elif k not in optional: p.kill(); raise SystemExit(f"{path}: no column for {k}: {names}")
    for d in pd.read_csv(p.stdout, sep=sep, header=None, usecols=sorted(pos), dtype=str, encoding="latin-1", chunksize=500_000, quotechar='"'):
        yield d.rename(columns=pos)
    if p.wait() != 0: raise SystemExit(f"{path}: the archive did not read to its end")

def micro_map(root):
    M = json.loads((root / "inputs/occ/municipios.json").read_text())
    return {str(m["id"])[:6]: str(m["microrregiao"]["id"]) for m in M if m.get("microrregiao")}

def tradable(sector): return sector.str[:2].between("01", "33") & ~sector.str[:2].isin(["04", "34"])

def one(path):
    parts, rows = [], 0
    for d in stream(path, COLS, optional=("cnae95", "cnae20", "old")):
        rows += len(d); d["n"] = pd.to_numeric(d.stock, errors="coerce").fillna(0)
        keys = ["mun"] + [k for k in ("cnae95", "cnae20", "old") if k in d]
        for k in keys: d[k] = d[k].fillna("").str.strip()
        parts.append(d[d.n > 0].groupby(keys, as_index=False).n.sum())
    r = pd.concat(parts); keys = [c for c in r if c != "n"]; r = r.groupby(keys, as_index=False).n.sum(); r["year"] = int(re.search(r"\d{4}", path.stem)[0]); return r, rows

def modal(d, a, b):
    """for each code a, the code b with most workers"""
    g = d[(d[a] != "") & (d[b] != "")].groupby([a, b], as_index=False).n.sum().sort_values("n", ascending=False); return g.drop_duplicates(a).set_index(a)[b], g

if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1]; L = []
    with cf.ProcessPoolExecutor(3) as ex: R = dict(zip(range(9999), ex.map(one, sorted((root / "inputs/estab").glob("ESTB*")))))
    Y = {int(r.year.iloc[0]): r for r, _ in R.values()}
    L += [f"{int(r.year.iloc[0])}: {rows} establishments, {int(r.n.sum())} workers on 31 December, codes {[c for c in r if c not in ('mun', 'n', 'year')]}" for r, rows in R.values()]
    first = min(y for y in Y if "cnae20" in Y[y] and "cnae95" in Y[y]); b, g = modal(Y[first], "cnae95", "cnae20")
    L.append(f"bridge CNAE 1.0 to 2.0 from {first}: workers in the class chosen {g.drop_duplicates('cnae95').n.sum() / g.n.sum():.3f}")
    # classes withdrawn before that year: the class most common among the codes of the same group (first three digits); none when the group is gone
    old95 = {c for y in Y if y < first and "cnae95" in Y[y] for c in Y[y].cnae95 if re.fullmatch(r"\d{5}", c)} - set(b.index)
    grp = g[g.cnae95.str.len() == 5].assign(g3=g.cnae95.str[:3]).groupby(["g3", "cnae20"], as_index=False).n.sum().sort_values("n", ascending=False).drop_duplicates("g3").set_index("g3").cnae20
    extra = {c: grp[c[:3]] for c in sorted(old95) if c[:3] in grp.index and c != "00000"}; b = pd.concat([b, pd.Series(extra, name="cnae20", dtype=str).rename_axis("cnae95")])
    L.append(f"withdrawn classes placed by their group: {len(extra)}; without a place: {sorted(c for c in old95 - set(extra) if c[:2] < '38' and c != '00000')}")
    b.str[:4].rename("sector").to_csv(root / "out/bridge95_20.csv")
    if "old" in Y.get(1994, {}): o, g = modal(Y[1994], "old", "cnae95"); L.append(f"bridge from the 1993 code, from 1994: workers in the class chosen {g.drop_duplicates('old').n.sum() / g.n.sum():.3f}, classes reached {o.nunique()}")
    out, M = [], micro_map(root)
    for y, d in sorted(Y.items()):
        s = d.cnae20 if "cnae20" in d else (d.cnae95 if "cnae95" in d else d.old.map(o)).map(b)
        d = d.assign(sector=s.str[:4], micro=d.mun.str[:6].map(M)); t = d.dropna(subset=["sector", "micro"]); t = t[tradable(t.sector)]
        L.append(f"{y}: workers with a region and a sector code {d.n[d.sector.notna() & d.micro.notna()].sum() / d.n.sum():.3f}; in agriculture, mining and manufacturing {int(t.n.sum())}, {t.sector.nunique()} sectors, {t.micro.nunique()} microregions")
        out.append(t.groupby(["micro", "sector", "year"], as_index=False).n.sum())
    pd.concat(out).to_parquet(root / "out/employment.parquet", index=False)
    (root / "out/employment_checks.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
