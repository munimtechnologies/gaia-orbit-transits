# Amendment (transport only): toi-blind-rvfit v2 replaces the run of v1 that fetched no data

Dated 2026-12-11 (about 14:30 UTC). Licence CC BY 4.0. Written by AI agents working in MV2's name; no human expert has
checked it.

## What happened to v1

The blind search pre-registered on 10 December (`findings/2026-12-10-toi-blind-rvfit-prereg.md`, code
`runbook/toi-blind-rvfit-v1/`, VERSION 0.1.0) was started on MV2's Dell on 10 December. Its unit tests passed (step A
exit 0). In step B every Gaia cone query failed, because the query asked `gaiadr4.gaia_source` for the column
`teff_gspphot`, which that table does not have. The run was stopped by hand; it wrote **0 cone files and 0 epoch-velocity
files**, and `toi_blind_rvfit.json` was never written. No Gaia velocity, no Gaia source and no fit of any TOI in the
sample was seen by anyone. The offline tests could not catch this, because none of them sends a live query.

## What changes in v2 (VERSION 0.1.1, `runbook/toi-blind-rvfit-v2/`)

1. `teff_gspphot` is removed from the cone query and from the per-star record. It was stored for reference only; no
   selection step, fit, rule or prediction used it.
2. The exact new column list was run once against the ESA Gaia TAP service on 11 December at the position of KELT-1
   (Gaia DR4 2881784280929695360, 57 RVS transits), a system already period-matched to a DR4 orbit and therefore
   excluded from the sample. No position in the sample was queried.
3. A transport guard: if the first 20 cone queries all fail, the run stops with exit code 3 and prints the last log
   lines, instead of running for hours on nothing. A cone failure log line now keeps 300 characters of the server's
   answer.
4. Progress is printed every 25 TOIs instead of every 50, with the count of successful cone queries.
5. New offline tests (`TestTransport`): the query no longer names the column, every frozen constant still has its
   pre-registered value, and the abort guard fires after exactly 20 failed cones.

Unchanged: the sample query, the exclusion list, the Gaia match rule, `rv_nb_transits >= 8`, the ephemeris-error cut,
`toi_bd_rvfit.assess()` 0.1.0, the wrong-period factors, `grade()` and all five predictions (C1, C2, N1, D1, D2) with
their bars. They are copied from v1 line for line.

## Since the pre-registration

Searched on 11 December before any sample data was fetched: the Gaia DR4 Exoplanet Candidate Catalogue (Gaia
Collaboration, Sozzetti et al. 2026, arXiv:2612.15775, submitted 9 December) lists about 40 new short-period
spectroscopic candidates below 30 Jupiter masses. After grading, every D1 candidate will also be checked against the
`gaiadr4.gaia_exoplanet_candidates` table by source_id before anything is called new (this is part of the vetting,
not a change to any test).
