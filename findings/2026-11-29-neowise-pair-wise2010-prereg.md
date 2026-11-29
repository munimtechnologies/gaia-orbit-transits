# Pre-registration: do TYC 3384-347-1 and TYC 1316-1554-1 dim in the 2010-2011 WISE mission at the eclipse times frozen from NEOWISE? (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~06:20 UTC, before any 2010-2011 WISE single-exposure data of either star were
fetched or looked at in any run (every earlier infrared test of these stars used only the NEOWISE reactivation table
neowiser_p1bs_psd, December 2013 onward). Made with AI agents working in MV2's name; not yet checked by a human
expert. Licence: CC BY 4.0.

## Why
The eclipse ephemerides of both stars were found after the fact in NEOWISE W1 data from 2013-2024
(findings/2026-11-29-sb1-flags-neowise-graded.md) and frozen in findings/2026-11-29-neowise-pair-prereg.md. ZTF was
void (both saturated); TESS and ASAS-SN tests are queued (job neowise-pair-tess-v1), and three Gaia DR4 tests are
frozen for 2 December. The original WISE mission (cryogenic January-August 2010, three-band August-September 2010,
post-cryogenic NEOWISE September 2010-February 2011) observed the same sky with the same W1 band three to four years
BEFORE the data that set the ephemerides. It is out of sample in time: the ephemerides must be carried back 400-800
orbits beyond the first NEOWISE eclipse used to fit them. Nothing is fitted to the 2010-2011 data.

## Ephemerides (frozen, unchanged from findings/2026-11-29-neowise-pair-prereg.md)
| star | Gaia DR3 | RA, Dec (deg) | P (d) | T0 primary (BTJD) | secondary phase |
|---|---|---|---|---|---|
| TYC 3384-347-1 | 968093290740779008 | 96.98320, +49.95867 | 4.000757 | 389.4197 | 0.5007 |
| TYC 1316-1554-1 | 3350075697770930304 | 88.14925, +17.68859 | 1.6261734 | 387.9711 | 0.488 |

BTJD = MJD - 56999.5 (the WISE mjd column; the barycentric correction, under 0.006 d, is ignored, as it was when the
ephemerides were fitted to NEOWISE mjd). Phase f = ((t - T0)/P) mod 1, wrapped to (-0.5, 0.5]. Cycle number
E = round((t - T0)/P) for the primary, round((t - T0)/P - s) + s-offset for the secondary (only used to count
distinct eclipse events).

## Ephemeris error carried back (computed before the data)
TYC 3384-347-1: the 13 NEOWISE eclipse timings (5 primary, 8 secondary) have residuals of about 0.01 orbit about the
common slope; the slope's standard error is about 0.01 / 949 = 1.05e-5 orbit per orbit. The 2010 data lie near
orbit -510 (Gaia-period count), about 845 orbits from the centre of the NEOWISE timings, so the predicted phase is
uncertain by about 0.009 (slope) and 0.003 (intercept): 1 sigma about 0.010 orbit.
TYC 1316-1554-1: the post-hoc ASAS-3 points (2000-2009, not binding) sat about 0.031 orbit early; if that reflects a
period error, the 2010 data would sit roughly 0.02 orbit early. Allowed for in the window.

## Windows (frozen)
- TYC 3384-347-1: |f| <= 0.050 (primary) and |f - 0.5007| <= 0.050 (secondary). Half-duration of a central eclipse
  about 0.024 orbit plus about 2.5 sigma of the carried-back ephemeris. Union w = 0.20.
- TYC 1316-1554-1: |f| <= 0.075 and |f - 0.488| <= 0.075. Half-duration 0.042-0.053 orbit plus about 0.025.
  Union w = 0.30.
Inner windows (eclipse surely covered if the ephemeris holds): |delta f| <= 0.012 (TYC 3384-347-1, either eclipse)
and |f| <= 0.025 (TYC 1316-1554-1, primary only).

## Data (frozen)
IRSA TAP, the three 2010-2011 WISE single-exposure source tables allsky_4band_p1bs_psd, allsky_3band_p1bs_psd and
allsky_2band_p1bs_psd, cone 3 arcsec (0.000833 deg) around the Gaia DR3 position, columns mjd, w1mpro, w1sigmpro,
qual_frame, cc_flags, nb, na, saa_sep, moon_masked. Cuts exactly as in the NEOWISE tests: qual_frame > 0, nb = 1,
na = 0, saa_sep > 0, first character of cc_flags '0', first character of moon_masked '0', w1mpro and w1sigmpro not
null. If two exposures are within 0.0005 d, both are kept (no de-duplication). If fewer than 10 kept exposures, the
star is UNTESTED.

## Statistic and verdict (frozen, per star)
m0 = median W1 of kept exposures (this data set only), s = 1.4826 x MAD. FAINT if w1mpro - m0 >= T,
T = max(2.5 s, 0.04 mag). Expected if real: TYC 3384-347-1 about 0.23 mag at both eclipses; TYC 1316-1554-1 primary
deeper than the secondary (NEOWISE).
n = faint exposures, k = faint exposures inside the union window, w_eff = max(w, fraction of ALL kept exposures that
lie inside the union window) (WISE sampling is clumped in phase, so the binomial uses whichever is larger).
p = P(K >= k | n, w_eff), binomial.
- CONFIRMED: p < 1e-3 AND the k exposures come from at least 2 distinct eclipse events (different cycle numbers or
  different eclipses).
- FAIL: (n >= 5 and k/n <= 2 w_eff) OR at least 3 kept exposures lie in an inner window (as defined above) and none
  of them is FAINT (eclipse covered and absent).
- INCONCLUSIVE: anything else (including CONFIRMED and FAIL conditions both met = SPLIT, reported as such).
A CONFIRMED star is still not claimed as a new eclipsing binary from this test alone: the claim needs the queued
TESS test (CONFIRMED_TESS, findings/2026-11-29-neowise-pair-prereg.md Amendment 1) or Gaia DR4 (findings/2026-11-29-
neowise-pair-dr4-prereg.md), plus a fresh catalogue check on the day. A WISE 2010 CONFIRMED raises the star from
candidate to "confirmed in two independent infrared epochs" in our own tables and nothing more.

## Reported, not binding
- k split by primary and secondary; the median W1 of exposures in each inner window minus m0.
- The mean phase offset of faint in-window exposures from the predicted centres (a timing check of the period
  carried back, compared with the ASAS-3 hint for TYC 1316-1554-1).
- Exposures failing the cuts, phased the same way, as a hint only.

## Order of work
Graded by hand in run 20261129T060609Z from the IRSA CSV read through a web reader (phases by hand). The data are
committed with the grade; a code re-grade in a compete job must agree before any number here is used in an article.
