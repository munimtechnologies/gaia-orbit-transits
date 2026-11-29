# Southern NEOWISE time-split test - Amendment 1 (quality cuts)

Written 2026-11-29 ~12:25 UTC, after fetching ONLY the stage-1 (training, MJD < 58600) NEOWISE rows of star A
(UCAC4 153-142748), and before fetching any row of stars B-E and any stage-2 (MJD >= 58600) row of any star.
MV2, Munim, Inc.; AI agents working in his name; CC BY 4.0.

## What happened

The pre-registered cuts (copied from the northern tests) keep only cc_flags starting with '0' and nb = 1.
For star A, 88 training exposures exist; 87 have cc_flags 'hh00' or 'dh00' (W1 inside the scattered-light
halo of a brighter neighbour; the field is near the Galactic plane, b ~ 0), and 82 are two-component fits
(nb = 2). The few nb = 1 rows are 0.17-0.35 mag BRIGHTER than the rest (10.17-10.34 against a median of about
10.51): the fit has merged the target with its neighbour. So the frozen cuts keep 0 rows and would leave every
southern star UNTESTED, and the rows they keep would be the wrong ones.

Under the pre-registered cuts star A is UNTESTED. That stays on record.

## Amended cuts (all five stars, stages 1 and 2)

- qual_frame > 0; w1sigmpro not null; na = 0; saa_sep > 0; moon_masked first character '0' (unchanged).
- cc_flags first character '0' or 'h' (halo allowed; 'd' diffraction spike, 'p' persistence, 'o' ghost
  still rejected).
- nb = the star's most common nb value among its stage-1 rows that pass the other cuts (one value per star,
  recorded in Amendment 2), instead of nb = 1. Rows fitted with a different number of components are dropped.
- Twin frames: if two kept exposures are within 0.001 d of each other, both are dropped (twins have
  disagreed by 0.05-0.1 mag before; neither can be trusted alone).

Everything else in the pre-registration (training/test split at MJD 58600.0, period search, event
definition, windows +/- 0.04, null 0.16, verdict thresholds) is unchanged. The ephemeris amendment named
"amendment-1" in the pre-registration is now Amendment 2
(findings/2026-11-29-south-neowise-split-amendment-2.md), still frozen before any stage-2 fetch.

Why this is allowed: stage 1 exists to calibrate; it is not evidence. No stage-2 row has been seen. The
change is the same for every star and was made before stars B-E were fetched at all.
