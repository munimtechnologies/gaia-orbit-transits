# Code re-grade agrees: NEOWISE test of TYC 7628-1267-1 (2026-11-29)

MV2, Munim, Inc. Made with AI agents working in MV2's name; not checked by a human expert. Licence: CC BY 4.0.

Compete job tyc7628-neowise-v1 (tyc7628_grade.py 0.1.0 with neowise_grade.py 0.1.0; Blade, finished
2026-11-29 03:30 UTC, 544 s, peak memory 0.02 GB, unit tests passed) re-graded the pre-registered NEOWISE test
(findings/2026-11-29-tyc7628-neowise-prereg.md and amendment 1) from a fresh IRSA download. Every binding
verdict matches the hand grade in findings/2026-11-29-tyc7628-neowise-graded.md:

| star | good exposures | median W1 | faint n | in window k | p (binomial) | code verdict | hand verdict |
|---|---|---|---|---|---|---|---|
| TYC 7628-1267-1 (TESS target) | 293 of 482 | 9.639 | 24 | 1 | 0.773 | FAIL | FAIL |
| TYC 7628-1335-1 (neighbour) | 294 of 481 | 10.071 | 5 | 0 | 1.0 | FAIL | FAIL |
| HD 50236 (neighbour) | 289 of 483 | 10.238 | 7 | 1 | 0.352 | INCONCLUSIVE | FAIL or INCONCLUSIVE |

Joint verdict: NEITHER_TARGET_FAILS (code) = NEITHER_TARGET_FAILS (hand). The secondary-window and Gaia-timing
variants (reported only) also find no excess for any of the three stars. The registered joint outcome (neither
star CONFIRMED and the target FAILs, so the target hypothesis is disfavoured) is reproduced, and the withdrawal
of TYC 7628-1267-1 as an eclipsing-binary candidate stands; the TESS "dip" is most likely a red-noise peak
(S/N 203 against a null maximum of 100).

Code output: out/tyc7628_neowise_grade.json of the job (not reproduced here; the job is re-runnable from
runbook/tyc7628-neowise-v1/job.json).
