"""Robots and tools: text similarity of each machine to Wikipedia articles (Section 4, Appendix B.1).

Machines: capital goods by the official class of the trade ministry, chapters 82 to 90, without the headings of footnote 24, that appear
in the imports of 1997 to 2014. The rule "imported at least once by a production sector" needs the private file: --sector-imports <file> applies
it, and without the switch it is left out. Output: out/machines.csv, out/articles.tsv (revision of each article), out/classification_checks.txt
"""
import argparse, importlib, json, math, pathlib, re, sys
import numpy as np, pandas as pd
from nltk.corpus import stopwords, wordnet as wn
from nltk.stem import WordNetLemmatizer
DROP4 = set("8402 8404 8416 8418 8472 8480 8513 8516 8517 8519 8521 8525 8526 8527 8528 8531 8537 8539 8907 9018 9019 9020 9021 9022 9023 9028".split())
LEM, STOP = WordNetLemmatizer(), set(stopwords.words("english"))

def lemma(w):
    """root form: noun first, then verb when the noun form leaves the word as it is"""
    n = LEM.lemmatize(w, "n"); return n if n != w else LEM.lemmatize(w, "v")

def tokens(text): return {lemma(w) for w in re.findall(r"[a-z]{2,}", text.lower()) if w not in STOP}

def vectors(docs, drop=()):
    K = len(docs); df = {}
    for d in docs:
        for w in d: df[w] = df.get(w, 0) + 1
    vocab = {w: i for i, w in enumerate(sorted(w for w, n in df.items() if n <= .8 * K and w not in drop))}
    omega = {w: math.log((K + 1) / (df[w] + 1)) + 1 for w in vocab}
    M = np.zeros((K, len(vocab)))
    for k, d in enumerate(docs):
        for w in d:
            if w in vocab: M[k, vocab[w]] = omega[w]
    n = np.linalg.norm(M, axis=1, keepdims=True); n[n == 0] = 1
    return M / n

def classify(desc, arts, drop=()):
    """desc: list of machine descriptions; arts: list of (kind, text). Returns robot flag, best article, best robot and tool scores."""
    D = [tokens(x) for x in desc] + [tokens(t) for _, t in arts]
    V = vectors(D, drop); S = V[:len(desc)] @ V[len(desc):].T
    kind = np.array([k == "robot" for k, _ in arts]); best = S.argmax(1)
    return kind[best], best, S[:, kind].max(1), S[:, ~kind].max(1)

def machine_list(root, sector_imports=None):
    rd = lambda f: pd.read_csv(root / f"inputs/trade/{f}.csv", sep=";", encoding="latin-1", dtype=str)
    ncm, sh = rd("NCM"), rd("NCM_SH").drop_duplicates("CO_SH6").set_index("CO_SH6")
    cap = ncm[ncm.CO_CGCE_N3.isin(["110", "120"])].CO_SH6.unique()
    m = pd.DataFrame({"sh6": sorted(cap)}); m = m[m.sh6.str[:2].between("82", "90") & ~m.sh6.str[:4].isin(DROP4)]
    if sector_imports is not None: m = m[m.sh6.isin(set(sector_imports))]
    m["description"] = m.sh6.map(sh.NO_SH6_ING); return m.reset_index(drop=True)

def production_products(path):
    """6-digit products that a sector of agriculture, mining or manufacturing imported at least once (the private file)"""
    sys.path.insert(0, str(pathlib.Path(__file__).parent)); emp = importlib.import_module("05_employment")
    d = pd.read_csv(path, dtype={"sector": str, "sh6": str}); return set(d.sh6[(d.usd > 0) & emp.tradable(d.sector)])

