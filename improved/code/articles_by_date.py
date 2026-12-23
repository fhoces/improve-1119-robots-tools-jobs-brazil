"""Does the date of the Wikipedia articles move the classes? A check, not a step of the chain.

  python3 code/articles_by_date.py --fetch     asks for the source text of each article on 1 November 2023, and of the revision used by 02_classify.py
  python3 code/articles_by_date.py             compares the two, read the same way (markup, tables, notes and link sections taken off)
The service gives plain text for today's article only, so both dates are read from the source text here. Output: out/articles_by_date.txt
"""
import argparse, importlib, json, pathlib, re, subprocess, sys, time, urllib.parse
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent)); c = importlib.import_module("02_classify")
R = pathlib.Path(__file__).resolve().parents[1]; T = R / "inputs/text"; OLD, USED = T / "source_2023-11-01.json", T / "source_as_used.json"

def ask(**q):
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(q, action="query", prop="revisions", rvslots="main", format="json", formatversion=2))
    for _ in range(6):
        r = subprocess.run(["curl", "-s", "--max-time", "60", "-w", "\n%{http_code} %header{retry-after}", "-A", "census-replication-script/1.0", u], capture_output=True, text=True)
        body, tail = r.stdout.rsplit("\n", 1)
        if tail.startswith("200"): return json.loads(body)["query"]["pages"]
        w = tail.split()[1:]; time.sleep((int(w[0]) if w and w[0].isdigit() else 20) + 10)
    raise SystemExit("refused: " + tail)

def fetch(W):
    old, used = {}, {}
    for t in sorted({v["title"] for v in W.values()}):
        r = (ask(titles=t, rvlimit=1, rvstart="2023-11-01T00:00:00Z", rvprop="ids|content")[0].get("revisions") or [None])[0]
        old[t] = r and {"id": r["revid"], "text": r["slots"]["main"]["content"]}; time.sleep(4)
    ids = sorted({str(v["revision"]) for v in W.values()})
    for i in range(0, len(ids), 20):
        for p in ask(revids="|".join(ids[i:i + 20]), rvprop="ids|content"): used[p["title"]] = {"id": p["revisions"][0]["revid"], "text": p["revisions"][0]["slots"]["main"]["content"]}
        time.sleep(6)
    OLD.write_text(json.dumps(old)); USED.write_text(json.dumps(used))

def plain(t):
    t = re.sub(r"(?s)<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>|<gallery.*?</gallery>|\{\|.*?\|\}", "", t)
    for _ in range(6): t = re.sub(r"(?s)\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:File|Image|Category):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]", "", t); t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"<[^>]+>|'''?", "", re.sub(r"\[http\S* ?([^\]]*)\]", r"\1", t))
    return re.split(r"\n==+ *(?:External links|References|See also|Further reading|Notes) *==+", t)[0]

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--fetch", action="store_true"); a = p.parse_args()
    W = {k: v for k, v in json.loads((T / "wikipedia.json").read_text()).items() if v["text"]}
    if a.fetch: fetch(W)
    m = c.machine_list(R); m = m[m.sh6.isin(pd.read_csv(R / "out/machines.csv", dtype={"sh6": str}).sh6)].reset_index(drop=True); has = m.description.str.lower().str.contains("robot"); L, K = [], []
    ten = "847950 842611 846021 845811 842890 846320 820530 820510 820411 820412".split()
    for name, f in (("articles as used, 23 December 2026", USED), ("articles of 1 November 2023", OLD)):
        X = json.loads(f.read_text()); r = pd.Series(c.classify(m.description.tolist(), [(v["kind"], plain(X[v["title"]]["text"])) for v in W.values() if X.get(v["title"])])[0].astype(int)); K.append(r)
        L.append(f"{name}: {int(r.sum())} robots of {len(r)} ({r.mean():.3f}); Table B.2, robot {r[has].mean() - r[~has].mean():+.3f}; machines of Table B.1 in the paper's class {sum(int(r[m.sh6 == s].iloc[0]) == (i < 5) for i, s in enumerate(ten))} of 10")
    L.append(f"machines whose class differs between the two dates: {int((K[0] != K[1]).sum())}")
    (R / "out/articles_by_date.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
