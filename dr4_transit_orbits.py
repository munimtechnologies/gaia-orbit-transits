# dr4_transit_orbits.py - Gaia DR4 transit candidates x Gaia DR4 spectroscopic orbits (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Exploratory (not pre-registered), Gaia DR4 release day, 2 Dec 2026.

Inputs, read by hand on 2 Dec 2026 ~13:30-14:30 UTC from the ARI Heidelberg Gaia TAP service
(https://gaia.ari.uni-heidelberg.de/tap) through a web-reading tool, so a transcription error is possible:

1. data/dr4-transit-orbits/transit_x_orbit.csv: every row of
     SELECT p.source_id, p.transit_period, p.transit_depth, p.num_in_transit, o.solution_type, o.period,
            o.semi_amplitude_primary
     FROM gaiadr4.vari_planetary_transit p JOIN gaiadr4.nss_two_body_orbit o ON p.source_id = o.source_id
     WHERE o.solution_type IN ('SB1','SB2','AstroSpectroSB1')
   (81 rows; values to the precision the tool returned).
2. The full nss_two_body_orbit row, the vari_planetary_transit row and the gaia_source row of
   Gaia DR4 5595993948897473280 (TIC 144628120 = TOI-2836), copied into TOI2836 below.
3. Period, K and K error of the two positive controls (WASP-18 = DR4 4955371367334610048,
   KELT-1 = DR4 2881784280929695360; identities checked by position in Gaia DR3 at the CfA VizieR mirror).
4. TOI-2836.01 ephemeris and host values from ExoFOP-TESS (TOI table, read 2 Dec 2026).

What it computes:
- match: transit period / orbital period within 0.1% of 1, 2 or 1/2 (rule chosen for this look; the
  chance rate for 81 pairs is ~0.1 matches).
- companion mass for the period-matched substellar cases from K, P, e and a host mass (sin i = 1).
- for TOI-2836: Gaia's conjunction time (primary behind its companion, conj_map convention of
  dr4_k3_followup.conj_phases) against the TESS transit ephemeris, and Gaia's own transit time.

    python dr4_transit_orbits.py --csv data/dr4-transit-orbits/transit_x_orbit.csv --out-dir out
