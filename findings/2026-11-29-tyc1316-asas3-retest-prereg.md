# Pre-registration: ASAS-3 (2002-2009) re-test of TYC 1316-1554-1 on its NEOWISE eclipse ephemeris (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~04:40 UTC. Made with AI agents working in MV2's name; not yet checked by a
human expert. Licence: CC BY 4.0.

## What is already known to us (stated so the reader can judge independence)
- The NEOWISE test (findings/2026-11-29-sb1-flags-neowise-prereg.md) FAILED for this star under its frozen rule
  (6 of 24 faint W1 exposures inside the Gaia-ephemeris window). Looked at after the fact
  (findings/2026-11-29-sb1-flags-neowise-graded.md), the faint W1 exposures lie on two tracks, a deep one at
  Gaia's conjunction 0 and a shallower one 0.488 of an orbit later, both drifting at the same rate, which a
  shorter period removes. That ephemeris was fitted to NEOWISE (2014-2024) only.
- ASAS-3 (V band, 2002-2009) was never used to fit it. Its earlier test (findings/2026-11-26-tyc1316-asas3-rule.md,
  graded in findings/2026-11-26-tyc1316-asas3.md) froze the data cuts (aperture MAG_2, grades A/B, 332 points)
  and found six faint points (V >= 10.793, baseline 10.686 + 3 sigma). Their times and magnitudes are public and
  were read before this file was written; their phases on the ephemeris below had NOT been computed.

## Ephemeris under test (frozen; fitted to NEOWISE only)
Primary minimum T0 = BTJD 387.9711 (= HJD 2457387.9711), P = 1.6261734 d (Gaia DR3: 1.62628433 +- 0.0000141 d).
Secondary at phase 0.488. ASAS-3 time HJD' = HJD - 2450000 -> BTJD = HJD' - 7000 (HJD vs BJD_TDB <= 0.001 d,
ignored). Phase f = ((BTJD - T0)/P) mod 1, wrapped to (-0.5, 0.5]. Extrapolated 1 sigma timing error at the
ASAS-3 epochs (N = -1,370 to -2,930 orbits): about 0.009 orbit.

## Test A (binding, graded by hand in this run): the six frozen faint points
Windows: primary |f| <= 0.075, secondary |f - 0.488| <= 0.075 (total chance w = 0.30 for a point unrelated to
the ephemeris). k = faint points inside either window, n = 6.
- SUPPORTS the ephemeris: binomial P(K >= k | 6, 0.30) < 0.01 (k >= 5).
- CONFIRMS: P < 1e-3 (k = 6).
- Otherwise NOT SUPPORTED (ASAS-3 alone is too noisy to refute: its sigma 0.036 mag is close to the
  expected V depths of ~0.10 and ~0.04 mag).
Reported, not binding: how many of the six fall in the primary window alone (chance 0.15 each).

## Test B (binding for the code re-grade, compete job tyc1316-asas3-retest-v1)
Same 332 points. Core = |f| <= 0.030 (central part of the primary eclipse). Baseline = 0.15 <= |f| and
|f - 0.488| >= 0.15 (both wrapped). Statistic: number of core points fainter than the baseline median, sign test
against 0.5. CONFIRMS if one-sided binomial p < 1e-3 AND median(core) - median(baseline) >= 0.03 mag;
REFUTES if median(core) - median(baseline) <= 0.01 mag with >= 15 core points; else INCONCLUSIVE.
Reported: the same for a secondary core |f - 0.488| <= 0.030; and Test B on the Gaia DR3 ephemeris
(T0 = BTJD 387.9941, P = 1.62628433) as a comparison.

## What a pass would mean
An ephemeris fitted only to 2014-2024 infrared data predicting where 2002-2009 optical eclipses fall, 1,400-2,900
orbits earlier, would confirm TYC 1316-1554-1 as an eclipsing binary and fix its period to ~5e-6 d.
