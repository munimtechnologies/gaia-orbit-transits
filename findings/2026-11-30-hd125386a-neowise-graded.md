# HD 125386A: NEOWISE infrared eclipse-timing test, graded (INCONCLUSIVE)

MV2, Munim, Inc. (mv2@munimtech.com). Licence CC BY 4.0. Made with AI agents working in MV2's name; not yet
checked by a human expert. Graded by hand on 2026-11-30 ~14:00 UTC from IRSA rows fetched after the rule
was frozen (findings/2026-11-30-hd125386a-neowise-prereg.md). Code re-grade: hd125386a_neowise_grade.py,
job runbook/hd125386a-neowise-v1 (queued); it must reproduce n, k, v, the verdict and D1-D3.

## Verdict

**Binding test T: INCONCLUSIVE** (n = 5, k = 4, v = 3, p = 0.0134; PASS needs p <= 0.001).
**Descriptors: no eclipse signal above the null.** NEOWISE single-exposure photometry of this blended,
near-saturated pair (W1 ~8.36) is too noisy to see eclipses of the expected depth. This neither confirms
nor contradicts the Gaia and ASAS-3 detections; HD 125386A's claim rests on those, as before.

## Data

IRSA neowiser_p1bs_psd, 3.0" cone around RA 215.32962, Dec -61.64882, qual_frame > 0: 350 rows, 22 visits,
MJD 56705.2 (Feb 2014) - 60520.0 (Jul 2024). Query:
`SELECT mjd,w1mpro,w1sigmpro,qual_frame,saa_sep,moon_masked,cc_flags,nb FROM neowiser_p1bs_psd WHERE
CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',215.32962,-61.64882,0.000833))=1 AND qual_frame>0`

Cuts: saa_sep <= 0: 0 rows; moon_masked W1 digit != 0: 0 rows; null magnitudes: 0 rows.
FLAG-CUT: 0 of 350 rows have W1 cc_flags = '0' (all 'h' halo or 'd' diffraction-spike flags of a bright
source), so FLAG-CUT was dropped as pre-registered (< 60% survive). 24 rows have nb = 2; kept.
Kept: 350 rows.

Correction to the pre-registration's window rationale (rule unchanged): the NEOWISE epochs lie 186-852
orbits from conj0 (not "~380-880"), so Gaia's 1-sigma period error moves the eclipse by 0.01-0.04 in phase,
as stated; the 0.12 window is the frozen one.

## Binding test

- median W1 = 8.360; MAD = 0.052; s = 1.4826 MAD = 0.0771 mag.
- Faint threshold = med + max(0.04, 3 s) = 8.591 (the 2.5 sigma condition is weaker for every row).
- Faint exposures (n = 5):

| MJD | W1 | phase phi | in W0 (abs phi <= 0.12) |
|---|---|---|---|
| 60357.13446 | 8.732 | -0.117 | yes (edge) |
| 59788.28641 | 8.630 | +0.028 | yes |
| 59056.89342 | 8.598 | -0.076 | yes |
| 58897.31079 | 8.596 | +0.481 | no (near conj1, 0.505) |
| 59788.02550 | 8.595 | -0.043 | yes |

- k = 4 in 3 distinct visits (Feb 2024, Aug 2022, Jul 2020); p = P(X >= 4 | 5, 0.24) = 0.0134.
- PASS needs p <= 0.001; FAIL needs p > 0.10 or k = 0. -> **INCONCLUSIVE.** (Without the edge point,
  k = 3 and p = 0.093: still INCONCLUSIVE.)
- Only one faint point (+0.028) lies inside the eclipse proper (half-width ~0.03); the others are where no
  eclipse should be on Gaia's ephemeris (the ASAS-3 period correction moves conj0 by only ~+0.01 here).

## Why the test could not pass: the real noise

24 pairs of exposures taken 11 seconds apart (overlapping frames, same instant) differ by a median of
0.041 mag and rms 0.076 mag, i.e. a per-exposure noise of **0.042 (median-based) to 0.054 mag
(rms-based)**, against a catalogue w1sigmpro of ~0.016. With s = 0.077 mag the faint threshold (0.23 mag)
is two to ten times the expected W1 eclipse depth (0.02-0.11 mag after dilution by B and the K dwarf), so
only noise outliers can be "faint". Lesson for future NEOWISE pre-registrations: estimate the noise from
simultaneous pairs before freezing, and do not use single-exposure tests for W1 < ~8.6 or for blends
with halo/spike flags.

## Non-binding descriptors (pre-registered)

Out-of-eclipse set (abs phi > 0.10 and > 0.10 from conj1): 209 rows, median 8.355.

| descriptor | window | rows | median W1 | minus out-of-eclipse |
|---|---|---|---|---|
| D1 primary | abs phi <= 0.03 | 18 | 8.392 | **+0.037** |
| D2 secondary | abs(phi - 0.505) <= 0.03 | 22 | 8.3905 | **+0.036** |
| D3 null | abs(phi -/+ 0.25) <= 0.03 | 41 | 8.384 | **+0.029** |

D1 and D2 fall inside their predicted ranges, but the null window at a quarter orbit shows almost the same
offset, so the offsets come from how the narrow windows sample visits with different mean levels, not from
eclipses. Standard error of a median of ~20 points with s = 0.077 is ~0.02 mag; D1 - D3 = +0.008 mag.
**No eclipse is detected in NEOWISE.** D4 (median phase of the 4 faint in-window points) = -0.060, not
meaningful at this noise.

Exploratory, not pre-registered (shown only as a pointer): in the July 2024 visit, the four exposures
within 0.03 of conj0 (8.385-8.400) are all fainter than 11 of that visit's 12 other exposures (visit
out-of-window median 8.335). One visit is not evidence; a per-visit differential statistic would need its
own pre-registration.

## Consequences

- No change to the HD 125386A claim (Gaia DR3 epochs + ASAS-3, p = 1.8e-8). The article states this
  NEOWISE result as inconclusive.
- NEOWISE is not a usable confirmation channel for HD 125386A. The next independent tests are Gaia DR4
  epoch photometry (pre-registration findings/2026-11-29-dr4-oos-eclipse-prereg.md, star A1, 2 Dec 2026)
  and TESS.
