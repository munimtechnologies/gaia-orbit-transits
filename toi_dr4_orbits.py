# toi_dr4_orbits.py - every TESS Object of Interest with a Gaia DR4 spectroscopic orbit, weighed (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert.
"""Pre-registered census (frozen 2 Dec 2026, before any TOI x Gaia DR4 orbit table was seen except TOI-2836's
row via gaiadr4.vari_planetary_transit). See findings/2026-12-02-toi-dr4-orbits-prereg.md.

1. TOIs: NASA Exoplanet Archive TAP table `toi` (all rows; fallback: ExoFOP TOI CSV).
2. Gaia DR4: every gaiadr4.nss_two_body_orbit row with a primary semi-amplitude, for Gaia sources within
   MATCH_RADIUS_ARCSEC of a TOI (ARI Heidelberg TAP, uploaded TOI table; fallback: one cone query per TOI).
3. Period match: TOI period / orbit period within 0.1% of 1, 2 or 1/2.
4. Companion mass (sin i = 1, the TOI transits) from K, P, e and the host mass from TOI log g and radius.
5. Null: the TOI periods shuffled among TOIs that have an orbit, 1000 times; chance matches = mean count.
6. Controls: confirmed/known planets (TFOPWG CP/KP) matched to NASA Exoplanet Archive pscomppars masses.
7. Grades P2-P5 with the thresholds frozen in PREDICTIONS.

    python toi_dr4_orbits.py --out-dir /out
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

VERSION = "0.1.0"
MATCH_TOL = 0.001
RATIOS = (1.0, 2.0, 0.5)
MATCH_RADIUS_ARCSEC = 5.0
K_JUP = 28.4329
MSUN_MJUP = 1047.57
LOGG_SUN = 4.438
REF_BTJD_DR4 = 936.875          # Gaia DR4 t_periastron reference J2017.5 = BJD 2457936.875
BD_MIN_MJUP = 13.0
STAR_MIN_MJUP = 80.0
N_SHUFFLE = 1000
OPEN_DISPS = ("PC", "APC", "")

PREDICTIONS = {
    "P2": "Among period-matched TOIs still open (TFOPWG PC, APC or blank), the fraction whose companion is >= 80 MJup is >= 0.70",
    "P3": "At least one open period-matched TOI other than TOI-2836 has a companion of 13-80 MJup",
    "P4": "The shuffle null expects fewer than 1% as many period matches as observed",
    "P5": "Of CP/KP period matches with an archive mass, >= 80% agree with it within 3 sigma (needs >= 3 controls)",
}

ARCHIVE_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
TOI_QUERY = ("select toi,tid,tfopwg_disp,ra,dec,pl_orbper,pl_orbpererr1,pl_tranmid,pl_rade,st_tmag,st_rad,st_logg,st_teff "
             "from toi")
KNOWN_QUERY = "select pl_name,tic_id,pl_bmassj,pl_bmassjerr1,pl_bmassjerr2,pl_orbper from pscomppars where tic_id is not null"
EXOFOP_TOI = "https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv"
ARI_TAP = "https://gaia.ari.uni-heidelberg.de/tap"
UA = {"User-Agent": "gaia-orbit-transits/0.1 (research script)"}


# ---------------------------------------------------------------- small pure functions (tested)
def fnum(x):
    if x is None:
        return None
    try:
        v = float(str(x).strip())
    except ValueError:
        return None
    return None if math.isnan(v) else v


def sexa_to_deg(s, is_ra):
    s = str(s).strip()
    if ":" not in s:
        return fnum(s)
    sign = -1.0 if s.startswith("-") else 1.0
    parts = [abs(float(p)) for p in s.replace("+", "").replace("-", "").split(":")]
    while len(parts) < 3:
        parts.append(0.0)
    v = parts[0] + parts[1] / 60.0 + parts[2] / 3600.0
    return sign * v * (15.0 if is_ra else 1.0)


def host_mass(logg, rstar):
    """Host mass (Msun) from log g (cgs) and radius (Rsun); None if either is missing."""
    if logg is None or rstar is None or rstar <= 0:
        return None
    return 10.0 ** (logg - LOGG_SUN) * rstar * rstar


def match_ratio(p_toi, p_orb, tol=MATCH_TOL):
    if not p_toi or not p_orb:
        return None
    r = p_toi / p_orb
    for want in RATIOS:
        if abs(r - want) / want < tol:
            return want
    return None


def companion_mass_mjup(K_kms, P_days, m_host, e=0.0, sini=1.0):
    e = e or 0.0
    base = (K_kms * 1000.0 / K_JUP) * (P_days / 365.25) ** (1.0 / 3.0) * math.sqrt(max(1.0 - e * e, 0.0)) / sini
    m2 = 0.0
    for _ in range(500):
        m2_new = base * (m_host + m2 / MSUN_MJUP) ** (2.0 / 3.0)
        if abs(m2_new - m2) < 1e-9:
            return m2_new
        m2 = m2_new
    return m2


def classify(m2_mjup):
    if m2_mjup is None:
        return "unknown"
    if m2_mjup < BD_MIN_MJUP:
        return "planet-mass"
    if m2_mjup < STAR_MIN_MJUP:
        return "brown-dwarf"
    return "star"


def conj_phase_behind(e, omega_deg):
    """Phase after periastron at which the primary is behind its companion (dr4_transit_orbits convention)."""
    nu = math.radians(90.0 - omega_deg)
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    M = E - e * math.sin(E)
    return (M / (2.0 * math.pi)) % 1.0


def conj_minus_transit_orbits(period, e, omega_deg, t_periastron, toi_t0_btjd, toi_period):
    """Gaia conjunction (primary behind) minus the nearest TESS transit, in orbits; None if inputs missing."""
    if None in (period, omega_deg, t_periastron, toi_t0_btjd, toi_period):
        return None
    t_conj = REF_BTJD_DR4 + t_periastron + conj_phase_behind(e or 0.0, omega_deg) * period
    n = round((t_conj - toi_t0_btjd) / toi_period)
    return (t_conj - (toi_t0_btjd + n * toi_period)) / period


def disp_open(d):
    return (d or "").strip().upper() in OPEN_DISPS


def shuffle_null(toi_periods, orb_periods, n=N_SHUFFLE, seed=20261202):
    """Mean number of period matches when TOI periods are shuffled among the TOI-orbit pairs."""
    rng = random.Random(seed)
    tp = list(toi_periods)
    tot = 0
    for _ in range(n):
        rng.shuffle(tp)
        tot += sum(1 for a, b in zip(tp, orb_periods) if match_ratio(a, b) is not None)
    return tot / float(n)


def grade(matches, null_mean, controls, toi2836="2836.01"):
    out = {}
    open_m = [m for m in matches if disp_open(m["tfopwg_disp"]) and m["m2_mjup"] is not None]
    n_star = sum(1 for m in open_m if m["m2_mjup"] >= STAR_MIN_MJUP)
    frac = n_star / len(open_m) if open_m else None
    out["P2"] = {"n_open": len(open_m), "n_star": n_star, "fraction": frac,
                 "verdict": "not gradable" if frac is None else ("PASS" if frac >= 0.70 else "FAIL")}
    bd = [m["toi"] for m in open_m if BD_MIN_MJUP <= m["m2_mjup"] < STAR_MIN_MJUP and str(m["toi"]) != toi2836]
    out["P3"] = {"open_bd_tois": bd, "verdict": "PASS" if bd else "FAIL"}
    nm = len(matches)
    out["P4"] = {"observed": nm, "null_mean": null_mean,
                 "verdict": "not gradable" if nm == 0 else ("PASS" if null_mean < 0.01 * nm else "FAIL")}
    ok = [c for c in controls if c.get("within_3sigma") is not None]
    if len(ok) < 3:
        out["P5"] = {"n": len(ok), "verdict": "not gradable"}
    else:
        f = sum(1 for c in ok if c["within_3sigma"]) / float(len(ok))
        out["P5"] = {"n": len(ok), "fraction": f, "verdict": "PASS" if f >= 0.80 else "FAIL"}
    return out


# ---------------------------------------------------------------- data access (network; not unit-tested)
def http_get(url, timeout=300):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def csv_rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def load_tois():
    try:
        url = ARCHIVE_TAP + "?" + urllib.parse.urlencode({"query": TOI_QUERY, "format": "csv"})
        rows = csv_rows(http_get(url))
        out = []
        for d in rows:
            out.append({"toi": d.get("toi", "").strip(), "tic": d.get("tid", "").strip(),
                        "tfopwg_disp": (d.get("tfopwg_disp") or "").strip(),
                        "ra": fnum(d.get("ra")), "dec": fnum(d.get("dec")), "period": fnum(d.get("pl_orbper")),
                        "t0_bjd": fnum(d.get("pl_tranmid")), "rp_re": fnum(d.get("pl_rade")),
                        "tmag": fnum(d.get("st_tmag")), "rstar": fnum(d.get("st_rad")), "logg": fnum(d.get("st_logg")),
                        "teff": fnum(d.get("st_teff"))})
        if len(out) > 1000:
            return out, "NASA Exoplanet Archive toi"
    except Exception as exc:  # noqa: BLE001
        print("archive TOI fetch failed:", exc, file=sys.stderr)
    rows = csv_rows(http_get(EXOFOP_TOI))

    def col(d, *names):
        for n in names:
            for k in d:
                if k.strip().lower().startswith(n.lower()):
                    return d[k]
        return None
    out = []
    for d in rows:
        out.append({"toi": (col(d, "TOI") or "").strip(), "tic": (col(d, "TIC ID") or "").strip(),
                    "tfopwg_disp": (col(d, "TFOPWG Disposition") or "").strip(),
                    "ra": sexa_to_deg(col(d, "RA"), True), "dec": sexa_to_deg(col(d, "Dec"), False),
                    "period": fnum(col(d, "Period (days)")), "t0_bjd": fnum(col(d, "Epoch (BJD)")),
                    "rp_re": fnum(col(d, "Planet Radius (R_Earth)")), "tmag": fnum(col(d, "TESS Mag")),
                    "rstar": fnum(col(d, "Stellar Radius (R_Sun)")), "logg": fnum(col(d, "Stellar log(g)")),
                    "teff": fnum(col(d, "Stellar Eff Temp"))})
    return out, "ExoFOP TOI CSV"


def load_known():
    url = ARCHIVE_TAP + "?" + urllib.parse.urlencode({"query": KNOWN_QUERY, "format": "csv"})
    known = {}
    for d in csv_rows(http_get(url)):
        tic = (d.get("tic_id") or "").replace("TIC", "").strip()
        m = fnum(d.get("pl_bmassj"))
        if tic and m is not None:
            known.setdefault(tic, []).append({"pl_name": d.get("pl_name"), "m": m,
                                              "e1": fnum(d.get("pl_bmassjerr1")), "e2": fnum(d.get("pl_bmassjerr2")),
                                              "p": fnum(d.get("pl_orbper"))})
    return known


GAIA_SELECT = ("SELECT t.toi AS toi, g.phot_g_mean_mag AS g_mag, "
               "DISTANCE(POINT('ICRS', g.ra, g.dec), POINT('ICRS', t.ra, t.dec)) * 3600.0 AS dist_arcsec, o.* "
               "FROM {src} JOIN gaiadr4.gaia_source AS g "
               "ON 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', t.ra, t.dec, {r})) "
               "JOIN gaiadr4.nss_two_body_orbit AS o ON o.source_id = g.source_id "
               "WHERE o.semi_amplitude_primary IS NOT NULL")


def gaia_matches_upload(tois, chunk=1000):
    import pyvo  # noqa: WPS433
    from astropy.table import Table  # noqa: WPS433
    svc = pyvo.dal.TAPService(ARI_TAP)
    rows = []
    r_deg = MATCH_RADIUS_ARCSEC / 3600.0
    good = [t for t in tois if t["ra"] is not None and t["dec"] is not None]
    for i in range(0, len(good), chunk):
        part = good[i:i + chunk]
        tab = Table({"toi": [str(t["toi"]) for t in part], "ra": [t["ra"] for t in part],
                     "dec": [t["dec"] for t in part]})
        q = GAIA_SELECT.format(src="TAP_UPLOAD.tois AS t", r=r_deg)
        for attempt in range(4):
            try:
                res = svc.run_async(q, uploads={"tois": tab}, maxrec=1000000)
                break
            except Exception as exc:  # noqa: BLE001
                print("upload chunk", i, "attempt", attempt, "failed:", exc, file=sys.stderr)
                time.sleep(30 * (attempt + 1))
        else:
            raise RuntimeError("upload crossmatch failed at chunk %d" % i)
        import numpy as np  # noqa: WPS433
        t = res.to_table()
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
        print("chunk", i, "->", len(rows), "rows", file=sys.stderr)
    return rows


def gaia_matches_cones(tois):
    rows = []
    r_deg = MATCH_RADIUS_ARCSEC / 3600.0
    for k, t in enumerate(tois):
        if t["ra"] is None or t["dec"] is None:
            continue
        q = ("SELECT '%s' AS toi, g.phot_g_mean_mag AS g_mag, "
             "DISTANCE(POINT('ICRS', g.ra, g.dec), POINT('ICRS', %.8f, %.8f)) * 3600.0 AS dist_arcsec, o.* "
             "FROM gaiadr4.gaia_source AS g JOIN gaiadr4.nss_two_body_orbit AS o ON o.source_id = g.source_id "
             "WHERE 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', %.8f, %.8f, %.6f)) "
             "AND o.semi_amplitude_primary IS NOT NULL") % (t["toi"], t["ra"], t["dec"], t["ra"], t["dec"], r_deg)
        url = ARI_TAP + "/sync?" + urllib.parse.urlencode({"LANG": "ADQL", "FORMAT": "csv", "REQUEST": "doQuery",
                                                           "QUERY": q})
        for attempt in range(3):
            try:
                rows.extend(csv_rows(http_get(url, timeout=120)))
                break
            except Exception as exc:  # noqa: BLE001
                print("cone", t["toi"], "attempt", attempt, exc, file=sys.stderr)
                time.sleep(5 * (attempt + 1))
        if k % 500 == 0:
            print("cones", k, len(rows), file=sys.stderr)
    return rows


# ---------------------------------------------------------------- analysis
def build(tois, grows, known):
    by_toi = {str(t["toi"]): t for t in tois}
    pairs, matches, controls = [], [], []
    for g in grows:
        t = by_toi.get(str(g.get("toi")).strip())
        if t is None:
            continue
        P = fnum(g.get("period"))
        K = fnum(g.get("semi_amplitude_primary"))
        e = fnum(g.get("eccentricity")) or 0.0
        ratio = match_ratio(t["period"], P)
        mh = host_mass(t["logg"], t["rstar"])
        rec = {"toi": t["toi"], "tic": t["tic"], "tfopwg_disp": t["tfopwg_disp"], "source_id": g.get("source_id"),
               "dist_arcsec": fnum(g.get("dist_arcsec")), "g_mag": fnum(g.get("g_mag")), "tmag": t["tmag"],
               "solution_type": g.get("solution_type"), "toi_period": t["period"], "orbit_period": P,
               "orbit_period_error": fnum(g.get("period_error")), "K_kms": K,
               "K_error_kms": fnum(g.get("semi_amplitude_primary_error")), "e": e,
               "significance": fnum(g.get("significance")), "ratio": ratio, "host_mass": mh,
               "host_mass_from": "logg+radius" if mh is not None else "assumed 1.0", "m2_mjup": None,
               "m2_err_mjup": None, "class": "unknown", "conj_minus_transit_orbits": None}
        pairs.append(rec)
        if ratio is None or K is None or P is None:
            continue
        m_use = mh if mh is not None else 1.0
        # the velocity orbit is the true orbital motion, so its own period enters the mass (also for 2:1 / 1:2)
        rec["m2_mjup"] = companion_mass_mjup(K, P, m_use, e)
        if rec["K_error_kms"]:
            rec["m2_err_mjup"] = companion_mass_mjup(K + rec["K_error_kms"], P, m_use, e) - rec["m2_mjup"]
        rec["class"] = classify(rec["m2_mjup"])
        if ratio == 1.0 and t["t0_bjd"]:
            rec["conj_minus_transit_orbits"] = conj_minus_transit_orbits(
                P, e, fnum(g.get("arg_periastron")), fnum(g.get("t_periastron")), t["t0_bjd"] - 2457000.0, t["period"])
        matches.append(rec)
        kn = known.get(str(t["tic"]).strip())
        if kn and (t["tfopwg_disp"] or "").upper() in ("CP", "KP"):
            best = min(kn, key=lambda x: abs((x["p"] or 0) - t["period"]))
            if best["p"] and abs(best["p"] - t["period"]) / t["period"] < 0.01:
                lit_err = max(abs(best["e1"] or 0), abs(best["e2"] or 0))
                sig = math.hypot(rec["m2_err_mjup"] or 0.0, lit_err)
                controls.append({"toi": t["toi"], "pl_name": best["pl_name"], "gaia_m2_mjup": rec["m2_mjup"],
                                 "gaia_m2_err_mjup": rec["m2_err_mjup"], "lit_m2_mjup": best["m"], "lit_err": lit_err,
                                 "within_3sigma": (abs(rec["m2_mjup"] - best["m"]) <= 3 * sig) if sig > 0 else None})
    null_mean = shuffle_null([p["toi_period"] for p in pairs], [p["orbit_period"] for p in pairs])
    return pairs, matches, controls, null_mean


def write_csv(path, rows):
    if not rows:
        open(path, "w").close()
        return
    keys = list(rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--max-tois", type=int, default=0, help="debug: limit the number of TOIs")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    tois, toi_src = load_tois()
    if a.max_tois:
        tois = tois[:a.max_tois]
    print("TOIs:", len(tois), "from", toi_src, file=sys.stderr)
    try:
        known = load_known()
    except Exception as exc:  # noqa: BLE001
        print("known-planet fetch failed:", exc, file=sys.stderr)
        known = {}
    method = "ARI TAP upload"
    try:
        grows = gaia_matches_upload(tois)
    except Exception as exc:  # noqa: BLE001
        print("upload method failed, falling back to cones:", exc, file=sys.stderr)
        method = "ARI TAP cone per TOI"
        grows = gaia_matches_cones(tois)
    pairs, matches, controls, null_mean = build(tois, grows, known)
    write_csv(os.path.join(a.out_dir, "toi_dr4_pairs.csv"), pairs)
    write_csv(os.path.join(a.out_dir, "toi_dr4_period_matches.csv"), matches)
    write_csv(os.path.join(a.out_dir, "toi_dr4_controls.csv"), controls)
    counts = {}
    for m in matches:
        counts[m["class"]] = counts.get(m["class"], 0) + 1
    doc = {"version": VERSION, "toi_source": toi_src, "gaia_method": method, "n_tois": len(tois),
           "n_gaia_rows": len(grows), "n_pairs": len(pairs), "n_period_matches": len(matches),
           "class_counts": counts, "null_mean_matches": null_mean, "n_controls": len(controls),
           "predictions": PREDICTIONS, "grades": grade(matches, null_mean, controls),
           "open_substellar": [m for m in matches if disp_open(m["tfopwg_disp"]) and m["m2_mjup"] is not None
                               and m["m2_mjup"] < STAR_MIN_MJUP]}
    with open(os.path.join(a.out_dir, "toi_dr4_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    print(json.dumps({k: doc[k] for k in ("n_tois", "n_pairs", "n_period_matches", "class_counts", "null_mean_matches")},
                     default=str))
    print(json.dumps(doc["grades"], default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
