# dr4_ebd_diag.py - exploratory diagnostics after the graded dr4-eclipsing-bd-v2 run (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert. Standard library only.
"""EXPLORATORY, not pre-registered. Written 4 Dec 2026 after H1-H6 of the frozen search were graded
(findings/2026-12-04-dr4-eclipsing-bd-graded.md). Nothing here changes any grade.

Questions:
 Q1 Why did H3 fail (205/338 = 61% of ratio-1 SB1 x EB pairs have the primary eclipse within 0.05 orbits of the
    primary-behind velocity conjunction; 75% was predicted)? For every pair in the frozen H3 pool, measure the offset
    to the primary-behind conjunction (frozen formula) AND to the opposite conjunction, split by eccentricity.
 Q2 Are Gaia's SB1 eccentricities for these short-period eclipsing binaries real? Gaia's light-curve model places the
    secondary eclipse freely. For an edge-on orbit the secondary eclipse sits (phase_behind(w+180) - phase_behind(w))
    after the primary; compare that spectroscopic prediction with the photometric separation.
 Q3 How many of the 289 substellar-mass EclipsingSpectroSB1 solutions (path A) are on ESA's DR4 known-issue lists
    (686 component swaps, 560 solutions that should have been excluded)?
It re-runs the frozen queries (frozen module 0.1.1 fetched from GitHub with SHA-256) on the ESA archive only and keeps
compressed copies small enough to publish.

    python dr4_ebd_diag.py --out-dir /out
"""
import argparse
import csv
import gzip
import io
import json
import math
import os
import statistics
import time
import urllib.request
import zipfile

import dr4_eclipsing_bd as F

VERSION = "0.1.0"
ISSUE_URLS = {
    "swap": "http://anonftp.cosmos.esa.int/pub/GAIA_PUBLIC_DATA/Gaia_DR4/"
            "gaia-dr4-known-issue-NSSEclipsingSpectroSBxComponentSwap.zip",
    "excluded": "http://anonftp.cosmos.esa.int/pub/GAIA_PUBLIC_DATA/Gaia_DR4/"
                "gaia-dr4-known-issue-NSSEclipsingSpectroSBxExcludedSrcs.zip",
}
E_BINS = ((0.0, 0.05), (0.05, 0.2), (0.2, 1.0))


# ---------------------------------------------------------------- pure functions (tested)
def conj_phase(e, omega_deg, opposite=False):
    """Orbit fraction after periastron of the primary-behind conjunction, or of the opposite one."""
    w = (omega_deg or 0.0) + (180.0 if opposite else 0.0)
    return F.phase_behind(e, w)


def offsets(row):
    """(offset to primary-behind conjunction, offset to opposite conjunction), in orbits, ratio 1 only."""
    P, tp, f = F.fnum(row.get("period")), F.fnum(row.get("t_periastron")), F.fnum(row.get("frequency"))
    te = F.eclipse_time_gaia(row)
    if None in (P, tp, te) or not f:
        return None, None
    e, w = F.fnum(row.get("eccentricity")), F.fnum(row.get("arg_periastron"))
    out = []
    for opp in (False, True):
        tc = F.GAIA_T_REF_EPOCH + tp + conj_phase(e, w, opp) * P
        out.append(F.wrap((te - tc) / P))
    return out[0], out[1]


def spec_sep(e, omega_deg):
    """Spectroscopic prediction of |(secondary - primary eclipse phase) - 0.5| for an edge-on orbit."""
    d = (conj_phase(e, omega_deg, True) - conj_phase(e, omega_deg, False)) % 1.0
    return abs(d - 0.5)


def phot_sep(row):
    """Gaia photometry: |(derived secondary - derived primary eclipse phase) mod 1 - 0.5|, or None."""
    p1, p2 = F.fnum(row.get("derived_primary_ecl_phase")), F.fnum(row.get("derived_secondary_ecl_phase"))
    if p1 is None or p2 is None:
        return None
    return abs(((p2 - p1) % 1.0) - 0.5)


def e_bin(e):
    e = e or 0.0
    for lo, hi in E_BINS:
        if lo <= e < hi:
            return "%.2f-%.2f" % (lo, hi)
    return "%.2f-%.2f" % E_BINS[-1]


