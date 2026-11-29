# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name; not yet checked by a human expert.
"""Code grade of findings/2026-11-29-tyc3384-superwasp-prereg.md (TYC 3384-347-1, SuperWASP DR1).

Standard library only. Fetches the frozen SuperWASP DR1 CSV, applies the frozen cleaning, the binding
test S1 (empirical-coverage binomial), prediction P2 and the +0.25 null. The pre-registration text binds
over this code.
"""
import argparse
import csv
import io
import json
import math
import os
import random
import statistics
import time
import urllib.request

VERSION = "0.1.0"
URL = "https://wasp.cerit-sc.cz/csv?object=1SWASP%20J062755.98%2B495731.2"
EN = {"P": 4.000757, "T0": 389.4197, "c1": 0.5007}
EG = {"P": 4.00116087, "T0": 389.4465, "c1": 0.4797}
HALF = 0.06
SEASON_SPLIT_HJD = 2454300.0


def to_hjd(x):
    return x + 2450000.0 if x < 100000.0 else x


def phase(btjd, eph):
    return ((btjd - eph["T0"]) / eph["P"]) % 1.0


def circ_dist(a, b):
    d = abs((a - b) % 1.0)
    return min(d, 1.0 - d)


def signed_off(a, b):
    """Signed phase offset a - b wrapped to [-0.5, 0.5)."""
    return ((a - b + 0.5) % 1.0) - 0.5


def binom_tail(k, n, p):
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    lp, lq = math.log(p), math.log(1.0 - p)
    tot = 0.0
    for i in range(k, n + 1):  # log space: no float overflow for large n
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, tot)


def which_window(ph, c1, shift=0.0):
    """0 for the phase-0 window, 1 for the second-conjunction window, None outside."""
    if circ_dist(ph, 0.0 + shift) <= HALF:
        return 0
    if circ_dist(ph, c1 + shift) <= HALF:
        return 1
    return None


def parse(text):
    """Rows of (hjd, camera, mag, err) from the archive CSV; non-numeric rows dropped."""
    out = []
    rdr = csv.reader(io.StringIO(text))
    for row in rdr:
        if len(row) < 4:
            continue
        try:
            h, cam, m, e = float(row[0]), str(row[1]).strip(), float(row[2]), float(row[3])
        except ValueError:
            continue
        if any(math.isnan(v) or math.isinf(v) for v in (h, m, e)):
            continue
        out.append((to_hjd(h), cam, m, e))
    return out


def clean(rows):
    """C1-C3. Returns list of dicts with hjd, btjd, cam, dm, err."""
    if not rows:
        return []
    emed = statistics.median([r[3] for r in rows])
    c1 = [r for r in rows if r[3] <= 3.0 * emed]
    by = {}
    for r in c1:
        by.setdefault(r[1], []).append(r)
    kept = []
    for cam, rs in by.items():
        if len(rs) < 50:
            continue
        med = statistics.median([r[2] for r in rs])
        for h, _, m, e in rs:
            dm = m - med
            if abs(dm) <= 0.60:
                kept.append({"hjd": h, "btjd": h - 2457000.0, "cam": cam, "dm": dm, "err": e})
    kept.sort(key=lambda d: d["hjd"])
    return kept


