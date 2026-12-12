# transit_wide_rvfit.py - blind fixed-ephemeris search of Gaia DR4 epoch velocities for transiting brown dwarfs among
# the transit candidates the 10 Dec search did not cover: other periods, other radii, fainter TESS stars, Kepler KOIs
# and K2 candidates; with an injection test, the frozen vetting and Gaia DR3/DR4 orbit checks built in.
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Pre-registered search, frozen 12 Dec 2026 before any epoch velocity of the new sample was fetched:
findings/2026-12-12-transit-wide-rvfit-prereg.md.

toi_blind_rvfit.py 0.1.1 (graded 12 Dec 2026) searched 1,277 TESS candidates with Tmag <= 12, P = 0.5-30 d and
R = 6-30 Earth radii. Its rule never called a known planet a brown dwarf (0 of 404), and after the frozen vetting
(vet_d1.py 0.1.0) three open candidates remained. This job asks the same question of every transit candidate with
Gaia DR4 velocities that the first search left out:

  TOI   NASA Exoplanet Archive `toi`, TFOPWG PC/APC/CP/KP, Tmag <= 13.0, R >= 4 Earth radii, any period, MINUS the
        first search's box (Tmag <= 12 and P 0.5-30 d and R 6-30) and minus the TOIs already period-matched to a
        DR4 orbit (data/toi-dr4-orbits/toi_dr4_period_matches.csv).
  KOI   `cumulative`, CANDIDATE/CONFIRMED, Kepler mag <= 13.5, R >= 4 Earth radii.
  K2    `k2pandc` default rows, CANDIDATE/CONFIRMED, Kepler mag <= 13.5, R >= 4 Earth radii.
  A KOI or K2 row within 5 arcsec of a sample TOI (or a K2 row near a KOI) with a period within 1% is dropped.

Gaia DR4 star: brightest gaia_source within 5 arcsec with |G - catalogue mag| < 2 and rv_nb_transits >= 8 (cones
are fetched 20 at a time with one ADQL query of OR-ed CONTAINS circles; distances are computed here). Fit and
decision rule: toi_bd_rvfit.assess() UNCHANGED (>= 8 epochs, dchi2 >= 25, K >= 5 sigma, |b| < 3 sigma). Null fits at
the same three wrong periods. Every verified brown-dwarf-range row gets vet_d1.vet_row() UNCHANGED (V1-V5). New here:
  V6     no Gaia DR4 nss_two_body_orbit solution of the star at a period that is not within 2% of P, P/2 or 2P.
  DR3    any gaiadr3.nss_two_body_orbit solution within 1% of P is recorded (support, not a test).
  INJ    a circular 50 MJup companion at the transit ephemeris is added to each usable star's real velocities and
         the frozen rule is run again: a measured completeness for every star.

    python transit_wide_rvfit.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import time
import urllib.parse

import dr4_transit_rv as F           # frozen 0.1.0: fnum, angsep_arcsec, http
import toi2836_rvfit as R            # frozen 0.1.0: phase, companion_mass_mjup
import toi_bd_rvfit as B             # frozen 0.1.0: assess (decision rule), fetch_text, epochs_for, binned
import vet_d1 as V                   # frozen 0.1.0: select, vet_row

VERSION = "0.1.0"
ARCH_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
MATCHES_URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
               "data/toi-dr4-orbits/toi_dr4_period_matches.csv")
BTJD0 = 2457000.0
KEPLER_BJD0 = 2454833.0

# ------------------------------------------------------------------ frozen sample and criteria
TMAG_MAX = 13.0
KEPMAG_MAX = 13.5
RADE_MIN = 4.0
V2_BOX = {"tmag_max": 12.0, "p_min": 0.5, "p_max": 30.0, "r_min": 6.0, "r_max": 30.0}
TOI_DISPS = ("PC", "APC", "CP", "KP")
CAT_DISPS = ("CANDIDATE", "CONFIRMED")
OPEN = ("PC", "APC")                       # KOI/K2 CANDIDATE is mapped to PC, CONFIRMED to CP
CONE_ARCSEC = 5.0
DMAG_MAX = 2.0
RV_NB_MIN = 8
PHASE_ERR_MAX = 0.10
DEDUP_ARCSEC = 5.0
DEDUP_PFRAC = 0.01
BATCH = 20
NSS_BATCH = 100
BD_MIN, STAR_MIN = 13.0, 80.0
NULL_FACTORS = B.NULL_FACTORS              # 0.7373, 1.2913, 1.6180
INJ_MJUP = 50.0
V6_TOL = 0.02
DR3_TOL = 0.01
N1_MAX_FRAC = 0.01
C2_MAX_FRAC, C2_MIN_N = 0.02, 20
I1_TMAG_MAX, I1_P_MAX, I1_MIN_FRAC, I1_MIN_N = 12.0, 10.0, 0.5, 20
D1_MIN = 1
D2_MIN = 10
ABORT_AFTER_FIRST_BATCH_FAILS = 5

