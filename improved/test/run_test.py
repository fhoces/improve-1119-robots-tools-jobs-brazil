"""Test on made-up files (MADE UP, FOR EXECUTION ONLY). Writes only passed or failed to test/RESULT.txt.

Made: employment, tariffs, task content, machine classes and an import file in the private layout, with known effects of robots and tools and an
unobserved shock that moves both imports and employment, so that ordinary least squares is wrong and the instruments are needed.
"""
import importlib, json, pathlib, shutil, sys, tempfile
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "code"))
es, cl = importlib.import_module("06_estimate"), importlib.import_module("02_classify"); res = []
def check(name, ok): res.append(f"{'passed' if ok else 'failed'}: {name}"); print(res[-1])
rng = np.random.default_rng(1119)

# 1. text similarity: the printed formula by hand on three tiny documents
V = cl.vectors([{"a", "b"}, {"b", "c"}, {"c", "d"}, {"d", "e"}]); w = lambda n: np.log(5 / (n + 1)) + 1
check("text weights and cosine equal the formula of Appendix B.1.2", abs((V[0] @ V[1]) - w(2) ** 2 / (np.hypot(w(1), w(2)) * np.hypot(w(2), w(2)))) < 1e-12)
r, *_ = cl.classify(["numerically controlled automatic lathe", "hand saw with wooden handle"], [("robot", "automatic numerical control of a lathe"), ("tool", "a hand saw has a handle")])
check("an automatic lathe is a robot and a hand saw a tool on a toy corpus", list(r) == [True, False])

# 2. the estimator against dummy variables and the textbook formula
n = 600; g, h = rng.integers(0, 25, n), rng.integers(0, 8, n); Z = rng.normal(size=(n, 2)); u = rng.normal(size=n); X = Z @ [[1, .3], [.2, 1]] + u[:, None] + rng.normal(size=(n, 2)); y = X @ [-.2, .2] + u + g * .1
b, s, m = es.iv(y, X, Z, np.zeros((n, 0)), [g, h], g)
D = np.column_stack([pd.get_dummies(g).to_numpy(float), pd.get_dummies(h).to_numpy(float)[:, 1:]]); R, Q = np.column_stack([X, D]), np.column_stack([Z, D])
check("two-stage least squares equals the version with dummy variables", np.allclose(np.linalg.solve(Q.T @ R, Q.T @ y)[:2], b, atol=1e-7))

# 3. windows
v = pd.DataFrame({"micro": "1", "sector": "1011", "year": range(1997, 2008), "robot": 1.0, "tool": range(11)}); W = es.windows(v, [1997, 2001, 2007])
check("five-year windows add the right years", np.allclose([np.expm1(W["robot"][t].iloc[0]) for t in (1997, 2001, 2007)], [1, 5, 5]) and np.isclose(np.expm1(W["tool"][2007].iloc[0]), 6 + 7 + 8 + 9 + 10))

# 4. the whole second half, from made-up files on disk
T = pathlib.Path(tempfile.mkdtemp()); (T / "inputs/occ").mkdir(parents=True); (T / "inputs/trade").mkdir(); (T / "out").mkdir()
micros = [f"{11000 + i}" for i in range(140)]; sectors = [f"{10 + i // 6}{i % 6}1" .ljust(4, "0")[:4] for i in range(60)]; sectors = sorted(set(sectors))
json.dump([{"id": int(f"{110000 + i}1"), "microrregiao": {"id": int(m)}} for i, m in enumerate(micros)], open(T / "inputs/occ/municipios.json", "w"))
mach = [f"84{i:04d}" for i in range(20)]; other = [f"72{i:04d}" for i in range(10)]
pd.DataFrame({"sh6": mach, "robot": [1] * 8 + [0] * 12}).to_csv(T / "out/machines.csv", index=False)
pd.DataFrame({"CO_NCM": mach, "CO_SH6": mach, "CO_CGCE_N3": "110"}).to_csv(T / "inputs/trade/NCM.csv", sep=";", index=False)
years = range(1997, 2015); tar = pd.DataFrame([(p, y, float(np.clip(14 + rng.normal(0, 6) - .35 * (y - 1997) * rng.random(), 0, None))) for p in mach + other for y in years], columns=["sh96", "year", "tariff"])
tar.to_csv(T / "out/tariff96.csv", index=False); divs = sorted({s[:2] for s in sectors})
pd.DataFrame([(d, y, 14 + rng.normal()) for d in divs for y in years], columns=["div", "year", "tariff"]).to_csv(T / "out/tariff_output.csv", index=False)
cells = [(m, s) for m in micros for s in sectors]; k = len(cells); task = pd.DataFrame(cells, columns=["micro", "sector"]); task["routine"], task["manual"] = rng.uniform(20, 80, k), rng.uniform(20, 80, k); task.to_csv(T / "out/tasks_1998.csv", index=False)
W98 = {(s, p): rng.exponential() for s in sectors for p in mach + other}; tt = tar.set_index(["sh96", "year"]).tariff
avg = {(kind, s, y): np.average([tt[p, y] for p in ps], weights=[W98[s, p] for p in ps]) for kind, ps in (("r", mach[:8]), ("t", mach[8:])) for s in sectors for y in years}
MUN = {m: f"{110000 + i}" for i, m in enumerate(micros)}; A, B = -.25, .15; rowsI, E = [], []
# imports: a spell of five equal years inside each window would tie windows together, so the made-up stock itself follows the instrument each year
lr = np.zeros((k, len(years))); lt = lr.copy(); sh = np.cumsum(rng.normal(0, .15, (k, len(years))), 1)
for j, y in enumerate(years):
    zr = task.routine.to_numpy() * np.array([avg["r", s, y] for _, s in cells]) / 300; zt = task.manual.to_numpy() * np.array([avg["t", s, y] for _, s in cells]) / 300
    lr[:, j], lt[:, j] = 9 - zr + sh[:, j], 9 - .5 * zr - zt + sh[:, j]
