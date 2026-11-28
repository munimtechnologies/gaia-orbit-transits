# neowise_grade.py - pre-registered NEOWISE eclipse-timing test (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Rule: findings/2026-11-28-ztf-cands-neowise-prereg.md. Made with AI agents working in MV2's name.
"""Fetch NEOWISE-R single-exposure W1 photometry from IRSA TAP and grade whether faint exposures
fall at the eclipse times of a frozen ephemeris. Standard library only."""
import csv
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

VERSION = "0.1.0"
TAP = "https://irsa.ipac.caltech.edu/TAP/sync"
COLS = "mjd,w1mpro,w1sigmpro,qual_frame,cc_flags,nb,na,saa_sep,moon_masked"

TARGETS = [
    {"star": "TYC 2091-796-1", "gaia": "4576721896566803072", "ra": 271.201770, "dec": 22.549160,
     "t0": 395.4568, "p": 12.421463, "windows": [[0.0, 0.02], [0.3936, 0.02]], "k_s": 3.0, "floor": 0.05,
     "dense_check": True},
    {"star": "UCAC4 677-002225", "gaia": "391817260687992960", "ra": 5.902765, "dec": 45.249657,
     "t0": 395.2982, "p": 11.363060, "windows": [[0.0, 0.02]], "k_s": 2.5, "floor": 0.04,
     "dense_check": False},
    {"star": "UCAC4 583-070217", "gaia": "4535010166315168640", "ra": 283.910211, "dec": 26.408067,
     "t0": 2929.0475, "p": 3.100431, "windows": [[0.0, 0.02]], "k_s": 2.5, "floor": 0.04,
     "dense_check": False},
]


def query_url(ra, dec, radius_deg=3.0 / 3600):
    q = ("SELECT %s FROM neowiser_p1bs_psd WHERE CONTAINS(POINT('ICRS',ra,dec),"
         "CIRCLE('ICRS',%.6f,%.6f,%.6f))=1" % (COLS, ra, dec, radius_deg))
    return TAP + "?" + urllib.parse.urlencode({"QUERY": q, "FORMAT": "csv"})


def fetch(ra, dec, tries=5):
    url = query_url(ra, dec)
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=600) as r:
                text = r.read().decode("utf-8", "replace")
            if not text.startswith("mjd"):
                raise RuntimeError("IRSA returned no CSV: " + text[:200])
            return list(csv.DictReader(io.StringIO(text)))
        except Exception as e:  # network retries
            last = e
            time.sleep(20 * (i + 1))
    raise RuntimeError("IRSA fetch failed: %s" % last)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def good_rows(rows):
    """Frozen cuts. A column missing from the table drops that cut (reported)."""
    out, dropped = [], set()
    for r in rows:
        w, s, q = _f(r.get("w1mpro")), _f(r.get("w1sigmpro")), _f(r.get("qual_frame"))
        if w is None or s is None or q is None or q <= 0:
            continue
        ok = True
        for col, test in (("cc_flags", lambda v: v[:1] == "0"), ("moon_masked", lambda v: v[:1] == "0"),
                          ("nb", lambda v: _f(v) == 1), ("na", lambda v: _f(v) == 0),
                          ("saa_sep", lambda v: (_f(v) or 0) > 0)):
            if col not in r or r[col] is None:
                dropped.add(col)
                continue
            if not test(str(r[col]).strip()):
                ok = False
        if ok:
            out.append({"mjd": float(r["mjd"]), "w1": w, "sig": s, "qual": q})
    return out, sorted(dropped)


