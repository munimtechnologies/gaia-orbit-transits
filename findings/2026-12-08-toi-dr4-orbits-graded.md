# TOI x Gaia DR4 velocity orbits: graded (8 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name; not checked by a human expert. CC BY 4.0.

Pre-registration: findings/2026-12-02-toi-dr4-orbits-prereg.md (frozen 2 Dec 2026 ~19:30 UTC, code
toi_dr4_orbits.py 0.1.0). Transport deviation: findings/2026-12-08-toi-dr4-transport-v7.md. Run: compete job
toi-dr4-orbits-v7, 8 Dec 2026 06:48-07:05 UTC, tests passed, exit 0. Outputs: data/toi-dr4-orbits/.

## Census

- 8,175 TOIs (NASA Exoplanet Archive `toi` table, 8 Dec 2026).
- 628 TOI-orbit pairs within 5 arcsec (Gaia DR4 nss_two_body_orbit rows with a velocity semi-amplitude).
- 393 period matches (TOI period / orbit period within 0.1% of 1, 2 or 1/2): 365 stellar companions, 24 brown-dwarf
  mass (13-80 MJup), 4 planet mass, all with sin i = 1 and the frozen host-mass rule.
- Shuffle null: 1.5 chance matches expected (1,000 shuffles), against 393 observed.
- Dispositions of the 393: 128 FP, 15 CP/KP, 250 open (PC, APC or blank).

## Grades (frozen thresholds)

| | Prediction | Result | Verdict |
|---|---|---|---|
| P2 | >= 70% of open period-matched TOIs have a companion >= 80 MJup | 235 of 250 (94%) | PASS |
| P3 | >= 1 open period-matched TOI besides TOI-2836 has a 13-80 MJup companion | 13 | PASS |
| P4 | shuffle null < 1% of observed | 1.5 vs 393 (0.4%) | PASS |
| P5 | >= 80% of CP/KP controls with an archive mass agree within 3 sigma (needs >= 3) | 4 of 4 | PASS |

P5 controls: TOI-5882 b 20.8 +/- 2.7 MJup (archive 22.0), KELT-1 b 31.6 +/- 3.7 (27.2), HIP 65 A b 3.15 +/- 0.45
(3.21), WASP-18 b 11.7 +/- 1.2 (10.2). Gaia DR4's own velocities recover a 3-Jupiter-mass hot Jupiter (HIP 65 A b).

## The 15 open TOIs with a sub-stellar companion (Gaia DR4 alone)

Mass = Gaia DR4 K, P, e with sin i = 1 and host mass 10^(logg - 4.438) R^2 from the TOI table (frozen rule; it
ignores host-mass errors). "conj" = Gaia conjunction minus TESS transit, in orbits. Literature status from web and
arXiv searches on 8 Dec 2026 (see below).

| TOI | TIC | Gaia DR4 source_id | P (d) | K (km/s) | M2 (MJup) | conj | Literature |
|---|---|---|---|---|---|---|---|
| 4775.01 | 412521892 | 5619470446285405312 | 2.4732 | 4.36 +/- 0.56 | 36.6 +/- 4.8 | +0.009 | none found |
| 2817.01 | 285526706 | 5533960327479902976 | 6.2804 | 7.35 +/- 0.82 | 71.8 +/- 8.3 | +0.047 | none found |
| 6285.01 | 308778563 | 407026701955865344 | 6.8581 | 6.00 +/- 0.30 | 70.8 +/- 3.6 | -0.037 | 2024 thesis (Zenodo 10498565): 87 MJup around a 1.81 Msun A star |
| 2533.01 | 418012030 | 1259922196651254272 | 6.6858 | 7.39 +/- 0.60 | 77.0 +/- 6.5 | +0.010 | published BD, 72 +/- 3 MJup (Schmidt et al. 2023, arXiv:2310.07936) |
| 2521.01 | 72556406 | 3005862518856922752 | 5.5631 | 8.49 +/- 0.47 | 65.1 +/- 3.8 | +0.011 | published, 77.5 +/- 3.3 MJup (Lin et al. 2023, arXiv:2210.13939) |
| 852.01 | 29918916 | 2477737362860954752 | 4.9433 | 5.70 +/- 0.60 | 48.1 +/- 5.3 | -0.061 | published BD (Carmichael et al. 2021, arXiv:2009.13515) |
| 6218.01 | 202283090 | 392652614647892736 | 5.1570 | 9.40 +/- 0.76 | 65.2 +/- 5.6 | -0.068 | none found |
| 1818.01 | 330799746 | 1516635729123165184 | 5.5115 | 5.16 +/- 0.63 | 50.8 +/- 6.4 | +0.077 | none found (exoplanet.eu lists a candidate, no mass) |
| 6117.01 | 436508469 | 2838654459861938944 | 9.8663 | 6.11 +/- 0.62 | 74.6 +/- 8.0 | +0.071 | none found |
| 299.01 | 156075294 | 4975111792941945728 | 5.7217 | 6.55 +/- 0.94 | 53.9 +/- 8.0 | -0.075 | none found |
| 6974.01 | 348684814 | 5733885317024700928 | 7.7518 | 5.82 +/- 0.67 | 59.2 +/- 7.0 | -0.056 | none found |
| 6887.01 | 39174810 | 1532796827769047936 | 6.5883 | 6.61 +/- 0.82 | 67.8 +/- 8.7 | +0.251 | none found |
| 1139.01 | 202563254 | 2054104156982151936 | 4.4781 | 5.68 +/- 0.43 | 63.4 +/- 4.9 | +0.438 | none found |
| 1719.01 | 293617835 | 1036060018624478464 | 2.7553 | 0.69 +/- 0.11 | 5.1 +/- 0.8 | -0.009 | none found (SB1ScanAngleK1 solution) |
| 138.01 | 277683130 | 6409051049221805952 | 6.1983 | 1.11 +/- 0.17 | 9.8 +/- 1.5 | +0.070 | none found (SB1ScanAngleK1 solution) |

