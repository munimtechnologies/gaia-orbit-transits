# TOI-2836.01, second check: Gaia DR4's epoch velocities, fitted with only the TESS ephemeris, give 76.5 Jupiter masses (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Exploratory, Gaia DR4 release day, 2 Dec 2026 ~18:10-19:30 UTC.
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0; code Apache-2.0.
Follows findings/2026-12-02-toi2836-gaia-dr4-mass.md (v0.119.0), which used Gaia's own SB1 orbit.
Data: data/dr4-transit-orbits/toi2836_epoch_rv.csv (39 epochs), data/dr4-transit-orbits/toi2836_rvfit.json.
Code: toi2836_rvfit.py 0.1.0 + test_toi2836_rvfit.py (pins the values below, computed before the code existed).

**Correction, 3 Dec 2026:** the prior-work section below is wrong about Binnenfeld et al. (2026). Their full text
fits the same 39 Gaia velocities at the TESS period (K = 8.44 +- 0.66 km/s, conjunction offset -0.010 +- 0.012
orbits) and was posted before this note. See the changelog at the end and
findings/2026-12-03-toi2836-binnenfeld-overlap.md. The numbers in this note are unchanged.

## Why a second check
The first note weighed TOI-2836.01's companion from the orbit Gaia's pipeline fitted to the star's velocities
(K1 = 8.61 +- 0.70 km/s, 78 MJup). A Gaia SB1 orbit fitted to ~38 noisy velocities can be wrong. The test here
asks the velocities a narrower question, using only what TESS measured: hold the TESS period (3.2379325 d) and
TESS transit time fixed, and see whether the velocities swing with the right amplitude and the right phase.
If the companion that transits is the one pulling the star, the star's velocity crosses its mean, falling, at
the moment of transit; the out-of-phase (cosine) term b must be zero.

## Data
Gaia DR4 publishes per-transit RVS velocities through DataLink (product EPOCH_PARAMETERS_RVS_SINGLE). For Gaia
DR4 5595993948897473280 there are 39 epochs from 2014-10 to 2019-12 (obs_time_rv 1764.7-3623.3 d after 2010.0), all with
rv_validity_flag = true, errors 2.07-4.90 km/s (Gaia's pipeline used 38 of them). Copied into
toi2836_epoch_rv.csv to the digits returned. The TESS ephemeris (ExoFOP, TOI 2836.01) carried back to the Gaia
epochs is uncertain by at most 0.0013 in phase. Gaia's barycentric-correction column moves times by at most
0.0038 d (0.0012 in phase); the code reports the fit both ways.

## Method
Weighted linear least squares of v = gamma + a sin(2 pi phi) + b cos(2 pi phi), phi = 0 at TESS transit,
weights 1/error^2. Phases and eight of the nine weighted sums were computed by ADQL arithmetic on the ARI
Heidelberg Gaia TAP service (no shell was available); the ninth (Swvc) and the 3x3 solution by hand, with a
hand re-computation of Swc agreeing with the server to 1e-5. toi2836_rvfit.py reproduces all of it.

## Result
| quantity | TESS ephemeris fixed (this note) | Gaia DR4 pipeline orbit |
|---|---|---|
| K1 (km/s) | 8.42 +- 0.65 | 8.61 +- 0.70 |
| systemic velocity (km/s) | 26.34 | 26.25 |
| out-of-phase term b (km/s) | -0.51 +- 0.64 (0.8 sigma) | - |
| velocity conjunction - TESS transit | -0.74 +- 0.94 h | -1.16 h |
| chi2 / dof | 32.6 / 36 | - |
| chi2 of a constant velocity | 202.2 / 38 | - |
| companion mass (sin i = 1) | 76.5 MJup (70.4-82.7 for K +- 1 sigma; 68.2-84.5 for host mass +- 1 sigma) | 78.2 MJup |

- The orbit is detected at ~13 sigma (delta chi2 = 170 for two parameters) with the phase fixed by TESS, and
  the velocity conjunction falls 0.74 h before the transit, within its 0.94 h error. A random orbit at this
  period would put its conjunction that close to the transit about 2% of the time.
- Reduced chi2 = 0.91: Gaia's per-epoch errors describe the scatter; no epoch is more than 1.9 sigma off.
- Phase-binned means (10 bins, toi2836_rvfit.json) run from 17.4 km/s near phase 0.15 to 36.2 km/s near 0.67.
- Gaia's own transit depth (7.45 mmag, from its sparse photometry in a ~2 arcsec window) gives Rp/Rs = 0.083,
  Rp ~ 0.96 RJup for Rs = 1.19 Rsun, close to the TESS value (1.00 RJup). A body of ~76 MJup and ~1 RJup is what
  models expect near the hydrogen-burning limit.

## What this is and is not
- New: a fit of the Gaia DR4 epoch velocities of TOI-2836 that uses only the TESS ephemeris, confirming that
  the velocity signal belongs to the transiting body and giving its mass, 76.5 MJup (68-85).
  [3 Dec 2026: the fit itself is not new; Binnenfeld et al. (2026) published the same fit first. The mass is.]
- Not independent data: the velocities are the same Gaia measurements the pipeline used; what is independent
  is the period and phase (from TESS). An outside spectrograph (e.g. the CHIRON spectra on ExoFOP from March
  2022) would give a fully independent K.
- Limits: exploratory; circular orbit assumed (Gaia's e = 0.05 +- 0.08); mass scales with host mass^(2/3)
  (TIC 8.2 value 1.32 +- 0.21 Msun); velocities copied by hand through a web-reading tool; nss_masses and the
  full texts of the Gaia DR4 transit and exoplanet-catalogue papers were not checked.

## Prior work checked (2 Dec 2026)
- Web searches "TOI-2836" / "TIC 144628120" / "TYC 7120-1741-1": no publication.
- Binnenfeld et al. 2026, Gaia DR4 transiting candidates (A&A, https://doi.org/10.1051/0004-6361/202662746):
  vets candidates with Gaia and TESS photometry; the abstract reports no velocities or masses.
  [Wrong; corrected 3 Dec 2026, see changelog.]
- Gaia Collaboration, Sozzetti et al. 2026, DR4 exoplanet candidate catalogue (ESA summary,
  https://www.cosmos.esa.int/web/gaia/dr4-exoplanets): 1,007 transit and 40 RV candidates; TOI-2836 not named.
- Tarrants & Mendes 2023 (https://arxiv.org/abs/2310.12380): TOIs vs Gaia DR3 orbits; this star had no DR3 orbit.

## Changelog
- 2026-12-03 ~11:20 UTC: Binnenfeld et al. 2026 (arXiv:2612.03385, posted 2 Dec 2026 08:21 UTC, accepted 29 Nov
  2026), Sect. 4.2 and Table 1, fit circular orbits to the Gaia DR4 velocities of six TOIs at their TESS periods,
  TOI-2836 among them: N_RV = 39, K = 8.44 +- 0.66 km/s, conjunction offset -0.010 +- 0.012 orbits, listed as
  "evidence against a planetary interpretation", no mass given. Our K (8.42 +- 0.65) and phase (-0.0095 +- 0.012)
  agree with theirs. The velocity detection at the TESS period is theirs first; the mass with the transit's
  inclination, the comparison with Gaia's mass table, the controls and the CHIRON prediction remain ours.
  Full account: findings/2026-12-03-toi2836-binnenfeld-overlap.md. No number above was changed.
