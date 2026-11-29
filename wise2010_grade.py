# wise2010_grade.py 0.1.0 -- MV2, Munim, Inc. Apache-2.0.
# Code re-grade of findings/2026-11-29-neowise-pair-wise2010-prereg.md: are TYC 3384-347-1 and TYC 1316-1554-1
# faint in the 2010-2011 WISE single exposures at the eclipse times frozen from NEOWISE? Made with AI agents.
# Usage: python wise2010_grade.py --csv wise2010_exposures.csv --out-dir /out [--refetch]
import argparse
import csv
import io
import json
import math
import os
import statistics
import sys
import urllib.parse
import urllib.request

VERSION = "0.1.0"
TABLES = ["allsky_4band_p1bs_psd", "allsky_3band_p1bs_psd", "allsky_2band_p1bs_psd"]
COLS = ["mjd", "w1mpro", "w1sigmpro", "qual_frame", "cc_flags", "nb", "na", "saa_sep", "moon_masked"]

STARS = {
    "TYC 3384-347-1": dict(ra=96.98320, dec=49.95867, P=4.000757, T0=389.4197, sec=0.5007,
                           half=0.050, inner=0.012, inner_sec=True),
    "TYC 1316-1554-1": dict(ra=88.14925, dec=17.68859, P=1.6261734, T0=387.9711, sec=0.488,
                            half=0.075, inner=0.025, inner_sec=False),
}
CONE_DEG = 0.000833


def btjd(mjd):
    return mjd - 56999.5


def phase(t, P, T0):
    f = ((t - T0) / P) % 1.0
    if f > 0.5:
        f -= 1.0
    return f


def circ(a, b):
    d = (a - b) % 1.0
    return min(d, 1.0 - d)


def passes_cuts(r):
    try:
        if int(float(r["qual_frame"])) <= 0:
            return False
        if int(float(r["nb"])) != 1 or int(float(r["na"])) != 0:
            return False
        if float(r["saa_sep"]) <= 0:
            return False
        if not str(r["cc_flags"]).startswith("0") or not str(r["moon_masked"]).startswith("0"):
            return False
        float(r["w1mpro"]); float(r["w1sigmpro"])
    except (ValueError, TypeError, KeyError):
        return False
    return True


def binom_tail(k, n, p):
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def grade_star(name, rows):
    cfg = STARS[name]
    kept = [r for r in rows if passes_cuts(r)]
    if len(kept) < 10:
        return dict(star=name, kept=len(kept), verdict="UNTESTED")
    mags = [float(r["w1mpro"]) for r in kept]
    m0 = statistics.median(mags)
    s = 1.4826 * statistics.median([abs(m - m0) for m in mags])
    T = max(2.5 * s, 0.04)
    P, T0, sec, half = cfg["P"], cfg["T0"], cfg["sec"], cfg["half"]
    w = 4 * half
    pts = []
    for r in kept:
        t = btjd(float(r["mjd"]))
        f = phase(t, P, T0)
        dp, ds = circ(f, 0.0), circ(f, sec)
        which = "primary" if dp <= half else ("secondary" if ds <= half else "")
        x = (t - T0) / P
        cyc = round(x) if which == "primary" else (round(x - sec) if which == "secondary" else None)
        inner = (dp <= cfg["inner"]) or (cfg["inner_sec"] and ds <= cfg["inner"])
        d = float(r["w1mpro"]) - m0
        pts.append(dict(mjd=float(r["mjd"]), dmag=round(d, 4), phase=round(f, 5), window=which,
                        cycle=cyc, inner=inner, faint=(d >= T - 1e-9)))
    n = sum(p["faint"] for p in pts)
    infaint = [p for p in pts if p["faint"] and p["window"]]
    k = len(infaint)
    frac = sum(1 for p in pts if p["window"]) / len(pts)
    w_eff = max(w, frac)
    pval = binom_tail(k, n, w_eff) if n > 0 else 1.0
    events = {(p["window"], p["cycle"]) for p in infaint}
    inner_pts = [p for p in pts if p["inner"]]
    confirmed = pval < 1e-3 and len(events) >= 2
    fail = (n >= 5 and k / n <= 2 * w_eff) or (len(inner_pts) >= 3 and not any(p["faint"] for p in inner_pts))
    verdict = "SPLIT" if (confirmed and fail) else ("CONFIRMED" if confirmed else ("FAIL" if fail else "INCONCLUSIVE"))
    return dict(star=name, kept=len(kept), m0=round(m0, 4), s=round(s, 4), T=round(T, 4), n=n, k=k,
                k_primary=sum(1 for p in infaint if p["window"] == "primary"),
                k_secondary=sum(1 for p in infaint if p["window"] == "secondary"),
                w=w, frac_in_window=round(frac, 4), w_eff=round(w_eff, 4), p=pval, events=len(events),
                inner_n=len(inner_pts), inner_faint=sum(p["faint"] for p in inner_pts), verdict=verdict,
                points=pts)


def fetch(table, ra, dec):
    q = ("SELECT " + ",".join(COLS) + " FROM " + table +
         " WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',%.5f,%.5f,%.6f))=1 ORDER BY mjd" % (ra, dec, CONE_DEG))
    url = "https://irsa.ipac.caltech.edu/TAP/sync?" + urllib.parse.urlencode({"FORMAT": "csv", "QUERY": q})
    last = None
    for _ in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                return list(csv.DictReader(io.StringIO(resp.read().decode("utf-8"))))
        except Exception as e:  # retry: IRSA times out often
            last = e
    raise RuntimeError("IRSA fetch failed for %s: %s" % (table, last))


def load_csv(path):
    by = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            by.setdefault(r["star"], []).append(r)
    return by


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--refetch", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    committed = load_csv(a.csv)
    out = dict(version=VERSION, prereg="findings/2026-11-29-neowise-pair-wise2010-prereg.md", stars=[])
    for name, cfg in STARS.items():
        rows = committed.get(name, [])
        res = grade_star(name, rows)
        res["source"] = "committed csv"
        if a.refetch:
            try:
                fresh = []
                for tb in TABLES:
                    fresh += fetch(tb, cfg["ra"], cfg["dec"])
                key = lambda r: (round(float(r["mjd"]), 5), round(float(r["w1mpro"]), 3))
                res["refetch_rows"] = len(fresh)
                res["refetch_matches_csv"] = sorted(map(key, fresh)) == sorted(map(key, rows))
                rf = grade_star(name, fresh)
                res["refetch_verdict"] = rf["verdict"]
                res["refetch_n_k_p"] = [rf.get("n"), rf.get("k"), rf.get("p")]
            except Exception as e:
                res["refetch_error"] = str(e)
        out["stars"].append(res)
        print("%s %s n=%s k=%s w_eff=%s p=%.4g inner=%s/%s refetch_match=%s" % (
            name, res["verdict"], res.get("n"), res.get("k"), res.get("w_eff"), res.get("p", float("nan")),
            res.get("inner_faint"), res.get("inner_n"), res.get("refetch_matches_csv")))
    with open(os.path.join(a.out_dir, "wise2010_grade.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
