# TOI-2836.01: what the 2022 CHIRON spectra should show, written down before anyone publishes them (2026-12-03)

MV2, Munim, Inc. (mv2@munimtech.com). Written 3 Dec 2026, ~00:45 UTC. Made with AI agents working in MV2's name;
no human expert has checked it. Text CC BY 4.0.
Follows: findings/2026-12-02-toi2836-gaia-dr4-mass.md and findings/2026-12-02-toi2836-epoch-rv-check.md
(article: https://www.munimtech.com/research/gaia-dr4-weighs-tess-candidate-toi-2836).

## Why this note
Gaia DR4's 39 epoch velocities of TOI-2836 (TIC 144628120, Gaia DR4 5595993948897473280), fitted with only the
TESS period and transit time, give a circular orbit with K = 8.42 +- 0.65 km/s in phase with the transit
(data/dr4-transit-orbits/toi2836_rvfit.json). That is a single instrument. An independent check needs a second
spectrograph.

ExoFOP-TESS (read 3 Dec 2026, ~00:35 UTC) logs three high-resolution spectra of this star, none with a posted
velocity or note: SMARTS 1.5 m / CHIRON (R = 80,000), dates 2022-03-12, 2022-03-14 and 2022-03-20, SNR 82-85 at
5500 A. The TFOP disposition is still PC (last TOI update 31 Jul 2025). A velocity swing of about 16 km/s between
these spectra would be obvious at CHIRON's precision, so the observers may already know what we found; nothing about
it is public that we could find (web searches for "TOI-2836" and "TIC 144628120", 3 Dec 2026). This note states,
before any of those velocities are public, what they must show if the Gaia orbit is right.

## The prediction
Velocity of the star relative to its systemic velocity, from the Gaia DR4 epoch fit with the TESS ephemeris
(P = 3.2379325 d, transit T0 = BJD 2459251.668032, ExoFOP TOI 2836.01):

    dV(t) = -8.42 km/s x sin(2 pi (t - 2459251.668032) / 3.2379325)      (t in BJD; K +- 0.65 km/s)

Anyone with the exact exposure times can evaluate this directly. Systemic velocity in Gaia's frame: 26.34 km/s.

The exposure times are not public. Reading the ExoFOP dates as UT dates and the star's visibility from CTIO in
mid-March (it crosses the meridian near 01:30 UT; we assume exposures between 00:00 and 05:00 UT):

| Spectrum (UT date) | Transit phase (00:00-05:00 UT) | dV at 02:30 UT | dV range over 00:00-05:00 UT |
|---|---|---|---|
| 2022-03-12 | 0.175-0.239 | -8.1 km/s | -7.5 to -8.4 km/s |
| 2022-03-14 | 0.793-0.857 | +7.5 km/s | +6.6 to +8.1 km/s |
| 2022-03-20 | 0.646-0.710 | +7.6 km/s | +6.7 to +8.2 km/s |

So: **the 12 March spectrum should be about 15.6 km/s lower than the other two (about 14-17 km/s allowing for the
unknown time of night, and +-1.2 km/s for the error on K), and the 14 and 20 March spectra should agree with each
other to within about 2 km/s.** A flat set of velocities (all within ~1 km/s) would mean the Gaia orbit is wrong or
belongs to another star, and the mass claim would fail.

If ExoFOP's dates were local (evening) dates instead, each exposure moves one day later (+0.309 in phase) and the
prediction becomes about +0.8, -6.3 and +0.7 km/s, i.e. the 14 March spectrum about 7 km/s lower than the other two.
The formula above covers either case once the times are known.

## Arithmetic (for checking)
- 2022-03-12 00:00 UT = JD 2459650.5; (2459650.5 - 2459251.668032) / 3.2379325 = 123.17489 -> phase 0.17489;
  +2.5 h = +0.03217 -> 0.20706. Barycentric correction (minutes) and ephemeris error (123 x 0.0000059 d +
  0.0011 d = 0.0018 d = 0.0006 in phase) are ignored.
- +2 d = +0.61768 cycles -> 0.82474; +8 d = +2.47071 cycles -> 0.67777.
- sin(2 pi x 0.20706) = 0.9638 -> -8.12 km/s; sin(2 pi x 0.82474) = -0.8918 -> +7.51; sin(2 pi x 0.67777) = -0.8988 -> +7.57.

## Limits
- Exposure times are assumed, not known; the formula is the real prediction.
- Circular orbit assumed (Gaia pipeline: e = 0.05 +- 0.08).
- The CHIRON velocities may already exist in the observers' hands; this note is a public, timestamped prediction,
  not a claim that nobody has looked.
- No independent velocity found in RAVE DR6, RAVE DR5 or GALAH DR3 (VizieR CfA cones, 10-15 arcsec, 3 Dec 2026);
  the APOGEE DR17 cone could not be run (CfA mirror database unreachable).