ir, it = np.exp(lr), np.exp(lt)
for j, y in enumerate(years):
    for (kind, ps, val) in (("r", mach[:8], ir), ("t", mach[8:], it), ("o", other, np.ones_like(ir))):
        wt = np.array([[W98[s, p] for p in ps] for _, s in cells]); wt /= wt.sum(1, keepdims=True)
        if y == 1998: rowsI += [(y, MUN[c[0]], c[1], p, val[i, j] * wt[i, q]) for i, c in enumerate(cells) for q, p in enumerate(ps)]
        elif kind != "o": rowsI += [(y, MUN[c[0]], c[1], ps[0], val[i, j]) for i, c in enumerate(cells)]
Lr = np.log1p(np.array([ir[:, max(0, j - 4):j + 1].sum(1) for j in range(len(years))])).T; Lt = np.log1p(np.array([it[:, max(0, j - 4):j + 1].sum(1) for j in range(len(years))])).T
le = 6 + A * Lr + B * Lt + .8 * sh + rng.normal(0, .02, sh.shape) + rng.normal(0, 1, (k, 1))
for i, c in enumerate(cells): E += [(c[0], c[1], y, float(np.exp(le[i, j]))) for j, y in enumerate(years)] + [(c[0], c[1], 1993, float(np.exp(le[i, 0] + rng.normal(0, .1))))]
pd.DataFrame(E, columns=["micro", "sector", "year", "n"]).to_parquet(T / "out/employment.parquet"); f = T / "inputs/imports.csv"
pd.DataFrame(rowsI, columns=["year", "municipality", "sector", "sh6", "usd"]).to_csv(f, index=False)
m = pd.read_csv(T / "out/machines.csv", dtype={"sh6": str}).set_index("sh6").robot; emp = importlib.import_module("05_employment")
v, w = es.private_file(f, m, set(mach), emp.micro_map(T)); d = es.panel(T, v, w, range(2002, 2015), True); t = es.tables(d, True)
q = d.sample(300, random_state=1); dt = lambda kind: np.array([avg[kind, s, y] - avg[kind, s, y - 5] for s, y in zip(q.sector, q.year)])
check("sector tariffs equal formula (8) computed by hand", np.allclose(q.trobot, dt("r")) and np.allclose(q.ttool, dt("t")))
check("instruments equal (9) and (10): routine with robots, manual with tools", np.allclose(q.zrobot, q.routine * dt("r")) and np.allclose(q.ztool, q.manual * dt("t")))
pd.DataFrame([(2000, "110000", "1011", "840001", 5), (2000, "110000", "8411", "840002", 5), (2000, "110000", "1011", "840003", 0)], columns=["year", "municipality", "sector", "sh6", "usd"]).to_csv(T / "p.csv", index=False)
check("machines never bought by a production sector are left out when the private file is there", cl.production_products(T / "p.csv") == {"840001"})
check("no cell is lost: every region, sector and year is in the panel", len(d) == k * 13)
c5 = t[(t.outcome == "employment") & (t.column == 5)].set_index("variable")
check("column 5 gives back the planted effect of robots within three standard errors", abs(c5.coef.robot - A) < 3 * c5.se.robot and c5.se.robot < .06)
check("column 5 gives back the planted effect of tools within three standard errors", abs(c5.coef.tool - B) < 3 * c5.se.tool and c5.se.tool < .06)
o, *_ = es.iv(d.dy.to_numpy(), d[["drobot", "dtool"]].to_numpy(), d[["drobot", "dtool"]].to_numpy(), np.zeros((len(d), 0)), [d.year.to_numpy(), d.cell.to_numpy()], d.cell.to_numpy())
# the made-up shock moves robots and tools together, so its bias shows in the sum of the two effects
check("without the instruments the sum of the two effects is far from the planted sum", abs(o.sum() - (A + B)) > .1)
check("with the instruments the sum is close to the planted sum", abs(c5.coef.sum() - (A + B)) < .05)
fs = t[t.outcome.str.startswith("first") & (t.column == 5)].set_index(["outcome", "variable"]).coef
check("first stage has the planted signs", fs["first stage robots", "robot"] < 0 and fs["first stage tools", "tool"] < 0)
d2 = es.panel(T, v, w, range(2006, 2015), False); check("the version with tariffs alone runs (Table B.10)", np.isfinite(es.tables(d2, False).coef).all())
(HERE / "RESULT.txt").write_text("MADE UP, FOR EXECUTION ONLY\n" + "\n".join(res) + "\n"); shutil.rmtree(T); sys.exit(any(x.startswith("failed") for x in res))