def median(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def wrap(d):
    d = d % 1.0
    return d - 1.0 if d > 0.5 else d


def offset(mjd, t0, p):
    return wrap(((mjd - 56999.5) - t0) / p)


def in_windows(d, windows):
    return any(abs(wrap(d - c)) <= h + 1e-12 for c, h in windows)


def visits(mjds, gap=10.0):
    ids, v, last = [], -1, None
    for t in mjds:
        if last is None or t - last > gap:
            v += 1
        ids.append(v)
        last = t
    return ids


def binom_tail(k, n, w):
    return sum(math.comb(n, j) * w ** j * (1 - w) ** (n - j) for j in range(k, n + 1))


def grade(rows, tgt):
    rows = sorted(rows, key=lambda r: r["mjd"])
    w1 = [r["w1"] for r in rows]
    m0 = median(w1)
    s = 1.4826 * median([abs(x - m0) for x in w1])
    thr = max(tgt["k_s"] * s, tgt["floor"])
    vid = visits([r["mjd"] for r in rows])
    win = tgt["windows"]
    wfrac = sum(2 * h for _, h in win)
    faint, inwin_all = [], 0
    dense = {}
    for r, v in zip(rows, vid):
        d = offset(r["mjd"], tgt["t0"], tgt["p"])
        r["d"], r["visit"] = d, v
        r["faint"] = (r["w1"] - m0) >= thr - 1e-9
        r["in"] = in_windows(d, win)
        inwin_all += r["in"]
        if r["faint"]:
            faint.append(r)
        if tgt.get("dense_check") and abs(wrap(d - win[0][0])) <= 0.005:
            dense.setdefault(v, []).append(r)
    n = len(faint)
    k = sum(r["in"] for r in faint)
    kvis = len({r["visit"] for r in faint if r["in"]})
    p = binom_tail(k, n, wfrac) if n else 1.0
    emp = inwin_all / len(rows) if rows else 0.0
    p_emp = binom_tail(k, n, emp) if n else 1.0
    dense_fail = [v for v, rr in dense.items() if len(rr) >= 2 and not any(x["faint"] for x in rr)]
    if p < 1e-3 and kvis >= 2 and not dense_fail:
        verdict = "CONFIRMED"
    elif (n >= 5 and k / n <= 2 * wfrac) or dense_fail:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    ins = [r["w1"] for r in rows if r["in"]]
    outs = [r["w1"] for r in rows if not r["in"]]
    return {"star": tgt["star"], "n_good": len(rows), "median_w1": round(m0, 4), "s": round(s, 4),
            "threshold": round(thr, 4), "n_faint": n, "k_in_window": k, "visits_with_k": kvis,
            "window_fraction": wfrac, "p_binom": p, "empirical_fraction": round(emp, 4), "p_empirical": p_emp,
            "dense_fail_visits": dense_fail,
            "median_in_minus_out": round(median(ins) - median(outs), 4) if ins and outs else None,
            "faint": [{"mjd": r["mjd"], "w1": r["w1"], "d": round(r["d"], 5), "in": r["in"],
                       "visit": r["visit"]} for r in faint],
            "verdict": verdict}


HAND = {"TYC 2091-796-1": "CONFIRMED", "UCAC4 677-002225": "INCONCLUSIVE", "UCAC4 583-070217": "INCONCLUSIVE"}


def main(argv):
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    os.makedirs(out, exist_ok=True)
    res = []
    for t in TARGETS:
        raw = fetch(t["ra"], t["dec"])
        with open(os.path.join(out, "neowise_%s.csv" % t["gaia"]), "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(raw[0].keys()) if raw else COLS.split(","))
            wr.writeheader()
            wr.writerows(raw)
        rows, dropped = good_rows(raw)
        g = grade(rows, t)
        g["n_raw"], g["cuts_dropped"], g["hand_verdict"] = len(raw), dropped, HAND.get(t["star"])
        g["agrees_with_hand"] = g["verdict"] == g["hand_verdict"]
        res.append(g)
        print(t["star"], g["verdict"], "n=%d k=%d visits=%d p=%.3g" % (g["n_faint"], g["k_in_window"],
              g["visits_with_k"], g["p_binom"]))
    with open(os.path.join(out, "neowise_grade.json"), "w") as fh:
        json.dump({"version": VERSION, "results": res}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
