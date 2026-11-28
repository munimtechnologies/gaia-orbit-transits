# SPDX-License-Identifier: Apache-2.0
"""south_grade 0.1.0 - grade the blind TESS test of five southern Gaia DR3 single-lined binaries whose
Gaia epoch photometry dips at Gaia's predicted conjunctions (findings/2026-11-28-south-flags-tess-prereg.md).

gaia-orbit-transits, MV2 of Munim, Inc. Made with AI agents working in his name. Apache-2.0. Stdlib only.

1. Recomputes both conjunctions of every star from Gaia DR3's published orbital elements (exact Kepler
   solution) and lists any mismatch with the hand values frozen in the pre-registration (> 0.0005 d).
2. Reads vpt_followup's fu_targets_out.csv and grades T1 (detection at Gaia's period) and T2 (the TESS
   eclipse epoch, carried back to the Gaia epoch with the TESS period, lands within 0.06 of an orbit of
   Gaia's primary or secondary conjunction). Grading uses the code-computed conjunctions.
"""
import argparse
import csv
import json
import math
import os
import sys

VERSION = "0.1.0"
DR3_TP_TO_BTJD = 389.0        # Gaia DR3 Tperi is counted from 2016.0 = JD 2457389.0 (TCB ~ TDB here)
T1_REL_TOL = 0.001
T2_PHASE_TOL = 0.06           # 3 x the 0.02-orbit scatter of Gaia DR3 conjunctions seen in earlier tests
DETECT_LABELS = ("SURVIVES", "EB_LIKE", "SURVIVES_OTHER_P")

# name, Gaia DR3 id, TIC, P (d), e_P (d), Tperi (d from 2016.0), ecc, omega (deg),
# hand-computed primary conjunction (BTJD), hand-computed secondary phase after primary, role
STARS = [
    ("UCAC4 153-142748", "5890772462234597504", 263425251, 6.03788305691142, 7.2440016e-04,
     2.093168803452931, 0.1579115404945345, 327.097303544099, 392.8831, 0.584466, "graded"),
    ("UCAC4 174-122012", "5893422117806670464", 191562862, 7.33982423399186, 2.7879307e-03,
     -2.589580313882626, 0.1200930421491647, 324.475416617385, 388.7292, 0.562276, "graded"),
    ("UCAC4 162-129072", "5891565832921994240", 292169722, 5.40209195244268, 2.4274478e-03,
     -2.119514090696260, 0.3193019649460093, 309.623282351034, 388.5621, 0.632754, "graded"),
    ("Gaia DR3 5861723983501597952", "5861723983501597952", 460592501, 6.49143396494631, 4.7103871e-04,
     1.040079746350022, 0.2159542275874496, 163.164412054734, 389.1258, 0.369100, "exploratory"),
    ("Gaia DR3 5788341516611358720", "5788341516611358720", 357160160, 7.83598041295004, 1.4635127e-03,
     -1.566115058889592, 0.1158184156420243, 171.785251733982, 385.9355, 0.427175, "exploratory"),
]


def mean_anomaly_from_true(nu, e):
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    return E - e * math.sin(E)


def conjunctions(P, tp, e, omega_deg):
    """Return (primary BTJD, secondary BTJD) in the orbit that starts at periastron Tp.
    Primary = visible star behind its companion (true anomaly 90 - omega); secondary at 270 - omega."""
    w = math.radians(omega_deg)
    out = []
    for nu in (math.pi / 2.0 - w, 1.5 * math.pi - w):
        M = mean_anomaly_from_true(nu, e) % (2.0 * math.pi)
        out.append(DR3_TP_TO_BTJD + tp + P * M / (2.0 * math.pi))
    return out[0], out[1]


def wrap(x, P):
    """Reduce x modulo P into (-P/2, P/2]."""
    r = math.fmod(x, P)
    if r > P / 2.0:
        r -= P
    elif r <= -P / 2.0:
        r += P
    return r


