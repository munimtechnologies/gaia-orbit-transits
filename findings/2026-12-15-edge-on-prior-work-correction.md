# Correction: prior work for the edge-on test (toi-astro-orbits-v1), and new hand checks of TOI-6852.01

MV2, Munim, Inc. (mv2@munimtech.com) - 15 December 2026, ~19:00 UTC.
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0, data CC BY 4.0.

## What we missed

Our article "Gaia DR4 astrometric orbits at TESS periods are edge-on" (published 15 Dec 2026,
https://www.munimtech.com/research/gaia-dr4-astrometric-orbits-at-tess-periods-are-edge-on) said its matching of
Gaia DR4 astrometric orbits to TESS candidates at the transit period was the first systematic one. That is not
right. An open GitHub project, exohunter (https://github.com/Ath0ms38/exoplanet-chaser, account Ath0ms38, MIT
licence, commit 759b67f on 2026-12-06T22:30Z, eight days before our pre-registration of 14 Dec), had already:

1. **Fitted Gaia DR4 epoch astrometry at the transit period of 686 TOIs** (714 selected, 28 without a DR4 host;
   `reports/toi_astrometry_survey.md`). 22 TOI rows gave a significant signal (false-alarm probability <= 1/2,000
   from 2,200 random-period trials), 17 of them with a published DR4 orbit at the transit period. They report
   dark-companion masses assuming an edge-on orbit, including **TOI-2119.01 at 73 MJup and TOI-5575.01 at 65 MJup**,
   the same two published brown dwarfs we used as mass checks, and list eight PC/APC TOIs with stellar-mass
   companions (TOI-933.01, 4807.01, 2605.01, 454.01, 6806.01, 2596.01, 5394.01, 6225.01).
2. **Checked Gaia DR4 inclinations on 227 TESS eclipsing binaries** (Prsa et al. 2022) that have a DR4
   astrometric orbit at the eclipse period (`reports/transit_astrometry_feasibility.md`, "rev0"): median
   inclination 89.6 degrees, scatter of (i - 90)/sigma = 1.36, i.e. Gaia's inclination errors about 1.4 times too
   small. This is an edge-on check of DR4 orbits at eclipse periods, on eclipsing binaries rather than TOIs.
3. Ran the reverse search (Gaia orbits -> TESS transits) and judged it unprofitable with DR4: most short-period,
   low-significance OrbitalAlternative solutions "do not correspond to real companions seen edge-on".

Our searches on 14-15 Dec covered arXiv and the web for papers and missed this repository. It is not a paper, but it
is public, dated and directly on point, and we should have found it (the playbook rule "'in no catalogue' must
include open project catalogues" applies to prior work too).

## What still stands, and what is new in our test

- **The inclination test on TOIs is ours.** exohunter assumed edge-on orbits for its TOI masses and tested
  inclination only on eclipsing binaries. Our pre-registered test asked whether published DR4 orbits matched to
  TESS candidates of any disposition are edge-on: 88 of 97 (p = 1.7e-55 against 0.177), and 35 of the 97 are
  still listed as planet candidates (PC) and 26 as ambiguous (APC).
- **Coverage.** We matched the whole TOI table (7,980 rows after removing FA) to published orbits; exohunter
  selected 714. Of exohunter's 22 significant TOI rows, 14 are among our 97 matches; the other 8 (TOI-454.01,
  1278.01, 1433.01, 1635.01, 1830.01, 1897.02, 3485.02, 6508.01) have a signal in their epoch-astrometry fit but no
  published orbit in our match. Of our 97, 83 are not among their 22.
- **Stellar-companion flags.** Of our 61 PC/APC matches, 58 have a dark-companion mass above 120 MJup; 7 of those
  58 are on exohunter's list of 8 (all but TOI-454.01, which has no published orbit in our match), so **51 PC/APC
  stellar-companion flags are not in exohunter's list.**
- **Masses agree where both exist.** For the 14 TOIs in both, exohunter's median masses and ours are within 5% for
  12; TOI-793.01 (148 vs 128.8) and TOI-694.01 (81 vs 99.6) differ more. Both use the
  same Gaia data, so this is a consistency check, not an independent confirmation.
- **TOI-6852.01 is not in exohunter's sample** (their table goes from TOI-6849.01 to TOI-6857.01). We still find no
  paper or project on TOI-6852 / TIC 166671025.

Overlap table: `data/toi-astro-orbits/exohunter_overlap.csv` (exohunter's masses as listed in their report; ours
from `data/toi-astro-orbits/toi_astro_matches.csv`).

We update the article under the same slug with this prior work linked and the novelty statement narrowed.

## TOI-6852.01: new hand checks (15 Dec), before the amplitude test runs

Gaia DR4 `gaia_source` for 4744209712543109376 (queried 15 Dec ~18:40Z): G = 13.098, BP-RP = 1.356, parallax
5.4042 +/- 0.0084 mas, Teff 4,599 K, logg 4.62, [M/H] +0.26 (a metal-rich K dwarf); `ipd_frac_multi_peak` = 0,
`fraction_double_lined` = 0.0, `rv_assumed_sb2` = false, radial_velocity 37.06 +/- 0.63 km/s from 44 transits; RUWE
is empty (as for other sources with an orbital solution). A Gaia DR4 cone of 15 arcsec returns only the target.

ExoFOP (15 Dec): disposition PC (TESS and TFOPWG), from the QLP faint-star search, sectors 2, 3, 29, 30, 69;
contamination ratio 0.0036; four ground transit observations (Brierfield 0.36 m Rc 2024-08-22; El Sauce CDK20 B,
LCO-CTIO 0.4 m g' and i' on 2024-09-25), with no written result on the page; **no high-resolution imaging and no
spectroscopy** filed. So nobody has published a velocity or imaging result for it.

Transit geometry (circular orbit, TIC M* = 0.72, R* = 0.703): a = 0.118 au, a/R* = 36.1, k = sqrt(15,139 ppm) =
0.123; central-transit duration 3.98 h against the observed 3.53 +/- 0.20 h gives **b ~ 0.5, not grazing**
(eccentricity 0.19 with unknown omega widens this to b in about 0-0.8). Radius 0.84 RJup (about 0.80 with limb
darkening), against about 1.1-1.2 RJup for a 0.09-0.10 solar-mass star and about 0.8 RJup for an old 60 MJup brown
dwarf. Three lines (velocities 5.65 +/- 1.13 km/s -> ~60 MJup; radius; luminous companion would shrink, not grow,
the astrometric wobble) still favour a brown dwarf near 60 MJup over Gaia's astrometric 98-100 MJup. The open
question remains whether the astrometric amplitude is biased high at significance 6.8, which toi-astro-amp-v1
(pre-registered 15 Dec) tests across the matched stars. exohunter's conclusion that low-significance short-period
solutions are often spurious is the closest prior statement of that question; our test uses Gaia's own epoch
velocities at the TESS ephemeris as the yardstick, which they did not.
