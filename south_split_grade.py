# south_split_grade.py - NEOWISE time-split eclipse test of southern Gaia flags (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Rules: findings/2026-11-29-south-neowise-split-prereg.md + amendment-1 (cuts) + amendment-2 (frozen
# ephemerides). Made with AI agents working in MV2's name. Standard library only.
"""Re-grade the hand-graded time-split test: fetch NEOWISE-R W1 single exposures before and after
MJD 58600, apply the amended cuts, recompute the training baseline and a non-binding stage-1 period
search, and grade stage 2 against the FROZEN Amendment-2 ephemerides."""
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
SPLIT = 58600.0
HALF = 0.04          # stage-2 window half-width (orbits)
NULL_W = 0.16        # two windows of 0.08
FIT_HALF = 0.02      # stage-1 match half-width
EVENT_GAP = 0.25     # d, faint exposures chained into one event
TWIN_DT = 0.001      # d

STARS = [
    {"id": "A", "star": "UCAC4 153-142748", "gaia": "5890772462234597504", "ra": 216.912893,
     "dec": -59.514883, "p_gaia": 6.03788306, "e_p": 0.00072, "tc1": 392.8831, "sec_gaia": 0.5845,
     "frozen": {"nb": 2, "m0": 10.514, "thr": 0.076, "p": 6.03788306, "t": 394.7187, "sec": 0.5845}},
    {"id": "B", "star": "UCAC4 174-122012", "gaia": "5893422117806670464", "ra": 221.523587,
     "dec": -55.342094, "p_gaia": 7.33982423, "e_p": 0.00279, "tc1": 388.7292, "sec_gaia": 0.5623,
     "frozen": {"nb": 1, "m0": 11.193, "thr": 0.063, "p": 7.33982423, "t": 388.6061, "sec": 0.5733}},
    {"id": "C", "star": "UCAC4 162-129072", "gaia": "5891565832921994240", "ra": 218.172603,
     "dec": -57.707776, "p_gaia": 5.40209195, "e_p": 0.00243, "tc1": 388.5621, "sec_gaia": 0.6328,
     "frozen": {"nb": 1, "m0": 10.967, "thr": 0.0667, "p": 5.40044161, "t": 388.6289, "sec": 0.6628}},
]
HAND = {"A": {"n": 2, "k": 0, "verdict": "INCONCLUSIVE"},
        "B": {"n": 5, "k": 1, "verdict": "FAIL"},
        "C": {"n": 9, "k": 2, "verdict": "FAIL"}}


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def wrap(d):
    d = d % 1.0
    return d - 1.0 if d > 0.5 else d


def phase(mjd, t, p):
    return wrap(((mjd - 56999.5) - t) / p)


def in_window(d, sec, half=HALF):
    return abs(wrap(d)) <= half + 1e-12 or abs(wrap(d - sec)) <= half + 1e-12


