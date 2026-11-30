# Apache-2.0. MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Code re-grade of the pre-registered HD 125386A NEOWISE eclipse-timing test.

Rule: findings/2026-11-30-hd125386a-neowise-prereg.md (frozen before the data were fetched).
Hand grade: findings/2026-11-30-hd125386a-neowise-graded.md. This script must reproduce n, k, v,
the verdict, D1-D3 and the simultaneous-pair noise of the hand grade.

Self-contained (standard library only), so it can run in a sealed container:
    python hd125386a_neowise_grade.py --out-dir /out            (fetches IRSA)
    python hd125386a_neowise_grade.py --csv rows.csv --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request

RA, DEC = 215.32962, -61.64882
RADIUS_DEG = 0.000833
P = 3.6734168627
T0_BTJD = 389.94204          # conj0, A star behind its companion (Gaia time 2192.44204)
CONJ1 = 0.50523              # phase of conj1 after conj0
W0_HALF = 0.12               # binding window half-width (coverage 0.24)
D_HALF = 0.03                # descriptor windows
OOE_HALF = 0.10              # out-of-eclipse excludes |phi|<=0.10 and |phi-conj1|<=0.10
VISIT_GAP = 20.0             # days
PAIR_DT = 0.001              # days: exposures closer than this are "simultaneous" pairs

QUERY = ("SELECT mjd,w1mpro,w1sigmpro,qual_frame,saa_sep,moon_masked,cc_flags,nb "
         "FROM neowiser_p1bs_psd WHERE CONTAINS(POINT('ICRS',ra,dec),"
         "CIRCLE('ICRS',%.5f,%.5f,%.6f))=1 AND qual_frame>0 ORDER BY mjd" % (RA, DEC, RADIUS_DEG))


def fetch_rows(retries=4):
    url = ("https://irsa.ipac.caltech.edu/TAP/sync?FORMAT=csv&QUERY="
           + urllib.parse.quote(QUERY))
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read().decode("utf-8")
        except Exception as exc:  # IRSA times out often; retry
            last = exc
            time.sleep(10 * (i + 1))
    raise RuntimeError("IRSA fetch failed: %r" % (last,))


def parse_csv(text):
    rows = []
    for d in csv.DictReader(io.StringIO(text)):
        rows.append(d)
    return rows


def _f(x):
    try:
        if x is None or str(x).strip() == "":
            return None
        return float(x)
    except ValueError:
        return None


def apply_cuts(rows):
    """Base cuts, then FLAG-CUT only if at least 60% of the base rows survive it."""
    base = []
    for d in rows:
        m, s = _f(d.get("w1mpro")), _f(d.get("w1sigmpro"))
        q, saa = _f(d.get("qual_frame")), _f(d.get("saa_sep"))
        moon = str(d.get("moon_masked", "")).strip()
        if m is None or s is None or q is None or q <= 0:
            continue
        if saa is None or saa <= 0:
            continue
        if not moon or moon[0] != "0":
            continue
        base.append({"mjd": float(d["mjd"]), "w1": m, "sig": s,
                     "cc": str(d.get("cc_flags", "")).strip(), "nb": _f(d.get("nb"))})
    flag = [r for r in base if r["cc"][:1] == "0" and r["nb"] == 1]
    used_flag_cut = len(base) > 0 and len(flag) >= 0.6 * len(base)
    return (flag if used_flag_cut else base), used_flag_cut, len(base), len(flag)


def phase(mjd):
    btjd = mjd - 56999.5
    x = (btjd - T0_BTJD) / P
    phi = x - math.floor(x)
    if phi >= 0.5:
        phi -= 1.0
    return phi


def circ_dist(phi, centre):
    d = (phi - centre) % 1.0
    return min(d, 1.0 - d)


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def binom_tail(k, n, p):
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def visits(times, gap=VISIT_GAP):
    ts = sorted(times)
    out, cur = [], []
    for t in ts:
        if cur and t - cur[-1] >= gap:
            out.append(cur)
            cur = []
        cur.append(t)
    if cur:
        out.append(cur)
    return out


