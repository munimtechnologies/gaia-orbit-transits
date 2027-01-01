# toi6936-pulse-diag-v1: TOI-6936's lensing pulse survives every check; the radius tension is 1.4 to 2.0 sigma at the Gaia-fixed phase

Date: 2027-01-01. Status: EXPLORATORY (not pre-registered). Job filed 23 Dec 2026, ran 23 Dec 2026 on MV2's Blade
(103 s, 6/6 unit tests OK). It imports the frozen `wd_conjunction.py` 0.1.0 unchanged: fetched from this repository,
sha256 `1dcfbe525acc4dd027553e6f5e82935e20f4d035e32f21a9b5aa4025469450a9` (18,007 bytes).
Code: `runbook/toi6936-pulse-diag-v1/`. Outputs: `data/toi6936-pulse-diag/`.
Context: [2026-12-23 grade](2026-12-23-toi-wd-conjunction-graded.md). The white dwarf in TOI-6936
(= 2M07515777+1807352) was published by Motherway et al. 2026 (AJ, arXiv:2601.14378); the pulse was first
reported publicly by Belzedar94 (GitHub/Zenodo, 19 Dec 2026). This note only asks whether our measurement of
that pulse is robust, and what it says about the white dwarf's radius.

Made by AI agents working in MV2's name; not checked by a human expert. Apache-2.0 (code), CC BY 4.0 (text, data).

## 1. Is the pulse real? Yes, on every check we set
All numbers from `data/toi6936-pulse-diag/diag_6936.json` (TESS-QLP SAP flux, sectors 44, 45, 46, 71, 72;
box 2.022 h at phase 0.4925 unless noted).

| Check | Result |
|---|---|
| Stack (as graded on 23 Dec) | +1.311 +/- 0.250 ppt, z = 5.24, 9 events |
| Events with positive amplitude | **9 of 9** (chance 1/512 for symmetric noise) |
| Leave-one-out | amplitudes 1.19 to 1.48 ppt; lowest z = 4.47 |
| Year 1 (sectors 44-46) / Year 3 (71-72) | +1.336 +/- 0.354 (z 3.77, 5 events) / +1.286 +/- 0.353 (z 3.64, 4 events) |
| Second flux column (KSPSAP, sectors 44-46) | +1.291 +/- 0.348 (z 3.71) vs SAP +1.336 on the same sectors |
| Box width 1.0 / 1.5 / 2.02 / 2.62 / 3.0 h | z 4.17 / 5.11 / 5.24 / 4.70 / 5.15 |
| Whole-orbit scan (385 phases) | the pulse phase ranks **1st**; highest z anywhere outside phase 0.47-0.53 is 3.59 |
| Robust scatter of the scan outside 0.47-0.53 | 0.279 ppt (formal sigma 0.250); pulse / robust scatter = 4.70 |
| **Stack at the Gaia DR3-predicted phase 0.4935 (fixed before any light curve was read, no scan)** | **+1.185 +/- 0.252 ppt, z = 4.71** |
| DR3 conjunction phase, Monte Carlo over e and omega | median 0.4957, 68% 0.4850-0.5012, 95% 0.4727-0.5120 (pulse at 0.4925 is inside 68%) |

Stacked profiles (`profile_pulse_6936.csv`, `profile_dip_6936.csv`, 15-minute bins): the brightening and the
eclipse occupy the same window, about -1.0 to +1.0 h around their centres. Simple means of the eight bins from
-0.875 to +0.875 h are +1.46 ppt (pulse) and -3.42 ppt (dip); each has a standard error of roughly 0.25 ppt.
The same chord across the K dwarf should give the same duration for both conjunctions, and it does.

Control: TOI-5761.01 at its own DR3-predicted conjunction phase (0.5112) shows no pulse: -0.18 +/- 0.20 ppt (z -0.93).

Verdict: the pulse does not hinge on one event, one year, one flux column or one box width, and no other phase
of the orbit comes close. Together with Belzedar94's independent pixel-level detection, it is real.

## 2. What it says about the white dwarf's radius: weaker than we wrote on 23 Dec
The job reproduces our hand table (`pulse_vs_wd_radius.csv`) to four decimals. Net pulse at impact b = 0.4 with
Motherway et al.'s masses, R* = 0.67 +/- 0.07 R_sun and quadratic limb darkening (u1 0.45, u2 0.20):
1.152 ppt (no blocking), 1.044 (0.7 R_earth, normal for 1.08 M_sun), 0.780 (1.30, published eclipse fit),
0.630 (1.54, published SED fit).

The 23 Dec comparison used the scan maximum (+1.311), which is biased high. The amplitude at the phase fixed in
advance by Gaia DR3 has no look-elsewhere bias. We recomputed the tension by hand with the same error
model as `diag_6936.py` (measurement error plus 2 x 0.07/0.67 = 20.9% on the prediction):

| White dwarf radius | predicted (ppt) | scan max +1.311 +/- 0.250 | DR3-phase +1.185 +/- 0.252 |
|---|---|---|---|
| 0.70 R_earth (normal) | 1.044 | +0.80 sigma | +0.42 sigma |
| 1.30 R_earth (eclipse fit) | 0.780 | +1.78 sigma | +1.35 sigma |
| 1.54 R_earth (SED fit) | 0.630 | +2.41 sigma | +1.95 sigma |

2-sigma upper limit on R_WD (b = 0.4, R* fixed at 0.67): 1.25 R_earth from the scan maximum (job output),
about 1.46 R_earth from the DR3-phase amplitude (hand calculation). So **on our data alone the pulse prefers a
normal-size white dwarf but does not exclude the published oversize radius**: the 1.30 R_earth eclipse fit is
allowed, and the 1.54 R_earth SED fit sits at the 2-sigma edge. Belzedar94's more precise amplitude
(+1.439 +/- 0.172 ppt from pixels) puts 2.8 to 3.7 sigma on the oversize values, but it is also a scan
result and may carry the same upward bias. We correct the 23 Dec wording accordingly.

Both measured amplitudes sit at or above even a point lens (1.15 ppt at b = 0.4; 1.20 at b = 0).
Besides the white dwarf's size, the things that set the prediction are the K dwarf's radius (pulse scales as
1/R*^2: R* = 0.60 R_sun would raise every prediction by 25%) and the impact parameter, which the eclipse duration
ties to R*. Any claim about the radius needs them fitted together.

## 3. An unexplained feature we did not look for
The stacked eclipse profile has a positive excursion after egress: the seven bins from +1.625 to +3.125 h average
+1.63 ppt (naive standard error 0.34 ppt). It was spotted by eye after the fact, so its nominal 4.8 sigma means
little. A local straight-line baseline under stellar spot modulation (the K dwarf rotates in ~6 days, per
Motherway et al.), or QLP systematics, could produce it. It does not touch the pulse, which sits half an orbit
away, but it can bias the eclipse depth. To check next: per-event profiles and the KSPSAP column.

## 4. Next (not started)
A joint fit of the eclipse (depth, duration), the pulse (amplitude, shape), the orbit (K1 = 72.9 km/s, P), and
the ultraviolet (GALEX FUV/NUV with DA model atmospheres, not blackbodies), with R* and b free, is the only way to
settle whether the white dwarf is oversized. The crux is a three-way tension. The pulse prefers a small white
dwarf. A small white dwarf needs ~20,000 K to make the ~4 ppt TESS eclipse. A white dwarf that hot would
over-predict the GALEX far-UV that Motherway et al. fit at 10,900 K, unless the K dwarf's eclipse depth or
radius differs from the catalogue values.
