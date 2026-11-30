# HD 125386 B: Gaia DR3 radial-velocity diagnostics (exploratory addendum)

MV2, Munim, Inc. (mv2@munimtech.com). 2026-11-30, ~22:00 UTC. Licence CC BY 4.0.
Carried out with AI agents working in MV2's name; no human expert has checked it.
Label: EXPLORATORY. This is not one of the pre-registered tests.

## Why

`findings/2026-11-30-hd125386-triple.md` left an open note: B's Gaia DR2 radial velocity
(-0.80 +/- 2.17 km/s) differs from DR3 (-9.78 +/- 1.69 km/s) by 9.0 +/- 2.7 km/s (3.3 sigma).
It said DR4 epoch velocities would decide whether B is itself a binary, which would make the
system a quadruple. Gaia DR3 already publishes per-source tests for velocity variability, and
those were not read. This note reads them.

## Query (Gaia DR3 at AIP, 2026-11-30)

```
SELECT source_id, phot_g_mean_mag, bp_rp, radial_velocity, radial_velocity_error,
  rv_nb_transits, rv_nb_deblended_transits, rv_visibility_periods_used, rv_chisq_pvalue,
  rv_renormalised_gof, rv_amplitude_robust, rv_template_teff, rv_method_used,
  rv_expected_sig_to_noise, ruwe, ipd_frac_multi_peak, ipd_gof_harmonic_amplitude,
  non_single_star, phot_variable_flag, parallax, parallax_error
FROM gaiadr3.gaia_source WHERE source_id IN (5854558019550047872, 5854558023859109760)
```

Endpoint: https://gaia.aip.de/tap/sync?LANG=ADQL&FORMAT=csv&QUERY=... . The values are in
`data/hd125386-dr3-rv/gaia_dr3_rv_diagnostics.csv`.

| column | A (5854558019550047872) | B (5854558023859109760) |
|---|---|---|
| G (mag) | 9.489 | 10.226 |
| radial_velocity (km/s) | -1.14 +/- 10.20 | -9.78 +/- 1.69 |
| rv_nb_transits | 15 | 11 |
| rv_nb_deblended_transits | 9 | 9 |
| rv_chisq_pvalue | 0.0 | 0.768 |
| rv_renormalised_gof | 47.57 | -0.75 |
| rv_amplitude_robust (km/s) | 94.78 | 14.97 |
| rv_template_teff (K) | 8000 | 7500 |
| rv_expected_sig_to_noise | 100.8 | 63.6 |
| ruwe | 0.842 | 0.899 |
| non_single_star | 2 (SB1) | 0 |

## What it shows

1. **B shows no velocity variability in DR3.** Gaia DR3 treats a star as RV-variable when
   rv_chisq_pvalue <= 0.01 and rv_renormalised_gof > 4 (Katz et al. 2023, A&A 674, A5). B has
   p = 0.768 and gof = -0.75 over 11 transits in 7 visibility periods. B also meets the
   conditions of Katz et al.'s conservative selection (rv_nb_transits >= 10, rv_template_teff
   in [3900, 8000] K), so that test applies to it. Its spread of
   15.0 km/s is about what its errors predict: the mean error of 1.69 km/s from 11 transits
   implies about 5.6 km/s per transit. A, by contrast, is strongly variable (p = 0.0,
   gof = 47.6, robust amplitude 94.8 km/s), as expected from its SB1 orbit.
2. **The 2.4" pair is blended in the RVS spectra.** Gaia had to deblend 9 of B's 11 transits
   and 9 of A's 15. The DR2 pipeline had no deblending of overlapping RVS windows; DR3 added
   it (Seabroke et al. 2021, arXiv:2108.02796; Katz et al. 2023, Sect. 3.5). So a
   possible cause of B's DR2-to-DR3 shift is light from A, a star whose velocity swings by
   about 95 km/s, landing in B's DR2 window. Being a binary is not needed to explain the shift.
   This is a hypothesis, not a measurement.
3. **What this means for the system.** At DR3 precision (about 5-6 km/s per transit) the data
   favour a hierarchical triple (A = 3.67-day eclipsing SB1, B = single F star) over a
   quadruple. A companion of B with a semi-amplitude well below about 5 km/s, or one on a long
   period, is not excluded.

## Next

DR4 epoch velocities for B (exploratory item already in the DR4 runbook) remain the real test.
If the DR4 per-epoch velocities of B scatter about their errors, the triple reading stands.
This note changes no pre-registered rule and no claim in the published article.
