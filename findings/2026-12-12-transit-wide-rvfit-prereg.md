# Pre-registration: transit-wide-rvfit-v1, a wider blind Gaia DR4 search for transiting brown dwarfs

Written and frozen 2026-12-12, about 07:00 UTC, before any Gaia epoch velocity of the new sample was fetched. Code:
`runbook/transit-wide-rvfit-v1/transit_wide_rvfit.py` (VERSION 0.1.0) and `test_transit_wide_rvfit.py`, which import
the frozen `toi_bd_rvfit.py` 0.1.0 (fit and decision rule), `toi2836_rvfit.py` 0.1.0, `dr4_transit_rv.py` 0.1.0 and
`vet_d1.py` 0.1.0 unchanged. Made with AI agents working in MV2's name; no human expert has checked it. Licence
Apache-2.0 (code), CC BY 4.0 (text).

## Why

The first blind search (`toi-blind-rvfit-v2`, graded 12 Dec: `findings/2026-12-12-toi-blind-rvfit-v2-graded.md`)
fitted Gaia DR4 epoch velocities at the TESS ephemeris for 1,277 TESS candidates with Tmag <= 12, P = 0.5-30 d and
R = 6-30 Earth radii. It never called a known planet a brown dwarf (0 of 404), recovered five known transiting brown
dwarfs blind, failed its completeness control (2 of 9), and after frozen vetting left three open brown-dwarf
candidates (TOI-5613.01, TOI-7584.01, TOI-7728.01). That box left out most transit candidates that have Gaia
velocities: longer and shorter periods, 4-6 and > 30 Earth-radius signals (grazing companions look small), stars of
Tmag 12-13, and the Kepler and K2 candidates. The wow, if it works: more transiting brown dwarfs, including the rare
long-period ones, found and weighed from public Gaia data alone, plus a measured map of where Gaia DR4 can and cannot
see a 50 Jupiter-mass companion.

## Sample (frozen)

- **TOI:** NASA Exoplanet Archive `toi`, TFOPWG disposition PC, APC, CP or KP, Tmag <= 13.0, radius >= 4 Earth radii,
  any period; minus every row inside the first search's box (Tmag <= 12 and P 0.5-30 d and R 6-30) and minus the TOIs
  already period-matched to a DR4 orbit (`data/toi-dr4-orbits/toi_dr4_period_matches.csv`). Live count on 12 Dec
  (after the box exclusion, before the period-match exclusion): 2,049 rows outside the box (1,613 with Tmag > 12, 164 with P > 30 d, 26 with
  P < 0.5 d, 424 with R < 6).
- **KOI:** `cumulative`, CANDIDATE or CONFIRMED, Kepler magnitude <= 13.5, radius >= 4 Earth radii (178 rows).
- **K2:** `k2pandc` default rows, CANDIDATE or CONFIRMED, Kepler magnitude <= 13.5, radius >= 4 (250 rows).
- A KOI or K2 row within 5 arcsec of a sample TOI (or a K2 row near a KOI) with a period within 1% is dropped.
- KOI and K2 CANDIDATE count as open (like PC); CONFIRMED like CP.
- Gaia DR4 star: brightest `gaiadr4.gaia_source` within 5 arcsec with |G - catalogue magnitude| < 2 and
  rv_nb_transits >= 8; transit ephemeris phase error at the Gaia epochs <= 0.10 orbits (needs both errors).

## Method (frozen)

- Fit and verification: `toi_bd_rvfit.assess()` unchanged: v = gamma - K sin(2 pi phi) + b cos(2 pi phi) with phi = 0 at
  the catalogue transit; verified = >= 8 epochs, chi-square gain >= 25, K >= 5 sigma, |b| < 3 sigma (errors scaled by
  the reduced chi-square when > 1). Masses: circular, sin i = 1, host mass 10^(logg - 4.438) R^2 from the catalogue
  (1.0 Msun, flagged, when missing).
- Null fits at 0.7373, 1.2913 and 1.6180 times the period, same transit time.
- **Injection (new):** for every usable star, a circular companion of 50 MJup at the catalogue ephemeris is added to the
  star's real velocities and the frozen rule is run again.
- **Vetting:** every verified row of 13-80 MJup gets `vet_d1.vet_row()` (V1 trend, V2 halves, V3 quadrature coverage,
  V4 RUWE < 1.4, V5 no source within 5 arcsec less than 3 mag fainter) unchanged. Verified rows >= 80 MJup get the same
  tests (V1-V3 decide). **V6 (new):** the star must have no `gaiadr4.nss_two_body_orbit` solution at a period not
  within 2% of P, P/2 or 2P (TOI-4820.01's 550-day orbit would have been caught). Any `gaiadr3.nss_two_body_orbit`
  solution within 1% of P is recorded as support (TOI-7584.01 type).
- Gaia cones are fetched 20 at a time (one ADQL query with OR-ed CONTAINS circles; distances computed in the code).
  Every download is cached; a re-run resumes.

## Predictions (graded only by `grade()` on the finished run)

| Id | Prediction | Bar |
|---|---|---|
| N1 | Wrong-period fits verified, all usable rows | <= 1% |
| C2 | Known planets (archive mass < 13 MJup, matched within 5 arcsec and 1% in period, CP/KP/CONFIRMED) whose verified fit has mass >= 13 MJup at K - 2 sigma | <= 2% (needs >= 20) |
| I1 | 50 MJup injections recovered, TOI rows with Tmag <= 12 and P <= 10 d | >= 50% (needs >= 20) |
| D1 | Open rows verified as robust brown dwarfs (13 <= m2 and m2 + 2 sigma < 80, host mass not assumed) that pass V1-V6 | >= 1 |
| D2 | Open rows verified at >= 80 MJup that pass V1-V3 (undisclosed stellar companions) | >= 10 |

Exploratory, not graded: the injection completeness by catalogue, magnitude and period bin; open rows with a DR3
orbit at the transit period; how known transiting brown dwarfs in the sample come out (listed by hand afterwards,
because the archive table the code reads stops at 30 MJup).

We expect D1 to be hard: the faint and long-period stars have weaker velocity signals, so a FAIL is a real possible
outcome and will be reported as such. A D1 object is called a candidate in public only after a hand check (ExoFOP
imaging and spectra, literature, the binned curve) written down before anything else is said about it.

## Data seen before freezing (disclosed)

To test feasibility and the exact query text, we ran three Gaia DR4 cone queries on 12 Dec for TOI-1829.01,
TOI-2581.01 and TOI-2584.01 (Tmag 12.7-13.0; they returned rv_nb_transits 33, 46 and 24 and RUWE about 1.0-1.1), one
20-circle batch query at those positions plus empty sky, and one DR3 and one DR4 `nss_two_body_orbit` query by
source_id that returned no orbit for those stars. No epoch velocity of any new-sample star was fetched or looked at.
The archive counts above came from count queries only.

## Run

On MV2's Dell (Python 3.11, standard library), after this note is public: unit tests first, then
`python -u transit_wide_rvfit.py --out-dir ../out` with up to 30 hours, at low priority. If it dies on a network
error it may be re-run once, unchanged, from its cache. Outputs: `transit_wide_summary.json` (grades),
`transit_wide_rvfit.csv` (every row), `transit_wide_verified.json` (verified rows with binned curves and vetting).