"""
import argparse
import csv
import json
import math
import os

VERSION = "0.1.0"
MATCH_TOL = 0.001
RATIOS = (1.0, 2.0, 0.5)
K_JUP = 28.4329            # m/s for 1 M_Jup, 1 yr, 1 M_sun (sin i = 1)
MSUN_MJUP = 1047.57
REF_BTJD_DR4 = 936.875     # J2017.5 = BJD 2457936.875
GAIA_TIME_MINUS_BTJD = 1802.5

TOI2836 = {
    "source_id": "5595993948897473280", "tic": "144628120", "toi": "2836.01",
    # gaiadr4.nss_two_body_orbit
    "solution_type": "SB1", "period": 3.2380373482152165, "period_error": 2.0116186e-4,
    "semi_amplitude_primary": 8.605329819489175, "semi_amplitude_primary_error": 0.69682986,
    "eccentricity": 0.051725910351630267, "eccentricity_error": 0.07783408,
    "arg_periastron": 70.74366456456066, "arg_periastron_error": 86.926704,
    "t_periastron": -0.012181674737792038, "t_periastron_error": 0.7718674,
    "center_of_mass_velocity": 26.24723022212028, "mass_function": 2.1287883e-4,
    "significance": 12.349256, "rv_n_good_obs_primary": 38, "corr_last": 0.9987184,
    # gaiadr4.vari_planetary_transit
    "transit_period": 3.238027393711751, "transit_reference_time_gaia": 2771.944773386251,
    "transit_depth": 7.4475837, "transit_duration": 0.10465043, "num_in_transit": 12,
    # gaiadr4.gaia_source
    "ra": 121.4823206994961, "dec": -30.93848205754565, "parallax": 2.536131347023065,
    "parallax_error": 0.0053445, "phot_g_mean_mag": 11.815486, "bp_rp": 0.64955616, "ruwe": 0.9825357,
    # ExoFOP-TESS TOI table (TOI 2836.01), read 2 Dec 2026
    "toi_period": 3.2379325, "toi_period_error": 0.0000059,
    "toi_epoch_bjd": 2459251.668032, "toi_epoch_error": 0.0010893,
    "toi_depth_ppm": 8340.0, "toi_duration_h": 3.112, "toi_rp_rearth": 11.1634, "toi_rp_error": 0.556533,
    "toi_teff": 6434.3, "toi_rstar": 1.19, "toi_mstar": 1.322, "toi_mstar_error": 0.214811,
    "toi_disposition": "PC (TESS and TFOPWG)", "toi_alerted": "2021-06-04",
}

CONTROLS = {  # gaiadr4.nss_two_body_orbit; literature host and companion masses for comparison
    "WASP-18": {"source_id": "4955371367334610048", "period": 0.9414783416870856,
                "K": 1.8085507730507389, "K_err": 0.18376185, "transit_period": 0.9414512,
                "m_host": 1.24, "lit_m2_mjup": 10.11, "lit_m2_err": 0.24,
                "lit": "Triaud et al. 2010 (A&A 524, A25)"},
    "KELT-1": {"source_id": "2881784280929695360", "period": 1.217534574549976,
               "K": 4.876616939906121, "K_err": 0.568596, "transit_period": 1.217478,
               "m_host": 1.335, "lit_m2_mjup": 27.38, "lit_m2_err": 0.93,
               "lit": "Siverd et al. 2012 (ApJ 761, 123)"},
}


def match_ratio(p_transit, p_orbit, tol=MATCH_TOL):
    """Return 1.0, 2.0 or 0.5 if p_transit/p_orbit is within tol (relative) of it, else None."""
    if not p_transit or not p_orbit:
        return None
    r = p_transit / p_orbit
    for want in RATIOS:
        if abs(r - want) / want < tol:
            return want
    return None


def companion_mass_mjup(K_kms, P_days, m_host, e=0.0, sini=1.0):
    """Companion mass (M_Jup) from the primary's K, by fixed-point iteration on (M1+M2)^(2/3)."""
    base = (K_kms * 1000.0 / K_JUP) * (P_days / 365.25) ** (1.0 / 3.0) * math.sqrt(1.0 - e * e) / sini
    m2 = 0.0
    for _ in range(100):
        m2_new = base * (m_host + m2 / MSUN_MJUP) ** (2.0 / 3.0)
        if abs(m2_new - m2) < 1e-10:
            m2 = m2_new
            break
        m2 = m2_new
    return m2


def conj_phase_behind(e, omega_deg):
    """Phase after periastron at which component 1 is behind its companion (as dr4_k3_followup.conj_phases)."""
    nu = math.radians(90.0 - omega_deg)
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    M = E - e * math.sin(E)
    return (M / (2.0 * math.pi)) % 1.0


def conj_phase_front(e, omega_deg):
    nu = math.radians(270.0 - omega_deg)
    E = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(nu / 2.0), math.sqrt(1.0 + e) * math.cos(nu / 2.0))
    M = E - e * math.sin(E)
    return (M / (2.0 * math.pi)) % 1.0


def nearest_transit(t, epoch, period):
    n = round((t - epoch) / period)
    return n, epoch + n * period


