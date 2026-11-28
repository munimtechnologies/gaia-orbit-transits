# Pre-registration: NEOWISE infrared test of three ZTF eclipse candidates (2026-11-28)

MV2, Munim, Inc. Written 2026-11-28 ~22:50 UTC, before any NEOWISE data for these stars were fetched or looked at.
Made with AI agents working in MV2's name; not yet checked by a human expert. Licence: CC BY 4.0.

## Why
Three Gaia DR3 single-lined binaries are "strong candidates" for eclipses after a post hoc ZTF analysis
(findings/2026-11-28-ztf-shallow-flags-graded.md). None passed the frozen ZTF rule, and their TESS tests
(ztf-cands-tess-v1) are still waiting for compute. NEOWISE-R (WISE W1, 3.4 um, Dec 2013 - Aug 2024) is a
different instrument, wavelength and survey cadence, never used to fit these ephemerides. If the ZTF ephemerides
are real eclipses, NEOWISE exposures taken at the predicted times must be faint; if the ZTF signal is noise or a
blend artefact, NEOWISE faint points will be spread over the orbit.

## Targets and frozen ephemerides (from findings/2026-11-28-ztf-shallow-flags-graded.md; BTJD = BJD - 2457000)
| star | Gaia DR3 | RA, Dec (deg, ICRS) | T0 (BTJD) | P (d) | windows (offset in orbits) |
|---|---|---|---|---|---|
| TYC 2091-796-1 (TIC 135364450) | 4576721896566803072 | 271.201770, +22.549160 | 395.4568 | 12.421463 | primary \|d\| <= 0.02; secondary \|d - 0.3936\| <= 0.02 |
| UCAC4 677-002225 (TIC 440168538) | 391817260687992960 | 5.902765, +45.249657 | 395.2982 | 11.363060 | primary \|d\| <= 0.02 |
| UCAC4 583-070217 (TIC 358858602) | 4535010166315168640 | 283.910211, +26.408067 | 2929.0475 | 3.100431 | primary \|d\| <= 0.02 |

d = ((t - T0)/P) mod 1, wrapped to (-0.5, 0.5]. Time t = MJD - 56999.5 (BTJD); the missing barycentric
correction is at most 0.006 d, i.e. at most 0.002 of an orbit, and is ignored.

## Data (frozen)
IRSA TAP table neowiser_p1bs_psd, cone 3 arcsec around the position above. Keep rows with qual_frame > 0,
w1sigmpro not null, first character of cc_flags = '0', nb = 1, na = 0, saa_sep > 0, moon_masked first char '0'
(where a column is unavailable the cut is dropped and that is reported). Band W1 (w1mpro) only. A "visit" is a
group of exposures with no gap longer than 10 days.

## Statistic and verdict (frozen)
Per star: m0 = median W1 of the good exposures; s = 1.4826 x MAD. An exposure is FAINT if w1mpro - m0 >= T,
with T = max(3 s, 0.05 mag) for TYC 2091-796-1 (ZTF depths 0.07-0.13 primary, 0.06-0.09 secondary) and
T = max(2.5 s, 0.04 mag) for the two shallower stars (ZTF depths 0.04-0.07).
Let w = window fraction of the orbit (0.08 for TYC 2091-796-1, 0.04 for the others), n = number of faint
exposures, k = faint exposures inside the windows.
- CONFIRMED: binomial P(K >= k | n, w) < 1e-3 AND the in-window faint exposures come from >= 2 different visits.
- FAIL: n >= 5 and k / n <= 2 w (faint exposures are not concentrated at the predicted eclipse times), or a
  visit that densely covers a window centre (exposures within +-0.005 of the centre) shows no faint exposure
  there for TYC 2091-796-1's primary (depth 0.07-0.13 should be >= 2 s at W1 ~ 10.9).
- INCONCLUSIVE: anything else (e.g. n < 3 or all in-window faint exposures in one visit).
Robustness (reported, not binding): the same count with the empirical in-window fraction of ALL good
exposures in place of w; the median W1 of in-window minus out-of-window exposures.

## Order of work
TYC 2091-796-1 is graded first by hand in run 20261128T223010Z (faint rows fetched with a magnitude filter,
phases computed by hand and re-checked). All three are also graded by code in compete job
ztf-cands-neowise-v1 (runbook/ztf-cands-neowise-v1/), whose verdicts must agree with any hand grade; a
disagreement is reported and the code verdict is checked line by line before anything is claimed.
Nothing about these stars is claimed as a new eclipsing binary unless CONFIRMED here or in the TESS test.
