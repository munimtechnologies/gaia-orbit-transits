# Amendment 1 to the TYC 3384-347-1 SuperWASP pre-registration (coverage, artefact guard, holdout ingress test)

MV2, Munim, Inc. Written 2026-11-29 ~22:40 UTC, AFTER the hand look described in
findings/2026-11-29-tyc3384-superwasp-hand-explore.md and BEFORE any code grade. Made with AI agents working
in MV2's name; not checked by a human expert. CC BY 4.0.

## What was seen before this amendment
The 45 faintest rows; nightly summaries for nights 2454405-2454432; the list of all 34 nights with the time of
their last row; per-camera medians of early (HJD fraction .60-.70) and late (> .74) rows on nights 2454405,
2454406, 2454407, 2454410, 2454420, 2454427, 2454436 and 2454437; per-camera ranges on night 2454418.

## Facts this changes nothing about
S1, P2 and the claim rule stand exactly as frozen. Two additions below can only make a pass harder (A1) or are
new tests on data not yet looked at (S2 holdout, S3).

## Coverage (hand computation, for interpretation)
Almost all good data are from one season, 2007-10-09 to 2008-04-14 (nights 2454387-2454571). The latest row
of any night is at HJD fraction .790. With P within 0.02% of 4 days, every predicted E_N conjunction in that
season falls at HJD fraction .85-.87, after the end of the night: the closest approach is 0.073 d (0.018 of an
orbit) before the predicted primary centre (nights 2454420, 2454436). SuperWASP DR1 therefore samples at most
the start of the ingress, never mid-eclipse. S1 (faint points >= 0.04 mag) may well be INCONCLUSIVE or even
FAIL for this reason alone; an S1 FAIL here would mean "no dimming of >= 0.04 mag in the outer half of the
windows", not "no eclipses".

## A1. Artefact guard (stricter only)
On night 2454418 the three cameras disagree by up to 0.25 mag (camera 144 near 11.50, 143 near 11.65, 145
near 11.74): a camera-night zero-point artefact. Added to S1 CONFIRMED: no single night may supply more than
half of the k in-window faint points, and the in-window faint points must include at least two cameras.

## S2. Holdout ingress test (binding, code)
Units are (night, camera) pairs, rows with error < 0.05 only. early = rows with HJD fraction in [.60, .70],
late = rows with fraction > .74; a unit needs >= 5 early and >= 3 late rows. D = median(late) - median(early).
- Approach unit: some E_N conjunction centre t_c (primary or secondary) has 0 < t_c - t_last <= 0.15 d,
  where t_last is the night's last row (all cameras).
- Control unit: every row of the night is more than 0.5 d from every E_N conjunction centre.
- HOLDOUT: nights 2454405, 2454406, 2454407, 2454410, 2454418, 2454420, 2454427, 2454436 and 2454437 (looked
  at by hand) are excluded.
- Statistic: mean D(approach) - mean D(control). p = one-sided permutation p (labels shuffled among the
  holdout units, 20,000 shuffles, seed 20261129).
- PASS: p < 0.01 and mean D(approach) > 0.005 mag and >= 3 approach units. FAIL: mean D(approach) <= mean
  D(control). Otherwise INCONCLUSIVE. Reported also over all nights (descriptive, not binding).

## S3. Gaia DR3 ephemeris in 2007-08 (binding, code)
Under E_G (P = 4.00116087, T0 = 389.4465 BTJD, second conjunction at 0.4797) the conjunctions fall at HJD
fraction ~.50-.62, inside the observed nights. Gaia's own epochs (0.22 mag) and NEOWISE (0.23 mag) show deep
eclipses. Kept rows (after C1-C3) within 0.01 of an orbit (0.04 d) of an E_G conjunction: if n >= 20 and
their median dm < 0.05 mag, the Gaia DR3 ephemeris is EXCLUDED for 2007-08; if the median is >= 0.10 it is
SUPPORTED; otherwise UNDECIDED. The same numbers are reported for E_N (expected n = 0: never covered).

## Meaning
S2 PASS + S3 EXCLUDED = SuperWASP, 800-900 orbits before NEOWISE, supports the NEOWISE period and its eclipse
times and rules out the DR3 period. Under the claim rule this is still NOT a claim of a new eclipsing binary
(that needs S1 CONFIRMED or TESS CONFIRMED); it would be reported as independent supporting evidence.