def median(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def passes_cuts(r, nb_mode):
    """Amendment-1 cuts for one raw row (dict of strings)."""
    w, s, q = _f(r.get("w1mpro")), _f(r.get("w1sigmpro")), _f(r.get("qual_frame"))
    if w is None or s is None or q is None or q <= 0:
        return False
    cc = str(r.get("cc_flags") or "").strip()
    if cc[:1] not in ("0", "h"):
        return False
    if _f(r.get("nb")) != nb_mode or _f(r.get("na")) != 0:
        return False
    if (_f(r.get("saa_sep")) or 0) <= 0:
        return False
    return str(r.get("moon_masked") or "").strip()[:1] == "0"


def nb_mode_of(rows):
    """Most common nb among rows passing every cut except nb (stage-1 rows only)."""
    counts = {}
    for r in rows:
        nb = _f(r.get("nb"))
        if nb is not None and passes_cuts(r, nb):
            counts[nb] = counts.get(nb, 0) + 1
    return max(sorted(counts), key=lambda k: counts[k]) if counts else None


def good_rows(raw, nb_mode):
    kept = sorted(({"mjd": float(r["mjd"]), "w1": float(r["w1mpro"])} for r in raw
                   if passes_cuts(r, nb_mode)), key=lambda x: x["mjd"])
    drop = set()
    for i in range(len(kept) - 1):
        if kept[i + 1]["mjd"] - kept[i]["mjd"] <= TWIN_DT:
            drop.update((i, i + 1))
    return [r for i, r in enumerate(kept) if i not in drop]


def baseline(rows):
    w = [r["w1"] for r in rows]
    m0 = median(w)
    mad = median([abs(x - m0) for x in w])
    s = 1.4826 * mad
    return m0, s, max(2.5 * s, 0.04)


def events(rows, m0, thr, gap_visit=10.0):
    """Faint exposures chained within a visit (<= EVENT_GAP apart); event = its faintest exposure."""
    out, cur, last_t = [], None, None
    for r in sorted(rows, key=lambda x: x["mjd"]):
        if not (r["w1"] - m0 >= thr - 1e-9):
            continue
        if cur is not None and r["mjd"] - last_t <= EVENT_GAP:
            cur.append(r)
        else:
            if cur:
                out.append(cur)
            cur = [r]
        last_t = r["mjd"]
    if cur:
        out.append(cur)
    res = []
    for ev in out:
        f = max(ev, key=lambda x: x["w1"])
        res.append({"mjd": f["mjd"], "w1": f["w1"], "n_exp": len(ev)})
    # visit ids (gap > gap_visit days)
    vid, last = -1, None
    for e in res:
        if last is None or e["mjd"] - last > gap_visit:
            vid += 1
        e["visit"] = vid
        last = e["mjd"]
    return res


def binom_tail(k, n, w):
    return sum(math.comb(n, j) * w ** j * (1 - w) ** (n - j) for j in range(k, n + 1))


def grade_events(evs, t, p, sec):
    for e in evs:
        e["phase"] = round(phase(e["mjd"], t, p), 5)
        e["in"] = in_window(e["phase"], sec)
    n = len(evs)
    k = sum(e["in"] for e in evs)
    kvis = len({e["visit"] for e in evs if e["in"]})
    pv = binom_tail(k, n, NULL_W) if n else 1.0
    if pv <= 1e-3 and kvis >= 3:
        verdict = "CONFIRMED"
    elif n >= 4 and k / n <= 2 * NULL_W + 1e-12:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    return {"n": n, "k": k, "visits_with_k": kvis, "p_binom": pv, "verdict": verdict, "events": evs}


def stage1_search(evs, st):
    """Non-binding re-run of the stage-1 fit on a grid. Returns best match count and the solution
    closest to Gaia's period."""
    if len(evs) < 2:
        return {"best": len(evs), "p": None}
    p0, ep = st["p_gaia"], st["e_p"]
    base = [((e["mjd"] - 56999.5) - st["tc1"]) / p0 for e in evs]
    nmax = max(abs(b) for b in base) or 1.0
    step = 0.002 * p0 / nmax
    m = int(10 * ep / step) + 1
    best = (-1, None)
    for i in range(-m, m + 1):
        p = p0 + i * step
        if abs(p - p0) > 10 * ep:
            continue
        ph = [((e["mjd"] - 56999.5) - st["tc1"]) / p for e in evs]
        for ci in range(250):
            c = ci / 250.0
            prim = [abs(wrap(x - c)) <= FIT_HALF for x in ph]
            cnt0 = sum(prim)
            bsec = 0
            for si in range(-6, 7):
                s = st["sec_gaia"] + si * 0.005
                bsec = max(bsec, sum(1 for x, pm in zip(ph, prim)
                                     if not pm and abs(wrap(x - c - s)) <= FIT_HALF))
            cnt = cnt0 + bsec
            if cnt > best[0] or (cnt == best[0] and abs(p - p0) < abs(best[1] - p0)):
                best = (cnt, p)
    return {"best": best[0], "p": best[1]}


def query_url(ra, dec, where):
    q = ("SELECT %s FROM neowiser_p1bs_psd WHERE CONTAINS(POINT('ICRS',ra,dec),"
         "CIRCLE('ICRS',%.6f,%.6f,%.6f))=1 AND %s ORDER BY mjd" % (COLS, ra, dec, 3.0 / 3600, where))
    return TAP + "?" + urllib.parse.urlencode({"QUERY": q, "FORMAT": "csv"})


def fetch(ra, dec, where, tries=6):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(query_url(ra, dec, where), timeout=600) as r:
                text = r.read().decode("utf-8", "replace")
            if not text.startswith("mjd"):
                raise RuntimeError("IRSA returned no CSV: " + text[:200])
            return list(csv.DictReader(io.StringIO(text)))
        except Exception as e:  # network retries
            last = e
            time.sleep(20 * (i + 1))
    raise RuntimeError("IRSA fetch failed: %s" % last)


def main(argv):
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    os.makedirs(out, exist_ok=True)
    res = []
    for st in STARS:
        fr = st["frozen"]
        train_raw = fetch(st["ra"], st["dec"], "mjd<%.1f" % SPLIT)
        test_raw = fetch(st["ra"], st["dec"], "mjd>=%.1f" % SPLIT)
        for name, raw in (("train", train_raw), ("test", test_raw)):
            with open(os.path.join(out, "neowise_%s_%s.csv" % (st["id"], name)), "w", newline="") as fh:
                wr = csv.DictWriter(fh, fieldnames=COLS.split(","), extrasaction="ignore")
                wr.writeheader()
                wr.writerows(raw)
        nbm = nb_mode_of(train_raw)
        tr = good_rows(train_raw, fr["nb"])
        m0, s, thr = baseline(tr)
        tr_ev = events(tr, m0, thr)
        s1 = stage1_search(tr_ev, st)
        te = good_rows(test_raw, fr["nb"])
        g = grade_events(events(te, fr["m0"], fr["thr"]), fr["t"], fr["p"], fr["sec"])
        g.update({"id": st["id"], "star": st["star"], "gaia": st["gaia"], "n_raw_train": len(train_raw),
                  "n_raw_test": len(test_raw), "n_good_train": len(tr), "n_good_test": len(te),
                  "nb_mode_code": nbm, "nb_mode_frozen": fr["nb"],
                  "train_m0": round(m0, 4), "train_s": round(s, 4), "train_thr": round(thr, 4),
                  "frozen_m0": fr["m0"], "frozen_thr": fr["thr"],
                  "train_events": [{"mjd": e["mjd"], "w1": e["w1"]} for e in tr_ev],
                  "stage1_search": s1, "hand": HAND[st["id"]]})
        g["agrees_with_hand"] = (g["verdict"] == HAND[st["id"]]["verdict"] and g["n"] == HAND[st["id"]]["n"]
                                 and g["k"] == HAND[st["id"]]["k"])
        res.append(g)
        print(st["star"], g["verdict"], "n=%d k=%d p=%.3g agrees=%s" % (g["n"], g["k"], g["p_binom"],
                                                                        g["agrees_with_hand"]))
    with open(os.path.join(out, "south_split_grade.json"), "w") as fh:
        json.dump({"version": VERSION, "results": res}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
