# Pre-registration: every TESS Object of Interest with a Gaia DR4 spectroscopic orbit, weighed (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2 Dec 2026 ~19:30 UTC, before the job below has run.
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0; code Apache-2.0.
Code: toi_dr4_orbits.py 0.1.0 + test_toi_dr4_orbits.py; job: runbook/toi-dr4-orbits-v1/job.json.

## Question
Gaia DR4 (2 Dec 2026) gives spectroscopic orbits for far more stars than DR3. For how many TESS planet
candidates does Gaia DR4 already hold a velocity orbit at the transit period, and what do those orbits say the
transiting bodies weigh? The wow, if it works: a release-week catalogue of TESS candidates that Gaia turns into
brown dwarfs and stars, with new transiting brown dwarfs among them, from one public dataset.

## What we have already seen (so the predictions are not blind to it)
- The 81 overlaps of gaiadr4.vari_planetary_transit with gaiadr4.nss_two_body_orbit (v0.119.0): 24 period
  matches, 21 with K > 10 km/s, plus WASP-18 b, KELT-1 b and TOI-2836.01 (findings/2026-12-02-toi2836-*.md).
- Nothing else of the TOI x DR4 orbit join.

## Frozen rules
1. TOIs: every row of the NASA Exoplanet Archive `toi` table (fallback: ExoFOP TOI CSV).
2. Gaia: every gaiadr4.nss_two_body_orbit row with a primary semi-amplitude, for Gaia sources within 5 arcsec
   of the TOI position (ARI Heidelberg TAP, uploaded TOI list; fallback: one cone per TOI).
3. Period match: TOI period / orbit period within 0.1% of 1, 2 or 1/2.
4. Companion mass: sin i = 1, the orbit's own K, P and e, host mass = 10^(log g - 4.438) R^2 (TOI table;
   1.0 Msun when missing, flagged). Classes: < 13 MJup planet-mass, 13-80 brown dwarf, >= 80 star.
5. Null: TOI periods shuffled among all TOI-orbit pairs, 1000 times (seed 20261202); mean chance matches.
6. Controls: TFOPWG CP/KP matches whose TIC has a NASA Exoplanet Archive (pscomppars) mass at a period within 1%.
7. For 1:1 matches, Gaia's conjunction is compared with the TESS transit (reported, not graded).

## Predictions (graded by the code, thresholds frozen)
- P2: among period-matched TOIs still open (TFOPWG PC, APC or blank), >= 70% have a companion >= 80 MJup.
- P3: at least one open period-matched TOI other than TOI-2836 has a companion of 13-80 MJup.
- P4: the shuffle null expects fewer than 1% as many period matches as observed.
- P5: of the CP/KP controls, >= 80% agree with the archive mass within 3 sigma (needs >= 3 controls; else not gradable).
Not predicted: the total number of matches (reported as a census).

## What would follow
Every open TOI with a 13-80 MJup companion and a conjunction within 0.05 orbits of the TESS transit gets the
fixed-ephemeris epoch-velocity check used for TOI-2836 (toi2836_rvfit.py) before anything is called a new
transiting brown dwarf. Nothing is reported to TFOP until that check and a human-checked summary exist.
