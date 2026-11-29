# Pre-registration: do two unlisted Gaia DR3 SB1 eclipse flags dim in NEOWISE at Gaia's conjunction? (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~03:50 UTC, before any NEOWISE data for either star were fetched or looked at.
Made with AI agents working in MV2's name; not yet checked by a human expert. Licence: CC BY 4.0.

## Why
The pre-registered blind search of all 7,978 short-period Gaia DR3 single-lined orbits
(findings/2026-11-25-g8-dr3-sb1-prereg.md, results findings/2026-11-26-g8-dr3-sb1-results.md) flagged two
stars that no catalogue we reached lists as variable of any kind, both with every Gaia dip at conjunction 0
(the visible star behind its companion):

| star | Gaia DR3 | G | BP-RP | P (d) | e_P (d) | dips (in window) | deepest G dip |
|---|---|---|---|---|---|---|---|
| TYC 3384-347-1 | 968093290740779008 | 11.47 | 0.72 | 4.00116087 | 2.04e-4 | 4 (4) | 0.221 mag |
| TYC 1316-1554-1 | 3350075697770930304 | 10.58 | 0.72 | 1.62628433 | 1.41e-5 | 5 (5) | 0.102 mag |

TYC 3384-347-1 is north of ASAS-3 and saturated in ZTF; TYC 1316-1554-1 was inconclusive in ASAS-3 (3 of 6
faint points in window, p = 0.29). NEOWISE W1 (2014-2024, 3.4 micron, ~6 arcsec PSF) was never used for
anything about these stars, so it is an out-of-sample test of Gaia's orbit by another instrument.

## Ephemerides (frozen; from Gaia DR3 nss_two_body_orbit via VizieR I/357/tbosb1, fetched 29 Nov ~03:40 UTC)
DR3 Tperi is days from 2016.0 = BTJD 389.0. Conjunction 0 is at true anomaly nu = 90 deg - omega (visible star
farthest from us); conjunction 1 at 270 deg - omega. Solved by hand with Kepler's equation and checked with the
series M = nu - 2e sin nu + (3/4)e^2 sin 2nu.

| star | Tperi | e | omega (deg) | conj 0 phase from Tperi | T0 = conj 0 (BTJD) | conj 1 offset (orbit) |
|---|---|---|---|---|---|---|
| TYC 3384-347-1 | 1.1515974 | 0.0345 +- 0.0205 | 157.07 +- 37.5 | -0.17623 | 389.4465 | 0.4797 |
| TYC 1316-1554-1 | -0.7543342 | 0.0776 +- 0.0104 | 153.43 +- 18.9 | -0.15470 | 387.9941 | 0.4558 |

t = MJD - 56999.5 (BTJD; barycentric correction <= 0.006 d ignored). N = round((t - T0)/P);
d = ((t - T0)/P) mod 1, wrapped to (-0.5, 0.5].

Windows (half-width = estimated half-duration of a central primary eclipse + 2 sigma period drift):
- TYC 1316-1554-1: half-duration ~0.042-0.053 orbit (M1 ~1.1, M2 ~0.8 Msun from f(m) = 0.144, a ~7.2 Rsun);
  2 sigma drift <= 0.035 orbit at the last NEOWISE visit (|N| <= ~1,940). Window |d| <= 0.070, w = 0.14.
  All visits are binding.
- TYC 3384-347-1: half-duration ~0.024 orbit (M2 ~0.88 Msun from f(m) = 0.163, a ~13.4 Rsun); its period is
  14x less precise, so only visits with |N| <= 250 (2 sigma drift <= 0.026 orbit) are binding, with window
  |d| <= 0.060, w = 0.12. Later visits are reported only (see robustness).

## Data (frozen; same cuts as findings/2026-11-28-ztf-cands-neowise-prereg.md)
IRSA TAP neowiser_p1bs_psd, cone 3 arcsec around the Gaia DR3 position. Keep qual_frame > 0, w1sigmpro not
null, cc_flags first char '0', nb = 1, na = 0, saa_sep > 0, moon_masked first char '0' (a cut whose column is
unavailable is dropped and reported). W1 only. A visit = exposures with no gap > 10 days.

## Statistic and verdict (frozen, per star)
m0 = median W1 of the binding exposures, s = 1.4826 x MAD. FAINT if w1mpro - m0 >= T, T = max(2.5 s, 0.035 mag).
Expected W1 primary depth if the flag is real: ~0.05-0.10 mag (TYC 1316-1554-1), ~0.08-0.18 mag
(TYC 3384-347-1); the K-dwarf companion is relatively brighter at 3.4 micron than in G.
n = faint binding exposures, k = faint binding exposures inside the window.
- CONFIRMED: binomial P(K >= k | n, w) < 1e-3 AND in-window faint exposures from >= 2 visits.
- FAIL: n >= 5 and k/n <= 2w, or n <= 4 while >= 2 visits each have >= 3 exposures inside the window
  (the window was covered and stayed bright).
- INCONCLUSIVE: anything else.
A CONFIRMED star becomes a new eclipsing-binary claim only after a fresh catalogue check (VizieR CfA ten-
catalogue cone, VSX, SIMBAD, web and arXiv, Eclipses by Appointment) on the day.

## Robustness (reported, not binding)
- Empirical in-window fraction of all good exposures in place of w.
- Median W1 in window minus out of window.
- Faint exposures within |d - conj1 offset| <= the same half-width (secondary eclipse; for TYC 1316-1554-1 this
  tests Gaia's e cos omega: secondary at 0.456 if e = 0.078 is real, 0.500 if the orbit is circular).
- TYC 3384-347-1 visits with |N| > 250: phases on the Gaia period and on a period fitted to the binding faint
  points (if any), as a hint only.

## Order of work
Graded by hand in run 20261129T032104Z (WebFetch of IRSA TAP; phases by hand, re-checked), then by code in a
compete job (neowise_grade.py with these targets), whose verdicts must agree with the hand grade; any
disagreement is reported and checked before anything is claimed.