def check_hand():
    rows = []
    for name, gid, tic, P, eP, tp, e, w, hand_t, hand_sec, role in STARS:
        tpri, tsec = conjunctions(P, tp, e, w)
        tpri_n = tpri + round((hand_t - tpri) / P) * P
        sec_phase = ((tsec - tpri) / P) % 1.0
        rows.append({"name": name, "source_id": gid, "t_prim_code": round(tpri_n, 5), "t_prim_hand": hand_t,
                     "diff_d": round(tpri_n - hand_t, 5), "sec_phase_code": round(sec_phase, 6),
                     "sec_phase_hand": hand_sec, "sec_diff": round(sec_phase - hand_sec, 6),
                     "mismatch": abs(tpri_n - hand_t) > 0.0005 or abs(sec_phase - hand_sec) * P > 0.0005})
    return rows


def fnum(row, key):
    try:
        v = float(row.get(key, ""))
        return v if math.isfinite(v) else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def grade_star(star, row):
    name, gid, tic, P, eP, tp, e, w, hand_t, hand_sec, role = star
    tpri, tsec = conjunctions(P, tp, e, w)
    res = {"name": name, "source_id": gid, "role": role, "P_gaia": P, "t_prim_btjd": tpri, "t_sec_btjd": tsec}
    if row is None:
        res.update({"verdict": "ERROR", "why": "no vpt_followup row"})
        return res
    label = (row.get("label") or "").strip()
    pt, t0 = fnum(row, "P_tess"), fnum(row, "t0_btjd")
    pf = fnum(row, "period_factor")
    res.update({"label": label, "P_tess": pt, "t0_btjd": t0, "period_factor": pf, "snr": fnum(row, "snr"),
                "depth": fnum(row, "depth"), "sec_depth": fnum(row, "sec_depth"),
                "gaia_offset_d_vpt": fnum(row, "gaia_offset_d"), "sectors": row.get("sectors", "")})
    if label in ("NO_TESS", "ERROR", ""):
        res["verdict"] = "UNTESTED"
        return res
    rel = abs(pt - P) / P if math.isfinite(pt) else float("nan")
    t1 = label in DETECT_LABELS and pf == 1.0 and math.isfinite(rel) and rel <= T1_REL_TOL
    res.update({"rel_period_diff": rel, "T1": bool(t1)})
    t2 = False
    if t1 and math.isfinite(t0):
        offs = {}
        for which, tc in (("primary", tpri), ("secondary", tsec)):
            k = round((t0 - tc) / pt)
            offs[which] = {"k": k, "offset_d": wrap(t0 - tc - k * pt, pt)}
            offs[which]["offset_orbit"] = offs[which]["offset_d"] / P
        res["back_offsets"] = offs
        best = min(offs, key=lambda kk: abs(offs[kk]["offset_orbit"]))
        res["nearest_conjunction"] = best
        t2 = abs(offs[best]["offset_orbit"]) <= T2_PHASE_TOL
    res["T2"] = bool(t2)
    res["verdict"] = "PASS" if (t1 and t2) else ("T1_ONLY" if t1 else "NOT_CONFIRMED")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fu", default="/out/fu_targets_out.csv")
    ap.add_argument("--summary", default="/out/fu_summary.json")
    ap.add_argument("--out-dir", default="/out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    out = {"version": VERSION, "hand_check": check_hand()}
    out["n_mismatches"] = sum(1 for r in out["hand_check"] if r["mismatch"])
    rows = {}
    if os.path.exists(a.fu):
        with open(a.fu, newline="") as fh:
            for r in csv.DictReader(fh):
                rows[str(r.get("source_id", "")).strip()] = r
    controls = None
    if os.path.exists(a.summary):
        try:
            with open(a.summary) as fh:
                controls = json.load(fh).get("grade", {}).get("controls_label")
        except Exception as exc:  # noqa: BLE001
            controls = "unreadable: %r" % exc
    out["controls_label"] = controls
    out["stars"] = [grade_star(s, rows.get(s[1])) for s in STARS]
    cp = controls == "CONTROLS_PASS"
    for r in out["stars"]:
        r["CONFIRMED"] = bool(cp and r.get("verdict") == "PASS")
    with open(os.path.join(a.out_dir, "south_grade.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
