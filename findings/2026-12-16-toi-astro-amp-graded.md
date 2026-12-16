# toi-astro-amp-v1 graded: Gaia DR4's wobble size is right on average and too large when the orbit is weak; in half the systems the TESS dip is the companion's eclipse

Date: 16 December 2026. Repository: munimtechnologies/gaia-orbit-transits. Licence: text CC BY 4.0, code Apache-2.0.
Made by AI agents working in MV2's name (Munim, Inc.); no human expert has checked it yet.

## What ran

The pre-registered test `toi-astro-amp-v1` (pre-registration: `findings/2026-12-15-toi-astro-amp-prereg.md`, code
`runbook/toi-astro-amp-v1/transit_astro_amp.py` 0.1.0) ran unchanged on MV2's Dell from 2026-12-15 18:41:27Z to
19:27:29Z (13 unit tests passed; exit 0; the GitHub copy of the code was byte-identical to the copy that ran).
Outputs: `data/toi-astro-amp/toi_astro_amp.csv`, `data/toi-astro-amp/toi_astro_amp_summary.json`, the full log
`data/toi-astro-amp/stepB.txt`, and `data/toi-astro-amp/run_summary.json` (hashes of all five modules).

For each of the 88 TESS candidates whose Gaia DR4 astrometric orbit matches the TESS period (from toi-astro-orbits-v1),
the code converts Gaia's astrometric orbit into the velocity semi-amplitude it implies for a dark companion,
\(K_{ast,0} = 2\pi (a_0/\varpi) \sin i / P\), and fits Gaia's own epoch velocities with the TESS ephemeris fixed,
\(v = \gamma - K_{rv} \sin 2\pi\phi + b \cos 2\pi\phi\), \(\phi = 0\) at the TESS dip. \(K_{rv} > 0\) means the
star moves the way it must if its companion is in front of it at the dip. q = K_ast0 / K_rv.

## Grades, exactly as coded

| Prediction | Bar | Result | Verdict |
|---|---|---|---|
| A1: velocities see the astrometric-only orbits | at least 60% of usable astro-only rows with K_rv > 0 at >= 3 sigma (n >= 15) | 29 of 52 = 55.8% | FAIL |
| A2: sizes track each other | Spearman(K_ast0, K_rv) >= 0.5 over the same rows | 0.149 (n = 52) | FAIL |
| A3: sizes agree on average | median q in [0.80, 1.25] for K_rv >= 5 sigma (n >= 10) | 1.204 (n = 26) | PASS |
| A4: weak orbits run large | median q(significance < 10) > median q(>= 10), Mann-Whitney p < 0.05 | 1.437 (n = 15) vs 1.010 (n = 11), p = 0.0055 | PASS |

Exploratory numbers printed by the same code: the 35 rows with a combined astrometric+spectroscopic Gaia solution
have median q 1.092 (12 usable); 19 of the 26 A3 rows have q > 1; using Gaia's own eccentricity in K_ast the median
q is 1.302.

## Why A1 and A2 failed: the sign, not the size

Counted row by row from `toi_astro_amp.csv` (column K_sig = K_rv / its error):

- Astrometric-only rows (52 usable): **every one** has |K_sig| >= 3 (smallest 3.05). 29 are positive and **23 are
  negative**. So Gaia's velocities detect the orbit at the TESS period in 52 of 52 cases, but in 23 the star moves
  in anti-phase with the TESS ephemeris. A1 counted only positive signals, and A2 correlated signed values; both
  failures come from those 23 rows. This was not foreseen in the pre-registration.
- Rows with a Gaia astrometric+spectroscopic solution (35): 13 positive, 20 negative, 2 with |K_sig| < 3.
- In all, **43 of 85 significant velocity signals (51%) are in anti-phase.** For the negative rows |K_rv| is
  close to K_ast0 (for example TOI-5761.01: 35.87 +/- 0.38 against 35.07 km/s; TOI-6936.01: 72.91 +/- 1.60
  against 70.64 km/s), so these are the same orbits, seen from the other side.

A negative K_rv means the TESS dip happens when the Gaia star is **in front** of its companion: the dip is the
eclipse (occultation) of the companion, not a transit across the star. A dark planet or brown dwarf can never do
this, so every anti-phase row is an eclipsing binary in which the eclipsed body gives off light.

### Independent check with Gaia DR3 orbits

Three anti-phase rows also have a Gaia DR3 single-lined spectroscopic orbit (period, time of periastron,
eccentricity, argument of periastron), fitted by Gaia's pipeline from an earlier, smaller set of epochs and not by
our code. From each orbit we computed where the two conjunctions fall and where the TESS dip falls
(`data/toi-astro-amp/antiphase_dr3_sb1_check.csv`):

| TOI | TESS dip (mean anomaly) | DR3: star in front | DR3: companion in front |
|---|---|---|---|
| 6936.01 | 332.8 deg | 333.2 deg | 150.9 deg |
| 5761.01 | 45.9 deg | 44.1 deg | 228.1 deg |
| 5372.01 | 304.0 deg | 314.3 deg (DR3 omega error 10 deg) | 95.5 deg |

All three dips fall on the conjunction where the Gaia star is in front, as the DR4 epoch fit said.

## What the anti-phase systems are (interpretation, not graded)

Two kinds of system can put a TESS dip at the star-in-front conjunction:

