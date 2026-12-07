# UCAC4 468-115332: ZTF says 5.36 d, and Gaia DR4's 3.40 d eclipse period is an alias (graded)

MV2, Munim, Inc., 7 Dec 2026 (~04:30 UTC). Made with AI agents working in his name; not checked by a human expert.
Licence: CC BY 4.0 (text), Apache-2.0 (code in runbook/a3-period-v2/).

Pre-registration: findings/2026-12-05-a3-period-prereg.md (frozen 5 Dec 2026 ~09:00 UTC, before any data were
downloaded). Code: runbook/a3-period-v2/a3_period.py 0.1.0, unchanged from v1 (only the unit test was corrected,
see findings/2026-12-06-dr4-jobs-transport-v4.md). Run: compete job a3-period-v2, Blade, 7 Dec 2026 02:11-02:54 UTC.
Outputs: data/a3-period/a3_period.json, data/a3-period/ztf_g.csv.

## Data that came back

| source | epochs | faint epochs | note |
|---|---|---|---|
| ZTF g (IRSA, catflags = 0, two object ids) | 404 of 520 | 11 | median 12.533, robust sigma 0.021, faint threshold 0.063 mag |
| ZTF r | 0 | - | IRSA returned no r-band rows for this position; not graded |
| Gaia DR4 G epochs (DataLink) | - | - | ESA data server answered HTTP 503 throughout; reported, never graded (as frozen) |

By the frozen rule a prediction is graded in every band with at least 10 faint epochs, so only ZTF g is graded.

## Grades (ZTF g; null 99th percentile of C = 0.364, median 0.182, from 2,000 trial periods)

| id | prediction | result | grade |
|---|---|---|---|
| Q1 | C(PA = 5.358483 d) above null p99 | C = 1.000 (11 of 11 faint epochs in one 0.05 window), percentile 100 | PASS |
| Q2 | C(PB = 3.39914 d) below null p99 | C = 0.273, percentile 77.2 | PASS |
| Q3 | masked C(PB) below null p99 | 0 faint epochs left after masking the PA window, C = 0 | PASS (no power, see below) |
| Q4 | best scan period within 0.1% of PA, PA/2 or 2 PA | best of 107,746 trial frequencies: 5.358402 d (0.0015% from PA); next 2.679294 d = PA/2 | PASS |

**Verdict (frozen rule: Q1-Q3 pass): Gaia DR4's 3.40 d eclipsing-binary period for this star is an alias, and
MV2's claim stands at P = 5.358483 d.** All four predictions held.

## What Q3 can and cannot say

Every faint ZTF epoch lies inside the single 5.36 d eclipse window, so after masking nothing is left to fold at
3.40 d. Q3 therefore passes trivially. An exploratory reading (not pre-registered): Gaia's 3.40 d listing has a
primary depth of 0.178 mag, almost three times the ZTF faint threshold. An eclipse that deep and covering even 2% of a
3.40 d orbit would, with 404 epochs spread over many cycles at an incommensurate period, be expected to contain about
8 ZTF epochs; seeing none has a Poisson probability of about 3e-4. So ZTF g rules out a second eclipsing system at
3.40 d deeper than ~0.06 mag unless its eclipses are much narrower than 2% of the orbit. Shallower or narrower
eclipses remain possible; the pre-registered TESS test (a3-tess, findings/2026-12-05-a3-tess-prereg.md) is the
sensitive one.

## Why it matters, and limits

The star now has three independent period sources at 5.36 d (Gaia DR3 SB1 5.35928 d, Gaia DR4 SB1 5.35860 d, ZTF g
5.358483 d) against one photometric pipeline at 3.40 d built from three faint Gaia epochs. It is one example of the
pattern we flagged in the step-0 grading: Gaia DR4's eclipsing-binary pipeline can lock onto an alias when a star has
only a handful of in-eclipse epochs.

Limits: ZTF overlaps the data used to find PA, so Q1 and Q4 are consistency checks; Q2 and Q3 are the informative
tests, and Q3 has no power by itself. Only one ZTF band had data. The C statistic cannot tell P from P/2. The Gaia
DR4 epochs could not be re-downloaded (ESA 503), so the hand check in the pre-registration stands unrepeated in code.
Made with AI agents working in MV2's name; no human expert has checked it.