TOI_Q = ("select toi,tid,tfopwg_disp,ra,dec,st_tmag,pl_orbper,pl_orbpererr1,pl_tranmid,pl_tranmiderr1,pl_trandep,"
         "pl_trandurh,pl_rade,st_rad,st_logg,st_teff from toi where st_tmag<=%.1f and pl_rade>=%.1f and "
         "tfopwg_disp in (%s)" % (TMAG_MAX, RADE_MIN, ",".join("'%s'" % d for d in TOI_DISPS)))
KOI_Q = ("select kepoi_name,kepid,koi_disposition,ra,dec,koi_kepmag,koi_period,koi_period_err1,koi_time0bk,"
         "koi_time0bk_err1,koi_depth,koi_duration,koi_prad,koi_srad,koi_slogg,koi_steff,kepler_name from cumulative "
         "where koi_kepmag<=%.1f and koi_prad>=%.1f and koi_disposition in (%s)"
         % (KEPMAG_MAX, RADE_MIN, ",".join("'%s'" % d for d in CAT_DISPS)))
K2_Q = ("select pl_name,epic_hostname,disposition,ra,dec,sy_kepmag,pl_orbper,pl_orbpererr1,pl_tranmid,"
        "pl_tranmiderr1,pl_trandep,pl_trandur,pl_rade,st_rad,st_logg,st_teff from k2pandc where default_flag=1 and "
        "sy_kepmag<=%.1f and pl_rade>=%.1f and disposition in (%s)"
        % (KEPMAG_MAX, RADE_MIN, ",".join("'%s'" % d for d in CAT_DISPS)))
PS_Q = "select pl_name,ra,dec,pl_orbper,pl_bmassj from pscomppars where tran_flag=1 and pl_bmassj is not null"
CONE_COLS = ("source_id", "ra", "dec", "phot_g_mean_mag", "grvs_mag", "rv_nb_transits", "ruwe", "radial_velocity",
             "radial_velocity_error")
CIRCLE = "1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.7f},{dec:.7f},{r:.7f}))"
DR4_NSS_Q = ("SELECT source_id,solution_type,period,period_error,eccentricity,semi_amplitude_primary "
             "FROM gaiadr4.nss_two_body_orbit WHERE source_id IN ({ids})")
DR3_NSS_Q = ("SELECT source_id,nss_solution_type,period,period_error,eccentricity,eccentricity_error,"
             "semi_amplitude_primary FROM gaiadr3.nss_two_body_orbit WHERE source_id IN ({ids})")


# ------------------------------------------------------------------ pure functions (tested)
def host_mass(logg, rstar):
    """Frozen rule of toi_dr4_orbits: 10^(logg - 4.438) R^2; None when missing or outside 0.1-5 Msun."""
    if logg is None or rstar is None:
        return None
    m = 10.0 ** (logg - 4.438) * rstar * rstar
    return m if 0.1 <= m <= 5.0 else None


def in_v2_box(tmag, p, rade):
    b = V2_BOX
    return (tmag is not None and p is not None and rade is not None and tmag <= b["tmag_max"] and
            b["p_min"] <= p <= b["p_max"] and b["r_min"] <= rade <= b["r_max"])


def norm_toi(d):
    t0 = F.fnum(d.get("pl_tranmid"))
    return {"cat": "TOI", "id": "TOI-%s" % d.get("toi"), "toi": "%.2f" % F.fnum(d.get("toi")) if F.fnum(d.get("toi"))
            is not None else None, "tic": d.get("tid"), "tfopwg_disp": d.get("tfopwg_disp"),
            "cat_disp": d.get("tfopwg_disp"), "ra": F.fnum(d.get("ra")), "dec": F.fnum(d.get("dec")),
            "mag": F.fnum(d.get("st_tmag")), "tess_P": F.fnum(d.get("pl_orbper")),
            "tess_P_err": F.fnum(d.get("pl_orbpererr1")), "tess_T0_btjd": (t0 - BTJD0) if t0 is not None else None,
            "tess_T0_err": F.fnum(d.get("pl_tranmiderr1")), "depth_ppm": F.fnum(d.get("pl_trandep")),
            "dur_h": F.fnum(d.get("pl_trandurh")), "rade": F.fnum(d.get("pl_rade")),
            "st_rad": F.fnum(d.get("st_rad")), "st_logg": F.fnum(d.get("st_logg")),
            "st_teff": F.fnum(d.get("st_teff"))}