Notes:
- Published systems agree where the host mass is sound: TOI-2533 (77.0 vs 72 +/- 3) and TOI-852. For TOI-2521 the
  frozen host-mass rule gives 0.76 Msun for a G subgiant; a host near 1.05 Msun would raise 65 MJup to about 80.
  The same scaling takes TOI-6285 to about 86 MJup with the thesis' 1.81 Msun host. Host masses are the weakest
  input here.
- TOI-2836.01 (our 4 Dec result) is a period match with M2 = 84.5 +/- 7.1 MJup under the frozen host-mass rule
  (host 1.49 Msun from logg and radius), so it is classed "star" here; with the TIC host mass (1.32 Msun) it is
  about 77 MJup. It sits on the hydrogen-burning limit either way.
- In Gaia DR4's exoplanet candidate table (gaiadr4.gaia_exoplanet_candidates), only TOI-2533 (Gaia-TROI-00579,
  "REVIEW") and TOI-2836 (Gaia-TROI-00763, "REJECTED") appear, both as Gaia photometric transit candidates. None of
  these 15 velocity-orbit matches is listed there.
- TOI-4775.01 (found in the QLP faint-star search, sectors 7 and 34): ExoFOP lists 14 TRES spectra taken Jan-Mar
  2022 with no published velocities, SOAR speckle with no companion to 6.5 mag at 1 arcsec, and a TIC contamination
  ratio of 0.37. Gaia's velocity orbit belongs to the target star itself, so the transit is on this star. A 37 MJup
  companion on a 2.47-day orbit around an F star would sit in the emptiest part of the brown-dwarf desert.
- TOI-1719.01 and TOI-138.01 have planet-mass K from the special SB1ScanAngleK1 model at 0.7-1.1 km/s; treat them as
  the least secure.

## Follow-up rule (frozen) and what is next

The pre-registration requires, for every open 13-80 MJup TOI with |conj| <= 0.05 orbits (TOI-4775, 2817, 6285, 2533,
2521), the fixed-ephemeris epoch-velocity check used for TOI-2836 before anything is called a new transiting brown
dwarf. That check is pre-registered today (findings/2026-12-08-toi-bd-rvfit-prereg.md) and filed as compete job
toi-bd-rvfit-v1; it fits all 15 for completeness. Nothing goes to TFOP before that check and a human-checked
summary exist (and MV2 has no ExoFOP login yet).

## Deviation found while grading: 798 orbits not searched

The transport check reported complete = false: 633,340 rows fetched against a server count of 634,138. By hand on
8 Dec: all 192 slices returned; the shortfall is 798 nss_two_body_orbit rows (0.13%) whose source_id has no row in
gaiadr4.gaia_source, so the frozen JOIN that supplies positions drops them (example slice 162: 13,264 orbit rows,
13,255 after the join; the 9 missing are all SB1). At the observed rate (628 pairs per 633,340 orbits) about 0.8 TOI
pairs are expected among them. Grades are unaffected.

## Searches for prior work (8 Dec 2026)

- arXiv: Gaia DR4 single-lined binaries (arXiv:2612.07386), full text: no mention of TESS, TOIs or transiting
  companions; its appendix E.1 cites a separate DR4 exoplanet candidate catalogue (36 new SB1 systems).
- arXiv: Gaia DR4 brown-dwarf desert (arXiv:2612.06171): astrometric orbits, mostly 300-3000 d; no TOI cross-match
  in the abstract.
- arXiv: Gaia DR4 transit candidates (arXiv:2612.03385): Gaia photometry, not velocity orbits.
- Closest earlier work: Schmidt et al. 2023 (arXiv:2310.07936) cross-matched Gaia DR3 SB1 orbits with TOIs and
  found TOI-2533 b. This is the DR4 version of that search (634,138 DR4 orbits with a velocity semi-amplitude).
- Web searches for each TOI number above; Gaia archive table gaiadr4.gaia_exoplanet_candidates.
