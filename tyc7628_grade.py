# tyc7628_grade.py - code re-grade of the TYC 7628-1267-1 NEOWISE test (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Rules: findings/2026-11-29-tyc7628-neowise-prereg.md and -amendment-1.md. Made with AI agents working in
# MV2's name. Reuses fetch/cuts/statistics from neowise_grade.py 0.1.0; adds this test's FAIL clause
# ("n <= 4 while >= 2 visits each have >= 3 good exposures inside the window").
import json
import os
import sys

import neowise_grade as ng

VERSION = "0.1.0"
T0, P_T, P_G = 2590.83739, 7.248555, 7.25085
TARGETS = [
    {"star": "TYC 7628-1267-1", "gaia": "5576469852185715200", "ra": 102.641904, "dec": -38.157798},
    {"star": "TYC 7628-1335-1", "gaia": "5576469817825978240", "ra": 102.639269, "dec": -38.166278},
    {"star": "HD 50236", "gaia": "5576469920905950976", "ra": 102.632140, "dec": -38.139939},
]
HAND = {"TYC 7628-1267-1": ["FAIL"], "TYC 7628-1335-1": ["FAIL"], "HD 50236": ["FAIL", "INCONCLUSIVE"]}


def tgt(base, p, windows):
    t = dict(base)
    t.update({"t0": T0, "p": p, "windows": windows, "k_s": 2.5, "floor": 0.035, "dense_check": False})
    return t


def covered_visits(rows, t, min_n=3):
    """Visits with >= min_n good exposures inside the primary window."""
    rows = sorted(rows, key=lambda r: r["mjd"])
    vid = ng.visits([r["mjd"] for r in rows])
    cnt = {}
    for r, v in zip(rows, vid):
        if ng.in_windows(ng.offset(r["mjd"], t["t0"], t["p"]), t["windows"]):
            cnt[v] = cnt.get(v, 0) + 1
    return sorted(v for v, c in cnt.items() if c >= min_n)


def verdict(g, cov):
    n, k, w = g["n_faint"], g["k_in_window"], g["window_fraction"]
    if g["p_binom"] < 1e-3 and g["visits_with_k"] >= 2:
        return "CONFIRMED"
    if (n >= 5 and k / n <= 2 * w) or (n <= 4 and len(cov) >= 2):
        return "FAIL"
    return "INCONCLUSIVE"


def grade_star(rows, base):
    out = {}
    for label, p, win in (("T", P_T, [[0.0, 0.03]]), ("G", P_G, [[0.0, 0.03]]), ("T_secondary", P_T, [[0.465, 0.03]])):
        t = tgt(base, p, win)
        g = ng.grade([dict(r) for r in rows], t)
        cov = covered_visits(rows, t)
        g["covered_visits"] = cov
        g["verdict"] = verdict(g, cov)
        out[label] = g
    return out


def main(argv):
    out = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "out"
    os.makedirs(out, exist_ok=True)
    res = []
    for base in TARGETS:
        raw = ng.fetch(base["ra"], base["dec"])
        rows, dropped = ng.good_rows(raw)
        g = grade_star(rows, base)
        binding = g["T"]["verdict"]
        res.append({"star": base["star"], "n_raw": len(raw), "n_good": len(rows), "cuts_dropped": dropped,
                    "binding_verdict": binding, "hand_verdict": HAND[base["star"]],
                    "agrees_with_hand": binding in HAND[base["star"]], "grades": g})
        print(base["star"], binding, "n=%d k=%d p=%.3g" % (g["T"]["n_faint"], g["T"]["k_in_window"], g["T"]["p_binom"]))
    tv = {r["star"]: r["binding_verdict"] for r in res}
    if tv["TYC 7628-1267-1"] == "CONFIRMED" and tv["TYC 7628-1335-1"] != "CONFIRMED":
        joint = "TARGET_ECLIPSES"
    elif tv["TYC 7628-1335-1"] == "CONFIRMED" and tv["TYC 7628-1267-1"] != "CONFIRMED":
        joint = "NEIGHBOUR_ECLIPSES"
    elif tv["TYC 7628-1335-1"] == "CONFIRMED" and tv["TYC 7628-1267-1"] == "CONFIRMED":
        joint = "INCONCLUSIVE_BOTH"
    else:
        joint = "NEITHER" + ("_TARGET_FAILS" if tv["TYC 7628-1267-1"] == "FAIL" else "")
    with open(os.path.join(out, "tyc7628_neowise_grade.json"), "w") as fh:
        json.dump({"version": VERSION, "neowise_grade_version": ng.VERSION, "joint": joint,
                   "hand_joint": "NEITHER_TARGET_FAILS", "results": res}, fh, indent=1)
    print("joint", joint)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
