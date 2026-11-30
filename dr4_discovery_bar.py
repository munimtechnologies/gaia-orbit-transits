# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Null-calibrated discovery bar for conjunction-window eclipse flags (Gaia DR4).

Implements findings/2026-11-30-dr4-discovery-bar-prereg.md:
  B2 valid null shifts per star, B4 false-discovery rate per threshold,
  B5 public wording, plus a binomial tail and the Bonferroni follow-up bar.

Input CSV columns: source_id, k_real, k_null ("" or semicolon-separated ints, one per valid shift).
Usage: python dr4_discovery_bar.py flags.csv --out bar.json
"""
import argparse
import csv
import json
import math

SHIFTS = (0.125, 0.25, 0.375, 0.625, 0.75, 0.875)
THRESHOLDS = (2, 3, 4, 5)
FDR_CANDIDATE = 0.10
FOLLOWUP_ALPHA = 1e-3


def circ_dist(a, b):
    """Distance between two phases on the unit circle (result in [0, 0.5])."""
    d = (a - b) % 1.0
    return min(d, 1.0 - d)


def valid_shifts(conj_phases, half_width, shifts=SHIFTS):
    """Shifts whose moved windows stay more than 2*half_width from every real window centre."""
    out = []
    for s in shifts:
        ok = True
        for c in conj_phases:
            moved = (c + s) % 1.0
            for c2 in conj_phases:
                if circ_dist(moved, c2) < 2.0 * half_width:
                    ok = False
        if ok:
            out.append(s)
    return out


def fdr_table(real_k, null_k, thresholds=THRESHOLDS):
    """B4. real_k: list of ints. null_k: list of lists (null k per valid shift; [] = no null).

    Stars with no valid shift still count in N_real; they are counted in 'no_null'.
    """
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
                     "candidate_ok": fdr is not None and fdr <= FDR_CANDIDATE})
    no_null = sum(1 for ks in null_k if not ks)
    return {"rows": rows, "n_stars": len(real_k), "no_null": no_null}


def binom_tail(n, k, p):
    """P(X >= k) for X ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


def followup_threshold(m, alpha=FOLLOWUP_ALPHA):
    """Bonferroni bar for M stars sent to independent follow-up on one day."""
    if m < 1:
        raise ValueError("m must be >= 1")
    return alpha / m


def wording(k, table, prior_listed, pulsator, followup_p=None, m=1):
    """B5: the word allowed in public for one star."""
    if pulsator:
        return "flag (pulsator class, removed)"
    if prior_listed:
        return "known (listed before us)"
    ok_t = [r["t"] for r in table["rows"] if r["candidate_ok"]]
    if not ok_t or k < min(ok_t):
        return "flag"
    if followup_p is not None and followup_p < followup_threshold(m):
        return "new eclipsing binary"
    return "candidate"


def read_flags(path):
    real, null, ids = [], [], []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            ids.append(row["source_id"])
            real.append(int(row["k_real"]))
            txt = (row.get("k_null") or "").strip()
            null.append([int(x) for x in txt.split(";") if x.strip() != ""])
    return ids, real, null


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("flags_csv")
    ap.add_argument("--out", default="discovery_bar.json")
    a = ap.parse_args(argv)
    ids, real, null = read_flags(a.flags_csv)
    table = fdr_table(real, null)
    with open(a.out, "w") as fh:
        json.dump(table, fh, indent=1)
    for r in table["rows"]:
        print(r)


if __name__ == "__main__":
    main()
