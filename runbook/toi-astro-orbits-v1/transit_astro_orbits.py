# transit_astro_orbits.py - do Gaia DR4 astrometric orbits found at a TESS transit period lie edge-on?
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Pre-registered 14 Dec 2026 before any TOI was matched to a Gaia DR4 astrometric orbit by this code:
findings/2026-12-14-toi-astro-orbits-prereg.md.

A companion that transits its star must orbit almost edge-on (inclination near 90 degrees). Gaia DR4 publishes
astrometric orbits (the star's own wobble on the sky) with an inclination for about 96,000 stars at periods of
0.5-100 days. If Gaia's astrometric orbit of a TESS candidate's star has the TESS period, it should be the transiting
companion's orbit, and its inclination should be near 90 degrees. Among all those DR4 orbits only 17.7% have
|cos i| < 0.2 (16,986 of 95,943 'Orbital' solutions, counted with the Gaia archive on 14 Dec 2026).

  sample   every row of the NASA Exoplanet Archive `toi` table except TFOPWG disposition FA, with RA, Dec and P > 0.
  star     brightest gaiadr4.gaia_source within 5 arcsec with |G - Tmag| < 2 (cones 20 per ADQL query).
  orbit    every gaiadr4.nss_two_body_orbit row of that star with a non-null inclination (astrometric solutions);
           per star one: Orbital > AstroSpectroSB1 > OrbitalAlternative > others, then highest significance.
  match    orbit period within 1% of f * P_TESS, f in (1, 2, 0.5)   (2: eclipsing binaries found at half period).
  null     the same with P_TESS multiplied by 0.7373, 1.2913, 1.6180.
  one per star (the lowest TOI number that matches).

Predictions (graded by grade()):
  M1  real matches >= 10 and >= 5 x the mean null matches per factor.
  G1  among real matches, fraction with |cos i| < 0.2 >= 0.5 AND binomial P(X >= k | n, 0.17704) < 1e-3 (n >= 10).
  G2  null matches: binomial P(X >= k | n, 0.17704) >= 0.01 (no excess), graded only if n >= 5.
Exploratory: |cos i| by disposition; dark-companion mass m2 from a0, parallax, P and a host mass (TOI logg/R rule,
else gaiadr4.nss_masses m1); Gaia's own K1A0 validation (m2_dark, p_dark, c_bright, strict, gold, candidate id);
open TOIs (PC/APC) with m2 13-120 MJup listed as transiting brown-dwarf / boundary candidates for hand vetting.

    python transit_astro_orbits.py --out-dir /out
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

VERSION = "0.1.0"
ARCH_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
UA = {"User-Agent": "gaia-orbit-transits/0.1 (research script; Munim, Inc.)"}

CONE_ARCSEC = 5.0
DMAG_MAX = 2.0
BATCH = 20
ID_BATCH = 100
P_TOL = 0.01
FACTORS = (1.0, 2.0, 0.5)
NULL_FACTORS = (0.7373, 1.2913, 1.6180)
COS_EDGE = 0.2
P0_CONTROL = 16986.0 / 95943.0          # Orbital, 0.5 <= P <= 100 d, 78.463 <= i <= 101.537, Gaia archive 14 Dec 2026
M1_MIN_N, M1_RATIO = 10, 5.0
G1_MIN_N, G1_MIN_FRAC, G1_P = 10, 0.5, 1e-3
G2_MIN_N, G2_P = 5, 0.01
BD_LO, BD_HI = 13.0, 120.0
MSUN_MJUP = 1047.57
TYPE_RANK = {"Orbital": 0, "AstroSpectroSB1": 1, "OrbitalAlternative": 2}
OPEN = ("PC", "APC")
ABORT_AFTER = 5

TOI_Q = ("select toi,tid,tfopwg_disp,ra,dec,st_tmag,pl_orbper,pl_tranmid,pl_trandep,pl_trandurh,pl_rade,st_rad,"
         "st_logg,st_teff from toi")
CONE_COLS = ("source_id", "ra", "dec", "phot_g_mean_mag", "parallax", "ruwe")
CIRCLE = "1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.7f},{dec:.7f},{r:.7f}))"
NSS_Q = ("SELECT source_id,solution_type,period,period_error,eccentricity,eccentricity_error,inclination,"
         "inclination_error,semi_major_axis,semi_major_axis_error,significance,parallax,semi_amplitude_primary,"
         "t_periastron,arg_periastron FROM gaiadr4.nss_two_body_orbit WHERE source_id IN ({ids})")
VAL_Q = ("SELECT source_id,solution_type,strict_sample,gold_sample,gaia_candidate_id,p_dark,c_bright,m2_dark,"
         "m1_g_rp_eem FROM gaiadr4.nss_orbital_alternative_validation_criteria_k1_a0 WHERE source_id IN ({ids})")
MASS_Q = "SELECT source_id,m1,m1_lower,m1_upper FROM gaiadr4.nss_masses WHERE source_id IN ({ids})"


# ------------------------------------------------------------------ pure functions (tested)
def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def angsep_arcsec(ra1, de1, ra2, de2):
    r = math.pi / 180.0
    s = (math.sin((de2 - de1) * r / 2.0) ** 2 +
         math.cos(de1 * r) * math.cos(de2 * r) * math.sin((ra2 - ra1) * r / 2.0) ** 2)
    return 2.0 * math.asin(min(1.0, math.sqrt(s))) / r * 3600.0


def host_mass(logg, rstar):
    if logg is None or rstar is None:
        return None
    m = 10.0 ** (logg - 4.438) * rstar * rstar
    return m if 0.1 <= m <= 5.0 else None


def norm_toi(d):
    return {"toi": d.get("toi"), "tic": d.get("tid"), "disp": (d.get("tfopwg_disp") or "").strip(),
            "ra": fnum(d.get("ra")), "dec": fnum(d.get("dec")), "tmag": fnum(d.get("st_tmag")),
            "P": fnum(d.get("pl_orbper")), "t0_bjd": fnum(d.get("pl_tranmid")), "depth_ppm": fnum(d.get("pl_trandep")),
            "dur_h": fnum(d.get("pl_trandurh")), "rade": fnum(d.get("pl_rade")), "st_rad": fnum(d.get("st_rad")),
            "st_logg": fnum(d.get("st_logg")), "st_teff": fnum(d.get("st_teff"))}


def keep_toi(r):
    return r["disp"] != "FA" and None not in (r["ra"], r["dec"], r["P"]) and r["P"] > 0


def batch_query(targets):
    r = CONE_ARCSEC / 3600.0
    where = " OR ".join(CIRCLE.format(ra=t["ra"], dec=t["dec"], r=r) for t in targets)
    return "SELECT " + ",".join(CONE_COLS) + " FROM gaiadr4.gaia_source WHERE " + where


def assign(targets, rows):
    out = []
    for t in targets:
        mine = []
        for g in rows:
            ra, dec = fnum(g.get("ra")), fnum(g.get("dec"))
            if ra is None or dec is None or abs(dec - t["dec"]) * 3600.0 > CONE_ARCSEC + 1.0:
                continue
            d = angsep_arcsec(t["ra"], t["dec"], ra, dec)
            if d <= CONE_ARCSEC:
                h = dict(g)
                h["dist"] = "%.4f" % d
                mine.append(h)
        out.append(mine)
    return out


def pick_gaia(rows, mag):
    ok = []
    for d in rows:
        g = fnum(d.get("phot_g_mean_mag"))
        if g is None or mag is None:
            continue
        if abs(g - mag) < DMAG_MAX:
            ok.append((g, d))
    if not ok:
        return None
    ok.sort(key=lambda x: x[0])
    return ok[0][1]


def is_astrometric(o):
    return fnum(o.get("inclination")) is not None and fnum(o.get("period")) is not None


def choose_solution(orbits):
    """One astrometric orbit per star: type rank, then highest significance."""
    a = [o for o in orbits if is_astrometric(o)]
    if not a:
        return None
    a.sort(key=lambda o: (TYPE_RANK.get((o.get("solution_type") or "").strip(), 9),
                          -(fnum(o.get("significance")) or 0.0)))
    return a[0]


def period_factor(p_orb, p, factors=FACTORS, tol=P_TOL):
    """The first factor f with |p_orb - f p| <= tol f p, else None."""
    if p_orb is None or not p or p <= 0:
        return None
    for f in factors:
        if abs(p_orb - f * p) <= tol * f * p:
            return f
    return None


def abs_cos_i(i_deg):
    return abs(math.cos(math.radians(i_deg)))


def m2_dark_mjup(a0_mas, plx_mas, p_days, m1_msun):
    """Companion mass (MJup) for a dark companion: a_star^3 / P^2 = M2^3 / (M1 + M2)^2 (AU, yr, Msun)."""
    if None in (a0_mas, plx_mas, p_days, m1_msun) or a0_mas <= 0 or plx_mas <= 0 or p_days <= 0 or m1_msun <= 0:
        return None
    a_au = a0_mas / plx_mas
    target = a_au ** 3 / (p_days / 365.25) ** 2
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if mid ** 3 / (m1_msun + mid) ** 2 < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi) * MSUN_MJUP


