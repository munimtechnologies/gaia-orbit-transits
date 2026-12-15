# transit_astro_amp.py - does the size of Gaia DR4's astrometric wobble agree with Gaia's own epoch velocities,
# for orbits that TESS transits pin to edge-on? A transit-anchored check of DR4 astrometric amplitudes at short periods.
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Pre-registered test, frozen 15 Dec 2026 before any epoch velocity was fitted for this purpose:
findings/2026-12-15-toi-astro-amp-prereg.md.

toi-astro-orbits-v1 (graded 15 Dec 2026) found 97 TESS candidates with a Gaia DR4 orbit that carries an inclination
at the TESS period; 88 are edge-on. For a dark companion the astrometric orbit predicts the star's velocity
semi-amplitude with no mass needed:

    K_ast0 = 2 pi (a0 / parallax) sin(i) / P            (circular; a0/parallax in au, P in days)

The same star's Gaia DR4 epoch velocities, fitted at the TESS period and transit time with the frozen rule
(toi_bd_rvfit.assess), give K_rv independently for solutions of type Orbital and OrbitalAlternative, which use
astrometry only. This job compares the two. A luminous companion makes a0 (photocentre) smaller, so K_ast0 < K_rv;
a selection ("winner's curse") bias of low-significance astrometric solutions makes K_ast0 > K_rv.

    python transit_astro_amp.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os

import dr4_transit_rv as F           # frozen 0.1.0: fnum
import toi2836_rvfit as R            # frozen 0.1.0: GAIA_TIME_MINUS_BTJD
import toi_bd_rvfit as B             # frozen 0.1.0: assess (fit + decision rule), fetch_text, epochs_for, toi_ephemerides

VERSION = "0.1.0"
MATCHES_URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
               "data/toi-astro-orbits/toi_astro_matches.csv")
BTJD0 = 2457000.0
KMS_PER_AU_DAY = 149597870.7 / 86400.0
TWO_PI = 2.0 * math.pi

# ------------------------------------------------------------------ frozen sample and criteria
ASTRO_ONLY = ("Orbital", "OrbitalAlternative")          # astrometry-only solutions: the graded sample
ASTRO_SPECTRO = ("AstroSpectroSB1", "AstroSpectroSB2")  # used Gaia velocities already: exploratory only
PHASE_ERR_MAX = 0.10      # largest TESS ephemeris phase error at the Gaia epochs (orbits)
K_SIG_DET = 3.0           # A1: velocity wobble "seen"
K_SIG_RATIO = 5.0         # A3, A4: stars whose K_rv is good enough for a ratio
SIG_SPLIT = 10.0          # A4: Gaia astrometric significance split
A1_MIN_FRAC, A1_MIN_N = 0.60, 15
A2_MIN_RHO, A2_MIN_N = 0.50, 15
A3_LO, A3_HI, A3_MIN_N = 0.80, 1.25, 10
A4_MIN_GROUP, A4_P_MAX = 6, 0.05

OUT_KEYS = ("toi", "tic", "disp", "source_id", "G", "solution_type", "group", "significance", "P_tess", "P_orb",
            "inclination", "inclination_error", "e", "a0_mas", "a0_err_mas", "parallax", "m1", "K_ast0_kms",
            "K_ast0_err_kms", "K_ast_e_kms", "n_epochs", "phase_err_orbits", "ephem_ok", "status", "usable",
            "K_rv_kms", "K_rv_err_kms", "K_sig", "b_sig", "chi2_reduced", "q", "m2_rv_mjup", "m2_dark_mjup",
            "K_gaia_sb1_kms")


# ------------------------------------------------------------------ pure functions (tested)
def k_ast0(a0_mas, plx_mas, incl_deg, p_days):
    """Velocity semi-amplitude (km/s) of the star implied by a circular astrometric orbit of a dark companion."""
    if None in (a0_mas, plx_mas, incl_deg, p_days) or plx_mas <= 0.0 or p_days <= 0.0:
        return None
    return TWO_PI * KMS_PER_AU_DAY * (a0_mas / plx_mas) * abs(math.sin(math.radians(incl_deg))) / p_days


