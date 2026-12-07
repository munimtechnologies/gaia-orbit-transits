#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# dr4_ecc_eclipse.py 0.1.0 -- MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Pre-registered test: do Gaia DR4 spectroscopic eccentricities agree with TESS eclipse timing?

Frozen in findings/2026-12-07-dr4-ecc-eclipse-prereg.md (gaia-orbit-transits) before any cross-match was run.

For an eclipsing binary the secondary eclipse falls at phase dphi after the primary, and |dphi - 0.5| is set by
e cos(omega) (exactly, for an edge-on orbit, through Kepler's equation). A Gaia spectroscopic orbit (e, omega) from
radial velocities alone predicts that offset; the TESS light curve measures it with no velocity information. So the
TESS Eclipsing Binary catalogue of Prsa et al. 2022 (ApJS 258, 16; VizieR J/ApJS/258/16, sectors 1-26) is an
external referee for Gaia's eccentricities.

Steps
 1. Prsa et al. 2022 catalogue (VizieR, CfA mirror then CDS). Keep one ephemeris per TIC (m_TIC 1), morphology
    < 0.5 (detached), and a measured secondary: dphi from the 2-Gaussian fit, else from the polychain fit.
    u_T = |dphi - 0.5|; sigma_T = max(0.002, |u_2g - u_pf|) when both fits exist, else 0.005.
 2. Cross-match (TAP upload; ARI Heidelberg then ESA) to gaiadr4 and gaiadr3 gaia_source within 4 arcsec of the
    TIC position propagated to the release epoch; keep the nearest source that has an nss_two_body_orbit row with a
    primary semi-amplitude.
 3. Period match: |P_TESS / P_Gaia - 1| < 0.005.
 4. Gaia prediction u_G = |dphi(e, omega) - 0.5| for i = 90 deg; sigma_G from 2000 Monte Carlo draws of e and
    omega from their stated errors (e clipped to [0, 0.95]; omega error 180 deg if missing).
    d = u_G - u_T, z = d / hypot(sigma_G, sigma_T). Working with |dphi - 0.5| makes the test blind to which eclipse
    a catalogue calls primary.
 5. Grades (thresholds in PREDICTIONS), a positive control (C1) on Gaia's own Eclipsing* solutions, and reports.

    python dr4_ecc_eclipse.py --out-dir /out
numpy is not needed; pyvo + astropy only for the TAP upload.
"""
import argparse
import csv
import io
import json
import math
import os
import random
import statistics
import sys
import time
import urllib.request

VERSION = "0.1.0"
SEED = 20261207
MORPH_MAX = 0.5
PER_TOL = 0.005
MATCH_RADIUS_ARCSEC = 4.0
SIG_T_FLOOR = 0.002
SIG_T_SINGLE = 0.005
N_MC = 2000
SHORT_P = 10.0
EPOCHS = {"gaiadr4": 2017.5, "gaiadr3": 2016.0}
VIZIER_HOSTS = ("https://vizier.cfa.harvard.edu", "https://vizier.cds.unistra.fr")
VIZIER_QUERY = "/viz-bin/asu-tsv?-source=J/ApJS/258/16/tess-ebs&-out.max=unlimited&-out.all"
TAP_HOSTS = ("https://gaia.ari.uni-heidelberg.de/tap", "https://gea.esac.esa.int/tap-server/tap")
UA = {"User-Agent": "gaia-orbit-transits/dr4-ecc-eclipse " + VERSION + " (research script)"}

PREDICTIONS = {
    "Q1": "Main DR4 sample (period-matched, free-eccentricity, non-Eclipsing solutions; n >= 30): the robust "
          "standard deviation (1.4826 x MAD) of z is > 1.5, i.e. Gaia DR4's stated eccentricity/omega errors are too "
          "small to explain the disagreement with eclipse timing",
    "Q2": "Main DR4 sample with P_Gaia < 10 d (n >= 20): Gaia predicts a larger eclipse offset than TESS measures "
          "(d > 0) more often than not, one-sided sign test p < 0.01 (spurious eccentricity at short period)",
    "Q3": "Systems in the main sample of BOTH DR3 and DR4 (n >= 20): median |z| is smaller for DR4 than for DR3",
    "C1": "Positive control, not a prediction about Gaia: DR4 Eclipsing* solutions (which fitted Gaia photometry) "
          "that are period-matched (n >= 10) have median |d| < 0.01; if C1 fails, Q1-Q3 are reported as "
          "'convention suspect'",
}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- pure functions (unit-tested)
def fnum(x):
    if x is None:
        return None
    try:
        v = float(str(x).strip())
    except ValueError:
        return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def _norm(name):
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def col(row, name):
    """Value of column `name`, matching exactly first and then ignoring case and punctuation."""
    if name in row:
        return row[name]
    want = _norm(name)
    for k, v in row.items():
        if _norm(k) == want:
            return v
    return None


def parse_vizier_tsv(text):
    """Rows of a VizieR asu-tsv answer (comment lines, header, units line and dash line handled)."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines:
        return []
    header = [h.strip() for h in lines[0].split("\t")]
    rows = []
    for ln in lines[1:]:
        parts = ln.split("\t")
        if len(parts) != len(header):
            continue
        if set(ln.replace("\t", "").strip()) <= set("-"):
            continue
        rows.append(dict(zip(header, [p.strip() for p in parts])))
    return rows


def dphi_obs(pp, ps):
    if pp is None or ps is None:
        return None
    return (ps - pp) % 1.0


def eb_records(rows):
    """TESS EBs with one ephemeris per TIC and the secondary offset u_T = |dphi - 0.5| with its error."""
    out = []
    for r in rows:
        tic = str(col(r, "TIC") or "").strip().lstrip("0")
        if not tic.isdigit():
            continue
        m = str(col(r, "m_TIC") or "1").strip()
        if m not in ("", "1"):
            continue
        ra, dec, per = fnum(col(r, "RAJ2000")), fnum(col(r, "DEJ2000")), fnum(col(r, "Per"))
        if ra is None or dec is None or per is None or per <= 0:
            continue
        d2g = dphi_obs(fnum(col(r, "Phip-2g")), fnum(col(r, "Phis-2g")))
        dpf = dphi_obs(fnum(col(r, "Phip-pf")), fnum(col(r, "Phis-pf")))
        dsel = d2g if d2g is not None else dpf
        u_t = abs(dsel - 0.5) if dsel is not None else None
        if d2g is not None and dpf is not None:
            sig_t = max(SIG_T_FLOOR, abs(abs(d2g - 0.5) - abs(dpf - 0.5)))
        else:
            sig_t = SIG_T_SINGLE
        out.append({"tic": tic, "ra": ra, "dec": dec, "pmra": fnum(col(r, "pmRA")), "pmde": fnum(col(r, "pmDE")),
                    "tmag": fnum(col(r, "Tmag")), "per": per, "morph": fnum(col(r, "Morph")),
                    "dphi_2g": d2g, "dphi_pf": dpf, "dphi_t": dsel, "u_t": u_t, "sig_t": sig_t})
    return out


def select_ebs(ebs):
    return [e for e in ebs if e["morph"] is not None and e["morph"] < MORPH_MAX and e["u_t"] is not None]


def propagate(ra, dec, pmra, pmde, dt_yr):
    """J2000 TIC position moved by its proper motion (pmRA includes cos dec, mas/yr)."""
    if pmra is None or pmde is None:
        return ra, dec
    cosd = max(math.cos(math.radians(dec)), 1e-6)
    return (ra + pmra * dt_yr / 3.6e6 / cosd) % 360.0, dec + pmde * dt_yr / 3.6e6


def mean_anomaly_from_true(nu, e):
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    return E - e * math.sin(E)


def dphi_gaia(e, omega_deg):
    """Phase from the eclipse of the star the orbit describes (it is behind) to the other eclipse, i = 90 deg."""
    w = math.radians(omega_deg)
    mb = mean_anomaly_from_true(math.pi / 2.0 - w, e)
    mf = mean_anomaly_from_true(1.5 * math.pi - w, e)
    return ((mf - mb) / (2.0 * math.pi)) % 1.0


def u_gaia(e, e_err, w, w_err, seed, n=N_MC):
    """Point value of |dphi - 0.5| and its Monte Carlo standard deviation (0 when e is fixed)."""
    point = abs(dphi_gaia(e, w) - 0.5)
    if e_err is None or not e_err > 0:
        return point, 0.0
    rng = random.Random(seed)
    we = w_err if (w_err is not None and w_err > 0) else 180.0
    vals = []
    for _ in range(n):
        ee = min(max(rng.gauss(e, e_err), 0.0), 0.95)
        vals.append(abs(dphi_gaia(ee, rng.gauss(w, we)) - 0.5))
    return point, statistics.pstdev(vals)


def solution_type(g):
    return str(g.get("solution_type") or g.get("nss_solution_type") or "").strip()


def best_per_tic(rows):
    best = {}
    for g in rows:
        tic = str(g.get("tic") or "").strip()
        dist = fnum(g.get("dist_arcsec"))
        if not tic or dist is None:
            continue
        if tic not in best or dist < fnum(best[tic].get("dist_arcsec")):
            best[tic] = g
    return best


def compare(sel, best):
    out = []
    for eb in sel:
        g = best.get(eb["tic"])
        if not g:
            continue
        P = fnum(g.get("period"))
        if not P:
            continue
        st = solution_type(g)
        e, ee = fnum(g.get("eccentricity")), fnum(g.get("eccentricity_error"))
        w, we = fnum(g.get("arg_periastron")), fnum(g.get("arg_periastron_error"))
        ratio = eb["per"] / P
        rec = {"tic": eb["tic"], "source_id": str(g.get("source_id") or ""), "solution_type": st,
               "dist_arcsec": fnum(g.get("dist_arcsec")), "g_mag": fnum(g.get("g_mag")), "tmag": eb["tmag"],
               "per_tess": eb["per"], "per_gaia": P, "ratio": ratio, "morph": eb["morph"],
               "e": e, "e_err": ee, "omega": w, "omega_err": we, "dphi_t": eb["dphi_t"], "u_t": eb["u_t"],
               "sig_t": eb["sig_t"], "period_match": abs(ratio - 1.0) < PER_TOL,
               "eclipsing_solution": "eclipsing" in st.lower(),
               "free_e": e is not None and ee is not None and ee > 0 and w is not None,
               "u_g": None, "sig_g": None, "d": None, "z": None}
        if rec["period_match"] and e is not None and (w is not None or e == 0.0):
            ug, sg = u_gaia(e, ee, w if w is not None else 0.0, we, SEED + int(eb["tic"]) % 1000003)
            s = math.hypot(sg, eb["sig_t"])
            rec.update({"u_g": ug, "sig_g": sg, "d": ug - eb["u_t"], "z": (ug - eb["u_t"]) / s if s > 0 else None})
        out.append(rec)
    return out


def robust_sd(xs):
    med = statistics.median(xs)
    return 1.4826 * statistics.median([abs(x - med) for x in xs])


def binom_sf(k, n):
    """P(X >= k) for X ~ Binomial(n, 1/2)."""
    if n <= 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(max(k, 0), n + 1)) / float(2 ** n)