def _cat_disp(x):
    return "PC" if (x or "").strip().upper() == "CANDIDATE" else "CP"


def norm_koi(d):
    t0 = F.fnum(d.get("koi_time0bk"))
    return {"cat": "KOI", "id": d.get("kepoi_name"), "toi": d.get("kepoi_name"), "tic": "KIC %s" % d.get("kepid"),
            "tfopwg_disp": _cat_disp(d.get("koi_disposition")), "cat_disp": d.get("koi_disposition"),
            "name": d.get("kepler_name") or None, "ra": F.fnum(d.get("ra")), "dec": F.fnum(d.get("dec")),
            "mag": F.fnum(d.get("koi_kepmag")), "tess_P": F.fnum(d.get("koi_period")),
            "tess_P_err": F.fnum(d.get("koi_period_err1")),
            "tess_T0_btjd": (t0 + KEPLER_BJD0 - BTJD0) if t0 is not None else None,
            "tess_T0_err": F.fnum(d.get("koi_time0bk_err1")), "depth_ppm": F.fnum(d.get("koi_depth")),
            "dur_h": F.fnum(d.get("koi_duration")), "rade": F.fnum(d.get("koi_prad")),
            "st_rad": F.fnum(d.get("koi_srad")), "st_logg": F.fnum(d.get("koi_slogg")),
            "st_teff": F.fnum(d.get("koi_steff"))}


def norm_k2(d):
    t0 = F.fnum(d.get("pl_tranmid"))
    dep = F.fnum(d.get("pl_trandep"))                 # k2pandc gives the depth in percent
    return {"cat": "K2", "id": d.get("pl_name"), "toi": d.get("pl_name"), "tic": d.get("epic_hostname"),
            "tfopwg_disp": _cat_disp(d.get("disposition")), "cat_disp": d.get("disposition"),
            "ra": F.fnum(d.get("ra")), "dec": F.fnum(d.get("dec")), "mag": F.fnum(d.get("sy_kepmag")),
            "tess_P": F.fnum(d.get("pl_orbper")), "tess_P_err": F.fnum(d.get("pl_orbpererr1")),
            "tess_T0_btjd": (t0 - BTJD0) if t0 is not None else None,
            "tess_T0_err": F.fnum(d.get("pl_tranmiderr1")), "depth_ppm": (dep * 1.0e4) if dep is not None else None,
            "dur_h": F.fnum(d.get("pl_trandur")), "rade": F.fnum(d.get("pl_rade")),
            "st_rad": F.fnum(d.get("st_rad")), "st_logg": F.fnum(d.get("st_logg")),
            "st_teff": F.fnum(d.get("st_teff"))}


def same_object(a, b):
    if None in (a.get("ra"), a.get("dec"), b.get("ra"), b.get("dec"), a.get("tess_P"), b.get("tess_P")):
        return False
    if abs(a["dec"] - b["dec"]) * 3600.0 > DEDUP_ARCSEC:
        return False
    if F.angsep_arcsec(a["ra"], a["dec"], b["ra"], b["dec"]) > DEDUP_ARCSEC:
        return False
    return abs(a["tess_P"] - b["tess_P"]) / b["tess_P"] < DEDUP_PFRAC


def dedup(primary, secondary):
    """Rows of `secondary` that do not duplicate a row of `primary` (same star within 5 arcsec, period within 1%)."""
    idx = {}
    for a in primary:
        if a.get("dec") is not None:
            idx.setdefault(int(math.floor(a["dec"])), []).append(a)
    keep, dropped = [], []
    for b in secondary:
        hit = None
        if b.get("dec") is not None:
            k = int(math.floor(b["dec"]))
            for a in idx.get(k - 1, []) + idx.get(k, []) + idx.get(k + 1, []):
                if same_object(a, b):
                    hit = a
                    break
        if hit is None:
            keep.append(b)
        else:
            dropped.append([b.get("id"), hit.get("id")])
    return keep, dropped


def batch_query(targets):
    r = CONE_ARCSEC / 3600.0
    where = " OR ".join(CIRCLE.format(ra=t["ra"], dec=t["dec"], r=r) for t in targets)
    return "SELECT " + ",".join(CONE_COLS) + " FROM gaiadr4.gaia_source WHERE " + where


