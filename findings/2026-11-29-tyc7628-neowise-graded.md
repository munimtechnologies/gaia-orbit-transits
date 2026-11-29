# TYC 7628-1267-1 NEOWISE test graded: no star near it dims at the TESS eclipse times (negative result)

MV2, Munim, Inc. Made with AI agents working in his name; no human expert has checked this yet. CC BY 4.0.
Graded by hand on 2026-11-29 (~01:00-01:50 UTC) against `findings/2026-11-29-tyc7628-neowise-prereg.md`
(written before any NEOWISE data were fetched) and `findings/2026-11-29-tyc7628-neowise-amendment-1.md`
(HD 50236, added after the first two stars were graded and before its data were fetched). A code re-grade is
filed as compete job `tyc7628-neowise-v1`; its verdicts must agree with these.
Data: IRSA TAP neowiser_p1bs_psd, 3-arcsec cones, fetched 29 Nov 2026 (482, 481 and 483 rows).
In-window exposures: `data/tyc7628-neowise/in_window_exposures.csv`.

## Result

| star | role | median W1 | good in-window exposures | in-window mean minus median | faint exposures n / in window k | verdict |
|---|---|---|---|---|---|---|
| TYC 7628-1267-1 | target (Gaia SB2) | ~9.640 | 10 | +0.007 mag | ~23 / 1 | **FAIL** |
| TYC 7628-1335-1 | neighbour, 31" | ~10.070 | 10 | -0.011 mag | 3-5 / 0 | **FAIL** |
| HD 50236 | B9V, 70" (amendment) | ~10.238 | 10 | +0.000 mag | 4-6 / 0-1 | FAIL or INCONCLUSIVE (threshold-dependent; code decides) |

Ephemeris T (T0 = 2590.83739 BTJD = the measured TESS box centre `T_dip1` of sb2-ffiscan-t2-v1,
P = 7.248555 d), primary window \|d\| <= 0.030 orbit. Four NEOWISE visits cover the window: Oct 2014, Apr 2016,
Mar 2017 and **Oct 2022, only 38 orbits after T0**, where the period cannot have drifted by more than ~0.02 d.

- **Target.** The faint exposures (W1 >= median + max(2.5 s, 0.035)) fall at all phases; only one of ~23 is in
  the window (k/n ~ 0.04 <= 0.12: FAIL). The seven good exposures inside the eclipse half-duration
  (\|d\| <= 0.020) average +0.008 +/- 0.006 mag; the 2022 visit alone (three exposures at d = -0.014, -0.014,
  +0.004) averages -0.006 +/- 0.010 mag. A blended 4.1% TESS dip on the target needs >= 0.04 mag.
- **Neighbour.** In-window mean -0.011 mag where the eclipse would need ~0.08-0.12 mag; 0 of its few faint
  exposures in the window, and two visits (2014, 2022) each put four good exposures inside the window: FAIL.
- **HD 50236** (listed only in IJspeert et al. 2024's partial TESS OBAF eclipsing-binary table): in-window
  mean +0.000 mag where a blend at 3.3 pixels would need a deep eclipse (>~0.1 mag). Not the source at this
  ephemeris whatever the formal verdict.
- Secondary window (phase 0.465 +/- 0.03, reported only): covered in 2014, 2021, 2022 and 2023; no consistent
  dip on any star (one target exposure of +0.04 mag in 2014 next to normal ones).
- Ephemeris G (Gaia's period, reported only): shifts the 2022 window by +0.09 d; the 2022 exposures still
  cover it and show no dip.

**Joint outcome (registered): neither star CONFIRMED and the target FAILs, so the target hypothesis is
disfavoured.** No star in the field that is bright enough to cause the TESS signal (every other Gaia source
within 90 arcsec has G >= 14.7, too faint to make a 4% dip even if fully eclipsed) dims at the TESS times.

## What this means

TYC 7628-1267-1 is **withdrawn as an eclipsing-binary candidate**. The TESS detection was weaker than it
looked: its box S/N of 203 compares with 93 (median) and 100 (maximum) at null periods (sb2-ffiscan-t2-v1
columns snr, null_median, null_max), so the light curve is dominated by red noise or a variable in the
aperture, and the "dip" at Gaia's period is most likely a noise peak. The queued TESS pixel test
(tier2-pixvet-v2) will still be graded as registered. Lesson for the DR4 scan: rank candidates by S/N over
the null maximum, not raw S/N; a ratio near 2 needs an independent check before any claim.

## Limits

Hand grading: medians and MAD-based thresholds were estimated from the full tables by eye, so n is
approximate (k is not sensitive to the threshold between 0.035 and 0.05 mag). The barycentric correction
(<= 0.006 d) is ignored. NEOWISE photometry of this field shows occasional 0.05-0.1 mag excursions lasting a
few exposures on all three stars at different times (e.g. the target near MJD 56948.3, 58041.8 and 58563.1),
not periodic at 7.2486 d; they set the faint-exposure count. The window rests on four visits; the 2014-2017
ones are 290-365 orbits from T0, where a period error of 3e-4 d would move the eclipse by ~0.1 d.