def main_sample(comp):
    return [r for r in comp if r["period_match"] and r["free_e"] and not r["eclipsing_solution"]
            and r["z"] is not None]


def grade(comp4, comp3):
    g = {}
    m4 = main_sample(comp4)
    ecl = [r for r in comp4 if r["period_match"] and r["eclipsing_solution"] and r["d"] is not None]
    if len(ecl) >= 10:
        med = statistics.median([abs(r["d"]) for r in ecl])
        g["C1"] = {"n": len(ecl), "median_abs_d": med, "verdict": "PASS" if med < 0.01 else "FAIL"}
    else:
        g["C1"] = {"n": len(ecl), "verdict": "not gradable"}
    suspect = g["C1"]["verdict"] == "FAIL"
    if len(m4) >= 30:
        rsd = robust_sd([r["z"] for r in m4])
        g["Q1"] = {"n": len(m4), "robust_sd_z": rsd, "median_z": statistics.median([r["z"] for r in m4]),
                   "verdict": "PASS" if rsd > 1.5 else "FAIL"}
    else:
        g["Q1"] = {"n": len(m4), "verdict": "not gradable"}
    short = [r for r in m4 if r["per_gaia"] < SHORT_P and r["d"] != 0.0]
    if len(short) >= 20:
        k = sum(1 for r in short if r["d"] > 0)
        p = binom_sf(k, len(short))
        g["Q2"] = {"n": len(short), "n_gaia_larger": k, "p_one_sided": p, "verdict": "PASS" if p < 0.01 else "FAIL"}
    else:
        g["Q2"] = {"n": len(short), "verdict": "not gradable"}
    m3 = {r["tic"]: r for r in main_sample(comp3)}
    both = [(r, m3[r["tic"]]) for r in m4 if r["tic"] in m3]
    if len(both) >= 20:
        a = statistics.median([abs(r4["z"]) for r4, _ in both])
        b = statistics.median([abs(r3["z"]) for _, r3 in both])
        g["Q3"] = {"n": len(both), "median_abs_z_dr4": a, "median_abs_z_dr3": b, "verdict": "PASS" if a < b else "FAIL"}
    else:
        g["Q3"] = {"n": len(both), "verdict": "not gradable"}
    if suspect:
        for q in ("Q1", "Q2", "Q3"):
            g[q]["convention_suspect"] = True
    return g


