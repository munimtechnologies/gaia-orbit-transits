# dr4_oos_grade.py - Gaia DR4 out-of-sample eclipse-timing test (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Rules: findings/2026-11-29-dr4-oos-eclipse-prereg.md (frozen 29 Nov 2026, before Gaia DR4 existed).
# If this code and that text ever disagree, the text binds. Made with AI agents working in MV2's name.
# Standard library only.
"""Grade frozen eclipse ephemerides against Gaia DR4 G-band epochs taken after Gaia DR3's data
ended (BTJD > 901.5).

Input: --in-dir with one CSV per star named <id>.csv (ids below), columns
  btjd, g, rejected_phot, rejected_var
where btjd is the epoch time converted to BJD - 2457000 as in findings/2026-11-28-dr4-time-origins.md
(conversion done on release day, after dr4_datalink has read the epoch file), g the G magnitude, and
the two flags 0/1 (photometry-processing rejection, variability-processing rejection).
Output: --out-dir/dr4_oos_grade.json.
"""
import csv
import json
import math
import os
import sys

VERSION = "0.1.0"
DR3_END_BTJD = 901.5
P_CONFIRM = 1e-3
P_POOL = 1e-4
CORE_HALF = 0.01      # phase half-width of the primary-eclipse core used by the FAIL depth test
CORE_MIN_DEPTH = 0.02  # mag
THR_MIN = 0.04        # mag
TRANSIT_GAP = 1.0     # d; Gaia's two fields of view see a star 106.5 min apart = one transit

# group: "claimed" = already claimed as eclipsing from non-TESS data; "open" = flag not claimed.
# t0, p in BTJD / days; sec = secondary phase or None; half = window half-width in phase.
STARS = [
    {"id": "A1", "star": "HD 125386A", "gaia": "5854558019550047872", "ra": 215.32962, "dec": -61.64882,
     "p": 3.6734169, "t0": 389.94204, "sec": None, "half": 0.04, "group": "claimed", "core_test": True},
    {"id": "A2", "star": "TYC 2091-796-1", "gaia": "4576721896566803072", "ra": 271.201770,
     "dec": 22.549160, "p": 12.421463, "t0": 395.4568, "sec": 0.3936, "half": 0.02, "group": "claimed",
     "core_test": True},
    {"id": "A3", "star": "UCAC4 468-115332", "gaia": "4289848214689460736", "ra": 296.130958,
     "dec": 3.403306, "p": 5.358483, "t0": 2820.4166, "sec": 0.7112, "half": 0.03, "group": "claimed",
     "core_test": True},
    {"id": "A4", "star": "UCAC4 544-021692", "gaia": "3350386649103238016", "ra": 90.580834,
     "dec": 18.618103, "p": 7.245074, "t0": 3094.8414, "sec": 0.4993, "half": 0.03, "group": "claimed",
     "core_test": True},
    {"id": "O1", "star": "UCAC4 583-070217", "gaia": "4535010166315168640", "ra": 283.910211,
     "dec": 26.408067, "p": 3.100431, "t0": 2929.0475, "sec": None, "half": 0.03, "group": "open",
     "core_test": True},
    {"id": "O2", "star": "UCAC4 677-002225", "gaia": "391817260687992960", "ra": 5.902765,
     "dec": 45.249657, "p": 11.363060, "t0": 395.2982, "sec": None, "half": 0.03, "group": "open",
     "core_test": True},
    {"id": "O3", "star": "UCAC4 153-142748", "gaia": "5890772462234597504", "ra": 216.912893,
     "dec": -59.514883, "p": 6.03788306, "t0": 394.7187, "sec": 0.5845, "half": 0.04, "group": "open",
     "core_test": False},
    {"id": "O4", "star": "UCAC4 174-122012", "gaia": "5893422117806670464", "ra": 221.523587,
     "dec": -55.342094, "p": 7.33982423, "t0": 388.6061, "sec": 0.5733, "half": 0.04, "group": "open",
     "core_test": False},
    {"id": "O5", "star": "UCAC4 162-129072", "gaia": "5891565832921994240", "ra": 218.172603,
     "dec": -57.707776, "p": 5.40044161, "t0": 388.6289, "sec": 0.6628, "half": 0.04, "group": "open",
     "core_test": False},
]
BY_ID = {s["id"]: s for s in STARS}


def wrap(d):
    """Phase wrapped to (-0.5, 0.5]."""
    d = d % 1.0
    return d - 1.0 if d > 0.5 else d


def phase(btjd, st):
    return wrap((btjd - st["t0"]) / st["p"])


def window_fraction(st):
    return 2.0 * st["half"] * (2 if st["sec"] is not None else 1)


def in_window(ph, st):
    h = st["half"] + 1e-12
    if abs(wrap(ph)) <= h:
        return True
    return st["sec"] is not None and abs(wrap(ph - st["sec"])) <= h


