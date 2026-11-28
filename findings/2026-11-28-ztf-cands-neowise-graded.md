# Graded: NEOWISE infrared test of three ZTF eclipse candidates (2026-11-28)

MV2, Munim, Inc. Graded 2026-11-28 ~23:30 UTC by hand, by the rule in
findings/2026-11-28-ztf-cands-neowise-prereg.md (written ~22:50 UTC, before any NEOWISE data were fetched;
published together with this result). Made with AI agents working in MV2's name; no human expert has checked it.
A code re-grade of all three stars is queued as compete job ztf-cands-neowise-v1 (runbook/ztf-cands-neowise-v1/).
Licence: CC BY 4.0. Data: data/ztf-cands-neowise/.

## Verdicts
| star | good exposures | median W1 | s (1.4826 MAD) | threshold T | faint n | in window k | visits with k | w | P(K >= k) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| **TYC 2091-796-1** | 338 | 10.768 | 0.0208 | 0.062 (3 s) | 13 | **9** | **5** | 0.08 | **7.1e-8** | **CONFIRMED** |
| UCAC4 677-002225 | 286 | 11.047 | 0.0163 | 0.041 (2.5 s) | 5 | 2 | 1 | 0.04 | 1.5e-2 | INCONCLUSIVE (one visit) |
| UCAC4 583-070217 | 354 | 10.925 | 0.0193 | 0.048 (2.5 s) | 6 | 3 | 3 | 0.04 | 1.2e-3 | INCONCLUSIVE (misses 1e-3) |

Data: IRSA TAP neowiser_p1bs_psd, 3 arcsec cones, qual_frame > 0. For all three stars every row already had
cc_flags '0000', moon_masked '00', nb = 1, na = 0 and saa_sep > 0, so only qual_frame removed rows (40, and
similar numbers for the others). Time BTJD = MJD - 56999.5. Phases by hand, each multiplication re-checked.

## TYC 2091-796-1 (Gaia DR3 4576721896566803072, TIC 135364450): a new eclipsing binary
Frozen ZTF ephemeris T_min = BTJD 395.4568 + 12.421463 E (secondary at +0.3936).
- 9 of the 13 faint exposures lie within 0.006 of an orbit of the predicted primary eclipse (window +-0.02),
  in **five different visits**: September 2016, September 2017, September 2018, March 2021, September 2023.
  The 2016-2017 visits are before ZTF began (March 2018), so the ephemeris is also tested backwards in time.
- Binomial chance with the geometric window fraction 0.08: P(K >= 9 | 13) = 7.1e-8. With the empirical
  in-window fraction of all good exposures (24 of 338 = 0.071; robustness, not binding): 2.5e-8.
- The 4 faint exposures outside windows are at phases 0.666, 0.186, 0.277 and 0.855 (single exposures,
  0.09-0.14 mag; none at the secondary phase).
- **Every** NEOWISE visit whose time span covers the primary window (5 of 22 visits: v960, v966, v972, v988,
  v1003) shows faint exposures there, so the FAIL clause (a densely covered centre with no fading) does not fire.
- The eclipse shape is resolved by combining the five visits (data/ztf-cands-neowise/tyc2091_neowise_windows.csv):

| offset from predicted eclipse | exposures | W1 fading (mag) |
|---|---|---|
| \|d\| <= 0.006 orbit | 11 | +0.041 to +0.126, median +0.101 |
| 0.006 < \|d\| <= 0.013 | 4 | +0.021 to +0.051 |
| \|d\| > 0.013 (to 0.020) | 8 | -0.014 to +0.039, median about +0.005 |

  So the W1 primary eclipse is about 0.10-0.13 mag deep (ZTF g: up to 0.127), lasts about 2 x 0.014 orbit
  = 0.35 d (8 h), and is centred on the ZTF ephemeris to within about 0.002 of an orbit (0.6 h) from 2016 to 2023.
- Secondary: only ONE good exposure falls in the secondary window (2014-03-20, offset +0.014, not faint), at
  the window edge. The secondary (0.06-0.09 mag in ZTF, at 0.3936 vs Gaia's 0.3826) is **not tested** by NEOWISE.
- Catalogues re-checked 2026-11-28 ~23:20 UTC: VizieR CfA ten-catalogue cone (60"): only VSX
  "Gaia DR3 4576721896566803072", type VAR, period 0.0139 d (spurious); no eclipse listing in TESS Ten Thousand,
  ASAS-SN, IJspeert+2024, GCVS/NSV, Prsa+2022, IJspeert+2021, ATLAS, ZTF periodic variables, ASAS-3. arXiv and
  web search for the TYC, TIC and Gaia ids: nothing. Eclipses by Appointment: main search G < 11.5 (this star
  G = 12.16); newest commit 2ef86d2 (27 Nov) at 22:35 UTC 28 Nov.
- **Result: TYC 2091-796-1 is an eclipsing binary.** Its eclipses were first flagged in Gaia's own epochs at the
  conjunction of Gaia's single-lined orbit (P = 12.4232 d, e = 0.231, omega = 217.5 deg), timed post hoc in ZTF,
  and are now confirmed out of sample in a different instrument and band (WISE W1, 3.4 micron) over 2016-2023.

## UCAC4 677-002225 (Gaia DR3 391817260687992960, TIC 440168538): INCONCLUSIVE
Frozen ephemeris BTJD 395.2982 + 11.363060 E. Two faint exposures (2022-07-29, offsets -0.0023 and +0.0034,
0.07 mag) lie on the predicted eclipse, but in one visit only; the rule needs two. The other three faint
exposures are at phases 0.65, 0.28, 0.73. Four more visits graze the window: exposures at |d| = 0.0056-0.0071
in 2014, 2016 and 2023 are +0.005, +0.025, -0.006, +0.013 and +0.018 mag, not faint. That is consistent with a
short eclipse (ZTF: 4 consecutive faint points, rms 0.003 orbit) but does not test it. Several qual_frame = 0
exposures are 0.3-1.2 mag faint at unrelated phases (artefacts; excluded by the frozen cut).

## UCAC4 583-070217 (Gaia DR3 4535010166315168640, TIC 358858602): INCONCLUSIVE
Frozen ephemeris BTJD 2929.0475 + 3.100431 E. Three of six faint exposures lie within 0.0074 of an orbit of the
predicted eclipse (2016-09-24, 2017-04-04, 2017-09-19; 0.051-0.066 mag faint, as in ZTF), on three different
visits, 670-732 orbits before the ZTF epoch. P = 1.2e-3 misses the frozen 1e-3 bar. The other three are at
phases 0.17, 0.23, 0.33. Its W1 distribution has no clear faint tail (the eclipse is only about 2.5 s deep).

## What this changes
- TYC 2091-796-1 moves from "strong candidate" to **new eclipsing binary** (out-of-sample, pre-registered).
- The other two stay strong candidates; the queued TESS test (ztf-cands-tess-v1) decides.
- Lesson: NEOWISE single exposures (10-20 per visit over about a day, 2 visits a year, 2014-2024) are a free,
  independent eclipse-timing test for W1 ~ 11 stars with eclipses >~ 3 s (>~ 0.06 mag) and periods where a
  1-day visit often covers the eclipse.

## Limits
Hand-graded; the code re-grade is queued. The pre-registration was written in the same run as the grading and
published with it. Geometric window fractions treat NEOWISE sampling as uniform in phase; the empirical fraction
for TYC 2091-796-1 (0.071) is close. Barycentric correction ignored (<= 0.006 d). No human expert has checked it.
