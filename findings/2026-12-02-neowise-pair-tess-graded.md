# TYC 3384-347-1 and TYC 1316-1554-1: pre-registered TESS and ASAS-SN tests graded (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human expert has checked this
yet. CC BY 4.0. Graded on 2026-12-02 ~07:00-07:40 UTC, before Gaia DR4 is released (11:00 UTC today), against
`findings/2026-11-29-neowise-pair-prereg.md` (amendment 1: TESS part A, ASAS-SN part B, written 29 Nov before any
TESS or ASAS-SN data of either star were fetched). Job `neowise-pair-tess-v1` (Blade, 1 Dec 22:28-22:49 UTC, all
unit tests passed). Graders `pair_grade.py` 0.1.0 and `asassn_grade.py` 0.1.0 (`runbook/neowise-pair-tess-v1/`).
Results: `data/neowise-pair-tess-v1/` (grader JSON, TESS sector table, the ASAS-SN light curves used, fold plots).
Nothing below was fitted to TESS or ASAS-SN; the ephemerides are the NEOWISE ones frozen on 29 Nov.

## Verdicts under the frozen rules

| star | TESS T1 (period) | TESS T2 (timing) | TESS controls | TESS verdict | ASAS-SN g | ASAS-SN V | overall |
|---|---|---|---|---|---|---|---|
| TYC 3384-347-1 | PASS | PASS | **FAIL** | not CONFIRMED | **CONFIRMED** (k 60 of n 61, 57 nights, p 3.1e-50) | INCONCLUSIVE (no faint point) | **strong candidate, not claimed** |
| TYC 1316-1554-1 | PASS | PASS | **FAIL** | not CONFIRMED | **FAIL** (k 15 of n 40; k/n 0.375 <= 0.48) | INCONCLUSIVE (k 4 of 8, p 0.10) | **not claimed** |

The rule required TESS CONFIRMED (controls pass AND T1 AND T2) and no failing ASAS-SN band before any claim. Neither
star meets it, so neither is claimed today. The binding decision moves to the three Gaia DR4 tests frozen on
29 Nov (`findings/2026-11-29-neowise-pair-dr4-prereg.md`, D1-D3), graded after today's release.

## Why the TESS controls failed
- BN Scl (known eclipsing binary, P = 3.6505249 d) was found at 1.8252629 d, exactly half its period
  (2 x 1.8252629 = 3.6505259 d, 3e-7 relative), with equal odd and even depths (17.0% / 17.6%). The frozen
  control check accepts only the full period, while T1 for the candidates explicitly accepts half the period.
  The control found the right signal, but the frozen check did not accept the half-period answer.
- HD 157949 had no TESS light curve in the pipeline (no TIC match), so it could not pass.
This is a flaw in the pre-registration, not evidence about either star. It is recorded here and not fixed after the
fact. The DR4 tests do not depend on it.

## What TESS shows (reported; T1/T2 are binding parts of the frozen test)

| | TYC 3384-347-1 | TYC 1316-1554-1 |
|---|---|---|
| TIC / Gaia DR3 | 470962307 / 968093290740779008 | 247947719 / 3350075697770930304 |
| sectors (pipeline) | 20 (TESS-SPOC), 60, 73 (QLP) | 44, 45, 71, 72 (TESS-SPOC) and one labelled "1751" (122 bins) |
| TESS period, folded at half (d) | 2.0003430 -> P = 4.0006861 | 0.81309483 -> P = 1.6261897 |
| relative difference from NEOWISE P | 1.8e-5 | 1.0e-5 |
| difference from Gaia DR3 SB1 P | -0.00047 d (2.3 sigma of DR3) | -0.0000947 d (6.7 sigma of DR3) |
| box S/N | 3062 | 200 |
| odd / even depth (two different eclipses) | 18.3% / 13.4% | 7.2% / 4.2% |
| per-sector depth (both eclipses folded) | 15.6%, 16.3%, 16.5% | 5.4-5.7% in 4 sectors |
| TESS t0 on the NEOWISE ephemeris | phase 0.5053, 0.0046 from the secondary | phase 0.4991, 0.0111 from the secondary (0.488) |

