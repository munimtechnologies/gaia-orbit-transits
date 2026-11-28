# DR4 day: Gaia archive DataLink names changed on 14 Oct 2026 (amendment to the DR4 checklist)

Written 2026-11-28 ~21:00 UTC, before any Gaia DR4 data exist (the ESA archive has been down since
25 Nov 12:00 CET and reopens with DR4 on Wed 2 Dec 2026 12:00 CET). Made with AI agents working in
the name of MV2 of Munim, Inc.; Apache-2.0.

## What changed
- ESA Gaia news, archive release of 14 Oct 2026 (https://www.cosmos.esa.int/web/gaia/news), lists two
  breaking changes. The DataLink data structures "formerly known as RAW and INDIVIDUAL" are now
  **DATAMODEL_GAIA** and **DATAMODEL_STANDARD**. Also: at most 5 jobs running per user, a 50-job queue,
  and new quotas on query time-outs, rows per query and sources per DataLink call.
- ESA programmatic-access page (https://www.cosmos.esa.int/web/gaia-users/archive/programmatic-access)
  allows `DATA_STRUCTURE = DATAMODEL_STANDARD | DATAMODEL_GAIA` (default DATAMODEL_STANDARD, one
  source per file) and `FORMAT = VOTABLE | VOTABLE_PLAIN | FITS | CSV | ECSV`. `BAND` is deprecated
  since GACS 3.6. The DataLink products page caps each call at 5,000 sources.
- The Gaia DR4 data model (pre-release draft, section 11.1 epoch_photometry, our local copy from job
  gaia-dr4dm-v2) says the DATAMODEL_GAIA file has **one row per field-of-view transit**: `g_obs_time`
  (BJD TCB - 2455197.5, the same origin as DR3's `g_transit_time`), `g_flux`, `g_flux_error`, `g_mag`,
  `g_n_obs`, BP/RP columns and processing flags. It has **no** `g_transit_time` array and **no**
  `variability_flag_g_reject` column. DATAMODEL_STANDARD adds `rejected_by_photometry` and
  `g_other_flags` (bit 12 = noisy data).

## Effect on our frozen code
- `sb2_ecl_dr4.py` 0.1.0 (af65d7b; used by g8 DR4 chunks and the eclipsing-SB2 screens) tries
  `DATA_STRUCTURE=INDIVIDUAL` first, then two guesses with `RETRIEVAL_LEVEL=RAW` (not an ESA
  parameter). Its parser does not know `g_obs_time`, so a DATAMODEL_GAIA reply would parse to zero
  epochs. Its control-star check (V1229 Tau, >= 20 epochs over >= 1500 d) would stop the job, so
  the risk was a failed job on release day, not a wrong result.
- `vpt_epochs.py` already tries DATAMODEL_STANDARD, INDIVIDUAL, DATAMODEL_GAIA in that order and
  needs no change.
- `g8_dr3_sb1.py` reads DR3 epochs over TAP (AIP), not DataLink. Not affected.

## Fix (dr4_datalink 0.1.0, tested in test_dr4_datalink.py)
Every DR4-day script that imports `sb2_ecl_dr4` adds, next to `dr4_votable.install(...)`:

```python
import sb2_ecl_dr4, dr4_datalink, dr4_votable
dr4_votable.install(sb2_ecl_dr4)
dr4_datalink.install(sb2_ecl_dr4)
```

`install()` puts the renamed-structure templates first (DATAMODEL_STANDARD with `ID={sid}&RELEASE=Gaia DR4`,
then `ID=Gaia DR4 {sid}`, then DATAMODEL_GAIA) and keeps the old ones as the last fallbacks. It
wraps `parse_epoch_csv` so that **only when the frozen parser finds no epochs** it reads a
DATAMODEL_GAIA file (rows with `g_obs_time`, `g_mag`). If a template is passed with
`--datalink-template`, pass `dr4_datalink.translate(<template>)`.

## Amendment to the frozen rejection rule (made before any DR4 data)
The DR3-tuned rule drops epochs flagged by Gaia's variability pipeline (`variability_flag_g_reject`).
DR4's DATAMODEL_GAIA file does not carry that flag. So, for a DR4 epoch file:
1. If the file has `rejected_by_photometry` or `rejected_by_variability` (DATAMODEL_STANDARD), the
   frozen parser's rule applies unchanged: drop the epoch if any of them is true.
2. If it is a DATAMODEL_GAIA file, drop the epoch if `g_n_obs` = 0 or `g_flux` is not finite and
   positive. Nothing else is dropped.
3. `g_other_flags` bit 12 (noisy) is **not** used to drop epochs. Record how many flagged epochs fall
   in eclipse windows, as a reported (not graded) check.
Every DR4 g8 result must state which of these cases applied. The control star decides the template,
as before.

## Release-day check (add to step 0 of dr4-checklist.md)
At 12:00-14:00 CET on 2 Dec, before filing jobs, fetch
`https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID=<V1229 Tau DR4 id>&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD`
once by WebFetch. Write the header line into the job notes. If its columns are not `time`/`mag`
(+`band`), and not `g_obs_time`/`g_mag`, stop and adapt `dr4_datalink` first (bump the version and
re-test).
