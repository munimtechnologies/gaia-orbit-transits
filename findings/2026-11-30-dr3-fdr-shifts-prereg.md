# Pre-registration: the full six-shift false-discovery table for the Gaia-orbit eclipse rule, measured on Gaia DR3

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-30 ~03:40 UTC, before job `dr3-fdr-shifts-v1`
has run and before any per-threshold or six-shift number has been computed. Gaia DR4 opens on
Wednesday 2 December 2026. Text CC BY 4.0; code (`dr4_fdr_shifts.py`, `fetch_fdr_inputs.py`)
Apache-2.0. Made with AI agents working in MV2's name; no human expert has checked it yet.

## Why

`findings/2026-11-30-dr4-discovery-bar-prereg.md` (frozen yesterday) fixes when a Gaia DR4 flag
of our conjunction-window eclipse rule may be called a *candidate*: only at a score threshold t
(t = number of distinct orbits with a faint Gaia epoch inside a conjunction window) where a
six-shift null puts the false-discovery rate at 10% or less. Its only DR3 anchor was one number,
36 quarter-shift null flags against 111 real flags (about 0.32). Two things were missing:

1. **The anchor compared unlike things.** Re-reading `g8_dr3_blind.grade` (the code that produced
   the DR3 numbers) shows that the 111 counts stars labelled `ECL_GAIA` only, while the 36 counts
   null labels `ECL_GAIA` **or** `ECL_GAIA_SHALLOW`. So 36/111 is not a like-for-like
   false-discovery estimate. The k-based B4 table does not have this problem (the same k on
   both sides), but the DR3 value it was compared against does. Here the like-for-like versions
   are reported, and the quarter-orbit number stays as the comparison point for DR4's Q4.
2. **Nobody has measured the B4 table itself.** It was frozen for DR4 with no DR3 version, so we do
   not know whether *any* threshold reaches FDR <= 0.10 with ~34 months of DR3 epochs, or what
   share of Gaia's own eclipsing binaries survive that threshold. If DR3 cannot reach 0.10, then
   on release day the most likely honest output is a ranked list with an FDR column, not
   candidates. Knowing this now shapes what we promise and what we write on 2 December.

We searched for prior work on 30 Nov 2026 (web search for Gaia DR4 eclipsing-binary
false-discovery rates and conjunction-window searches; arXiv): we found no published
false-discovery calibration of eclipse detection at Gaia spectroscopic conjunctions. Closest:
Eclipses by Appointment's 24 Nov 2026 Gaia epoch review (no catalogue-wide null table),
Mowlavi et al. 2023 (Gaia DR3 eclipsing-binary catalogue, period search, not orbit-timed), and
arXiv:2611.06915 (simulated DR4 epoch astrometry with thresholds set on a companion-free control
at 1% false-positive rate, which is the same idea in a different channel).

## Data and code (all public)

- Sample: the 7,978 Gaia DR3 SB1/SB1C orbits with 0.4 <= P <= 15 d and epoch photometry, with
  Gaia's own G epochs, exactly as fetched by job g8-dr3-sb1-v1 on 25-26 Nov 2026
  (`data/g8-dr3-sb1-v1/g8_dr3_sb1_stars.csv.gz`, `g8_dr3_sb1_epochs.csv.gz`, published with
  this file). The stars file keeps P and Tp to 8 significant digits.
- Rule: `sb2_ecl_dr4.classify` 0.1.0, unchanged (window half-width 0.035 in phase).
- `dr4_fdr_shifts.py` 0.1.0: for every classified star, runs the rule at shift 0 and at each
  shift s in {0.125, 0.25, 0.375, 0.625, 0.75, 0.875} that is valid under B2, computes
  k (B3: distinct orbits with an in-window faint epoch, orbit index round((t - Tp)/P - conjunction
  phase)), and builds B4 with the same code as `dr4_discovery_bar.py`. The quarter shift is always
  computed and reported on its own. The same script runs on DR4 with `--tp-ref 2739.375`.

## Sets (B1, DR3 version)

- **search**: classified (>= 20 usable epochs), not in Gaia's eclipsing-binary table, no
  EclipsingSpectro solution, best class not ECL, and best class not a B1 pulsator class
  (DR3 names split on "|": RR, CEP, DSCT, GDOR, SXPHE, LPV, SOLAR_LIKE and their sub-types).
  ACV/CP and BCEP/SPB are kept, as frozen in B1.
- **pulsator**: as search but with a pulsator class (reported in an all-unknown table).
- **known**: Gaia-known eclipsers (2,156 classified in DR3): used only for recall.

## R0, a reproduction gate (a code check, not a prediction)

Re-running the rule from the published files must reproduce the DR3 counts among the 5,818
classified Gaia-unknown stars: 111 `ECL_GAIA` at shift 0 and 36 `ECL_GAIA`/`ECL_GAIA_SHALLOW` at
the quarter shift, within +/- 2 each because P and Tp are rounded to 8 digits. If R0 fails, the
tables below are not graded and the job is fixed first.

## Frozen predictions (graded from `fdr_bar.json` of job dr3-fdr-shifts-v1)

- **C1.** Search set, six-shift null: FDR(2) is between 0.15 and 0.60.
- **C2.** FDR(t) does not increase from t = 2 to t = 5.
- **C3.** FDR(t) <= 0.10 at t = 3, 4 or 5 in DR3 already.
- **C4.** At the smallest threshold t* with FDR <= 0.10, at least 20% of Gaia-known eclipsers
  have k >= t*. (C4 fails automatically if C3 fails.)
- **C5.** Quarter-shift-only FDR(2) on the search set is also between 0.15 and 0.60.

## What each outcome means for DR4 day (decided now)

- These DR3 numbers **do not change** any DR4 rule. B5 uses DR4's own table only.
- If C3 holds: the DR4 release-day write-up may say that DR3 already reaches the bar at t*, and
  DR3 stars at k >= t* with no prior listing are a list for follow-up. We do not call them
  candidates until they pass the B5 prior-listing check (they are DR3 stars, so EbA and the
  catalogues have had longer to list them).
- If C3 fails: we say before DR4 that the DR3 rule cannot separate real eclipses from chance at
  10% FDR, and that DR4's 66 months of data are what Q3 tests.
- Whatever happens, the like-for-like label numbers replace the "about a third" wording in our
  pages, with a note that the old figure mixed two label sets.

## Run

`runbook/dr3-fdr-shifts-v1/job.json`: unit tests, `fetch_fdr_inputs.py` (records the sha256 of the
rule and both data files), then
`dr4_fdr_shifts.py --stars g8_dr3_sb1_stars.csv.gz --epochs g8_dr3_sb1_epochs.csv.gz --tp-ref 2191.5`.
CPU only, 1 GB.
