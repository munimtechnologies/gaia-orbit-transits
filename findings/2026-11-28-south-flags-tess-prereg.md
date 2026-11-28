# Blind TESS test of five southern Gaia-epoch eclipse flags (pre-registration)

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-28 ~17:40 UTC. CC BY 4.0. Made with AI agents working in his
name; no human expert has checked it. Frozen before any TESS data of these stars was looked at by anyone
working for MV2. Job: `runbook/south-flags-tess-v1/` (vpt_followup 0.1.0 at pinned commit 0d8d4c5, unchanged;
grader `south_grade.py` 0.1.0; catalogue scan `eba_scan.py` 0.3.0).

## Where the stars come from

The pre-registered blind search `g8-dr3-sb1-v1` (findings/2026-11-26-g8-dr3-sb1-results.md) flagged 111 Gaia DR3
single-lined binaries (0.4-15 d) whose own Gaia G-band epochs dip at Gaia's predicted conjunctions and which Gaia's
eclipsing-binary tables do not contain. The deep flags (> 0.10 mag) and the shallow northern G >= 12 flags have
been vetted (findings/2026-11-26-candidate-vet-v2-graded.md, findings/2026-11-28-ztf-shallow-flags-graded.md).
This run vetted the remaining shallow (< 0.10 mag) flags with no Gaia variability class, by 10-catalogue VizieR
cones (TESS Ten Thousand tables 2-4, ASAS-SN, IJspeert et al. 2024, GCVS/NSV, Prsa et al. 2022, IJspeert et al.
2021, VSX, ATLAS, ZTF, ASAS-3) and SIMBAD, on 28 Nov 2026:

| Gaia DR3 | G | P (d) | result of the vetting |
|---|---|---|---|
| 430669156898315392 | 11.80 | 2.6137 | in IJspeert et al. 2024 eclipsing list (TIC 284210588): NOT NEW |
| 5607967248251092352 | 12.21 | 3.9911 | in IJspeert et al. 2024 eclipsing list (TIC 63665158): NOT NEW |
| 6724645379272706944 | 11.00 | 6.4273 | in IJspeert et al. 2024 eclipsing list (TIC 337882244): NOT NEW |
| 6149942887797746560 | 10.96 | 6.1061 | VSX ROT, 3.03679 d (about half the orbit): not pursued |
| 5890772462234597504 = UCAC4 153-142748 | 12.09 | 6.0379 | listed nowhere (VSX: Gaia 'VAR', spurious 0.035 d) |
| 5893422117806670464 = UCAC4 174-122012 | 12.68 | 7.3398 | listed nowhere (VSX: Gaia 'VAR', spurious 0.025 d) |
| 5891565832921994240 = UCAC4 162-129072 | 12.67 | 5.4021 | listed nowhere (VSX: Gaia 'VAR', spurious 0.062 d) |
| 5861723983501597952 (TIC 460592501) | 12.37 | 6.4914 | TESS Ten Thousand table 2 only (unvetted machine flag) |
| 5788341516611358720 (TIC 357160160) | 12.22 | 7.8360 | TESS Ten Thousand table 2 only (unvetted machine flag) |

SIMBAD has only the two Gaia DR3 references for each of the three unlisted stars, and a web search for their
UCAC4 and TIC names returned nothing. All five are south of Dec -55, out of ZTF's reach and too faint for a useful
ASAS-3 test of a < 0.1 mag eclipse, but in 6-7 TESS sectors each (TESScut: 11, 38, 64/65, 99-102; the last
star 11, 12, 38, 39, 65, 66, 93).

## Frozen predictions (Gaia DR3 orbit only; BTJD = BJD - 2457000)

Primary conjunction = the visible star behind its companion (true anomaly 90 deg - omega); secondary at
270 deg - omega. Values computed by hand from the Gaia DR3 SB1 elements (VizieR I/357/tbosb1); `south_grade.py`
recomputes them exactly and the grading uses its values (hand mismatches > 0.0005 d are listed).

