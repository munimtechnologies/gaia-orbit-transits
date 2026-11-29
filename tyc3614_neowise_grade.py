# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name; not yet checked by a human expert.
"""Code grade of findings/2026-11-29-tyc3614-neowise-prereg.md (TYC 3614-1907-1, NEOWISE W1).

Standard library only. Fetches the frozen IRSA query itself, applies the frozen cuts and the
binding test T, and compares with the hand grade (n = 26, k = 23, k0 = 9, PASS).
The pre-registration text binds over this code.
"""
import argparse
import csv
import io
import json
import math
import os
import statistics
import time
import urllib.parse
import urllib.request

VERSION = "0.1.0"
RA, DEC = 333.69399, 50.52870
RADIUS_DEG = 0.000833
P = 3.3597641
CONJ0_BTJD = 388.7102
CONJ1_PHASE = 0.4898
HALF = 0.10
OUT_GAP = 0.15
VISIT_GAP_D = 20.0
MJD_TO_BTJD = 56999.5
HAND = {"n": 26, "k": 23, "k0": 9, "verdict": "PASS"}

COLUMNS = "mjd,w1mpro,w1sigmpro,qual_frame,cc_flags,nb,moon_masked,saa_sep"


def query_url():
    q = ("SELECT " + COLUMNS + " FROM neowiser_p1bs_psd WHERE CONTAINS(POINT('ICRS',ra,dec),"
         "CIRCLE('ICRS',%.5f,%.5f,%.6f))=1 ORDER BY mjd" % (RA, DEC, RADIUS_DEG))
    return "https://irsa.ipac.caltech.edu/TAP/sync?" + urllib.parse.urlencode({"FORMAT": "csv", "QUERY": q})


def phase(btjd):
    """Orbital phase in [0, 1) with conj0 (predicted primary eclipse) at 0."""
    return ((btjd - CONJ0_BTJD) / P) % 1.0


def circ_dist(a, b):
    d = abs((a - b) % 1.0)
    return min(d, 1.0 - d)


def binom_tail(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def _f(x):
    try:
        if x is None or str(x).strip() == "":
            return None
        return float(x)
    except ValueError:
        return None


def basic_cuts(rows):
    keep = []
    for r in rows:
        w, s, q = _f(r.get("w1mpro")), _f(r.get("w1sigmpro")), _f(r.get("qual_frame"))
        saa = _f(r.get("saa_sep"))
        moon = str(r.get("moon_masked") or "").strip()
        if w is None or s is None or q is None or q <= 0:
            continue
        if saa is None or saa <= 0:
            continue
        if not moon or moon[0] != "0":
            continue
        keep.append(r)
    return keep


def flag_cut(rows):
    """[FLAG-CUT]: cc_flags[0]=='0' and nb==1 unless fewer than 60% of rows pass; then no flag cut."""
    def ok(r):
        cc = str(r.get("cc_flags") or "").strip()
        nb = _f(r.get("nb"))
        return bool(cc) and cc[0] == "0" and nb == 1
    passing = [r for r in rows if ok(r)]
    frac = len(passing) / len(rows) if rows else 0.0
    if frac < 0.60:
        return rows, {"applied": False, "fraction_passing": frac}
    return passing, {"applied": True, "fraction_passing": frac}


def grade(points):
    """points: list of (btjd, w1, w1sig). Returns the binding test T and descriptors."""
    mags = [w for _, w, _ in points]
    med = statistics.median(mags)
    mad = statistics.median([abs(w - med) for w in mags])
    s = 1.4826 * mad
    thresh = med + max(0.04, 3 * s)
    faint = [(t, w, e) for t, w, e in points if w >= thresh - 1e-9 and w >= med + 2.5 * e - 1e-9]
    n = len(faint)
    inw = []
    k0 = 0
    for t, w, e in faint:
        ph = phase(t)
        if circ_dist(ph, 0.0) <= HALF:
            inw.append(t)
            k0 += 1
        elif circ_dist(ph, CONJ1_PHASE) <= HALF:
            inw.append(t)
    k = len(inw)
    inw.sort()
    visits = 0
    last = None
    for t in inw:
        if last is None or t - last >= VISIT_GAP_D:
            visits += 1
        last = t
    p = binom_tail(k, n, 2 * 2 * HALF)
    if k >= 3 and p <= 0.001 and k0 >= 1 and visits >= 2:
        verdict = "PASS"
    elif (n >= 5 and p > 0.10) or (n >= 3 and k == 0):
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"

    def med_or_none(xs):
        return statistics.median(xs) if xs else None
    out_rows = [w for t, w, _ in points
                if circ_dist(phase(t), 0.0) > OUT_GAP and circ_dist(phase(t), CONJ1_PHASE) > OUT_GAP]
    m_out = med_or_none(out_rows)

    def d_at(c):
        xs = [w for t, w, _ in points if circ_dist(phase(t), c) <= HALF]
        m = med_or_none(xs)
        return None if (m is None or m_out is None) else m - m_out
    return {
        "n_points": len(points), "median": med, "mad": mad, "s": s, "faint_threshold": thresh,
        "n": n, "k": k, "k0": k0, "k1": k - k0, "visits": visits, "p": p, "verdict": verdict,
        "D1_conj0": d_at(0.0), "D2_conj1": d_at(CONJ1_PHASE),
        "D3_null_025": d_at(0.25), "D3_null_075": d_at(0.75),
        "faint": [{"btjd": t, "w1": w, "w1sig": e, "phase": phase(t)} for t, w, e in faint],
    }


def fetch(url, tries=4):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read().decode("utf-8")
        except Exception as exc:  # network retries only
            last = exc
            time.sleep(10 * (i + 1))
    raise RuntimeError("IRSA fetch failed: %r" % (last,))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    text = fetch(query_url())
    rows = list(csv.DictReader(io.StringIO(text)))
    kept = basic_cuts(rows)
    kept, fc = flag_cut(kept)
    pts = [(_f(r["mjd"]) - MJD_TO_BTJD, _f(r["w1mpro"]), _f(r["w1sigmpro"])) for r in kept]
    res = grade(pts)
    res.update({"version": VERSION, "rows_returned": len(rows), "rows_kept": len(kept), "flag_cut": fc,
                "hand": HAND,
                "matches_hand": all(res[x] == HAND[x] for x in ("n", "k", "k0", "verdict"))})
    with open(os.path.join(a.out_dir, "tyc3614_neowise_grade.json"), "w") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(a.out_dir, "tyc3614_neowise_kept.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["btjd", "w1mpro", "w1sigmpro", "phase"])
        for t, w, e in pts:
            wr.writerow(["%.8f" % t, w, e, "%.5f" % phase(t)])
    print(json.dumps({x: res[x] for x in ("rows_returned", "rows_kept", "median", "mad", "n", "k", "k0",
                                          "visits", "p", "verdict", "matches_hand")}))


if __name__ == "__main__":
    main()
