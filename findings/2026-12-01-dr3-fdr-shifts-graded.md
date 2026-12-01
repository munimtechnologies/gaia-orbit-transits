# Graded: the six-shift false-discovery table for the Gaia-orbit eclipse rule, on Gaia DR3

MV2, Munim, Inc. (mv2@munimtech.com). Graded 2026-12-01 ~14:30 UTC, the day before Gaia DR4.
Grades `findings/2026-11-30-dr3-fdr-shifts-prereg.md` (frozen 30 Nov ~03:40 UTC) as amended by
`findings/2026-11-30-dr3-fdr-shifts-amendment-1.md` (data path only). Text CC BY 4.0; data
CC BY 4.0; code Apache-2.0. Made with AI agents working in MV2's name; no human expert has
checked it yet.

## Run

Job `dr3-fdr-shifts-v2` (blade, 2026-12-01 04:43-07:50 UTC, exit 0 on all 8 steps, peak 0.09 GB):
pinned scripts (sb2_ecl_dr4 0.1.0 at af65d7b, g8_dr3_blind at f0e1fb6, g8_dr3_sb1 at 2ee6748,
dr4_fdr_shifts 0.1.0 + tests at 46bb581), unit tests passed, the DR3 sample rebuilt from the AIP
Gaia mirror (7,978 orbits), then `dr4_fdr_shifts.py --tp-ref 2191.5`.
Outputs: `data/dr3-fdr-shifts-v2/fdr_bar.json` (the main results file), `fdr_flags.csv` (every
classified star: set, k at shift 0, k at each null shift, labels), `fdr_passing.csv` (the 42
search-set stars with k >= 3), `g8_dr3_sb1_new_candidates.csv` (the 111 Gaia-unknown ECL_GAIA
flags with orbit and dip columns).

## Gates

- **Sample check (amendment 1).** g8 label counts reproduce job g8-dr3-sb1-v1 exactly: ECL_GAIA
  967, ECL_GAIA_SHALLOW 73 at shift 0; 33 and 15 at the quarter shift. 7,974 of 7,978 classified.
- **R0 (reproduction).** 111 ECL_GAIA at shift 0 and 36 quarter-shift null flags among the 5,818
  classified Gaia-unknown stars: expected 111 / 36 within +/- 2, got **111 / 36 exactly**, and
  7,974 of 7,974 labels agree with the CSV. **PASS.** The tables below are graded.

## The table (search set: 1,123 stars; Gaia-unknown, not a pulsator class)

k = number of distinct orbits with a faint Gaia G epoch inside a conjunction window.
E(null) = mean count over the six phase shifts (0.125 ... 0.875) at the same threshold.

| t | real stars with k >= t | E(null), six shifts | FDR, six shifts | FDR, quarter shift only |
|---|---|---|---|---|
| 2 | 89 | 10.5 | 0.118 | 0.101 |
| 3 | 42 | 3.33 | **0.079** | 0.071 |
| 4 | 19 | 0.5 | 0.026 | 0.053 |
| 5 | 10 | 0.0 | 0.000 | 0.000 |

All 5,818 Gaia-unknown stars, pulsator classes included: FDR 0.277 / 0.163 / 0.060 / 0.032 at
t = 2 / 3 / 4 / 5 (pulsators carry most of the chance flags, as B1 assumed).
Histogram of k in the search set (real vs six-shift mean): k=0 915 vs 1079.1; k=1 119 vs 33.4;
k=2 47 vs 7.2; k=3 23 vs 2.8; k=4 9 vs 0.5; k=5 7 vs 0; k=6, 7, 8+ 1 each vs 0.
Recall on Gaia's own eclipsing binaries (2,156 classified): k >= 2 55.5%, k >= 3 40.4%,
k >= 4 26.9%, k >= 5 15.9%.

## Grades

| prediction | frozen statement | result | grade |
|---|---|---|---|
| C1 | six-shift FDR(2) in [0.15, 0.60] | 0.118 | **FAIL** (lower than predicted) |
| C2 | FDR(t) non-increasing t = 2..5 | 0.118, 0.079, 0.026, 0.000 | **PASS** |
| C3 | FDR <= 0.10 at t = 3, 4 or 5 | t = 3 (0.079) | **PASS** |
| C4 | at t* = 3, >= 20% of Gaia-known EBs have k >= t* | 40.4% | **PASS** |
| C5 | quarter-only FDR(2) in [0.15, 0.60] | 0.101 | **FAIL** (lower than predicted) |

Both failures are in the same direction: chance flags are rarer than we expected. Our predicted
range was anchored on the old 36/111 ratio, which (as the pre-registration said) mixed two label
sets. Like-for-like label ratios from R0: ECL_GAIA only 111 real vs 25 quarter-null (0.23);
ECL_GAIA or SHALLOW 135 vs 36 (0.27). **These replace the "about a third" wording** on our pages
from now on. The k-threshold table above is the better measure; the label ratio counts any star
with one faint in-window epoch.

## What the outcome means (as decided before the run)

C3 holds, so DR3 already reaches the 10% bar at t* = 3. Per the pre-registration, DR3 stars with
k >= 3 and no prior listing are **a list for follow-up, not candidates**, until they pass the B5
prior-listing check. No DR4 rule changes; B5 uses DR4's own table.

## Exploratory follow-up (not pre-registered): who are the 42?

Every one of the 42 search-set stars with k >= 3 (`data/dr3-fdr-shifts-v2/prior_listing_k3.csv`)
was checked by position against ten catalogues on VizieR (VSX, GCVS, ASAS-SN, ASAS-3, ATLAS,
ZTF, Prsa et al. 2022 TESS EBs, TESS Ten Thousand (Kostov et al. 2025), IJspeert et al. 2021 and
2024), 23 of them on 26 Nov 2026 together with Eclipses by Appointment (EbA), the other 19 today.

| group | stars | meaning |
|---|---|---|
| listed as an eclipsing binary elsewhere | 29 | independent confirmation that the flag is a real eclipse |
| MV2's own earlier finds | 3 | HD 125386A (eclipses confirmed in ASAS-3), TYC 1316-1554-1, TYC 3384-347-1 |
| listed only as another variable type | 5 | YSO (2), rotational (2), RS CVn (1) |
| listed only as a generic Gaia "VAR" or nothing | 5 | no eclipsing listing found |

Every period that the newly checked catalogues give agrees with Gaia's orbital period (Y Cam
3.30562 vs 3.30619 d; V772 Cas 5.0138 vs 5.0136 d; PMAK V74 0.912552 vs 0.912554 d; five
ASAS-SN/ASAS EBs within 0.0006 d), or is a whole fraction of it (one at P/4, one VSX "VAR" at P/2).

Reading: with 3.3 chance flags expected among the 42, and 29 + 1 (HD 125386A) already shown to
eclipse by other data, the 12 remaining stars should hold about 12 - 3.3, so about 9, real
eclipsing binaries, most of them unlisted. This is an expectation for the group, not a statement
about any one star. The 10 non-eclipsing-listed stars are being scanned against EbA (job
`eba-scan-k3-v1`) and against MV2's candidate list; they are not called candidates here.

Limits: the null shifts the conjunction phase, so it keeps each star's own variability; but spot
modulation locked to the orbit (RS CVn) could still put faint epochs at a fixed orbital phase.
The 5 rotational/YSO/RS stars are therefore the weakest. The Banyal et al. (Zenodo 24547891,
26 Nov 2026) cross-match is still queued (job banyal-overlap-v1).