1. **Eccentric orbits that eclipse at only one conjunction.** Near edge-on, the conjunction closer to periastron can
   eclipse while the other misses, and which one it is depends on the orientation, so about half show only the
   companion's eclipse. The companion's eclipse is shallow (its share of the light), which looks like a planet;
   the deep transit that would have marked it as a binary never happens. TESS candidate lists filter out systems
   with two visible eclipses, which should enrich them in exactly these. Many anti-phase rows are eccentric
   (Gaia e 0.5 to 0.8 for TOI-334.01, 1764.01, 2271.01, 4807.01, 5225.01, 5643.01).
2. **Near-circular orbits with a small, hot, dark companion.** In a circular orbit both conjunctions eclipse. If the
   companion were an ordinary star, the eclipse with the companion in front would be the deeper one, and TESS's
   dip would be in phase. A dip at the star-in-front conjunction of a near-circular orbit therefore needs a
   companion that is tiny, much hotter per unit area than the star, and faint overall: a **white dwarf**.

Six anti-phase systems have a dark companion of 0.5 to 1.0 solar masses, as massive as the star or more, on a
near-circular or short orbit, and a dip as long as a point-like body crossing behind the star would take. Gaia's
photocentre moves as if the companion gave no light (q close to 1), and a main-sequence star that massive would
outshine an M or K dwarf. They are white dwarf candidates (`data/toi-astro-amp/wd_candidates.csv`):

| TOI | TFOP | P (d) | Gaia e | star (Msun) | dark companion (Msun) | K_rv (km/s) | TESS dip |
|---|---|---|---|---|---|---|---|
| 6936.01 | FP | 10.299 | 0.09 (DR3 0.02) | 0.67, K5 dwarf | 1.03 | -72.9 +/- 1.6 | 4.2 ppt, 2.0 h |
| 5761.01 | APC | 19.545 | 0.04 (DR3 0.02) | 0.90, K0 dwarf | 0.58 | -35.9 +/- 0.4 | 4.1 ppt, 3.5 h |
| 6493.01 | APC | 3.067 | 0.14 | 0.57, M0 dwarf | 0.55 | -72.5 +/- 3.5 | 3.5 ppt, 1.5 h |
| 7689.01 | PC | 1.482 | 0.28 | 0.22, M4 dwarf | 0.60 | -125.9 +/- 7.7 | 27 ppt, 0.34 h |
| 7723.01 | PC | 6.334 | 0.09 | 0.56, M0 dwarf | 0.60 | -58.4 +/- 17.5 | 10 ppt, 1.8 h |
| 6225.01 | APC | 8.556 | 0.12 | 0.44, M3 dwarf | 0.51 | -43.7 +/- 10.7 | 12 ppt, 1.9 h |

Durations: a point-like body behind the star gives central durations of 2.2 h (TOI-6936), 3.3 h (5761), 1.45 h
(6493), 0.55 h (7689) and 1.8 h (7723) from the Gaia masses and TIC radii, against 2.0, 3.5, 1.5, 0.34 and 1.8 h
observed: consistent, with TOI-7689 at impact parameter about 0.8. The depths need white dwarfs of roughly
6,000 to 16,000 K (Planck ratios in the TESS band; a 1.03 Msun white dwarf behind TOI-6936's K dwarf needs about
15,000 K).

GALEX (GUVcat AIS, checked 16 Dec after the hypothesis was written down, exploratory): TOI-6936 has NUV = 18.14
+/- 0.04 with G = 13.01 (NUV - G = 5.1, about two magnitudes bluer than a lone K5 dwarf's photosphere), which fits
a 15,000 K white dwarf; its FUV = 20.44 +/- 0.18 is about three magnitudes fainter than such a white dwarf should
give, but carries an artifact flag (256). TOI-7723 has NUV - G = 5.5 and TOI-6225 6.4 (M dwarfs; chromospheric
activity can also do this). TOI-6493, 7689 and 5761 have no AIS source within 10 arcsec. No control sample has
been measured, so the UV is suggestive only.

What is known: TOI-6936.01 is already a TFOP false positive from its Gaia DR3 orbit (K 72 km/s); nobody has said
what the companion is. None of the six appears in the two December 2026 Gaia DR4 + TESS self-lensing searches
(arXiv:2612.16695 requires G < 13 and, below 50 days, companions above 1.2 Msun; arXiv:2612.19298 requires ten
TESS sectors and treats dips as ordinary eclipsing binaries). Web searches for the six TOI and TIC names found no
paper (16 Dec 2026).

## TOI-6852.01

TOI-6852.01 is in the low-significance group (Gaia orbit significance 6.76) and its velocity signal is positive
(K_rv = 5.65 +/- 1.13 km/s, 5.0 sigma, status "verified"), with q = 1.59. A4 says weak Gaia orbits overstate the
wobble by about 44% in the median, which explains why Gaia's astrometric mass (about 98 MJup) runs above the
velocity mass (59.7 MJup in `toi_astro_amp.csv`). The velocity mass of about 60 MJup stands as the better estimate;
a TFOP spectroscopic orbit is the test.

## Next

A pre-registered light-curve test of the white dwarf hypothesis (`findings/2026-12-16-toi-wd-conjunction-prereg.md`):
a white dwarf predicts a small, signed flux change at the other conjunction (self-lensing brightening for TOI-6936
and 5761, a tiny white-dwarf transit for TOI-6493 and 7689). Also wanted: a multi-band light curve of TOI-6936's
dip (a 15,000 K white dwarf's eclipse should be about six times deeper in g than in i).
