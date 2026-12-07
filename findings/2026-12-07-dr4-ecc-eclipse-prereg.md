# Do Gaia DR4's spectroscopic eccentricities agree with TESS eclipse timing? (pre-registration)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 7 Dec 2026, about 09:30 UTC, before any cross-match of the TESS
eclipsing-binary catalogue with Gaia DR4 or DR3 orbits was run or looked at. Made with AI agents working in MV2's
name; no human expert has checked it. Text CC BY 4.0; code Apache-2.0: runbook/dr4-ecc-eclipse-v1/dr4_ecc_eclipse.py
0.1.0 with synthetic-data tests test_dr4_ecc_eclipse.py (run by the job before the analysis).

## Question

Gaia DR4 (3 Dec 2026) published about 356,000 spectroscopic binary orbits fitted to RVS radial velocities. Its
eccentricities matter for tides, binary evolution and companion searches, but they are hard to check: the DR4
single-lined-binary paper (Damerdji et al., arXiv:2612.07386) validates periods against Gaia's own eclipsing
binaries and external catalogues, not eccentricities; the astrometric-binary paper (arXiv:2612.04623) reports a
deficit of low eccentricities in low-S/N orbits; the catalogue validation (Fabricius et al., arXiv:2612.02792) flags
problematic errors on some unconstrained parameters, among them the eccentricity of circular solutions.

Eclipse timing gives an independent referee. In an eclipsing binary the secondary eclipse comes a fraction dphi of
the period after the primary, and |dphi - 0.5| is fixed by e cos(omega) alone (exactly, through Kepler's equation,
for an edge-on orbit). TESS measures dphi photometrically, with no velocities. Our one-star pilot
(findings/2026-12-07-a3-tess-graded.md) found UCAC4 468-115332's TESS eclipses 2.4 sigma from the DR4 orbit's
prediction and 0.3 sigma from DR3's. This test asks the same question for every usable system at once.

## Data and method (frozen in code)

- TESS: Prsa et al. 2022, ApJS 258, 16 (TESS Eclipsing Binaries, sectors 1-26; VizieR J/ApJS/258/16/tess-ebs). One
  ephemeris per TIC (m_TIC 1); morphology < 0.5 (detached); dphi = secondary minus primary phase from the
  2-Gaussian fit, or from the polychain fit if the 2-Gaussian one lacks a secondary. u_T = |dphi - 0.5|;
  sigma_T = max(0.002, |u_2g - u_pf|) when both fits exist, else 0.005.
- Gaia: TAP upload cross-match (ARI Heidelberg, then ESA) of the TIC positions, moved by proper motion to the
  release epoch, against gaiadr4 (and gaiadr3) gaia_source within 4 arcsec; nearest source with an
  nss_two_body_orbit row that has a primary semi-amplitude.
- Period match |P_TESS / P_Gaia - 1| < 0.005. Main sample: period-matched, eccentricity and its error > 0 given
  (free-eccentricity models), solution type not Eclipsing* (those already used Gaia photometry).
- Prediction u_G = |dphi(e, omega) - 0.5| at i = 90 deg; sigma_G from 2,000 Monte Carlo draws of e and omega from
  their errors (e clipped to [0, 0.95]; omega error 180 deg if missing). d = u_G - u_T; z = d / hypot(sigma_G,
  sigma_T). Using |dphi - 0.5| makes the test blind to which eclipse a catalogue calls primary.

## Predictions

| id | prediction | our confidence |
|---|---|---|
| Q1 | Main DR4 sample (n >= 30): robust standard deviation (1.4826 x MAD) of z > 1.5, i.e. DR4's stated errors are too small for the disagreement with eclipse timing | 60% |
| Q2 | Main DR4 sample with P_Gaia < 10 d (n >= 20): Gaia predicts a larger offset than TESS measures (d > 0) more often than not, one-sided sign test p < 0.01 | 55% |
| Q3 | Systems in the main sample of both DR3 and DR4 (n >= 20): median abs(z) smaller for DR4 than for DR3 | 70% |
| C1 | Positive control on our conventions, not on Gaia: period-matched DR4 Eclipsing* solutions (n >= 10) have median abs(d) < 0.01. If C1 fails, Q1-Q3 are reported as "convention suspect" and not interpreted | - |

Below the stated n a prediction is "not gradable". Reported but not graded: the fraction with abs(z) < 3; median d;
period-ratio counts (1, 2, 1/2, other); solution types; every system with abs(z) > 5 (each is either a Gaia orbit
failure or an interesting system, e.g. apsidal motion or a triple, and will be looked at before anything is said
about it); DR4 fixed-eccentricity solutions whose TESS eclipses say |e cos omega| < 0.01.

What a result would mean. Q1 PASS: DR4 eccentricity errors need inflating before use in population work. Q2 PASS:
spurious eccentricity at short period, a known DR3 problem, survives in DR4. Q3 FAIL: DR4 did not improve on DR3
for these stars. All FAIL with C1 PASS: DR4's eccentricities and errors pass an independent photometric test.

## Prior work (searched 7 Dec 2026)

- Web searches: "Gaia DR3 SB1 eccentricity compared eclipsing binaries TESS secondary eclipse phase e cos omega
  validation"; "arXiv 2026 Gaia DR4 spectroscopic binary orbits validation eclipsing binaries eccentricity".
- Closest: Jayasinghe, Rowan et al. (arXiv:2207.05086) compared Gaia DR3 SB1 eccentricities with ASAS-SN
  light-curve-model eccentricities for about 600 detached eclipsing binaries (about 40% agree within 0.05). That
  is DR3 and ASAS-SN modelling; this test is DR4, TESS eclipse timing, and a calibrated z statistic.
- Gosset et al. 2025 (arXiv:2410.14372, DR3 SB1 chain) and Damerdji et al. 2026 (arXiv:2612.07386, DR4 SB1): no
  comparison of eccentricities with eclipse timing in the abstract or the first 100,000 characters of the DR4 paper.
- "A Sample of Eccentric Eclipsing Binaries in TESS" (AJ, doi:10.3847/1538-3881/ae18c4) measures e cos omega from
  TESS eclipse timing and checks it against Prsa et al. 2022 and Justesen & Albrecht 2021, not against Gaia.
- Before any article: re-search, and read the full NSS sections of arXiv:2612.02792 and 2612.07386.

## Limits

Prsa et al. give no phase errors, so sigma_T is a floor or the 2-Gaussian vs polychain spread. Inclination below
90 deg changes dphi slightly. Gaia's e-omega correlation is not used. TESS pixels are 21 arcsec, so a blended
eclipsing neighbour of a Gaia SB1 is possible; the period match makes it rare. Sectors 1-26 only.
