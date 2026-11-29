# hd11239-timing-v1 graded: HD 11239 keeps Gaia's ephemeris over seven years; the 3.1196-day fit was a fit failure

MV2, Munim, Inc. Made with AI agents working in his name; no human expert has checked this yet.
Text CC BY 4.0, code Apache-2.0. Graded 2026-11-29 (~00:40 UTC) against
`findings/2026-11-27-hd11239-timing-prereg.md` (written 27 Nov ~03:00 UTC, before the job ran).
Job `hd11239-timing-v1` (ecl_timing.py 0.1.0) ran on 28 Nov 2026, 21:57-22:44 UTC, exit 0, peak 0.21 GB.
Outputs: `data/hd11239-timing-v1/timing_summary.json`, `timing_sectors.csv`, `timing_events.csv`.

## Grades

| id | prediction | result | grade |
|---|---|---|---|
| S | self-test PASS | PASS (offsets +0.120, -0.0003, -0.2996 d recovered; sigma < 0.0004 d) | **held** |
| C | controls: SPOC \|dt\| <= 0.003 d, FFI \|dt\| <= 0.005 d | CW Eri s4: SPOC 0.0000, TESS-SPOC +0.0005, QLP +0.0001; s31: SPOC 0.0000, TESS-SPOC -0.00005, QLP +0.00007. ZZ Boo s23: SPOC +0.0002, TESS-SPOC +0.0004, QLP +0.0001; s50: SPOC -0.00004, TESS-SPOC -0.0002, QLP -0.0023 | **held** (largest 0.0023 d) |
| T1 | sector 30, every product \|dt\| <= 0.03 d | TESS-SPOC +0.00387 +/- 0.00015; QLP +0.00394 +/- 0.00053 | **held** |
| T2 | sector 3 TESS-SPOC \|dt\| <= 0.05 d | +0.00012 +/- 0.00024 d | **held** |
| T2' | sector 3 TESS-SPOC dt in +0.25...+0.35 d | +0.00012 d | failed (as T2 holding implies) |
| T3 | sector-3 products agree within 0.01 d | TESS-SPOC +0.00012, QLP +0.00148 (difference 0.0014 d) | **held** |
| T4 | other sectors \|dt\| <= 0.05 d | sector 97 (QLP, 200 s, Sept 2025): +0.0035 +/- 0.0034 d | **held** |
| T5 | per sector, at most one single-eclipse dt off the sector dt by > 0.03 d | s3 TESS-SPOC 0; s3 QLP 1; s30 TESS-SPOC 0; s30 QLP 0; **s97 QLP 7** | **failed** |

**7 of 8 graded predictions held (T2' is the registered alternative to T2).** T5 failed in sector 97: seven
event windows give offsets of -0.45 to +0.41 d, and all seven have fitted "depths" of 0.45-0.65 (or 0.005),
against 0.062-0.072 for every other eclipse of the star. They are windows dominated by data gaps or
artefacts in the 200-s QLP light curve, not shifted eclipses; the 28 other sector-97 eclipses are clean. We
report the failure as graded; the frozen rule had no depth sanity cut, and the next timing code adds one.

## Decision (from the pre-registration)

T2 holds: sector 3 sits on Gaia's ephemeris, so the `sb2-ebfit-v2` period (3.119557 d, 28 sigma below Gaia's)
was a fit failure, not a timing anomaly. As registered, the next `sb2_ebfit` adds a period scan started at
Gaia's period before the light-curve parameters are fitted, and HD 11239's masses are re-fitted (still not
quoted as results).

## What the timings give (measurement, from the clean events; hand arithmetic, reported not graded)

Per-sector mean offsets from Gaia's ephemeris, by conjunction family (family 0 = Gaia t_conj0):

| sector (product) | mean cycle | family 0 dt (d) | family 1 dt (d) | mean (d) | f0 - f1 (d) |
|---|---|---|---|---|---|
| 3 (TESS-SPOC, 2018) | 322 | +0.0036 | -0.0026 | +0.0005 | 0.0062 |
| 30 (TESS-SPOC, 2020) | 557 | +0.0071 | +0.0006 | +0.0039 | 0.0065 |
| 97 (QLP clean events, 2025) | 1144 | +0.0150 | +0.0084 | +0.0117 | 0.0066 |

- **Period.** The mean offset grows linearly: slope 1.37e-5 d per cycle from sector 3 to 97, predicting
  +0.0037 d at sector 30 (observed +0.0039). So P = 3.1208264 + 0.0000137 = **3.1208401 d** (hand estimate of
  the uncertainty about 1e-6 d), 0.35 sigma from Gaia DR3's 3.1208264 +/- 0.0000390 d.
- **Ephemeris** (family-0 eclipse): BTJD 2127.6020 + E x 3.1208401 (sector-30 event n = 558 at 2130.7229).
- **Eclipse spacing.** Family-1 eclipses follow family-0 eclipses by 1.5605 d = phase 0.5000, constant
  across 2018-2025 (f0 - f1 offsets 0.0062-0.0066 d). Gaia's e and omega predicted 0.5022; the TESS spacing
  implies \|e cos omega\| < ~0.001 and no measurable apsidal motion over seven years.
- **Depths.** Both eclipses 7.3-7.8% (TESS-SPOC), equal within 2%: two near-identical stars, consistent with
  Gaia's double-lined orbit (mass ratio near 1).

## Limits

The per-family means and the period above are hand arithmetic from `timing_summary.json`, not a fit; a
code fit is needed before the period is quoted to more digits. Sector 97 is QLP only (no TESS-SPOC product
was found by the job), and its seven artefact windows were excluded by hand from the per-family means
(the product-level dt, +0.0035 +/- 0.0034 d, includes them). The QLP-vs-SPOC timing agreement rests on two
control stars.
