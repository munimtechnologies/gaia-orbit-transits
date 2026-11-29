# sb1_flags_grade.py - code re-grade of the NEOWISE and ASAS-3 tests of two Gaia DR3 SB1 eclipse flags
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2, mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Rules (frozen before the data were looked at):
  findings/2026-11-29-sb1-flags-neowise-prereg.md   (NEOWISE, TYC 1316-1554-1 and TYC 3384-347-1)
  findings/2026-11-29-tyc1316-asas3-retest-prereg.md (ASAS-3 tests A and B, TYC 1316-1554-1)
Hand grades: findings/2026-11-29-sb1-flags-neowise-graded.md. This script fetches the raw data again,
applies the same rules, and reports every difference from the hand grade. It also runs the post-hoc
two-eclipse period scan with a permutation null (reported, never binding). Standard library only.
"""
import csv
import io
import json
import math
import os
import random
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request

VERSION = "0.1.0"
TAP = "https://irsa.ipac.caltech.edu/TAP/sync"
COLS = "mjd,w1mpro,w1sigmpro,qual_frame,cc_flags,nb,na,saa_sep,moon_masked"
ASAS_URL = "http://www.astrouw.edu.pl/cgi-asas/asas_cgi_get_data?{id},asas3"

STARS = [
    {"star": "TYC 1316-1554-1", "gaia": "3350075697770930304", "ra": 88.149251, "dec": 17.688585,
     "t0": 387.9941, "p": 1.62628433, "sig_p": 1.4146652e-05, "half": 0.070, "n_max": None,
     "conj1": 0.4558, "hand": {"verdict": "FAIL", "n": 24, "k": 6, "median": 9.301},
     "hand_fit": {"p": 1.6261734, "t0_primary": 387.9711, "sep": 0.488}},
    {"star": "TYC 3384-347-1", "gaia": "968093290740779008", "ra": 96.983203, "dec": 49.958672,
     "t0": 389.4465, "p": 4.00116087, "sig_p": 2.0383660e-04, "half": 0.060, "n_max": 250,
     "conj1": 0.4797, "hand": {"verdict": "INCONCLUSIVE", "n": 10, "k": 4, "median": 10.195},
     "hand_fit": {"p": 4.0007555, "sep": 0.5007}},
]

ASAS = {"star": "TYC 1316-1554-1", "id": "055236+1741.3", "aperture": 2,
        "t0_new": 387.9711, "p_new": 1.6261734, "sec_new": 0.488,
        "t0_gaia": 387.9941, "p_gaia": 1.62628433, "sec_gaia": 0.4558,
        "hand_faint_hjd": [3387.55699, 3730.64245, 3831.48468, 4517.56332, 4782.78164, 4852.71489],
        "hand_n_kept": 332, "hand_A": {"k": 5, "verdict": "NOT_SUPPORTED"}}


# ---------------------------------------------------------------- helpers
def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def median(v):
    v = sorted(v)
    n = len(v)
    if n == 0:
        return None
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def wrap(x):
    """Wrap to (-0.5, 0.5]."""
    y = x - math.floor(x)
    return y - 1.0 if y > 0.5 else y


def binom_tail(k, n, w):
    """P(K >= k) for K ~ Binomial(n, w)."""
    if k <= 0:
        return 1.0
    return sum(math.comb(n, j) * w ** j * (1 - w) ** (n - j) for j in range(k, n + 1))


def visit_ids(mjds, gap=10.0):
    ids, v, last = [], -1, None
    for t in mjds:
        if last is None or t - last > gap:
            v += 1
        ids.append(v)
        last = t
    return ids


# ---------------------------------------------------------------- NEOWISE
def tap_url(ra, dec, radius_deg=3.0 / 3600):
    q = ("SELECT %s FROM neowiser_p1bs_psd WHERE CONTAINS(POINT('ICRS',ra,dec),"
         "CIRCLE('ICRS',%.6f,%.6f,%.6f))=1" % (COLS, ra, dec, radius_deg))
    return TAP + "?" + urllib.parse.urlencode({"QUERY": q, "FORMAT": "csv"})


def fetch_neowise(ra, dec, tries=5):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(tap_url(ra, dec), timeout=600) as r:
                text = r.read().decode("utf-8", "replace")
            if not text.startswith("mjd"):
                raise RuntimeError("IRSA returned no CSV: " + text[:200])
            return list(csv.DictReader(io.StringIO(text)))
        except Exception as e:  # network retries
            last = e
            time.sleep(20 * (i + 1))
    raise RuntimeError("IRSA fetch failed: %s" % last)


def good_rows(rows):
    """Frozen cuts: qual_frame > 0, cc_flags[0] == '0', moon_masked[0] == '0', nb == 1, na == 0, saa_sep > 0."""
    out = []
    for r in rows:
        w, s, q = _f(r.get("w1mpro")), _f(r.get("w1sigmpro")), _f(r.get("qual_frame"))
        if w is None or s is None or q is None or q <= 0:
            continue
        if str(r.get("cc_flags", "0")).strip()[:1] != "0":
            continue
        if str(r.get("moon_masked", "0")).strip()[:1] != "0":
            continue
        if _f(r.get("nb")) != 1 or _f(r.get("na")) != 0 or (_f(r.get("saa_sep")) or 0) <= 0:
            continue
        out.append({"mjd": float(r["mjd"]), "w1": w})
    out.sort(key=lambda r: r["mjd"])
    return out


def threshold(values):
    m0 = median(values)
    s = 1.4826 * median([abs(x - m0) for x in values])
    return m0, s, max(2.5 * s, 0.035)


def grade_frozen(rows, st):
    """Binding NEOWISE verdict of findings/2026-11-29-sb1-flags-neowise-prereg.md."""
    for r in rows:
        x = ((r["mjd"] - 56999.5) - st["t0"]) / st["p"]
        r["N"], r["d"] = int(round(x)), wrap(x)
    b = [r for r in rows if st["n_max"] is None or abs(r["N"]) <= st["n_max"]]
    m0, s, thr = threshold([r["w1"] for r in b])
    half, w = st["half"], 2 * st["half"]
    vid = visit_ids([r["mjd"] for r in b])
    for r, v in zip(b, vid):
        r["visit"] = v
        r["faint"] = (r["w1"] - m0) >= thr - 1e-9
        r["in"] = abs(r["d"]) <= half + 1e-12
    faint = [r for r in b if r["faint"]]
    n, k = len(faint), sum(r["in"] for r in faint)
    kvis = len({r["visit"] for r in faint if r["in"]})
    p = binom_tail(k, n, w) if n else 1.0
    cover = {}
    for r in b:
        if r["in"]:
            cover[r["visit"]] = cover.get(r["visit"], 0) + 1
    covered = sum(1 for c in cover.values() if c >= 3)
    if p < 1e-3 and kvis >= 2:
        verdict = "CONFIRMED"
    elif (n >= 5 and k / n <= 2 * w) or (n <= 4 and covered >= 2):
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    ins = [r["w1"] for r in b if r["in"]]
    outs = [r["w1"] for r in b if not r["in"]]
    emp = len(ins) / len(b) if b else 0.0
    sec = sum(1 for r in faint if abs(wrap(r["d"] - st["conj1"])) <= half + 1e-12)
    return {"n_binding": len(b), "median_w1": m0, "s": s, "threshold": thr, "n_faint": n, "k_in_window": k,
            "visits_with_k": kvis, "window_fraction": w, "p_binom": p, "covered_visits": covered,
            "empirical_fraction": emp, "p_empirical": binom_tail(k, n, emp) if n else 1.0,
            "median_in_minus_out": (median(ins) - median(outs)) if ins and outs else None,
            "faint_in_secondary_window": sec, "verdict": verdict,
            "faint": [{"mjd": r["mjd"], "w1": r["w1"], "N": r["N"], "d": round(r["d"], 5), "in": r["in"],
                       "visit": r["visit"]} for r in faint]}


# ---------------------------------------------------------------- post-hoc two-eclipse scan
def pair_score(phases, nbins=200, h=0.03, top=60):
    """Best count of points within +-h of two centres at least 2h apart (centres on a grid of nbins)."""
    counts = [0] * nbins
    for f in phases:
        counts[int((f % 1.0) * nbins) % nbins] += 1
    hw = int(round(h * nbins))
    ext = counts[nbins - hw:] + counts + counts[:hw]  # ext[c .. c + 2hw] = counts[c - hw .. c + hw], wrapped
    prefix = [0]
    for x in ext:
        prefix.append(prefix[-1] + x)
    win = [prefix[c + 2 * hw + 1] - prefix[c] for c in range(nbins)]
    order = sorted(range(nbins), key=lambda c: -win[c])[:top]
    best, bc = -1, (0, 0)
    for i, a in enumerate(order):
        for bb in order[i + 1:]:
            dist = abs(a - bb)
            dist = min(dist, nbins - dist)
            if dist >= 2 * hw + 1 and win[a] + win[bb] > best:
                best, bc = win[a] + win[bb], (a, bb)
    if best < 0:
        best, bc = win[order[0]], (order[0], order[0])
    return best, (bc[0] / nbins, bc[1] / nbins)


def period_grid(st, span_days, nsig=15.0, drift=0.002):
    step = drift * st["p"] ** 2 / span_days
    lo, hi = st["p"] - nsig * st["sig_p"], st["p"] + nsig * st["sig_p"]
    n = int((hi - lo) / step) + 1
    return [lo + i * step for i in range(n + 1)]


def scan(times, st, grid):
    best = (-1, None, None)
    for P in grid:
        ph = [((t - 56999.5) - st["t0"]) / P for t in times]
        sc, cc = pair_score(ph)
        if sc > best[0]:
            best = (sc, P, cc)
    return best


def fit_tracks(rows, faint, P, centres, st, tol=0.1):
    """Deepest faint exposure per visit near each centre; common-period linear fit t = T0_j + N P."""
    vid = visit_ids([r["mjd"] for r in rows])
    vmap = {r["mjd"]: v for r, v in zip(rows, vid)}
    tracks = []
    for c in centres:
        per_visit = {}
        for r in faint:
            x = ((r["mjd"] - 56999.5) - st["t0"]) / P
            if abs(wrap(x - c)) <= tol:
                v = vmap[r["mjd"]]
                if v not in per_visit or r["w1"] > per_visit[v]["w1"]:
                    per_visit[v] = {"t": r["mjd"] - 56999.5, "N": int(round(x - c)), "w1": r["w1"]}
        tracks.append(sorted(per_visit.values(), key=lambda q: q["t"]))
    sxy = sxx = 0.0
    means = []
    for tr in tracks:
        if len(tr) < 2:
            means.append(None)
            continue
        nb = sum(q["N"] for q in tr) / len(tr)
        tb = sum(q["t"] for q in tr) / len(tr)
        means.append((nb, tb))
        for q in tr:
            sxy += (q["N"] - nb) * (q["t"] - tb)
            sxx += (q["N"] - nb) ** 2
    if sxx == 0:
        return None
    pf = sxy / sxx
    t0s = [None if m is None else m[1] - pf * m[0] for m in means]
    res = []
    for tr, t0 in zip(tracks, t0s):
        if t0 is not None:
            res += [q["t"] - (t0 + pf * q["N"]) for q in tr]
    dof = max(len(res) - 1 - sum(1 for m in means if m is not None), 1)
    rms = math.sqrt(sum(x * x for x in res) / dof)
    depth = [statistics.mean(q["w1"] for q in tr) if tr else None for tr in tracks]
    out = {"p_fit": pf, "sigma_p": rms / math.sqrt(sxx), "rms_days": rms, "n_points": [len(t) for t in tracks],
           "t0_tracks": t0s, "mean_faint_w1": depth}
    if None not in t0s:
        pri = 0 if depth[0] >= depth[1] else 1
        sec = 1 - pri
        out["primary_track"] = pri
        out["t0_primary"] = t0s[pri]
        out["secondary_offset"] = ((t0s[sec] - t0s[pri]) / pf) % 1.0
    return out


def posthoc(rows, st, nperm=1000, seed=20261129):
    m0, s, thr = threshold([r["w1"] for r in rows])
    faint = [r for r in rows if (r["w1"] - m0) >= thr - 1e-9]
    times = [r["mjd"] for r in rows]
    ft = [r["mjd"] for r in faint]
    grid = period_grid(st, max(times) - min(times))
    obs, pbest, cc = scan(ft, st, grid)
    rng = random.Random(seed)
    ge = 0
    null_scores = []
    for _ in range(nperm):
        sc = scan(rng.sample(times, len(ft)), st, grid)[0]
        null_scores.append(sc)
        ge += sc >= obs
    fit = fit_tracks(rows, faint, pbest, cc, st)
    return {"n_good": len(rows), "median_w1": m0, "threshold": thr, "n_faint": len(faint),
            "grid": [grid[0], grid[-1], len(grid)], "score": obs, "p_scan": pbest, "centres": cc,
            "n_perm": nperm, "fap": (1 + ge) / (1 + nperm), "null_max": max(null_scores),
            "null_median": median(null_scores), "fit": fit}


# ---------------------------------------------------------------- ASAS-3
def parse_asas(text):
    rows, desig, dset = [], None, None
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"#\s*desig\s*=\s*(\S+)", s)
            if m:
                desig = m.group(1)
            m = re.match(r"#\s*dataset\s*=\s*(\d+)", s)
            if m:
                dset = int(m.group(1))
            continue
        tok = s.split()
        if len(tok) < 12:
            continue
        try:
            hjd = float(tok[0])
            mag = [float(x) for x in tok[1:6]]
        except ValueError:
            continue
        rows.append({"desig": desig, "dataset": dset, "hjd": hjd, "mag": mag, "grade": tok[11]})
    return rows


def fetch_asas(aid, data_dir):
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, aid.replace("+", "p") + ".txt")
    if not os.path.exists(path):
        for attempt in range(4):
            try:
                req = urllib.request.Request(ASAS_URL.format(id=aid), headers={"User-Agent": "sb1-flags-grade/0.1"})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    txt = resp.read().decode("latin-1")
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(txt)
                break
            except Exception as exc:
                print("asas fetch attempt", attempt, exc)
                time.sleep(15 * (attempt + 1))
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return parse_asas(fh.read())


def asas_points(rows, cfg):
    ap = cfg["aperture"]
    # frozen rule: dataset 1 of the designation (findings/2026-11-26-tyc1316-asas3.md)
    mine = [r for r in rows if r["desig"] == cfg["id"] and r["grade"] in ("A", "B") and r["mag"][ap] < 29]
    sets = sorted({r.get("dataset") for r in mine}, key=lambda x: (x is None, x))
    kept = [r for r in mine if r.get("dataset") == sets[0]] if sets else []
    if not kept:
        return [], None
    med0 = median([r["mag"][ap] for r in kept])
    kept = [r for r in kept if r["mag"][ap] <= med0 + 0.5]
    kept.sort(key=lambda r: r["hjd"])
    return [{"hjd": r["hjd"], "mag": r["mag"][ap], "grade": r["grade"]} for r in kept], med0


def asas_phase(hjd, t0, p):
    return wrap(((hjd - 7000.0) - t0) / p)


def asas_test_a(pts, cfg, h=0.075):
    mags = [q["mag"] for q in pts]
    m0 = median(mags)
    sig = 1.4826 * median([abs(x - m0) for x in mags])
    thr = m0 + max(0.07, 3 * sig)
    faint = [q for q in pts if q["mag"] >= thr - 1e-9]
    inw = []
    for q in faint:
        f = asas_phase(q["hjd"], cfg["t0_new"], cfg["p_new"])
        q["f_new"] = f
        if abs(f) <= h + 1e-12 or abs(wrap(f - cfg["sec_new"])) <= h + 1e-12:
            inw.append(q)
    n, k = len(faint), len(inw)
    p = binom_tail(k, n, 4 * h) if n else 1.0
    kp = sum(1 for q in faint if abs(q["f_new"]) <= h + 1e-12)
    verdict = "CONFIRMS" if p < 1e-3 else ("SUPPORTS" if p < 0.01 else "NOT_SUPPORTED")
    hand = set(round(x, 4) for x in cfg["hand_faint_hjd"])
    code = set(round(q["hjd"] - 2450000.0 if q["hjd"] > 2400000 else q["hjd"], 4) for q in faint)
    return {"n_kept": len(pts), "median": m0, "sigma": sig, "threshold": thr, "n_faint": n, "k_in_windows": k,
            "k_primary_only": kp, "p_binom": p, "p_primary_only": binom_tail(kp, n, 2 * h) if n else 1.0,
            "verdict": verdict, "faint": [{"hjd": q["hjd"], "mag": q["mag"], "f_new": round(q["f_new"], 5)}
                                          for q in faint],
            "faint_match_hand": sorted(hand) == sorted(code), "hand_only": sorted(hand - code),
            "code_only": sorted(code - hand)}


def asas_test_b(pts, t0, p, sec, core=0.03, base=0.15):
    def ph(q):
        return asas_phase(q["hjd"] if q["hjd"] < 2400000 else q["hjd"] - 2450000.0, t0, p)

    cores = [q["mag"] for q in pts if abs(ph(q)) <= core + 1e-12]
    secs = [q["mag"] for q in pts if abs(wrap(ph(q) - sec)) <= core + 1e-12]
    bases = [q["mag"] for q in pts if abs(ph(q)) >= base and abs(wrap(ph(q) - sec)) >= base]
    mb = median(bases)

    def sign(vals):
        k = sum(1 for v in vals if v > mb)
        n = sum(1 for v in vals if v != mb)
        diff = (median(vals) - mb) if vals else None
        return {"n": len(vals), "n_noties": n, "k_fainter": k, "p_sign": binom_tail(k, n, 0.5) if n else 1.0,
                "median_minus_baseline": diff}

    c, s2 = sign(cores), sign(secs)
    if c["p_sign"] < 1e-3 and c["median_minus_baseline"] is not None and c["median_minus_baseline"] >= 0.03:
        verdict = "CONFIRMS"
    elif c["median_minus_baseline"] is not None and c["median_minus_baseline"] <= 0.01 and c["n"] >= 15:
        verdict = "REFUTES"
    else:
        verdict = "INCONCLUSIVE"
    return {"baseline_n": len(bases), "baseline_median": mb, "core": c, "secondary_core": s2, "verdict": verdict}


# ---------------------------------------------------------------- main
def main(argv):
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    data = argv[argv.index("--data-dir") + 1] if "--data-dir" in argv else "data"
    nperm = int(argv[argv.index("--nperm") + 1]) if "--nperm" in argv else 1000
    os.makedirs(out, exist_ok=True)
    report = {"version": VERSION, "neowise": [], "asas3": None}
    for st in STARS:
        raw = fetch_neowise(st["ra"], st["dec"])
        with open(os.path.join(out, "neowise_%s.csv" % st["gaia"]), "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(raw[0].keys()) if raw else COLS.split(","))
            wr.writeheader()
            wr.writerows(raw)
        rows = good_rows(raw)
        g = grade_frozen([dict(r) for r in rows], st)
        g["star"], g["n_raw"], g["n_good"] = st["star"], len(raw), len(rows)
        g["hand"] = st["hand"]
        g["agrees_with_hand"] = (g["verdict"] == st["hand"]["verdict"] and g["n_faint"] == st["hand"]["n"]
                                 and g["k_in_window"] == st["hand"]["k"])
        g["posthoc"] = posthoc([dict(r) for r in rows], st, nperm=nperm)
        g["posthoc"]["hand_fit"] = st["hand_fit"]
        report["neowise"].append(g)
        print(st["star"], g["verdict"], "n=%d k=%d p=%.3g agree=%s" % (g["n_faint"], g["k_in_window"],
              g["p_binom"], g["agrees_with_hand"]), "posthoc score=%d fap=%.4g" % (g["posthoc"]["score"],
              g["posthoc"]["fap"]))
    rows = fetch_asas(ASAS["id"], os.path.join(data, "asas3"))
    pts, med0 = asas_points(rows, ASAS)
    if len(pts) < 100:
        report["asas3"] = {"verdict": "NO_DATA", "n_kept": len(pts)}
    else:
        for q in pts:  # ASAS-3 files give HJD - 2450000
            if q["hjd"] > 2400000:
                q["hjd"] -= 2450000.0
        a = asas_test_a([dict(q) for q in pts], ASAS)
        b_new = asas_test_b(pts, ASAS["t0_new"], ASAS["p_new"], ASAS["sec_new"])
        b_gaia = asas_test_b(pts, ASAS["t0_gaia"], ASAS["p_gaia"], ASAS["sec_gaia"])
        report["asas3"] = {"star": ASAS["star"], "test_A": a, "test_B": b_new, "test_B_on_gaia_ephemeris": b_gaia,
                           "hand_A": ASAS["hand_A"],
                           "A_agrees_with_hand": a["verdict"] == ASAS["hand_A"]["verdict"]
                           and a["k_in_windows"] == ASAS["hand_A"]["k"]}
        with open(os.path.join(out, "asas3_tyc1316_points.csv"), "w", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow(["hjd_minus_2450000", "mag2", "grade", "phase_new", "phase_gaia"])
            for q in pts:
                wr.writerow([q["hjd"], q["mag"], q["grade"],
                             round(asas_phase(q["hjd"], ASAS["t0_new"], ASAS["p_new"]), 5),
                             round(asas_phase(q["hjd"], ASAS["t0_gaia"], ASAS["p_gaia"]), 5)])
        print("ASAS-3 A", a["verdict"], "k=%d/%d" % (a["k_in_windows"], a["n_faint"]), "B", b_new["verdict"])
    with open(os.path.join(out, "sb1_flags_grade.json"), "w") as fh:
        json.dump(report, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