def summarise(recs):
    """Per eccentricity bin: counts near each conjunction and the photometric/spectroscopic secondary test."""
    out = {}
    for lo, hi in E_BINS:
        key = "%.2f-%.2f" % (lo, hi)
        rs = [r for r in recs if r["e_bin"] == key]
        near1 = sum(1 for r in rs if abs(r["off_primary"]) <= F.CONJ_TOL)
        near2 = sum(1 for r in rs if abs(r["off_opposite"]) <= F.CONJ_TOL and abs(r["off_primary"]) > F.CONJ_TOL)
        both = [r for r in rs if r["phot_sep"] is not None]
        circ_phot_ecc_spec = sum(1 for r in both if r["phot_sep"] <= 0.01 and r["spec_sep"] >= 0.05)
        agree = sum(1 for r in both if abs(r["phot_sep"] - r["spec_sep"]) <= 0.02)
        out[key] = {
            "n": len(rs), "near_primary_behind": near1, "near_opposite_only": near2,
            "near_neither": len(rs) - near1 - near2,
            "n_with_secondary_phase": len(both),
            "median_phot_sep": statistics.median([r["phot_sep"] for r in both]) if both else None,
            "median_spec_sep": statistics.median([r["spec_sep"] for r in both]) if both else None,
            "phot_circular_but_spec_eccentric": circ_phot_ecc_spec,
            "phot_spec_agree_0.02": agree,
        }
    return out


def ids_from_text(txt):
    """Gaia source_ids (17-19 digit integers) found in a CSV text, first column preferred."""
    ids = set()
    for line in txt.splitlines():
        for tok in line.replace(";", ",").split(","):
            t = tok.strip().strip('"')
            if t.isdigit() and 15 <= len(t) <= 20:
                ids.add(t)
                break
    return ids


# ---------------------------------------------------------------- network (not unit-tested)
def esa_sync(adql, log, tries=4):
    for i in range(tries):
        try:
            txt = F.tap_sync(F.ESA_TAP, adql)
            rows = list(csv.DictReader(io.StringIO(txt)))
            if rows and "source_id" not in rows[0]:
                raise RuntimeError("unexpected reply: " + txt[:300])
            log.append("ESA sync ok rows=%d" % len(rows))
            return rows
        except Exception as exc:  # noqa: BLE001
            log.append("ESA sync attempt %d failed: %s" % (i, str(exc)[:300]))
            time.sleep(60 * (i + 1))
    raise RuntimeError("ESA sync failed")


def fetch_issue(url, log):
    for u in (url, url.replace("http://", "https://")):
        for i in range(3):
            try:
                req = urllib.request.Request(u, headers=F.UA)
                with urllib.request.urlopen(req, timeout=300) as r:
                    raw = r.read()
                if raw[:2] == b"PK":
                    z = zipfile.ZipFile(io.BytesIO(raw))
                    txt = "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
                else:
                    txt = raw.decode("utf-8", "replace")
                ids = ids_from_text(txt)
                log.append("%s ok ids=%d" % (u, len(ids)))
                return ids
            except Exception as exc:  # noqa: BLE001
                log.append("%s attempt %d: %s" % (u, i, str(exc)[:200]))
                time.sleep(20 * (i + 1))
    return None


def write_gz_csv(path, rows):
    buf = io.StringIO()
    keys = []
    for r in rows:
        for k in r:
            if k not in keys and k != "gates":
                keys.append(k)
    w = csv.DictWriter(buf, fieldnames=keys + (["gates_failed"] if rows and "gates" in rows[0] else []),
                       extrasaction="ignore")
    w.writeheader()
    for r in rows:
        d = dict(r)
        if "gates" in r:
            d["gates_failed"] = ";".join(g for g, ok in r["gates"].items() if not ok)
        w.writerow(d)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())