def assign(targets, gaia_rows):
    """For each target (in order) the Gaia rows within CONE_ARCSEC, each with a computed 'dist' (arcsec)."""
    out = []
    for t in targets:
        mine = []
        for g in gaia_rows:
            ra, dec = F.fnum(g.get("ra")), F.fnum(g.get("dec"))
            if ra is None or dec is None or abs(dec - t["dec"]) * 3600.0 > CONE_ARCSEC + 1.0:
                continue
            d = F.angsep_arcsec(t["ra"], t["dec"], ra, dec)
            if d <= CONE_ARCSEC:
                h = dict(g)
                h["dist"] = "%.4f" % d
                mine.append(h)
        out.append(mine)
    return out


def pick_gaia(rows, mag):
    """Brightest source within the cone with |G - mag| < DMAG_MAX. Returns (row or None, other rows)."""
    ok = []
    for d in rows:
        g = F.fnum(d.get("phot_g_mean_mag"))
        if g is None or mag is None:
            continue
        if abs(g - mag) < DMAG_MAX:
            ok.append((g, d))
    if not ok:
        return None, rows
    ok.sort(key=lambda x: x[0])
    best = ok[0][1]
    return best, [d for d in rows if d is not best]


def phase_err_orbits(times_gaia, p, p_err, t0_btjd, t0_err):
    """Largest ephemeris phase error (orbits) at the Gaia epochs; None if an error is missing."""
    if p_err is None or t0_err is None or not times_gaia or not p:
        return None
    worst = 0.0
    for t in times_gaia:
        n = abs((t - R.GAIA_TIME_MINUS_BTJD - t0_btjd) / p)
        worst = max(worst, n * abs(p_err) / p + abs(t0_err) / p)
    return worst


def k_for_mass(m2_mjup, p, m_host):
    """Primary semi-amplitude (km/s) of a circular, edge-on companion of m2_mjup (bisection on the frozen relation)."""
    lo, hi = 0.0, 1000.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if R.companion_mass_mjup(mid, p, m_host) < m2_mjup:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def inject(rows, k_kms, p, t0):
    """Real epochs plus a transiting circular companion: v - K sin(2 pi phi), phi = 0 at transit."""
    return [{"t": r["t"], "v": r["v"] - k_kms * math.sin(2.0 * math.pi * R.phase(r["t"], p, t0)), "e": r["e"],
             "bary_ns": 0.0} for r in rows]


def safe_assess(rows, p, t0, m_host):
    """The frozen B.assess(); a singular normal matrix (all epochs at one phase) is reported, not raised."""
    try:
        return B.assess(rows, p, t0, m_host)
    except (ArithmeticError, ValueError) as exc:
        return {"status": "singular", "n": len(rows), "error": str(exc)[:100]}


def mass_lo2(fit, p, m_host):
    k, ke = fit.get("K_kms"), fit.get("K_err_kms_scaled")
    if k is None or ke is None:
        return None
    return R.companion_mass_mjup(max(k - 2.0 * ke, 0.0), p, m_host)


def period_related(p_orb, p, tol):
    if p_orb is None or not p:
        return False
    return any(abs(p_orb - f * p) / (f * p) <= tol for f in (1.0, 0.5, 2.0))


def nss_flags(p, dr4_rows, dr3_rows):
    """V6 verdict from DR4 orbits (an orbit at an unrelated period fails) and DR3 support within 1% of P."""
    other = [[o.get("solution_type"), F.fnum(o.get("period"))] for o in dr4_rows
             if F.fnum(o.get("period")) is not None and not period_related(F.fnum(o.get("period")), p, V6_TOL)]
    same4 = [[o.get("solution_type"), F.fnum(o.get("period"))] for o in dr4_rows
             if period_related(F.fnum(o.get("period")), p, V6_TOL)]
    dr3 = [{"type": o.get("nss_solution_type"), "period": F.fnum(o.get("period")),
            "period_error": F.fnum(o.get("period_error")), "e": F.fnum(o.get("eccentricity")),
            "e_err": F.fnum(o.get("eccentricity_error")), "K": F.fnum(o.get("semi_amplitude_primary"))}
           for o in dr3_rows if F.fnum(o.get("period")) is not None and p and
           abs(F.fnum(o.get("period")) - p) / p <= DR3_TOL]
    return {"V6": "fail" if other else "pass", "dr4_other_period": other, "dr4_same_period": same4,
            "dr3_at_period": dr3}


def archive_match(index, row):
    """pscomppars row within 5 arcsec and period within 1% of the candidate, else None."""
    if row.get("dec") is None or row.get("ra") is None or not row.get("tess_P"):
        return None
    k = int(math.floor(row["dec"]))
    for d in index.get(k - 1, []) + index.get(k, []) + index.get(k + 1, []):
        ra, dec, pp = F.fnum(d.get("ra")), F.fnum(d.get("dec")), F.fnum(d.get("pl_orbper"))
        if None in (ra, dec, pp):
            continue
        if abs(dec - row["dec"]) * 3600.0 > 5.0 or F.angsep_arcsec(ra, dec, row["ra"], row["dec"]) > 5.0:
            continue
        if abs(pp - row["tess_P"]) / row["tess_P"] < 0.01:
            return d
    return None


