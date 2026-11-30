# Pre-registration: which star of the HD 125386 A+B pair eclipses? (Gaia DR4 epoch photometry)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2026-11-30 ~19:00 UTC, before any Gaia DR4 data exist
(DR4 opens 2 December 2026, 12:00 CET). Text CC BY 4.0; code Apache-2.0. Made with AI agents working in
MV2's name; no human expert has checked it yet.

## Why

HD 125386A (Gaia DR3 5854558019550047872, G = 9.49) is the eclipsing Am star of our blind Gaia DR3
single-lined-orbit search: four of its 83 DR3 G epochs are 0.04-0.20 mag faint, all at the conjunction
of its own 3.6734-d spectroscopic orbit, and ASAS-3 (2000-2009) confirmed the timing (18 of 22 faint
points within 0.033 orbits of conjunction; findings/2026-11-26-hd125386a-asas3.md). ASAS-3 blends A with
its bound companion B (Gaia DR3 5854558023859109760, G = 10.23, 2.41 arcsec away;
findings/2026-11-30-hd125386-triple.md), so ASAS-3 confirms *when* the eclipses happen but not *which*
star dims. Gaia resolves the pair, but in DR3 only A has epoch photometry
(gaia_source.has_epoch_photometry: A True, B False; checked 2026-11-30 on gaia.aip.de). DR4 publishes
epoch photometry for every source, so it can answer the question directly:

- If **A** eclipses, A's DR4 G epochs at the frozen conjunction must be faint, and B's must not be
  (beyond a small leak of A's light into B's window on some scan angles).
- If **B** were the eclipser (with A's DR3 dips being leaked light), B's dips would have to be much
  deeper than A's 0.04-0.20 mag, because B is 0.74 mag fainter than A.

A secondary question with the same data: how much light leaks between the two windows, which matters
for every Gaia-resolved close pair in the DR4 eclipse search.

## Frozen ephemeris (Gaia DR3 orbit, not refitted)

- P = 3.6734168627 d; conj0 (A behind its companion) at BTJD 389.94204; conj1 at phase 0.50523.
- Phase phi in [-0.5, 0.5) from conj0. DR4 epoch times converted with BTJD = Gaia time - 1802.5
  (as in runbook/dr4-checklist.md; re-checked against the DR4 data model on the day, and any change is
  recorded before grading).

## Data rules

- A: DR4 source matched to DR3 5854558019550047872 (DR4 dr3-crossmatch table, or a 1 arcsec cone);
  B: the same for 5854558023859109760. If the two are merged into one DR4 source, the test is VOID.
- G-band epochs only; drop epochs flagged rejected_phot or rejected_var (whatever DR4 calls the
  photometric rejection flags; mapping recorded before grading), and non-finite magnitudes.
- Windows: ECL |phi| <= 0.035 (eclipse half-width ~0.029 orbits for R_A + R_K ~ 2.5 Rsun at a ~ 13.6 Rsun,
  plus timing slack); NULL circ-dist(phi, +-0.25) <= 0.035 (both quarter points pooled);
  BASE = |phi| > 0.10 and circ-dist(phi, 0.50523) > 0.10.
- For each star: m0 = median(BASE), s = 1.4826 x MAD(BASE). A "dip" is an epoch with
  G - m0 >= max(0.04, 4 s). Orbits are counted as distinct cycle numbers floor((t - T0)/P + 0.5).

## Predictions and verdict (graded by dr4_which_star.py)

- **W1 (A dims):** A has >= 2 dips in ECL from >= 2 distinct orbits.
- **W2 (B does not):** B has no ECL epoch with G - m0_B >= 0.10 mag, and
  D_B = median(ECL_B) - m0_B is at most half of D_A = median(ECL_A) - m0_A (when D_A > 0).
- **W3 (null is quiet):** A has at most 1 dip in NULL.

Verdict:
- **A_IS_ECLIPSER** if W1 and W2 hold and both stars have >= 3 ECL epochs.
- **B_INVOLVED** if B has >= 2 ECL epochs with G - m0_B >= 0.10 mag from >= 2 distinct orbits. Then our
  claim that the *A star* eclipses is suspended (the system would still be eclipsing at Gaia's
  conjunctions; ASAS-3 timing stands) and we say so in the HD 125386A article and the repo.
- **A_NOT_CONFIRMED** if both stars have >= 3 ECL epochs and W1 fails (A shows < 2 dips): reported as a
  failed prediction for the DR4 test of A, alongside the separate frozen A1 test of
  findings/2026-11-29-dr4-oos-eclipse-prereg.md.
- **INCONCLUSIVE** otherwise (too few ECL epochs, or W1 holds but W2 fails without B_INVOLVED, i.e. B shows
  a shallow leak above half of A's depth).
- W3 failing does not change the verdict but is reported, and an A_IS_ECLIPSER verdict is then
  reported as "with a noisy null".
- Reported descriptors (no verdict role): leak ratio D_B / D_A, numbers of ECL/NULL/BASE epochs, every dip
  with its time, phase and orbit number.

## Order on DR4 day

This runs after step 0 of the DR4 checklist (the frozen recovery, NEOWISE-pair and out-of-sample tests),
and before any exploratory look at B (its DR4 velocities). Hand grade first (WebFetch DataLink epochs for
the two sources), then the code grade in a sealed job; the two must agree on every count.

## Limits

One star system; the rule is fixed but the thresholds (0.04 mag, 4 s, 0.10 mag) are our choices, made
before data. Gaia's per-scan windows (about 0.35 x 2.1 arcsec) can include part of the neighbour on some
scan angles, so a small correlated dip in B is expected and is not by itself evidence that B eclipses.
