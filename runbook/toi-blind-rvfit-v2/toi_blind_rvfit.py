# toi_blind_rvfit.py - blind fixed-ephemeris search of Gaia DR4 epoch velocities for transiting brown dwarfs among
# giant-sized TESS candidates that Gaia's own orbit pipeline did not match
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Pre-registered search, frozen 10 Dec 2026 before any epoch velocity of the new sample was fetched:
findings/2026-12-10-toi-blind-rvfit-prereg.md.

VERSION 0.1.1 (11 Dec 2026, transport-only amendment, findings/2026-12-11-toi-blind-rvfit-v2-amendment.md):
version 0.1.0 asked Gaia's TAP service for the column teff_gspphot, which gaiadr4.gaia_source does not have, so
every cone query failed and the 10 Dec run fetched no data at all (0 cone files, 0 epoch files). 0.1.1 drops that
column (it was only stored for reference and is used by no rule or prediction) and stops the run early if the first
20 cone queries all fail, instead of looping for hours. Sample, fit, decision rule and every prediction are unchanged.

toi_bd_rvfit.py 0.1.0 (graded 8 Dec 2026, 5 of 5 predictions passed) showed that Gaia DR4's per-transit RVS
velocities, fitted with the TESS period and transit time held fixed, weigh transiting brown dwarfs: 12 of 16 verified,
three published masses recovered, 0 of 15 wrong-period fits verified. It only looked at TOIs whose DR4 orbit already
matched the TESS period. This job asks the next question: among ALL giant-sized TESS candidates on bright stars, which
carry a brown-dwarf wobble at the TESS ephemeris that Gaia's pipeline did not publish as an orbit?

Sample (frozen): NASA Exoplanet Archive table `toi`, TFOPWG disposition PC, APC, CP or KP, TESS mag <= 12.0,
period 0.5-30 d, planet radius 6-30 Earth radii; minus every TOI already period-matched to a DR4 orbit
(data/toi-dr4-orbits/toi_dr4_period_matches.csv in this repository). Gaia DR4 star: brightest gaia_source within
5 arcsec with |G - Tmag| < 2 and rv_nb_transits >= 8. The fit and the verification rule are toi_bd_rvfit.assess()
UNCHANGED (frozen 0.1.0): >= 8 epochs, dchi2 >= 25, K >= 5 sigma, |b| < 3 sigma, chi2 rescaled when > 1.

    python toi_blind_rvfit.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import time
import urllib.parse

import dr4_transit_rv as F           # frozen 0.1.0: parse_epoch_csv, http, fnum
import toi2836_rvfit as R            # frozen 0.1.0: fit, companion_mass_mjup, phase, GAIA_TIME_MINUS_BTJD
import toi_bd_rvfit as B             # frozen 0.1.0: assess (decision rule), fetch_text, epochs_for, binned

VERSION = "0.1.1"
TOI_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
MATCHES_URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
               "data/toi-dr4-orbits/toi_dr4_period_matches.csv")

# ------------------------------------------------------------------ frozen sample and criteria
TMAG_MAX = 12.0
P_MIN, P_MAX = 0.5, 30.0
RADE_MIN, RADE_MAX = 6.0, 30.0
DISPS = ("PC", "APC", "CP", "KP")
OPEN = ("PC", "APC")
CONE_ARCSEC = 5.0
DMAG_MAX = 2.0
RV_NB_MIN = 8
PHASE_ERR_MAX = 0.10          # TESS ephemeris propagated back to the Gaia epochs, in orbits
BD_MIN, STAR_MIN = 13.0, 80.0
NULL_FACTORS = B.NULL_FACTORS  # 0.7373, 1.2913, 1.6180 (same wrong periods as 8 Dec)
# Literature transiting brown dwarfs (13-80 MJup), by TOI number, used as positive controls when they fall in the
# sample: Carmichael et al. 2020 (TOI-503, 569, 1406), Carmichael et al. 2021 (TOI-811), Carmichael et al. 2022
# (TOI-2119), Psaridi et al. 2022 (TOI-629, 1982, 2543), Grieves et al. 2021 (TOI-148). Archive planets with a
# mass of 13-80 MJup (pscomppars, matched by TIC and period) are added by rule.
LIT_BD = ("503.01", "569.01", "1406.01", "811.01", "2119.01", "629.01", "1982.01", "2543.01", "148.01")
C1_FRAC, C1_MIN_N = 2.0 / 3.0, 3
C2_MAX_FRAC = 0.02
N1_MAX_FRAC = 0.01
D1_MIN = 1
D2_MIN = 10
ABORT_AFTER_FIRST_CONE_FAILS = 20   # 0.1.1 transport guard: stop if the first 20 cone queries all fail