def k_ast_e(k0, e):
    """The same with Gaia's eccentricity: K = K0 / sqrt(1 - e^2). None if e is missing or >= 1."""
    if k0 is None or e is None or not 0.0 <= e < 1.0:
        return None
    return k0 / math.sqrt(1.0 - e * e)


def select_rows(dict_rows):
    """Real, factor-1 matches of an astrometric type with a0, parallax, inclination and period."""
    out = []
    for d in dict_rows:
        if (d.get("kind") or "").strip() != "real":
            continue
        fac = F.fnum(d.get("factor"))
        if fac is None or abs(fac - 1.0) > 1e-9:
            continue
        st = (d.get("solution_type") or "").strip()
        if st in ASTRO_ONLY:
            group = "astro_only"
        elif st in ASTRO_SPECTRO:
            group = "astro_spectro"
        else:
            continue
        a0, plx = F.fnum(d.get("a0_mas")), F.fnum(d.get("parallax"))
        inc, p_orb = F.fnum(d.get("inclination")), F.fnum(d.get("P_orb"))
        if None in (a0, plx, inc, p_orb) or plx <= 0.0:
            continue
        out.append({"toi": (d.get("toi") or "").strip(), "tic": d.get("tic"), "disp": d.get("disp"),
                    "source_id": (d.get("source_id") or "").strip(), "G": F.fnum(d.get("G")),
                    "solution_type": st, "group": group, "significance": F.fnum(d.get("significance")),
                    "P_tess": F.fnum(d.get("P_tess")), "P_orb": p_orb, "inclination": inc,
                    "inclination_error": F.fnum(d.get("inclination_error")), "e": F.fnum(d.get("e")),
                    "a0_mas": a0, "a0_err_mas": F.fnum(d.get("a0_err_mas")), "parallax": plx,
                    "m1": F.fnum(d.get("m1")), "m2_dark_mjup": F.fnum(d.get("m2_dark_mjup")),
                    "K_gaia_sb1_kms": F.fnum(d.get("K_kms"))})
    return out


