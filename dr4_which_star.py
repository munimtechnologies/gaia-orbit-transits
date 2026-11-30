# Apache-2.0. MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Grade the pre-registered 'which star eclipses' test for HD 125386 A+B on Gaia DR4 epochs.

Rule: findings/2026-11-30-hd125386-which-star-prereg.md (frozen 2026-11-30, before DR4).
Standard library only. Inputs are per-source epoch CSVs with a time column in BTJD, a G magnitude
column and optional rejection-flag columns (defaults match dr4_oos_grade.py: btjd,g,rejected_phot,
rejected_var):

    python dr4_which_star.py --a A.csv --b B.csv --out-dir /out
    python dr4_which_star.py --a A.csv --b B.csv --time-col btjd --mag-col g --flag-cols rejected_phot,rejected_var
    python dr4_which_star.py --merged --out-dir /out      (A and B are one DR4 source -> VOID)
"""
import argparse
import csv
import json
import math
import os

P = 3.6734168627
T0_BTJD = 389.94204
CONJ1 = 0.50523
ECL_HALF = 0.035
NULL_CENTRES = (0.25, -0.25)
BASE_EXCL = 0.10
DIP_MIN = 0.04
DIP_SIGMA = 4.0
B_DEEP = 0.10


def phase(btjd):
    x = (btjd - T0_BTJD) / P
    phi = x - math.floor(x)
    return phi - 1.0 if phi >= 0.5 else phi


def orbit_number(btjd):
    return int(math.floor((btjd - T0_BTJD) / P + 0.5))


def circ_dist(phi, centre):
    d = (phi - centre) % 1.0
    return min(d, 1.0 - d)


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "t", "yes", "y")


def load(path, time_col="btjd", mag_col="g", flag_cols=("rejected_phot", "rejected_var")):
    out = []
    with open(path, encoding="utf-8", newline="") as fh:
        for d in csv.DictReader(fh):
            try:
                t, m = float(d[time_col]), float(d[mag_col])
            except (KeyError, TypeError, ValueError):
                continue
            if not (math.isfinite(t) and math.isfinite(m)):
                continue
            if any(truthy(d.get(c, "")) for c in flag_cols):
                continue
            out.append((t, m))
    return out


def describe(epochs):
    """Split one star's epochs into windows and find dips (rule section 'Data rules')."""
    rows = [{"t": t, "g": g, "phi": phase(t), "orbit": orbit_number(t)} for t, g in epochs]
    ecl = [r for r in rows if abs(r["phi"]) <= ECL_HALF]
    nul = [r for r in rows if any(circ_dist(r["phi"], c) <= ECL_HALF for c in NULL_CENTRES)]
    base = [r for r in rows if abs(r["phi"]) > BASE_EXCL and circ_dist(r["phi"], CONJ1) > BASE_EXCL]
    m0 = median([r["g"] for r in base])
    if m0 is None:
        return {"n_all": len(rows), "n_ecl": len(ecl), "n_null": len(nul), "n_base": 0,
                "m0": None, "s": None, "thr": None, "D": None, "ecl_dips": [], "null_dips": [],
                "ecl": ecl}
    s = 1.4826 * median([abs(r["g"] - m0) for r in base])
    thr = max(DIP_MIN, DIP_SIGMA * s)
    for r in rows:
        r["dm"] = r["g"] - m0
    ecl_dips = [r for r in ecl if r["dm"] >= thr]
    null_dips = [r for r in nul if r["dm"] >= thr]
    D = median([r["dm"] for r in ecl]) if ecl else None
    return {"n_all": len(rows), "n_ecl": len(ecl), "n_null": len(nul), "n_base": len(base),
            "m0": m0, "s": s, "thr": thr, "D": D, "ecl_dips": ecl_dips, "null_dips": null_dips,
            "ecl": ecl}


def grade(a_epochs, b_epochs, merged=False):
    if merged:
        return {"verdict": "VOID", "reason": "A and B are one DR4 source"}
    A, B = describe(a_epochs), describe(b_epochs)
    a_orbits = {r["orbit"] for r in A["ecl_dips"]}
    w1 = len(A["ecl_dips"]) >= 2 and len(a_orbits) >= 2
    b_deep = [r for r in B["ecl"] if B["m0"] is not None and r["g"] - B["m0"] >= B_DEEP]
    b_deep_orbits = {r["orbit"] for r in b_deep}
    half_ok = True
    if A["D"] is not None and A["D"] > 0:
        half_ok = B["D"] is not None and B["D"] <= 0.5 * A["D"]
    w2 = len(b_deep) == 0 and half_ok
    w3 = len(A["null_dips"]) <= 1
    enough = A["n_ecl"] >= 3 and B["n_ecl"] >= 3 and A["m0"] is not None and B["m0"] is not None

    if len(b_deep) >= 2 and len(b_deep_orbits) >= 2:
        verdict = "B_INVOLVED"
    elif enough and w1 and w2:
        verdict = "A_IS_ECLIPSER"
    elif enough and not w1:
        verdict = "A_NOT_CONFIRMED"
    else:
        verdict = "INCONCLUSIVE"

    leak = None
    if A["D"] is not None and B["D"] is not None and A["D"] > 0:
        leak = B["D"] / A["D"]

    def pub(x):
        r6 = lambda v: None if v is None else round(v, 6)
        return {"n_all": x["n_all"], "n_ecl": x["n_ecl"], "n_null": x["n_null"], "n_base": x["n_base"],
                "m0": r6(x["m0"]), "s": r6(x["s"]), "thr": r6(x["thr"]), "D": r6(x["D"]),
                "ecl_dips": [{"btjd": r["t"], "dm": round(r["dm"], 4), "phi": round(r["phi"], 4),
                              "orbit": r["orbit"]} for r in x["ecl_dips"]],
                "null_dips": [{"btjd": r["t"], "dm": round(r["dm"], 4), "phi": round(r["phi"], 4),
                               "orbit": r["orbit"]} for r in x["null_dips"]]}

    note = "" if w3 else "with a noisy null (W3 failed)"
    return {"verdict": verdict, "note": note, "W1": w1, "W2": w2, "W3": w3,
            "b_deep_epochs": len(b_deep), "b_deep_orbits": len(b_deep_orbits),
            "leak_ratio_DB_over_DA": None if leak is None else round(leak, 4),
            "A": pub(A), "B": pub(B)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--merged", action="store_true")
    ap.add_argument("--time-col", default="btjd")
    ap.add_argument("--mag-col", default="g")
    ap.add_argument("--flag-cols", default="rejected_phot,rejected_var")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    flags = tuple(c for c in a.flag_cols.split(",") if c)
    if a.merged:
        res = grade([], [], merged=True)
    else:
        res = grade(load(a.a, a.time_col, a.mag_col, flags), load(a.b, a.time_col, a.mag_col, flags))
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "hd125386_which_star.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: res.get(k) for k in ("verdict", "note", "W1", "W2", "W3",
                                              "leak_ratio_DB_over_DA")}, indent=1))


if __name__ == "__main__":
    main()