| star | TIC | P (d) | e_P (d) | e | omega (deg) | primary conj (BTJD) | secondary, phase after primary |
|---|---|---|---|---|---|---|---|
| UCAC4 153-142748 | 263425251 | 6.03788306 | 0.00072 | 0.158 | 327.1 | 392.8831 | 0.5845 |
| UCAC4 174-122012 | 191562862 | 7.33982423 | 0.00279 | 0.120 | 324.5 | 388.7292 | 0.5623 |
| UCAC4 162-129072 | 292169722 | 5.40209195 | 0.00243 | 0.319 | 309.6 | 388.5621 | 0.6328 |
| Gaia DR3 5861723983501597952 | 460592501 | 6.49143396 | 0.00047 | 0.216 | 163.2 | 389.1258 | 0.3691 |
| Gaia DR3 5788341516611358720 | 357160160 | 7.83598041 | 0.00146 | 0.116 | 171.8 | 385.9355 | 0.4272 |

The first three are graded; the two machine-flagged stars are exploratory (reported, not graded, since a machine
flag already exists). Controls: BN Scl and HD 157949 (catalogued eclipsing binaries), as in earlier jobs.

## What we saw in the Gaia epochs before freezing (stated so the test is read correctly)

These come from the same Gaia data that produced the flags, so they are not evidence for the test:
UCAC4 153-142748 dips 0.09-0.10 mag at two separate conjunctions (Gaia time 1923.66-1923.73 and 2002.16) and
nowhere else in 53 epochs. UCAC4 174-122012 has two ~0.1 mag dips near the primary conjunction and two ~0.04 mag
dips at phase 0.553-0.555, close to Gaia's predicted secondary (0.562). UCAC4 162-129072's deepest point
(0.27 mag, Gaia time 1924.16) lies at phase ~0.59, nearer Gaia's secondary (0.633) than its primary, so its
deeper eclipse may be the one at the secondary conjunction. Gaia DR3 5861723983501597952 is noisy (rms ~0.02
mag) with ~0.05 mag points near the primary and one at phase ~0.36 (secondary 0.369).
Gaia DR3 5788341516611358720's 0.04-0.05 mag dips drift from phase -0.066 to -0.011 over 92 orbits, which
suggests a period about 0.06% longer than Gaia's (within ~3 Gaia sigma).

## Tests (per graded star)

- **T1 (detection at Gaia's period).** vpt_followup label SURVIVES, EB_LIKE or SURVIVES_OTHER_P with
  period_factor 1 and |P_tess - P_gaia| / P_gaia <= 0.001 (Gaia's quoted errors are 0.01-0.04%; TESS period
  aliases from the multi-year gaps lie >= 0.2% away).
- **T2 (timing, carried back with the TESS period).** k = round((t0_tess - t_conj) / P_tess),
  offset = t0_tess - t_conj - k P_tess wrapped to (-P/2, P/2]. Pass if |offset| <= 0.06 of an orbit (3 x the
  0.02-orbit scatter of Gaia DR3 conjunctions found in earlier tests) from Gaia's primary OR secondary
  conjunction. Both are allowed because which eclipse is deeper is not known in advance (see UCAC4
  162-129072); the two windows cover 24% of phase, so T2 alone has a 24% chance of passing by accident.
  T1 is the strong test: a random period would match Gaia's to 0.1% very rarely.
- **CONFIRMED** = T1 and T2 and the job grade CONTROLS_PASS. T1 only = "eclipsing at Gaia's period, off
  Gaia's timing". NOT_DETECTED or a period mismatch = failure for that star. NO_TESS or ERROR = untested.
- vpt_followup's own `gaia_offset_d` (carried forward with Gaia's period, whose error grows to 0.1-0.5 d over
  the ~150-600 orbits to TESS) is reported but not graded.
- Reported, not graded: depths, secondary depth at phase 0.5, odd/even, per-sector detections, and whether
  the deeper TESS eclipse sits at the primary or secondary conjunction (a check of which star dominates the light).

## Known limits, stated before the run

vpt_followup's boxes stop at 6 h and its detrending window is 0.75 d. Expected eclipse lengths are about 6 h
(UCAC4 153-142748) and 7-9 h for the two large (TIC radius ~2.4-2.5 Rsun) A/F stars, so depths will be biased low
for those; a NOT_DETECTED for them will be re-examined with a longer-duration search and that re-examination
labelled post hoc. Sectors 99-102 (2026) may not yet have pipeline light curves. `eba_scan.py` 0.3.0 searches every
text file of the Eclipses by Appointment catalogue at its HEAD commit and the IJspeert et al. (2024) table for the
five stars' TIC and Gaia ids, with five positive controls.
