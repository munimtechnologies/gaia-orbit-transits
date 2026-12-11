# vet_d1.py - vetting tests for brown-dwarf-mass companions found by the fixed-ephemeris Gaia DR4 velocity fits
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Vetting amendment, frozen 11 Dec 2026 (about 22 UTC) while toi-blind-rvfit-v2 was still running (575 of 1,276 TOIs
done): findings/2026-12-11-toi-blind-vetting-amendment.md. It adds tests; it changes nothing in the frozen search,
its decision rule or its five graded predictions (C1, C2, N1, D1, D2), which are graded by toi_blind_rvfit.grade().

Why: the first open TOI the search verified in the brown-dwarf range (TOI-2597.01, about 31 MJup) has Gaia DR4
RUWE 8.2, a near-equal companion star 0.09 arcsec away in speckle images (ExoFOP), and velocities that rise by
about 4 km/s between its 2021 and 2022 Gaia epochs while the early epochs fall near TESS phase 0.25 and the later
ones near 0.75. A slow drift sampled that way imitates a wobble at the TESS period. The frozen rule cannot tell the
two apart, so every brown-dwarf-range companion gets these tests before anyone calls it a brown dwarf:

  V1 trend     refit v = gamma + c (t - tmean) + a sin(2 pi phi) + b cos(2 pi phi); K = -a must stay >= 5 sigma
               (errors scaled by the reduced chi-square when > 1) and >= half of the frozen fit's K.
  V2 halves    split the epochs in time order into two halves, fit each with the frozen toi2836_rvfit.fit();
               both K >= 2 sigma (scaled) and |K1 - K2| <= 3 sigma combined. Fewer than 5 epochs in a half,
               or a singular fit: not testable.
  V3 coverage  at least 2 epochs within 0.125 in phase of each quadrature (0.25 and 0.75).
  V4 RUWE      Gaia DR4 ruwe < 1.4 (a larger value means the photocentre wobbles: a resolved-scale companion
               whose light can blend the spectrum).
  V5 blend     no other Gaia DR4 source within 5 arcsec less than 3 mag fainter in G than the target.

"vetted_rv" = V1, V2 and V3 pass. "vetted" = all five pass. Rows tested: every verified row whose frozen mass is
13 <= m2 < 80 MJup (ephemeris good where the input records it). Group "open" = TFOPWG PC/APC, else "calibration".

    python vet_d1.py --in-dir <folder with toi_blind_rvfit.json and epochs/> --out-dir <folder>
