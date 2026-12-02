# toi2836_rvfit.py - TOI-2836: Gaia DR4 epoch radial velocities fitted with the TESS ephemeris held fixed
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Second check of the Gaia DR4 mass of TESS candidate TOI-2836.01 (TIC 144628120, Gaia DR4 5595993948897473280).

Gaia's own SB1 pipeline fitted period, phase, K and eccentricity to the star's velocities. Here the 39 epoch
velocities (Gaia DR4 DataLink product EPOCH_PARAMETERS_RVS_SINGLE, read 2 Dec 2026) are fitted with the period
and transit time taken from TESS alone (ExoFOP TOI 2836.01: P = 3.2379325 d, T0 = BJD 2459251.668032), which
Gaia never used. Model (circular orbit, phase 0 = TESS transit):

    v(phi) = gamma + a sin(2 pi phi) + b cos(2 pi phi)

A star whose companion transits at phi = 0 has v = gamma - K sin(2 pi phi), so a = -K and b = 0. A fitted b
far from 0 would mean Gaia's velocity orbit is out of phase with the TESS transit (a spurious orbit or a
different body). The fit is weighted linear least squares; errors are formal (from the normal matrix).

    python toi2836_rvfit.py --csv data/dr4-transit-orbits/toi2836_epoch_rv.csv --out-dir out
"""
import argparse
import csv
import json
import math
import os

VERSION = "0.1.0"
GAIA_TIME_MINUS_BTJD = 1802.5           # Gaia time (BJD - 2455197.5) -> BTJD (BJD - 2457000)
TOI_P = 3.2379325                       # ExoFOP TOI 2836.01
TOI_P_ERR = 0.0000059
TOI_T0_BTJD = 2459251.668032 - 2457000.0
TOI_T0_ERR = 0.0010893
HOST_M = 1.322                          # TIC 8.2 via ExoFOP, solar masses
HOST_M_ERR = 0.214811
K_JUP = 28.4329                         # m/s for 1 M_Jup, P = 1 yr, M = 1 M_sun, sin i = 1
MSUN_MJUP = 1047.57
NS_PER_DAY = 86400.0e9


def load(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for d in csv.DictReader(fh):
            rows.append({"t": float(d["obs_time_rv"]), "v": float(d["radial_velocity"]),
                         "e": float(d["radial_velocity_error"]),
                         "valid": d.get("rv_validity_flag", "true").strip().lower() == "true",
                         "bary_ns": float(d.get("obs_time_bary_corr_ns") or 0.0)})
    return rows


def phase(t_gaia, p=TOI_P, t0=TOI_T0_BTJD):
    """TESS transit phase in [0, 1) of a Gaia-time epoch."""
    x = (t_gaia - GAIA_TIME_MINUS_BTJD - t0) / p
    return x - math.floor(x)


def solve3(m, y):
    """Solve a 3x3 linear system by Gaussian elimination with partial pivoting."""
    a = [list(m[i]) + [y[i]] for i in range(3)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(a[r][c]))
        a[c], a[piv] = a[piv], a[c]
        for r in range(3):
            if r != c:
                f = a[r][c] / a[c][c]
                for k in range(c, 4):
                    a[r][k] -= f * a[c][k]
    return [a[i][3] / a[i][i] for i in range(3)]


def inverse3(m):
    cols = [solve3(m, [1.0 if i == j else 0.0 for i in range(3)]) for j in range(3)]
    return [[cols[j][i] for j in range(3)] for i in range(3)]


def fit(rows, p=TOI_P, t0=TOI_T0_BTJD, use_bary=False):
    n = [[0.0] * 3 for _ in range(3)]
    y = [0.0] * 3
    svv = sw = swv = 0.0
    for r in rows:
        t = r["t"] + (r["bary_ns"] / NS_PER_DAY if use_bary else 0.0)
        th = 2.0 * math.pi * phase(t, p, t0)
        f = (1.0, math.sin(th), math.cos(th))
        w = 1.0 / (r["e"] * r["e"])
        for i in range(3):
            y[i] += w * f[i] * r["v"]
            for j in range(3):
                n[i][j] += w * f[i] * f[j]
        svv += w * r["v"] * r["v"]
        sw += w
        swv += w * r["v"]
    gamma, a, b = solve3(n, y)
    cov = inverse3(n)
    chi2 = svv - (gamma * y[0] + a * y[1] + b * y[2])
    chi2_const = svv - swv * swv / sw
    k_fixed = -a
    k_free = math.hypot(a, b)
    theta0 = math.atan2(b, -a)                 # v = gamma - K sin(2 pi (phi - phi0))
    phi0 = theta0 / (2.0 * math.pi)
    sig_phi0 = math.sqrt(cov[2][2]) / k_free / (2.0 * math.pi)
    return {"n": len(rows), "sums": {"sw": sw, "sws": n[0][1], "swc": n[0][2], "swss": n[1][1], "swsc": n[1][2],
                                     "swcc": n[2][2], "swv": swv, "swvs": y[1], "swvc": y[2], "swvv": svv},
            "gamma_kms": gamma, "gamma_err_kms": math.sqrt(cov[0][0]),
            "a_kms": a, "a_err_kms": math.sqrt(cov[1][1]), "b_kms": b, "b_err_kms": math.sqrt(cov[2][2]),
            "K_kms": k_fixed, "K_err_kms": math.sqrt(cov[1][1]), "K_free_phase_kms": k_free,
            "b_over_err": b / math.sqrt(cov[2][2]),
            "rv_conjunction_minus_tess_transit_orbits": phi0,
            "rv_conjunction_minus_tess_transit_hours": phi0 * p * 24.0,
            "rv_conjunction_error_hours": sig_phi0 * p * 24.0,
            "chi2": chi2, "dof": len(rows) - 3, "chi2_reduced": chi2 / (len(rows) - 3),
            "chi2_constant_only": chi2_const, "delta_chi2_orbit": chi2_const - chi2}


def companion_mass_mjup(K_kms, P_days, m_host, e=0.0, sini=1.0):
    """Companion mass (M_Jup) from the primary's K, by fixed-point iteration on (M1+M2)^(2/3)."""
    base = (K_kms * 1000.0 / K_JUP) * (P_days / 365.25) ** (1.0 / 3.0) * math.sqrt(1.0 - e * e) / sini
    m2 = 0.0
    for _ in range(200):
        m2_new = base * (m_host + m2 / MSUN_MJUP) ** (2.0 / 3.0)
        if abs(m2_new - m2) < 1e-10:
            return m2_new
        m2 = m2_new
    return m2


