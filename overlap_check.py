# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""overlap_check 0.1.0 - prior-listing check of MV2's Gaia-orbit eclipse claims against the Zenodo
dataset 10.5281/zenodo.24547891 (Banyal 2026, "Gaia DR3 orbital predictions and TESS eclipse
detections for long-period companions", CC BY 4.0, 26 Nov 2026).

Downloads the zip, checks its published SHA-256, unpacks every file to --out-dir/banyal/, and
reports (1) the columns and row count of each CSV, (2) the period range of eclipsing_systems.csv
if it has a period column, (3) every row of every CSV that contains one of our Gaia DR3 source ids
or TIC ids as a whole token. Stdlib only.

  python overlap_check.py --self-test
  python overlap_check.py --out-dir /out
Exit 0 ok; 2 download/checksum failure; 3 self-test failure.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile

URL = ("https://zenodo.org/records/24547891/files/tess_gaia_dr3_predictions_v1.zip?download=1")
SHA256 = "d5caeed198ee783ac9f6de494efea040e525cdb0135f369f5408ed11517e1fc3"
UA = "gaia-orbit-transits/overlap_check (MV2, Munim, Inc.; open research)"

# Our claims and open candidates (playbook table, 30 Nov 2026), plus the DR4 out-of-sample set.
TARGETS = {
    "HD 125386A": {"gaia": "5854558019550047872", "tic": "1021067547"},
    "HD 125386 (TIC alt)": {"tic": "337318750"},
    "UCAC4 468-115332": {"gaia": "4289848214689460736", "tic": "366792984"},
    "UCAC4 544-021692": {"gaia": "3350386649103238016", "tic": "429591515"},
    "HD 250735": {"tic": "400170926"},
    "BD+15 2743": {"tic": "119613818"},
    "HD 11239": {"tic": "115321276"},
    "TYC 6340-23-1": {"gaia": "6853008555751131648", "tic": "71945261"},
    "TYC 1316-1554-1": {"tic": "247947719"},
    "TYC 3384-347-1": {"tic": "470962307"},
    "BD+12 3880": {"tic": "300539729"},
    "A2 (EbA-listed control)": {"gaia": "4576721896566803072"},
    "O1": {"gaia": "4535010166315168640"},
    "O2": {"gaia": "391817260687992960"},
    "O3": {"gaia": "5890772462234597504"},
    "O4 UCAC4 174-122012": {"gaia": "5893422117806670464"},
    "O5 UCAC4 162-129072": {"gaia": "5891565832921994240"},
}


def tokens(text):
    return set(re.findall(r"\d{5,20}", text))


def find_hits(rows_text, targets=TARGETS):
    """rows_text: list of (file, line_no, text). Returns list of hits."""
    want = {}
    for name, ids in targets.items():
        for kind, v in ids.items():
            want[v] = (name, kind)
    hits = []
    for f, n, text in rows_text:
        for tok in tokens(text) & set(want):
            hits.append({"file": f, "line": n, "target": want[tok][0], "id_kind": want[tok][1],
                         "id": tok, "row": text[:400]})
    return hits


def period_range(rows):
    if not rows:
        return None
    cols = [c for c in rows[0] if c and re.fullmatch(r"(?i)(p|per|period|period_d|p_d|period_days|"
                                                        r"p_orb|porb|period_gaia|gaia_period)", c.strip())]
    out = {}
    for c in cols:
        vals = []
        for r in rows:
            try:
                vals.append(float(r[c]))
            except (TypeError, ValueError):
                pass
        if vals:
            vals.sort()
            out[c] = {"n": len(vals), "min": vals[0], "median": vals[len(vals) // 2],
                      "max": vals[-1], "n_below_15d": sum(1 for v in vals if v < 15.0)}
    return out


def get(url, tries=5):
    last = None
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("retry", a + 1, repr(exc)[:160], flush=True)
            time.sleep(10 * (a + 1))
    raise RuntimeError("download failed: %r" % (last,))


def self_test():
    ok = []
    hits = find_hits([("x.csv", 2, "5854558019550047872,215.3,-61.6"),
                      ("x.csv", 3, "TIC 10210675470,1.0"), ("y.csv", 4, "a,1021067547,b")])
    ok.append(len(hits) == 2 and hits[0]["target"] == "HD 125386A" and hits[1]["id_kind"] == "tic")
    pr = period_range([{"period": "3.5"}, {"period": "20"}, {"period": "x"}, {"period": "100"}])
    ok.append(pr["period"]["n"] == 3 and pr["period"]["min"] == 3.5 and pr["period"]["max"] == 100.0
              and pr["period"]["n_below_15d"] == 1)
    return all(ok), [i for i, x in enumerate(ok) if not x]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    if a.self_test:
        good, bad = self_test()
        print("SELF_TEST", "PASS" if good else "FAIL", bad)
        return 0 if good else 3
    try:
        raw = get(URL)
    except RuntimeError as exc:
        print("DATA UNAVAILABLE", exc)
        return 2
    sha = hashlib.sha256(raw).hexdigest()
    print("zip bytes", len(raw), "sha256", sha, "expected", SHA256, flush=True)
    if sha != SHA256:
        print("CHECKSUM MISMATCH")
        return 2
    dest = os.path.join(a.out_dir, "banyal")
    os.makedirs(dest, exist_ok=True)
    report = {"url": URL, "sha256": sha, "files": {}, "hits": [], "period_range": None}
    rows_text = []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            data = z.read(info.filename)
            base = os.path.basename(info.filename)
            with open(os.path.join(dest, base), "wb") as fh:
                fh.write(data)
            text = data.decode("utf-8", "replace")
            entry = {"bytes": len(data)}
            if base.endswith(".csv"):
                rows = list(csv.DictReader(io.StringIO(text)))
                entry["n_rows"] = len(rows)
                entry["columns"] = list(rows[0].keys()) if rows else []
                if base == "eclipsing_systems.csv":
                    report["period_range"] = period_range(rows)
            for n, line in enumerate(text.splitlines(), 1):
                rows_text.append((base, n, line))
            report["files"][base] = entry
    report["hits"] = find_hits(rows_text)
    with open(os.path.join(a.out_dir, "banyal_overlap.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    print(json.dumps({k: report[k] for k in ("files", "period_range")}, indent=1))
    print("HITS", len(report["hits"]))
    for h in report["hits"]:
        print("HIT", h["target"], h["id_kind"], h["id"], h["file"], "line", h["line"])
    readme = os.path.join(dest, "README.md")
    if os.path.exists(readme):
        with open(readme, encoding="utf-8", errors="replace") as fh:
            print("----- README.md -----")
            print(fh.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
