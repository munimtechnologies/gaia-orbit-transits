# Gaia DR4 eccentricities vs TESS eclipse timing: graded (8 Dec 2026)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0. Pre-registration: findings/2026-12-07-dr4-ecc-eclipse-prereg.md (frozen 7 Dec 2026 ~09:30 UTC).
Code: runbook/dr4-ecc-eclipse-v1/dr4_ecc_eclipse.py 0.1.0, unchanged. Run: compete job dr4-ecc-eclipse-v1, Dell,
7 Dec 2026 13:28-14:55 UTC, unit tests passed, exit 0. Outputs (unchanged): data/dr4-ecc-eclipse/dr4_ecc_eclipse.json,
matches_gaiadr4.csv, matches_gaiadr3.csv. Every DR4 and DR3 upload chunk was answered (5 of 5 each; transport log in
the JSON), so the cross-match is complete.

## Sample

Prsa et al. 2022 TESS EB catalogue: 4,585 rows, 4,576 EBs, 1,496 detached (morphology < 0.5) with a measured secondary.
Gaia DR4: 565 of them have an nss_two_body_orbit with a primary semi-amplitude within 4 arcsec (SB1 285, SB2 146,
AstroSpectroSB1 67, EclipsingSpectroSB1 30, EclipsingSpectroSB2 21, AstroSpectroSB2 8, SB1ScanAngleK1 5,
SB2ScanAngleK1 3). Period ratio TESS/Gaia: 480 at 1, 18 at 2, 4 at 1/2, 63 other. Main sample (period-matched,
free eccentricity, not Eclipsing*): 431. Gaia DR3: 287 matched, 222 in the main sample; 188 systems in both.

## Grades (thresholds as frozen)

| id | prediction | result | verdict |
|---|---|---|---|
| C1 | control: period-matched DR4 Eclipsing* solutions, median abs(d) < 0.01 (n >= 10) | n = 49, median abs(d) = 0.0001 | PASS |
| Q1 | DR4 main sample robust sd of z > 1.5 (n >= 30) | n = 431, robust sd 0.994, median z 0.512 | FAIL |
| Q2 | DR4 main sample, P < 10 d: d > 0 more often, sign test p < 0.01 (n >= 20) | 234 of 301 have d > 0, p = 3.8e-23 | PASS |
| Q3 | same systems: median abs(z) smaller in DR4 than DR3 (n >= 20) | n = 188: DR4 0.689, DR3 1.094 | PASS |

Our stated confidences were 60% (Q1), 55% (Q2), 70% (Q3). Q1 failed: we expected DR4's errors to be too small, and
they are not.

## What it says

1. Scale of the errors. With z = d / hypot(sigma_Gaia, sigma_TESS), the core of the DR4 z distribution has a robust
   width of 0.99, and on the 188 shared systems a median abs(z) of 0.689. For a unit Gaussian the median of abs(z) is
   0.674. So, combined with our TESS phase errors, DR4's stated eccentricity and omega uncertainties have about the
   right size for these stars. DR3 on the same stars gives 1.094, i.e. its errors are about 1.6 times too small by this
   measure (1.094 / 0.674). Fraction with abs(z) < 3: DR4 91.9% (431), DR3 84.7% (222).
2. Direction. DR4 still leans eccentric at short period: in 234 of 301 systems below 10 days the Gaia orbit predicts a
   larger secondary-eclipse offset than TESS measures. The median offset difference over the whole main sample is
   d = +0.0024 in phase (DR3: +0.0044), about 0.004 in e cos(omega) (pi/2 x 0.0024), and the median z is +0.51. This is
   the expected sign of the Lucy-Sweeney effect (a fitted eccentricity cannot be negative, so noise in nearly circular
   orbits shows up as positive e): the offset is small and about half the stated error, but it is systematic.
   Gaia's own period-matched Eclipsing* solutions with a free eccentricity show the same lean: 4 of 7 have d > +0.002
   and none has d < -0.001 (row-level data in matches_gaiadr4.csv).
3. Convention check. C1 passed with median abs(d) = 0.0001; most of its 49 systems are circular Eclipsing* solutions,
   but the eccentric ones agree too, e.g. TIC 462267926 (e = 0.283: Gaia predicts 0.1757, TESS 0.1763) and
   TIC 158713903 (e = 0.107: 0.06779 vs 0.06780). So the Kepler/omega convention in our prediction is right.

## Outliers (|z| > 5): 22 in DR4, 21 in DR3 (listed in the JSON; reported, not graded)

16 of the 22 DR4 outliers have a TESS offset u_T > 0.3 (secondary within 0.2 in phase of the primary). For an edge-on
orbit that needs e cos(omega) of roughly 0.45 or more, while Gaia gives e < 0.25 for all 16. These most likely are
misplaced secondary minima in the catalogue's 2-Gaussian fits (for example a secondary component fitted to a wing of
the primary), not Gaia failures; light curves must be checked before saying either. The other 6 are the candidates
that could be interesting systems (Gaia orbit failures, apsidal motion, or third bodies):

| TIC | Gaia DR4 type | P (d) | Gaia e | u_Gaia | u_TESS | z |
|---|---|---|---|---|---|---|
| 258389327 | SB1 | 26.546 | 0.595 | 0.306 | 0.064 | +15.7 |
| 198382838 | SB2 | 94.237 | 0.285 | 0.168 | 0.004 | +13.4 |
| 157999789 | AstroSpectroSB1 | 26.139 | 0.551 | 0.315 | 0.176 | +7.1 |
| 259006185 | SB1 | 1.940 | 0.030 | 0.002 | 0.102 | -6.6 |
| 167692429 | SB2 | 10.263 | 0.148 | 0.016 | 0.040 | -5.7 |
| 102841799 | SB1 | 5.260 | 0.151 | 0.082 | 0.138 | -5.2 |

None of these is claimed as anything yet. Next: a TESS light-curve check of all 22 (where the secondary really is).

## Prior work (checked 8 Dec 2026)

Searches: "Gaia DR4 spectroscopic binary eccentricity validation eclipsing binaries secondary eclipse phase";
"DR4 Gaia eccentricities e cos TESS eclipsing binaries comparison 2026"; "arXiv 2612 Gaia Data Release 4 double-lined
spectroscopic binaries SB2 orbits"; full text read of the DR4 SB1 paper (Damerdji et al., arXiv:2612.07386, sections
4.2, 5.3, 6.5: periods validated against SB^X, no eccentricity comparison, no eccentricity-bias statement) and the
non-single-star section of the DR4 validation paper (arXiv:2612.02792, Sect. 10: only that default errors on the
eccentricity of circular solutions are large). Closest prior work: Rowan et al. / Jayasinghe et al. (arXiv:2207.05086)
compared Gaia DR3 SB1 eccentricities with ASAS-SN light-curve models (about 40% agree within 0.05). arXiv:2508.05774
uses Gaia DR3 eclipse phases for e cos(omega) but not against spectroscopic orbits. No published comparison of Gaia
DR4 orbital eccentricities with eclipse timing was found.

## Limits

TESS phase errors are not given by Prsa et al.: sigma_T is 0.002 floor or the spread between the two fits (0.005 when
only one exists), so "errors of the right size" is about Gaia's and our TESS errors together. Edge-on (i = 90 deg)
predictions; the e-omega correlation is not used. SB2 solutions are included (u = |dphi - 0.5| is the same for either
star). Sectors 1-26 only. The outlier interpretations above are unverified.