def binned(rows, nbins=10):
    out = []
    for k in range(nbins):
        lo, hi = k / nbins, (k + 1) / nbins
        sel = [r for r in rows if lo <= phase(r["t"]) < hi]
        if not sel:
            continue
        sw = sum(1.0 / r["e"] ** 2 for r in sel)
        mean = sum(r["v"] / r["e"] ** 2 for r in sel) / sw
        out.append({"phase_lo": lo, "phase_mean": sum(phase(r["t"]) for r in sel) / len(sel), "n": len(sel),
                    "rv_mean_kms": mean, "rv_mean_err_kms": 1.0 / math.sqrt(sw)})
    return out


def model_curve(gamma, a, b, step=0.05):
    pts = []
    n = int(round(1.0 / step))
    for i in range(n + 1):
        ph = i * step
        pts.append([round(ph, 4), gamma + a * math.sin(2 * math.pi * ph) + b * math.cos(2 * math.pi * ph)])
    return pts


def run(rows):
    res = fit(rows)
    res_bary = fit(rows, use_bary=True)
    k, ke = res["K_kms"], res["K_err_kms"]
    mass = {"m2_mjup": companion_mass_mjup(k, TOI_P, HOST_M),
            "m2_mjup_K_minus_1sigma": companion_mass_mjup(k - ke, TOI_P, HOST_M),
            "m2_mjup_K_plus_1sigma": companion_mass_mjup(k + ke, TOI_P, HOST_M),
            "m2_mjup_host_minus_1sigma": companion_mass_mjup(k, TOI_P, HOST_M - HOST_M_ERR),
            "m2_mjup_host_plus_1sigma": companion_mass_mjup(k, TOI_P, HOST_M + HOST_M_ERR)}
    mass["m2_msun"] = mass["m2_mjup"] / MSUN_MJUP
    return {"version": VERSION, "fit": res,
            "fit_with_bary_corr_added": {"K_kms": res_bary["K_kms"], "b_kms": res_bary["b_kms"],
                                         "chi2": res_bary["chi2"]},
            "mass": mass, "binned": binned(rows),
            "model_curve": model_curve(res["gamma_kms"], res["a_kms"], res["b_kms"])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/dr4-transit-orbits/toi2836_epoch_rv.csv")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    doc = run(load(a.csv))
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "toi2836_rvfit_code.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    f = doc["fit"]
    print("K = %.3f +- %.3f km/s, b = %.3f +- %.3f, chi2 = %.2f/%d, M2 = %.2f MJup"
          % (f["K_kms"], f["K_err_kms"], f["b_kms"], f["b_err_kms"], f["chi2"], f["dof"], doc["mass"]["m2_mjup"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