def usable(r):
    f = r.get("fit") or {}
    return f.get("status") in ("verified", "not verified") and r.get("ephem_ok") is True


def grade(results):
    g = {}
    use = [r for r in results if usable(r)]
    nf = sum(len(r.get("null", [])) for r in use)
    nv = sum(1 for r in use for s in r.get("null", []) if s == "verified")
    g["N1"] = {"null_fits": nf, "null_verified": nv, "fraction": (nv / nf) if nf else None,
               "verdict": "not gradable" if not nf else ("PASS" if nv <= N1_MAX_FRAC * nf else "FAIL")}
    pl = [r for r in use if r.get("planet_control")]
    bad = [r["id"] for r in pl if r["fit"]["status"] == "verified" and (r.get("m2_lo2_mjup") or 0.0) >= BD_MIN]
    frac = len(bad) / len(pl) if pl else None
    g["C2"] = {"n": len(pl), "falsely_substellar": bad, "fraction": frac,
               "verdict": "not gradable" if len(pl) < C2_MIN_N else ("PASS" if frac <= C2_MAX_FRAC else "FAIL")}
    inj = [r for r in use if r["cat"] == "TOI" and (r.get("mag") or 99.0) <= I1_TMAG_MAX and
           (r.get("tess_P") or 1e9) <= I1_P_MAX and r.get("inj_verified") is not None]
    ni = sum(1 for r in inj if r["inj_verified"])
    g["I1"] = {"n": len(inj), "recovered": ni, "fraction": (ni / len(inj)) if inj else None,
               "verdict": "not gradable" if len(inj) < I1_MIN_N else
               ("PASS" if ni >= I1_MIN_FRAC * len(inj) - 1e-9 else "FAIL")}
    opn = [r for r in use if r.get("tfopwg_disp") in OPEN and r["fit"]["status"] == "verified"]
    d1 = [r["id"] for r in opn if r["fit"].get("bd_robust") and r.get("host_mass_assumed") is False and
          (r.get("vet") or {}).get("vetted") is True and (r.get("nss") or {}).get("V6") == "pass"]
    bd_any = [r["id"] for r in opn if BD_MIN <= (r["fit"].get("m2_mjup") or 0.0) < STAR_MIN]
    g["D1"] = {"open_bd_vetted": d1, "open_bd_any": bd_any, "verdict": "PASS" if len(d1) >= D1_MIN else "FAIL"}
    st = [r["id"] for r in opn if (r["fit"].get("m2_mjup") or 0.0) >= STAR_MIN and r.get("stellar_vetted_rv") is True]
    g["D2"] = {"open_stellar_vetted_rv": st, "n": len(st), "verdict": "PASS" if len(st) >= D2_MIN else "FAIL"}
    # exploratory, not graded
    g["E_injection_by_bin"] = injection_table(use)
    g["E_dr3_at_period_open"] = [r["id"] for r in use if r.get("tfopwg_disp") in OPEN and
                                 (r.get("nss") or {}).get("dr3_at_period")]
    g["E_known_bd"] = [[r["id"], (r.get("archive") or {}).get("mass_mjup"), r["fit"].get("status"),
                        r["fit"].get("m2_mjup")] for r in use if r.get("bd_control")]
    return g


def injection_table(use):
    bins = {}
    for r in use:
        if r.get("inj_verified") is None:
            continue
        m = r.get("mag") or 99.0
        mb = "mag<=11" if m <= 11 else ("11-12" if m <= 12 else "12-13.5")
        p = r.get("tess_P") or 0.0
        pb = "P<=3" if p <= 3 else ("3-10" if p <= 10 else ("10-30" if p <= 30 else "P>30"))
        k = "%s|%s|%s" % (r["cat"], mb, pb)
        n, s = bins.get(k, (0, 0))
        bins[k] = (n + 1, s + (1 if r["inj_verified"] else 0))
    return {k: {"n": n, "recovered": s} for k, (n, s) in sorted(bins.items())}


# ------------------------------------------------------------------ network
def tap_rows(url, params, log, what):
    txt, err = B.fetch_text(url + "?" + urllib.parse.urlencode(params))
    if txt is None:
        log.append("%s failed: %s" % (what, err))
        return None
    return list(csv.DictReader(io.StringIO(txt)))


