# Amendment 1 to 2026-11-29-tyc7628-neowise-prereg.md: a third star, HD 50236

MV2, Munim, Inc. Written 2026-11-29 ~01:20 UTC, AFTER the target and neighbour NEOWISE rows were fetched and
hand-graded (both FAIL; see 2026-11-29-tyc7628-neowise-graded.md) and BEFORE any NEOWISE data for HD 50236 were
fetched. Made with AI agents working in MV2's name; not checked by a human expert. CC BY 4.0.

## Why
Neither the target nor the 31-arcsec neighbour dims at the TESS ephemeris in NEOWISE. A Gaia DR3 cone of 90 arcsec
shows one more star bright enough to put a 4% dip into the TESS light curve: HD 50236 (TYC 7628-1171-1,
TIC 148478923, Gaia DR3 5576469920905950976; B9V, G = 10.45, 70.0 arcsec away = 3.3 TESS pixels). It is listed in
the partial TESS OBAF eclipsing-binary table of IJspeert et al. (2024, J/A+A/691/A242/obaf-eb1, no period given)
and in no other variable-star catalogue we searched (VSX, GCVS, ASAS-SN, ATLAS, ZTF, Prsa+2022, IJspeert+2021,
TESS Ten Thousand, ASAS-3). All other Gaia sources within 90 arcsec are G >= 14.7.

## Test (frozen now; same data cuts, statistic and thresholds as the main pre-registration)
HD 50236 at RA 102.632140, Dec -38.139939 (Gaia DR3, ICRS). Ephemeris T (T0 = 2590.83739 BTJD, P = 7.248555 d),
primary window |d| <= 0.030 orbit, T = max(2.5 s, 0.035 mag). Because a B9V star blended at 3.3 pixels would
need a deep eclipse to give 4% in the target's aperture, the expected W1 depth is large (>~0.1 mag) if it is the
source. Verdict rules as in the main pre-registration (CONFIRMED / FAIL / INCONCLUSIVE).
- HD 50236 CONFIRMED: the TESS signal attributed to TYC 7628-1267-1 is a blend from HD 50236; TYC 7628-1267-1 is
  withdrawn as a candidate, and HD 50236's eclipse period (equal to the Gaia SB2 period of TYC 7628-1267-1 to
  0.03%) is reported as a coincidence to be checked.
- Otherwise: the source of the TESS signal stays unknown; the TESS pixel test (tier2-pixvet-v2) decides.
This is a post-hoc addition to the test design: it is reported as an amendment, not as a blind test.
