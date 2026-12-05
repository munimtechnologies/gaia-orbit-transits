# UCAC4 468-115332 in TESS: one eclipsing system or two, and which Gaia orbit fits the eclipses (pre-registration)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 5 Dec 2026, about 15:00 UTC, before any TESS data of this star were
downloaded or looked at. Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0; code Apache-2.0: runbook/a3-tess-v1/a3_tess.py 0.1.0 and test_a3_tess.py (synthetic-data tests).

## Why

UCAC4 468-115332 (Gaia DR3/DR4 4289848214689460736, TIC 366792984, G = 12.12, BP-RP 0.85, Teff about 6,700 K) is
one of MV2's pre-DR4 eclipsing-binary claims: P = 5.358483 d from ZTF, primary minimum BTJD 2820.4166
(findings/2026-11-28-ztf-ephemeris-confirm-graded.md). Gaia DR4's eclipse pipeline lists it at 3.39914 d instead.
The hand check of 5 Dec (findings/2026-12-05-a3-period-prereg.md) found that Gaia's 3.40 d rests on three faint G
epochs that also fit 5.36 d, and filed a ZTF test (a3-period-v1, still queued). TESS observed the star in two
sectors (MAST TESScut, checked 5 Dec 2026: sector 54, camera 1 CCD 2, July-Aug 2022; sector 81, camera 1 CCD 2,
July-Aug 2024). Two continuous 27-day light curves can settle three things that sparse surveys cannot:

1. Is there a second eclipsing period at 3.40 d (a triple or quadruple), or only the 5.36 d binary?
2. Gaia's two velocity orbits disagree on the shape: DR3 gives e = 0.410 +/- 0.043, omega = 37.0 +/- 6.5 deg; DR4
   gives e = 0.276 +/- 0.060, omega = 46.8 +/- 14.9 deg (same 5.359 d period). The phase of the secondary eclipse
   measures e cos(omega) directly. For an edge-on orbit (Sterne's formula) DR3 predicts a secondary at phase
   **0.7112** and DR4 at **0.6219** (point values; the code also propagates the errors by Monte Carlo).
3. Does the secondary phase move between 2022 and 2024 (apsidal motion)?

## Prior work (searched 5 Dec 2026)

- Web search for "TIC 366792984", "UCAC4 468-115332", "4289848214689460736": no paper or post about this star.
- VizieR cone 60 arcsec (CfA mirror): not in the TESS eclipsing-binary catalogue of Prsa et al. 2022
  (J/ApJS/258/16, sectors 1-26), IJspeert et al. 2024 (J/A+A/691/A242), the Gaia DR3 eclipsing-binary catalogue
  (I/358/veb) or J/ApJS/247/44. VSX (B/vsx, version 2026-10-18) lists it only as "VAR" with P = 0.0363 d.
- Gaia DR4 vari_eclipsing_binary: 3.39914 d (the claim tested here). Gaia DR3 and DR4 nss_two_body_orbit: SB1 at
  5.3593 and 5.3586 d (values above, ESA TAP 5 Dec 2026).

## Method (frozen in code)

TESScut 15 x 15 pixel FFI cutouts for sectors 54 and 81. Aperture: the brightest pixel within 2 px of the centre,
its 3 x 3 neighbours, and pixels within 2 px above 20% of the peak; background is the per-cadence median of the
faintest 40% of pixels at least 4 px away. QUALITY = 0 only. Trend: 1-day median bins of points outside the 5.36 d
eclipse windows (phase < 0.05, > 0.95, or 0.60-0.82), interpolated; 5-sigma outliers clipped outside eclipses.
Each eclipse: grid fit of a Gaussian dip (centre and width, linear depth and baseline), primary in phase -0.03 to
0.03, secondary in 0.55 to 0.85; error = the larger of the delta-chi2 (scaled) half-width and a
leave-one-orbit-out jackknife. Second period: after removing points within max(3 widths, 0.02 phase) of both 5.36 d
eclipses, the largest box-dip significance (width 0.03 in phase) at 3.39914 d is compared with 1,000 log-uniform
trial periods in 1.5-15 d (seed 20261205, excluding 1/3 to 3 times either period); a 1% box dip injected at 3.40 d
must exceed the null 99th percentile, or the test is reported as having no power.

## Predictions (graded by the code)

| id | prediction | confidence |
|---|---|---|
| R1 | In both sectors a primary dip at the ZTF ephemeris, signal-to-noise >= 7, centre within 0.01 in phase | 90% |
| R2 | No second eclipsing system: z(3.39914 d) below the null 99th percentile (requires the injection check to pass) | 85% |
| R3 | Secondary-eclipse phase (weighted mean of sectors with secondary S/N >= 5) inside the ZTF range 0.70-0.74 **and** nearer the Gaia DR3 prediction than the DR4 one | 75% |
| R4 | Secondary phase in sector 81 minus sector 54 within 3 sigma of zero (no apsidal motion visible in 2 years) | 85% |

Reported, not graded: e sin(omega) from the ratio of eclipse widths and the (e, omega) it implies; the z-scores of
the measured phase against both Gaia predictions; z at 1.70 d and 6.80 d.

Verdict rules. R1 and R2 pass: Gaia DR4's 3.40 d is an alias and the 5.36 d claim stands. R2 fails with power: a
candidate second eclipsing system, which would make this a probable hierarchical multiple; it would then be
checked for blends (nearby Gaia sources within 1 arcmin, pixel-level centroid) before any claim. R3 tells which
Gaia velocity orbit the eclipses favour; with the stated Gaia errors the two predictions differ by about 2 sigma,
so a single result is suggestive, not decisive. R4 failing would mean a fast apsidal motion or a third body
(physical expectation for a 5.36 d F-type pair: under about 0.1 deg per year, invisible in 2 years).

Limits: TESS pixels are 21 arcsec, so depths are diluted by neighbours (timing is not affected). The Gaussian dip is
not a physical eclipse model; centres are reliable for symmetric eclipses, widths only roughly. Sector 54 FFIs have
10-minute cadence and sector 81 200-second cadence.
