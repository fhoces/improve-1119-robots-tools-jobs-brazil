"""Download every public file the chain needs (no sign-in). Folders under inputs/. Every file gets a line in inputs/SOURCES.tsv.

  python3 code/01_fetch.py [--only name,name] [--max-gb 3]

Names: tables, estab, rais1998, imports, splits, tariffs, wikipedia, occupations.
rais1998 is the 1998 worker file. By default only the seven states of the North region are read; --states ALL asks for the country (524 MB).
The trade site leaves one certificate out of its answer. ca_bundle() fetches it from its issuer, GlobalSign, and accepts it only when openssl
verifies it against the roots of the certifi package, so that the site is still verified.
"""
import argparse, concurrent.futures as cf, datetime, hashlib, json, pathlib, re, subprocess, time, urllib.parse
ROOT = pathlib.Path(__file__).resolve().parents[1]; IN = ROOT / "inputs"
FTP = "ftp://ftp.mtps.gov.br/pdet/microdados/RAIS"
MDIC = "https://balanca.mdic.gov.br/balanca/bd"
NORTH = "AC AM AP PA RO RR TO".split()
ROBOTS = ["Numerical control", "Industrial robot", "Cartesian coordinate robot", "Robotic arm", "SCARA", "Articulated robot", "Parallel manipulator"]
# article names as printed in Appendix B.1.1; a title in brackets is the article's title where the printed name is not one
TOOLS = """Air hammer (fabrication)|Angle grinder|Metalworking hand tool|Axe|Mortiser|Ball-peen hammer|Multiple lining tool|Multi-tool|Beam compass|Nail gun|
Belt sander|Biscuit joiner|Paniki|Block plane|Pickaxe|Candle snuffer|Piercing saw|Card scraper|Pliers|C-clamp|Pneumatic torque wrench|Ceramic tile cutter|
Podger spanner|Porter-Cable|Circular saw|Pritchel|Clamp (tool)|Profile gauge|Claw tool|Corner chisel|Random orbital sander|Crowbar (tool)|Reciprocating saw|
Die grinder|Rivet gun|Disc cutter|Rotary hammer|Domino joiner|Drift pin|Sabre saw|Electric torque wrench|Sally saw|F-clamp|Sander|Fein Multimaster RS|
Fuller (tool)|Scissors|Hacking knife|Screw extractor|Hackle|Hacksaw|Scriber|Halligan bar|Set square|Hammer drill|Set tool|Hammer|Shear (sheet metal)|Hand saw|
Shove knife|Hand scraper|Shovel|Handspike|Slide hammer|Hand steel|Snips|Hand truck|Spike maul|Hardy tool|Spline roller|Hawk (plasterer's tool)|
Stanley Odd Jobs|Heat gun|Stone and muller|Honing steel|Hook (hand tool)|Tap wrench|Hydraulic torque wrench|Ice scraper|Thread restorer|Impact wrench|Tongs|
Jackhammer|Track saw|Jigsaw (tool)|Trash hook|Knockout punch|Upholstery hammer|Laminate trimmer|Vise|Machete|Wall chaser|Machinist square|Wire brush|
Magnetic switchable device|Workbench|Measuring rod|Wrench"""
TOOLS = [x.strip() for x in TOOLS.replace("\n", "").split("|")]
total = 0

