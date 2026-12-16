# Pre-registration: toi-wd-conjunction-v1, hidden white dwarfs behind four TESS candidates

Date frozen: 16 December 2026. Code: `runbook/toi-wd-conjunction-v1/wd_conjunction.py` 0.1.0 and its tests
`test_wd_conjunction.py` (pure Python standard library). Repository: munimtechnologies/gaia-orbit-transits.
Made by AI agents working in MV2's name (Munim, Inc.); no human expert has checked it.

## Why

The graded test toi-astro-amp-v1 (`findings/2026-12-16-toi-astro-amp-graded.md`) found that for some TESS
candidates Gaia DR4's epoch velocities put the TESS dip at the conjunction where the Gaia star is in front, so the
dip is the eclipse of the companion. For six of them the companion is dark, 0.5 to 1.0 solar masses and on a near-
circular or short orbit, which points to a white dwarf. If so, the **other** conjunction (phase about 0.5 from the
dip) must show the white dwarf crossing the star: a dip from the area it covers, \((R_{WD}/R_\star)^2\), minus a
brightening from gravitational self-lensing, \(2 (R_E/R_\star)^2\) with \(R_E^2 = 4 G M_{WD} a / c^2\).
Lensing wins for a massive white dwarf in front of a K dwarf; the transit wins in front of a small M dwarf.

## Status of the data when this was frozen

No TESS flux of these targets had been looked at by us. We read only the FITS header of one QLP file
(TIC 63082902, sector 44) to confirm the column names (TIME in BTJD, SAP_FLUX, QUALITY; 10-minute cadence).
GALEX magnitudes of the targets were looked at before freezing (see the graded note).

## Targets and predictions (frozen in the code)

Model inputs: TIC stellar radius, Gaia astrometric companion mass, TOI period; white dwarf radius 0.0075 Rsun at
1.03 Msun and 0.0125 to 0.013 Rsun at 0.55 to 0.60 Msun. Predicted signed flux change at the opposite conjunction
(ppt = parts per thousand) and the range that counts as agreement:

| TOI (TIC) | star | dark companion | prediction | PASS range | sign |
|---|---|---|---|---|---|
| 6936.01 (63082902) | 0.67 Rsun K5 | 1.03 Msun | +0.85 ppt (lensing 0.97 minus transit 0.13) | +0.40 to +1.40 | + |
| 5761.01 (428703516) | 0.77 Rsun K0 | 0.58 Msun | +0.31 ppt (0.57 minus 0.26) | +0.10 to +0.60 | + |
| 6493.01 (445522339) | 0.57 Rsun M0 | 0.55 Msun | -0.26 ppt (0.27 minus 0.53) | -0.60 to -0.05 | - |
| 7689.01 (12999193) | 0.25 Rsun M4 | 0.60 Msun | -1.65 ppt (0.84 minus 2.48) | -3.00 to -0.60 | - |

TOI-6936.01 is the headline target. TOI-7723.01 and 6225.01 are left out because their anti-phase velocity signal is
weak (3.3 and 4.1 sigma).

## Method (as coded)

- Data: every TESS-QLP light curve on MAST (`archive.stsci.edu/hlsps/qlp/sNNNN/...`, sectors 1 to 99) for each
  TIC; SAP_FLUX with QUALITY = 0, normalised by each sector's median. TOI ephemerides (NASA Exoplanet Archive,
  16 Dec 2026) and durations D are frozen in the code.
- Event amplitude: mean flux within |t - tc| < D/2 minus a straight-line baseline fitted to points with
  1.5 D/2 < |t - tc| < D/2 + 0.5 d (one 5-sigma clip; at least 2 points inside and 4 on each side). Error = baseline
  rms x red-noise factor / sqrt(n inside). Points within 0.75 D of a TESS dip are masked when measuring other phases.
  Events are combined by inverse-variance weighting.
- Control C: the TESS dip itself (phase 0) must be recovered with amplitude < 0 at >= 8 sigma; otherwise the target
  is not gradable.
- Opposite conjunction: because Gaia's eccentricities leave the exact phase uncertain, the stack is scanned over
  phase 0.5 +/- 0.025 in steps of 0.0025 and the phase with the largest signal in the predicted sign is kept.
- Look-elsewhere and noise: the same scan around 40 null centres (20 in phase 0.12 to 0.38, 20 in 0.62 to 0.88) gives
  the null distribution of the best signed z (p_look) and an empirical error (1.4826 x MAD of the 40 single-phase
  null amplitudes). sigma = max(formal, empirical).
- Grade L per target: **PASS** if z >= 3 in the predicted sign, p_look <= 0.05 and the amplitude lies within the
  range widened by 1 sigma; **FAIL** if z <= -3 (opposite sign), or the amplitude + 2 sigma is below the near edge
  of the range, or the amplitude - 3 sigma is above the far edge; otherwise **INCONCLUSIVE**.

## What the outcomes would mean

- TOI-6936.01 PASS: a self-lensing pulse at a 10.3-day period from a ~1 solar-mass white dwarf behind a TESS
  "planet candidate", found from Gaia velocities. FAIL: no white dwarf of that mass and size, or the anti-phase
  interpretation is wrong for this system. INCONCLUSIVE: TESS QLP is not precise enough; ground photometry is next.
- For TOI-6493.01 and 7689.01 a PASS is the white dwarf's own transit, a direct size measurement.
- Whatever the result, the anti-phase list and the white dwarf candidates stay as stated in the graded note.

## Running it

A sealed CPU job, `toi-wd-conjunction-v1`: `python -m unittest -v test_wd_conjunction`, then
`python -u wd_conjunction.py --out-dir OUT --cache-dir CACHE`. The script waits until this file is public on GitHub
before it looks at any light curve. Outputs: `wd_conjunction_summary.json`, `events_<TOI>.csv`, `folded_<TOI>.csv`.
Failures from timeouts or outages are infrastructure: re-run unchanged with a dated note; the code is not edited.
