# dr4_eclipsing_bd.py - brown dwarfs that eclipse their stars, found and weighed by Gaia DR4 alone (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert. Standard library only.
"""Pre-registered search, frozen 2 Dec 2026 before any row of the tables below was seen by MV2 (the Gaia archives
were down or rate-limited when this was written). See findings/2026-12-02-dr4-eclipsing-bd-prereg.md.

Path B: gaiadr4.vari_eclipsing_binary (Gaia photometry) x gaiadr4.nss_two_body_orbit single-lined orbits
        (SB1, SB1ScanAngleK1, SB1ScanAngleK12, AstroSpectroSB1). Period match 0.1% at ratio 1, 2 or 1/2.
        The eclipse time must fall at the velocity conjunction (primary behind its companion).
Path A: gaiadr4.nss_two_body_orbit EclipsingSpectroSB1 solutions (Gaia's own joint light + velocity fit, with
        inclination).
Both:   companion mass from K, P, e, sin i and the host mass (FLAME from gaiadr4.ap_xp, else a dwarf colour
        relation). Brown-dwarf mass = 13-80 MJup. Each brown-dwarf candidate that passes the gates gets a second
        check: its Gaia DR4 epoch velocities (DataLink EPOCH_PARAMETERS_RVS_SINGLE) fitted with the photometric
        period and eclipse time held fixed (v = gamma + a sin 2pi phi + b cos 2pi phi; a = -K, b = 0 expected).

    python dr4_eclipsing_bd.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import random
import sys
import time
import urllib.parse
import urllib.request
import zipfile

VERSION = "0.1.1"   # 0.1.1 = Amendment 1 (path A eclipse-depth gates), before any job ran or anything was public

# ---------------------------------------------------------------- frozen constants
MATCH_TOL = 0.001                       # |P_eb / P_orb - ratio| / ratio
RATIOS = (1.0, 2.0, 0.5)                # P_eb / P_orb
PATH_B_TYPES = ("SB1", "SB1ScanAngleK1", "SB1ScanAngleK12", "AstroSpectroSB1")
K_SIG_MIN = 5.0                         # K / sigma_K
CONJ_TOL = 0.05                         # |eclipse - conjunction| in orbits
CONJ_ERR_MAX = 0.05                     # phase error above which the timing test is not gradable
R2_MAX_RSUN = 0.20                      # eclipsing body radius from depth
SEC_OVER_PRI_MAX = 0.10                 # secondary / primary eclipse depth (luminous-companion veto)
LUM_RATIO_MAX = 0.01                    # EclipsingSpectroSB1 g_luminosity_ratio veto
R1_MAX_RSUN = 2.0                       # evolved-host veto
BD_MIN_MJUP, STAR_MIN_MJUP = 13.0, 80.0
RV_MIN_N = 8                            # epoch-velocity check
RV_DCHI2_MIN = 25.0
RV_B_SIG_MAX = 3.0
RV_MAX_SOURCES = 400
N_SHUFFLE = 1000
SEED = 20261202
H1_MIN_PAIRS = 1500
H3_MIN_FRAC = 0.75
H4_MIN_BD = 3
H6_MIN_FRAC = 0.80

K_JUP = 28.4329                         # m/s, 1 MJup, P = 1 yr, M = 1 Msun, sin i = 1
MSUN_MJUP = 1047.57
GAIA_T_REF_EPOCH = 2739.375             # J2017.5 (gaia_source.ref_epoch in DR4) in Gaia time, BJD(TCB) - 2455197.5
TIME_NOTE = ("vari_eclipsing_binary.reference_time and epoch obs_time_rv are BJD(TCB) - 2455197.5; "
             "nss t_periastron and eclipse_time_primary are days from J2017.5 (DR4 ref_epoch)")

# Approximate main-sequence relation (BP-RP, mass Msun, radius Rsun), after Pecaut & Mamajek (2013, table v2022);
# used only when FLAME has no mass. Rough: ignores reddening and metallicity.
DWARF_TABLE = ((-0.05, 2.50, 2.00), (0.10, 2.00, 1.70), (0.25, 1.75, 1.60), (0.38, 1.60, 1.60), (0.59, 1.33, 1.40),
               (0.75, 1.10, 1.10), (0.82, 1.00, 1.00), (0.94, 0.93, 0.92), (1.00, 0.88, 0.86), (1.13, 0.80, 0.78),
               (1.43, 0.70, 0.68), (1.75, 0.63, 0.62), (1.84, 0.57, 0.57), (2.03, 0.50, 0.49), (2.18, 0.44, 0.44),
               (2.43, 0.37, 0.37), (2.85, 0.23, 0.25), (3.25, 0.16, 0.19), (3.80, 0.10, 0.13))

PREDICTIONS = {
    "H1": "Path B finds at least 1,500 Gaia DR4 eclipsing binaries whose single-lined orbit period matches the eclipse period (ratio 1, 2 or 1/2 within 0.1%)",
    "H2": "Shuffling eclipse periods among the joined pairs (1,000 times) gives on average fewer than 1% as many matches as observed",
    "H3": "Of ratio-1 path-B matches with K/sigma_K >= 5, an eclipse in the model and a gradable timing test, at least 75% have the primary eclipse within 0.05 orbits of the velocity conjunction",
    "H4": "At least 3 brown-dwarf-mass companions (13-80 MJup) pass every gate of their path and the fixed-ephemeris epoch-velocity check",
    "H5": "At least one H4 candidate has no published companion mass (graded by hand after the job: SIMBAD, ExoFOP, NASA Exoplanet Archive, arXiv/ADS)",
    "H6": "Of period-matched systems that are hosts in the NASA Exoplanet Archive (pscomppars, within 3 arcsec, period within 1%), at least 80% have a Gaia mass within 3 sigma of the published mass (needs >= 3 controls)",
}

ARI_TAP = "https://gaia.ari.uni-heidelberg.de/tap"
ESA_TAP = "https://gea.esac.esa.int/tap-server/tap"
DATALINK = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PARAMETERS_RVS_SINGLE&ID={sid}"
            "&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD")
ARCHIVE_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
KNOWN_QUERY = ("select pl_name,hostname,ra,dec,pl_orbper,pl_bmassj,pl_bmassjerr1,pl_bmassjerr2 from pscomppars "
               "where pl_bmassj is not null")
UA = {"User-Agent": "gaia-orbit-transits/0.1 (research script; Apache-2.0)"}

O_COLS = ("o.source_id, o.solution_type, o.period, o.period_error, o.t_periastron, o.t_periastron_error, "
          "o.eccentricity, o.arg_periastron, o.semi_amplitude_primary, o.semi_amplitude_primary_error, "
          "o.significance, o.inclination, o.g_luminosity_ratio, o.eclipse_time_primary")
V_COLS = ("v.frequency, v.frequency_error, v.reference_time, v.model_type, v.global_ranking, "
          "v.derived_primary_ecl_phase, v.derived_primary_ecl_phase_error, v.derived_primary_ecl_depth, "
          "v.derived_primary_ecl_duration, v.derived_secondary_ecl_phase, v.derived_secondary_ecl_depth, "
          "v.frequency_rv_consistency_flag")
G_COLS = "g.ra, g.dec, g.parallax, g.parallax_error, g.phot_g_mean_mag, g.bp_rp"
A_COLS = "a.mass_flame, a.radius_flame, a.teff_gspphot"


def query_b(with_ap=True):
    cols = ", ".join([O_COLS, V_COLS, G_COLS] + ([A_COLS] if with_ap else []))
    return ("SELECT " + cols + " FROM gaiadr4.nss_two_body_orbit AS o "
            "JOIN gaiadr4.vari_eclipsing_binary AS v ON v.source_id = o.source_id "
            "JOIN gaiadr4.gaia_source AS g ON g.source_id = o.source_id "
            + ("LEFT OUTER JOIN gaiadr4.ap_xp AS a ON a.source_id = o.source_id " if with_ap else "")
            + "WHERE o.semi_amplitude_primary IS NOT NULL")


def query_a(with_ap=True):
    # Amendment 1 (see the pre-registration): path A also reads the vari_eclipsing_binary row, if any.
    cols = ", ".join([O_COLS, V_COLS, G_COLS] + ([A_COLS] if with_ap else []))
    return ("SELECT " + cols + " FROM gaiadr4.nss_two_body_orbit AS o "
            "JOIN gaiadr4.gaia_source AS g ON g.source_id = o.source_id "
            "LEFT OUTER JOIN gaiadr4.vari_eclipsing_binary AS v ON v.source_id = o.source_id "
            + ("LEFT OUTER JOIN gaiadr4.ap_xp AS a ON a.source_id = o.source_id " if with_ap else "")
            + "WHERE o.solution_type LIKE 'EclipsingSpectroSB1%' AND o.semi_amplitude_primary IS NOT NULL")


# ---------------------------------------------------------------- pure functions (tested)
def fnum(x):
    if x is None:
        return None
    try:
        v = float(str(x).strip())
    except ValueError:
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def match_ratio(p_eb, p_orb, tol=MATCH_TOL):
    if not p_eb or not p_orb:
        return None
    r = p_eb / p_orb
    for want in RATIOS:
        if abs(r - want) / want < tol:
            return want
    return None


def interp_dwarf(bp_rp):
    """(mass, radius) of a dwarf of this colour from DWARF_TABLE, clamped at the ends."""
    t = DWARF_TABLE
    if bp_rp is None:
        return None, None
    if bp_rp <= t[0][0]:
        return t[0][1], t[0][2]
    if bp_rp >= t[-1][0]:
        return t[-1][1], t[-1][2]
    for (c0, m0, r0), (c1, m1, r1) in zip(t, t[1:]):
        if c0 <= bp_rp <= c1:
            f = (bp_rp - c0) / (c1 - c0)
            return m0 + f * (m1 - m0), r0 + f * (r1 - r0)
    return None, None


def host_params(row):
    """Host mass, radius and where they came from; 'giant' flag when no FLAME and M_G says giant."""
    m, r = fnum(row.get("mass_flame")), fnum(row.get("radius_flame"))
    if m and m > 0 and r and r > 0:
        return m, r, "FLAME", False
    bp_rp = fnum(row.get("bp_rp"))
    m, r = interp_dwarf(bp_rp)
    giant = False
    plx, g = fnum(row.get("parallax")), fnum(row.get("phot_g_mean_mag"))
    if plx and plx > 0 and g is not None and bp_rp is not None:
        mg = g + 5.0 * math.log10(plx / 100.0)
        giant = mg < 2.0 and bp_rp > 0.7
    return m, r, "dwarf colour relation", giant


def companion_mass_mjup(K_kms, P_days, m_host, e=0.0, sini=1.0):
    if None in (K_kms, P_days, m_host) or K_kms <= 0 or P_days <= 0 or m_host <= 0 or not sini or sini <= 0:
        return None
    e = e or 0.0
    base = (K_kms * 1000.0 / K_JUP) * (P_days / 365.25) ** (1.0 / 3.0) * math.sqrt(max(1.0 - e * e, 0.0)) / sini
    m2 = 0.0
    for _ in range(500):
        m2_new = base * (m_host + m2 / MSUN_MJUP) ** (2.0 / 3.0)
        if abs(m2_new - m2) < 1e-9:
            return m2_new
        m2 = m2_new
    return m2


def classify(m2):
    if m2 is None:
        return "unknown"
    if m2 < BD_MIN_MJUP:
        return "planet-mass"
    if m2 < STAR_MIN_MJUP:
        return "brown-dwarf"
    return "star"


def phase_behind(e, omega_deg):
    """Fraction of an orbit after periastron at which the primary is behind its companion (true anomaly 90 - w)."""
    e = e or 0.0
    nu = math.radians(90.0 - (omega_deg or 0.0))
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    M = E - e * math.sin(E)
    return (M / (2.0 * math.pi)) % 1.0


def wrap(x):
    return (x + 0.5) % 1.0 - 0.5


def conj_time_gaia(row):
    """Gaia time (BJD-2455197.5) of a velocity conjunction with the primary behind, from the nss orbit."""
    P, tp = fnum(row.get("period")), fnum(row.get("t_periastron"))
    if P is None or tp is None:
        return None
    return GAIA_T_REF_EPOCH + tp + phase_behind(fnum(row.get("eccentricity")), fnum(row.get("arg_periastron"))) * P


def eclipse_time_gaia(row):
    f, t0, ph = fnum(row.get("frequency")), fnum(row.get("reference_time")), fnum(row.get("derived_primary_ecl_phase"))
    if not f or t0 is None or ph is None:
        return None
    return t0 + ph / f


def conj_offset(row, ratio):
    """(eclipse - conjunction) in orbits, and its rough error; for ratio 1/2 both conjunctions count."""
    tc, te, P = conj_time_gaia(row), eclipse_time_gaia(row), fnum(row.get("period"))
    if None in (tc, te, P):
        return None, None
    unit = P / 2.0 if ratio == 0.5 else P
    n = abs(te - tc) / unit
    x = wrap((te - tc) / unit) * (unit / P)
    f = fnum(row.get("frequency"))
    err_t = math.sqrt((n * (fnum(row.get("period_error")) or 0.0)) ** 2 + (fnum(row.get("t_periastron_error")) or 0.0) ** 2
                      + ((fnum(row.get("derived_primary_ecl_phase_error")) or 0.0) / f) ** 2)
    return x, err_t / P


def depth_frac(depth_mag):
    if depth_mag is None or depth_mag <= 0:
        return None
    return 1.0 - 10.0 ** (-0.4 * depth_mag)


def r2_from_depth(depth_mag, r1):
    fr = depth_frac(depth_mag)
    if fr is None or not r1:
        return None
    return r1 * math.sqrt(fr)


def ksig(row):
    k, ke = fnum(row.get("semi_amplitude_primary")), fnum(row.get("semi_amplitude_primary_error"))
    if k is None or not ke or ke <= 0:
        return None
    return k / ke


def has_eclipse(row):
    mt = (row.get("model_type") or "").strip().upper()
    return mt != "" and mt != "ELLIPSOIDAL" and (fnum(row.get("derived_primary_ecl_depth")) or 0) > 0


def evaluate_b(row):
    """All path-B quantities and gates for one joined row; None if the periods do not match."""
    f, P = fnum(row.get("frequency")), fnum(row.get("period"))
    if not f or not P:
        return None
    ratio = match_ratio(1.0 / f, P)
    if ratio is None:
        return None
    m1, r1, host_src, giant = host_params(row)
    e = fnum(row.get("eccentricity")) or 0.0
    K = fnum(row.get("semi_amplitude_primary"))
    m2 = companion_mass_mjup(K, P, m1, e)
    ke = fnum(row.get("semi_amplitude_primary_error"))
    m2_err = (companion_mass_mjup(K + ke, P, m1, e) - m2) if (m2 is not None and ke) else None
    dx, dx_err = conj_offset(row, ratio)
    pd, sd = fnum(row.get("derived_primary_ecl_depth")), fnum(row.get("derived_secondary_ecl_depth"))
    r2 = r2_from_depth(pd, r1)
    ks = ksig(row)
    gates = {
        "B1_ratio_1_or_2": ratio in (1.0, 2.0),
        "B2_k_significant": ks is not None and ks >= K_SIG_MIN,
        "B3_eclipse_in_model": has_eclipse(row),
        "B4_eclipse_at_conjunction": (dx is not None and dx_err is not None and dx_err <= CONJ_ERR_MAX
                                      and abs(dx) <= CONJ_TOL),
        "B5_small_eclipser": r2 is not None and r2 <= R2_MAX_RSUN,
        "B6_no_bright_secondary": (ratio != 1.0) or (not sd) or (pd and sd / pd <= SEC_OVER_PRI_MAX),
        "B7_dwarf_host": (r1 is not None and r1 <= R1_MAX_RSUN and not giant),
    }
    return {"path": "B", "source_id": row.get("source_id"), "solution_type": row.get("solution_type"),
            "ratio": ratio, "P_orb": P, "P_eb": 1.0 / f, "K": K, "K_err": ke, "K_sig": ks, "e": e,
            "host_mass": m1, "host_radius": r1, "host_from": host_src, "giant_flag": giant,
            "m2_mjup": m2, "m2_err_mjup": m2_err, "class": classify(m2),
            "conj_offset_orbits": dx, "conj_offset_err": dx_err, "primary_depth_mag": pd, "secondary_depth_mag": sd,
            "r2_rsun": r2, "model_type": row.get("model_type"), "ra": fnum(row.get("ra")), "dec": fnum(row.get("dec")),
            "g_mag": fnum(row.get("phot_g_mean_mag")), "bp_rp": fnum(row.get("bp_rp")),
            "t_ecl_gaia": eclipse_time_gaia(row), "P_fix": (1.0 / f) / ratio, "gates": gates,
            "passes_gates": all(gates.values())}


def evaluate_a(row):
    P = fnum(row.get("period"))
    if not P:
        return None
    m1, r1, host_src, giant = host_params(row)
    inc = fnum(row.get("inclination"))
    sini = math.sin(math.radians(inc)) if inc is not None else 1.0
    e = fnum(row.get("eccentricity")) or 0.0
    K, ke = fnum(row.get("semi_amplitude_primary")), fnum(row.get("semi_amplitude_primary_error"))
    m2 = companion_mass_mjup(K, P, m1, e, sini)
    m2_err = (companion_mass_mjup(K + ke, P, m1, e, sini) - m2) if (m2 is not None and ke) else None
    lr = fnum(row.get("g_luminosity_ratio"))
    ks = ksig(row)
    te = fnum(row.get("eclipse_time_primary"))
    # Amendment 1: Gaia's g_luminosity_ratio missed luminous companions in an exploratory look, so path A must also
    # pass the path-B radius and secondary-eclipse gates on the vari_eclipsing_binary row (no row -> fails).
    pd, sd = fnum(row.get("derived_primary_ecl_depth")), fnum(row.get("derived_secondary_ecl_depth"))
    r2 = r2_from_depth(pd, r1)
    gates = {"A1_k_significant": ks is not None and ks >= K_SIG_MIN,
             "A2_faint_companion": lr is None or lr <= LUM_RATIO_MAX,
             "A3_dwarf_host": (r1 is not None and r1 <= R1_MAX_RSUN and not giant),
             "A4_small_eclipser": r2 is not None and r2 <= R2_MAX_RSUN,
             "A5_no_bright_secondary": bool(pd) and (not sd or sd / pd <= SEC_OVER_PRI_MAX)}
    return {"path": "A", "source_id": row.get("source_id"), "solution_type": row.get("solution_type"),
            "ratio": 1.0, "P_orb": P, "K": K, "K_err": ke, "K_sig": ks, "e": e, "inclination": inc,
            "g_luminosity_ratio": lr, "primary_depth_mag": pd, "secondary_depth_mag": sd, "r2_rsun": r2,
            "host_mass": m1, "host_radius": r1, "host_from": host_src, "giant_flag": giant,
            "m2_mjup": m2, "m2_err_mjup": m2_err, "class": classify(m2), "ra": fnum(row.get("ra")),
            "dec": fnum(row.get("dec")), "g_mag": fnum(row.get("phot_g_mean_mag")), "bp_rp": fnum(row.get("bp_rp")),
            "t_ecl_gaia": (GAIA_T_REF_EPOCH + te) if te is not None else None, "P_fix": P, "gates": gates,
            "passes_gates": all(gates.values())}


def shuffle_null(p_eb, p_orb, n=N_SHUFFLE, seed=SEED):
    rng = random.Random(seed)
    a = list(p_eb)
    tot = 0
    for _ in range(n):
        rng.shuffle(a)
        tot += sum(1 for x, y in zip(a, p_orb) if match_ratio(x, y) is not None)
    return tot / float(n) if n else 0.0


# ---------- fixed-ephemeris epoch-velocity fit (same model as toi2836_rvfit.py)
def _solve3(m, y):
    a = [list(m[i]) + [y[i]] for i in range(3)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(a[r][c]))
        a[c], a[piv] = a[piv], a[c]
        if a[c][c] == 0:
            raise ZeroDivisionError("singular")
        for r in range(3):
            if r != c:
                f = a[r][c] / a[c][c]
                for k in range(c, 4):
                    a[r][k] -= f * a[c][k]
    return [a[i][3] / a[i][i] for i in range(3)]


def rv_fit(epochs, P, t0):
    """epochs: list of (t_gaia, v, err). Returns K (=-a), b, errors, chi2s; None if singular or too few."""
    if len(epochs) < 4:
        return None
    n = [[0.0] * 3 for _ in range(3)]
    y = [0.0] * 3
    svv = sw = swv = 0.0
    for t, v, e in epochs:
        ph = (t - t0) / P
        th = 2.0 * math.pi * (ph - math.floor(ph))
        f = (1.0, math.sin(th), math.cos(th))
        w = 1.0 / (e * e)
        for i in range(3):
            y[i] += w * f[i] * v
            for j in range(3):
                n[i][j] += w * f[i] * f[j]
        svv += w * v * v
        sw += w
        swv += w * v
    try:
        g, a, b = _solve3(n, y)
        cov = [_solve3(n, [1.0 if i == j else 0.0 for i in range(3)]) for j in range(3)]
    except ZeroDivisionError:
        return None
    chi2 = svv - (g * y[0] + a * y[1] + b * y[2])
    chi2c = svv - swv * swv / sw
    sa, sb = math.sqrt(abs(cov[1][1])), math.sqrt(abs(cov[2][2]))
    return {"n": len(epochs), "gamma": g, "K": -a, "K_err": sa, "b": b, "b_err": sb,
            "b_over_err": b / sb if sb > 0 else None, "chi2": chi2, "dof": len(epochs) - 3,
            "chi2_const": chi2c, "delta_chi2": chi2c - chi2}


def rv_check(fit):
    if fit is None:
        return {"pass": False, "why": "no fit"}
    ok = (fit["n"] >= RV_MIN_N and fit["delta_chi2"] >= RV_DCHI2_MIN and fit["b_over_err"] is not None
          and abs(fit["b_over_err"]) <= RV_B_SIG_MAX and fit["K"] > 0)
    return {"pass": bool(ok), "why": "" if ok else "n=%d dchi2=%.1f b/err=%s K=%.2f" % (
        fit["n"], fit["delta_chi2"], "%.2f" % fit["b_over_err"] if fit["b_over_err"] is not None else "nan", fit["K"])}


def parse_epoch_csv(text):
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    out = []
    for d in csv.DictReader(io.StringIO("\n".join(lines))):
        t, v, e = fnum(d.get("obs_time_rv")), fnum(d.get("radial_velocity")), fnum(d.get("radial_velocity_error"))
        flag = (d.get("rv_validity_flag") or "true").strip().lower()
        if None in (t, v, e) or e <= 0 or flag in ("false", "0", "f"):
            continue
        out.append((t, v, e))
    return out


def angsep_arcsec(ra1, de1, ra2, de2):
    r1, d1, r2, d2 = map(math.radians, (ra1, de1, ra2, de2))
    c = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c)))) * 3600.0


def grade(pairs_b, null_mean, candidates_final, controls):
    out = {}
    nb = len(pairs_b)
    out["H1"] = {"n_matched": nb, "verdict": "PASS" if nb >= H1_MIN_PAIRS else "FAIL"}
    out["H2"] = {"observed": nb, "null_mean": null_mean,
                 "verdict": "not gradable" if nb == 0 else ("PASS" if null_mean < 0.01 * nb else "FAIL")}
    pool = [p for p in pairs_b if p["ratio"] == 1.0 and p["gates"]["B2_k_significant"] and p["gates"]["B3_eclipse_in_model"]
            and p["conj_offset_orbits"] is not None and p["conj_offset_err"] is not None
            and p["conj_offset_err"] <= CONJ_ERR_MAX]
    nok = sum(1 for p in pool if abs(p["conj_offset_orbits"]) <= CONJ_TOL)
    frac = nok / float(len(pool)) if pool else None
    out["H3"] = {"n": len(pool), "n_within": nok, "fraction": frac,
                 "verdict": "not gradable" if frac is None else ("PASS" if frac >= H3_MIN_FRAC else "FAIL")}
    out["H4"] = {"n_candidates": len(candidates_final), "source_ids": [c["source_id"] for c in candidates_final],
                 "verdict": "PASS" if len(candidates_final) >= H4_MIN_BD else "FAIL"}
    out["H5"] = {"verdict": "graded by hand after the job"}
    okc = [c for c in controls if c.get("within_3sigma") is not None]
    if len(okc) < 3:
        out["H6"] = {"n": len(okc), "verdict": "not gradable"}
    else:
        f = sum(1 for c in okc if c["within_3sigma"]) / float(len(okc))
        out["H6"] = {"n": len(okc), "fraction": f, "verdict": "PASS" if f >= H6_MIN_FRAC else "FAIL"}
    return out


# ---------------------------------------------------------------- network (not unit-tested)
def http(url, data=None, timeout=300):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def tap_async(base, adql, maxrec=3000000, wait_s=5400):
    raw, job_url = http(base + "/async", {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql,
                                          "PHASE": "RUN", "MAXREC": str(maxrec)}, timeout=120)
    if job_url.rstrip("/").endswith("/async"):
        txt = raw.decode("utf-8", "replace")
        i = txt.find("<uws:jobId>")
        if i < 0:
            raise RuntimeError("no job id from " + base)
        job_url = base + "/async/" + txt[i + 11:txt.find("</uws:jobId>")].strip()
    t_end = time.time() + wait_s
    while time.time() < t_end:
        ph = http(job_url + "/phase", timeout=60)[0].decode().strip().upper()
        if ph == "COMPLETED":
            return http(job_url + "/results/result", timeout=600)[0].decode("utf-8", "replace")
        if ph in ("ERROR", "ABORTED"):
            err = ""
            try:
                err = http(job_url + "/error", timeout=60)[0].decode("utf-8", "replace")[:2000]
            except Exception:  # noqa: BLE001
                pass
            raise RuntimeError("TAP job %s %s: %s" % (job_url, ph, err))
        time.sleep(15)
    raise RuntimeError("TAP job timed out: " + job_url)


def tap_sync(base, adql, maxrec=3000000):
    return http(base + "/sync", {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql,
                                 "MAXREC": str(maxrec)}, timeout=1800)[0].decode("utf-8", "replace")


def run_query(builder, log):
    """Try ARI then ESA, async then sync, with ap_xp then without; returns (rows, how)."""
    last = None
    for with_ap in (True, False):
        q = builder(with_ap)
        for base in (ARI_TAP, ESA_TAP):
            for mode, fn in (("async", tap_async), ("sync", tap_sync)):
                for attempt in range(2):
                    try:
                        txt = fn(base, q)
                        rows = list(csv.DictReader(io.StringIO(txt)))
                        if rows and "source_id" not in rows[0]:
                            raise RuntimeError("unexpected reply: " + txt[:300])
                        log.append("%s %s ap=%s ok rows=%d" % (base, mode, with_ap, len(rows)))
                        return rows, {"server": base, "mode": mode, "with_ap_xp": with_ap, "adql": q}
                    except Exception as exc:  # noqa: BLE001
                        last = exc
                        log.append("%s %s ap=%s attempt %d failed: %s" % (base, mode, with_ap, attempt, str(exc)[:300]))
                        time.sleep(20 * (attempt + 1))
    raise RuntimeError("all query routes failed: %s" % last)


def fetch_epochs(sid, log):
    for attempt in range(3):
        try:
            raw, _ = http(DATALINK.format(sid=sid), timeout=120)
            if raw[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(raw))
                names = [n for n in z.namelist() if n.lower().endswith((".csv", ".ecsv"))] or z.namelist()
                raw = z.read(names[0])
            return parse_epoch_csv(raw.decode("utf-8", "replace"))
        except Exception as exc:  # noqa: BLE001
            log.append("epochs %s attempt %d: %s" % (sid, attempt, str(exc)[:200]))
            time.sleep(10 * (attempt + 1))
    return None


def load_known(log):
    try:
        raw, _ = http(ARCHIVE_TAP + "?" + urllib.parse.urlencode({"query": KNOWN_QUERY, "format": "csv"}), timeout=300)
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))))
    except Exception as exc:  # noqa: BLE001
        log.append("known-planet fetch failed: %s" % exc)
        return []


def controls_for(matched, known):
    out = []
    for k in known:
        ra, de, pk, mk = fnum(k.get("ra")), fnum(k.get("dec")), fnum(k.get("pl_orbper")), fnum(k.get("pl_bmassj"))
        if None in (ra, de, pk, mk):
            continue
        for m in matched:
            if m["ra"] is None or m["m2_mjup"] is None or abs(m["dec"] - de) > 0.002:
                continue
            if angsep_arcsec(ra, de, m["ra"], m["dec"]) > 3.0 or abs(m["P_orb"] - pk) / pk > 0.01:
                continue
            lit = max(abs(fnum(k.get("pl_bmassjerr1")) or 0.0), abs(fnum(k.get("pl_bmassjerr2")) or 0.0))
            sig = math.hypot(m["m2_err_mjup"] or 0.0, lit)
            out.append({"pl_name": k.get("pl_name"), "source_id": m["source_id"], "path": m["path"],
                        "gaia_m2_mjup": m["m2_mjup"], "gaia_m2_err": m["m2_err_mjup"], "lit_m2_mjup": mk,
                        "lit_err": lit, "within_3sigma": (abs(m["m2_mjup"] - mk) <= 3 * sig) if sig > 0 else None})
    return out


def write_csv(path, rows):
    if not rows:
        open(path, "w").close()
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys and k != "gates":
                keys.append(k)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys + ["gates_failed"], extrasaction="ignore")
        w.writeheader()
        for r in rows:
            d = dict(r)
            d["gates_failed"] = ";".join(g for g, ok in r.get("gates", {}).items() if not ok)
            w.writerow(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--rv-sleep", type=float, default=1.0)
    a = ap.parse_args(argv)
    os.makedirs(os.path.join(a.out_dir, "raw"), exist_ok=True)
    log = []
    rows_b, how_b = run_query(query_b, log)
    write_csv(os.path.join(a.out_dir, "raw", "eb_x_orbit.csv"), rows_b)
    rows_a, how_a = run_query(query_a, log)
    write_csv(os.path.join(a.out_dir, "raw", "eclipsing_spectro_sb1.csv"), rows_a)

    type_counts = {}
    for r in rows_b:
        type_counts[r.get("solution_type")] = type_counts.get(r.get("solution_type"), 0) + 1
    seen, joined = set(), []
    for r in rows_b:
        if r.get("solution_type") in PATH_B_TYPES and r.get("source_id") not in seen:
            seen.add(r.get("source_id"))
            joined.append(r)
    pairs_b = [p for p in (evaluate_b(r) for r in joined) if p is not None]
    null_mean = shuffle_null([1.0 / fnum(r["frequency"]) for r in joined if fnum(r.get("frequency")) and fnum(r.get("period"))],
                             [fnum(r["period"]) for r in joined if fnum(r.get("frequency")) and fnum(r.get("period"))])
    seen_a, pairs_a = set(), []
    for r in rows_a:
        if r.get("source_id") in seen_a:
            continue
        seen_a.add(r.get("source_id"))
        p = evaluate_a(r)
        if p is not None:
            pairs_a.append(p)

    pre = [p for p in pairs_b + pairs_a if p["class"] == "brown-dwarf" and p["passes_gates"]]
    pre.sort(key=lambda p: -(p["K_sig"] or 0))
    rvfits, final = [], []
    for p in pre[:RV_MAX_SOURCES]:
        ep = fetch_epochs(p["source_id"], log)
        fit = rv_fit(ep, p["P_fix"], p["t_ecl_gaia"]) if (ep and p["t_ecl_gaia"] is not None) else None
        chk = rv_check(fit)
        rvfits.append({"source_id": p["source_id"], "path": p["path"], "n_epochs": len(ep) if ep else 0,
                       "fit": fit, "check": chk, "independent_ephemeris": p["path"] == "B"})
        p["rv_check_pass"] = chk["pass"]
        if chk["pass"]:
            final.append(p)
        time.sleep(a.rv_sleep)

    known = load_known(log)
    controls = controls_for(pairs_b + pairs_a, known)
    grades = grade(pairs_b, null_mean, final, controls)

    write_csv(os.path.join(a.out_dir, "dr4_ebd_pairs_b.csv"), pairs_b)
    write_csv(os.path.join(a.out_dir, "dr4_ebd_path_a.csv"), pairs_a)
    write_csv(os.path.join(a.out_dir, "dr4_ebd_candidates.csv"), final)
    write_csv(os.path.join(a.out_dir, "dr4_ebd_controls.csv"), controls)
    with open(os.path.join(a.out_dir, "dr4_ebd_rvfits.json"), "w", encoding="utf-8") as fh:
        json.dump(rvfits, fh, indent=1, default=str)

    def classes(ps):
        c = {}
        for p in ps:
            c[p["class"]] = c.get(p["class"], 0) + 1
        return c
    doc = {"version": VERSION, "time_conventions": TIME_NOTE, "query_b": how_b, "query_a": how_a,
           "n_rows_b": len(rows_b), "solution_types_b": type_counts, "n_joined_b": len(joined),
           "n_period_matched_b": len(pairs_b),
           "ratio_counts_b": {str(r): sum(1 for p in pairs_b if p["ratio"] == r) for r in RATIOS},
           "classes_b": classes(pairs_b), "n_path_a": len(pairs_a), "classes_a": classes(pairs_a),
           "null_mean_matches": null_mean, "n_bd_passing_gates": len(pre), "n_rv_checked": len(rvfits),
           "n_final": len(final), "predictions": PREDICTIONS, "grades": grades,
           "final_candidates": final, "bd_passing_gates_not_rv": [p for p in pre if not p.get("rv_check_pass")][:100],
           "controls": controls, "log": log[-200:]}
    with open(os.path.join(a.out_dir, "dr4_ebd_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    print(json.dumps({k: doc[k] for k in ("n_rows_b", "n_joined_b", "n_period_matched_b", "n_path_a",
                                          "null_mean_matches", "n_bd_passing_gates", "n_final")}, default=str))
    print(json.dumps(grades, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
