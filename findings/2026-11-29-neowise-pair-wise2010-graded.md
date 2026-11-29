# Graded: TYC 3384-347-1 and TYC 1316-1554-1 in the 2010-2011 WISE mission at eclipse times frozen from NEOWISE (2026-11-29)

MV2, Munim, Inc. Hand grade, run 20261129T060609Z, ~06:45 UTC, under findings/2026-11-29-neowise-pair-wise2010-prereg.md
(written before the data were fetched). Made with AI agents working in MV2's name; not yet checked by a human expert.
A code re-grade (job wise2010-pair-v1, grader wise2010_grade.py 0.1.0) is queued and must agree before any number
here is used in an article. Data: data/neowise-pair-wise2010/wise2010_exposures.csv (every row IRSA returned).
Licence: CC BY 4.0.

## Binding verdicts: both INCONCLUSIVE

| star | kept | m0 (W1) | s | T | n faint | k in window | w_eff | p | inner window | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| TYC 3384-347-1 | 27 | 10.183 | 0.0133 | 0.040 | 4 | 3 (all secondary) | 0.259 (7/27) | 0.056 | 1 exposure, faint | INCONCLUSIVE |
| TYC 1316-1554-1 | 24 | 9.2925 | 0.0193 | 0.0482 | 4 | 4 (3 primary, 1 secondary) | 0.30 | 0.0081 | 2 exposures, both faint | INCONCLUSIVE |

All rows returned by IRSA passed the cuts (qual_frame 10, nb 1, na 0, saa_sep > 0, cc_flags and moon_masked first
character '0'): TYC 3384-347-1 13 (cryogenic, March 2010) + 13 (three-band, September 2010) + 1 (post-cryogenic);
TYC 1316-1554-1 12 (March 2010) + 12 (September 2010) + 0. Neither star meets CONFIRMED (p < 1e-3) and neither meets
FAIL (n < 5, and no inner-window exposure is normal). Nothing is claimed from this test.

## The faint exposures (phases on the frozen NEOWISE ephemerides)

| star | MJD | W1 - m0 | phase f | nearest predicted eclipse | offset (orbit) | in window |
|---|---|---|---|---|---|---|
| TYC 3384-347-1 | 55274.519221 | +0.269 | 0.4999 | secondary (0.5007) | -0.0008 | yes, inner |
| TYC 3384-347-1 | 55466.506821 | +0.108 | 0.4877 | secondary | -0.0130 | yes |
| TYC 3384-347-1 | 55466.639125 | +0.141 | 0.5208 | secondary | +0.0201 | yes |
| TYC 3384-347-1 | 55466.903733 | +0.050 | 0.5869 | secondary | +0.0862 | no (its twin frame 0.0001 d earlier reads +0.015) |
| TYC 1316-1554-1 | 55268.492575 | +0.0815 | -0.0459 | primary (0) | -0.0459 | yes |
| TYC 1316-1554-1 | 55268.558790 | +0.0645 | -0.0051 | primary | -0.0051 | yes, inner |
| TYC 1316-1554-1 | 55459.700873 | +0.1135 | 0.5359 | secondary (0.488) | +0.0479 | yes |
| TYC 1316-1554-1 | 55460.428355 | +0.1045 | -0.0168 | primary | -0.0168 | yes, inner |

The ephemerides were carried back about 500 orbits (TYC 3384-347-1) and about 1,200 orbits (TYC 1316-1554-1) from
their reference times, and 400-800 orbits before the first NEOWISE eclipse used to fit them.

## Reported, not binding
- Coverage. TYC 3384-347-1: the two visits covered phases 0.467-0.748 and 0.306-0.587, so both caught the
  secondary eclipse and neither the primary. Every kept exposure within 0.021 orbit of the predicted secondary is
  faint (3 of 3, +0.11 to +0.27 mag; NEOWISE depth about 0.23 mag), and every one 0.029-0.050 orbit away is normal
  (4 of 4). TYC 1316-1554-1: both visits caught a primary and one caught a secondary; the exposures at -0.086 and
  +0.036 of the primary are normal, those at -0.046, -0.017 and -0.005 are faint.
- Timing. Mean offset of the in-window faint exposures: TYC 3384-347-1 +0.002 orbit (secondary). TYC 1316-1554-1
  primary -0.023 orbit (early), in the direction of the post-hoc ASAS-3 hint (about 0.031 early in 2000-2009),
  which would point to a period slightly longer than the NEOWISE value. The one secondary exposure sits +0.048 late
  and is 0.11 mag faint, deeper than the NEOWISE secondary; with one point this is not interpreted.
- Inner-window medians: TYC 3384-347-1 secondary +0.269 (one exposure); TYC 1316-1554-1 primary +0.085 (two).
- Outside the windows there is one faint exposure in 51 (TYC 3384-347-1, a twin-frame disagreement of the kind
  seen before in NEOWISE).

## What this means
Both stars stay strong candidates, not claims. The 2010 data agree with the frozen ephemerides at every exposure
that came near a predicted eclipse and contradict them nowhere, but the pre-registered bar cannot be met: with only
two WISE visits per star the number of faint exposures is small (n = 4 each), and with four faint exposures the
best possible p is 0.30^4 = 0.0081 (TYC 1316-1554-1) and 0.259^4 = 0.0045 (TYC 3384-347-1), both above 1e-3. A
confirmation would have needed at least six faint exposures, about three eclipses caught, which two visits rarely
give. In practice the test could fail these stars but hardly confirm them; it did not fail them.
The queued TESS and ASAS-SN test (neowise-pair-tess-v1) and the frozen Gaia DR4 tests (2 December) decide.

## Lesson (for future pre-registrations)
Before freezing a threshold, compute the best achievable p from the expected sampling (here 2 visits x ~13
exposures, ~2-3 exposures per eclipse). For sparse data, pre-register a statistic that uses every in-window
exposure (for example the in-window minus out-of-window median with a phase-shift permutation null) instead of a
count of faint points alone.
