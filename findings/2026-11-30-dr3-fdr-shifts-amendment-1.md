# Amendment 1 to the DR3 six-shift false-discovery pre-registration (data path only)

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-30 ~06:10 UTC, before any job of this study
has run (`dr3-fdr-shifts-v1` was still queued and never started). Amends
`findings/2026-11-30-dr3-fdr-shifts-prereg.md`. Text CC BY 4.0. Made with AI agents working in
MV2's name; no human expert has checked it yet.

## What changed and why

The pre-registration said the job would read the Gaia DR3 search sample (stars and epochs) from
`data/g8-dr3-sb1-v1/` in this repository. That commit was refused by our publishing lane because
the epoch file (`g8_dr3_sb1_epochs.csv.gz`) is over its 2 MB limit, so neither data file is in the
repository and job v1 would have stopped at its download step.

Job **`dr3-fdr-shifts-v2`** (`runbook/dr3-fdr-shifts-v2/job.json`) replaces it. It rebuilds the
same inputs from the Gaia archive (AIP mirror) with the **unchanged** sample script that produced
them on 25-26 Nov, then runs the unchanged post-processor:

1. pinned downloads: `sb2_ecl_dr4.py` at af65d7b (the frozen rule 0.1.0), `g8_dr3_blind.py` at
   f0e1fb6, `g8_dr3_sb1.py` at 2ee6748 (the script of job g8-dr3-sb1-v1), and
   `dr4_fdr_shifts.py` + its tests at 46bb581 (release v0.107.0);
2. unit tests of both scripts;
3. `g8_dr3_sb1.py --out-dir /out/g8` (same query, same 7,978-orbit count check, same per-star
   retries; it stops with exit 2 if the archive no longer returns 7,978 orbits);
4. `dr4_fdr_shifts.py --stars /out/g8/g8_dr3_sb1_stars.csv.gz --epochs
   /out/g8/g8_dr3_sb1_epochs.csv.gz --tp-ref 2191.5 --out-dir /out`.

## What did not change

The sets, R0 gate (111 / 36 within +/- 2), predictions C1-C5, their thresholds and what each
outcome means for DR4 day are unchanged. R0 now also checks that the Gaia archive still serves the
same DR3 sample and epochs. Step 3 additionally prints the original g8 label counts (ECL_GAIA 967,
ECL_GAIA_SHALLOW 73 at shift 0; 33 and 15 at the quarter shift, from job g8-dr3-sb1-v1); a
mismatch there is reported with the grade and, like an R0 failure, stops the grading.
