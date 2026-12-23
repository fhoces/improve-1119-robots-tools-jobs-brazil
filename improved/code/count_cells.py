"""Number of region-sector-year cells for each set of years t, before any estimate is seen, against the paper's 204,070 and 11,692."""
import pathlib, numpy as np, pandas as pd
R = pathlib.Path(__file__).resolve().parents[1]; E = pd.read_parquet(R / "out/employment.parquet"); e = E.pivot_table(index=["micro", "sector"], columns="year", values="n"); h = e > 0
pre = h[1993] & h[1997]; L = [f"cells with workers in 1993 and 1997: {int(pre.sum())} ({E[E.year==1993].sector.nunique()} sectors reachable from the 1993 code) (paper, Table B.4: 11,692)",
     f"cells with workers in 1994 and 1997: {int((h[1994] & h[1997]).sum())}"]
for lo in range(1998, 2008):
    n = {k: sum(int((h[t] & h[t - 5] & c).sum()) for t in range(lo, 2015)) for k, c in (("93", pre), ("94", h[1994] & h[1997]), ("any", h[1997] | True))}
    L.append(f"t = {lo} to 2014: {n['93']} with 1993 and 1997, {n['94']} with 1994 and 1997, {n['any']} with no rule on earlier years (paper 204,070)")
(R / "out/count_cells.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))
