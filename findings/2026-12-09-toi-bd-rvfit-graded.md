# toi-bd-rvfit-v1 graded: Gaia DR4 epoch velocities weigh brown dwarfs among TESS candidates

MV2, Munim, Inc. (mv2@munimtech.com). Carried out by AI agents working in MV2's name; no human expert has checked it. CC BY 4.0.

Pre-registration: `findings/2026-12-08-toi-bd-rvfit-prereg.md` (frozen 8 Dec 2026 ~12:30 UTC, before any epoch velocity of the 15 target stars was fetched; TOI-2836 is the positive control from 2 Dec). Code: `runbook/toi-bd-rvfit-v1/` (toi_bd_rvfit.py 0.1.0, frozen fit from toi2836_rvfit.py 0.1.0, epoch validity from dr4_transit_rv.py 0.1.0).

## How it ran

The shared compete queue was memory-starved, so the frozen job ran unchanged on the Dell (Python 3.11.9, no Docker) on 8 Dec 2026 15:11-15:20 UTC. Steps: fetch_frozen.py (frozen modules, SHA-256 checked), 25 unit tests, then the fit. Exit codes 0/0/0. Frozen hashes: toi2836_rvfit.py 59f608f3..., dr4_transit_rv.py 48d93a4f... (full values in `data/toi-bd-rvfit/run_summary.json`). Results: `data/toi-bd-rvfit/toi_bd_rvfit.json`; the fit log: `data/toi-bd-rvfit/step3_log.txt`. Nothing in the code or thresholds was changed after the data arrived.

## Grades (all code-graded)

| Prediction | Threshold | Result | Verdict |
|---|---|---|---|
| C0 (95%) | control TOI-2836.01 verified | verified, K = 8.42 +/- 0.65 km/s, 76.5 +/- 6.2 MJup | PASS |
| F1 (70%) | >= 4 of the 5 triggered TOIs verified | 5 of 5 (6285, 2533, 2521, 2817, 4775) | PASS |
| F2 (65%) | published masses within 25% | TOI-2533.01: 74.4 vs 72.0; TOI-2521.01: 66.0 vs 77.5 (-15%) | PASS |
| F3 (55%) | TOI-4775.01 verified and BD robust | verified, 36.3 +/- 4.6 MJup, +2 sigma = 45.6 < 80 | PASS |
| F4 (85%) | <= 1 of 15 null-period fits verified | 0 of 15 | PASS |

"Verified" = >= 8 epochs, delta chi2 / s^2 >= 25, K > 0 at >= 5 sigma, cosine term |b| < 3 sigma, all at the TESS period and transit time. Masses: circular, sin i = 1, host mass from the TOI-table logg and radius.

## All 16 fits