def binom_tail(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p)."""
    if n <= 0:
        return 1.0
    k = max(0, k)
    return min(1.0, sum(math.comb(n, j) * p ** j * (1.0 - p) ** (n - j) for j in range(k, n + 1)))


def match_rows(tois, orbit_of, factor_set):
    """One match per star. tois: rows with 'source_id'; orbit_of: {sid: chosen orbit}."""
    seen, out = set(), []
    for r in tois:
        sid = r.get("source_id")
        o = orbit_of.get(sid) if sid else None
        if o is None or sid in seen:
            continue
        f = period_factor(fnum(o.get("period")), r["P"], factor_set)
        if f is None:
            continue
        seen.add(sid)
        out.append((r, o, f))
    return out


def edge_stats(matches):
    n = len(matches)
    k = sum(1 for _, o, _ in matches if abs_cos_i(fnum(o["inclination"])) < COS_EDGE)
    return {"n": n, "edge_on": k, "fraction": (k / n) if n else None,
            "binom_p": binom_tail(k, n, P0_CONTROL) if n else None}


def grade(real, nulls):
    g = {}
    nmean = sum(len(m) for m in nulls) / float(len(nulls)) if nulls else 0.0
    ok = len(real) >= M1_MIN_N and len(real) >= M1_RATIO * nmean
    g["M1"] = {"real": len(real), "null_per_factor": [len(m) for m in nulls], "null_mean": nmean,
               "verdict": "PASS" if ok else "FAIL"}
    s = edge_stats(real)
    if s["n"] < G1_MIN_N:
        v = "not gradable"
    else:
        v = "PASS" if (s["fraction"] >= G1_MIN_FRAC and s["binom_p"] < G1_P) else "FAIL"
    g["G1"] = dict(s, p0=P0_CONTROL, verdict=v)
    allnull = [x for m in nulls for x in m]
    s2 = edge_stats(allnull)
    g["G2"] = dict(s2, verdict="not gradable" if s2["n"] < G2_MIN_N else
                   ("PASS" if s2["binom_p"] >= G2_P else "FAIL"))
    return g


def by_disposition(real):
    t = {}
    for r, o, _ in real:
        d = r["disp"] or "none"
        n, k = t.get(d, (0, 0))
        t[d] = (n + 1, k + (1 if abs_cos_i(fnum(o["inclination"])) < COS_EDGE else 0))
    return {d: {"n": n, "edge_on": k} for d, (n, k) in sorted(t.items())}


# ------------------------------------------------------------------ network
def http_text(url, tries=4, timeout=120):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace"), None
        except Exception as exc:  # noqa: BLE001
            last = str(exc)[:200]
            time.sleep(15 * (i + 1))
    return None, last


def gaia_rows(q, log, what):
    txt, err = http_text(GAIA_TAP + "?" + urllib.parse.urlencode(
        {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}))
    if txt is None or not txt.startswith("source_id"):
        log.append("%s failed: %s" % (what, err or (txt or "")[:300]))
        return None
    time.sleep(0.3)
    return list(csv.DictReader(io.StringIO(txt)))


def cached_rows(path, fetch):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    rows = fetch()
    if rows is None:
        return None
    with open(path, "w", encoding="utf-8", newline="") as fh:
        if rows:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        else:
            fh.write("source_id\n")
    return rows


def fetch_by_ids(sids, q, tag, ddir, log):
    out, failed = {}, 0
    sids = sorted(set(s for s in sids if s))
    for i in range(0, len(sids), ID_BATCH):
        part = sids[i:i + ID_BATCH]
        p = os.path.join(ddir, "%s_%d_%s.csv" % (tag, i // ID_BATCH, part[0]))
        rows = cached_rows(p, lambda: gaia_rows(q.format(ids=",".join(part)), log, "%s batch %d" % (tag, i // ID_BATCH)))
        if rows is None:
            failed += 1
            continue
        for o in rows:
            s = (o.get("source_id") or "").strip()
            if s:
                out.setdefault(s, []).append(o)
    return out, failed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--limit", type=int, default=0, help="debug only")
    a = ap.parse_args(argv)
    cdir, ndir = os.path.join(a.out_dir, "cones"), os.path.join(a.out_dir, "ids")
    for d in (a.out_dir, cdir, ndir):
        os.makedirs(d, exist_ok=True)
    log = []
    tp = os.path.join(a.out_dir, "toi_table.csv")
    if os.path.exists(tp):
        with open(tp, encoding="utf-8") as fh:
            txt = fh.read()
    else:
        txt, err = http_text(ARCH_TAP + "?" + urllib.parse.urlencode({"query": TOI_Q, "format": "csv"}))
        if txt is None:
            print("no TOI table: %s" % err, flush=True)
            return 2
        with open(tp, "w", encoding="utf-8") as fh:
            fh.write(txt)
    rows = [norm_toi(d) for d in csv.DictReader(io.StringIO(txt))]
    tois = [r for r in rows if keep_toi(r)]
    tois.sort(key=lambda r: fnum(r["toi"]) or 0.0)
    if a.limit:
        tois = tois[:a.limit]
    print("TOI rows %d, kept %d (FA or missing removed)" % (len(rows), len(tois)), flush=True)
    t0 = time.time()
    tried = ok = 0
    for i in range(0, len(tois), BATCH):
        part = tois[i:i + BATCH]
        p = os.path.join(cdir, "batch_%05d.csv" % (i // BATCH))
        got = cached_rows(p, lambda: gaia_rows(batch_query(part), log, "cone batch %d" % (i // BATCH)))
        tried += 1
        if got is None:
            if ok == 0 and tried >= ABORT_AFTER:
                print("ABORT: first %d cone batches failed: %s" % (tried, log[-3:]), flush=True)
                return 3
            continue
        ok += 1
        for t, mine in zip(part, assign(part, got)):
            best = pick_gaia(mine, t["tmag"])
            if best is not None:
                t["source_id"] = (best.get("source_id") or "").strip()
                t["G"] = fnum(best.get("phot_g_mean_mag"))
                t["plx"] = fnum(best.get("parallax"))
                t["ruwe"] = fnum(best.get("ruwe"))
                t["dist"] = fnum(best.get("dist"))
        if tried % 25 == 0:
            print("cone batches %d (%d ok) of %d, %.0f min" % (tried, ok, (len(tois) + BATCH - 1) // BATCH,
                                                                (time.time() - t0) / 60.0), flush=True)
    sids = [t.get("source_id") for t in tois if t.get("source_id")]
    print("cones done: %d batches, %d ok; stars matched %d" % (tried, ok, len(sids)), flush=True)
    nss, nf = fetch_by_ids(sids, NSS_Q, "nss", ndir, log)
    print("nss: stars with any orbit %d, failed batches %d" % (len(nss), nf), flush=True)
    orbit_of = {}
    for s, lst in nss.items():
        o = choose_solution(lst)
        if o is not None:
            orbit_of[s] = o
    real = match_rows(tois, orbit_of, FACTORS)
    nulls = [match_rows(tois, orbit_of, tuple(fac * f for f in FACTORS)) for fac in NULL_FACTORS]
    msids = sorted(set(r["source_id"] for r, _, _ in real) | set(r["source_id"] for m in nulls for r, _, _ in m))
    val, _ = fetch_by_ids(msids, VAL_Q, "val", ndir, log)
    mas, _ = fetch_by_ids(msids, MASS_Q, "mass", ndir, log)
    grades = grade(real, nulls)
    grades["E_by_disposition"] = by_disposition(real)
    out_rows, cands = [], []
    for kind, lst in [("real", real)] + [("null_%.4f" % NULL_FACTORS[j], m) for j, m in enumerate(nulls)]:
        for r, o, f in lst:
            s = r["source_id"]
            v = (val.get(s) or [{}])[0]
            m1g = fnum((mas.get(s) or [{}])[0].get("m1"))
            mh = host_mass(r["st_logg"], r["st_rad"])
            m1 = mh if mh else m1g
            a0, plx = fnum(o.get("semi_major_axis")), fnum(o.get("parallax")) or r.get("plx")
            m2 = m2_dark_mjup(a0, plx, fnum(o.get("period")), m1)
            inc = fnum(o.get("inclination"))
            row = {"kind": kind, "toi": r["toi"], "tic": r["tic"], "disp": r["disp"], "source_id": s,
                   "tmag": r["tmag"], "G": r.get("G"), "ruwe": r.get("ruwe"), "P_tess": r["P"], "factor": f,
                   "solution_type": o.get("solution_type"), "P_orb": fnum(o.get("period")),
                   "P_orb_err": fnum(o.get("period_error")), "inclination": inc,
                   "inclination_error": fnum(o.get("inclination_error")), "abs_cos_i": abs_cos_i(inc),
                   "edge_on": abs_cos_i(inc) < COS_EDGE, "e": fnum(o.get("eccentricity")),
                   "a0_mas": a0, "a0_err_mas": fnum(o.get("semi_major_axis_error")), "parallax": plx,
                   "significance": fnum(o.get("significance")), "K_kms": fnum(o.get("semi_amplitude_primary")),
                   "m1": m1, "m1_source": "toi logg/R" if mh else ("nss_masses" if m1g else None),
                   "m2_dark_mjup": m2, "rade": r["rade"], "depth_ppm": r["depth_ppm"], "dur_h": r["dur_h"],
                   "gaia_m2_dark": fnum(v.get("m2_dark")), "gaia_p_dark": fnum(v.get("p_dark")),
                   "gaia_c_bright": fnum(v.get("c_bright")), "gaia_strict": v.get("strict_sample"),
                   "gaia_gold": v.get("gold_sample"), "gaia_candidate_id": v.get("gaia_candidate_id")}
            out_rows.append(row)
            if kind == "real" and r["disp"] in OPEN and m2 is not None and BD_LO <= m2 < BD_HI:
                cands.append([r["toi"], r["tic"], s, round(m2, 1), round(inc, 1), r["P"]])
    grades["E_open_m2_13_120"] = cands
    cols = list(out_rows[0].keys()) if out_rows else ["kind"]
    with open(os.path.join(a.out_dir, "toi_astro_matches.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out_rows)
    summary = {"version": VERSION, "n_toi_rows": len(rows), "n_kept": len(tois), "stars_matched": len(sids),
               "stars_with_orbit_rows": len(nss), "stars_with_astrometric_orbit": len(orbit_of),
               "cone_batches": [tried, ok], "nss_failed_batches": nf, "grades": grades,
               "criteria": {"P_TOL": P_TOL, "FACTORS": FACTORS, "NULL_FACTORS": NULL_FACTORS, "COS_EDGE": COS_EDGE,
                            "P0_CONTROL": P0_CONTROL, "M1": [M1_MIN_N, M1_RATIO], "G1": [G1_MIN_N, G1_MIN_FRAC, G1_P],
                            "G2": [G2_MIN_N, G2_P]}, "log": log[-50:]}
    with open(os.path.join(a.out_dir, "toi_astro_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, default=str)
    print(json.dumps({k: (v if k != "E_open_m2_13_120" else len(v)) for k, v in grades.items()}, default=str),
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