def report(comp, label):
    m = main_sample(comp)
    types = {}
    for r in comp:
        types[r["solution_type"]] = types.get(r["solution_type"], 0) + 1
    rat = {"1": 0, "2": 0, "0.5": 0, "other": 0}
    for r in comp:
        x = r["ratio"]
        key = "1" if abs(x - 1) < PER_TOL else "2" if abs(x / 2 - 1) < PER_TOL else "0.5" if abs(x * 2 - 1) < PER_TOL \
            else "other"
        rat[key] += 1
    circ = [r for r in comp if r["period_match"] and not r["eclipsing_solution"] and r["e"] is not None
            and not r["free_e"]]
    out = {"release": label, "n_matched": len(comp), "solution_types": types, "period_ratio_counts": rat,
           "n_main": len(m)}
    if m:
        zs = [r["z"] for r in m]
        out["frac_abs_z_lt3"] = sum(1 for z in zs if abs(z) < 3) / float(len(zs))
        out["median_d"] = statistics.median([r["d"] for r in m])
        out["outliers_abs_z_gt5"] = [{k: r[k] for k in ("tic", "source_id", "solution_type", "per_gaia", "e", "e_err",
                                                        "omega", "u_g", "u_t", "z")}
                                     for r in sorted(m, key=lambda r: -abs(r["z"])) if abs(r["z"]) > 5]
    out["fixed_e_solutions"] = {"n": len(circ), "n_tess_ecosw_lt_0.01": sum(1 for r in circ if r["u_t"] < 0.0064)}
    return out


