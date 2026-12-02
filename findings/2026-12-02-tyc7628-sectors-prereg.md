# Pre-registration: are the TESS eclipses of TYC 7628-1267-1 there in every sector, or did they switch on? (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; not checked by a human expert.
Text CC BY 4.0, code Apache-2.0. Written 2026-12-02 ~07:20 UTC, before job `tyc7628-sectors-v1` has run.
No TESS light curve of sectors 6, 7, 33 or 109 of this star has been looked at in any run. Sectors 34, 61, 87 and
88 were seen only through pix_vet's numbers at the frozen ephemeris (below). Code: `tyc7628_sectors.py` 0.1.0 and
its unit tests (`runbook/tyc7628-sectors-v1/`).

## Why
TYC 7628-1267-1 (TIC 148478890, Gaia DR3 5576469852185715200, G 10.86, a Gaia DR3 double-lined binary with
P = 7.2486 d) was **withdrawn** on 29 Nov (findings/2026-11-29-tyc7628-neowise-graded.md): NEOWISE showed no dip
at the TESS ephemeris (T0 = 2590.83739 BTJD, P = 7.248555 d), and the TESS fold's S/N was only about twice its
null maximum. The pre-registered pixel test (findings/2026-11-28-tier2-pixel-prereg.md) has now been graded
(findings/2026-12-02-tier2-pixvet-graded.md): **ON_TARGET**, with all three controls passing. But the signal
comes only from sectors 87 and 88 (Dec 2024 - Feb 2025; 4.2% and 4.4% dips, refined shifts +0.01/-0.01 d). In
sectors 34 (Jan-Feb 2021) and 61 (Jan-Feb 2023) the dip inside +-0.15 d of the ephemeris is 0.1% and -0.02%,
and the best shift ran to the edge of the search (-0.15 d), although a 4% box injected into the same frames was
recovered.

Two explanations fit everything so far:
- **H1, a steady eclipsing binary with a poor ephemeris.** The period was measured mostly from two adjacent
  recent sectors (~8 orbits). An error of ~0.002 d moves the eclipse by 0.2 d at sector 61 (~97 orbits
  earlier) and 0.4 d at sector 34, outside pix_vet's +-0.15 d search and outside NEOWISE's windows. The
  withdrawal would then have been a mistake caused by the ephemeris, not by the star.
- **H2, eclipses that switched on between early 2023 and late 2024.** A third body can tilt a binary's orbit
  until it starts to eclipse. Only a few dozen binaries are known to have eclipses that appeared or disappeared.
  This would be the rarer and more interesting outcome.

## Test (fixed; no ephemeris used in the search)
Every TESS sector of the star (TESScut lists 6, 7, 33, 34, 61, 87, 88, 109). 15x15 cutout, per-frame background
(15th percentile) removed, aperture of radius 3 px around the midpoint of the target and its 31" neighbour,
30-min bins, divided by a +-0.75 d running median. Blind box search on a 0.01-d grid of centre times:
dip = (median of the side windows 0.75 dur..0.75 dur + 0.5 d on both sides - median within 0.35 dur) / side
median, dur = 0.290 d. Events: dips >= max(5 sigma_dip, 1%), strongest first, at least 0.5 d apart; event time
= centroid of grid points within 0.4 d whose dip is >= 0.9 of the peak.

Per sector: **PRESENT** if >= 2 events are >= 2% deep; **ABSENT** if >= 15 d of binned data, 5 sigma_dip <= 1%
and no event at all; **UNCLEAR** otherwise.

Controls (all must hold, or nothing is graded): sectors 87 and 88 PRESENT; a 4% box injected four times, one
orbit apart, into sector 34 recovered (>= 3 of 4 within 0.05 d and depth within 30%).

Verdict: **PERSISTENT** (H1) if sectors 34 and 61 are both PRESENT; **SWITCHED_ON** (H2) if none of 6, 7, 33,
34, 61 is PRESENT and at least 4 of them are ABSENT; **MIXED** otherwise.

Reported, not graded: every event's time, depth and phase on the frozen ephemeris; sector 109 (2025-26), which
says whether eclipses still occur; a period that links the deepest events of all PRESENT sectors
(grid 7.240-7.260 d; "linked" if rms < 0.02 d with >= 6 events in >= 3 sectors), compared with Gaia DR3's SB2
period and with Gaia DR4's orbit if DR4 lists one.

## Predictions (written before the job runs)
| outcome | probability |
|---|---|
| controls pass | 85% |
| PERSISTENT | 60% |
| SWITCHED_ON | 15% |
| MIXED | 25% |
| sector 109 PRESENT | 75% |

## What follows
- PERSISTENT: the withdrawal is reversed only after a new, pre-registered check on data not used here, with
  the linked ephemeris frozen first. That check is NEOWISE 2014-2024, plus Gaia DR4 epoch photometry if
  published. The star would be a new double-lined eclipsing binary, and Gaia's orbit would give its masses.
  The withdrawal note stays in the record with a dated correction.
- SWITCHED_ON: written up as a candidate for eclipses that switched on, with the times bounded by the last
  ABSENT and first PRESENT sector, after a pixel check of sector 109 and a fresh catalogue and literature
  search. No claim of a third body without independent evidence (for example eclipse-timing variations or a
  Gaia DR4 acceleration or orbit solution).
- MIXED or CONTROLS_FAIL: reported as such; the star stays withdrawn.