def grade(kept):
    dms = [d["dm"] for d in kept]
    med = statistics.median(dms)
    mad = statistics.median([abs(x - med) for x in dms])
    s = 1.4826 * mad
    T = max(3.0 * s, 0.04)
    for d in kept:
        d["fN"] = phase(d["btjd"], EN)
        d["fG"] = phase(d["btjd"], EG)
        d["wN"] = which_window(d["fN"], EN["c1"])
        d["wG"] = which_window(d["fG"], EG["c1"])
        d["wNull"] = which_window(d["fN"], EN["c1"], 0.25)
    faint = [d for d in kept if d["dm"] >= T and d["dm"] >= 2.5 * d["err"]]
    N = len(kept)
    w_eff = sum(1 for d in kept if d["wN"] is not None) / N if N else 0.0
    w_eff_G = sum(1 for d in kept if d["wG"] is not None) / N if N else 0.0
    w_eff_null = sum(1 for d in kept if d["wNull"] is not None) / N if N else 0.0
    n = len(faint)
    inw = [d for d in faint if d["wN"] is not None]
    k = len(inw)
    k0 = sum(1 for d in inw if d["wN"] == 0)
    k1 = k - k0
    nights = len(set(math.floor(d["hjd"]) for d in inw))
    p = binom_tail(k, n, w_eff)
    seasons = {}
    for name, sel in (("A", lambda h: h < SEASON_SPLIT_HJD), ("B", lambda h: h >= SEASON_SPLIT_HJD)):
        fs = [d for d in faint if sel(d["hjd"])]
        ks = sum(1 for d in fs if d["wN"] is not None)
        seasons[name] = {"n": len(fs), "k": ks}
    seasons_ok = all(v["k"] / v["n"] > 2 * w_eff for v in seasons.values() if v["n"] >= 5)
    core = [d["dm"] for d in kept if circ_dist(d["fN"], 0.0) <= 0.015]
    core_med = statistics.median(core) if core else None
    per_night = {}
    for d in inw:
        per_night[math.floor(d["hjd"])] = per_night.get(math.floor(d["hjd"]), 0) + 1
    a1_ok = (k > 0 and max(per_night.values()) <= k / 2.0 and len(set(d["cam"] for d in inw)) >= 2)
    conf = (w_eff > 0 and p < 1e-3 and k >= 5 and nights >= 3 and k0 >= 1 and k1 >= 1 and seasons_ok
            and a1_ok)
    fail = ((n >= 5 and k / n <= 2 * w_eff) or (len(core) >= 10 and core_med is not None and core_med < 0.02))
    if w_eff == 0:
        verdict = "VOID"
    elif conf and fail:
        verdict = "SPLIT"
    elif conf:
        verdict = "CONFIRMED"
    elif fail:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    near = [signed_off(d["fN"], 0.0) if circ_dist(d["fN"], 0.0) <= circ_dist(d["fN"], EN["c1"])
            else signed_off(d["fN"], EN["c1"])
            for d in faint if min(circ_dist(d["fN"], 0.0), circ_dist(d["fN"], EN["c1"])) <= 0.10]
    p2a_off = statistics.median(near) if near else None
    kG = sum(1 for d in faint if d["wG"] is not None)
    k_null = sum(1 for d in faint if d["wNull"] is not None)
    return {
        "rows_kept": N, "cameras": sorted(set(d["cam"] for d in kept)), "median_dm": med, "mad": mad,
        "s": s, "T": T, "w_nominal": 4 * HALF, "w_eff": w_eff, "n": n, "k": k, "k0": k0, "k1": k1,
        "nights": nights, "p": p, "seasons": seasons, "seasons_ok": seasons_ok, "A1_ok": a1_ok,
        "core_n": len(core), "core_median_dm": core_med, "verdict": verdict,
        "P2a_median_offset": p2a_off, "P2a_n": len(near),
        "P2a_pass": (p2a_off is not None and abs(p2a_off) <= 0.02),
        "kG": kG, "w_eff_G": w_eff_G, "p_G": binom_tail(kG, n, w_eff_G), "P2b_pass": kG < k,
        "k_null": k_null, "w_eff_null": w_eff_null, "p_null": binom_tail(k_null, n, w_eff_null),
        "faint": [{"hjd": d["hjd"], "cam": d["cam"], "dm": d["dm"], "err": d["err"],
                   "fN": d["fN"], "fG": d["fG"], "inN": d["wN"]} for d in faint],
    }


HOLDOUT_EXCLUDE = {2454405, 2454406, 2454407, 2454410, 2454418, 2454420, 2454427, 2454436, 2454437}


def conj_centres_hjd(t, eph):
    """E_N/E_G conjunction centres (HJD) within about one orbit of t: list of (hjd, 0|1)."""
    t0 = eph["T0"] + 2457000.0
    e = math.floor((t - t0) / eph["P"])
    out = []
    for j in (e - 1, e, e + 1, e + 2):
        out.append((t0 + j * eph["P"], 0))
        out.append((t0 + (j + eph["c1"]) * eph["P"], 1))
    return out


def ingress_units(rows, eph=EN, exclude=frozenset()):
    """S2 units from parsed rows (hjd, cam, mag, err). Returns list of dicts with label 'A', 'C' or None."""
    good = [r for r in rows if r[3] < 0.05]
    nights = {}
    for r in good:
        nights.setdefault(math.floor(r[0]), []).append(r)
    units = []
    for night, rs in sorted(nights.items()):
        if night in exclude:
            continue
        t_last = max(r[0] for r in rs)
        ahead = [tc - t_last for tc, _ in conj_centres_hjd(t_last, eph) if tc - t_last > 0]
        approach = bool(ahead) and min(ahead) <= 0.15
        far = all(min(abs(tc - r[0]) for tc, _ in conj_centres_hjd(r[0], eph)) > 0.5 for r in rs)
        label = "A" if approach else ("C" if far else None)
        cams = {}
        for r in rs:
            cams.setdefault(r[1], []).append(r)
        for cam, cr in sorted(cams.items()):
            early = [r[2] for r in cr if 0.60 <= (r[0] % 1.0) <= 0.70]
            late = [r[2] for r in cr if (r[0] % 1.0) > 0.74]
            if len(early) < 5 or len(late) < 3:
                continue
            units.append({"night": night, "cam": cam, "label": label, "n_early": len(early),
                          "n_late": len(late), "D": statistics.median(late) - statistics.median(early),
                          "t_last_frac": t_last % 1.0, "ahead_d": min(ahead) if ahead else None})
    return units