# ---------------------------------------------------------------- network (not unit-tested)
def http_get(url, timeout=600):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_vizier():
    last = None
    for host in VIZIER_HOSTS:
        for attempt in range(3):
            try:
                text = http_get(host + VIZIER_QUERY)
                rows = parse_vizier_tsv(text)
                if len(rows) > 1000:
                    return rows, host
                last = "only %d rows" % len(rows)
            except Exception as exc:  # noqa: BLE001
                last = repr(exc)
            log("vizier %s attempt %d failed: %s" % (host, attempt, str(last)[:200]))
            time.sleep(20 * (attempt + 1))
    raise RuntimeError("VizieR fetch failed: %s" % last)


# Explicit columns: "o.*" brings in DR4's original_solution_types, whose VOTable arraysize ('50x') astropy refuses
# (toi-dr4-orbits-v4 lost its ESA upload to that on 6-7 Dec 2026).
ORBIT_COLS = {"gaiadr4": "solution_type", "gaiadr3": "nss_solution_type"}
XMATCH = ("SELECT t.tic AS tic, g.phot_g_mean_mag AS g_mag, "
          "DISTANCE(POINT('ICRS', g.ra, g.dec), POINT('ICRS', t.ra, t.dec)) * 3600.0 AS dist_arcsec, "
          "o.source_id, o.{stype}, o.period, o.period_error, o.eccentricity, o.eccentricity_error, "
          "o.arg_periastron, o.arg_periastron_error, o.semi_amplitude_primary "
          "FROM TAP_UPLOAD.ebs AS t JOIN {rel}.gaia_source AS g "
          "ON 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', t.ra, t.dec, {r})) "
          "JOIN {rel}.nss_two_body_orbit AS o ON o.source_id = g.source_id "
          "WHERE o.semi_amplitude_primary IS NOT NULL")
SYNC_HOSTS = ("https://gea.esac.esa.int/tap-server/tap", "https://gaia.ari.uni-heidelberg.de/tap")


def sync_upload_csv(host, query, tab, name="ebs", timeout=900):
    """TAP sync query with a VOTable upload, answered as CSV (no VOTable parsing of the result)."""
    import requests  # noqa: WPS433  (installed with pyvo)
    buf = io.BytesIO()
    tab.write(buf, format="votable")
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query,
            "UPLOAD": "%s,param:%s" % (name, name)}
    files = {name: (name + ".xml", buf.getvalue(), "application/x-votable+xml")}
    r = requests.post(host + "/sync", data=data, files=files, headers=UA, timeout=(60, timeout))
    r.raise_for_status()
    text = r.text
    if text.lstrip().startswith("<"):
        raise RuntimeError("TAP answered a VOTable/HTML document, not CSV: " + text[:300])
    return list(csv.DictReader(io.StringIO(text)))


def table_rows(t):
    import numpy as np  # noqa: WPS433  (installed with astropy)
    rows = []
    for rec in t:
        d = {}
        for name in t.colnames:
            v = rec[name]
            if v is np.ma.masked:
                v = None
            elif hasattr(v, "item"):
                v = v.item()
            if isinstance(v, bytes):
                v = v.decode()
            d[name] = v
        rows.append(d)
    return rows


