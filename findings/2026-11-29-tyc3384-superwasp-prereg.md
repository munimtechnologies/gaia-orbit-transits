# Pre-registration: TYC 3384-347-1 eclipses in SuperWASP DR1 (2006-2008) on the frozen NEOWISE ephemeris

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2026-11-29 ~21:55 UTC, before any SuperWASP magnitude of this
star was seen. Made with AI agents working in MV2's name; not checked by a human expert. CC BY 4.0.

## Why
TYC 3384-347-1 (TIC 470962307, Gaia DR3 968093290740779008, G = 11.47, RA 96.983223, Dec +49.958691) is a
Gaia DR3 single-lined binary (P = 4.00116087 d) that MV2's blind Gaia-epoch search flagged. NEOWISE W1
(2014-2024) shows two ~0.23 mag dips per orbit; the ephemeris below was fitted by hand to NEOWISE alone and
frozen in findings/2026-11-29-neowise-pair-prereg.md. The pre-registered NEOWISE test was inconclusive
(p = 0.024) and the WISE 2010 test inconclusive (4 of 4 faint exposures in window, p = 0.008, bar 1e-3).
TESS and ASAS-SN tests are queued but have not run. ZTF is void (star too bright). The star is in no catalogue
or project we checked (VSX, ten VizieR variable/EB catalogues, SIMBAD type SB* only, Eclipses by Appointment
accepted-systems.csv at commit 8ba6067 re-read 29 Nov).

SuperWASP DR1 (Butters et al. 2010; archive wasp.cerit-sc.cz) has an independent light curve:
object 1SWASP J062755.98+495731.2, 0.07" from the Gaia position, catalogue mag 11.66, 2,517 rows,
2006-04-07 to 2008-04-14, i.e. about 800-900 orbits before the NEOWISE data the ephemeris came from. The
nearest other SuperWASP source is 72" away (mag 12.9). What was seen before freezing: the search result
table (name, number of points, mean magnitude, dates) and the CSV header line
`HJD,camera,magnitude,"magnitude error"`. No magnitude, error or time values were read.

(TYC 1316-1554-1, the other open candidate, has no SuperWASP DR1 source within 1': not testable here.)

## Data and cleaning (frozen)
- File: https://wasp.cerit-sc.cz/csv?object=1SWASP%20J062755.98%2B495731.2
- Time: HJD as given (if values are < 100000 they are read as HJD - 2450000). BTJD = HJD - 2457000.
  HJD vs BJD (< 0.001 d) is ignored.
- C1: drop rows with a non-numeric value, and rows with error > 3 x median(error of all rows).
- C2: drop cameras with fewer than 50 rows after C1. For each camera, dm = mag - median(camera mag).
- C3: drop rows with |dm| > 0.60 mag (gross outliers; the expected depth is ~0.2 mag).
- s = 1.4826 x MAD(dm) over all kept rows; T = max(3 s, 0.04 mag).
- Faint point: dm >= T and dm >= 2.5 x error.
- Night = floor(HJD). Season A: HJD < 2454300; season B: HJD >= 2454300.

## Ephemerides
- E_N (frozen from NEOWISE, binding): P = 4.000757 d, T0 = 389.4197 BTJD, second conjunction at phase 0.5007.
  Phase f = ((BTJD - T0)/P) mod 1. Windows: circular distance <= 0.06 from phase 0 or from 0.5007.
- E_G (Gaia DR3, comparison only): P = 4.00116087 d, T0 = 389.4465 BTJD, second conjunction at 0.4797,
  same +/-0.06 windows. Hand computation: in mid-2007 the E_N conjunctions sit near E_G phases +0.07 and
  +0.57, so the two ephemerides make different predictions in 2006-2008.

## The coverage problem (why the null is empirical)
P is within 0.02% of 4 days, so a ground survey that observes at the same hours each night samples only a
few narrow phase bands per season. The nominal window fraction (0.24) is therefore NOT the chance rate.
The binding null rate is w_eff = fraction of ALL kept rows that lie inside the E_N windows. If w_eff = 0
the test is VOID.

## Binding test S1 (graded by code: tyc3384_wasp_grade.py; this text binds over the code)
n = number of faint points; k = faint points inside E_N windows; k0, k1 = inside the phase-0 / phase-0.5007
window; p = P(K >= k | n, w_eff), binomial.
- CONFIRMED: p < 1e-3 AND k >= 5 AND the k points come from >= 3 nights AND k0 >= 1 AND k1 >= 1 AND every
  season with n_s >= 5 has k_s / n_s > 2 w_eff.
- FAIL: (n >= 5 and k / n <= 2 w_eff) OR (at least 10 kept rows within 0.015 of phase 0 whose median dm is
  < 0.02 mag).
- A star meeting both CONFIRMED and FAIL is SPLIT (not confirmed). Otherwise INCONCLUSIVE.

## Prediction P2 (period; binding as a prediction, reported whatever happens)
- P2a: the median signed offset of faint points within 0.10 of either E_N conjunction (offset measured from
  the nearer conjunction) has |offset| <= 0.02.
- P2b: fewer faint points fall in the E_G windows than in the E_N windows (k_G < k), i.e. SuperWASP agrees
  with the NEOWISE period, not Gaia DR3's.

## Controls (descriptive)
- N1: the same count with both windows moved by +0.25 phase (k_null against its own w_eff_null).
- H: a hand preview before the code runs (the faintest rows, raw magnitudes, phases computed by hand). It is
  descriptive and is superseded by the code grade.

## What a result means (claim rule, set now, before any TESS or SuperWASP magnitudes are seen)
Amendment 1 of the pair pre-registration required TESS CONFIRMED for a new-eclipsing-binary claim. We add one
route: S1 CONFIRMED in SuperWASP (an independent instrument, 2006-2008, on an ephemeris fitted only to
NEOWISE 2014-2024) plus no failing TESS or ASAS-SN verdict plus a fresh prior-listing check (VSX, SIMBAD,
Eclipses by Appointment by TIC and Gaia id, arXiv) lets MV2 call TYC 3384-347-1 an eclipsing binary. If TESS
later FAILS, the claim is withdrawn publicly. S1 FAIL or SPLIT: the star is not claimed and the failure is
reported. INCONCLUSIVE: it stays a candidate.

Data credit: "This paper makes use of data from the DR1 of the WASP data (Butters et al. 2010) as provided by
the WASP consortium, and the computing and storage facilities at the CERIT Scientific Cloud, reg. no.
CZ.1.05/3.2.00/08.0144 which is operated by Masaryk University, Czech Republic" (e-INFRA CZ, LM2018140).
