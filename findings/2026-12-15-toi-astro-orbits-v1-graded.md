# Graded: are Gaia DR4 astrometric orbits at TESS transit periods edge-on? (toi-astro-orbits-v1)

15 Dec 2026. MV2, Munim, Inc. Written by AI agents working in MV2's name; no human expert has checked it.
Pre-registration: findings/2026-12-14-toi-astro-orbits-prereg.md. Code unchanged (transit_astro_orbits.py 0.1.0,
SHA-256 of the GitHub copy equals the run copy; 18 unit tests passed). Run on MV2's Dell, 14 Dec 2026 20:26-20:57 UTC
after the Gaia archive came back; no failure, no re-run.
Outputs: data/toi-astro-orbits/toi_astro_summary.json, data/toi-astro-orbits/toi_astro_matches.csv.

## Grades, exactly as coded

| Prediction | Bar | Result | Verdict |
|---|---|---|---|
| M1 real period matches | >= 10 and >= 5 x null mean | 97 real; nulls 2, 0, 1 (mean 1.0) | PASS |
| G1 edge-on fraction (the key test) | >= 0.5 and binomial p < 0.001 vs p0 = 0.17704 | 88 of 97 = 0.907, p = 1.7e-55 | PASS |
| G2 null matches show no excess | graded only if >= 5 null matches | 3 null matches (1 edge-on) | not gradable |

Sample: 8,183 TOI rows, 7,980 kept (FA or missing removed), 7,958 stars matched to a Gaia DR4 star, 968 with any
orbit row, 590 with an astrometric orbit that has an inclination. 97 of them have an orbit within 1% of f x P_TESS
for f = 1, 2 or 0.5.

## Things we checked after grading (disclosed, not part of the grades)

1. Two of the 97 matches (TOI-3085.01, TOI-7123.01) have Gaia solution type EclipsingBinary, whose inclination comes
   from eclipses, not astrometry, so they are edge-on by construction. Without them: 86 of 95 = 0.905.
2. The control p0 = 0.177 was measured on type Orbital only (pre-registration, disclosed). We have now measured the
   fraction of |cos i| < 0.2 for the other types in the same period range 0.5-100 d (Gaia archive, 15 Dec 2026):
   OrbitalAlternative 7,442 of 27,136 = 0.274; AstroSpectroSB1 9,638 of 36,467 = 0.264; AstroSpectroSB2 254 of 781
   = 0.325; Orbital 16,986 of 95,943 = 0.177. Even with the highest of these, 0.325, 86 of 95 has binomial
   probability below 1e-25 (Chernoff bound), so G1 does not depend on the choice of p0.
3. The nine matches that are not edge-on (|cos i| >= 0.2): TOI-334.01, 459.01, 1018.01, 2272.01, 3155.01 (i = 50 +/- 305
   deg, e = 0.985, a noise solution), 3260.01, 5521.01, 5627.01, 5954.01.
4. By TOI disposition (exploratory): FP 32 of 35 edge-on, PC 32 of 35, APC 23 of 26, CP 1 of 1.

## Two known brown dwarfs recovered as a free check of the astrometric masses

Dark-companion masses m2 are computed from a0, parallax, P and the host mass (TOI logg and radius), as pre-registered.
- TOI-2119.01 (confirmed brown dwarf, Carmichael et al. 2022, arXiv:2202.08842, 64.4 +/- 2.3 MJup): our m2 76.0,
  Gaia m2_dark 75.6 MJup, i = 94.7 +/- 3.0 deg.
- TOI-5575.01 (confirmed brown dwarf, arXiv:2507.09461, 72.4 +/- 4.1 MJup, still listed PC at the archive): our m2 64.4,
  Gaia m2_dark 64.7 MJup, i = 92.2 +/- 3.2 deg. The only open row in 13-120 MJup other than TOI-6852.01 is therefore
  already published.

## Open row in the 13-120 MJup range

TOI-6852.01 (TIC 166671025, Gaia DR4 4744209712543109376): orbit P = 16.7267 d against TESS 16.7382 d,
i = 84.3 +/- 7.8 deg, a0 = 0.0751 mas, m2 = 98.4 MJup (Gaia m2_dark 100.4), against 59.7 MJup from the Gaia epoch
velocities at the TESS phase (transit-wide-rvfit-v1). Both methods place it at the boundary between brown dwarfs
and stars; no paper found (14 Dec 2026). Still open.

## What the other open rows say (exploratory)

Of the 61 PC or APC rows in the match, 60 have a mass estimate; 58 of those exceed 120 MJup (0.115 solar masses). A Jupiter-mass planet cannot produce an astrometric orbit that Gaia detects at these periods,
so these candidates have stellar-mass companions unless the host is blended. m2 is a lower limit if the companion is luminous.
(The csv lists each row; we did not check each against ExoFOP notes.)

## Transit-wide-rvfit-v1 re-run (unchanged code, 14 Dec 2026 20:26-20:52 UTC)

Finished with the cache, exit 0. Counts: 84 verified, 2,153 not verified, 72 missing ephemeris or magnitude, 52 no data,
10 too few epochs, 2 no Gaia match. Grades as coded: N1 PASS (0 of 6,126 wrong-period fits verified), C2 PASS
(0 of 289), I1 PASS (155 of 186 = 0.83), D2 PASS (69 open stellar-mass), D1 FAIL (no open row passed all frozen
vetting; the four open brown-dwarf-range rows are TOI-305.01 and 7891.01 (rejected by hand check), 5946.01 (open) and
6852.01 (boundary object)). Full log:
data/transit-wide-rvfit/stepB_rerun_2026-12-14.txt.
