# Pre-registration: a blind Gaia DR4 velocity search for transiting brown dwarfs among giant-sized TESS candidates

Frozen 2026-12-10 (about 03:30 UTC), before any Gaia epoch velocity of the new sample was fetched by MV2 or the AI
agents working in his name. Code: `runbook/toi-blind-rvfit-v1/toi_blind_rvfit.py` (VERSION 0.1.0) and its tests.
Licence Apache-2.0 (code), CC BY 4.0 (text). Made with AI agents working in MV2's name; no human expert has checked it.

## Why

On 8 December the frozen fixed-ephemeris test (`findings/2026-12-08-toi-bd-rvfit-prereg.md`, graded 9 December, 5 of 5
predictions passed) showed that Gaia DR4's per-transit RVS velocities, fitted with the TESS period and transit time held
fixed, weigh transiting brown dwarfs: 12 of 16 candidates verified, published masses recovered, 0 of 15 wrong-period
fits verified. That test only looked at TOIs where Gaia's own orbit pipeline had already published an orbit at the TESS
period. The pipeline must fit period, phase, eccentricity and amplitude blind; the fixed-ephemeris fit has two free
shape parameters, so it should reach smaller wobbles. The question now: **which giant-sized TESS candidates on bright
stars carry a brown-dwarf-mass wobble at the TESS ephemeris that Gaia did not publish as an orbit?**

Closest prior work and how this differs:
- Binnenfeld et al. 2026 (arXiv:2612.03385) fit DR4 epoch velocities at the TESS period, but only for TOIs that match
  Gaia's own ~1,000 photometric transit detections, report K only, and give no masses.
- Our own 8 Dec census (`data/toi-dr4-orbits/`) used only Gaia's published orbits (393 period matches); those TOIs are
  excluded here.
- Velardo and Conzo 2026 (arXiv:2612.10001): one sub-Neptune candidate, an exclusion, not a search.

## Sample (frozen)

- NASA Exoplanet Archive table `toi`, TFOPWG disposition PC, APC, CP or KP; TESS magnitude <= 12.0; period 0.5-30 d;
  planet radius 6-30 Earth radii (giant-sized, where brown dwarfs sit). On 10 Dec this query returned 757 PC, 218 APC,
  266 KP and 193 CP rows (counts only; no Gaia data looked at).
- Minus every TOI in `data/toi-dr4-orbits/toi_dr4_period_matches.csv` (already period-matched to a DR4 orbit).
- Gaia DR4 star: brightest `gaiadr4.gaia_source` within 5 arcsec of the TOI position with |G - Tmag| < 2, and
  `rv_nb_transits` >= 8.
- TESS ephemeris propagated to the Gaia epochs must be good to 0.10 orbit (worst epoch), else the TOI is reported but
  not used in any test.

## Method (frozen, reused unchanged)

`toi_bd_rvfit.assess()` 0.1.0, unchanged: v = gamma - K sin(2 pi phi) + b cos(2 pi phi) with phi = 0 at the TESS
transit; verified = >= 8 epochs, chi-square improvement >= 25, K >= 5 sigma, |b| < 3 sigma (errors rescaled by the
reduced chi-square when > 1). Host mass 10^(logg - 4.438) R^2 from the TOI table (1.0 Msun and flagged when missing or
outside 0.1-5). Circular orbit, sin i = 1. Every star is also fitted at 0.7373, 1.2913 and 1.6180 times the TESS period.

## Predictions (graded by `grade()` exactly as coded)

- **C1 (positive controls).** Literature transiting brown dwarfs in the sample (TOI-503, 569, 1406, 811, 2119, 629,
  1982, 2543, 148, plus archive planets of 13-80 MJup matched by TIC and period) with a usable fit: at least 2/3
  verified. Needs >= 3 usable controls, else not gradable.
- **C2 (no false brown dwarfs among planets).** CP/KP TOIs with an archive mass below 13 MJup: at most 2% verified
  with a mass at K - 2 sigma of 13 MJup or more.
- **N1 (wrong periods).** At most 1% of all wrong-period fits verified.
- **D1 (the discovery test).** At least one open TOI (PC/APC) verified as a robust brown dwarf (13 MJup <= m2 and
  m2 + 2 sigma < 80 MJup) with a host mass from the TOI table. Honest expectation: 1 to 5. Gaia's pipeline already
  caught the large-K cases, so this may well fail; a FAIL is a real negative (no hidden transiting brown dwarfs above
  Gaia's fixed-ephemeris sensitivity on these stars).
- **D2.** At least 10 open TOIs verified with a stellar-mass companion (>= 80 MJup) that Gaia's pipeline did not
  publish (eclipsing-binary false positives).

## What happens after

Any D1 object gets, before any claim: a literature and ExoFOP check, a check against Binnenfeld et al. Table 3, the
neighbour list within 5 arcsec, RUWE, the binned velocity curve, and a mass range over the host-mass error. Exploratory
looks after grading are labelled as such. Masses of the C1 controls are compared with the papers afterwards
(exploratory; not a frozen test).
