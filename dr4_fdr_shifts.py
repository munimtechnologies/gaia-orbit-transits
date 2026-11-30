# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name; no human expert has checked it yet.
"""dr4_fdr_shifts 0.1.0 - full six-shift null ensemble and discovery-bar table for the frozen
conjunction-window eclipse rule (sb2_ecl_dr4.classify, "g8"), on Gaia DR3 now and Gaia DR4 on
release day.

Implements findings/2026-11-30-dr4-discovery-bar-prereg.md (B1-B4) on top of the unchanged g8 rule,
and the DR3 calibration findings/2026-11-30-dr3-fdr-shifts-prereg.md (R0, C1-C5).

Inputs (the formats g8_dr3_sb1.py writes):
  stars CSV(.gz):  source_id, P, Tp, e, omega, gaia_known, gaia_class, label, null_label, ...
  epochs CSV(.gz): source_id, t, g_mag, rej      (t in Gaia time, BJD - 2455197.5; rej 1/0)
Outputs in --out-dir:
  fdr_flags.csv    source_id, set, k_real, k_null (semicolon list, one per valid shift), k_q
  fdr_bar.json     B4 tables (search set, six shifts and quarter-only; all-unknown version),
                   known-EB recall per threshold, k histograms, R0 reproduction, C1-C5 grades
  fdr_passing.csv  search-set stars with k_real >= the smallest threshold whose FDR <= 0.10

  python dr4_fdr_shifts.py --stars S.csv.gz --epochs E.csv.gz --tp-ref 2191.5 --out-dir /out
DR3: --tp-ref 2191.5 (BTJD 389.0 + Tp). DR4: --tp-ref 2739.375 (BTJD 936.875 + Tp); recheck the final
DR4 t_periastron definition first (playbook). Stdlib only; needs sb2_ecl_dr4.py importable.
"""
import argparse
import csv
import gzip
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

VERSION = "0.1.0"
QUARTER = 0.25


class bar:  # noqa: N801
    """Verbatim copy of dr4_discovery_bar.py (v0.106.1) constants, valid_shifts and fdr_table, so
    this file runs alone. test_dr4_fdr_shifts checks they agree when that module is importable."""
    SHIFTS = (0.125, 0.25, 0.375, 0.625, 0.75, 0.875)
    THRESHOLDS = (2, 3, 4, 5)
    FDR_CANDIDATE = 0.10

    @staticmethod
    def circ_dist(a, b):
        d = (a - b) % 1.0
        return min(d, 1.0 - d)

    @staticmethod
    def valid_shifts(conj_phases, half_width, shifts=SHIFTS):
        out = []
        for s in shifts:
            ok = True
            for c in conj_phases:
                moved = (c + s) % 1.0
                for c2 in conj_phases:
                    if bar.circ_dist(moved, c2) < 2.0 * half_width:
                        ok = False
            if ok:
                out.append(s)
        return out

    @staticmethod
    def fdr_table(real_k, null_k, thresholds=THRESHOLDS):
        if len(real_k) != len(null_k):
            raise ValueError("real_k and null_k differ in length")
        rows = []
        for t in thresholds:
            n_real = sum(1 for k in real_k if k >= t)
            e_null = 0.0
            for ks in null_k:
                if ks:
                    e_null += sum(1 for k in ks if k >= t) / float(len(ks))
            fdr = None if n_real == 0 else min(1.0, e_null / n_real)
            rows.append({"t": t, "n_real": n_real, "e_null": round(e_null, 6),
                         "fdr": None if fdr is None else round(fdr, 6),
                         "candidate_ok": fdr is not None and fdr <= bar.FDR_CANDIDATE})
        no_null = sum(1 for ks in null_k if not ks)
        return {"rows": rows, "n_stars": len(real_k), "no_null": no_null}


SHIFTS = bar.SHIFTS
THRESHOLDS = bar.THRESHOLDS

# B1 pulsator classes (DR3 vari_classifier_result names, split on "|"). ACV/CP stars are kept.
# BCEP and SPB are not in the frozen B1 list and are kept.
PULSATOR_TOKENS = {"RR", "RRAB", "RRC", "RRD", "CEP", "DCEP", "T2CEP", "ACEP", "DSCT", "GDOR",
                   "SXPHE", "LPV", "MIRA", "SR", "SOLAR_LIKE"}

# DR3 baseline from findings/2026-11-26-g8-dr3-sb1-results.md (label-based, quarter shift)
R0_REAL = 111
R0_NULL = 36
R0_TOL = 2
FLAGGED = ("ECL_GAIA", "ECL_GAIA_SHALLOW")


def is_pulsator(cls):
    toks = {t.strip().upper() for t in (cls or "").split("|") if t.strip()}
    return bool(toks & PULSATOR_TOKENS)


def truthy(x):
    return str(x).strip().lower() in ("true", "1", "yes")


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def opt(x):
    """Finite float or None (classify treats None as e = 0 / omega = 0)."""
    v = fnum(x)
    return v if math.isfinite(v) else None


