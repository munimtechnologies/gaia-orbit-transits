# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""toi6936-pulse-diag-v1 (version 0.1.0). EXPLORATORY, not pre-registered.

Checks of the TOI-6936.01 brightening that the pre-registered test toi-wd-conjunction-v1 graded PASS
(+1.31 +/- 0.25 ppt at phase 0.4925), plus the pulse expected for each published white dwarf radius:
  1. per-event amplitudes, leave-one-out, and first-year (sectors 44-46) vs third-year (71-72) stacks;
  2. the same with the QLP KSPSAP_FLUX column instead of SAP_FLUX;
  3. box widths 1.0 to 3.0 h;
  4. a fixed-phase scan over the whole orbit (rank of the pulse phase among all phases);
  5. stacked flux profiles of the pulse and of the dip (15-minute bins);
  6. the conjunction phase predicted by the Gaia DR3 SB1 orbit (e, omega) with a Monte Carlo spread;
  7. the net pulse 2 (R_E/R*)^2 - (R_WD/R*)^2, limb-darkening weighted, for R_WD = 0, 0.7, 1.30, 1.54 R_earth;
  8. TOI-5761.01 measured at its own DR3-predicted conjunction phase.
It imports the frozen wd_conjunction.py 0.1.0 unchanged (fetch_frozen.py downloads it from the repository).
Pure Python standard library. Usage: python -u diag_6936.py --out-dir OUT --cache-dir CACHE
"""
import argparse
import json
import math
import os
import random
import sys

import wd_conjunction as wc

VERSION = "0.1.0"

RE_KM = 6371.0
RSUN_KM = 695700.0
AU_KM = 1.495978707e8
FOUR_GM_C2_KM = 5.9065          # 4 G Msun / c^2 in km

# System parameters (Motherway et al. 2026, AJ, arXiv:2601.14378; TIC v8.2 radius)
SYS = {"m_wd": 1.08, "m_ms": 0.66, "p_d": 10.29862, "r_star": 0.67, "r_star_err": 0.07,
       "u1": 0.45, "u2": 0.20}
RADII_RE = [0.0, 0.7, 1.30, 1.54]      # none, expected for 1.08 Msun, PHOEBE fit, SED fit
IMPACTS = [0.0, 0.4, 0.6]
MEASURED = {"this work (toi-wd-conjunction-v1, QLP SAP)": (1.3111311349046635, 0.2501685173780491),
            "Belzedar94 v1.0.0 (TESSCut pixels, 19 Dec 2026)": (1.4387, 0.1715)}

# Gaia DR3 SB1 orbits (gaiadr3.nss_two_body_orbit; VizieR I/357/tbosb1)
DR3 = {"6936.01": {"e": 0.0217092631984674, "e_err": 0.0182094280, "omega": 297.939834462673,
                   "omega_err": 35.51031500},
       "5761.01": {"e": 0.0243260012001986, "e_err": None, "omega": 223.86444603144153, "omega_err": None}}

PULSE_PHASE = 0.4925
WIDTHS_H = [1.0, 1.5, 2.022, 2.616, 3.0]


# ----------------------------------------------------------------------------------------------- physics
def pulse_ppt(m_wd, m_ms, p_d, r_star, r_wd_re, u1, u2, b):
    """Net flux change (ppt) when a white dwarf of mass m_wd crosses a star of radius r_star (Rsun) at impact b.
    Lensing 2 (R_E/R*)^2 with R_E^2 = 4 G M a / c^2, minus the occulted area (R_WD/R*)^2, both weighted by the
    quadratic limb-darkened intensity at the crossing point relative to the disk mean."""
    a_km = ((m_wd + m_ms) * (p_d / 365.25) ** 2) ** (1.0 / 3.0) * AU_KM
    rs = r_star * RSUN_KM
    lens = 2.0 * FOUR_GM_C2_KM * m_wd * a_km / rs ** 2
    occ = (r_wd_re * RE_KM / rs) ** 2
    mu = math.sqrt(max(0.0, 1.0 - b * b))
    inten = 1.0 - u1 * (1.0 - mu) - u2 * (1.0 - mu) ** 2
    mean = 1.0 - u1 / 3.0 - u2 / 6.0
    ld = inten / mean
    return {"net_ppt": (lens - occ) * ld * 1e3, "lens_ppt": lens * 1e3, "occ_ppt": occ * 1e3, "ld_factor": ld,
            "a_km": a_km}


def mean_anomaly(nu, e):
    ecc_anom = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    return ecc_anom - e * math.sin(ecc_anom)


def conj_offset(e, omega_deg):
    """Orbital phase from the star-in-front conjunction (true anomaly 270 - omega) to the companion-in-front
    conjunction (90 - omega), omega = argument of periastron of the visible star's orbit."""
    ms = mean_anomaly(math.radians(270.0 - omega_deg), e)
    mc = mean_anomaly(math.radians(90.0 - omega_deg), e)
    return ((mc - ms) / (2.0 * math.pi)) % 1.0


