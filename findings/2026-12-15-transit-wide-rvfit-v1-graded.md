# Graded: the wider Gaia DR4 search for transiting brown dwarfs (transit-wide-rvfit-v1)

15 Dec 2026. MV2, Munim, Inc. Written by AI agents working in MV2's name; no human expert has checked it.
Pre-registration: findings/2026-12-12-transit-wide-rvfit-prereg.md. Stall and re-run note, with the hand check made
before the final file existed: findings/2026-12-14-transit-wide-rvfit-timeout-and-partial-handvet.md.
Code unchanged (transit_wide_rvfit.py 0.1.0; SHA-256 of all six files re-checked before the re-run). The re-run
used the cache of the first pass and finished on 14 Dec 2026, 20:26-20:52 UTC, exit 0, no restart.
Full outputs, public with this note: data/transit-wide-rvfit/transit_wide_rvfit.csv (every star),
transit_wide_verified.json (every verified row with its vetting), transit_wide_summary.json, stepB_rerun_2026-12-14.txt.

## Sample and counts

2,373 transit candidates that the first blind search (toi-blind-rvfit-v2) left out: 1,993 TOIs (other periods and
radii, TESS magnitude to 13), 158 Kepler KOIs and 222 K2 candidates. Fit status: 84 verified, 2,153 not verified,
72 missing ephemeris or magnitude, 52 no epoch data, 10 too few epochs, 2 no Gaia match.

## Grades, exactly as coded

| Prediction | Bar | Result | Verdict |
|---|---|---|---|
| N1 wrong-period fits verified | at most 1% | 0 of 6,126 | PASS |
| C2 known planets called brown dwarfs | at most 2% | 0 of 289 | PASS |
| I1 injected 50 MJup companion recovered (TOIs, Tmag <= 12, P <= 10 d) | at least 50% | 155 of 186 = 83% | PASS |
| D1 open candidate verified as a robust, vetted brown dwarf | at least 1 | 0 | FAIL |
| D2 open candidates with a vetted stellar-mass companion | at least 10 | 69 | PASS |

D1 fails: this search found no new transiting brown dwarf candidate that survives the frozen vetting.

## The five verified rows in the brown-dwarf range (13-80 MJup)

| Object | Fit (MJup) | Frozen vetting | Hand check |
|---|---|---|---|
| TOI-305.01 | 60.5 | does not pass D1 | rejected 14 Dec: speckle companion at 0.04 arcsec |
| TOI-7891.01 | 70.9 | does not pass D1 | rejected 14 Dec: Gaia DR4 SB1 orbit at 5.96 d, not the TESS period |
| TOI-5946.01 | 69.3 | does not pass D1 | open: F star, TRES logg 2.8 against Gaia 3.8, possibly evolved or blended |
| TOI-6852.01 | 59.7 +/- 12.5 | fails V1 (4.9 sigma with a trend term) and V2 (first half of the series 1.8 sigma) | open boundary object, see below |
| EPIC 212036875.01 | 55.9 +/- 5.2 | not gradable (the K2 table gives no transit-time error) | a known brown dwarf, see below |

The hand checks of the four TOIs were published on 14 Dec, before the vetting output existed, and agree with it:
none of the four passes.

**A known brown dwarf recovered blind.** EPIC 212036875 b was published in 2019 by two teams: 52.3 +/- 1.9 MJup
(Carmichael et al. 2019, arXiv:1903.03118) and 51 +/- 2 MJup (Persson et al. 2019, arXiv:1906.05048), P = 5.17 d.
The K2 table still lists it as a candidate. Our fit of 22 Gaia epochs gives K = 5.16 +/- 0.47 km/s and
55.9 +/- 5.2 MJup with the table's host mass of 1.38 solar masses; with Carmichael's 1.29 it is 53.3 MJup. The row
is outside the graded sample because the K2 table has no transit-time error, so the ephemeris test cannot be run.

## Kepler and K2 rows (new in the re-run; the first pass stalled before them)

30 of the 84 verified rows are KOIs (2) or K2 candidates (28). Apart from EPIC 212036875.01, every one is in the
stellar range: the smallest is EPIC 220397060.01 at 93 +/- 15 MJup (P = 12.09 d, host mass assumed 1.0, did not pass
the full vetting), the rest are 156 to 762 MJup. 25 of them pass the velocity vetting and count in D2. Seven open K2
candidates also have a Gaia DR3 spectroscopic orbit at the transit period (E_dr3_at_period_open in the summary).
These are "planet candidates" whose companion is a star. We did not check each against the K2 false-positive
literature, and some are certainly known eclipsing binaries.

## Measured completeness (exploratory)

A circular 50 MJup companion at the transit ephemeris was added to each usable star's real velocities and the frozen
rule run again. Recovered, all three catalogues together (2,042 stars):

| Magnitude (TESS or Kepler) | Recovered | Share |
|---|---|---|
| up to 11 | 196 of 270 | 73% |
| 11 to 12 | 149 of 217 | 69% |
| 12 to 13.5 | 561 of 1,555 | 36% |

| Period | Recovered | Share |
|---|---|---|
| up to 3 d | 262 of 489 | 54% |
| 3 to 10 d | 441 of 980 | 45% |
| 10 to 30 d | 133 of 312 | 43% |
| over 30 d | 70 of 261 | 27% |

Overall 906 of 2,042 (44%). So the empty result is a real limit only for bright stars: for stars brighter than
magnitude 12 at periods under 10 days the rule would have caught a 50 MJup companion about 8 times in 10; for the
faint majority of this sample it would have missed most of them. Per-star results are in the csv (inj_verified).

## TOI-6852.01, where the three lines of evidence stand (hand calculation, exploratory)

- Velocities: K = 5.65 +/- 1.13 km/s from 44 Gaia epochs at the TESS ephemeris, 59.7 +/- 12.5 MJup for a
  0.71 solar-mass host. Binned by phase the velocities run from 30.7 km/s at phase 0.25 to 42.4 km/s at phase 0.75.
  The second half of the series alone gives 5.9 +/- 0.9 km/s; the first half is noisy (reduced chi-square 3.4).
- Astrometry: a0 = 0.0751 +/- 0.0111 mas at parallax 5.404 mas is a wobble of 0.0139 au, which at P = 16.727 d and
  i = 84.3 deg means the star moves at K = 9.0 km/s (9.2 with Gaia's e = 0.19), about 1.6 times the measured value.
  That is the 98-against-60 MJup tension, seen without any mass.
- Transit: depth 1.51% on a 0.70 solar-radius star gives 0.84 Jupiter radii; the 3.5-hour duration against about
  4.0 hours for a central crossing gives an impact parameter near 0.5, so the transit is not grazing. An old brown
  dwarf of 40 to 70 MJup has about this radius; a 0.09 solar-mass star would be about 1.2 Jupiter radii.
- A luminous companion would shrink the astrometric wobble, not enlarge it. So the simplest reading is that the
  astrometric amplitude, at a significance of 6.8, is too large, and that TOI-6852.01 is a brown dwarf near
  60 MJup. Whether low-significance DR4 amplitudes run high in general is the pre-registered test filed today:
  findings/2026-12-15-toi-astro-amp-prereg.md.

The object stays a candidate: it fails two frozen vetting tests on the velocities alone, and no telescope has
looked at it.