def k_orbits(res, tp, P, window):
    """B3: number of distinct orbits holding at least one in-window faint epoch.

    The orbit index of a dip is round((t - tp)/P - conj_phase), the same cycle that
    sb2_ecl_dr4.classify uses for its events, but without separating the two conjunctions.
    Returns None for stars the rule cannot classify (FEW_EPOCHS).
    """
    if res.get("label") == "FEW_EPOCHS":
        return None
    conj = res.get("conj")
    if not conj:
        return 0
    cyc = set()
    for d in res.get("dips", []):
        if abs(d["dphase"]) <= window:
            cyc.add(int(round((d["t"] - tp) / P - conj[d["conj"]])))
    return len(cyc)


def star_set(row):
    if truthy(row.get("gaia_known")):
        return "known"
    if is_pulsator(row.get("gaia_class")):
        return "pulsator"
    return "search"


def analyse(row, times, mags, tp_ref, g8):
    """Return dict with k_real, k_null (valid shifts), k_q (quarter), labels; or None."""
    P = fnum(row["P"])
    tp = tp_ref + fnum(row["Tp"])
    e, w = opt(row.get("e")), opt(row.get("omega"))
    if not (P > 0 and math.isfinite(tp)):
        return None
    r0 = g8.classify(times, mags, P, tp, e, w)
    k0 = k_orbits(r0, tp, P, g8.WINDOW)
    if k0 is None:
        return None
    conj = g8.conjunction_phases(e, w)
    valid = bar.valid_shifts(conj, g8.WINDOW)
    k_null, k_q, q_label = [], None, None
    for s in SHIFTS:
        if s not in valid and s != QUARTER:
            continue
        rs = g8.classify(times, mags, P, tp, e, w, shift=s)
        ks = k_orbits(rs, tp, P, g8.WINDOW)
        if s in valid:
            k_null.append(ks)
        if s == QUARTER:
            k_q, q_label = ks, rs["label"]
    return {"k_real": k0, "k_null": k_null, "k_q": k_q, "label": r0["label"],
            "q_label": q_label, "n_valid": len(valid)}


def open_text(path):
    if path.endswith(".gz"):
        return io.TextIOWrapper(gzip.open(path, "rb"), newline="")
    return open(path, newline="")


def read_epochs(path):
    ep = {}
    with open_text(path) as fh:
        for r in csv.DictReader(fh):
            ep.setdefault(r["source_id"].strip(), []).append(
                (fnum(r["t"]), fnum(r["g_mag"]), truthy(r["rej"])))
    return ep


def usable(epochs):
    ok = sorted((t, m) for t, m, rej in epochs if not rej and math.isfinite(t) and math.isfinite(m))
    return [t for t, _ in ok], [m for _, m in ok]


def recall_table(ks, thresholds=THRESHOLDS):
    n = len(ks)
    return [{"t": t, "n": n, "n_ge": sum(1 for k in ks if k >= t),
             "share": (sum(1 for k in ks if k >= t) / n) if n else None} for t in thresholds]


def histogram(real_k, null_k, kmax=8):
    """Count of stars at each real k, and expected null count at each k (share-weighted)."""
    out = []
    for k in range(0, kmax + 1):
        last = k == kmax
        nr = sum(1 for x in real_k if (x >= k if last else x == k))
        en = 0.0
        for ks in null_k:
            if ks:
                en += sum(1 for x in ks if (x >= k if last else x == k)) / float(len(ks))
        out.append({"k": ("%d+" % k) if last else k, "n_real": nr, "e_null": round(en, 4)})
    return out


def first_ok_threshold(table):
    ok = [r["t"] for r in table["rows"] if r["candidate_ok"]]
    return min(ok) if ok else None


def grade(search_tab, recall_known, r0):
    rows = {r["t"]: r for r in search_tab["rows"]}
    f2 = rows[2]["fdr"]
    fdrs = [rows[t]["fdr"] for t in THRESHOLDS]
    finite = [f for f in fdrs if f is not None]
    c2 = all(finite[i + 1] <= finite[i] + 1e-12 for i in range(len(finite) - 1)) if finite else False
    t_ok = first_ok_threshold(search_tab)
    rec = {r["t"]: r["share"] for r in recall_known}
    return {
        "R0_label_reproduction": r0,
        "C1_fdr2_in_0.15_0.60": f2 is not None and 0.15 <= f2 <= 0.60,
        "C2_fdr_non_increasing": c2,
        "C3_fdr_le_0.10_at_t_3_4_or_5": any(rows[t]["candidate_ok"] for t in (3, 4, 5)),
        "C4_known_recall_ge_0.20_at_t_star": (t_ok is not None and rec.get(t_ok) is not None
                                              and rec[t_ok] >= 0.20),
        "C5_quarter_fdr2_in_0.15_0.60": None,  # filled by caller
        "t_star": t_ok,
    }