def imports_state(root):
    out = []
    for f in sorted((root / "inputs/trade").glob("state_sh6_*.json")):
        d = pd.DataFrame(json.loads(f.read_text())["data"]["list"]); out.append(d)
    d = pd.concat(out); d["usd"] = d.metricFOB.astype(float); d["year"] = d.year.astype(int)
    return d.rename(columns={"subHeadingCode": "sh6"})[["year", "state", "sh6", "usd"]]

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1])); p.add_argument("--sector-imports"); a = p.parse_args()
    root = pathlib.Path(a.root); W = json.loads((root / "inputs/text/wikipedia.json").read_text())
    arts = [(v["kind"], v["text"]) for v in W.values() if v["text"]]; names = [k for k, v in W.items() if v["text"]]
    imp = imports_state(root); m = machine_list(root, production_products(a.sector_imports) if a.sector_imports else None); m = m[m.sh6.isin(imp.sh6)].reset_index(drop=True)
    r, best, sr, st = classify(m.description.tolist(), arts)
    m["robot"] = r.astype(int); m["article"] = [names[i] for i in best]; m["score_robot"], m["score_tool"] = sr, st
    m.drop(columns="description").to_csv(root / "out/machines.csv", index=False)
    pd.DataFrame([(k, v["kind"], v["title"], v["revision"] or "", "yes" if v["text"] else "no") for k, v in W.items()], columns=["name in the paper", "kind", "article", "revision", "found"]).to_csv(root / "out/articles.tsv", sep="\t", index=False)
    L = [f"articles used: {sum(k=='robot' for k,_ in arts)} on robots, {sum(k=='tool' for k,_ in arts)} on tools",
         f"machine products: {len(m)} (paper: 535 on PDF page 14, 405 in Table B.2)", f"share of products that are robots: {m.robot.mean():.3f} (paper, footnote 7: 0.10)"]
    v = imp.merge(m[["sh6", "robot"]], on="sh6").groupby(["year", "robot"]).usd.sum().unstack()
    L.append(f"share of robots in the value of these imports: 2019 is not in the files; 1997 to 2014 {v[1].sum()/v.sum().sum():.3f}; 2014 {v[1][2014]/v.loc[2014].sum() if 2014 in v.index else float('nan'):.3f} (paper: 0.11 in 2019; tools are about 10 times robots in Figure B.1a)")
    T = {"robot": "847950 842611 846021 845811 842890".split(), "tool": "846320 820530 820510 820411 820412".split()}
    for k, col in (("robot", "score_robot"), ("tool", "score_tool")):
        for rank, c in enumerate(T[k], 1):
            x = m[m.sh6 == c]
            L.append(f"Table B.1 {k} {rank} {c}: " + ("not in the list" if x.empty else f"class {'robot' if x.robot.iloc[0] else 'tool'}, rank {int((m[m.robot==(k=='robot')][col] > x[col].iloc[0]).sum())+1} by {col}, nearest {x.article.iloc[0]}"))
    B2 = dict(automatic=.358, numeric=.537, control=.209, robot=.933, tool=-.0745, hand=-.0498, use=-.0411, handle=.0224, instrument=.0208)
    tk = [tokens(x) for x in m.description]
    # "contain" read as the lemma being in the description; the letters inside a longer word is the other reading
    for w, target in B2.items():
        out = []
        for has in (np.array([w in t for t in tk]), m.description.str.lower().str.contains(w).to_numpy()):
            out.append(m.robot[has].mean() - m.robot[~has].mean() if has.any() else float("nan"))
        L.append(f"Table B.2 {w}: {out[0]:+.3f} as a word, {out[1]:+.3f} as letters (paper {target:+.3f}); {int(has.sum())} products hold the letters, {int(m.robot[has].sum())} of them robots")
    # some descriptions name what they leave out ("excl. industrial robots"): the same table with those clauses taken off, as a diagnosis only
    d = m.description.str.replace(r"\(excl\..*?(\)|$)", "", regex=True); r2 = pd.Series(classify(d.tolist(), arts)[0].astype(int))
    L.append(f"diagnosis, exclusion clauses taken off: share of robots {r2.mean():.3f}; " + ", ".join(f"{w} {r2[h].mean() - r2[~h].mean():+.3f}" for w in B2 for h in [d.str.lower().str.contains(w)]))
    (root / "out/classification_checks.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
