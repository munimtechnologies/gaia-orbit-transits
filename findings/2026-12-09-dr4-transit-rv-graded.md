# dr4-transit-rv-v7 graded: Gaia DR4 epoch velocities for all 1,007 Gaia transit candidates

MV2, Munim, Inc. (mv2@munimtech.com). Carried out by AI agents working in MV2's name; no human expert has checked it. CC BY 4.0.

Pre-registration: `findings/2026-12-02-dr4-transit-rv-prereg.md` (frozen 2 Dec 2026). Code: dr4_transit_rv.py 0.1.0 (frozen; later versions v2-v7 changed only the transport layer, see `findings/2026-12-08-toi-dr4-transport-v7.md`). Job: compete `dr4-transit-rv-v7`, Blade, 8 Dec 19:46 to 9 Dec 01:15 UTC, 5.4 h, peak 0.04 GB. Results in `data/dr4-transit-rv/`.

## Sample

All 1,007 rows of `gaiadr4.vari_planetary_transit` (Binnenfeld et al. 2026, arXiv:2612.03385) joined to gaia_source; 100 of them have an nss_two_body_orbit row. Epoch velocities from DataLink (EPOCH_PARAMETERS_RVS_SINGLE), validity flag true and error > 0, fitted at the Gaia transit period and reference time: 895 have >= 8 valid epochs, 112 too few, 0 fetch failures.

## Grades (code-graded)

| Prediction | Threshold | Result | Verdict |
|---|---|---|---|
| T1 | >= 850 of 1,007 with >= 8 valid epochs | 895 | PASS |
| T2 | >= 90% of candidates with a period-matched SB1 (K >= 5 sigma) are in-phase with K within 3 sigma of the pipeline K | 17 of 21 (81%) | FAIL |
| T3 | >= 20 candidates without a matched orbit are in-phase stellar (>= 80 MJup) | 8 of 871 | FAIL |
| T4 | in-phase rate at three wrong periods < 20% of the rate at the true period | 0.0% vs 0.92% | PASS |
| T5 | >= 90% of known planets (< 13 MJup) are not in-phase >= 13 MJup | 62 of 62 | PASS |
| T6 | >= 1 candidate without a matched orbit is in-phase at 13-80 MJup | 0 | FAIL |

## Census

| status | count |
|---|---|
| no detection | 863 |
| in-phase | 25 (22 stellar, 2 brown dwarf, 1 planet-mass) |
| anti-phase | 2 |
| out-of-phase | 5 |
| too few epochs | 112 |

Stellar companion excluded at 2 sigma (K upper limit gives < 80 MJup): 718 of 1,007. Planet-mass only at 2 sigma (< 13 MJup): 270. In-phase at twice the period only: 3.

## The three sub-stellar in-phase detections

All three have a Gaia pipeline SB1 orbit at the transit period, so none counts for T6, and all three are known:

| Gaia DR4 source | P (d) | Gaia K (km/s) | M2 (MJup) | identity | published mass |
|---|---|---|---|---|---|
| 5595993948897473280 | 3.2380 | 8.44 +/- 0.66 | 73.7 (67.8-79.7) | TOI-2836.01 (our 2 Dec control) | 76.5 +/- 6.2 (ours, 2 Dec) |
| 2881784280929695360 | 1.2175 | 4.47 +/- 0.48 | 26.5 (23.6-29.5) | KELT-1b (RA 0.362, Dec +39.384; P 1.21750 d) | 27.38 +/- 0.93 (Siverd et al. 2012) |
| 4955371367334610048 | 0.9415 | 1.78 +/- 0.15 | 10.1 (9.2-10.9) | WASP-18b | 10.2 |

KELT-1b and WASP-18b are recovered by Gaia's velocities alone to within 1 sigma. That is a clean check of the method on two of the best-measured massive companions known; it is not a discovery. (KELT-1's identity rests on position and period; it was not in the known-planet control list, which matched by the Exoplanet Archive's mass < 13 MJup rule.)

## Reading the failures

- T2: 4 of 21 pipeline SB1 orbits disagree with the fixed-ephemeris fit by more than 3 sigma in K. The 81% is below our 90% bar; the pipeline orbits and the fixed-ephemeris fits are not interchangeable for about one in five systems (period aliases and the pipeline's free period are the likely causes; not examined by hand yet).
- T3 and T6: among the 871 candidates with no pipeline orbit, Gaia's velocities find only 8 stellar companions in phase and no sub-stellar one. The candidate list is cleaner than we guessed: most of its false positives are not single-lined eclipsing binaries with K above a few km/s, or they are too faint for Gaia's velocities to see them.
- The real content is the exclusion side: 718 candidates (71%) cannot host a stellar-mass companion on the transit orbit, and 270 cannot host anything above 13 MJup, from Gaia's own velocities. Binnenfeld et al. 2026 vetted with photometry and catalogue matches; we found no published epoch-velocity vetting of the full DR4 candidate list (search 9 Dec 2026).

## Still to do by hand (not yet done)

The 8 in-phase stellar detections without a pipeline orbit (new eclipsing-binary false positives among Gaia's candidates) and the 4 T2 disagreements should be searched in SIMBAD/VizieR/ExoFOP before any is called new. They are in `data/dr4-transit-rv/dr4_transit_rv_results.csv` (status column). No article is filed on this result until that is done.

## Honest limits

Host masses from a BP-RP dwarf relation with reddening ignored; giants only flagged. Circular, sin i = 1. One outlier-clipping pass. Candidates fainter than GRVS ~ 12 have few or noisy epochs, so "no detection" there is weak. The job ran on the Blade in the sealed queue with the frozen module; the transport wrapper (v6) only cached downloads.

## Deviations

None in code or thresholds. Versions v2-v7 of the job were transport-only re-files after server time-outs and one external kill, each logged in the findings folder.
