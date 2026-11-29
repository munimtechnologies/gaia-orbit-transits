# Southern NEOWISE time-split test - Amendment 2 (frozen stage-1 ephemerides)

Written 2026-11-29 ~13:10 UTC from the stage-1 (training, MJD < 58600) rows ONLY, before any stage-2
(MJD >= 58600) row of any star was fetched. MV2, Munim, Inc.; AI agents working in his name; CC BY 4.0.
Rules: findings/2026-11-29-south-neowise-split-prereg.md with Amendment 1 cuts. Graded by hand; the code
job south-neowise-split-v1 repeats stage 1 on a fine grid (non-binding) and stage 2 with the values below.

Exploratory stars D and E were not fetched in this run (time); they stay ungraded.

## Training baselines (Amendment 1 cuts)

| star | nb used | good rows | m0 (W1) | MAD | s = 1.4826 MAD | T = max(2.5 s, 0.04) | faint if W1 >= |
|---|---|---|---|---|---|---|---|
| A UCAC4 153-142748 | 2 | 72 of 88 | 10.514 | 0.0205 | 0.0304 | 0.076 | 10.590 |
| B UCAC4 174-122012 | 1 | 125 of 157 | 11.193 | 0.017 | 0.0252 | 0.063 | 11.256 |
| C UCAC4 162-129072 | 1 | 111 of 169 | 10.967 | 0.018 | 0.0267 | 0.0667 | 11.034 |

## Training events (faintest exposure of each event; phase on the Gaia DR3 ephemerides of the prereg)

A (2 events): 56705.81359 (10.608) phase 0.2897; 57967.90414 (10.595) phase 0.3183. Neither is near
Gaia's conjunctions (0 and 0.5845).

B (7 events, 6 visits): 56705.61520 (11.267) -0.0014; 57245.52556 (11.290) 0.5576; 57605.15275 (11.268)
0.5543; 57799.15395 (11.278) -0.0144; 57964.82792 (11.270) 0.5576; 57967.83945 (11.260) -0.0321;
58166.10638 (11.285) -0.0197. Every training event lies at Gaia's primary or secondary conjunction
(predicted secondary 0.5623); in the 2017 visit the secondary and then the primary are both seen, 3.0 d apart.

C (7 events, 6 visits): 56885.82736 (11.149) 0.0296; 57069.61090 (11.042) 0.0504; 57604.03854 (11.099)
-0.0199; 57964.23809 (11.096) 0.6579; 57967.05327 (11.052) 0.1791; 57967.57701 (11.068; its twin frame,
dropped by the cuts for a 'g' flag, reads 10.945) 0.2760; 58165.25601 (11.175, deepest; two consecutive
faint exposures) -0.1309 (= 0.8691).

## Stage-1 fits (rule: most events within +/- 0.02 of the primary or of a secondary at Gaia's phase
+/- 0.03; P within Gaia +/- 10 e_P; ties -> period closest to Gaia's; remaining T ties -> midpoint;
remaining assignment ties -> primary)

| star | matched | P (d) | T primary (BTJD) | secondary phase | note |
|---|---|---|---|---|---|
| A | 2 of 2 | 6.03788306 (Gaia) | 394.7187 | 0.5845 (Gaia) | both events put at "primary" 0.304 orbit AFTER Gaia's conjunction: the literal rule allows it (T was not bounded), but it is not Gaia's ephemeris. Graded as written; a CONFIRMED for A would not confirm Gaia's orbit. |
| B | 7 of 7 | 7.33982423 (Gaia) | 388.6061 | 0.5733 | T = Gaia's conjunction - 0.0168 orbit (midpoint of the allowed range); secondary = mean of the three secondary events |
| C | 4 of 7 | 5.40044161 (Gaia x (1 - 3.055e-4), -0.68 e_P) | 388.6289 | 0.6628 | matched 56885.83, 57069.61, 57604.04 (primary) and 57964.24 (secondary); the deepest event 58165.26 is NOT matched (phase 0.90 on this ephemeris). Hand search; another 4-event solution may exist (the code job reports it, non-binding). |

Hand search notes for C: within +/- 10 e_P the best solutions that include the deepest event match 3 events
(e.g. P ~ 5.3785, with 57604.04 and 57964.24 as secondaries); the 4-event solution above is the closest to
Gaia's period. If Gaia's period error is ~10x too small (as for TYC 1316-1554-1), the true period may lie
outside the searched range; stage 2 decides.

## Stage-2 windows (frozen)

Phase d = ((MJD - 56999.5 - T)/P) wrapped to (-0.5, 0.5]. In window if |d| <= 0.04 or |d - phi_sec| <= 0.04.
Null fraction 0.16. Verdicts as in the pre-registration (CONFIRMED p <= 1e-3 with in-window events from >= 3
visits; FAIL n >= 4 and k/n <= 0.32; else INCONCLUSIVE).

Expected drift of these ephemerides over the test span (~150-420 orbits past the last training event) is not
known from a formal fit; the +/- 0.04 window is the pre-registered allowance.
