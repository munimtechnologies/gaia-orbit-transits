# SPDX-License-Identifier: Apache-2.0
"""pair_grade 0.1.0 - grade the pre-registered TESS test (amendment 1, part A) of the NEOWISE ephemerides of
TYC 3384-347-1 and TYC 1316-1554-1, from vpt_followup's fu_targets_out.csv and fu_summary.json.

gaia-orbit-transits, MV2 of Munim, Inc. Made with AI agents working in his name. Apache-2.0. Stdlib only.

T1: detected (S/N >= 7, label SURVIVES / EB_LIKE / SURVIVES_OTHER_P) at the NEOWISE period or half of it.
T2: TESS eclipse mid-time within 0.03 orbit of the predicted primary or secondary eclipse.
CONFIRMED = controls pass AND T1 AND T2.
"""
import argparse
import csv
import json
import math
import os
import sys

import pair_common as C

VERSION = "0.1.0"
DETECT_LABELS = ("SURVIVES", "EB_LIKE", "SURVIVES_OTHER_P")


def fnum(row, key):
    try:
        v = float(row.get(key, ""))
        return v if math.isfinite(v) else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def grade_star(name, row, controls_label):
    star = C.STARS[name]
    res = {"name": name, "source_id": star["source_id"], "P_neowise": star["P"], "T0_neowise": star["T0"],
           "sec_neowise": star["sec"]}
    if row is None:
        res.update({"verdict": "UNTESTED", "why": "no vpt_followup row"})
        return res
    label = (row.get("label") or "").strip()
    pt, t0, snr = fnum(row, "P_tess"), fnum(row, "t0_btjd"), fnum(row, "snr")
    res.update({"label": label, "flags": row.get("flags", ""), "P_tess": pt, "t0_btjd": t0, "snr": snr,
                "depth": fnum(row, "depth"), "sec_depth": fnum(row, "sec_depth"),
                "depth_odd": fnum(row, "depth_odd"), "depth_even": fnum(row, "depth_even"),
                "oddeven_z": fnum(row, "oddeven_z"), "sectors": row.get("sectors", ""),
                "error": row.get("error", "")})
    if label in ("", "NO_TESS", "ERROR"):
        res["verdict"] = "UNTESTED"
        return res
    factor, rel = None, float("nan")
    if math.isfinite(pt) and pt > 0:
        for f in (1.0, 0.5):
            r = abs(pt / (f * star["P"]) - 1.0)
            if r <= C.TESS_PERIOD_TOL:
                factor, rel = f, r
                break
        if factor is None:
            rel = abs(pt / star["P"] - 1.0)
    t1 = label in DETECT_LABELS and math.isfinite(snr) and snr >= 7.0 and factor is not None
    res.update({"factor": factor, "rel_period_diff": rel, "T1": bool(t1)})
    t2 = False
    if math.isfinite(t0):
        f0 = C.phase(t0, star["T0"], star["P"])
        d_pri, d_sec = C.cdist(f0, 0.0), C.cdist(f0, star["sec"])
        res.update({"t0_phase_neowise": f0, "dist_primary": d_pri, "dist_secondary": d_sec,
                    "matched": "primary" if d_pri <= d_sec else "secondary"})
        g0 = C.phase(t0, star["gaia_T0"], star["gaia_P"])
        res.update({"t0_phase_gaia_reported": g0,
                    "gaia_dist_primary_reported": C.cdist(g0, 0.0),
                    "gaia_dist_secondary_reported": C.cdist(g0, star["gaia_sec"])})
        t2 = t1 and min(d_pri, d_sec) <= C.TESS_T2_TOL
    res["T2"] = bool(t2)
    res["verdict"] = "PASS" if t2 else ("T1_ONLY" if t1 else "NOT_CONFIRMED")
    res["CONFIRMED_TESS"] = bool(controls_label == "CONTROLS_PASS" and t2)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fu", default="/out/fu_targets_out.csv")
    ap.add_argument("--summary", default="/out/fu_summary.json")
    ap.add_argument("--out-dir", default="/out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    rows = {}
    if os.path.exists(a.fu):
        with open(a.fu, newline="") as fh:
            for r in csv.DictReader(fh):
                rows[(r.get("name") or "").strip()] = r
    controls = None
    if os.path.exists(a.summary):
        try:
            with open(a.summary) as fh:
                controls = json.load(fh).get("grade", {}).get("controls_label")
        except Exception as exc:  # noqa: BLE001
            controls = "unreadable: %r" % (exc,)
    out = {"version": VERSION, "common_version": C.VERSION, "controls_label": controls,
           "stars": [grade_star(n, rows.get(n), controls) for n in C.STARS]}
    with open(os.path.join(a.out_dir, "pair_tess_grade.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    for s in out["stars"]:
        print(s["name"], s.get("verdict"), "label", s.get("label"), "P_tess", s.get("P_tess"),
              "factor", s.get("factor"), "dist", s.get("dist_primary"), s.get("dist_secondary"),
              "CONFIRMED_TESS", s.get("CONFIRMED_TESS"))
    print("controls", controls)
    return 0


if __name__ == "__main__":
    sys.exit(main())
