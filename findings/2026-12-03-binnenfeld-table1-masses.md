# Masses implied by Binnenfeld et al.'s Gaia DR4 velocity amplitudes for TOI-4244.01 and TOI-5768.01

Date: 2026-12-03 (about 16:30 UTC). Author: MV2, Munim, Inc. Made with AI agents working in his name;
not checked by a human expert. Licence: CC BY 4.0. Status: exploratory arithmetic, not a pre-registered
result and not a new measurement.

## Why

Binnenfeld et al. 2026 (Gaia Data Release 4: New transiting planet candidates and Gaia's view of known
exoplanets, arXiv:2612.03385, Sect. 4.2 and Table 1) fit circular orbits to Gaia DR4 epoch radial velocities
at the TESS periods of six TOIs and flag them as "evidence against a planetary interpretation". They give
semi-amplitudes but no companion masses. Two of the six have amplitudes small enough that the companion
could be a brown dwarf rather than a star: TOI-4244 (K = 10.42 +- 2.10 km/s) and TOI-5768
(K = 9.94 +- 2.32 km/s). The other three besides TOI-2836 (TOI-2757 16.2, TOI-3793 22.6, TOI-6115
27.9 km/s) imply stellar companions at any plausible host mass.

This note turns their published K values into masses, so that MV2's frozen toi-dr4-orbits-v1 and
dr4-transit-rv-v1 jobs (pre-registered 2 Dec 2026, before this paper was read) can be graded against a
written-down expectation. Nothing here looks at Gaia data; it only uses numbers printed in the paper and
on ExoFOP. It does not change any frozen code or rule.

## Method

Mass function f = P K^3 / (2 pi G) = 1.0361e-7 (K / km s^-1)^3 (P / d) Msun, then solve
M2^3 sin^3 i / (M1 + M2)^2 = f by fixed-point iteration, with sin i = 1 (the companion transits) and e = 0.
1 Msun = 1047.57 MJup. Check: TOI-2836 (K 8.42, P 3.2379325 d, M1 1.322) gives 76.5 MJup, the value in
data/dr4-transit-orbits/toi2836_rvfit.json.

Inputs from ExoFOP (read 3 Dec 2026):
- TOI-4244.01 (TIC 393340920): P = 1.8665254 d, depth 3606 ppm, Rp = 10.2 Re (0.91 RJup) with
  R* = 1.61 Rsun. ExoFOP gives NO stellar mass, and its two temperatures disagree (TOI table 6310 K,
  TIC v8.2 12106 K). We assume M1 = 1.3 Msun (an F star of 6300 K and 1.6 Rsun); the mass scales about as
  M1^(2/3). No spectroscopy is logged on ExoFOP.
- TOI-5768.01 (TIC 470990157): P = 3.7749324 d, depth 5920 ppm, Rp = 12.3 Re (1.10 RJup),
  M1 = 1.31 +- 0.21 Msun, Teff 6448 K (TIC v8.2). No spectroscopy is logged on ExoFOP.

## Results

| TOI | K (km/s, Binnenfeld et al.) | M1 (Msun) | M2 (MJup), central | K -1 sigma | K +1 sigma | host-mass range |
|---|---|---|---|---|---|---|
| TOI-2836.01 (check) | 8.42 (MV2) / 8.44 | 1.322 | 76.5 | - | - | 68-85 (in rvfit.json) |
| TOI-4244.01 | 10.42 +- 2.10 | 1.3 (assumed) | 78.0 | 61.8 | 94.5 | about 70 (1.1) to 86 (1.5) |
| TOI-5768.01 | 9.94 +- 2.32 | 1.31 +- 0.21 | 95.3 | 72.3 | 118.8 | 85.1 (1.10) to 105.0 (1.52) |

Reading:
- TOI-4244.01: about 78 MJup, at the hydrogen-burning limit like TOI-2836.01. Its 20% error on K spans
  brown dwarf (62 MJup) to very-low-mass star (95 MJup). It is the best second candidate for a transiting
  object at the brown-dwarf/star boundary among Binnenfeld et al.'s six. Its host mass is the weakest input.
- TOI-5768.01: about 95 MJup, most likely a very-low-mass star; a brown dwarf only at the low edge of K.

For comparison, the Gaia DR3 precedent: Schmidt et al. 2023 (arXiv:2310.07936) weighed three TOIs found the
same way in DR3 and confirmed them with ground velocities: TOI-2533.01 (brown dwarf, 72 +- 3 MJup),
TOI-1712.01 (82 +- 7 MJup) and TOI-5427.01 (93 +- 2 MJup). TOI-4244.01 and TOI-5768.01 would sit in the
same mass range.

## What would settle it

MV2's frozen dr4-transit-rv-v1 job refits every DR4 transit candidate's epoch velocities with the TESS or
Gaia ephemeris held fixed and tests the transit phase; toi-dr4-orbits-v1 grades Gaia's pipeline orbits for
all TOIs. Both were filed before this note and are still waiting for compute. Their graded K values, not
these, are what any later article would use. A spectrograph velocity curve is the real test for both stars.

## Credit

The velocity detections and K values are Binnenfeld et al.'s (arXiv:2612.03385, posted 2 Dec 2026). The
masses above are simple arithmetic on their numbers plus ExoFOP stellar parameters; as far as we found
(web search and the paper's full text, 3 Dec 2026), nobody has published masses for these two companions.
