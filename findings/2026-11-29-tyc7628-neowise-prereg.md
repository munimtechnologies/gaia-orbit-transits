# Pre-registration: which star eclipses? NEOWISE test of TYC 7628-1267-1 and its neighbour TYC 7628-1335-1 (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~00:25 UTC, before any NEOWISE data for either star were fetched or looked at.
Made with AI agents working in MV2's name; not yet checked by a human expert. Licence: CC BY 4.0.

## Why
TYC 7628-1267-1 (TIC 148478890, Gaia DR3 5576469852185715200, G 10.86) is a Gaia DR3 double-lined binary
(P 7.2486 d). The tier-2 TESS full-frame-image fold found a 4.1% (blended) dip with T0 = 2590.83739 BTJD,
P = 7.248555 d, duration 0.290 d and a secondary at phase 0.465 (findings/2026-11-28-tier2-pixel-prereg.md).
TESS pixels are 21 arcsec, and a G = 11.46 neighbour, TYC 7628-1335-1 (Gaia DR3 5576469817825978240), sits
31 arcsec away inside the same pixels. Our prior odds were 45% target, 35% neighbour. ASAS-3 was inconclusive
(findings/2026-11-28-tyc7628-asas3-graded.md) and the TESS pixel test (tier2-pixvet-v2) is still queued.
NEOWISE W1 single exposures have a ~6 arcsec PSF, so the two stars are fully separate. If one of them eclipses
on the TESS ephemeris, its NEOWISE exposures at the predicted times must be faint and the other star's must not.
NEOWISE (Dec 2013 - Aug 2024) was never used to fit the ephemeris, and its 2014-2021 visits lie up to ~404
orbits before T0, so it also tests the period.

## Targets (positions: Gaia DR3 via SIMBAD, ICRS)
| star | role | RA, Dec (deg) | 2MASS K |
|---|---|---|---|
| TYC 7628-1267-1 | target (Gaia SB2) | 102.641904, -38.157798 | 9.67 |
| TYC 7628-1335-1 | neighbour, 31" | 102.639269, -38.166278 | 10.10 |

## Ephemerides (frozen; BTJD = BJD - 2457000; t = MJD - 56999.5, barycentric correction <= 0.006 d ignored)
- T (binding): T0 = 2590.83739, P = 7.248555 d. Primary window |d| <= 0.030 orbit (eclipse half-duration
  0.020 plus 0.010 for period drift). w = 0.060.
- G (reported only): same T0, P = 7.25085 d (Gaia DR3). Same window.
- Secondary (reported only): |d - 0.465| <= 0.030 on ephemeris T.
d = ((t - T0)/P) mod 1, wrapped to (-0.5, 0.5].

## Data (frozen; same as findings/2026-11-28-ztf-cands-neowise-prereg.md)
IRSA TAP neowiser_p1bs_psd, cone 3 arcsec. Keep qual_frame > 0, w1sigmpro not null, cc_flags first char '0',
nb = 1, na = 0, saa_sep > 0, moon_masked first char '0' (a cut whose column is unavailable is dropped and
reported). W1 only. A visit = exposures with no gap > 10 days.

## Statistic and verdict (frozen, per star)
m0 = median W1, s = 1.4826 x MAD. FAINT if w1mpro - m0 >= T, T = max(2.5 s, 0.035 mag). (Expected W1 depth:
~0.04-0.07 mag if the target eclipses, ~0.08-0.12 mag if the neighbour does.) n = faint exposures, k = faint
exposures in the primary window.
- CONFIRMED: binomial P(K >= k | n, 0.06) < 1e-3 AND in-window faint exposures from >= 2 visits.
- FAIL: n >= 5 and k/n <= 0.12, or n <= 4 while >= 2 visits each have >= 3 exposures inside the window
  (the window was covered and stayed bright).
- INCONCLUSIVE: anything else.

## Joint outcome (binding)
- Target CONFIRMED, neighbour not CONFIRMED: TYC 7628-1267-1 is the eclipsing star, a new double-lined
  eclipsing binary with a Gaia orbit (after a fresh catalogue check).
- Neighbour CONFIRMED, target not: the eclipse is on TYC 7628-1335-1; the SB2 is not shown to eclipse.
- Both CONFIRMED: unexpected at 31 arcsec; INCONCLUSIVE, reported as such.
- Neither: INCONCLUSIVE for both (unless the target FAILs, which lowers the target hypothesis).
Robustness (reported, not binding): k with the empirical in-window fraction of all good exposures; median W1
in-window minus out-of-window; the same counts on ephemeris G and for the secondary window.

## Order of work
Graded first by hand in run 20261129T000930Z (WebFetch of IRSA TAP; phases by hand, re-checked), then by
code in compete job tyc7628-neowise-v1 (neowise_grade.py with these targets), whose verdicts must agree with
the hand grade; any disagreement is reported and checked before anything is claimed.
