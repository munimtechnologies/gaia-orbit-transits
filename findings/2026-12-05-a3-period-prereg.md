# UCAC4 468-115332: 5.36 d or 3.40 d? Hand check of Gaia DR4 epochs and a pre-registered ZTF test

MV2, Munim, Inc., 5 Dec 2026 (~09:00 UTC). Made with AI agents working in his name; not checked by a human
expert. Licence: CC BY 4.0 (text), Apache-2.0 (code in runbook/a3-period-v1/).

## Why

UCAC4 468-115332 (Gaia DR3/DR4 4289848214689460736, TIC 366792984, G = 12.1) is one of MV2's claimed new eclipsing
binaries (findings/2026-11-28-ztf-ephemeris-confirm-graded.md): primary minimum BTJD 2820.4166, P = 5.358483 d from
ZTF g, confirmed out of sample in ASAS-3 (15 of 31 faint epochs in window, P = 3e-9). Gaia DR4 lists it in
`vari_eclipsing_binary` at a different period, 3.39914 d (frequency 0.29419195 c/d, TWOGAUSSIANS, primary depth
0.178 mag at phase 0.676, secondary 0.007 mag at 0.271, 58 G epochs). The step-0 grading (2026-12-04) left this
open. Two readings: (a) Gaia's 3.40 d is an alias of sparse sampling; (b) the light holds a second eclipsing
system at 3.40 d (a triple or quadruple).

## What the orbits say (ESA TAP, 5 Dec 2026)

| source | period (d) | e | K1 (km/s) |
|---|---|---|---|
| Gaia DR3 nss_two_body_orbit (SB1) | 5.35928 +/- 0.00052 | 0.410 | 68.2 |
| Gaia DR4 nss_two_body_orbit (SB1) | 5.35860 +/- 0.00047 | 0.276 | 52.2 |
| MV2 ZTF g ephemeris | 5.358483 +/- 0.00007 | - | - |
| Gaia DR4 vari_eclipsing_binary | 3.39914 | - | - |

Both Gaia velocity orbits agree with the ZTF period; only the photometric pipeline disagrees.

## Hand check of the Gaia DR4 G epochs (exploratory, done before the ZTF job)

The DR4 epoch file (60 rows, downloaded by job dr4-step0-v1 on 4 Dec 2026) has a flat baseline near G = 12.13
and only three epochs fainter than 12.17:

| Gaia time (BJD-2455197.5) | G | depth | phase at 5.358483 d (T0 = BTJD 2820.4166) | phase at 3.39914 d (Gaia's frame) |
|---|---|---|---|---|
| 1797.5814 | 12.180 | 0.05 | 0.736 | 0.696 |
| 2083.0002 | 12.248 | 0.12 | 0.001 | 0.664 |
| 2885.3053 | 12.183 | 0.05 | 0.727 | 0.696 |

At 5.358483 d the three land on the primary eclipse (phase 0.001) and twice on the secondary, which ZTF puts at
phase 0.706-0.730. At 3.39914 d all three fall near Gaia's "primary" at 0.676, and Gaia's "secondary" (0.007 mag) is
at noise level. Three points cannot pick between the two periods, so **Gaia's 3.40 d solution is most simply an
alias fitted to three faint epochs**, while both Gaia velocity orbits and the ZTF ephemeris give 5.36 d. Hand
arithmetic, not code; the job below repeats it in code.

Side note (exploratory): the two secondary-eclipse epochs sit at phase 0.736 (late 2014) and 0.727 (late 2017),
against 0.706-0.730 in ZTF (2018 onward). For e ~ 0.3-0.4 at 5.36 d, a drifting secondary phase would be apsidal
motion. Single epochs inside an eclipse of finite width cannot show this; the job prints the ZTF secondary phase
per year for a later, separate test.

## Pre-registered test (job a3-period-v1, code runbook/a3-period-v1/a3_period.py 0.1.0)

Data: ZTF public light curves from IRSA (g and r, 1.5 arcsec cone, catflags = 0), and Gaia DR4 G epochs by
DataLink. Statistic C(P): the largest share of faint epochs (m >= median + max(3 x 1.4826 MAD, 0.04 mag)) inside
any phase window of width 0.05. Null: 2,000 log-uniform trial periods in 1.5-15 d (seed 20261205), excluding
periods within 0.5% of PA, PB or their 1/3, 1/2, 2/3, 3/2, 2 and 3 multiples. Masked test: remove faint epochs within
+-0.04 orbit of the two best PA windows, then C(PB) on the rest against the same null.

Predictions (each graded per ZTF band, g and r; a prediction passes only if it holds in both bands that have >= 10
faint epochs):

| id | prediction | confidence |
|---|---|---|
| Q1 | C(PA) above the 99th percentile of the null | 90% |
| Q2 | C(PB) below the 99th percentile of the null (3.40 d is not an eclipse period in ZTF) | 85% |
| Q3 | masked C(PB) below the 99th percentile (no second eclipsing system at 3.40 d) | 85% |
| Q4 | the best scan period (0.5-20 d) is within 0.1% of PA, PA/2 or 2 PA | 80% |

Verdict rule: Q1-Q3 pass -> Gaia DR4's 3.40 d is an alias and the claim stands at 5.358483 d. Q1 passes and Q3
fails -> a candidate second eclipsing period at 3.40 d (follow up in TESS before any claim). Q1 fails -> the claim
is in doubt and is re-examined. The Gaia DR4 G result is reported but not graded (three faint epochs).

Limits: C cannot tell P from P/2 or P/3. ZTF data overlap the epochs used to find PA, so Q1 is a consistency
check, not an independent test; Q2 and Q3 are the informative ones.