def median(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def _f(x):
    try:
        y = float(x)
    except (TypeError, ValueError):
        return None
    return y if math.isfinite(y) else None


def _flag(x):
    return str(x).strip().lower() in ("1", "true", "t", "yes")


def clean(rows, drop_var=False):
    """Epochs after DR3's end with a finite G, not rejected by photometry processing. Variability-
    rejected epochs are KEPT in the binding grade (eclipses can be rejected as outliers)."""
    out = []
    for r in rows:
        t, g = _f(r.get("btjd")), _f(r.get("g"))
        if t is None or g is None or t <= DR3_END_BTJD:
            continue
        if _flag(r.get("rejected_phot", 0)):
            continue
        if drop_var and _flag(r.get("rejected_var", 0)):
            continue
        out.append({"btjd": t, "g": g})
    return sorted(out, key=lambda x: x["btjd"])


def baseline(rows, st):
    """Median and robust scatter of the out-of-window epochs; faint threshold max(3 s, 0.04)."""
    out = [r["g"] for r in rows if not in_window(phase(r["btjd"], st), st)]
    if not out:
        return None, None, None
    m0 = median(out)
    s = 1.4826 * median([abs(x - m0) for x in out])
    return m0, s, max(3.0 * s, THR_MIN)


def count_transits(times):
    n, last = 0, None
    for t in sorted(times):
        if last is None or t - last > TRANSIT_GAP:
            n += 1
        last = t
    return n


def binom_tail(k, n, w):
    if k <= 0:
        return 1.0
    return sum(math.comb(n, j) * w ** j * (1 - w) ** (n - j) for j in range(k, n + 1))


def poisson_binomial_tail(k, ws):
    """P(K >= k) for independent Bernoulli trials with probabilities ws."""
    if k <= 0:
        return 1.0
    dist = [1.0]
    for w in ws:
        new = [0.0] * (len(dist) + 1)
        for j, pj in enumerate(dist):
            new[j] += pj * (1 - w)
            new[j + 1] += pj * w
        dist = new
    return sum(dist[k:]) if k < len(dist) else 0.0


def grade_star(rows, st, drop_var=False):
    rows = clean(rows, drop_var)
    res = {"id": st["id"], "star": st["star"], "gaia": st["gaia"], "group": st["group"],
           "n_epochs": len(rows), "w": window_fraction(st)}
    m0, s, thr = baseline(rows, st)
    if m0 is None:
        res.update({"verdict": "NO_DATA", "n": 0, "k": 0, "p_binom": 1.0})
        return res
    faint, inw = [], []
    for r in rows:
        ph = phase(r["btjd"], st)
        if r["g"] - m0 >= thr - 1e-9:
            e = {"btjd": r["btjd"], "g": r["g"], "depth": round(r["g"] - m0, 4), "phase": round(ph, 5),
                 "in": in_window(ph, st)}
            faint.append(e)
            if e["in"]:
                inw.append(e)
    n, k = len(faint), len(inw)
    w = res["w"]
    pv = binom_tail(k, n, w) if n else 1.0
    n_tr = count_transits([e["btjd"] for e in inw])
    core = [r["g"] - m0 for r in rows if st["core_test"] and abs(phase(r["btjd"], st)) <= CORE_HALF]
    core_med = median(core) if core else None
    confirm = pv < P_CONFIRM and k >= 2 and n_tr >= 2
    fail_ratio = n >= 5 and k / n <= 2 * w + 1e-12
    fail_core = len(core) >= 3 and core_med < CORE_MIN_DEPTH
    if confirm and (fail_ratio or fail_core):
        verdict = "INCONCLUSIVE"   # pre-registered: conflicting signs
    elif confirm:
        verdict = "CONFIRMED"
    elif fail_ratio or fail_core:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    res.update({"m0": round(m0, 4), "s": round(s, 4), "thr": round(thr, 4), "n": n, "k": k,
                "transits_in_window": n_tr, "p_binom": pv, "n_core": len(core),
                "core_median_depth": None if core_med is None else round(core_med, 4),
                "fail_ratio": fail_ratio, "fail_core": fail_core, "verdict": verdict, "faint": faint})
    return res


def pooled(results):
    """Pooled test over the claimed stars: total in-window faint epochs vs a Poisson-binomial null."""
    use = [r for r in results if r.get("group") == "claimed" and r.get("verdict") != "NO_DATA"]
    ws, K, N, expect = [], 0, 0, 0.0
    for r in use:
        ws += [r["w"]] * r["n"]
        K += r["k"]
        N += r["n"]
        expect += r["w"] * r["n"]
    pv = poisson_binomial_tail(K, ws) if ws else 1.0
    if pv < P_POOL and K >= 3:
        verdict = "CONFIRMED_POOLED"
    elif N >= 10 and K <= 2 * expect + 1e-12:
        verdict = "FAIL_POOLED"
    else:
        verdict = "INCONCLUSIVE"
    return {"stars": [r["id"] for r in use], "N": N, "K": K, "expected_K": round(expect, 3),
            "p": pv, "verdict": verdict}


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv):
    ind = argv[argv.index("--in-dir") + 1] if "--in-dir" in argv else "in"
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    os.makedirs(out, exist_ok=True)
    binding, sens = [], []
    for st in STARS:
        path = os.path.join(ind, st["id"] + ".csv")
        rows = read_csv(path) if os.path.exists(path) else []
        binding.append(grade_star(rows, st))
        sens.append(grade_star(rows, st, drop_var=True))
        b = binding[-1]
        print(st["id"], st["star"], b["verdict"], "n=%s k=%s p=%.3g" % (b["n"], b["k"], b["p_binom"]))
    doc = {"version": VERSION, "rules": "findings/2026-11-29-dr4-oos-eclipse-prereg.md",
           "binding": binding, "pooled_claimed": pooled(binding),
           "sensitivity_variability_rejected_dropped": sens,
           "pooled_claimed_sensitivity": pooled(sens)}
    print("pooled claimed:", doc["pooled_claimed"]["verdict"], "K=%d N=%d p=%.3g" % (
        doc["pooled_claimed"]["K"], doc["pooled_claimed"]["N"], doc["pooled_claimed"]["p"]))
    with open(os.path.join(out, "dr4_oos_grade.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
