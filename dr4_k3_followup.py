# dr4_k3_followup.py - Gaia DR4 out-of-sample test of the nine unlisted k>=3 DR3 flags (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Rules: findings/2026-12-01-dr4-k3-followup-prereg.md (frozen 1 Dec 2026, before Gaia DR4 existed).
# If this code and that text ever disagree, the text binds. Made with AI agents working in MV2's name.
# Standard library only; self-contained (conjunction formula copied from conj_map.py 0.2.0).
"""Grade, in Gaia DR4 G-band epochs taken after Gaia DR3's data ended (BTJD > 901.5), the nine stars
that the DR3 six-shift test flagged (k >= 3) but that no catalogue lists as eclipsing.

Input: --in-dir with one CSV per star named <DR3 source_id>.csv, columns btjd, g, rejected_phot,
rejected_var (same format as dr4_oos_grade.py). Optional --orbits CSV of DR4 nss_two_body_orbit
rows with a dr3_source_id (or source_id) column holding the DR3 id, and period, t_periastron,
eccentricity, arg_periastron, nss_solution_type (or solution_type), optional ref_epoch.
Output: --out-dir/dr4_k3_followup.json.
"""
import csv
import json
import math
import os
import sys

VERSION = "0.1.0"
DR3_END_BTJD = 901.5
REF_BTJD = {"dr3": 389.0, "dr4": 936.875}  # J2016.0 and J2017.5 as BJD - 2457000
HALF = 0.035          # phase half-width at each conjunction (the DR3 k rule's window)
P_CONFIRM = 1e-3
P_POOL = 1e-4
THR_MIN = 0.04        # mag
TRANSIT_GAP = 1.0     # d
PERIOD_TOL = 0.02     # fractional DR4-vs-DR3 period agreement
ELL_SIGMA = 3.0
ELL_MIN = 0.005       # mag
ELL_MIN_N = 8

# DR3 nss_two_body_orbit SB1 elements, read 1 Dec 2026 from gaia.aip.de (gaiadr3.nss_two_body_orbit).
STARS = [
    {"id": "U1", "gaia": "2000830001125603968", "group": "unlisted", "note": "VSX Gaia VAR only",
     "P": 3.3597641326623937, "P_err": 3.0174178e-05, "tp": 0.15189719629668968, "tp_err": 0.17313956,
     "e": 0.021337869940452676, "omega": 139.15387281478363},
    {"id": "U2", "gaia": "4318964656978448768", "group": "unlisted", "note": "VSX Gaia VAR 0.99786 d = P/2",
     "P": 1.9958003486397644, "P_err": 1.8703797e-05, "tp": -0.9110619774831055, "tp_err": 0.20271021,
     "e": 0.010040041785658815, "omega": 97.9559822338739},
    {"id": "U3", "gaia": "5593964250420651904", "group": "unlisted", "note": "VSX Gaia VAR only",
     "P": 5.2882604119456635, "P_err": 0.0005472396, "tp": -0.2119628566688445, "tp_err": 0.10188179,
     "e": 0.23909085452759143, "omega": 4.299207568784321},
    {"id": "U4", "gaia": "5788341516611358720", "group": "unlisted", "note": "VSX Gaia VAR; TESS 10K target",
     "P": 7.83598041295004, "P_err": 0.0014635127, "tp": -1.5661150588895916, "tp_err": 0.39474192,
     "e": 0.11581841564202426, "omega": 171.78525173398245},
    {"id": "V1", "gaia": "1981522645662869504", "group": "other_variable", "note": "ASAS-SN YSO",
     "P": 4.617179402589245, "P_err": 0.00015065829, "tp": 1.8514123116430696, "tp_err": 0.27467352,
     "e": 0.047503383483687836, "omega": 202.7403199900383},
    {"id": "V2", "gaia": "3331368263337545984", "group": "other_variable", "note": "VSX YSO; ASAS-SN ROT:",
     "P": 12.98573023956955, "P_err": 0.0030179827, "tp": 4.048937179873419, "tp_err": 0.83084095,
     "e": 0.07937408385641687, "omega": 18.5456578179483},
    {"id": "V3", "gaia": "3699571785236018944", "group": "other_variable", "note": "VSX ROT 5.9991 d",
     "P": 9.555884016771172, "P_err": 0.0072495155, "tp": 0.20790441550167343, "tp_err": 0.31990656,
     "e": 0.4044023082836636, "omega": 242.98576213070612},
    {"id": "V4", "gaia": "4118543341091840512", "group": "other_variable", "note": "VSX ROT 17.161 d",
     "P": 12.05108077296159, "P_err": 0.0032155984, "tp": 2.6757965557312295, "tp_err": 2.9305558,
     "e": 0.04651101889946574, "omega": 154.4639448972188},
    {"id": "V5", "gaia": "5742769435400278528", "group": "other_variable", "note": "VSX RS",
     "P": 5.585824513909981, "P_err": 0.0004829898, "tp": 1.2623250267467758, "tp_err": 0.16655006,
     "e": 0.17210371877283956, "omega": 168.9543918849563},
]
BY_GAIA = {s["gaia"]: s for s in STARS}