def gaia_rows(q, log, what):
    txt, err = B.fetch_text(GAIA_TAP + "?" + urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}))
    if txt is None or not txt.startswith("source_id"):
        log.append("%s failed: %s" % (what, err or (txt or "")[:300]))
        return None
    time.sleep(0.3)
    return list(csv.DictReader(io.StringIO(txt)))


def load_sample(log):
    tois = tap_rows(ARCH_TAP, {"query": TOI_Q, "format": "csv"}, log, "TOI table")
    if tois is None:
        raise SystemExit("no TOI table")
    excl = set()
    txt, err = B.fetch_text(MATCHES_URL)
    if txt is None:
        log.append("period-match list failed: %s (no exclusion applied)" % err)
    else:
        for d in csv.DictReader(io.StringIO(txt)):
            v = F.fnum(d.get("toi"))
            if v is not None:
                excl.add("%.2f" % v)
    t_rows = [norm_toi(d) for d in tois]
    n_box = sum(1 for r in t_rows if in_v2_box(r["mag"], r["tess_P"], r["rade"]))
    t_keep = [r for r in t_rows if not in_v2_box(r["mag"], r["tess_P"], r["rade"]) and r["toi"] not in excl]
    kois = tap_rows(ARCH_TAP, {"query": KOI_Q, "format": "csv"}, log, "KOI table") or []
    k2 = tap_rows(ARCH_TAP, {"query": K2_Q, "format": "csv"}, log, "K2 table") or []
    k_keep, k_drop = dedup(t_keep, [norm_koi(d) for d in kois])
    k2_keep, k2_drop = dedup(t_keep + k_keep, [norm_k2(d) for d in k2])
    info = {"toi_rows": len(t_rows), "toi_in_v2_box": n_box, "toi_period_matched_excluded":
            sum(1 for r in t_rows if not in_v2_box(r["mag"], r["tess_P"], r["rade"]) and r["toi"] in excl),
            "toi_sample": len(t_keep), "koi_rows": len(kois), "koi_sample": len(k_keep), "koi_duplicates": k_drop,
            "k2_rows": len(k2), "k2_sample": len(k2_keep), "k2_duplicates": k2_drop}
    log.append("sample: %s" % json.dumps({k: v for k, v in info.items() if not isinstance(v, list)}))
    return t_keep + k_keep + k2_keep, info


def load_archive_index(log):
    rows = tap_rows(ARCH_TAP, {"query": PS_Q, "format": "csv"}, log, "pscomppars") or []
    idx = {}
    for d in rows:
        dec = F.fnum(d.get("dec"))
        if dec is not None:
            idx.setdefault(int(math.floor(dec)), []).append(d)
    return idx


def cone_path(ccache, t):
    return os.path.join(ccache, "cone_%.5f_%.5f.csv" % (t["ra"], t["dec"]))