def upload_xmatch(sel, rel, chunk=300, wait_s=1500, transport=None):
    """Sync upload (CSV answer) on ESA then ARI; async pyvo upload only as a last resort."""
    import pyvo  # noqa: WPS433
    from astropy.table import Table  # noqa: WPS433
    dt = EPOCHS[rel] - 2000.0
    q = XMATCH.format(rel=rel, stype=ORBIT_COLS[rel], r=MATCH_RADIUS_ARCSEC / 3600.0)
    rows = []
    for i in range(0, len(sel), chunk):
        part = sel[i:i + chunk]
        pos = [propagate(e["ra"], e["dec"], e["pmra"], e["pmde"], dt) for e in part]
        tab = Table({"tic": [e["tic"] for e in part], "ra": [p[0] for p in pos], "dec": [p[1] for p in pos]})
        got = None
        for attempt in range(3):
            for host in SYNC_HOSTS:
                try:
                    got = sync_upload_csv(host, q, tab)
                    if transport is not None:
                        transport.append({"release": rel, "chunk": i, "host": host, "mode": "sync", "rows": len(got)})
                    break
                except Exception as exc:  # noqa: BLE001
                    log("%s chunk %d sync %s attempt %d failed: %s" % (rel, i, host, attempt, str(exc)[:300]))
            if got is not None:
                break
            time.sleep(60 * (attempt + 1))
        for host in (TAP_HOSTS[1], TAP_HOSTS[0]) if got is None else ():
            for attempt in range(2):
                job = None
                try:
                    svc = pyvo.dal.TAPService(host)
                    job = svc.submit_job(q, uploads={"ebs": tab}, maxrec=1000000)
                    job.run()
                    job.wait(phases=["COMPLETED", "ERROR", "ABORTED"], timeout=wait_s)
                    job.raise_if_error()
                    got = table_rows(job.fetch_result().to_table())
                    if transport is not None:
                        transport.append({"release": rel, "chunk": i, "host": host, "rows": len(got)})
                    break
                except Exception as exc:  # noqa: BLE001
                    log("%s chunk %d %s attempt %d failed: %s" % (rel, i, host, attempt, str(exc)[:300]))
                    try:
                        if job is not None:
                            job.delete()
                    except Exception:  # noqa: BLE001
                        pass
                    time.sleep(30 * (attempt + 1))
            if got is not None:
                break
        if got is None:
            raise RuntimeError("%s upload cross-match failed on every host at chunk %d" % (rel, i))
        rows.extend(got)
        log("%s chunk %d -> %d rows" % (rel, i, len(rows)))
    return rows


CSV_KEYS = ("tic", "source_id", "solution_type", "dist_arcsec", "g_mag", "tmag", "per_tess", "per_gaia", "ratio",
            "morph", "e", "e_err", "omega", "omega_err", "dphi_t", "u_t", "sig_t", "u_g", "sig_g", "d", "z",
            "period_match", "eclipsing_solution", "free_e")


def write_csv(path, comp):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_KEYS)
        w.writeheader()
        for r in comp:
            w.writerow({k: r.get(k) for k in CSV_KEYS})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    res = {"version": VERSION, "predictions": PREDICTIONS, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                      time.gmtime()),
           "errors": {}, "transport": []}
    rows, host = fetch_vizier()
    ebs = eb_records(rows)
    sel = select_ebs(ebs)
    res.update({"vizier_host": host, "n_catalogue_rows": len(rows), "n_ebs": len(ebs), "n_selected": len(sel)})
    log("Prsa 2022: %d rows, %d EBs, %d detached with a secondary" % (len(rows), len(ebs), len(sel)))
    comps = {}
    for rel in ("gaiadr4", "gaiadr3"):
        try:
            comps[rel] = compare(sel, best_per_tic(upload_xmatch(sel, rel, transport=res["transport"])))
            write_csv(os.path.join(a.out_dir, "matches_%s.csv" % rel), comps[rel])
            res["report_" + rel] = report(comps[rel], rel)
        except Exception as exc:  # noqa: BLE001
            res["errors"][rel] = repr(exc)[:500]
            log("%s failed: %r" % (rel, exc))
    rc = 0
    if "gaiadr4" in comps:
        res["grades"] = grade(comps["gaiadr4"], comps.get("gaiadr3", []))
        if "gaiadr3" not in comps:
            res["grades"]["Q3"] = {"verdict": "not gradable", "why": "DR3 cross-match failed"}
    else:
        res["grades"] = None
        rc = 2
    res["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(a.out_dir, "dr4_ecc_eclipse.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    log("grades: %s" % json.dumps(res["grades"], default=str))
    return rc


if __name__ == "__main__":
    sys.exit(main())