def curl(url, path, *extra, tries=6, size=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    for k in range(tries):
        if path.exists() and (size is None or path.stat().st_size == size): return True
        cmd = ["curl", "-sS", "--max-time", "900", "--speed-limit", "1000", "--speed-time", "60", "-L", *extra, "-o", str(path)]
        if size: cmd += ["-C", "-"]
        r = subprocess.run(cmd + [url], capture_output=True, text=True)
        if r.returncode == 0 and (size is None or path.stat().st_size == size): return True
        if size is None and path.exists(): path.unlink()
        time.sleep(3 * (k + 1))
    return False

def note(url, path):
    global total
    b = path.read_bytes(); total += len(b)
    with open(IN / "SOURCES.tsv", "a") as f:
        f.write(f"{url}\t{path.relative_to(ROOT)}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\t{datetime.date.today()}\n")
    if total > LIMIT: raise SystemExit("more than --max-gb: stopped")

def get(url, path, *extra, size=None):
    new = not path.exists() or (size is not None and path.stat().st_size != size)
    ok = curl(url, path, *extra, size=size)
    print("ok" if ok else "FAILED", path.relative_to(IN), path.stat().st_size if ok else "", flush=True)
    if ok and new: note(url, path)
    return ok

def ftp_list(year):
    r = subprocess.run(["curl", "-s", "--max-time", "60", "--retry", "3", f"{FTP}/{year}/"], capture_output=True)
    return [(m[2], int(m[1])) for m in (re.match(r"\S+\s+\S+\s+(\d+)\s+(\S+)\s*$", l.strip()) for l in r.stdout.decode("latin-1").splitlines()) if m]

def web_size(url):
    r = subprocess.run(["curl", "-sSI", "--cacert", str(IN / "ca_bundle.pem"), "--retry", "4", "--retry-all-errors", url], capture_output=True, text=True)
    m = re.search(r"content-length:\s*(\d+)", r.stdout, re.I); return int(m[1]) if m else None

def mdic(path, target):
    u = f"{MDIC}/{path}"; return get(u, target, "--cacert", str(IN / "ca_bundle.pem"), size=web_size(u))

def ca_bundle():
    import certifi, tempfile
    out = IN / "ca_bundle.pem"
    if out.exists(): return
    d = pathlib.Path(tempfile.mkdtemp()); subprocess.run(["curl", "-s", "-o", str(d / "i.crt"), "http://secure.globalsign.com/cacert/acserproar46ovtlsca2025.crt"], check=True)
    subprocess.run(["openssl", "x509", "-inform", "DER", "-in", str(d / "i.crt"), "-out", str(d / "i.pem")], check=True)
    subprocess.run(["openssl", "verify", "-CAfile", certifi.where(), str(d / "i.pem")], check=True)
    out.write_text(pathlib.Path(certifi.where()).read_text() + "\n" + (d / "i.pem").read_text())

def main(a):
    ca_bundle()
    want = a.only.split(",") if a.only else "tables occupations estab rais1998 imports splits tariffs wikipedia".split()
    if "tables" in want:
        for f in ["NCM", "NCM_SH", "NCM_CGCE", "UF_MUN"]: mdic(f"tabelas/{f}.csv", IN / f"trade/{f}.csv")
        get("https://servicodados.ibge.gov.br/api/v1/localidades/municipios", IN / "occ/municipios.json")
    if "occupations" in want:
        get("https://www.onetcenter.org/dl_files/database/db_20_1_text.zip", IN / "occ/db_20_1_text.zip")
        get("https://ibs.org.pl/wp-content/uploads/2022/11/onetsoc_to_isco_cws_ibs-2.zip", IN / "occ/ibs.zip")
        get("https://econweb.ucsd.edu/muendler/download/brazil/cbo/cbo-isco-conc.csv", IN / "occ/cbo-isco-conc.csv")
    if "estab" in want:
        jobs = [(y, n, s) for y in range(1993, 2015) for n, s in ftp_list(y) if n.lower().startswith("est")]
        with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: get(f"{FTP}/{j[0]}/{j[1]}", IN / "estab" / f"ESTB{j[0]}{pathlib.Path(j[1]).suffix}", size=j[2]), jobs))
    if "rais1998" in want:
        for n, s in ftp_list(1998):
            if not n.lower().startswith("est") and (a.states == "ALL" or n[:2] in NORTH): get(f"{FTP}/1998/{n}", IN / "rais1998" / n, size=s)
    if "imports" in want:
        for y in range(1997, 2015): mdic(f"comexstat-bd/mun/IMP_{y}_MUN.csv", IN / f"trade/IMP_{y}_MUN.csv")
    if "splits" in want:      # value by 6-digit product and state, to split the 4-digit products of the municipal files
        for y in range(1997, 2015):
            q = {"flow": "import", "monthDetail": False, "period": {"from": f"{y}-01", "to": f"{y}-12"}, "metrics": ["metricFOB"],
                 "filters": [{"filter": "chapter", "values": [str(c) for c in range(82, 91)]}], "details": ["state", "subHeading"]}
            t = IN / f"trade/state_sh6_{y}.json"
            get("https://api-comexstat.mdic.gov.br/general?language=en", t, "--cacert", str(IN / "ca_bundle.pem"), "-X", "POST",
                "-H", "Content-Type: application/json", "-d", json.dumps(q))
            if not t.exists() or not json.loads(t.read_text()).get("data"): print("  no data in", t.name); t.unlink(missing_ok=True)
            time.sleep(12)
    if "tariffs" in want:
        for y in range(1997, 2015):
            get("https://wits.worldbank.org/API/V1/SDMX/V21/datasource/TRN/reporter/076/partner/000/product/all/year/"
                f"{y}/datatype/reported", IN / f"tariff/{y}.xml")
        for k in ("H2_to_H1", "H3_to_H1", "H4_to_H1"): get(f"https://wits.worldbank.org/data/public/concordance/Concordance_{k}.zip", IN / f"tariff/conc_{k}.zip")
    if "wikipedia" in want:
        f = IN / "text/wikipedia.json"; f.parent.mkdir(exist_ok=True); out = json.loads(f.read_text()) if f.exists() else {}
        for kind, n in [("robot", n) for n in ROBOTS] + [("tool", n) for n in TOOLS]:
            if n in out: continue
            q = urllib.parse.urlencode({"action": "query", "prop": "extracts|revisions", "rvprop": "ids", "explaintext": 1, "redirects": 1, "format": "json", "titles": n})
            for k in range(8):                                                  # the service limits the pace: wait as told and ask again
                r = subprocess.run(["curl", "-s", "--max-time", "40", "-w", "\n%{http_code} %header{retry-after}", "-A", "census-replication-script/1.0", "https://en.wikipedia.org/w/api.php?" + q], capture_output=True, text=True)
                body, tail = r.stdout.rsplit("\n", 1)
                if tail.startswith("200"): break
                w = tail.split()[1:]; print("waiting on", n, tail, flush=True); time.sleep(min(int(w[0]), 120) + 10 if w and w[0].isdigit() else 15)
            else: print("refused:", n, tail, flush=True); continue
            p = next(iter(json.loads(body)["query"]["pages"].values()))
            out[n] = {"kind": kind, "title": p.get("title"), "revision": (p.get("revisions") or [{}])[0].get("revid"), "text": p.get("extract", "")}
            f.write_text(json.dumps(out, indent=1)); time.sleep(8)
        note("https://en.wikipedia.org/w/api.php", f)
        print("articles", len(out), "missing:", [k for k, v in out.items() if not v["text"]])
    print(f"done, {total/1e9:.2f} GB new", flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--only"); p.add_argument("--max-gb", type=float, default=3); p.add_argument("--states", default="NORTH")
    a = p.parse_args(); LIMIT = a.max_gb * 1e9
    IN.mkdir(exist_ok=True)
    if not (IN / "SOURCES.tsv").exists(): (IN / "SOURCES.tsv").write_text("address\tfile\tbytes\tsha256\tdate\n")
    main(a)