def run(a, g8):
    os.makedirs(a.out_dir, exist_ok=True)
    with open_text(a.stars) as fh:
        stars = list(csv.DictReader(fh))
    epochs = read_epochs(a.epochs)
    print("stars", len(stars), "with epochs", len(epochs), flush=True)
    res = {}
    for i, row in enumerate(stars):
        sid = row["source_id"].strip()
        t, m = usable(epochs.get(sid, []))
        out = analyse(row, t, m, a.tp_ref, g8)
        if out is not None:
            out["set"] = star_set(row)
            out["csv_label"] = row.get("label", "")
            out["csv_null_label"] = row.get("null_label", "")
            res[sid] = out
        if i % 1000 == 0:
            print("done", i, "of", len(stars), flush=True)

    def pick(sets):
        ids = sorted(s for s in res if res[s]["set"] in sets)
        return ids, [res[s]["k_real"] for s in ids], [res[s]["k_null"] for s in ids]

    s_ids, s_real, s_null = pick({"search"})
    u_ids, u_real, u_null = pick({"search", "pulsator"})
    k_ids = sorted(s for s in res if res[s]["set"] == "known")
    search_tab = bar.fdr_table(s_real, s_null)
    search_q = bar.fdr_table(s_real, [[res[s]["k_q"]] if res[s]["k_q"] is not None else []
                                      for s in s_ids])
    unknown_tab = bar.fdr_table(u_real, u_null)
    recall_known = recall_table([res[s]["k_real"] for s in k_ids])
    # As g8_dr3_blind.grade counted them: real = ECL_GAIA only, null = ECL_GAIA or ECL_GAIA_SHALLOW
    lab_real = sum(1 for s in u_ids if res[s]["label"] == "ECL_GAIA")
    lab_null = sum(1 for s in u_ids if res[s]["q_label"] in FLAGGED)
    # Like-for-like versions (same label set on both sides)
    sym = {"ecl_only": [lab_real, sum(1 for s in u_ids if res[s]["q_label"] == "ECL_GAIA")],
           "ecl_or_shallow": [sum(1 for s in u_ids if res[s]["label"] in FLAGGED), lab_null]}
    agree = sum(1 for s in res if res[s]["label"] == res[s]["csv_label"]
                and res[s]["q_label"] == res[s]["csv_null_label"])
    r0 = {"n_unknown": len(u_ids), "ecl_real": lab_real, "ecl_null_quarter": lab_null,
          "expected": [R0_REAL, R0_NULL],
          "exact": (lab_real, lab_null) == (R0_REAL, R0_NULL) if a.tp_ref == 2191.5 else None,
          # stars CSV keeps P and Tp to 8 significant digits, so a dip on a window edge may flip
          "pass": (abs(lab_real - R0_REAL) <= R0_TOL and abs(lab_null - R0_NULL) <= R0_TOL)
          if a.tp_ref == 2191.5 else None,
          "csv_label_agreement": "%d of %d" % (agree, len(res)),
          "like_for_like_real_null": sym}
    g = grade(search_tab, recall_known, r0)
    qrows = {r["t"]: r for r in search_q["rows"]}
    g["C5_quarter_fdr2_in_0.15_0.60"] = (qrows[2]["fdr"] is not None
                                         and 0.15 <= qrows[2]["fdr"] <= 0.60)
    t_star = g["t_star"]
    with open(os.path.join(a.out_dir, "fdr_flags.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source_id", "set", "k_real", "k_null", "k_q", "label", "q_label"])
        for s in sorted(res):
            r = res[s]
            w.writerow([s, r["set"], r["k_real"], ";".join(str(x) for x in r["k_null"]),
                        "" if r["k_q"] is None else r["k_q"], r["label"], r["q_label"]])
    with open(os.path.join(a.out_dir, "fdr_passing.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source_id", "k_real", "label"])
        if t_star is not None:
            for s in s_ids:
                if res[s]["k_real"] >= t_star:
                    w.writerow([s, res[s]["k_real"], res[s]["label"]])
    out = {"version": VERSION, "tp_ref": a.tp_ref, "rule": "sb2_ecl_dr4 %s classify (frozen)"
           % getattr(g8, "VERSION", "?"), "n_stars_in": len(stars), "n_classified": len(res),
           "n_search": len(s_ids), "n_pulsator": len(u_ids) - len(s_ids), "n_known": len(k_ids),
           "search_six_shifts": search_tab, "search_quarter_only": search_q,
           "unknown_incl_pulsators_six_shifts": unknown_tab, "known_recall": recall_known,
           "hist_search": histogram(s_real, s_null), "grades": g}
    with open(os.path.join(a.out_dir, "fdr_bar.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"search_six_shifts": search_tab["rows"],
                      "search_quarter_only": search_q["rows"], "known_recall": recall_known,
                      "grades": g}, indent=1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stars", required=True)
    ap.add_argument("--epochs", required=True)
    ap.add_argument("--tp-ref", type=float, required=True)
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    import sb2_ecl_dr4 as g8  # noqa: E402  (frozen rule, fetched by fetch_fdr_inputs.py)
    return run(a, g8)


if __name__ == "__main__":
    sys.exit(main())
