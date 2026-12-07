# UCAC4 468-115332 in TESS: no second eclipsing system, and the eclipses side with Gaia DR3's orbit shape (graded)

MV2, Munim, Inc., 7 Dec 2026 (~09:00 UTC). Made with AI agents working in his name; not checked by a human expert.
Licence: CC BY 4.0 (text, data), Apache-2.0 (code).

Pre-registration: findings/2026-12-05-a3-tess-prereg.md (frozen 5 Dec 2026 ~15:00 UTC, before any TESS data of this
star were downloaded). Code: runbook/a3-tess-v1/a3_tess.py 0.1.0 and test_a3_tess.py, fetched unchanged by
runbook/a3-tess-v2/fetch_frozen_flat.py (v2 changed only the job's memory request, from 2 GB to 1 GB, after v1
waited 37 h in the queue). Run: compete job a3-tess-v2, Blade, 7 Dec 2026 05:38-05:43 UTC; all 13 synthetic-data
tests passed first.
Outputs: data/a3-tess/a3_tess.json, data/a3-tess/lc_s54.csv, data/a3-tess/lc_s81.csv.

## Grades

| id | prediction (confidence) | result | grade |
|---|---|---|---|
| R1 | primary dip at the ZTF ephemeris in both sectors, S/N >= 7, centre within 0.01 (90%) | sector 81 (2024): depth 1.86%, S/N 189, centre -0.0028; sector 54 (2022): depth 0.086%, S/N 6.9, centre +0.0011 | **FAIL** (sector 54 S/N 6.9 < 7) |
| R2 | no eclipse signal at Gaia DR4's 3.39914 d after masking the 5.36 d eclipses (85%) | z = 7.12; null median 6.70, 99th percentile 13.70 (1,000 trial periods); a 1% injected dip gives z = 165 (power check passes) | **PASS** |
| R3 | secondary phase in the ZTF range 0.70-0.74 and nearer the Gaia DR3 prediction than the DR4 one (75%) | dphi = 0.71704 +/- 0.00018; DR3 predicts 0.7100 +/- 0.0276 (z = 0.26), DR4 predicts 0.6179 +/- 0.0419 (z = 2.37) | **PASS** |
| R4 | secondary phase 2024 minus 2022 within 3 sigma of zero (85%) | 0.0253 +/- 0.0121 (2.1 sigma) | PASS, but weak (see below) |

The weighted secondary phase in R3 is in practice the sector 81 value (0.71705 +/- 0.00018); sector 54 adds almost no
weight.

## What it means

1. **No second eclipsing system at 3.40 d** down to dips far shallower than Gaia's listing. Gaia DR4's eclipse
   pipeline gives a 0.178 mag primary at 3.39914 d; diluted as the 5.36 d eclipses are in this aperture, it would
   stand out like the injected 1% dip (z = 165), and nothing is there (z = 7.1, 46% of random periods score higher).
   Together with the graded ZTF test (all 11 faint ZTF g epochs in one 5.36 d eclipse window), Gaia DR4's 3.40 d
   eclipse period for this star is an alias.
2. **The eclipses favour Gaia DR3's orbit shape.** The secondary eclipse sits at phase 0.71705, which for an edge-on
   orbit fixes e cos(omega). Gaia DR3's velocity orbit (e = 0.410, omega = 37.0 deg; e cos omega = 0.328) predicts
   0.711; Gaia DR4's (e = 0.276, omega = 46.8 deg; e cos omega = 0.189) predicts 0.622. The measured phase is 0.26
   sigma from DR3 and 2.37 sigma from DR4 (sigmas are Gaia's stated errors propagated by Monte Carlo). Exploratory,
   not graded: with e sin(omega) = 0.071 from the ratio of eclipse widths (a rough estimate from Gaussian dips), the
   sector 81 eclipses give e cos(omega) = 0.347, e = 0.354, omega = 11.6 deg.
3. **One star cannot judge a catalogue.** Whether DR4's spectroscopic eccentricities are biased in general is a
   population question; it is now pre-registered as its own test (findings/2026-12-07-dr4-ecc-eclipse-prereg.md).

## Why sector 54 failed (explanation found after grading; not part of the frozen test)

The 2022 light curve shows no 2% primary eclipse anywhere: the two predicted primaries that fall in good data
(BTJD 2772.19 and 2788.27) are flat to about 0.1%, and the fit finds only a 0.086% dip at the right phase. The star
did not stop eclipsing: ZTF g caught it in primary eclipse on BTJD 2723.92 (June 2022, 0.12 mag below its median,
phase 0.992) and 2825.75 (September 2022, 0.24 mag, phase 0.996), bracketing sector 54 (BTJD 2769.9-2796.1).

The likely cause is the frozen aperture rule. It centres on the brightest pixel within 2 pixels of the cutout centre.
Gaia DR3 4289836394939449344 (G = 10.34, about 5 times brighter than the target in G) lies 71 arcsec (3.4 TESS
pixels) away, so the brightest pixel in the search box was its corner, (9, 5), in both sectors. The target's own
pixel is 2 pixels from that corner and enters the aperture only if it is above 20% of the peak: the aperture had 16
pixels in sector 81 and 13 in sector 54. In sector 54 the target was most likely left out, so only the wings of its
image were measured. The sector 54 secondary fit sits at the widest width allowed (0.0375 in phase), which is a broad
trend feature, not an eclipse; that is why R4 "passes" with a 0.012 error and says little about apsidal motion.
A pixel-level check (per-pixel eclipse depth in both sectors) would confirm this; it has not been run.

## Limits

TESS pixels are 21 arcsec and the aperture mixes the target with a brighter neighbour, so depths are diluted;
eclipse timing is not affected. The Gaussian dip is not a physical eclipse model; centres are reliable for symmetric
eclipses, widths only roughly. The R3 comparison assumes an edge-on orbit (the inclination effect on the secondary
phase is small for an eclipsing system) and uses Gaia's errors without the e-omega correlation. Sector 54 does not
test R1 or R4 in any useful way. Made with AI agents working in MV2's name; no human expert has checked it.