| TOI | n | K (km/s) | K sig | b sig | M2 (MJup) | +2 sigma | host (Msun) | status |
|---|---|---|---|---|---|---|---|---|
| 4775.01 | 58 | 4.29 +/- 0.53 | 8.0 | 1.7 | 36.3 +/- 4.6 | 45.6 | 1.40 | verified, BD robust |
| 138.01 | 73 | 1.42 +/- 0.14 | 10.3 | 1.1 | 13.1 +/- 1.3 | 15.7 | 1.02 | verified, BD robust (APC) |
| 852.01 | 28 | 5.68 +/- 0.56 | 10.2 | 2.7 | 48.2 +/- 4.9 | 58.0 | 0.97 | verified, BD robust; published 53.7 +/- 1.4 (Carmichael+2021) |
| 299.01 | 68 | 5.66 +/- 0.67 | 8.5 | 1.1 | 51.0 +/- 6.2 | 63.6 | 0.99 | verified, BD robust |
| 1818.01 | 36 | 5.26 +/- 0.61 | 8.6 | 1.0 | 53.0 +/- 6.3 | 65.7 | 1.20 | verified, BD robust |
| 6974.01 | 29 | 5.91 +/- 0.59 | 10.0 | 1.6 | 60.6 +/- 6.3 | 73.3 | 1.02 | verified, BD robust |
| 6218.01 | 46 | 8.78 +/- 0.55 | 16.0 | 1.0 | 61.7 +/- 4.1 | 69.9 | 0.69 | verified, BD robust |
| 2521.01 | 40 | 8.59 +/- 0.43 | 20.2 | 0.6 | 66.0 +/- 3.4 | 72.9 | 0.76 | verified, BD robust; published 77.5 (Lin+2023) |
| 6285.01 | 30 | 5.90 +/- 0.42 | 14.2 | 0.4 | 70.1 +/- 5.1 | 80.3 | 1.36 | verified, not robust |
| 2817.01 | 46 | 7.22 +/- 0.78 | 9.2 | 1.8 | 70.9 +/- 8.0 | 87.1 | 1.06 | verified, not robust |
| 2533.01 | 71 | 6.95 +/- 0.55 | 12.7 | 0.8 | 74.4 +/- 6.1 | 86.6 | 1.17 | verified; published 72 (Schmidt+2023) |
| 2836.01 | 39 | 8.42 +/- 0.65 | 12.9 | 0.8 | 76.5 +/- 6.2 | 88.9 | 1.32 | verified (control) |
| 1719.01 | 40 | 0.58 +/- 0.17 | 3.4 | 1.5 | 4.4 +/- 1.3 | 7.0 | 1.15 | not verified (K < 5 sigma) |
| 6887.01 | 31 | 4.03 +/- 1.32 | 3.1 | 4.8 | 42.5 +/- 14.2 | 71.4 | 1.18 | not verified (out of phase) |
| 1139.01 | 37 | -4.86 +/- 0.61 | -8.0 | 1.6 | - | - | 1.94 | not verified: anti-phase (K < 0 at 8 sigma) |
| 6117.01 | 52 | 5.44 +/- 0.62 | 8.8 | 4.4 | 66.4 +/- 7.8 | 82.2 | 1.18 | not verified (out of phase, b at 4.4 sigma) |

Scaled errors (s = sqrt(max(1, chi2/dof))). Reduced chi2 of the verified fits 0.41-1.80.

## What this means

- Gaia DR4's own velocities, fitted at the TESS ephemeris, verify 12 of 16 TESS candidates as companions of 13-77 MJup. Eight (4775, 138, 299, 1818, 6974, 6218, 6285, 2817) have no published mass that we could find (searches 9 Dec 2026, see the article's prior-work list).
- TOI-4775.01 (TIC 412521892, Gaia DR4 5619470446285405312): 36.3 +/- 4.6 MJup, the lightest verified companion, near-grazing transit (b ~ 0.90, see `findings/2026-12-08-toi4775-vetting.md`), P = 2.4732 d, host Teff 6,643 K. Host mass 1.40 +/- 0.23 Msun (TIC): the companion mass scales as M*^(2/3), so 32-40 MJup over that range.
- TOI-138.01 at 13.1 +/- 1.3 MJup sits on the deuterium-burning line; its disposition is APC and the fit's reduced chi2 is 1.8. Worth a look but not a headline.
- TOI-1139.01 is anti-phase: the velocity curve is real (8 sigma) but the TESS event falls at the wrong conjunction. Either the TESS event is a secondary eclipse of a stellar companion (host 1.9 Msun, depth 1,054 ppm) or the ephemeris is aliased. Not a brown dwarf.
- The three published systems come out at 48 vs 53.7 (TOI-852), 66 vs 77.5 (TOI-2521) and 74 vs 72 (TOI-2533) MJup. Our masses lean low by about 10%, consistent with the crude host masses and sin i = 1.

## Honest limits

Host masses from TOI-table logg and radius are rough (20-30%). Circular orbits and sin i = 1 are assumed (transiting, so sin i is within a few percent of 1). Blended-line binaries would suppress K. No spectrum other than Gaia's has been fitted. "Verified" here means a strong public-data candidate, not a confirmation; independent spectroscopy is still needed. Nothing goes to TFOP until a human has checked the summary.

## Deviations

None. The job ran on the Dell instead of the compete queue (transport only; same frozen files, hashes recorded). The queued copy may run later as a repeat.
