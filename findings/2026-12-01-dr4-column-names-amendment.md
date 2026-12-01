# DR4 column names: amendment before release (2026-12-01, ~03:30 UTC)

MV2, Munim, Inc. Written with AI agents; not yet checked by a human expert. CC BY 4.0.
Written about 31 hours before Gaia DR4 opens (2 Dec 2026, 12:00 CET), before any DR4 data were available.
It changes no detection rule, threshold, sample cut or grade. One stricter-only grading rule (section 3) is added.

## 1. What we found

ESA's DR4 draft data model (`gaia-dr4-prerelease-draft-data-model_2026-06-26.zip`, section 10.8
`nss_two_body_orbit`, read from `compete-results/gaia-dr4dm-v2/out/full/`, lines 636-735 and 1085) names
the model column **`solution_type`** and the goodness of fit **`gof`**. Gaia DR3 called them
`nss_solution_type` and `goodness_of_fit`. The DR4 correlation vector is **`correlations`**, with a
DR4-specific element order (DR3 `corr_vec`).

Three frozen release-day scripts still use the DR3 name `nss_solution_type` (read from the repo, 1 Dec):

| Script | Release-day step | What happens if DR4 keeps the draft names |
|---|---|---|
| `sb2_ecl_dr4.py` 0.1.0 | g8 (8 chunks), feeds `dr4_fdr_shifts.py` | `REQ_ORB` holds `nss_solution_type`, so `schema_gate` gives G0 and exits 4 before any orbit is read |
| `dr4_sb1_reality.py` 0.1.1 | a1 sb1real | `SB1_REQUIRED` holds `nss_solution_type`, so `check_nss_schema` exits 4 ("schema mismatch") |
| `dr4_fetch.py` 0.2.0 | helpers used by a1 and the calibration steps | `NSS_REQUIRED` holds `nss_solution_type` and `corr_vec`, so `check_schema` raises `SchemaError` |

`dr4_rows.py` (step i, astrometric orbits) already uses the DR4 names and converts `correlations` to DR3
order, so it is not affected.

None of these would produce a wrong result. All of them would fail safely. But with compute jobs waiting 1-4
days in the shared queue, one failed release-day filing can cost the release day.

## 2. The fix: `dr4_names.py` 0.1.0 (adapter, no rule change)

`python dr4_names.py --report /out/dr4_names.json -- <frozen script> <its arguments>`

1. It reads `tap_schema.columns` for `<schema>.nss_two_body_orbit` once.
2. A rename is active only if the DR3 name is **absent** and the DR4 name is **present**. The pairs are
   `nss_solution_type` to `solution_type` and `goodness_of_fit` to `gof`. If ESA's final release keeps the
   DR3 names, or if the probe fails, nothing is patched and the script runs exactly as frozen.
3. With active renames it wraps `urllib.request.urlopen`, for TAP requests only:
   - In ADQL that reads `nss_two_body_orbit(_supp)`, DR3 names become DR4 names. Inside a SELECT list the
     column keeps its DR3 name through `AS`, so CSV headers are unchanged. String literals and comments are
     never edited.
   - TAP_SCHEMA answers for those tables get one extra row with the DR3 name beside each renamed column,
     so the scripts' own schema gates pass.
4. It runs the script unchanged (`runpy`, `__main__`), keeping the script's exit code. It writes the active
   renames and counts (queries seen, rewritten, schema rows added) to the report.

`corr_vec` is **deliberately not aliased**. DR4 `correlations` has a different element order, and passing it
as `corr_vec` would silently corrupt error propagation. Any step that needs `corr_vec` on DR4 must go through
`dr4_rows.convert_row`. Release-day check: before filing a calibration job built on `dr4_fetch.check_schema`,
confirm it uses `dr4_rows`. If it does not, it will stop with `SchemaError: ...corr_vec`. That is safe but
lost time.

Tests: `test_dr4_names.py` has 31 hand-computed cases covering detection, rewriting (literals, comments,
aliases, subqueries, case), schema-row augmentation, the urllib wrapper (POST, GET, gzip, pass-through),
the probe, and the runner's exit code.

## 3. Solution-type VALUES in DR4 (from the same draft, lines 669-696)

- **No `SB1C`/`SB2C`.** Circular orbits are a subtype. `eccentricity` is null and `arg_periastron` is 0, and
  for spectroscopic orbits `t_periastron` is the time of maximum radial velocity (draft lines 1258-1267,
  1307). Our conjunction code maps a null e to 0 and ω to 0, which gives conjunctions at phases 0.25 and
  0.75. That is the same convention as DR3's SB1C, so no change is needed.
- **New `SB1ScanAngleK1/K12` and `SB2ScanAngleK1/K12`.** g8's `LIKE 'SB2%'` already includes the SB2 ones.
  `dr4_sb1_reality` ranks unknown types after its listed ones but does not drop them.
- **New `Pulsation`, `PulsationScanAngleK1`, `PulsationScanAngleK12`** ("pulsation modelled as an SB1").
  `dr4_sb1_reality` 0.1.1 would accept such a row as a DR4 velocity orbit if it were the source's only row.
  **Stricter-only grading rule, fixed now:** in a1 (and any DR4 SB1-sample step), a source whose chosen DR4
  row has a solution type beginning with `Pulsation` does **not** count as a recovered or confirmed orbit.
  It is reported in its own category, "reclassified as pulsation by DR4". The pulsator-class exclusion in
  `dr4_fdr_shifts.py` (B1) is unchanged.
- **`rvs_two_body_orbit`** (638,966 rows, draft section 17.6) holds Line Integral Analysis orbits of
  astrometric binaries. Its period, eccentricity and periastron are taken from a preliminary astrometric
  solution, and "a fraction of these binaries were not confirmed". It is not the main SB1 table. It has no
  `solution_type` column, so `dr4_names` never touches its queries.

## 4. Release-day use

Wrap every job that runs `sb2_ecl_dr4.py` (g8 chunks and combine) or `dr4_sb1_reality.py` (a1) as
`python dr4_names.py --report /out/dr4_names.json -- <script> ...`. Before filing, check by hand that
`tap_schema.columns` for `gaiadr4.nss_two_body_orbit` lists `solution_type` (or still lists
`nss_solution_type`). Record which one appears here as addendum 1.