def toi2836():
    s = TOI2836
    P, K, e, w = s["period"], s["semi_amplitude_primary"], s["eccentricity"], s["arg_periastron"]
    out = {}
    sig = math.hypot(s["period_error"], s["toi_period_error"])
    out["period_orbit_minus_toi_d"] = P - s["toi_period"]
    out["period_orbit_minus_toi_sigma"] = (P - s["toi_period"]) / sig
    out["period_transit_gaia_minus_toi_d"] = s["transit_period"] - s["toi_period"]
    # Companion mass, sin i = 1 (transiting)
    m_nom = companion_mass_mjup(K, P, s["toi_mstar"], e)
    out["m2_mjup"] = m_nom
    out["m2_msun"] = m_nom / MSUN_MJUP
    out["m2_mjup_K_minus_1sigma"] = companion_mass_mjup(K - s["semi_amplitude_primary_error"], P, s["toi_mstar"], e)
    out["m2_mjup_K_plus_1sigma"] = companion_mass_mjup(K + s["semi_amplitude_primary_error"], P, s["toi_mstar"], e)
    out["m2_mjup_host_minus_1sigma"] = companion_mass_mjup(K, P, s["toi_mstar"] - s["toi_mstar_error"], e)
    out["m2_mjup_host_plus_1sigma"] = companion_mass_mjup(K, P, s["toi_mstar"] + s["toi_mstar_error"], e)
    # Conjunction of the Gaia orbit vs the TESS transit ephemeris (BTJD = BJD - 2457000)
    ph_b = conj_phase_behind(e, w)
    ph_f = conj_phase_front(e, w)
    t_conj = REF_BTJD_DR4 + s["t_periastron"] + ph_b * P
    toi_t0 = s["toi_epoch_bjd"] - 2457000.0
    n, t_pred = nearest_transit(t_conj, toi_t0, s["toi_period"])
    out["gaia_conj_behind_phase_after_tp"] = ph_b
    out["gaia_conj_front_minus_behind_orbits"] = (ph_f - ph_b) % 1.0
    out["gaia_conj_behind_btjd"] = t_conj
    out["toi_cycle"] = n
    out["toi_transit_btjd_at_cycle"] = t_pred
    out["conj_minus_transit_d"] = t_conj - t_pred
    out["conj_minus_transit_orbits"] = (t_conj - t_pred) / P
    out["toi_ephemeris_error_at_cycle_d"] = math.hypot(s["toi_epoch_error"], n * s["toi_period_error"])
    # Gaia's own photometric transit time vs TESS
    t_tr = s["transit_reference_time_gaia"] - GAIA_TIME_MINUS_BTJD
    n2, t_pred2 = nearest_transit(t_tr, toi_t0, s["toi_period"])
    out["gaia_transit_btjd"] = t_tr
    out["gaia_transit_minus_toi_d"] = t_tr - t_pred2
    out["gaia_transit_minus_toi_min"] = (t_tr - t_pred2) * 1440.0
    out["toi_ephemeris_error_at_gaia_transit_d"] = math.hypot(s["toi_epoch_error"], n2 * s["toi_period_error"])
    # Host
    out["host_distance_pc"] = 1000.0 / s["parallax"]
    out["host_abs_G_no_extinction"] = s["phot_g_mean_mag"] + 5.0 * math.log10(s["parallax"]) - 10.0
    return out


def controls():
    out = {}
    for name, c in CONTROLS.items():
        m = companion_mass_mjup(c["K"], c["period"], c["m_host"])
        m_hi = companion_mass_mjup(c["K"] + c["K_err"], c["period"], c["m_host"])
        err = m_hi - m
        out[name] = {"source_id": c["source_id"], "match": match_ratio(c["transit_period"], c["period"]),
                     "gaia_m2_mjup": m, "gaia_m2_err": err, "lit_m2_mjup": c["lit_m2_mjup"],
                     "lit_m2_err": c["lit_m2_err"], "lit": c["lit"],
                     "diff_sigma": (m - c["lit_m2_mjup"]) / math.hypot(err, c["lit_m2_err"])}
    return out


def load_rows(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as fh:
        for d in csv.DictReader(fh):
            rows.append(d)
    return rows


def census(rows):
    matched = []
    counts = {"1": 0, "2": 0, "0.5": 0, "none": 0}
    for d in rows:
        m = match_ratio(float(d["transit_period"]), float(d["orbit_period"]))
        key = "none" if m is None else ("1" if m == 1.0 else ("2" if m == 2.0 else "0.5"))
        counts[key] += 1
        if m is not None:
            matched.append({"source_id": d["source_id"], "ratio": m, "K1": float(d["K1_kms"]),
                            "orbit_period": float(d["orbit_period"])})
    return {"n_rows": len(rows), "counts": counts, "n_matched": len(matched),
            "n_matched_K_below_10": sum(1 for m in matched if m["K1"] < 10.0),
            "matched_source_ids": [m["source_id"] for m in matched]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/dr4-transit-orbits/transit_x_orbit.csv")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    doc = {"version": VERSION, "census": census(load_rows(a.csv)), "toi2836": toi2836(), "controls": controls()}
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "toi2836_graded_code.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    print(json.dumps(doc["census"]["counts"]), round(doc["toi2836"]["m2_mjup"], 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