def _f(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "null", "none", "--"):
        return None
    try:
        y = float(s)
    except ValueError:
        return None
    return y if math.isfinite(y) else None


def _flag(x):
    return str(x).strip().lower() in ("1", "true", "t", "yes")


def wrap(d):
    """Phase wrapped to (-0.5, 0.5]."""
    d = d % 1.0
    return d - 1.0 if d > 0.5 else d


def conj_phases(e=None, omega_deg=None, solution_type=None):
    """Phases after t_periastron at which component 1 is (behind, in front); as conj_map 0.2.0."""
    if e is None or omega_deg is None:
        if solution_type and str(solution_type).strip().lower().startswith("eclipsing"):
            return (0.0, 0.5)
        return (0.25, 0.75)
    out = []
    for target in (90.0, 270.0):
        nu = math.radians(target - omega_deg)
        E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
        M = E - e * math.sin(E)
        out.append((M / (2.0 * math.pi)) % 1.0)
    return (out[0], out[1])


def make_eph(P, tp, e, omega, ref, solution_type=None, source="dr3"):
    ph_b, ph_f = conj_phases(e, omega, solution_type)
    return {"p": P, "t0": ref + tp + ph_b * P, "sec": (ph_f - ph_b) % 1.0, "source": source}


def ephemeris(star, dr4_row=None):
    """Binding ephemeris: the DR4 orbit if one is given (flagged if its period differs by > 2%),
    else the frozen DR3 elements."""
    if dr4_row:
        P = _f(dr4_row.get("period"))
        tp = _f(dr4_row.get("t_periastron"))
        if P is not None and tp is not None and P > 0:
            ref = REF_BTJD["dr4"]
            rep = _f(dr4_row.get("ref_epoch"))
            if rep is not None:
                ref = 2451545.0 + (rep - 2000.0) * 365.25 - 2457000.0
            st = dr4_row.get("nss_solution_type") or dr4_row.get("solution_type") or None
            src = "dr4" if abs(P - star["P"]) <= PERIOD_TOL * star["P"] else "dr4_period_changed"
            eph = make_eph(P, tp, _f(dr4_row.get("eccentricity")), _f(dr4_row.get("arg_periastron")), ref, st, src)
            eph["dr4_solution_type"] = st
            return eph
    return make_eph(star["P"], star["tp"], star["e"], star["omega"], REF_BTJD["dr3"], "SB1", "dr3")


def phase(btjd, eph):
    return wrap((btjd - eph["t0"]) / eph["p"])


def in_window(ph, eph):
    h = HALF + 1e-12
    return abs(wrap(ph)) <= h or abs(wrap(ph - eph["sec"])) <= h


def window_fraction(eph):
    sep = abs(wrap(eph["sec"]))
    return 4.0 * HALF - max(0.0, 2.0 * HALF - sep)


def median(v):
    v = sorted(v)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def clean(rows, drop_var=False):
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


def _solve3(A, b):
    """Solve a 3x3 linear system by Gaussian elimination with partial pivoting; None if singular."""
    M = [list(A[i]) + [b[i]] for i in range(3)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c]) < 1e-12:
            return None
        M[c], M[piv] = M[piv], M[c]
        for r in range(3):
            if r != c:
                f = M[r][c] / M[c][c]
                for j in range(c, 4):
                    M[r][j] -= f * M[c][j]
    return [M[i][3] / M[i][i] for i in range(3)]


def ell_fit(out_rows, eph):
    """Least-squares G = c0 + a cos(4 pi d) + b sin(4 pi d) on out-of-window epochs, d = phase from
    the first conjunction. a > 0 means faint at both conjunctions (ellipsoidal-like)."""
    if len(out_rows) < ELL_MIN_N:
        return None
    A = [[0.0] * 3 for _ in range(3)]
    y = [0.0] * 3
    for r in out_rows:
        x = 4.0 * math.pi * phase(r["btjd"], eph)
        v = (1.0, math.cos(x), math.sin(x))
        for i in range(3):
            y[i] += v[i] * r["g"]
            for j in range(3):
                A[i][j] += v[i] * v[j]
    sol = _solve3(A, y)
    if sol is None:
        return None
    return {"c0": sol[0], "a": sol[1], "b": sol[2], "n_out": len(out_rows)}


