# Binnenfeld et al.'s six flagged TOIs, weighed on one footing with Gaia DR4 host stars (2026-12-04)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0. Data: data/dr4-transit-orbits/binnenfeld_six_dr4_hosts.json.

Status: exploratory arithmetic, not pre-registered, not a new velocity measurement. It completes
findings/2026-12-03-binnenfeld-table1-masses.md (two objects, catalogue host masses) and
findings/2026-12-03-toi4244-host-dr4.md by putting all six objects on the same Gaia DR4 host parameters.

## Why
Binnenfeld et al. 2026 (arXiv:2612.03385, Sect. 4.2, Table 1) fit circular orbits to Gaia DR4 epoch velocities at
the TESS periods of six TESS planet candidates and flagged all six as "evidence against a planetary
interpretation". They give velocity amplitudes, not masses, and do not say which companions are brown dwarfs and
which are stars. All six are still listed as planet candidates (PC) on ExoFOP on 4 Dec 2026. Here every host gets
Gaia DR4's own GSP-Phot parameters, and every companion gets a mass from Binnenfeld's K with the transit fixing
sin i = 1.

## Method (by hand)
- Host: gaiadr4.gaia_source (ARI Heidelberg TAP). d = 1/parallax, A_G from GSP-Phot, BC_G = +0.08
  (Andrae et al. 2018), L -> R with Teff, M = g R^2 / G from GSP-Phot log g.
- Companion: f = 1.0361e-7 P K^3 Msun, solved for m2 with sin i = 1, e = 0. Hand iteration, about +-1 MJup.
- Radius: sqrt(depth) x R, no limb darkening or dilution correction.

## Results

| TOI | Gaia DR4 Teff / log g / [M/H] | R* (Rsun) | M* (Msun) | K (km/s), GLS FAP | m2 (MJup), K +-1 sigma | Rc (RJup) | Reading |
|---|---|---|---|---|---|---|---|
| 2836.01 | 6509 / 4.34 / -0.13 | 1.22 | 1.18 | 8.42 (MV2 fit), 1e-10 | 71.0 | ~1.0 (TESS) | H-burning limit |
| 4244.01 | 6722 / 4.03 / -0.48 | 1.78 | 1.24 | 10.42 +- 2.10, 0.5 | 75.7 (60-92) | 1.04 | H-burning limit |
| 5768.01 | 6370 / 4.09 / -0.06 | 1.66 | 1.23 | 9.94 +- 2.32, 0.5 | 91.5 (69-114) | 1.27 | very-low-mass star more likely |
| 2757.01 | 6763 / 4.25 / -0.03 | 1.48 | 1.41 | 16.19 +- 6.05, ~1 | 163 (99-229) | 2.2 (diluted) | M dwarf, weak signal |
| 3793.01 | 6511 / 4.24 / -0.19 | 1.38 | 1.21 | 22.60 +- 7.12, 1e-2 | 207 (137-281) | 1.65 | M dwarf (v-shaped) |
| 6115.01 | 6518 / 4.18 / -0.24 | 1.51 | 1.26 | 27.85 +- 4.54, 0.1 | 277 (227-329) | >=2.0 (grazing) | M dwarf |

All six hosts are F stars of 6,370-6,760 K; none is flagged double-lined (fraction_double_lined = 0), which fits
faint M-dwarf or brown-dwarf companions. Gaia DR4 also removes the TIC v8.2 temperature error for TOI-4244
(12,106 K in TIC).

## Reading
- Two of the six, TOI-2836.01 (71-77 MJup, depending on host mass) and TOI-4244.01 (~76 MJup), sit at the
  brown-dwarf/star boundary with Jupiter-like radii. TOI-2836's is the only strong signal (FAP 1e-10).
- TOI-5768.01 is more likely a very-low-mass star (~92 MJup) but reaches the boundary at -1 sigma.
- TOI-2757.01, TOI-3793.01 and TOI-6115.01 imply M-dwarf companions of ~0.15-0.26 Msun: eclipsing binaries
  that mimic hot Jupiters. TOI-2757's amplitude is weak (FAP ~1) and its depth is diluted, so that call is the
  least secure.
- GSP-Phot log g errors (0.1-0.2 dex) dominate the host masses; m2 scales roughly as M*^(2/3), so a 25% host-mass
  error moves m2 by ~16%.

## What this is not
No Gaia epoch velocities were looked at by hand for any of the six. The K values are Binnenfeld et al.'s. MV2's
frozen jobs (toi-dr4-orbits-v1, dr4-transit-rv-v1; pre-registered 2 Dec 2026, still waiting for compute) will
refit the velocities with the TESS ephemeris fixed; their numbers, not these, are what any later claim uses.
A spectrograph velocity curve is the real test for each object.

## Credit
Velocity amplitudes: Binnenfeld et al. 2026 (arXiv:2612.03385). Method precedent (DR3 orbits + transits, with
ground-based confirmation): Schmidt et al. 2023 (arXiv:2310.07936). Host parameters: Gaia Collaboration, Gaia DR4
(ESA/Gaia/DPAC). Ephemerides and depths: ExoFOP-TESS.