TOI_QUERY = ("select toi,tid,tfopwg_disp,ra,dec,st_tmag,pl_orbper,pl_orbpererr1,pl_tranmid,pl_tranmiderr1,"
             "pl_trandep,pl_trandurh,pl_rade,st_rad,st_logg,st_teff from toi where st_tmag<=%.1f and pl_orbper "
             "between %.1f and %.1f and pl_rade between %.1f and %.1f and tfopwg_disp in (%s)"
             % (TMAG_MAX, P_MIN, P_MAX, RADE_MIN, RADE_MAX, ",".join("'%s'" % d for d in DISPS)))
PS_QUERY = ("select pl_name,tic_id,pl_bmassj,pl_bmassjerr1,pl_orbper from pscomppars where tran_flag=1 and "
            "pl_bmassj is not null")
# 0.1.1: teff_gspphot removed (not a gaiadr4.gaia_source column). This exact column list was checked live against
# the ESA Gaia TAP service on 11 Dec 2026 at the position of KELT-1 (already period-matched, so outside the sample).
CONE_COLS = ("source_id", "ra", "dec", "phot_g_mean_mag", "grvs_mag", "rv_nb_transits", "ruwe", "radial_velocity",
             "radial_velocity_error")
CONE_Q = ("SELECT " + ",".join(CONE_COLS) + ",DISTANCE(POINT('ICRS',ra,dec),POINT('ICRS',{ra:.7f},{dec:.7f}))*3600.0"
          " AS dist FROM gaiadr4.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.7f},"
          "{dec:.7f},{r:.7f}))")


# ------------------------------------------------------------------ pure functions (tested)
def toi_key(x):
    v = F.fnum(x)
    return None if v is None else "%.2f" % v


def host_mass(logg, rstar):
    """Frozen rule of toi_dr4_orbits: 10^(logg - 4.438) R^2; None when missing or outside 0.1-5 Msun."""
    if logg is None or rstar is None:
        return None
    m = 10.0 ** (logg - 4.438) * rstar * rstar
    return m if 0.1 <= m <= 5.0 else None


def pick_gaia(rows, tmag):
    """Brightest source within the cone with |G - Tmag| < DMAG_MAX. Returns (row or None, neighbours list)."""
    ok = []
    for d in rows:
        g = F.fnum(d.get("phot_g_mean_mag"))
        if g is None or tmag is None:
            continue
        if abs(g - tmag) < DMAG_MAX:
            ok.append((g, d))
    if not ok:
        return None, rows
    ok.sort(key=lambda x: x[0])
    best = ok[0][1]
    others = [d for d in rows if d is not best]
    return best, others


def phase_err_orbits(times_gaia, p, p_err, t0_btjd, t0_err):
    """Largest TESS-ephemeris phase error (orbits) at the Gaia epochs; None if an error is missing."""
    if p_err is None or t0_err is None or not times_gaia:
        return None
    worst = 0.0
    for t in times_gaia:
        n = abs((t - R.GAIA_TIME_MINUS_BTJD - t0_btjd) / p)
        worst = max(worst, n * abs(p_err) / p + abs(t0_err) / p)
    return worst


def mass_lo2(fit, p, m_host):
    """Companion mass at K - 2 sigma (used by C2)."""
    k, ke = fit.get("K_kms"), fit.get("K_err_kms_scaled")
    if k is None or ke is None:
        return None
    return R.companion_mass_mjup(max(k - 2.0 * ke, 0.0), p, m_host)


def usable(r):
    f = r.get("fit") or {}
    return f.get("status") in ("verified", "not verified") and r.get("ephem_ok") is True


