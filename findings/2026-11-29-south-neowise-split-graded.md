# Southern Gaia eclipse flags in NEOWISE, time-split test - GRADED (hand)

MV2, Munim, Inc. (mv2@munimtech.com). CC BY 4.0. Graded 2026-11-29 ~13:40 UTC by AI agents working in
MV2's name; not checked by a human expert. Rules: findings/2026-11-29-south-neowise-split-prereg.md,
Amendment 1 (cuts, written before stars B-E and any test row were fetched) and Amendment 2 (frozen stage-1
ephemerides, written before any stage-2 row was fetched). Code re-grade: job south-neowise-split-v1
(south_split_grade.py 0.1.0); if it disagrees, both are reported.

## Result

| star | test events n | in window k | k/n | binomial p (w = 0.16) | verdict |
|---|---|---|---|---|---|
| A UCAC4 153-142748 | 2 | 0 | 0 | 1 | INCONCLUSIVE (n < 4) |
| B UCAC4 174-122012 | 5 | 1 | 0.20 | 0.58 | FAIL (n >= 4, k/n <= 0.32) |
| C UCAC4 162-129072 | 9 | 2 | 0.22 | 0.43 | FAIL (n >= 4, k/n <= 0.32) |

By the pre-registration, the B and C flags are withdrawn unless the queued TESS test (south-flags-tess-v1)
shows eclipses at Gaia's period; if it does, this failure is reported next to it. Nothing is claimed for A.
No star from this test is added to MV2's eclipsing-binary table.

## Stage-2 events (faintest exposure; phase on the frozen Amendment-2 ephemeris; window +/- 0.04)

B (P 7.33982423, T 388.6061, secondary 0.5733; faint if W1 >= 11.256):

| MJD | W1 | phase | in window |
|---|---|---|---|
| 58692.91306 | 11.367 | -0.229 | no |
| 59423.99004 | 11.380 (cc 'h000') | 0.375 | no |
| 59626.59869 | 11.281 | -0.0210 | yes (primary) |
| 59787.89625 | 11.268 | -0.0453 | no (0.005 outside) |
| 60519.80425 | 11.278 | 0.672 | no |

C (P 5.40044161, T 388.6289, secondary 0.6628; faint if W1 >= 11.034):

| MJD | W1 | phase | in window |
|---|---|---|---|
| 58691.73506 | 11.035 | 0.389 | no |
| 58893.18898 | 11.080 | 0.692 | yes (secondary) |
| 58893.71221 | 11.038 | -0.211 | no |
| 58896.65602 | 11.051 | 0.334 | no |
| 59260.89025 | 11.098 | -0.221 | no |
| 59787.83055 | 11.125 | 0.353 | no |
| 60356.48949 | 11.160 | 0.651 | yes (secondary) |
| 60518.27454 | 11.190 | 0.609 | no (0.014 outside) |
| 60518.91174 | 11.040 | 0.727 | no |

A (P 6.03788306, T 394.7187, secondary 0.5845; faint if W1 >= 10.590): 58692.65061 (10.598) phase 0.0475;
60518.84769 (10.620) phase 0.504. Neither in a window.

## Not binding (post hoc; recorded, never used to change the verdict)

- B, in training (2014-2019), all 7 faint events sat at Gaia's two conjunctions, and one 2017 visit saw the
  secondary and then the primary 3.0 d apart. In the test years, the two primary-phase events and the
  slightly faint exposures around them sit EARLY: 59633.78/59633.85 (W1 11.237, 11.242) at -0.042/-0.033;
  2022 visit: faint at -0.045, 11.217 at -0.028, NORMAL (11.189) at +0.008; 2024 visit: 11.249 at 0.544 and
  normal (11.204) at 0.579 near the secondary. That pattern fits eclipses arriving ~0.04-0.06 orbit early by
  2022-2024 (a period ~0.001-0.0015 d shorter than Gaia's, within Gaia's error), plus three isolated
  0.09-0.19 mag faint exposures at random phases (none of that size among 125 training exposures).
- Several exposures near B's predicted conjunctions were removed by the frozen cuts: 60155.25971 (11.235,
  'g' flag, phase +0.005), 60155.38934 (11.258, qual_frame 0, +0.023), and agreeing twins 59993.60528 /
  59993.60541 (11.251 / 11.250, -0.019; the twin rule drops both). The twin rule was written for twins that
  disagree; it also removes twins that agree.
- C's deepest dips (training 58165.26, 0.21 mag; test 60518.27, 0.22 mag; 60356.49, 0.19 mag; 59787.83,
  0.16 mag) are multi-exposure or very deep and look real, but no period within Gaia +/- 10 e_P put them on one
  ephemeris by hand. Gaia's formal period error for C (0.00243 d) may be underestimated, as for TYC 1316-1554-1.
- A sits in the halo of a brighter neighbour and is fitted as a blend (nb = 2); its W1 scatter (s = 0.030)
  hides a 0.1 mag G-band dip diluted in W1.

## Lessons (into the playbook)

1. Check the flag columns (cc_flags, nb) of a field before freezing cuts: near the Galactic plane every
   exposure can carry a halo flag, and nb = 1 can be the WRONG (merged) fit.
2. Single faint exposures make a fragile event definition in later NEOWISE years: one 0.1-0.2 mag outlier per
   year or two at random phase is enough to trip a k/n FAIL rule. Require >= 2 faint exposures per event, or
   use the in-window minus out-of-window median with a phase-shift permutation null.
3. A time split needs an ephemeris whose drift over the test span is known; a hand fit that matches events to
   +/- 0.02 can still drift by 0.05 over 250 more orbits. Fit with an uncertainty, and widen the test window
   to cover it (or test only the first ~100 orbits after training).
4. Twins: drop only twins that disagree by more than 3 sigma.
