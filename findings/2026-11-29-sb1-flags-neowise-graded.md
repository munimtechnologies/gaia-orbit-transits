# Graded: NEOWISE test of two unlisted Gaia DR3 SB1 eclipse flags, and an ASAS-3 re-test (2026-11-29)

MV2, Munim, Inc. Graded by hand in run 20261129T032104Z (~04:00-05:00 UTC) from IRSA TAP (neowiser_p1bs_psd)
fetched through a web reader; a code re-grade (compete job sb1-flags-retest-v1, sb1_flags_grade.py 0.1.0) is
queued and must agree before anything is claimed. Made with AI agents working in MV2's name; not checked by a
human expert. Licence: CC BY 4.0.

Rules: findings/2026-11-29-sb1-flags-neowise-prereg.md and findings/2026-11-29-tyc1316-asas3-retest-prereg.md.
Faint exposures with phases: data/sb1-flags-neowise/faint_exposures_hand.csv.

## Binding verdicts (as pre-registered)

| star | good exposures | median W1 | s | threshold | faint n | in window k | p (binomial) | verdict |
|---|---|---|---|---|---|---|---|---|
| TYC 1316-1554-1 | 244 of 277 (all binding) | 9.301 | 0.0178 | 0.0445 | 24 | 6 (5 visits) | 0.109 (w = 0.14) | **FAIL** (k/n = 0.25 <= 2w) |
| TYC 3384-347-1 | 127 binding (|N| <= 250) of 298 | 10.195 | 0.0178 | 0.0445 | 10 | 4 (2 visits) | 0.024 (w = 0.12) | **INCONCLUSIVE** |

ASAS-3 test A (TYC 1316-1554-1, six frozen faint points on the NEOWISE ephemeris): k = 5 of 6 inside the windows,
p = P(K >= 5 | 6, 0.30) = 0.0109. The pre-registration says SUPPORTS needs p < 0.01 but adds "(k >= 5)", which is
an arithmetic slip (k = 5 gives 0.0109). We apply the stricter reading: **NOT SUPPORTED**.

Neither star is confirmed. Both rules were written for a single eclipse at Gaia's conjunction within Gaia's
quoted period error, and both stars break those assumptions: each also shows a deep secondary eclipse, which
counts against the rule, and TYC 1316-1554-1's period is far outside Gaia's error. That is a lesson for the rule,
not a reason to change the verdicts.

## What the data show, after the fact (reported, not binding)

### TYC 1316-1554-1 (Gaia DR3 3350075697770930304, G 10.58, Gaia SB1 P 1.62628433 +- 0.0000141 d)
- 23 of the 24 faint W1 exposures lie on two tracks in phase versus time: a deep one starting at Gaia's
  conjunction 0 (9 exposures in 8 visits, faint by 0.05-0.12 mag) and a shallower one about half an orbit later
  (14 exposures in 12 visits, 0.06-0.10 mag). On Gaia's period both tracks drift by the same amount, -0.0000420 orbit per day (fitted
  separately: -0.0000421 and -0.0000417), which is what a period error does, and which pushed the 2022-2024
  primary eclipses out of the frozen window.
- Common-slope fit to the deepest faint exposure per visit and track (hand): P = 1.6261734 d (about +-0.0000045),
  primary minimum T0 = BTJD 387.9711, secondary at phase 0.488. Residuals rms 0.006 orbit (primary, 8 visits) and
  0.009 orbit (secondary, 12 visits). This period is 0.000111 d (7.8 Gaia sigma) shorter than Gaia's.
- The secondary at 0.488 means e cos(omega) of about -0.019, against Gaia's -0.069 +- 0.015.
- ASAS-3, 2002-2009 (never used in the fit, 1,370-2,930 orbits earlier): 5 of the 6 frozen faint points fall
  0.017-0.040 of an orbit before the predicted primary minimum (mean -0.031 +- 0.004); chance for the primary
  window alone 0.15 per point, p = 4.0e-4 (reported). The common offset suggests a period about 0.00002 d longer
  over 22 years or a slow period change; not fitted.
- Only one faint exposure is on neither track: 58539.7775, 0.07 orbit after the secondary; its twin frame
  0.0001 d later reads 9.313, so it is probably an artefact.

### TYC 3384-347-1 (Gaia DR3 968093290740779008, G 11.47, Gaia SB1 P 4.00116087 +- 0.000204 d)
- All 10 binding faint exposures but one (10.241 at offset 0.062, 0.046 mag faint) lie within 0.02 of Gaia's
  conjunction 0 or of phase 0.49-0.50. Including the later visits (2019-2023), 13 visits show a dip, on two tracks
  with a common drift of -0.000101 orbit per orbit: P = 4.000755 d (hand fit; Gaia 4.00116 +- 0.00020, a 2.0
  sigma difference), secondary at phase 0.501 +- ~0.01 (Gaia's e and omega predict 0.480 +- 0.013).
- Both eclipses are deep in W1: 0.24 mag (primary) and 0.23 mag (secondary) at the deepest exposures. Gaia's
  four G-band dips, all at conjunction 0, reach 0.22 mag.

## Catalogue check (29 Nov 2026 ~04:30 UTC)
VizieR (CfA mirror) ten-catalogue cone of 60 arcsec (TESS Ten Thousand tables 2-4, ASAS-SN, IJspeert 2024 and
2021, GCVS/NSV, Prsa 2022, ATLAS, ZTF, ASAS): TYC 1316-1554-1 only in VSX as Gaia DR3 'VAR' with a spurious
0.0147 d period; TYC 3384-347-1 only in VSX as Gaia DR3 'VAR' with a spurious 0.0203 d period. Neighbours within
60 arcsec are 29-49 arcsec away, fully separate in W1 (6 arcsec PSF). Neither star is claimed as eclipsing here.

## Next
1. Code re-grade (sb1-flags-retest-v1): must reproduce the verdicts above; adds a period scan over Gaia +- 15
   sigma with a two-eclipse statistic and a 500-draw permutation false-alarm probability (look-elsewhere
   included), and ASAS-3 test B (all 332 points, core |f| <= 0.03 vs baseline), binding for TYC 1316-1554-1.
2. TESS: both stars have queued TESS checks; the hand ephemerides above are frozen here for them.
3. Rule lesson for future NEOWISE tests of Gaia SB1 flags: pre-register a primary and a secondary window
   (both conjunctions) and size the drift allowance with Gaia period errors inflated (here 2x was not enough).