def dump(path, doc):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    log = []
    doc = {"version": VERSION, "frozen_module": F.VERSION, "exploratory": True, "log": log}
    summary_path = os.path.join(a.out_dir, "dr4_ebd_diag.json")

    # Q3 first (small downloads), written at once so a kill later keeps it.
    issues = {k: fetch_issue(u, log) for k, u in ISSUE_URLS.items()}
    doc["issue_list_sizes"] = {k: (len(v) if v is not None else None) for k, v in issues.items()}
    dump(summary_path, doc)

    rows_a = esa_sync(F.query_a(True), log)
    seen, pairs_a = set(), []
    for r in rows_a:
        if r.get("source_id") in seen:
            continue
        seen.add(r.get("source_id"))
        p = F.evaluate_a(r)
        if p is not None:
            pairs_a.append(p)
    write_gz_csv(os.path.join(a.out_dir, "dr4_ebd_path_a.csv.gz"), pairs_a)
    sub = [p for p in pairs_a if p["class"] in ("brown-dwarf", "planet-mass")]
    q3 = {"n_path_a": len(pairs_a), "n_substellar": len(sub),
          "n_substellar_with_depth": sum(1 for p in sub if p["r2_rsun"] is not None),
          "min_r2_rsun_substellar": min([p["r2_rsun"] for p in sub if p["r2_rsun"] is not None], default=None),
          "n_substellar_lumratio_gt_0.01": sum(1 for p in sub if p["g_luminosity_ratio"] is not None
                                               and p["g_luminosity_ratio"] > F.LUM_RATIO_MAX)}
    for k, ids in issues.items():
        if ids is not None:
            q3["substellar_in_" + k] = sum(1 for p in sub if str(p["source_id"]) in ids)
            q3["all_path_a_in_" + k] = sum(1 for p in pairs_a if str(p["source_id"]) in ids)
            q3["substellar_not_in_any_list"] = sum(
                1 for p in sub if not any(str(p["source_id"]) in (v or set()) for v in issues.values()))
    doc["Q3"] = q3
    dump(summary_path, doc)

    rows_b = esa_sync(F.query_b(True), log)
    seen, joined = set(), []
    for r in rows_b:
        if r.get("solution_type") in F.PATH_B_TYPES and r.get("source_id") not in seen:
            seen.add(r.get("source_id"))
            joined.append(r)
    recs = []
    for r in joined:
        p = F.evaluate_b(r)
        if p is None or p["ratio"] != 1.0:
            continue
        g = p["gates"]
        if not (g["B2_k_significant"] and g["B3_eclipse_in_model"] and p["conj_offset_orbits"] is not None
                and p["conj_offset_err"] is not None and p["conj_offset_err"] <= F.CONJ_ERR_MAX):
            continue
        o1, o2 = offsets(r)
        e, w = F.fnum(r.get("eccentricity")) or 0.0, F.fnum(r.get("arg_periastron"))
        recs.append({"source_id": p["source_id"], "P": p["P_orb"], "e": e, "omega": w, "e_bin": e_bin(e),
                     "K": p["K"], "frozen_offset": p["conj_offset_orbits"], "off_primary": o1, "off_opposite": o2,
                     "offset_err": p["conj_offset_err"], "phot_sep": phot_sep(r), "spec_sep": spec_sep(e, w),
                     "primary_depth": p["primary_depth_mag"], "secondary_depth": p["secondary_depth_mag"],
                     "model_type": p["model_type"]})
    doc["Q1_Q2"] = {"n_pool": len(recs),
                    "n_within_frozen": sum(1 for x in recs if abs(x["frozen_offset"]) <= F.CONJ_TOL),
                    "check_offsets_agree_with_frozen": sum(1 for x in recs if x["off_primary"] is not None
                                                           and abs(x["off_primary"] - x["frozen_offset"]) < 1e-9),
                    "by_eccentricity": summarise([x for x in recs if x["off_primary"] is not None]),
                    "short_period_lt3d_e_ge_0.2": sum(1 for x in recs if x["P"] < 3.0 and x["e"] >= 0.2)}
    with open(os.path.join(a.out_dir, "dr4_ebd_h3_pool.csv"), "w", encoding="utf-8", newline="") as fh:
        if recs:
            w = csv.DictWriter(fh, fieldnames=list(recs[0].keys()))
            w.writeheader()
            w.writerows(recs)
    dump(summary_path, doc)
    print(json.dumps({k: doc[k] for k in ("issue_list_sizes", "Q3", "Q1_Q2") if k in doc}, default=str, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
