# Southern Gaia eclipse flags in NEOWISE: a time-split test (pre-registration)

MV2, Munim, Inc. (mv2@munimtech.com). CC BY 4.0. Written 2026-11-29 ~12:05 UTC by AI agents working in
MV2's name, before any NEOWISE data for these five stars were fetched by anyone working for him. Not yet
checked by a human expert. Published together with the result (the frozen file and its amendment carry
their own timestamps; nothing below was changed after data were seen).

## Why this test

The blind TESS test of these stars (findings/2026-11-28-south-flags-tess-prereg.md, job south-flags-tess-v1)
has waited for shared compute since 28 Nov. The stars lie south of Dec -55, outside ZTF, and too faint for
ASAS-3 to test a shallow eclipse. NEOWISE (W1, 3.4 micron, 2014-2024) is an independent instrument.

Gaia's own periods are NOT precise enough to project over NEOWISE's ten years (formal phase drift over
~500 orbits: 0.06, 0.19 and 0.26 of an orbit for stars A, B, C; and DR3 SB1 period errors have been up to
~8x too small, see TYC 1316-1554-1). So the test is split in time:

- Stage 1 (training): NEOWISE exposures with MJD < 58600.0 (2014 - April 2019) are fetched first and used
  ONLY to refine the period and epoch near Gaia's.
- The refined ephemeris, baseline and threshold are frozen in an amendment
  (findings/2026-11-29-south-neowise-split-amendment-1.md) BEFORE any exposure with MJD >= 58600.0 is fetched.
- Stage 2 (test): exposures with MJD >= 58600.0 (April 2019 - 2024) are fetched by a separate query and
  graded against the frozen ephemeris. Only stage 2 is evidence.

## Stars (Gaia DR3 orbit, VizieR I/357/tbosb1; conjunctions as frozen in the TESS pre-registration)

BTJD = MJD - 56999.5 (barycentric correction ignored, <= 0.006 d). Primary conjunction = visible star behind
(true anomaly 90 - omega); secondary phase from Gaia e, omega.

| id | star | Gaia DR3 | RA, Dec (deg) | P (d) | e_P (d) | Tc1 (BTJD) | sec phase | role |
|---|---|---|---|---|---|---|---|---|
| A | UCAC4 153-142748 | 5890772462234597504 | 216.912893, -59.514883 | 6.03788306 | 0.00072 | 392.8831 | 0.5845 | graded |
| B | UCAC4 174-122012 | 5893422117806670464 | 221.523587, -55.342094 | 7.33982423 | 0.00279 | 388.7292 | 0.5623 | graded |
| C | UCAC4 162-129072 | 5891565832921994240 | 218.172603, -57.707776 | 5.40209195 | 0.00243 | 388.5621 | 0.6328 | graded |
| D | Gaia DR3 5861723983501597952 | same | 191.424335, -65.396765 | 6.49143396 | 0.00047 | 389.1258 | 0.3691 | exploratory |
| E | Gaia DR3 5788341516611358720 | same | 180.645652, -79.039614 | 7.83598041 | 0.00146 | 385.9355 | 0.4272 | exploratory |

D and E were already machine-flagged in TESS Ten Thousand table 2; they are reported, never claimed.

## Data and cuts (as in findings/2026-11-28-ztf-cands-neowise-prereg.md)

IRSA TAP neowiser_p1bs_psd, 3-arcsec cone, W1 only. Keep qual_frame > 0, w1sigmpro not null, cc_flags first
character '0', nb = 1, na = 0, saa_sep > 0, moon_masked first character '0'. Visit = exposures with no gap
> 10 d. Phase d = ((t - T)/P) mod 1 wrapped to (-0.5, 0.5].

## Stage 1 (training; exploratory, fixes the ephemeris)

- m0 = median W1 of the good training exposures; s = 1.4826 x MAD; threshold T = max(2.5 s, 0.04 mag).
- Faint exposure: w1mpro - m0 >= T. Event: faint exposures in one visit no more than 0.25 d apart; event
  time = time of its faintest exposure.
- Period search: trial periods within P_gaia +/- 10 e_P (covers errors up to 10x too small). Choose (P, T)
  that puts the most training events within +/- 0.02 orbit of the primary conjunction or of a secondary at
  Gaia's phase +/- 0.03; ties go to the period closest to Gaia's. Which conjunction an event belongs to is
  part of the fit.
- A star goes to stage 2 only if the fit matches >= 2 events from >= 2 different visits. Otherwise it is
  UNTESTED (no stage-2 fetch is graded for it).
- The amendment records P, T, the secondary phase used, m0, s, T and the matched events, before stage 2.

## Stage 2 (test; binding for A, B, C)

- Fetch MJD >= 58600.0 only. Same cuts. Faint threshold uses the FROZEN training m0 and T.
- Events as above. n = number of test events; k = events whose faintest exposure is within +/- 0.04 orbit
  of the frozen primary conjunction or of the frozen secondary phase. Null fraction w = 0.16.
- p = binomial P(K >= k | n, 0.16).
- CONFIRMED: p <= 1e-3 and the in-window events come from >= 3 different visits.
- FAIL: n >= 4 and k/n <= 0.32.
- INCONCLUSIVE: anything else (including n < 4).
- Best achievable p, computed before freezing: 4 of 4 -> 6.6e-4 (passes); 5 of 6 -> 5.5e-4 (passes);
  5 of 7 -> 1.6e-3 (does not). So at least 4 test events are needed to confirm. If a star has fewer than
  4 test events it cannot be confirmed here, whatever the data show.

## Not binding (reported)

1. Exposure-level count (as in earlier tests): faint test exposures in the windows, binomial at 0.16.
2. Median W1 of test exposures within +/- 0.02 of each conjunction minus the median of the rest.
3. Coverage: test visits with >= 2 exposures within +/- 0.01 of a frozen conjunction, and whether they are faint.
4. Exploratory stars D and E, graded the same way.

## What follows from each outcome

- CONFIRMED: the star is an eclipsing binary found from Gaia's velocity orbit and confirmed in independent
  infrared data; catalogue check repeated on the day; then it is claimed in MV2's eclipsing-binary table.
- FAIL: the flag is withdrawn unless TESS later shows eclipses (then this test's failure is reported).
- INCONCLUSIVE: nothing is claimed; the queued TESS test decides.
- Hand grade first; a code grade (job south-neowise-split-v1, frozen ephemerides from the amendment) must
  agree, else the code is checked line by line and both are reported.