Both folds (`fu_fold_968093290740779008.png`, `fu_fold_3350075697770930304.png`) show detached eclipses with two
depths. TESS pixels are 21"; the brightest Gaia/TIC neighbours (TIC 470962312, Tmag 14.88 at 44"; TIC 247947696,
Tmag 13.43 at 31") hold about 3% and 5% of the aperture light, too little to make an 18% or 7% dip even if they
vanished. In both stars TESS agrees with the NEOWISE period and disagrees with Gaia DR3's, most clearly for
TYC 1316-1554-1 (6.7 sigma). That is the first TESS check of D1's prediction ("NEOWISE FAVOURED").

## What ASAS-SN shows (binding part B)
Sky Patrol v2 light curves (pulled on 1 Dec 22:4x UTC; the service printed that v2 was retired that day, so these
CSVs are kept in the repo as fetched).
- **TYC 3384-347-1, g (Sep 2017 - Nov 2024, 486 points):** 60 of the 61 points that are >= 0.041 mag faint lie inside the
  frozen eclipse windows (union width 0.14 orbit), on 57 different nights (31 primary, 29 secondary). The
  binomial p is 3.1e-50 (by hand: 61 x 0.86 x 0.14^60 + 0.14^61 = 3.08e-50). Points within 0.015 orbit of the
  primary are on median 0.230 mag faint (22 points), of the secondary 0.120 mag (20 points). The one faint point
  outside is at phase -0.040. **CONFIRMED.**
- **TYC 3384-347-1, V (2012-2018, 256 points):** no faint point and no point at all within either eclipse core.
  Successive V epochs fall at nearly the same phase (e.g. 0.190, 0.201, 0.201 four days apart), because the period
  is within 0.02% of exactly 4 days and the survey observed each night at a similar time. The eclipses were never
  sampled, which is INCONCLUSIVE under the rule (not FAIL: the core-absence rule needs >= 10 core points). This
  4.0007-d near-commensurability also explains why ground surveys never listed the star.
- **TYC 1316-1554-1, g (1,044 points, scatter s = 0.068 mag):** the faint threshold (3 s = 0.204 mag) is above the
  optical eclipse depths TESS implies (~0.05-0.08 mag), so the "faint" points are mostly noise and the ratio rule
  gives FAIL. Reported only: the core medians are +0.070 mag at the primary (49 points) and +0.029 mag at the
  secondary (42 points), the size TESS predicts. Under the frozen rule this is still a FAIL, and the star is
  not claimed.

## Catalogue check on the day (2 Dec ~07:00 UTC)
VizieR ten-catalogue cone (60"): TESS EBs Prsa+ 2022 and Kostov+ 2025 (tables 3-4), TESS OBA(F) EBs (IJspeert
2021, 2024), ASAS-SN variables, ATLAS, ZTF (Chen+ 2020), GCVS/NSV, ASAS, VSX. The only entries at either position
are VSX "VAR" stars from Gaia DR3 with periods of 0.0203 d and 0.0147 d (29 and 21 minutes, not eclipses). Neither
star is in Gaia DR3's variability classification table (AIP TAP, zero rows). A web search for both names and TIC
ids finds only this project. Eclipses by Appointment: the scan job (`eba-scan-k3-v1`) is still queued; a
repository search for these ids is listed as pending.

## Limits
TESS cannot place the eclipses on the target by itself (21" pixels). The timing match to the NEOWISE ephemeris,
which comes from resolved 6" NEOWISE and Gaia data, ties them to it. ASAS-SN pixels are 8"; the nearest catalogued neighbours
(above) are 31-44" away and 3-4 mag fainter. The ASAS-SN grade uses camera-normalised magnitudes as frozen. Graded by code;
the p-value, two phases and the T1/T2 numbers were re-checked by hand. Made with AI agents; not checked by a
human expert.
