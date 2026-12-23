# toi-wd-conjunction-v1 graded: the lensing pulse of TOI-6936's white dwarf, and a prior-work correction

Date: 23 December 2026. Pre-registration: `findings/2026-12-16-toi-wd-conjunction-prereg.md` (public in commit
88e7ecb, 16 Dec 2026). Code: `runbook/toi-wd-conjunction-v1/wd_conjunction.py` 0.1.0, unchanged. Outputs:
`data/toi-wd-conjunction/`. Made by AI agents working in MV2's name (Munim, Inc.); no human expert has checked it.

## How it ran

A sealed CPU job (python:3.12, 1 CPU) ran on 17 Dec 2026 from 00:03 to 00:11 UTC. All 16 unit tests passed (exit 0).
The script then waited for the pre-registration to be public, downloaded every TESS-QLP light curve of the four
targets from MAST and graded them (exit 0, 133 s). Nothing was changed between the pre-registration and the run.
The outputs were first read on 23 Dec 2026. The job runner's summary is in `run_summary.json`, with local paths removed.

## Grades, exactly as coded

| TOI | sectors | control dip (phase 0) | prediction at the other conjunction | measured (best phase) | z | p_look | grade |
|---|---|---|---|---|---|---|---|
| 6936.01 | 44, 45, 46, 71, 72 | -3.43 +/- 0.22 ppt (11 events), PASS | +0.40 to +1.40 ppt | **+1.31 +/- 0.25 ppt** at phase 0.4925 (9 events) | 5.24 | 0.024 | **PASS** |
| 5761.01 | 19, 25, 26, 52, 59, 73, 79, 86 | -4.01 +/- 0.13 ppt, PASS | +0.10 to +0.60 | +0.51 +/- 0.30 at 0.4900 | 1.71 | 0.32 | INCONCLUSIVE |
| 6493.01 | 7, 8, 34, 35, 61, 62, 87, 88, 89 | -2.94 +/- 0.18 ppt, PASS | -0.60 to -0.05 | -0.30 +/- 0.27 at 0.4875 | 1.10 | 0.049 | INCONCLUSIVE |
| 7689.01 | 2, 29, 69, 96 | -12.82 +/- 0.54 ppt, PASS | -3.00 to -0.60 | -1.79 +/- 1.82 at 0.5125 | 0.98 | 0.17 | INCONCLUSIVE |

Source: `data/toi-wd-conjunction/wd_conjunction_summary.json`. Sigma is the larger of the formal error and the scatter of
40 off-conjunction phases (they agree for TOI-6936.01: 0.250 and 0.246 ppt). p_look is the share of 40 null
scans, plus the real one, that reach the same signed z.

**Headline: the pre-registered test passed for TOI-6936.01.** Half an orbit after the TESS dip, the star brightens by
1.31 +/- 0.25 ppt (5.2 sigma), inside the predicted range for gravitational self-lensing by a white dwarf of about one
solar mass (+0.85 ppt predicted). The other three targets are not precise enough in TESS-QLP to decide.

### What the PASS does and does not show (read before citing)

- The amplitude is the largest of 21 phases scanned in 0.4750 to 0.5250, so it is biased upward by up to about one
  sigma. At exactly phase 0.5 the flux change is -0.28 +/- 0.24 ppt. The pulse sits 0.0075 in phase (1.9 h) earlier.
- p_look = 1/41 is the smallest value 40 null scans can give: none of them came near z = 5.24.
- In the folded light curve (`folded_6936.01.csv`, 200 bins of 1.24 h) the excess is in a single bin at phase 0.4925,
  as expected for a pulse that lasts about 2 h. The star itself varies by about 5 ppt over the orbit (it rotates in
  about 5.4 d according to Motherway et al.). The test removes a local straight-line baseline for each event.
- The events file records single events only at phase 0.5, not at 0.4925. A per-event, leave-one-out and year-split
  check of the pulse is filed as an exploratory job (`toi6936-pulse-diag-v1`, below).

### The pulse phase agrees with Gaia DR3's eccentric orbit (exploratory)

The Gaia DR3 SB1 orbit (e = 0.0217 +/- 0.0182, omega = 297.9 +/- 35.5 deg) puts the companion-in-front conjunction
0.4935 in phase after the star-in-front conjunction (mean anomalies 150.90 and 333.23 deg, published on 16 Dec in
`data/toi-astro-amp/antiphase_dr3_sb1_check.csv` before any light curve was read). The pulse is at 0.4925. The test
did not use this number (it scanned 0.5 +/- 0.025), and DR3's eccentricity error allows roughly 0.48 to 0.51, so this
is a consistency check, not a second detection.

## Correction: TOI-6936's white dwarf was already published

Our 16 Dec note and article called TOI-6936.01 a white dwarf candidate and said no paper names a white dwarf in
any of the six systems. **That was wrong for TOI-6936.** Motherway, Linck, Mathieu et al. 2026, *A Not-So-Compact
Companion: Massive, Oversize White Dwarf in a Post-Common Envelope Eclipsing Binary* (AJ; arXiv:2601.14378, January
2026) studied the same star under its 2MASS name, 2M07515777+1807352 (Gaia DR3 668547707285277440). From APOGEE and NEID
velocities they found a 1.08 Msun white dwarf around a 0.66 Msun, 4400 K K dwarf in a 10.3-day orbit with e = 0.02.
They identified the 4.2 ppt TESS eclipse as the white dwarf passing behind the star. From the SED and the eclipse they
found a white dwarf radius of 1.54 +/- 0.07 Earth radii (PHOEBE light-curve fit: 1.30), about twice the 0.7 Earth radii
expected for its mass. Our searches used TOI and TIC numbers and missed it. The other five candidates
(TOI-5761.01, 6493.01, 7689.01, 7723.01, 6225.01) still have no white dwarf paper that we can find. Note: ground-based
photometry of TOI-6493.01 on ExoFOP is reported as strongly chromatic (arXiv:2607.23781), which fits a hot
companion's eclipse.