def conj_offset_mc(e, e_err, om, om_err, n=20000, seed=20261223):
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        ee = abs(rng.gauss(e, e_err))
        if ee >= 0.9:
            continue
        vals.append(conj_offset(ee, rng.gauss(om, om_err)))
    vals.sort()
    q = lambda f: vals[int(f * (len(vals) - 1))]
    return {"p16": q(0.16), "p50": q(0.5), "p84": q(0.84), "p2.5": q(0.025), "p97.5": q(0.975), "n": len(vals)}


# ----------------------------------------------------------------------------------------------- data
def load_col(path, col):
    with open(path, "rb") as fh:
        cols = wc.parse_bintable(fh.read())
    if col not in cols or "TIME" not in cols:
        return [], []
    t, f = [], []
    for ti, fi, q in zip(cols["TIME"], cols[col], cols.get("QUALITY", [0] * len(cols["TIME"]))):
        if q == 0 and math.isfinite(ti) and math.isfinite(fi) and fi > 0:
            t.append(ti)
            f.append(fi)
    if len(f) < 50:
        return [], []
    order = sorted(range(len(t)), key=t.__getitem__)
    t, f = [t[i] for i in order], [f[i] for i in order]
    med = sorted(f)[len(f) // 2]
    return t, [x / med for x in f]


def load_target(tgt, cache, col="SAP_FLUX"):
    out = []
    for sec, path in wc.fetch_target(tgt["tic"], cache):
        try:
            t, f = load_col(path, col)
        except Exception as e:
            print("s%d unreadable: %s" % (sec, e), flush=True)
            continue
        if t:
            out.append((sec, t, f))
    return out


def lcs_of(rows, keep=None):
    return [(t, f) for sec, t, f in rows if keep is None or keep(sec)]


# ----------------------------------------------------------------------------------------------- checks
def ppt(c):
    if not c:
        return None
    return {"amp_ppt": c["amp"] * 1e3, "sigma_ppt": c["sig"] * 1e3, "z": c["amp"] / c["sig"], "n_events": c["n_events"]}


def local_best(lcs, tgt, centre, half=0.01, step=0.0025):
    best = None
    k = int(round(half / step))
    for i in range(-k, k + 1):
        ph = centre + i * step
        c, _ = wc.stack_at_phase(lcs, tgt, ph)
        if c and (best is None or c["amp"] / c["sig"] > best["z"]):
            best = dict(ppt(c), phase=ph)
    return best


def profile(lcs, tgt, phase, bin_h=0.25):
    """Stacked residual flux around each event at `phase` relative to a local straight-line baseline (same
    baseline region as wd_conjunction.event_amp), in bins of bin_h hours."""
    p, t0 = tgt["p"], tgt["t0_bjd"] - wc.BJD0
    half = tgt["dur_h"] / 48.0
    span = half + wc.BASE_HALF_D
    nb = int(math.ceil(span * 24.0 / bin_h))
    acc = {}

    def masked(ti):
        if abs(((phase + 0.5) % 1.0) - 0.5) < 1e-9:
            return False
        ph = ((ti - t0) / p) % 1.0
        return min(ph, 1.0 - ph) * p < 0.75 * tgt["dur_h"] / 24.0

    for t, f in lcs:
        n0 = math.floor((t[0] - t0) / p) - 1
        n1 = math.ceil((t[-1] - t0) / p) + 1
        for n in range(n0, n1 + 1):
            tc = t0 + (n + phase) * p
            pts = [(ti - tc, fi) for ti, fi in zip(t, f) if abs(ti - tc) <= span and not masked(ti)]
            base = [(x, y) for x, y in pts if abs(x) > 1.5 * half]
            if sum(1 for x, _ in base if x < 0) < wc.MIN_SIDE or sum(1 for x, _ in base if x > 0) < wc.MIN_SIDE:
                continue
            if sum(1 for x, _ in pts if abs(x) < half) < wc.MIN_IN:
                continue
            a, b = wc.linfit([x for x, _ in base], [y for _, y in base])
            for x, y in pts:
                k = int(math.floor(x * 24.0 / bin_h))
                k = max(-nb, min(nb - 1, k))
                s = acc.setdefault(k, [0.0, 0.0, 0])
                r = (y - (a + b * x)) * 1e3
                s[0] += r
                s[1] += r * r
                s[2] += 1
    rows = []
    for k in sorted(acc):
        s0, s1, n = acc[k]
        m = s0 / n
        sd = math.sqrt(max(0.0, s1 / n - m * m)) if n > 1 else float("nan")
        rows.append(((k + 0.5) * bin_h, m, sd / math.sqrt(n) if n > 1 else float("nan"), n))
    return rows


def full_scan(lcs, tgt, nstep=400, avoid=0.02):
    rows = []
    for i in range(nstep):
        ph = i / float(nstep)
        if min(ph, 1.0 - ph) < avoid:
            continue
        c, _ = wc.stack_at_phase(lcs, tgt, ph)
        if c:
            rows.append((ph, c["amp"] * 1e3, c["sig"] * 1e3, c["amp"] / c["sig"], c["n_events"]))
    return rows


def radius_table():
    rows = []
    for r in RADII_RE:
        for b in IMPACTS:
            m = pulse_ppt(SYS["m_wd"], SYS["m_ms"], SYS["p_d"], SYS["r_star"], r, SYS["u1"], SYS["u2"], b)
            row = {"r_wd_earth": r, "impact_b": b, "lens_ppt": m["lens_ppt"], "occ_ppt": m["occ_ppt"],
                   "ld_factor": m["ld_factor"], "net_ppt": m["net_ppt"]}
            rel = 2.0 * SYS["r_star_err"] / SYS["r_star"]
            for name, (a, s) in MEASURED.items():
                row["z_" + ("this_work" if name.startswith("this") else "belzedar94")] = \
                    (a - m["net_ppt"]) / math.sqrt(s * s + (rel * m["net_ppt"]) ** 2)
            rows.append(row)
    return rows


def r_wd_upper(amp, sig, nsig=2.0, b=0.4):
    m = pulse_ppt(SYS["m_wd"], SYS["m_ms"], SYS["p_d"], SYS["r_star"], 0.0, SYS["u1"], SYS["u2"], b)
    low = (amp - nsig * sig) / m["ld_factor"]
    occ_max = (m["lens_ppt"] - low) * 1e-3
    if occ_max <= 0:
        return 0.0
    return math.sqrt(occ_max) * SYS["r_star"] * RSUN_KM / RE_KM


# ----------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--cache-dir", required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    tgt = dict(wc.TARGETS[0])
    assert tgt["toi"] == "6936.01"
    res = {"version": VERSION, "frozen_code_version": wc.VERSION, "exploratory": True, "toi": tgt["toi"]}

    rows = load_target(tgt, a.cache_dir, "SAP_FLUX")
    lcs = lcs_of(rows)
    res["sectors"] = [s for s, _, _ in rows]
    print("TOI-6936.01 sectors", res["sectors"], flush=True)

    # 1. per event, leave-one-out, year split
    c, evs = wc.stack_at_phase(lcs, tgt, PULSE_PHASE)
    res["pulse_stack"] = ppt(c)
    res["pulse_events"] = [{"tc_btjd": e["tc"], "amp_ppt": e["amp"] * 1e3, "sigma_ppt": e["sig"] * 1e3,
                            "n_in": e["n_in"]} for e in evs]
    res["pulse_events_positive"] = sum(1 for e in evs if e["amp"] > 0)
    loo = []
    for i in range(len(evs)):
        ci = wc.combine(evs[:i] + evs[i + 1:])
        loo.append({"dropped_tc_btjd": evs[i]["tc"], **ppt(ci)})
    res["pulse_leave_one_out"] = loo
    res["pulse_loo_min_z"] = min(x["z"] for x in loo) if loo else None
    for label, keep in (("sectors_44_46", lambda s: s <= 46), ("sectors_71_72", lambda s: s >= 71)):
        sub = lcs_of(rows, keep)
        res["pulse_" + label] = ppt(wc.stack_at_phase(sub, tgt, PULSE_PHASE)[0]) if sub else None
        res["dip_" + label] = ppt(wc.stack_at_phase(sub, tgt, 0.0)[0]) if sub else None
    print("pulse", json.dumps(res["pulse_stack"]), "positive events", res["pulse_events_positive"], flush=True)

    # 2. KSPSAP
    rk = load_target(tgt, a.cache_dir, "KSPSAP_FLUX")
    lk = lcs_of(rk)
    res["kspsap"] = {"sectors": [s for s, _, _ in rk],
                     "pulse_at_0.4925": ppt(wc.stack_at_phase(lk, tgt, PULSE_PHASE)[0]) if lk else None,
                     "dip": ppt(wc.stack_at_phase(lk, tgt, 0.0)[0]) if lk else None,
                     "local_best_0.4825_0.5025": local_best(lk, tgt, PULSE_PHASE) if lk else None}
    print("kspsap", json.dumps(res["kspsap"]), flush=True)

    # 3. box widths
    res["widths"] = []
    for dh in WIDTHS_H:
        t2 = dict(tgt, dur_h=dh)
        res["widths"].append({"dur_h": dh, "at_0.4925": ppt(wc.stack_at_phase(lcs, t2, PULSE_PHASE)[0]),
                              "local_best": local_best(lcs, t2, PULSE_PHASE)})

    # 4. whole-orbit fixed-phase scan
    scan = full_scan(lcs, tgt)
    with open(os.path.join(a.out_dir, "phase_scan_full_6936.csv"), "w") as fh:
        fh.write("phase,amp_ppt,sigma_ppt,z,n_events\n")
        for r in scan:
            fh.write("%.4f,%.4f,%.4f,%.3f,%d\n" % r)
    zs = sorted((r[3] for r in scan), reverse=True)
    zp = [r[3] for r in scan if abs(r[0] - PULSE_PHASE) < 1e-6]
    others = [r[1] for r in scan if abs(r[0] - 0.5) > 0.03]
    res["full_scan"] = {"n_phases": len(scan), "z_at_pulse": zp[0] if zp else None,
                        "rank_of_pulse": (zs.index(zp[0]) + 1) if zp else None,
                        "max_z_outside_0.47_0.53": max((r[3] for r in scan if abs(r[0] - 0.5) > 0.03), default=None),
                        "mad_sigma_ppt_outside": wc.mad_sigma(others)}
    print("full scan", json.dumps(res["full_scan"]), flush=True)

    # 5. profiles
    for name, ph in (("pulse", PULSE_PHASE), ("dip", 0.0)):
        with open(os.path.join(a.out_dir, "profile_%s_6936.csv" % name), "w") as fh:
            fh.write("dt_hours,mean_ppt,sem_ppt,n\n")
            for r in profile(lcs, tgt, ph):
                fh.write("%.3f,%.4f,%.4f,%d\n" % r)

    # 6. DR3-predicted conjunction phase
    d = DR3["6936.01"]
    res["dr3_conjunction"] = {"offset_nominal": conj_offset(d["e"], d["omega"]),
                              "offset_mc": conj_offset_mc(d["e"], d["e_err"], d["omega"], d["omega_err"])}
    ph_dr3 = res["dr3_conjunction"]["offset_nominal"]
    res["dr3_conjunction"]["stack_at_nominal"] = ppt(wc.stack_at_phase(lcs, tgt, ph_dr3)[0])

    # 7. pulse vs white dwarf radius
    rt = radius_table()
    res["radius_table"] = rt
    res["r_wd_upper_2sigma_earth"] = {k: r_wd_upper(v[0], v[1]) for k, v in MEASURED.items()}
    with open(os.path.join(a.out_dir, "pulse_vs_wd_radius.csv"), "w") as fh:
        fh.write("r_wd_earth,impact_b,lens_ppt,occ_ppt,ld_factor,net_ppt,z_this_work,z_belzedar94\n")
        for r in rt:
            fh.write("%.2f,%.1f,%.4f,%.4f,%.4f,%.4f,%.2f,%.2f\n" % (r["r_wd_earth"], r["impact_b"], r["lens_ppt"],
                     r["occ_ppt"], r["ld_factor"], r["net_ppt"], r["z_this_work"], r["z_belzedar94"]))

    # 8. TOI-5761.01 at its DR3-predicted phase
    t5 = dict(wc.TARGETS[1])
    assert t5["toi"] == "5761.01"
    r5 = load_target(t5, a.cache_dir, "SAP_FLUX")
    l5 = lcs_of(r5)
    off5 = conj_offset(DR3["5761.01"]["e"], DR3["5761.01"]["omega"])
    res["toi5761"] = {"dr3_offset": off5, "stack_at_dr3_phase": ppt(wc.stack_at_phase(l5, t5, off5)[0]) if l5 else None}

    with open(os.path.join(a.out_dir, "diag_6936.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: res[k] for k in ("pulse_stack", "pulse_loo_min_z", "pulse_sectors_44_46",
                                          "pulse_sectors_71_72", "dr3_conjunction", "r_wd_upper_2sigma_earth",
                                          "toi5761")}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
