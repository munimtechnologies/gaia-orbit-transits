# dr4_transit_rv.py - every Gaia DR4 transit candidate weighed by Gaia's own epoch velocities (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert. Standard library only.
"""Pre-registered search, frozen 2 Dec 2026 (~22 UTC) before any epoch velocity of these stars was seen by MV2,
except TOI-2836 (Gaia DR4 5595993948897473280). See findings/2026-12-02-dr4-transit-rv-prereg.md.

Gaia DR4 lists 1,007 planetary-transit candidates found in its own photometry (gaiadr4.vari_planetary_transit).
Gaia's pipeline fitted a spectroscopic orbit for only 81 of them. For every candidate this job fetches Gaia's
per-transit RVS velocities (bulk TAP table if available, else DataLink EPOCH_PARAMETERS_RVS_SINGLE) and fits

    v = gamma + a sin(2 pi phi) + b cos(2 pi phi),   phi = 0 at Gaia's own transit time, period = Gaia's transit period

with weighted least squares. If the transiting body pulls the star, a = -K < 0 and b = 0. Errors are scaled by
sqrt(max(1, chi2/dof)). The result is a mass (sin i = 1, it transits) or an upper limit for every candidate.

    python dr4_transit_rv.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request
import zipfile

VERSION = "0.1.0"

# ---------------------------------------------------------------- frozen constants
MATCH_TOL = 0.001                       # pipeline orbit period vs transit period
RATIOS = (1.0, 2.0, 0.5)                # P_transit / P_orbit
SB1_TYPES = ("SB1", "SB1ScanAngleK1", "SB1ScanAngleK12", "AstroSpectroSB1", "EclipsingSpectroSB1")
RV_MIN_N = 8                            # valid epochs needed
DCHI2_MIN = 25.0                        # (chi2_const - chi2_fit) / s^2, two extra parameters
B_SIG_MAX = 3.0                         # |b| / (sigma_b s)
CLIP_SIG = 5.0                          # one clipping pass: |resid| / (err s) > 5
CLIP_MAX_FRAC = 0.10                    # ... only if at most 10% of epochs would go
K_UP_SIG = 2.0                          # upper limit K_up = max(K, 0) + 2 sigma_K s
NULL_FACTORS = (0.7373, 1.2913, 1.6180)  # wrong periods for the null test, same t0
BD_MIN_MJUP, STAR_MIN_MJUP = 13.0, 80.0
K_SIG_PIPE = 5.0                        # T2 pool: pipeline K / sigma_K
T1_MIN = 850
T2_MIN_FRAC, T2_MIN_N = 0.90, 5
T3_MIN = 20
T4_MAX_RATIO = 0.20
T5_MIN_FRAC, T5_MIN_N = 0.90, 10
T6_MIN = 1

K_JUP = 28.4329                         # m/s, 1 MJup, P = 1 yr, M = 1 Msun, sin i = 1
MSUN_MJUP = 1047.57
TIME_NOTE = ("vari_planetary_transit.transit_reference_time and epoch obs_time_rv are both Gaia time, BJD(TCB) - "
             "2455197.5; obs_time_bary_corr_ns (<= ~0.002 d) is not added")

# Approximate main-sequence relation (BP-RP, mass Msun, radius Rsun), after Pecaut & Mamajek (2013, table v2022);
# same table as dr4_eclipsing_bd.py. Rough: ignores reddening and metallicity.
DWARF_TABLE = ((-0.05, 2.50, 2.00), (0.10, 2.00, 1.70), (0.25, 1.75, 1.60), (0.38, 1.60, 1.60), (0.59, 1.33, 1.40),
               (0.75, 1.10, 1.10), (0.82, 1.00, 1.00), (0.94, 0.93, 0.92), (1.00, 0.88, 0.86), (1.13, 0.80, 0.78),
               (1.43, 0.70, 0.68), (1.75, 0.63, 0.62), (1.84, 0.57, 0.57), (2.03, 0.50, 0.49), (2.18, 0.44, 0.44),
               (2.43, 0.37, 0.37), (2.85, 0.23, 0.25), (3.25, 0.16, 0.19), (3.80, 0.10, 0.13))

PREDICTIONS = {
    "T1": "At least 850 of Gaia DR4's transit candidates have at least 8 valid epoch velocities",
    "T2": "Of candidates whose Gaia pipeline single-lined orbit matches the transit period (ratio 1, 0.1%) with K/sigma_K >= 5, at least 90% are in-phase detections whose fixed-ephemeris K agrees with the pipeline K within 3 sigma (needs >= 5)",
    "T3": "At least 20 candidates with no period-matched pipeline orbit are in-phase detections of a stellar-mass companion (>= 80 MJup)",
    "T4": "Among candidates with no period-matched pipeline orbit, the in-phase detection rate at three wrong periods (same transit time) is below 20% of the rate at the transit period",
    "T5": "Of candidates that are known planets (NASA Exoplanet Archive pscomppars, within 3 arcsec, period within 1%, mass < 13 MJup), at least 90% are not in-phase detections of a companion >= 13 MJup (needs >= 10)",
    "T6": "At least 1 candidate with no period-matched pipeline orbit is an in-phase detection of a 13-80 MJup companion (novelty graded by hand afterwards)",
}

ARI_TAP = "https://gaia.ari.uni-heidelberg.de/tap"
ESA_TAP = "https://gea.esac.esa.int/tap-server/tap"
DATALINK = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PARAMETERS_RVS_SINGLE&ID={sid}"
            "&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD")
ARCHIVE_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
KNOWN_QUERY = ("select pl_name,hostname,ra,dec,pl_orbper,pl_bmassj,pl_bmassjerr1,pl_bmassjerr2 from pscomppars "
               "where pl_bmassj is not null")
UA = {"User-Agent": "gaia-orbit-transits/0.1 (research script; Apache-2.0)"}

Q_CAND = ("SELECT t.source_id, t.transit_reference_time, t.transit_period, t.transit_depth, t.transit_duration, "
          "t.num_in_transit, g.ra, g.dec, g.parallax, g.phot_g_mean_mag, g.bp_rp, g.grvs_mag, g.rv_nb_transits, "
          "g.radial_velocity, g.radial_velocity_error FROM gaiadr4.vari_planetary_transit AS t "
          "JOIN gaiadr4.gaia_source AS g ON g.source_id = t.source_id")
Q_ORB = ("SELECT o.source_id, o.solution_type, o.period, o.semi_amplitude_primary, o.semi_amplitude_primary_error "
         "FROM gaiadr4.nss_two_body_orbit AS o JOIN gaiadr4.vari_planetary_transit AS t ON t.source_id = o.source_id")
Q_EPOCH = ("SELECT e.source_id, e.obs_time_rv, e.radial_velocity, e.radial_velocity_error, e.rv_validity_flag "
           "FROM gaiadr4.rvs_epoch_parameters_single AS e "
           "JOIN gaiadr4.vari_planetary_transit AS t ON t.source_id = e.source_id")


# ---------------------------------------------------------------- pure functions (tested)
def fnum(x):
    if x is None:
        return None
    try:
        v = float(str(x).strip())
    except ValueError:
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def match_ratio(p_tr, p_orb, tol=MATCH_TOL):
    if not p_tr or not p_orb:
        return None
    r = p_tr / p_orb
    for want in RATIOS:
        if abs(r - want) / want < tol:
            return want
    return None


def interp_dwarf(bp_rp):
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
    """(mass, radius, giant flag) from the dwarf colour relation; 1.0 Msun when there is no colour."""
    bp_rp = fnum(row.get("bp_rp"))
    m, r = interp_dwarf(bp_rp)
    if m is None:
        m, r = 1.0, 1.0
    giant = False
    plx, g = fnum(row.get("parallax")), fnum(row.get("phot_g_mean_mag"))
    if plx and plx > 0 and g is not None and bp_rp is not None:
        giant = (g + 5.0 * math.log10(plx / 100.0)) < 2.0 and bp_rp > 0.7
    return m, r, giant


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
    """epochs: list of (t_gaia, v, err). K = -a, b, errors, chi2s; None if singular or too few."""
    if not epochs or len(epochs) < 4 or not P or P <= 0 or t0 is None:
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
    chi2 = max(svv - (g * y[0] + a * y[1] + b * y[2]), 0.0)
    chi2c = max(svv - swv * swv / sw, 0.0)
    return {"n": len(epochs), "gamma": g, "K": -a, "K_err": math.sqrt(abs(cov[1][1])), "b": b,
            "b_err": math.sqrt(abs(cov[2][2])), "chi2": chi2, "dof": len(epochs) - 3, "chi2_const": chi2c,
            "delta_chi2": chi2c - chi2}


def _scale(fit):
    return math.sqrt(max(1.0, fit["chi2"] / fit["dof"])) if fit["dof"] > 0 else 1.0


def fit_clipped(epochs, P, t0):
    """Fit, then one pass dropping epochs with |resid|/err > 5 x max(1, 1.4826 median|resid/err|) (robust scale,
    so one wild epoch cannot hide itself), only if <= 10% of epochs would go; refit."""
    f = rv_fit(epochs, P, t0)
    if f is None:
        return None, 0
    z = []
    for t, v, e in epochs:
        ph = (t - t0) / P
        th = 2.0 * math.pi * (ph - math.floor(ph))
        model = f["gamma"] - f["K"] * math.sin(th) + f["b"] * math.cos(th)
        z.append(abs(v - model) / e)
    zs = sorted(z)
    med = zs[len(zs) // 2] if len(zs) % 2 else 0.5 * (zs[len(zs) // 2 - 1] + zs[len(zs) // 2])
    s = max(1.0, 1.4826 * med)
    keep = [ep for ep, zi in zip(epochs, z) if zi / s <= CLIP_SIG]
    n_drop = len(epochs) - len(keep)
    if n_drop == 0 or n_drop > CLIP_MAX_FRAC * len(epochs):
        return f, 0
    f2 = rv_fit(keep, P, t0)
    return (f2, n_drop) if f2 is not None else (f, 0)


def assess(fit, P, m_host):
    """Status and masses for one fit."""
    if fit is None or fit["n"] < RV_MIN_N:
        return {"status": "too few epochs", "n": fit["n"] if fit else 0}
    s = _scale(fit)
    dchi2_s = fit["delta_chi2"] / (s * s)
    k_err_s = fit["K_err"] * s
    b_sig = fit["b"] / (fit["b_err"] * s) if fit["b_err"] > 0 else None
    detected = dchi2_s >= DCHI2_MIN
    phased = b_sig is not None and abs(b_sig) <= B_SIG_MAX
    if detected and phased and fit["K"] > 0:
        status = "in-phase"
    elif detected and phased:
        status = "anti-phase"
    elif detected:
        status = "out-of-phase"
    else:
        status = "no detection"
    k_up = max(fit["K"], 0.0) + K_UP_SIG * k_err_s
    m2 = companion_mass_mjup(fit["K"], P, m_host) if fit["K"] > 0 else None
    m2_lo = companion_mass_mjup(fit["K"] - k_err_s, P, m_host) if fit["K"] - k_err_s > 0 else 0.0
    m2_hi = companion_mass_mjup(fit["K"] + k_err_s, P, m_host) if fit["K"] + k_err_s > 0 else None
    return {"status": status, "n": fit["n"], "K": fit["K"], "K_err_scaled": k_err_s, "b": fit["b"], "b_sig": b_sig,
            "scale": s, "chi2_red": fit["chi2"] / fit["dof"] if fit["dof"] > 0 else None, "dchi2_scaled": dchi2_s,
            "gamma": fit["gamma"], "m2_mjup": m2, "m2_lo": m2_lo, "m2_hi": m2_hi,
            "class": classify(m2) if status == "in-phase" else None,
            "K_up": k_up, "m2_up_mjup": companion_mass_mjup(k_up, P, m_host)}


def pipeline_match(orbits, p_tr):
    """Best pipeline orbit matching the transit period: (ratio, orbit dict) or (None, None)."""
    best = (None, None)
    for o in orbits:
        r = match_ratio(p_tr, fnum(o.get("period")))
        if r is not None and (best[0] is None or (r == 1.0 and best[0] != 1.0)):
            best = (r, o)
    return best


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


def group_epochs(rows):
    """Bulk TAP rows -> {source_id: [(t, v, e), ...]} with the same validity rule as parse_epoch_csv."""
    out = {}
    for d in rows:
        t, v, e = fnum(d.get("obs_time_rv")), fnum(d.get("radial_velocity")), fnum(d.get("radial_velocity_error"))
        flag = (str(d.get("rv_validity_flag") or "true")).strip().lower()
        if None in (t, v, e) or e <= 0 or flag in ("false", "0", "f"):
            continue
        out.setdefault(str(d.get("source_id")).strip(), []).append((t, v, e))
    return out


def angsep_arcsec(ra1, de1, ra2, de2):
    r1, d1, r2, d2 = map(math.radians, (ra1, de1, ra2, de2))
    c = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c)))) * 3600.0


def match_known(results, known):
    """Known planets (< 13 MJup) among the candidates: within 3 arcsec, period within 1%."""
    out = []
    for k in known:
        ra, de, pk, mk = fnum(k.get("ra")), fnum(k.get("dec")), fnum(k.get("pl_orbper")), fnum(k.get("pl_bmassj"))
        if None in (ra, de, pk, mk) or mk >= BD_MIN_MJUP:
            continue
        for r in results:
            if r.get("ra") is None or abs(r["dec"] - de) > 0.002 or not r.get("P"):
                continue
            if angsep_arcsec(ra, de, r["ra"], r["dec"]) > 3.0 or abs(r["P"] - pk) / pk > 0.01:
                continue
            a = r["fit"]
            false_call = a.get("status") == "in-phase" and (a.get("m2_mjup") or 0) >= BD_MIN_MJUP
            out.append({"pl_name": k.get("pl_name"), "source_id": r["source_id"], "lit_m2_mjup": mk,
                        "status": a.get("status"), "gaia_m2_mjup": a.get("m2_mjup"),
                        "gaia_m2_up_mjup": a.get("m2_up_mjup"), "gradable": a.get("status") != "too few epochs",
                        "false_call": false_call})
    return out


def grade(results, controls):
    out = {}
    n8 = sum(1 for r in results if r["fit"].get("status") != "too few epochs")
    n_fail = sum(1 for r in results if r.get("epoch_fetch_failed"))
    if n_fail > 0.05 * max(len(results), 1):
        v1 = "not gradable (%d epoch downloads failed)" % n_fail
    else:
        v1 = "PASS" if n8 >= T1_MIN else "FAIL"
    out["T1"] = {"n_with_8_epochs": n8, "n_candidates": len(results), "n_fetch_failed": n_fail, "verdict": v1}

    pool = [r for r in results if r["pipe_ratio"] == 1.0 and r["pipe_type"] in SB1_TYPES and r["pipe_K_sig"] is not None
            and r["pipe_K_sig"] >= K_SIG_PIPE and r["fit"].get("status") != "too few epochs"]
    ok = 0
    for r in pool:
        a = r["fit"]
        sig = math.hypot(a.get("K_err_scaled") or 0.0, r["pipe_K_err"] or 0.0)
        r["T2_agree"] = a["status"] == "in-phase" and sig > 0 and abs(a["K"] - r["pipe_K"]) <= 3.0 * sig
        ok += 1 if r["T2_agree"] else 0
    frac = ok / float(len(pool)) if pool else None
    out["T2"] = {"n": len(pool), "n_agree": ok, "fraction": frac,
                 "verdict": "not gradable" if len(pool) < T2_MIN_N else ("PASS" if frac >= T2_MIN_FRAC else "FAIL")}

    free = [r for r in results if r["pipe_ratio"] is None and r["fit"].get("status") != "too few epochs"]
    stars = [r for r in free if r["fit"]["status"] == "in-phase" and r["fit"]["class"] == "star"]
    out["T3"] = {"n": len(stars), "pool": len(free), "verdict": "PASS" if len(stars) >= T3_MIN else "FAIL"}

    n_true = sum(1 for r in free if r["fit"]["status"] == "in-phase")
    null_rates = []
    for i in range(len(NULL_FACTORS)):
        null_rates.append(sum(1 for r in free if r["null"][i] == "in-phase") / float(len(free)) if free else 0.0)
    true_rate = n_true / float(len(free)) if free else 0.0
    null_mean = sum(null_rates) / len(null_rates) if null_rates else 0.0
    out["T4"] = {"true_rate": true_rate, "null_rates": null_rates, "null_mean": null_mean,
                 "verdict": "not gradable" if n_true == 0 else ("PASS" if null_mean < T4_MAX_RATIO * true_rate else "FAIL")}

    cg = [c for c in controls if c["gradable"]]
    if len(cg) < T5_MIN_N:
        out["T5"] = {"n": len(cg), "verdict": "not gradable"}
    else:
        f = sum(1 for c in cg if not c["false_call"]) / float(len(cg))
        out["T5"] = {"n": len(cg), "fraction_ok": f, "verdict": "PASS" if f >= T5_MIN_FRAC else "FAIL"}

    bds = [r for r in free if r["fit"]["status"] == "in-phase" and r["fit"]["class"] == "brown-dwarf"]
    out["T6"] = {"n": len(bds), "source_ids": [r["source_id"] for r in bds],
                 "verdict": "PASS" if len(bds) >= T6_MIN else "FAIL", "novelty": "graded by hand after the job"}
    return out


# ---------------------------------------------------------------- network (not unit-tested)
def http(url, data=None, timeout=300):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.geturl()


def tap_async(base, adql, maxrec=3000000, wait_s=3600):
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
            raise RuntimeError("TAP job %s %s" % (job_url, ph))
        time.sleep(10)
    raise RuntimeError("TAP job timed out: " + job_url)


def tap_sync(base, adql, maxrec=3000000, timeout=1800):
    return http(base + "/sync", {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql,
                                 "MAXREC": str(maxrec)}, timeout=timeout)[0].decode("utf-8", "replace")


def run_query(q, log, bases=(ARI_TAP, ESA_TAP), attempts=3):
    last = None
    for base in bases:
        for mode, fn in (("sync", tap_sync), ("async", tap_async)):
            for attempt in range(attempts):
                try:
                    txt = fn(base, q)
                    rows = list(csv.DictReader(io.StringIO(txt)))
                    if rows and "source_id" not in rows[0]:
                        raise RuntimeError("unexpected reply: " + txt[:300])
                    log.append("%s %s ok rows=%d" % (base, mode, len(rows)))
                    return rows, {"server": base, "mode": mode, "adql": q}
                except Exception as exc:  # noqa: BLE001
                    last = exc
                    log.append("%s %s attempt %d failed: %s" % (base, mode, attempt, str(exc)[:300]))
                    time.sleep(30 * (attempt + 1))
    raise RuntimeError("all query routes failed: %s" % last)


def fetch_epochs(sid, log):
    for attempt in range(4):
        try:
            raw, _ = http(DATALINK.format(sid=sid), timeout=120)
            if raw[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(raw))
                names = [n for n in z.namelist() if n.lower().endswith((".csv", ".ecsv"))] or z.namelist()
                if not names:
                    return []
                raw = z.read(names[0])
            return parse_epoch_csv(raw.decode("utf-8", "replace"))
        except Exception as exc:  # noqa: BLE001
            log.append("epochs %s attempt %d: %s" % (sid, attempt, str(exc)[:200]))
            time.sleep(15 * 2 ** attempt)
    return None


def load_known(log):
    try:
        raw, _ = http(ARCHIVE_TAP + "?" + urllib.parse.urlencode({"query": KNOWN_QUERY, "format": "csv"}), timeout=300)
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))))
    except Exception as exc:  # noqa: BLE001
        log.append("known-planet fetch failed: %s" % exc)
        return []


def write_csv(path, rows, keys):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--rv-sleep", type=float, default=0.5)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    log = []
    cands, how_c = run_query(Q_CAND, log)
    orbs, how_o = run_query(Q_ORB, log)
    by_orb = {}
    for o in orbs:
        by_orb.setdefault(str(o["source_id"]).strip(), []).append(o)

    epochs, epoch_route = {}, "datalink"
    try:
        rows = list(csv.DictReader(io.StringIO(tap_sync(ARI_TAP, Q_EPOCH, timeout=900))))
        if rows and "source_id" not in rows[0]:
            raise RuntimeError("unexpected reply from the bulk epoch query")
        log.append("bulk epoch query rows=%d" % len(rows))
        if rows:
            epochs, epoch_route = group_epochs(rows), "ARI bulk table gaiadr4.rvs_epoch_parameters_single"
            want = sum(1 for c in cands if (fnum(c.get("rv_nb_transits")) or 0) >= RV_MIN_N)
            got = sum(1 for c in cands if len(epochs.get(str(c["source_id"]).strip(), [])) >= 4)
            if got < 0.5 * want:
                log.append("bulk epoch table gave %d of %d expected sources; using DataLink" % (got, want))
                epochs, epoch_route = {}, "datalink"
    except Exception as exc:  # noqa: BLE001
        log.append("bulk epoch table not used: %s" % str(exc)[:200])

    seen, results, epoch_rows = set(), [], []
    for c in cands:
        sid = str(c["source_id"]).strip()
        if sid in seen:
            continue
        seen.add(sid)
        P, t0 = fnum(c.get("transit_period")), fnum(c.get("transit_reference_time"))
        failed = False
        if epoch_route == "datalink":
            nb = fnum(c.get("rv_nb_transits")) or 0
            ep = fetch_epochs(sid, log) if nb >= 4 else []
            failed = ep is None
            time.sleep(a.rv_sleep)
        else:
            ep = epochs.get(sid, [])
        ep = ep or []
        for t, v, e in ep:
            epoch_rows.append({"source_id": sid, "obs_time_rv": "%.5f" % t, "radial_velocity": "%.3f" % v,
                               "radial_velocity_error": "%.3f" % e})
        m1, r1, giant = host_params(c)
        fit, n_drop = fit_clipped(ep, P, t0) if (P and t0 is not None) else (None, 0)
        res = assess(fit, P, m1)
        res["n_clipped"] = n_drop
        fit2, _ = fit_clipped(ep, 2.0 * P, t0) if (P and t0 is not None) else (None, 0)
        res2 = assess(fit2, 2.0 * P, m1)
        nulls = []
        for fac in NULL_FACTORS:
            fn, _ = fit_clipped(ep, fac * P, t0) if (P and t0 is not None) else (None, 0)
            nulls.append(assess(fn, fac * P, m1)["status"])
        ratio, po = pipeline_match(by_orb.get(sid, []), P)
        pk, pke = (fnum(po.get("semi_amplitude_primary")), fnum(po.get("semi_amplitude_primary_error"))) if po else (None, None)
        results.append({"source_id": sid, "ra": fnum(c.get("ra")), "dec": fnum(c.get("dec")), "P": P, "t0_gaia": t0,
                        "depth_mmag": fnum(c.get("transit_depth")), "g_mag": fnum(c.get("phot_g_mean_mag")),
                        "grvs_mag": fnum(c.get("grvs_mag")), "bp_rp": fnum(c.get("bp_rp")), "host_mass": m1,
                        "host_radius": r1, "giant_flag": giant, "epoch_fetch_failed": failed,
                        "n_pipeline_orbits": len(by_orb.get(sid, [])),
                        "pipe_ratio": ratio, "pipe_type": po.get("solution_type") if po else None,
                        "pipe_P": fnum(po.get("period")) if po else None, "pipe_K": pk, "pipe_K_err": pke,
                        "pipe_K_sig": (pk / pke) if (pk is not None and pke) else None,
                        "fit": res, "fit_2P": res2, "null": nulls})

    known = load_known(log)
    controls = match_known(results, known)
    grades = grade(results, controls)

    flat = []
    for r in results:
        d = {k: v for k, v in r.items() if k not in ("fit", "fit_2P", "null")}
        for k, v in r["fit"].items():
            d["fit_" + k] = v
        d["fit2P_status"] = r["fit_2P"].get("status")
        d["fit2P_K"] = r["fit_2P"].get("K")
        d["null_statuses"] = ";".join(r["null"])
        d["T2_agree"] = r.get("T2_agree")
        flat.append(d)
    keys = []
    for d in flat:
        for k in d:
            if k not in keys:
                keys.append(k)
    write_csv(os.path.join(a.out_dir, "dr4_transit_rv_results.csv"), flat, keys)
    write_csv(os.path.join(a.out_dir, "dr4_transit_rv_epochs.csv"), epoch_rows,
              ["source_id", "obs_time_rv", "radial_velocity", "radial_velocity_error"])
    write_csv(os.path.join(a.out_dir, "dr4_transit_rv_controls.csv"), controls,
              ["pl_name", "source_id", "lit_m2_mjup", "status", "gaia_m2_mjup", "gaia_m2_up_mjup", "gradable", "false_call"])

    def count(key, rs):
        c = {}
        for r in rs:
            v = key(r)
            c[str(v)] = c.get(str(v), 0) + 1
        return c
    fitted = [r for r in results if r["fit"].get("status") != "too few epochs"]
    census = {
        "status_counts": count(lambda r: r["fit"].get("status"), results),
        "in_phase_class_counts": count(lambda r: r["fit"].get("class"), [r for r in results if r["fit"].get("status") == "in-phase"]),
        "stellar_companion_excluded_2sigma": sum(1 for r in fitted if r["fit"]["status"] == "no detection"
                                                 and (r["fit"]["m2_up_mjup"] or 1e9) < STAR_MIN_MJUP),
        "planet_mass_only_2sigma": sum(1 for r in fitted if r["fit"]["status"] == "no detection"
                                       and (r["fit"]["m2_up_mjup"] or 1e9) < BD_MIN_MJUP),
        "in_phase_at_2P_only": sum(1 for r in fitted if r["fit"]["status"] != "in-phase" and r["fit_2P"].get("status") == "in-phase"),
    }
    picks = sorted([r for r in results if r["fit"].get("status") == "in-phase" and r["fit"]["class"] in ("brown-dwarf", "planet-mass")],
                   key=lambda r: -(r["fit"].get("dchi2_scaled") or 0))
    doc = {"version": VERSION, "time_conventions": TIME_NOTE, "query_candidates": how_c, "query_orbits": how_o,
           "epoch_route": epoch_route, "n_candidates": len(results), "n_orbit_rows": len(orbs),
           "predictions": PREDICTIONS, "grades": grades, "census": census,
           "substellar_in_phase": picks[:200], "controls": controls, "log": log[-300:]}
    with open(os.path.join(a.out_dir, "dr4_transit_rv_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    print(json.dumps({"n_candidates": len(results), "epoch_route": epoch_route, "census": census}, default=str))
    print(json.dumps(grades, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