def grade(results):
    g = {}
    ctrl = [r for r in results if r.get("bd_control") and usable(r)]
    n_ok = sum(1 for r in ctrl if r["fit"]["status"] == "verified")
    g["C1"] = {"controls": [r["toi"] for r in ctrl], "verified": n_ok, "n": len(ctrl),
               "verdict": "not gradable" if len(ctrl) < C1_MIN_N else
               ("PASS" if n_ok >= C1_FRAC * len(ctrl) - 1e-9 else "FAIL")}
    pl = [r for r in results if r.get("planet_control") and usable(r)]
    bad = [r["toi"] for r in pl if r["fit"]["status"] == "verified" and (r.get("m2_lo2_mjup") or 0.0) >= BD_MIN]
    frac = len(bad) / len(pl) if pl else None
    g["C2"] = {"n": len(pl), "falsely_substellar": bad, "fraction": frac,
               "verdict": "not gradable" if not pl else ("PASS" if frac <= C2_MAX_FRAC else "FAIL")}
    nf = sum(len(r.get("null", [])) for r in results if usable(r))
    nv = sum(1 for r in results if usable(r) for s in r.get("null", []) if s == "verified")
    g["N1"] = {"null_fits": nf, "null_verified": nv, "fraction": (nv / nf) if nf else None,
               "verdict": "not gradable" if not nf else ("PASS" if nv <= N1_MAX_FRAC * nf else "FAIL")}
    opn = [r for r in results if r.get("tfopwg_disp") in OPEN and usable(r) and r["fit"]["status"] == "verified"]
    bd = [r["toi"] for r in opn if r["fit"].get("bd_robust") and r.get("host_mass_assumed") is False]
    bd_any = [r["toi"] for r in opn if BD_MIN <= (r["fit"].get("m2_mjup") or 0.0) < STAR_MIN]
    st = [r["toi"] for r in opn if (r["fit"].get("m2_mjup") or 0.0) >= STAR_MIN]
    g["D1"] = {"open_bd_robust": bd, "open_bd_any": bd_any, "verdict": "PASS" if len(bd) >= D1_MIN else "FAIL"}
    g["D2"] = {"open_stellar": st, "n": len(st), "verdict": "PASS" if len(st) >= D2_MIN else "FAIL"}
    return g


# ------------------------------------------------------------------ network
def tap_csv(url, params, log, what):
    txt, err = B.fetch_text(url + "?" + urllib.parse.urlencode(params))
    if txt is None:
        log.append("%s failed: %s" % (what, err))
        return None
    return list(csv.DictReader(io.StringIO(txt)))


def load_sample(log):
    rows = tap_csv(TOI_TAP, {"query": TOI_QUERY, "format": "csv"}, log, "TOI table")
    if rows is None:
        raise SystemExit("no TOI table")
    excl = set()
    txt, err = B.fetch_text(MATCHES_URL)
    if txt is None:
        log.append("period-match list failed: %s (no exclusion applied)" % err)
    else:
        for d in csv.DictReader(io.StringIO(txt)):
            k = toi_key(d.get("toi"))
            if k:
                excl.add(k)
    log.append("TOI rows %d, excluded as already period-matched %d" % (len(rows), len(excl)))
    return [d for d in rows if toi_key(d.get("toi")) not in excl], len(rows), len(excl)


def load_archive_masses(log):
    rows = tap_csv(TOI_TAP, {"query": PS_QUERY, "format": "csv"}, log, "pscomppars") or []
    out = {}
    for d in rows:
        tic = (d.get("tic_id") or "").replace("TIC", "").strip()
        if tic:
            out.setdefault(tic, []).append(d)
    return out


def cone(ra, dec, cache, log):
    key = os.path.join(cache, "cone_%.5f_%.5f.csv" % (ra, dec))
    if os.path.exists(key):
        with open(key, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    q = CONE_Q.format(ra=ra, dec=dec, r=CONE_ARCSEC / 3600.0)
    txt, err = B.fetch_text(GAIA_TAP + "?" + urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}))
    if txt is None or not txt.startswith("source_id"):
        log.append("cone %.5f %.5f failed: %s" % (ra, dec, err or (txt or "")[:300]))
        return None
    with open(key, "w", encoding="utf-8") as fh:
        fh.write(txt)
    time.sleep(0.3)
    return list(csv.DictReader(io.StringIO(txt)))