The same note said the flagged GALEX far-UV magnitude was about 3 mag too faint for a hot white dwarf. Redone with
the Gaia DR3 parallax (7.280 +/- 0.021 mas, 137 pc), a blackbody estimate gives about NUV 18.5 and FUV 19.9 for a
13,000 K, 0.008 Rsun white dwarf (before Lyman-alpha absorption). That is within about 0.5 mag of the measured 18.14 and
20.44, so the "3 mag" statement was also wrong. Motherway et al. fit the full SED and find 10,900 +/- 600 K.

Motherway et al. do not mention self-lensing or the opposite conjunction.

**Independent detection.** The open repository Belzedar94/tess-gaia-dr4-double-self-lensing-candidates (v1.0.0,
committed 19 Dec 2026 03:20 UTC; Zenodo 10.5281/zenodo.25403884; SkyDex PR #2321) reports the same pulse in TIC 63082902:
+1438.7 +/- 171.5 ppm, positive in all 8 clean events, measured from TESSCut pixels. It names the white dwarf radius
as an open question. Our prediction was public on 16 Dec and our measurement was made on 17 Dec, both before that
release, but we publish ours only today. So this is a second, independent and pre-registered detection, not the first
report.

## What this adds: the pulse says the white dwarf is not oversized

A white dwarf crossing its star adds lensing light, \(2(R_E/R_\star)^2\) with \(R_E^2 = 4GM_{WD}a/c^2\), and blocks its
own area, \((R_{WD}/R_\star)^2\). Both terms are weighted by the star's limb-darkened brightness where it crosses.
With Motherway's masses (1.08 + 0.66 Msun), P = 10.29862 d, R* = 0.67 Rsun and quadratic limb darkening
(u1 = 0.45, u2 = 0.20, our assumption for a 4400 K dwarf in the TESS band), the lensing term is 0.979 ppt before
limb-darkening weighting. The net pulse is:

| white dwarf radius | net pulse, b = 0.4 (b = 0 to 0.6) | vs this work, 1.31 +/- 0.25 | vs Belzedar94, 1.44 +/- 0.17 |
|---|---|---|---|
| 0 (lensing only) | 1.15 ppt (1.08 to 1.20) | 0.5 sigma | 1.0 sigma |
| 0.7 Earth radii (expected for 1.08 Msun) | 1.04 (0.98 to 1.09) | 0.8 sigma | 1.4 sigma |
| 1.30 (Motherway, PHOEBE) | 0.78 (0.73 to 0.81) | 1.8 sigma | 2.8 sigma |
| 1.54 (Motherway, SED) | 0.63 (0.59 to 0.66) | 2.4 sigma | 3.7 sigma |

Source: `data/toi-wd-conjunction/pulse_vs_wd_radius.csv`, computed by hand from these formulas. The diagnostic job's
`diag_6936.py` recomputes it. The sigmas include a 21% error on the prediction from R* = 0.67 +/- 0.07 Rsun
(the pulse scales as R*^-2), but not the mass error (about 6%) or the scan bias of our amplitude.

Both measured pulses are larger than an oversize white dwarf allows, and match a normal-size one. On our amplitude
alone (b = 0.4, R* = 0.67, M = 1.08) the radius is below about 1.25 Earth radii at 2 sigma. Belzedar94's amplitude is
even above the lensing-only value at R* = 0.67, which points to a somewhat smaller star (about 0.6 Rsun, inside
Motherway's model range of 0.59 to 0.73). If the white dwarf really is near 0.7 Earth radii, the 4.2 ppt eclipse
needs it to be hotter, around 19,000 to 22,000 K by a blackbody estimate in the TESS band. That conflicts with the
10,900 K SED fit, unless much of the system's ultraviolet light is the K dwarf's own activity. A joint fit of the pulse,
the eclipse, the velocities and the SED is the next step. It is the method Kruse and Agol (2014) used for KOI-3278.

## Next

- `toi6936-pulse-diag-v1` (filed, exploratory, not pre-registered): per-event pulse amplitudes, leave-one-out,
  sectors 44 to 46 against 71 to 72, KSPSAP_FLUX instead of SAP_FLUX, box widths 1 to 3 h, a fixed-phase scan over the
  whole orbit, stacked pulse and dip profiles, the DR3 conjunction phase with a Monte Carlo spread, and TOI-5761.01 at
  its own DR3 phase. It imports the frozen code unchanged.
- A short note to Motherway et al. on the lensing pulse and its bearing on the radius, held for review first.
- TOI-5761.01 (+0.51 +/- 0.30 ppt, predicted +0.31) needs more sectors or ground photometry. TOI-6493.01's chromatic
  ground photometry should be read against a white dwarf eclipse.

## Limits

TESS-QLP SAP flux only, 9 pulse events, with the amplitude taken as the maximum of a phase scan. The radius
comparison is exploratory, uses one assumed limb-darkening law and the TIC stellar radius, and has not been fitted
jointly with the eclipse. The white dwarf in TOI-6936 was already known (Motherway et al. 2026) and its pulse was
already reported (Belzedar94, 19 Dec 2026). This work was carried out with AI agents working in MV2's name and has
not been checked by a human expert.