def ingress_test(units, shuffles=20000, seed=20261129):
    a = [u["D"] for u in units if u["label"] == "A"]
    c = [u["D"] for u in units if u["label"] == "C"]
    res = {"n_A": len(a), "n_C": len(c), "mean_A": statistics.mean(a) if a else None,
           "mean_C": statistics.mean(c) if c else None, "p": None, "verdict": "INCONCLUSIVE"}
    if not a or not c:
        return res
    obs = res["mean_A"] - res["mean_C"]
    pool = a + c
    rng = random.Random(seed)
    hits = 0
    for _ in range(shuffles):
        rng.shuffle(pool)
        if statistics.fmean(pool[:len(a)]) - statistics.fmean(pool[len(a):]) >= obs - 1e-12:
            hits += 1
    res["diff"] = obs
    res["p"] = (hits + 1) / (shuffles + 1)
    if res["p"] < 0.01 and res["mean_A"] > 0.005 and len(a) >= 3:
        res["verdict"] = "PASS"
    elif res["mean_A"] <= res["mean_C"]:
        res["verdict"] = "FAIL"
    return res


def core_check(kept, eph, half=0.01):
    """S3: kept rows within `half` of an orbit of either conjunction of `eph`."""
    xs = [d["dm"] for d in kept if min(circ_dist(phase(d["btjd"], eph), 0.0),
                                        circ_dist(phase(d["btjd"], eph), eph["c1"])) <= half]
    med = statistics.median(xs) if xs else None
    if len(xs) >= 20 and med < 0.05:
        v = "EXCLUDED"
    elif len(xs) >= 20 and med >= 0.10:
        v = "SUPPORTED"
    else:
        v = "UNDECIDED"
    return {"n": len(xs), "median_dm": med, "verdict": v}


def fetch(url, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gaia-orbit-transits-grader/0.1"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as exc:  # network retries only
            last = exc
            time.sleep(10 * (i + 1))
    raise RuntimeError("SuperWASP fetch failed: %r" % (last,))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--csv", default=None, help="local copy of the archive CSV (else fetch)")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    if a.csv:
        with open(a.csv, encoding="utf-8") as f:
            text = f.read()
    else:
        text = fetch(URL)
        with open(os.path.join(a.out_dir, "tyc3384_superwasp_raw.csv"), "w", encoding="utf-8") as f:
            f.write(text)
    rows = parse(text)
    kept = clean(rows)
    res = grade(kept)
    units_h = ingress_units(rows, EN, HOLDOUT_EXCLUDE)
    units_all = ingress_units(rows, EN)
    res["S2_holdout"] = ingress_test(units_h)
    res["S2_all_descriptive"] = ingress_test(units_all)
    res["S2_units_all"] = units_all
    res["S3_gaia"] = core_check(kept, EG)
    res["S3_neowise"] = core_check(kept, EN)
    res.update({"version": VERSION, "rows_parsed": len(rows), "source": URL})
    with open(os.path.join(a.out_dir, "tyc3384_wasp_grade.json"), "w") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(a.out_dir, "tyc3384_wasp_kept.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["hjd", "camera", "dm", "err", "phase_EN", "phase_EG"])
        for d in kept:
            wr.writerow(["%.6f" % d["hjd"], d["cam"], "%.5f" % d["dm"], d["err"],
                         "%.5f" % d["fN"], "%.5f" % d["fG"]])
    print(json.dumps({x: res[x] for x in ("rows_parsed", "rows_kept", "T", "w_eff", "n", "k", "k0", "k1",
                                          "nights", "p", "verdict", "P2a_median_offset", "P2b_pass", "kG",
                                          "k_null")}))
    print(json.dumps({"S2_holdout": res["S2_holdout"], "S2_all": res["S2_all_descriptive"],
                      "S3_gaia": res["S3_gaia"], "S3_neowise": res["S3_neowise"]}))


if __name__ == "__main__":
    main()