def grade_star(rows, star, eph, drop_var=False):
    rows = clean(rows, drop_var)
    w = window_fraction(eph)
    res = {"id": star["id"], "gaia": star["gaia"], "group": star["group"], "ephemeris": eph,
           "n_epochs": len(rows), "w": w}
    out = [r for r in rows if not in_window(phase(r["btjd"], eph), eph)]
    if not out:
        res.update({"verdict": "NO_DATA", "label": "NO_DATA", "n": 0, "k": 0, "p_binom": 1.0})
        return res
    m0 = median([r["g"] for r in out])
    s = 1.4826 * median([abs(r["g"] - m0) for r in out])
    thr = max(3.0 * s, THR_MIN)
    faint, inw = [], []
    for r in rows:
        ph = phase(r["btjd"], eph)
        if r["g"] - m0 >= thr - 1e-9:
            e = {"btjd": r["btjd"], "g": r["g"], "depth": round(r["g"] - m0, 4), "phase": round(ph, 5),
                 "in": in_window(ph, eph)}
            faint.append(e)
            if e["in"]:
                inw.append(e)
    n, k = len(faint), len(inw)
    pv = binom_tail(k, n, w) if n else 1.0
    n_tr = count_transits([e["btjd"] for e in inw])
    confirm = pv < P_CONFIRM and k >= 2 and n_tr >= 2
    fail = n >= 5 and k / n <= 2 * w + 1e-12
    if confirm and fail:
        verdict = "INCONCLUSIVE"
    elif confirm:
        verdict = "CONFIRMED"
    elif fail:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    fit = ell_fit(out, eph)
    ell = False
    sigma_a = None
    if fit is not None:
        sigma_a = s * math.sqrt(2.0 / fit["n_out"])
        ell = fit["a"] > 0 and fit["a"] >= max(ELL_SIGMA * sigma_a, ELL_MIN)
    if verdict == "CONFIRMED":
        label = "CONJUNCTION_DIMMING_ELLIPSOIDAL_POSSIBLE" if ell else "ECLIPSE_CANDIDATE"
    else:
        label = verdict
    res.update({"m0": round(m0, 4), "s": round(s, 4), "thr": round(thr, 4), "n": n, "k": k,
                "transits_in_window": n_tr, "p_binom": pv, "verdict": verdict, "label": label,
                "ellipsoidal_fit": fit, "sigma_a": sigma_a, "ellipsoidal_signal": ell, "faint": faint})
    return res


def pooled(results, group=None):
    use = [r for r in results if r.get("verdict") != "NO_DATA" and (group is None or r.get("group") == group)]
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
    return {"group": group or "all", "stars": [r["id"] for r in use], "N": N, "K": K,
            "expected_K": round(expect, 6), "p": pv, "verdict": verdict}


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def read_orbits(path):
    rows = {}
    if path and os.path.exists(path):
        for r in read_csv(path):
            key = str(r.get("dr3_source_id") or r.get("source_id") or "").strip()
            if key:
                rows[key] = r
    return rows


def main(argv):
    ind = argv[argv.index("--in-dir") + 1] if "--in-dir" in argv else "in"
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    orb = read_orbits(argv[argv.index("--orbits") + 1] if "--orbits" in argv else None)
    os.makedirs(out, exist_ok=True)
    binding, sens, dr3_only = [], [], []
    for st in STARS:
        path = os.path.join(ind, st["gaia"] + ".csv")
        rows = read_csv(path) if os.path.exists(path) else []
        eph = ephemeris(st, orb.get(st["gaia"]))
        binding.append(grade_star(rows, st, eph))
        sens.append(grade_star(rows, st, eph, drop_var=True))
        dr3_only.append(grade_star(rows, st, ephemeris(st)))
        b = binding[-1]
        print(st["id"], st["gaia"], eph["source"], b["label"], "n=%s k=%s p=%.3g" % (b["n"], b["k"], b["p_binom"]))
    doc = {"version": VERSION, "rules": "findings/2026-12-01-dr4-k3-followup-prereg.md",
           "binding": binding, "pooled_all": pooled(binding),
           "pooled_unlisted": pooled(binding, "unlisted"), "pooled_other_variable": pooled(binding, "other_variable"),
           "sensitivity_variability_rejected_dropped": sens, "sensitivity_dr3_ephemeris": dr3_only}
    print("pooled all:", doc["pooled_all"]["verdict"], "K=%d N=%d p=%.3g" % (
        doc["pooled_all"]["K"], doc["pooled_all"]["N"], doc["pooled_all"]["p"]))
    with open(os.path.join(out, "dr4_k3_followup.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