def phase_err_orbits(times_gaia, p, p_err, t0_btjd, t0_err):
    """Largest ephemeris phase error (orbits) at the Gaia epochs; None if an error is missing."""
    if p_err is None or t0_err is None or not times_gaia or not p:
        return None
    worst = 0.0
    for t in times_gaia:
        n = abs((t - R.GAIA_TIME_MINUS_BTJD - t0_btjd) / p)
        worst = max(worst, n * abs(p_err) / p + abs(t0_err) / p)
    return worst


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def ranks(xs):
    """Average ranks (1-based) with ties sharing the mean rank."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    rk = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        mean_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            rk[order[k]] = mean_rank
        i = j + 1
    return rk


def spearman(x, y):
    """Spearman rank correlation; None for fewer than 3 points or a constant list."""
    n = len(x)
    if n < 3 or n != len(y):
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


def mann_whitney_greater(a, b):
    """One-sided p-value (normal approximation, continuity corrected) that values in `a` tend to exceed `b`."""
    na, nb = len(a), len(b)
    if na == 0 or nb == 0:
        return None
    rk = ranks(list(a) + list(b))
    u = sum(rk[:na]) - na * (na + 1) / 2.0
    mean = na * nb / 2.0
    sd = math.sqrt(na * nb * (na + nb + 1) / 12.0)
    if sd <= 0.0:
        return None
    z = (u - mean - 0.5) / sd
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def ratio_rows(rows):
    """Usable rows whose velocity wobble is measured well enough for a ratio q = K_ast0 / K_rv."""
    return [r for r in rows if r.get("usable") and (r.get("K_rv_kms") or 0.0) > 0.0 and
            (r.get("K_sig") or 0.0) >= K_SIG_RATIO and r.get("K_ast0_kms") is not None]


def grade(results):
    g = {}
    s = [r for r in results if r.get("group") == "astro_only" and r.get("usable") and
         r.get("K_ast0_kms") is not None]
    det = [r for r in s if (r.get("K_rv_kms") or 0.0) > 0.0 and (r.get("K_sig") or 0.0) >= K_SIG_DET]
    frac = (len(det) / len(s)) if s else None
    g["A1"] = {"n": len(s), "seen": len(det), "fraction": frac,
               "verdict": "not gradable" if len(s) < A1_MIN_N else
               ("PASS" if frac >= A1_MIN_FRAC - 1e-12 else "FAIL")}
    rho = spearman([r["K_ast0_kms"] for r in s], [r["K_rv_kms"] for r in s]) if len(s) >= 3 else None
    g["A2"] = {"n": len(s), "spearman": rho,
               "verdict": "not gradable" if len(s) < A2_MIN_N or rho is None else
               ("PASS" if rho >= A2_MIN_RHO else "FAIL")}
    t = ratio_rows(s)
    qs = [r["K_ast0_kms"] / r["K_rv_kms"] for r in t]
    med = median(qs)
    g["A3"] = {"n": len(t), "median_q": med,
               "verdict": "not gradable" if len(t) < A3_MIN_N else
               ("PASS" if A3_LO <= med <= A3_HI else "FAIL")}
    lo = [r["K_ast0_kms"] / r["K_rv_kms"] for r in t if (r.get("significance") or 0.0) < SIG_SPLIT]
    hi = [r["K_ast0_kms"] / r["K_rv_kms"] for r in t if (r.get("significance") or 0.0) >= SIG_SPLIT]
    p = mann_whitney_greater(lo, hi) if lo and hi else None
    mlo, mhi = median(lo), median(hi)
    gradable = len(lo) >= A4_MIN_GROUP and len(hi) >= A4_MIN_GROUP and p is not None
    g["A4"] = {"n_low_sig": len(lo), "n_high_sig": len(hi), "median_q_low_sig": mlo, "median_q_high_sig": mhi,
               "mann_whitney_p": p,
               "verdict": "not gradable" if not gradable else
               ("PASS" if (mlo > mhi and p < A4_P_MAX) else "FAIL")}
    # exploratory, not graded
    x = [r for r in results if r.get("group") == "astro_spectro" and r.get("usable") and
         r.get("K_ast0_kms") is not None]
    tx = ratio_rows(x)
    g["E_astro_spectro"] = {"n": len(x), "n_ratio": len(tx),
                            "median_q": median([r["K_ast0_kms"] / r["K_rv_kms"] for r in tx])}
    g["E_q_above_1"] = {"n": len(qs), "above": sum(1 for q in qs if q > 1.0)}
    qe = [r["K_ast_e_kms"] / r["K_rv_kms"] for r in t if r.get("K_ast_e_kms") is not None]
    g["E_median_q_with_gaia_e"] = median(qe)
    g["E_rows"] = [[r["toi"], r["solution_type"], r.get("significance"), round(r["K_ast0_kms"], 2),
                    round(r["K_rv_kms"], 2), round(r["K_rv_err_kms"], 2),
                    round(r["K_ast0_kms"] / r["K_rv_kms"], 3)] for r in t]
    return g


# ------------------------------------------------------------------ network and run
def run_one(row, eph, cache, log):
    r = dict(row)
    k0 = k_ast0(r["a0_mas"], r["parallax"], r["inclination"], r["P_orb"])
    r["K_ast0_kms"] = k0
    r["K_ast0_err_kms"] = (k0 * r["a0_err_mas"] / r["a0_mas"]) if (k0 is not None and r.get("a0_err_mas") and
                                                                   r["a0_mas"] > 0) else None
    r["K_ast_e_kms"] = k_ast_e(k0, r.get("e"))
    r["usable"] = False
    if eph is None:
        r["status"] = "no TOI ephemeris"
        return r
    p, t0 = F.fnum(eph.get("pl_orbper")), F.fnum(eph.get("pl_tranmid"))
    if p is None or t0 is None or p <= 0.0:
        r["status"] = "no TOI ephemeris"
        return r
    t0_btjd = t0 - BTJD0
    rows = B.epochs_for(r["source_id"], cache, log)
    if rows is None:
        r["status"] = "no data"
        return r
    r["n_epochs"] = len(rows)
    pe = phase_err_orbits([x["t"] for x in rows], p, F.fnum(eph.get("pl_orbpererr1")), t0_btjd,
                          F.fnum(eph.get("pl_tranmiderr1")))
    r["phase_err_orbits"] = pe
    r["ephem_ok"] = bool(pe is not None and pe <= PHASE_ERR_MAX)
    try:
        fit = B.assess(rows, p, t0_btjd, r.get("m1") or 1.0)
    except (ArithmeticError, ValueError) as exc:
        r["status"] = "singular: %s" % str(exc)[:80]
        return r
    r["status"] = fit.get("status")
    if fit.get("status") not in ("verified", "not verified"):
        return r
    r["K_rv_kms"], r["K_rv_err_kms"] = fit["K_kms"], fit["K_err_kms_scaled"]
    r["K_sig"], r["b_sig"], r["chi2_reduced"] = fit["K_sig"], fit["b_sig"], fit["chi2_reduced"]
    r["m2_rv_mjup"] = fit["m2_mjup"]
    r["usable"] = r["ephem_ok"]
    if r["K_rv_kms"] > 0.0 and k0 is not None:
        r["q"] = k0 / r["K_rv_kms"]
    return r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cache = os.path.join(a.out_dir, "epochs")
    os.makedirs(cache, exist_ok=True)
    log = []
    txt, err = B.fetch_text(MATCHES_URL)
    if txt is None:
        print("matches csv failed: %s" % err, flush=True)
        return 3
    sample = select_rows(list(csv.DictReader(io.StringIO(txt))))
    print("sample %d (astro_only %d, astro_spectro %d)" % (
        len(sample), sum(1 for r in sample if r["group"] == "astro_only"),
        sum(1 for r in sample if r["group"] == "astro_spectro")), flush=True)
    if not sample:
        return 3
    ephs = B.toi_ephemerides([r["toi"] for r in sample], log)
    if not ephs:
        print("TOI ephemerides failed: %s" % "; ".join(log[-3:]), flush=True)
        return 3
    results = []
    for i, row in enumerate(sample):
        try:
            key = "%.2f" % float(row["toi"])
        except ValueError:
            key = row["toi"]
        r = run_one(row, ephs.get(key), cache, log)
        results.append(r)
        print("TOI-%s %s sig=%s K_ast0=%s K_rv=%s +/- %s %s" % (
            r["toi"], r["solution_type"], r.get("significance"),
            "%.2f" % r["K_ast0_kms"] if r.get("K_ast0_kms") is not None else "-",
            "%.2f" % r["K_rv_kms"] if r.get("K_rv_kms") is not None else "-",
            "%.2f" % r["K_rv_err_kms"] if r.get("K_rv_err_kms") is not None else "-", r.get("status")), flush=True)
        if (i + 1) % 20 == 0:
            print("done %d/%d" % (i + 1, len(sample)), flush=True)
    grades = grade(results)
    with open(os.path.join(a.out_dir, "toi_astro_amp.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(OUT_KEYS)
        for r in results:
            w.writerow(["" if r.get(k) is None else r.get(k) for k in OUT_KEYS])
    summary = {"version": VERSION, "n_sample": len(sample),
               "n_usable": sum(1 for r in results if r.get("usable")),
               "status_counts": {}, "grades": grades,
               "criteria": {"ASTRO_ONLY": ASTRO_ONLY, "PHASE_ERR_MAX": PHASE_ERR_MAX, "K_SIG_DET": K_SIG_DET,
                            "K_SIG_RATIO": K_SIG_RATIO, "SIG_SPLIT": SIG_SPLIT, "A1": [A1_MIN_FRAC, A1_MIN_N],
                            "A2": [A2_MIN_RHO, A2_MIN_N], "A3": [A3_LO, A3_HI, A3_MIN_N],
                            "A4": [A4_MIN_GROUP, A4_P_MAX]}, "log": log[-50:]}
    for r in results:
        summary["status_counts"][r.get("status")] = summary["status_counts"].get(r.get("status"), 0) + 1
    with open(os.path.join(a.out_dir, "toi_astro_amp_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps({k: v for k, v in grades.items() if k != "E_rows"}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