def archive_match(arch, tic, p):
    for d in arch.get(str(tic), []):
        pp = F.fnum(d.get("pl_orbper"))
        if pp and abs(pp - p) / p < 0.01:
            return d
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--limit", type=int, default=0, help="debug only: first N TOIs")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cache = os.path.join(a.out_dir, "epochs")
    ccache = os.path.join(a.out_dir, "cones")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(ccache, exist_ok=True)
    log = []
    sample, n_all, n_excl = load_sample(log)
    sample.sort(key=lambda d: F.fnum(d.get("toi")) or 0.0)
    if a.limit:
        sample = sample[:a.limit]
    print("sample %d of %d TOI rows (%d excluded as period-matched)" % (len(sample), n_all, n_excl), flush=True)
    arch = load_archive_masses(log)
    results = []
    t_start = time.time()
    n_cone_try, n_cone_ok = 0, 0
    for i, d in enumerate(sample):
        toi = toi_key(d.get("toi"))
        p, t0 = F.fnum(d.get("pl_orbper")), F.fnum(d.get("pl_tranmid"))
        ra, dec, tmag = F.fnum(d.get("ra")), F.fnum(d.get("dec")), F.fnum(d.get("st_tmag"))
        row = {"toi": toi, "tic": d.get("tid"), "tfopwg_disp": d.get("tfopwg_disp"), "tess_P": p,
               "tess_P_err": F.fnum(d.get("pl_orbpererr1")), "tess_T0_btjd": (t0 - 2457000.0) if t0 else None,
               "tess_T0_err": F.fnum(d.get("pl_tranmiderr1")), "tmag": tmag, "depth_ppm": F.fnum(d.get("pl_trandep")),
               "dur_h": F.fnum(d.get("pl_trandurh")), "rade": F.fnum(d.get("pl_rade")),
               "st_rad": F.fnum(d.get("st_rad")), "st_logg": F.fnum(d.get("st_logg")),
               "st_teff": F.fnum(d.get("st_teff")), "bd_control": toi in LIT_BD, "planet_control": False,
               "fit": {"status": "no data"}, "null": []}
        am = archive_match(arch, d.get("tid"), p) if p else None
        if am:
            mj = F.fnum(am.get("pl_bmassj"))
            row["archive"] = {"pl_name": am.get("pl_name"), "mass_mjup": mj}
            if mj is not None and BD_MIN <= mj < STAR_MIN:
                row["bd_control"] = True
            if mj is not None and mj < BD_MIN and row["tfopwg_disp"] in ("CP", "KP"):
                row["planet_control"] = True
        mh = host_mass(row["st_logg"], row["st_rad"])
        row["host_mass"], row["host_mass_assumed"] = (mh, False) if mh else (1.0, True)
        results.append(row)
        if None in (p, t0, ra, dec, tmag):
            row["why"] = "missing TOI ephemeris or position"
            continue
        cr = cone(ra, dec, ccache, log)
        n_cone_try += 1
        if cr is None:
            row["why"] = "cone failed"
            if n_cone_ok == 0 and n_cone_try >= ABORT_AFTER_FIRST_CONE_FAILS:
                print("ABORT: the first %d Gaia cone queries all failed; last log lines:" % n_cone_try, flush=True)
                for line in log[-5:]:
                    print("  " + line, flush=True)
                raise SystemExit(3)
            continue
        n_cone_ok += 1
        best, others = pick_gaia(cr, tmag)
        if best is None:
            row["why"] = "no Gaia match"
            continue
        row["source_id"] = best.get("source_id")
        row["gaia"] = {k: best.get(k) for k in ("phot_g_mean_mag", "grvs_mag", "rv_nb_transits", "ruwe",
                                                "radial_velocity", "radial_velocity_error", "dist")}
        row["neighbours_5as"] = [[o.get("source_id"), F.fnum(o.get("phot_g_mean_mag")), F.fnum(o.get("dist"))]
                                 for o in others]
        if (F.fnum(best.get("rv_nb_transits")) or 0) < RV_NB_MIN:
            row["why"] = "rv_nb_transits < %d" % RV_NB_MIN
            continue
        rows = B.epochs_for(row["source_id"], cache, log)
        if rows is None:
            row["why"] = "epoch fetch failed"
            continue
        pe = phase_err_orbits([r["t"] for r in rows], p, row["tess_P_err"], row["tess_T0_btjd"], row["tess_T0_err"])
        row["phase_err_orbits"] = pe
        row["ephem_ok"] = pe is not None and pe <= PHASE_ERR_MAX
        row["fit"] = B.assess(rows, p, row["tess_T0_btjd"], row["host_mass"])
        row["null"] = [B.assess(rows, fac * p, row["tess_T0_btjd"], row["host_mass"]).get("status")
                       for fac in NULL_FACTORS]
        if row["fit"].get("K_kms") is not None:
            row["m2_lo2_mjup"] = mass_lo2(row["fit"], p, row["host_mass"])
        if row["fit"].get("status") == "verified":
            row["binned"] = B.binned(rows, p, row["tess_T0_btjd"])
            row["epochs"] = [[round(R.phase(r["t"], p, row["tess_T0_btjd"]), 5), r["v"], r["e"]] for r in rows]
            print(toi, row["tfopwg_disp"], "verified K=%.2f m2=%.1f" % (row["fit"]["K_kms"], row["fit"]["m2_mjup"]),
                  "null=%s" % row["null"], flush=True)
        if (i + 1) % 25 == 0:
            print("done %d/%d in %.0f min (cones ok %d of %d)" % (i + 1, len(sample), (time.time() - t_start) / 60.0,
                                                                  n_cone_ok, n_cone_try), flush=True)
    grades = grade(results)
    counts = {}
    for r in results:
        k = r["fit"].get("status") if r.get("source_id") else (r.get("why") or "no data")
        counts[k] = counts.get(k, 0) + 1
    doc = {"version": VERSION, "decision_rule": "toi_bd_rvfit.py 0.1.0 assess()", "sample_query": TOI_QUERY,
           "n_toi_rows": n_all, "n_excluded_period_matched": n_excl, "n_sample": len(sample), "counts": counts,
           "criteria": {"PHASE_ERR_MAX": PHASE_ERR_MAX, "RV_NB_MIN": RV_NB_MIN, "CONE_ARCSEC": CONE_ARCSEC,
                        "DMAG_MAX": DMAG_MAX, "LIT_BD": LIT_BD, "C1_FRAC": C1_FRAC, "C2_MAX_FRAC": C2_MAX_FRAC,
                        "N1_MAX_FRAC": N1_MAX_FRAC, "D1_MIN": D1_MIN, "D2_MIN": D2_MIN},
           "grades": grades, "results": results, "log": log}
    with open(os.path.join(a.out_dir, "toi_blind_rvfit.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    cols = ["toi", "tic", "tfopwg_disp", "source_id", "tmag", "tess_P", "host_mass", "host_mass_assumed",
            "phase_err_orbits", "ephem_ok", "status", "n", "K_kms", "K_err_kms_scaled", "b_sig", "dchi2_scaled",
            "chi2_reduced", "m2_mjup", "m2_err_mjup", "m2_plus_2sigma_mjup", "m2_lo2_mjup", "class", "null",
            "bd_control", "planet_control", "archive_mass_mjup", "why"]
    with open(os.path.join(a.out_dir, "toi_blind_rvfit.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in results:
            f = r["fit"]
            w.writerow([r.get("toi"), r.get("tic"), r.get("tfopwg_disp"), r.get("source_id"), r.get("tmag"),
                        r.get("tess_P"), r.get("host_mass"), r.get("host_mass_assumed"), r.get("phase_err_orbits"),
                        r.get("ephem_ok"), f.get("status"), f.get("n"), f.get("K_kms"), f.get("K_err_kms_scaled"),
                        f.get("b_sig"), f.get("dchi2_scaled"), f.get("chi2_reduced"), f.get("m2_mjup"),
                        f.get("m2_err_mjup"), f.get("m2_plus_2sigma_mjup"), r.get("m2_lo2_mjup"), f.get("class"),
                        ";".join(r.get("null") or []), r.get("bd_control"), r.get("planet_control"),
                        (r.get("archive") or {}).get("mass_mjup"), r.get("why")])
    print(json.dumps({"counts": counts, "grades": grades}, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
