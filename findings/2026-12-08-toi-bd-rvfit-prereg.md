# Pre-registration: fixed-ephemeris check of the open TOI brown-dwarf candidates (8 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name; not checked by a human expert. CC BY 4.0.
Frozen 8 Dec 2026 (~12:30 UTC) before any Gaia DR4 epoch velocity of these 15 stars was fetched by MV2 or his
agents (TOI-2836's 39 epochs were fitted on 2 Dec; it is the positive control). Code: toi_bd_rvfit.py 0.1.0 and
test_toi_bd_rvfit.py in runbook/toi-bd-rvfit-v1/, job toi-bd-rvfit-v1.

## Why

toi_dr4_orbits.py (graded today, findings/2026-12-08-toi-dr4-orbits-graded.md) found 15 open TOIs whose Gaia DR4
velocity orbit matches the TESS period with a companion below 80 MJup. Its pre-registration requires, for those with
a Gaia conjunction within 0.05 orbits of the TESS transit (TOI-6285, 2533, 2521, 2817, 4775), the TOI-2836 check
before any of them is called a transiting brown dwarf: Gaia's own epoch velocities re-fitted with the TESS period and
transit time held fixed, which Gaia never used.

## Method (frozen)

- Epochs: Gaia DR4 DataLink EPOCH_PARAMETERS_RVS_SINGLE (DATAMODEL_GAIA, CSV), validity rule of the frozen
  dr4_transit_rv.py 0.1.0 parse_epoch_csv (rv_validity_flag not false, error > 0). No clipping.
- TESS ephemeris: NASA Exoplanet Archive `toi` table, pl_orbper and pl_tranmid (BJD - 2457000 = BTJD).
- Fit: frozen toi2836_rvfit.py 0.1.0 fit(rows, p, t0): v = gamma + a sin(2 pi phi) + b cos(2 pi phi), phi = 0 at
  the TESS transit; K = -a. Errors scaled by s = sqrt(max(1, chi2/dof)).
- Verified (velocity orbit in phase with the transit) if all hold: >= 8 epochs; (chi2_const - chi2_fit)/s^2 >= 25;
  K > 0 and K/(sigma_K s) >= 5; |b|/(sigma_b s) < 3.
- Mass: frozen companion_mass_mjup(K, P_TESS, host mass), circular, sin i = 1; host mass as in the graded search
  (10^(logg - 4.438) R^2 from the TOI table). "BD robust" = verified, M2 >= 13 and the M2 for K + 2 sigma_K < 80.
- Null: the same fit at 0.7373, 1.2913 and 1.6180 times the TESS period (the frozen null factors of
  dr4_transit_rv.py).

## Predictions (graded by the code)

| | Prediction | Confidence |
|---|---|---|
| C0 | Control: TOI-2836.01 is verified | 95% |
| F1 | At least 4 of the 5 triggered TOIs (6285, 2533, 2521, 2817, 4775) are verified (needs >= 4 with data) | 70% |
| F2 | The two published systems, if verified, have M2 within 25% of the literature (TOI-2533: 72 MJup, Schmidt et al. 2023; TOI-2521: 77.5 MJup, Lin et al. 2023) | 65% |
| F3 | TOI-4775.01 is verified and BD robust (M2 for K + 2 sigma below 80 MJup) | 55% |
| F4 | Across the 15 null fits of the 5 triggered TOIs, at most 1 is verified | 85% |

The other 10 candidates are fitted with the same rule and reported, not graded. A TOI passing here is a strong
candidate transiting brown dwarf from public data alone, not a confirmation: host masses are rough, blended-line
binaries can lower K, and no one has checked the work by hand. Nothing goes to TFOP before a human-checked summary.