"""
import argparse
import csv
import json
import math
import os

import dr4_transit_rv as F           # frozen 0.1.0: fnum
import toi2836_rvfit as R            # frozen 0.1.0: fit, phase
import toi_bd_rvfit as B             # frozen 0.1.0: epochs_for

VERSION = "0.1.0"
BD_MIN, STAR_MIN = 13.0, 80.0
OPEN = ("PC", "APC")
TREND_K_SIG = 5.0
TREND_K_FRAC = 0.5
HALF_MIN_N = 5
HALF_K_SIG = 2.0
SPLIT_SIG = 3.0
QUAD_HALF_WIDTH = 0.125
QUAD_MIN = 2
RUWE_MAX = 1.4
NEIGH_DG = 3.0
VC_FRAC, VC_MIN_N = 2.0 / 3.0, 3
DAYS_PER_YEAR = 365.25


# ------------------------------------------------------------------ linear algebra
def solve(m, y):
    """Solve an n x n linear system by Gaussian elimination with partial pivoting."""
    n = len(y)
    a = [[float(x) for x in m[i]] + [float(y[i])] for i in range(n)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[piv][c]) < 1e-300:
            raise ZeroDivisionError("singular matrix")
        a[c], a[piv] = a[piv], a[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                for k in range(c, n + 1):
                    a[r][k] -= f * a[c][k]
    return [a[i][n] / a[i][i] for i in range(n)]


def inverse(m):
    n = len(m)
    cols = [solve(m, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


# ------------------------------------------------------------------ tests (pure functions)
def fit_trend(rows, p, t0):
    """V1 model: gamma + slope (t - tmean)/yr + a sin + b cos, weighted least squares. K = -a."""
    n = len(rows)
    if n < 6:
        return {"status": "too few epochs", "n": n}
    tm = sum(r["t"] for r in rows) / n
    nm = [[0.0] * 4 for _ in range(4)]
    y = [0.0] * 4
    feats = []
    for r in rows:
        x = (r["t"] - tm) / DAYS_PER_YEAR
        th = 2.0 * math.pi * R.phase(r["t"], p, t0)
        f = (1.0, x, math.sin(th), math.cos(th))
        w = 1.0 / (r["e"] * r["e"])
        feats.append((f, w, r["v"]))
        for i in range(4):
            y[i] += w * f[i] * r["v"]
            for j in range(4):
                nm[i][j] += w * f[i] * f[j]
    try:
        sol = solve(nm, y)
        cov = inverse(nm)
    except ZeroDivisionError:
        return {"status": "singular", "n": n}
    chi2 = sum(w * (v - sum(sol[i] * f[i] for i in range(4))) ** 2 for f, w, v in feats)
    red = chi2 / (n - 4)
    s = math.sqrt(max(1.0, red))
    k = -sol[2]
    ke = math.sqrt(max(cov[2][2], 0.0)) * s
    return {"status": "ok", "n": n, "K_kms": k, "K_err_kms_scaled": ke, "K_sig": (k / ke) if ke > 0 else 0.0,
            "slope_kms_per_yr": sol[1], "slope_err_kms_per_yr": math.sqrt(max(cov[1][1], 0.0)) * s,
            "b_kms": sol[3], "gamma_kms": sol[0], "chi2_reduced": red}


def v1_verdict(ft, k_frozen):
    if ft.get("status") != "ok" or k_frozen is None:
        return "not testable"
    return "pass" if (ft["K_sig"] >= TREND_K_SIG and ft["K_kms"] >= TREND_K_FRAC * k_frozen) else "fail"


def half_fits(rows, p, t0):
    """V2: frozen fit on each time-ordered half. Returns (verdict, [half1, half2])."""
    srt = sorted(rows, key=lambda r: r["t"])
    h = len(srt) // 2
    out = []
    for part in (srt[:h], srt[h:]):
        if len(part) < HALF_MIN_N:
            out.append({"status": "too few epochs", "n": len(part)})
            continue
        try:
            f = R.fit(part, p=p, t0=t0)
        except ZeroDivisionError:
            out.append({"status": "singular", "n": len(part)})
            continue
        s = math.sqrt(max(1.0, f["chi2_reduced"]))
        ke = f["K_err_kms"] * s
        out.append({"status": "ok", "n": len(part), "t_first": part[0]["t"], "t_last": part[-1]["t"],
                    "K_kms": f["K_kms"], "K_err_kms_scaled": ke, "K_sig": (f["K_kms"] / ke) if ke > 0 else 0.0,
                    "chi2_reduced": f["chi2_reduced"]})
    if any(h_.get("status") != "ok" for h_ in out):
        return "not testable", out
    a, b = out
    ok = (a["K_sig"] >= HALF_K_SIG and b["K_sig"] >= HALF_K_SIG and
          abs(a["K_kms"] - b["K_kms"]) <= SPLIT_SIG * math.hypot(a["K_err_kms_scaled"], b["K_err_kms_scaled"]))
    return ("pass" if ok else "fail"), out


def quad_counts(rows, p, t0):
    q1 = sum(1 for r in rows if abs(R.phase(r["t"], p, t0) - 0.25) < QUAD_HALF_WIDTH)
    q3 = sum(1 for r in rows if abs(R.phase(r["t"], p, t0) - 0.75) < QUAD_HALF_WIDTH)
    return q1, q3


def v3_verdict(q1, q3):
    return "pass" if (q1 >= QUAD_MIN and q3 >= QUAD_MIN) else "fail"


def ruwe_verdict(row):
    ru = F.fnum((row.get("gaia") or {}).get("ruwe"))
    if ru is None:
        return "not testable", None
    return ("pass" if ru < RUWE_MAX else "fail"), ru


def neighbour_verdict(row):
    g0 = F.fnum((row.get("gaia") or {}).get("phot_g_mean_mag"))
    if g0 is None or row.get("neighbours_5as") is None:
        return "not testable", []
    bright = []
    for nb in row.get("neighbours_5as") or []:
        g = F.fnum(nb[1]) if len(nb) > 1 else None
        if g is not None and g - g0 < NEIGH_DG:
            bright.append(nb)
    return ("pass" if not bright else "fail"), bright


# ------------------------------------------------------------------ selection and grading
def select(doc):
    out = []
    for r in doc.get("results", []):
        f = r.get("fit") or {}
        m2 = f.get("m2_mjup")
        if f.get("status") != "verified" or m2 is None or not (BD_MIN <= m2 < STAR_MIN):
            continue
        if r.get("ephem_ok", True) is not True:
            continue
        out.append(r)
    return out


def vet_row(r, cache, log):
    f = r.get("fit") or {}
    res = {"toi": r.get("toi"), "tic": r.get("tic"), "tfopwg_disp": r.get("tfopwg_disp"),
           "group": "open" if r.get("tfopwg_disp") in OPEN else "calibration", "source_id": r.get("source_id"),
           "bd_control": r.get("bd_control"), "archive": r.get("archive"), "tess_P": r.get("tess_P"),
           "frozen_K_kms": f.get("K_kms"), "frozen_K_err_kms_scaled": f.get("K_err_kms_scaled"),
           "frozen_m2_mjup": f.get("m2_mjup"), "frozen_m2_plus_2sigma_mjup": f.get("m2_plus_2sigma_mjup"),
           "frozen_chi2_reduced": f.get("chi2_reduced"), "host_mass": r.get("host_mass")}
    if r.get("depth_ppm") and r.get("st_rad"):
        res["radius_rjup_from_depth"] = math.sqrt(r["depth_ppm"] * 1e-6) * r["st_rad"] * 9.731
    p, t0 = r.get("tess_P"), r.get("tess_T0_btjd")
    rows = B.epochs_for(r.get("source_id"), cache, log) if r.get("source_id") else None
    if not rows or p is None or t0 is None:
        res["status"] = "no data"
        res["vetted_rv"] = res["vetted"] = False
        return res
    res["status"] = "ok"
    res["n_epochs"] = len(rows)
    res["t_span_days"] = max(x["t"] for x in rows) - min(x["t"] for x in rows)
    ft = fit_trend(rows, p, t0)
    res["V1_trend"] = {"verdict": v1_verdict(ft, f.get("K_kms")), "fit": ft}
    if ft.get("status") == "ok" and ft.get("K_kms") is not None:
        res["V1_trend"]["m2_mjup_with_trend"] = R.companion_mass_mjup(max(ft["K_kms"], 0.0), p,
                                                                      r.get("host_mass") or 1.0)
    v2, halves = half_fits(rows, p, t0)
    res["V2_halves"] = {"verdict": v2, "halves": halves}
    q1, q3 = quad_counts(rows, p, t0)
    res["V3_coverage"] = {"verdict": v3_verdict(q1, q3), "n_q025": q1, "n_q075": q3}
    v4, ru = ruwe_verdict(r)
    res["V4_ruwe"] = {"verdict": v4, "ruwe": ru}
    v5, bright = neighbour_verdict(r)
    res["V5_blend"] = {"verdict": v5, "bright_neighbours": bright}
    rv_tests = [res["V1_trend"]["verdict"], v2, res["V3_coverage"]["verdict"]]
    res["vetted_rv"] = all(v == "pass" for v in rv_tests)
    res["vetted"] = res["vetted_rv"] and v4 == "pass" and v5 == "pass"
    return res


def grade_vet(vets):
    cal = [v for v in vets if v["group"] == "calibration" and v.get("status") == "ok"]
    n_ok = sum(1 for v in cal if v["vetted"])
    vc = {"calibration": [v["toi"] for v in cal], "vetted": [v["toi"] for v in cal if v["vetted"]], "n": len(cal),
          "verdict": "not gradable" if len(cal) < VC_MIN_N else
          ("PASS" if n_ok >= VC_FRAC * len(cal) - 1e-9 else "FAIL")}
    opn = [v for v in vets if v["group"] == "open" and v.get("status") == "ok"]
    vd = {"open": [v["toi"] for v in opn], "open_vetted": [v["toi"] for v in opn if v["vetted"]],
          "open_vetted_rv_only": [v["toi"] for v in opn if v["vetted_rv"]],
          "open_vetted_and_robust": [v["toi"] for v in opn if v["vetted"] and
                                     (v.get("frozen_m2_plus_2sigma_mjup") or 1e9) < STAR_MIN]}
    vd["verdict"] = "candidates" if vd["open_vetted"] else "none"
    return {"VC": vc, "VD": vd}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--json-name", default="toi_blind_rvfit.json")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    with open(os.path.join(a.in_dir, a.json_name), encoding="utf-8") as fh:
        doc = json.load(fh)
    cache = os.path.join(a.in_dir, "epochs")
    os.makedirs(a.out_dir, exist_ok=True)
    log = []
    vets = [vet_row(r, cache, log) for r in select(doc)]
    grades = grade_vet(vets)
    stem = os.path.splitext(a.json_name)[0]
    out = {"version": VERSION, "input": a.json_name, "input_version": doc.get("version"),
           "criteria": {"TREND_K_SIG": TREND_K_SIG, "TREND_K_FRAC": TREND_K_FRAC, "HALF_MIN_N": HALF_MIN_N,
                        "HALF_K_SIG": HALF_K_SIG, "SPLIT_SIG": SPLIT_SIG, "QUAD_HALF_WIDTH": QUAD_HALF_WIDTH,
                        "QUAD_MIN": QUAD_MIN, "RUWE_MAX": RUWE_MAX, "NEIGH_DG": NEIGH_DG, "VC_FRAC": VC_FRAC},
           "grades": grades, "vets": vets, "log": log}
    with open(os.path.join(a.out_dir, "vet_%s.json" % stem), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    cols = ["toi", "tfopwg_disp", "group", "source_id", "frozen_K_kms", "frozen_m2_mjup", "frozen_m2_plus_2sigma_mjup",
            "V1", "K_trend_kms", "K_trend_sig", "slope_kms_per_yr", "m2_mjup_with_trend", "V2", "K_half1", "K_half2",
            "V3", "V4", "ruwe", "V5", "vetted_rv", "vetted"]
    with open(os.path.join(a.out_dir, "vet_%s.csv" % stem), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for v in vets:
            t1 = (v.get("V1_trend") or {})
            ft = t1.get("fit") or {}
            hv = (v.get("V2_halves") or {}).get("halves") or [{}, {}]
            w.writerow([v.get("toi"), v.get("tfopwg_disp"), v.get("group"), v.get("source_id"), v.get("frozen_K_kms"),
                        v.get("frozen_m2_mjup"), v.get("frozen_m2_plus_2sigma_mjup"), t1.get("verdict"),
                        ft.get("K_kms"), ft.get("K_sig"), ft.get("slope_kms_per_yr"), t1.get("m2_mjup_with_trend"),
                        (v.get("V2_halves") or {}).get("verdict"), hv[0].get("K_kms"),
                        hv[1].get("K_kms") if len(hv) > 1 else None, (v.get("V3_coverage") or {}).get("verdict"),
                        (v.get("V4_ruwe") or {}).get("verdict"), (v.get("V4_ruwe") or {}).get("ruwe"),
                        (v.get("V5_blend") or {}).get("verdict"), v.get("vetted_rv"), v.get("vetted")])
    for v in vets:
        print(v.get("toi"), v.get("tfopwg_disp"), "m2=%s" % v.get("frozen_m2_mjup"),
              "V1=%s V2=%s V3=%s V4=%s V5=%s" % ((v.get("V1_trend") or {}).get("verdict"),
                                                  (v.get("V2_halves") or {}).get("verdict"),
                                                  (v.get("V3_coverage") or {}).get("verdict"),
                                                  (v.get("V4_ruwe") or {}).get("verdict"),
                                                  (v.get("V5_blend") or {}).get("verdict")),
              "vetted=%s" % v.get("vetted"), flush=True)
    print(json.dumps({"n_vetted_rows": len(vets), "grades": grades}, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