def count_visits(sel_times, all_times):
    groups = visits(all_times)
    hit = set()
    for t in sel_times:
        for i, g in enumerate(groups):
            if g[0] - 1e-9 <= t <= g[-1] + 1e-9:
                hit.add(i)
    return len(hit)


def grade(rows):
    w1 = [r["w1"] for r in rows]
    med = median(w1)
    mad = median([abs(x - med) for x in w1])
    s = 1.4826 * mad
    thr = med + max(0.04, 3 * s)
    faint = [r for r in rows if r["w1"] >= thr and r["w1"] >= med + 2.5 * r["sig"]]
    for r in rows:
        r["phi"] = phase(r["mjd"])
    inw = [r for r in faint if abs(r["phi"]) <= W0_HALF]
    n, k = len(faint), len(inw)
    v = count_visits([r["mjd"] for r in inw], [r["mjd"] for r in rows])
    p = binom_tail(k, n, 0.24) if n else 1.0
    if k >= 3 and p <= 0.001 and v >= 2:
        verdict = "PASS"
    elif (n >= 5 and p > 0.10) or (n >= 3 and k == 0):
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"

    ooe = [r["w1"] for r in rows
           if abs(r["phi"]) > OOE_HALF and circ_dist(r["phi"], CONJ1) > OOE_HALF]
    m_ooe = median(ooe)
    prim = [r["w1"] for r in rows if abs(r["phi"]) <= D_HALF]
    sec = [r["w1"] for r in rows if circ_dist(r["phi"], CONJ1) <= D_HALF]
    nul = [r["w1"] for r in rows
           if circ_dist(r["phi"], 0.25) <= D_HALF or circ_dist(r["phi"], -0.25) <= D_HALF]
    d4 = median([r["phi"] for r in inw]) if inw else None

    srt = sorted(rows, key=lambda r: r["mjd"])
    diffs = [abs(b["w1"] - a["w1"]) for a, b in zip(srt, srt[1:]) if b["mjd"] - a["mjd"] < PAIR_DT]
    pair = None
    if diffs:
        rms = math.sqrt(sum(d * d for d in diffs) / len(diffs))
        pair = {"n_pairs": len(diffs), "sigma_rms": rms / math.sqrt(2),
                "sigma_median": median(diffs) / (0.6745 * math.sqrt(2)),
                "median_catalogue_sigma": median([r["sig"] for r in rows])}
    r3 = lambda x: None if x is None else round(x, 4)
    return {
        "n_rows": len(rows), "median": r3(med), "mad": r3(mad), "s": r3(s), "faint_threshold": r3(thr),
        "n": n, "k": k, "v": v, "p": p, "verdict": verdict,
        "faint": [{"mjd": r["mjd"], "w1": r["w1"], "phi": round(r["phi"], 4)} for r in faint],
        "ooe_n": len(ooe), "ooe_median": r3(m_ooe),
        "D1": r3(median(prim) - m_ooe) if prim else None, "D1_n": len(prim),
        "D2": r3(median(sec) - m_ooe) if sec else None, "D2_n": len(sec),
        "D3": r3(median(nul) - m_ooe) if nul else None, "D3_n": len(nul),
        "D4": r3(d4), "pair_noise": pair,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    text = open(a.csv, encoding="utf-8").read() if a.csv else fetch_rows()
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "hd125386a_neowise_rows.csv"), "w", encoding="utf-8") as fh:
        fh.write(text)
    rows, used_flag, n_base, n_flag = apply_cuts(parse_csv(text))
    res = grade(rows)
    res.update({"flag_cut_used": used_flag, "n_base": n_base, "n_flag_cut": n_flag, "query": QUERY})
    with open(os.path.join(a.out_dir, "hd125386a_neowise_grade.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: res[k] for k in ("n_rows", "median", "s", "n", "k", "v", "p", "verdict",
                                          "D1", "D2", "D3", "D4")}, indent=1))


if __name__ == "__main__":
    main()
