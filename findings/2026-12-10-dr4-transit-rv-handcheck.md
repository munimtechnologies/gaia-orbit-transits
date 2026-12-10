# Hand check of the in-phase stellar companions from dr4-transit-rv-v7 against Binnenfeld et al. 2026

Date: 2026-12-10. Exploratory (not a frozen test). Made with AI agents working in MV2's name; no human expert has
checked it. Licence CC BY 4.0.

`data/dr4-transit-rv/` (graded 9 Dec) fitted Gaia DR4 epoch velocities at Gaia's own transit ephemeris for all 1,007
Gaia DR4 photometric transit candidates. It left a hand check owed on the candidates whose velocity curve is in phase
with the transit and implies a stellar-mass companion although Gaia's pipeline published no orbit (n_pipeline_orbits
= 0), plus a few related rows. We searched the full HTML of Binnenfeld et al. 2026 (arXiv:2612.03385, Gaia DR4 transit
candidates paper), including its appendix tables, for each Gaia DR4 source_id.

| Gaia DR4 source_id | our fit (in phase) | Binnenfeld et al. 2026 |
|---|---|---|
| 232046298349596544 | 135 MJup, P 3.21 d | Table 3 row 19, excluded, "Gaia RVs" |
| 465412654879393280 | 93 MJup, P 2.70 d | Table 3 row 34, excluded, "Gaia RVs" |
| 1826254664498746624 | 155 MJup, P 5.43 d | Table 3 row 62, excluded, "Gaia RVs" |
| 5391265502266355328 | 129 MJup, P 9.70 d | Table 3 row 77, excluded, "Gaia RVs" |
| 2949307897034579072 | 131 MJup, P 3.48 d | Table 2, TOI-2757 (flagged by them as non-planetary from Gaia RVs) |
| 5735158757648658048 | 137 MJup, P 2.34 d | Table 2, TOI-572 |
| 2045757832953814912 | 137 MJup, P 11.84 d | not found in the part of the text searched (characters 100,000 onward) |
| 2060397177435091584 | 239 MJup, P 3.03 d | not found in the part of the text searched (characters 100,000 onward) |
| 5595993948897473280 | 74 MJup | Table 2, TOI-2836 (our 2 Dec control) |
| 2881784280929695360 | 26.5 MJup | Table 2, KELT-1 (known brown dwarf, recovered) |
| 4006365456717537024 | 150 MJup | Table 2, TIC-138906428 |

**Conclusion.** The Gaia team's own transit paper already used the same epoch velocities to reject most of these
candidates as stellar binaries. A "census" article built on our 9 Dec transit-candidate run would mostly repeat that
work, so we drop it. What is not in their paper, and what we pursue instead, is a search of TESS candidates that Gaia's
photometry did not detect: `findings/2026-12-10-toi-blind-rvfit-prereg.md`. The two source_ids not found are left for
a check of the first part of the paper's text.