def fetch_cones(targets, ccache, log):
    """Fill the per-target cone cache, BATCH targets per ADQL query. Returns (batches tried, batches ok)."""
    todo = [t for t in targets if not os.path.exists(cone_path(ccache, t))]
    tried = ok = 0
    for i in range(0, len(todo), BATCH):
        part = todo[i:i + BATCH]
        rows = gaia_rows(batch_query(part), log, "cone batch %d" % (i // BATCH))
        tried += 1
        if rows is None:
            if ok == 0 and tried >= ABORT_AFTER_FIRST_BATCH_FAILS:
                print("ABORT: the first %d Gaia cone batches all failed; last log lines:" % tried, flush=True)
                for line in log[-5:]:
                    print("  " + line, flush=True)
                raise SystemExit(3)
            continue
        ok += 1
        for t, mine in zip(part, assign(part, rows)):
            with open(cone_path(ccache, t), "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(CONE_COLS) + ["dist"], extrasaction="ignore")
                w.writeheader()
                for h in mine:
                    w.writerow(h)
        if tried % 10 == 0:
            print("cone batches %d done (%d ok) of %d" % (tried, ok, (len(todo) + BATCH - 1) // BATCH), flush=True)
    return tried, ok


def read_cone(ccache, t):
    p = cone_path(ccache, t)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fetch_nss(sids, ndir, log):
    """DR4 and DR3 two-body orbits for the given source ids, cached per batch. Returns ({sid: [dr4]}, {sid: [dr3]})."""
    d4, d3 = {}, {}
    sids = sorted(set(s for s in sids if s))
    for i in range(0, len(sids), NSS_BATCH):
        part = sids[i:i + NSS_BATCH]
        for tag, q, store in (("dr4", DR4_NSS_Q, d4), ("dr3", DR3_NSS_Q, d3)):
            p = os.path.join(ndir, "%s_%d_%s.csv" % (tag, i // NSS_BATCH, part[0]))
            if os.path.exists(p):
                with open(p, encoding="utf-8") as fh:
                    rows = list(csv.DictReader(fh))
            else:
                rows = gaia_rows(q.format(ids=",".join(part)), log, "%s nss batch %d" % (tag, i // NSS_BATCH))
                if rows is None:
                    for s in part:
                        store.setdefault(s, None)
                    continue
                with open(p, "w", encoding="utf-8", newline="") as fh:
                    if rows:
                        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                        w.writeheader()
                        w.writerows(rows)
                    else:
                        fh.write("source_id\n")
            for s in part:
                store.setdefault(s, [])
            for o in rows:
                s = (o.get("source_id") or "").strip()
                if s in store and store[s] is not None:
                    store[s].append(o)
    return d4, d3


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--limit", type=int, default=0, help="debug only: first N rows")
    a = ap.parse_args(argv)
    cache = os.path.join(a.out_dir, "epochs")
    ccache = os.path.join(a.out_dir, "cones")
    ndir = os.path.join(a.out_dir, "nss")
    for d in (a.out_dir, cache, ccache, ndir):
        os.makedirs(d, exist_ok=True)
    log = []
    sample, info = load_sample(log)
    sample = [r for r in sample if None not in (r.get("ra"), r.get("dec"))]
    sample.sort(key=lambda r: ({"TOI": 0, "KOI": 1, "K2": 2}[r["cat"]], r["ra"], r["dec"]))
    if a.limit:
        sample = sample[:a.limit]
    print("sample %d (TOI %d, KOI %d, K2 %d); TOI rows %d, in first-search box %d, period-matched excluded %d"
          % (len(sample), info["toi_sample"], info["koi_sample"], info["k2_sample"], info["toi_rows"],
             info["toi_in_v2_box"], info["toi_period_matched_excluded"]), flush=True)
    arch = load_archive_index(log)
    t_start = time.time()
    tried, ok = fetch_cones(sample, ccache, log)
    print("cones: %d batches tried, %d ok, %.0f min" % (tried, ok, (time.time() - t_start) / 60.0), flush=True)
    results = []
    for i, r in enumerate(sample):
        row = dict(r)
        row.update({"bd_control": False, "planet_control": False, "fit": {"status": "no data"}, "null": []})
        am = archive_match(arch, row)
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
        p, t0 = row["tess_P"], row["tess_T0_btjd"]
        if None in (p, t0, row["mag"]) or not p or p <= 0:
            row["why"] = "missing ephemeris or magnitude"
            continue
        cr = read_cone(ccache, row)
        if cr is None:
            row["why"] = "cone failed"
            continue
        best, others = pick_gaia(cr, row["mag"])
        if best is None:
            row["why"] = "no Gaia match"
            continue
        row["source_id"] = (best.get("source_id") or "").strip()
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
        pe = phase_err_orbits([x["t"] for x in rows], p, row["tess_P_err"], t0, row["tess_T0_err"])
        row["phase_err_orbits"] = pe
        row["ephem_ok"] = pe is not None and pe <= PHASE_ERR_MAX
        row["fit"] = safe_assess(rows, p, t0, row["host_mass"])
        if row["fit"].get("status") in ("verified", "not verified"):
            row["null"] = [safe_assess(rows, fac * p, t0, row["host_mass"]).get("status") for fac in NULL_FACTORS]
            k_inj = k_for_mass(INJ_MJUP, p, row["host_mass"])
            fi = safe_assess(inject(rows, k_inj, p, t0), p, t0, row["host_mass"])
            row["inj_K_kms"] = k_inj
            row["inj_verified"] = fi.get("status") == "verified"
            row["inj_K_sig"] = fi.get("K_sig")
        if row["fit"].get("K_kms") is not None:
            row["m2_lo2_mjup"] = mass_lo2(row["fit"], p, row["host_mass"])
        if row["fit"].get("status") == "verified":
            row["binned"] = B.binned(rows, p, t0)
            print(row["id"], row["tfopwg_disp"], "verified K=%.2f m2=%.1f" % (row["fit"]["K_kms"],
                                                                            row["fit"]["m2_mjup"]),
                  "null=%s" % row["null"], flush=True)
        if (i + 1) % 50 == 0:
            print("done %d/%d in %.0f min" % (i + 1, len(sample), (time.time() - t_start) / 60.0), flush=True)
    # orbit catalogues for every star with velocities
    sids = [r.get("source_id") for r in results if usable(r)]
    d4, d3 = fetch_nss(sids, ndir, log)
    for r in results:
        if not usable(r):
            continue
        a4, a3 = d4.get(r["source_id"]), d3.get(r["source_id"])
        if a4 is None or a3 is None:
            r["nss"] = {"V6": "not testable"}
        else:
            r["nss"] = nss_flags(r["tess_P"], a4, a3)
    # frozen vetting (vet_d1 0.1.0) of every verified brown-dwarf-range row; V1-V3 of verified stellar rows
    doc = {"results": results}
    for r in V.select(doc):
        r["vet"] = V.vet_row(r, cache, log)
    for r in results:
        f = r.get("fit") or {}
        if f.get("status") == "verified" and (f.get("m2_mjup") or 0.0) >= STAR_MIN and r.get("ephem_ok") is True:
            v = V.vet_row(r, cache, log)
            r["vet"] = v
            r["stellar_vetted_rv"] = bool(v.get("vetted_rv"))
    grades = grade(results)
    counts = {}
    for r in results:
        k = r["fit"].get("status") if r.get("source_id") else (r.get("why") or "no data")
        counts[k] = counts.get(k, 0) + 1
    crit = {"TMAG_MAX": TMAG_MAX, "KEPMAG_MAX": KEPMAG_MAX, "RADE_MIN": RADE_MIN, "V2_BOX": V2_BOX,
            "PHASE_ERR_MAX": PHASE_ERR_MAX, "RV_NB_MIN": RV_NB_MIN, "CONE_ARCSEC": CONE_ARCSEC, "DMAG_MAX": DMAG_MAX,
            "INJ_MJUP": INJ_MJUP, "V6_TOL": V6_TOL, "DR3_TOL": DR3_TOL, "N1_MAX_FRAC": N1_MAX_FRAC,
            "C2_MAX_FRAC": C2_MAX_FRAC, "C2_MIN_N": C2_MIN_N, "I1": [I1_TMAG_MAX, I1_P_MAX, I1_MIN_FRAC, I1_MIN_N],
            "D1_MIN": D1_MIN, "D2_MIN": D2_MIN}
    summary = {"version": VERSION, "decision_rule": "toi_bd_rvfit.py 0.1.0 assess()", "vetting": "vet_d1.py 0.1.0",
               "sample": info, "n_sample": len(sample), "counts": counts, "criteria": crit, "grades": grades}
    with open(os.path.join(a.out_dir, "transit_wide_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    keep = [r for r in results if (r.get("fit") or {}).get("status") == "verified"]
    with open(os.path.join(a.out_dir, "transit_wide_verified.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": VERSION, "rows": keep, "log": log}, fh, indent=1, default=str)
    cols = ["cat", "id", "tic", "cat_disp", "tfopwg_disp", "source_id", "mag", "tess_P", "rade", "host_mass",
            "host_mass_assumed", "phase_err_orbits", "ephem_ok", "status", "n", "K_kms", "K_err_kms_scaled", "b_sig",
            "dchi2_scaled", "chi2_reduced", "m2_mjup", "m2_err_mjup", "m2_plus_2sigma_mjup", "m2_lo2_mjup", "class",
            "null", "inj_K_kms", "inj_verified", "bd_control", "planet_control", "archive_mass_mjup", "V6",
            "dr3_at_period", "vetted_rv", "vetted", "why"]
    with open(os.path.join(a.out_dir, "transit_wide_rvfit.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in results:
            f = r["fit"]
            v = r.get("vet") or {}
            ns = r.get("nss") or {}
            w.writerow([r.get("cat"), r.get("id"), r.get("tic"), r.get("cat_disp"), r.get("tfopwg_disp"),
                        r.get("source_id"), r.get("mag"), r.get("tess_P"), r.get("rade"), r.get("host_mass"),
                        r.get("host_mass_assumed"), r.get("phase_err_orbits"), r.get("ephem_ok"), f.get("status"),
                        f.get("n"), f.get("K_kms"), f.get("K_err_kms_scaled"), f.get("b_sig"), f.get("dchi2_scaled"),
                        f.get("chi2_reduced"), f.get("m2_mjup"), f.get("m2_err_mjup"), f.get("m2_plus_2sigma_mjup"),
                        r.get("m2_lo2_mjup"), f.get("class"), ";".join(r.get("null") or []), r.get("inj_K_kms"),
                        r.get("inj_verified"), r.get("bd_control"), r.get("planet_control"),
                        (r.get("archive") or {}).get("mass_mjup"), ns.get("V6"),
                        ";".join("%s:%s" % (x.get("type"), x.get("period")) for x in ns.get("dr3_at_period") or []),
                        v.get("vetted_rv"), v.get("vetted"), r.get("why")])
    print(json.dumps({"counts": counts, "grades": {k: v for k, v in grades.items() if not k.startswith("E_")}},
                     default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
