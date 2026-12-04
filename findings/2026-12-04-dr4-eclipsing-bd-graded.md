# Graded: brown dwarfs that eclipse their stars, found and weighed by Gaia DR4 alone (2026-12-04)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0; code Apache-2.0.
Pre-registration: [findings/2026-12-02-dr4-eclipsing-bd-prereg.md](2026-12-02-dr4-eclipsing-bd-prereg.md) (frozen 2 Dec 2026,
code `dr4_eclipsing_bd.py` 0.1.1 after Amendment 1, before any job ran).

## The run
- Job `dr4-eclipsing-bd-v2` (id d7168de7495d), MV2's Dell, sealed `python:3.12` container, 1 CPU, 1 GB.
  4 Dec 2026 09:00:45 to 14:06:31 UTC. All steps exit 0; unit tests passed.
- The frozen code was fetched unchanged from this repository's main branch:
  `dr4_eclipsing_bd.py` SHA-256 `9b6c1abeb1ba5be8d9a1611d3604fe70ada47be5d6e689bdf01b18efae3f511f`,
  `test_dr4_eclipsing_bd.py` `9e607e57fe3ea9330f2887bce9beabf1518a03b88996e992499392b6f190bd46`.
- v1 (2 Dec) was killed by the host after 3.5 h with no output (exit 143); v2 is the same code with `python -u`.
- Both queries went to the ESA Gaia archive by the frozen fallback (ARI Heidelberg timed out / refused), with FLAME
  masses from `gaiadr4.ap_xp`.
- Outputs, unedited: [data/dr4-eclipsing-bd/](../data/dr4-eclipsing-bd/) (`dr4_ebd_summary.json`,
  `dr4_ebd_pairs_b.csv`, `dr4_ebd_rvfits.json`, job stdout). `dr4_ebd_candidates.csv` and `dr4_ebd_controls.csv` are
  empty files. `dr4_ebd_path_a.csv` (5,747 rows) and the two raw query tables are over the 2 MB publish limit; a
  compressed copy of path A comes from the follow-up job below.

## Grades (frozen rules)

| | Prediction | Result | Grade |
|---|---|---|---|
| H1 | path B finds >= 1,500 period-matched SB1 x EB pairs | 2,737 (ratio 1: 2,399; 2: 168; 1/2: 170) of 4,254 joined | **PASS** |
| H2 | shuffled periods give < 1% as many matches | 6.0 on average (0.22%) | **PASS** |
| H3 | >= 75% of gradable ratio-1 pairs have the primary eclipse within 0.05 orbits of the velocity conjunction | 205 / 338 = 60.7% | **FAIL** |
| H4 | >= 3 brown-dwarf-mass companions pass every gate and the epoch-velocity check | 0 pass the gates (none reached the velocity check) | **FAIL** |
| H5 | >= 1 H4 candidate has no published mass | no H4 candidates | **not gradable** (counts as not met) |
| H6 | >= 80% of known-planet controls within 3 sigma | 0 controls matched | **not gradable** |

**Headline: Gaia DR4's eclipsing-binary products, on their own and under these pre-registered gates, give no
eclipsing brown dwarf.**

## Where every brown-dwarf-mass companion went

**Path B (Gaia SB1 orbit x Gaia eclipsing-binary light curve, same period).** Three of the 2,737 matched pairs have a
brown-dwarf mass at face value. All three fail the eclipse-size gate (B5) and the timing gate (B4):

| Gaia DR4 source_id | P (d) | K (km/s) | m2 sin i (MJup) | primary depth (mag) | R2 from depth (Rsun) | eclipse - conjunction (orbits) |
|---|---|---|---|---|---|---|
| 1016396623254677632 | 0.78970 | 12.41 | 75.3 | 0.0240 | 0.33 | +0.020 +- 0.068 (error too large to grade) |
| 1707530498396516992 | 0.60750 | 9.45 | 41.3 | 0.186 | 0.72 | -0.085 +- 0.037 |
| 2996952214064705536 | 1.02208 | 7.68 | 55.9 | 0.0545 (secondary 0.0353) | 0.82 | -0.452 +- 0.052 (error too large to grade) |

(P is Gaia's spectroscopic period; the eclipse periods agree within 0.1%.) Each eclipse is too deep for a body of
brown-dwarf size (<= 0.20 Rsun) in front of its host, so the low K is far more likely a blend of two stellar spectra
than a light companion. Dropping the timing gate B4 entirely would not change H4: all three still fail B5.

**Path A (Gaia's own joint eclipse + velocity solutions, EclipsingSpectroSB1).** Of 5,747 solutions, 289 (5.0%)
imply a substellar companion at face value with Gaia's own inclination: 234 of brown-dwarf mass (13-80 MJup) and 55
below 13 MJup. None survives:
- all 289 fail A4: 3 have no Gaia eclipse depth, and the other 286 need an eclipsing body of **0.33 Rsun or more**
  (smallest: 0.327 Rsun, source 5602433547984378752), i.e. a star, not a brown dwarf;
- 283 of 289 fail A2: Gaia's own fitted G-band luminosity ratio of the companion is above 0.01, which no brown dwarf
  next to an F/G star can reach;
- the 6 that pass A2 (luminosity ratio 0.0007-0.0100) all show a secondary eclipse 0.50-0.91 times as deep as the
  primary (fail A5): near-twin stars, for which Gaia's luminosity ratio is plainly wrong. One of them,
  1236249956118497152, is the case already flagged in Amendment 1;
- 271 fail A5 and 201 fail the dwarf-host gate A3.

So 289 of 289 substellar-mass EclipsingSpectroSB1 solutions are contradicted by Gaia's own light curves.

## H3: why the timing test failed (exploratory, not graded)
A first look at `dr4_ebd_pairs_b.csv` (regex counts on all ratio-1 pairs with a timing error below 0.05, so close
to but not exactly the H3 pool): among orbits with Gaia eccentricity below 0.2, about 113 sit within 0.05 orbits of
the conjunction and about 12 between 0.05 and 0.45 away; among orbits with e >= 0.2, about 90 sit within and 94
between. About 27 sit near half an orbit away. The misses are therefore concentrated in orbits Gaia calls
eccentric, many with periods under 2 days where tides should have made the orbit circular (e.g. P = 0.64 d, e = 0.30;
P = 0.98 d, e = 0.28). Two readings remain open: the eccentricities are spurious (blended lines distort the velocity
curve; the [DR4 validation paper](https://arxiv.org/abs/2612.02792), Sect. 10, notes the strongest disagreements with
the literature for "known SB2 treated as SB1 and low g_luminosity_ratio eclipsing binaries"), or the deeper Gaia
eclipse is sometimes the other conjunction (ESA's [DR4 known issues](https://www.cosmos.esa.int/web/gaia/dr4-known-issues)
list 686 eclipsing-spectroscopic solutions whose components must be swapped). Our frozen conjunction formula is
the standard one (true anomaly 90 deg - omega) and is unit-tested; a sign error would not leave the circular orbits
aligned as they are.

Follow-up job `dr4-ebd-diag-v1` (exploratory, filed 4 Dec 2026 ~21:00 UTC, code in
`runbook/dr4-ebd-diag-v1/`) measures each H3-pool offset against both conjunctions, compares Gaia's photometric
secondary-eclipse phase with the phase its spectroscopic e and omega predict (a test of whether those eccentricities
are real), cross-matches the 289 substellar path-A solutions with ESA's two known-issue lists, and writes a
compressed copy of path A. It changes no grade.

## What it means
- Gaia DR4's eclipsing-binary table needs eclipses Gaia can see in about 70 epochs, and its SB1 orbits need bright
  stars; a brown dwarf's 0.5-1% transit rarely meets both. This negative result says Gaia's eclipsing products do not
  hand out eclipsing brown dwarfs, not that they are absent. The place to look is Gaia's transit-candidate table,
  which is what the re-filed `dr4-transit-rv` job does.
- A practical warning for anyone mining DR4: a low K in an EclipsingSpectroSB1 solution is not evidence of a
  substellar companion. In this release it never was: 289 of 289 such solutions have eclipses too deep for one.
- Brown dwarfs found so far with Gaia DR4 velocities in this repository (TOI-2836.01, TOI-4244.01) came through TESS
  candidates, not through Gaia's eclipsing-binary table.

## Re-filed jobs (dated deviations, transport only)
Two other frozen DR4 jobs failed on 4 Dec 2026 for infrastructure reasons, with no output:
- `toi-dr4-orbits-v1` (c1f482e33284): ARI Heidelberg left the upload cross-match QUEUED for 2 x 30 min; then killed
  (exit 143). Re-filed as `toi-dr4-orbits-v2`: the frozen `toi_dr4_orbits.py` 0.1.0 is fetched unchanged and a
  wrapper (`runbook/toi-dr4-orbits-v2/run_transport_v2.py`) only points its TAP host at the ESA archive.
- `dr4-transit-rv-v1` (6a38f9289b17): timed out after 8 h (exit 124) with no output; the frozen code tries ARI first
  with long timeouts. Re-filed as `dr4-transit-rv-v2`: frozen `dr4_transit_rv.py` 0.1.0 fetched unchanged; the
  wrapper (`runbook/dr4-transit-rv-v2/run_transport_v2.py`) sends table queries to ESA first, then ARI, with 2 attempts
  per route, and tries ESA first for the bulk epoch-velocity table.
No selection, threshold, fit, test or grading rule changed. Their pre-registrations and grades stand as written.

## Prior work checked (4 Dec 2026)
- Gaia Collaboration, DR4 catalogue validation, [arXiv:2612.02792](https://arxiv.org/abs/2612.02792), Sect. 10:
  qualitative statement that SB2s fitted as SB1 and low-luminosity-ratio eclipsing binaries disagree most with the
  literature. No count of substellar-mass EclipsingSpectroSB1 solutions; no eclipse-depth test.
- ESA, [Gaia DR4 known issues](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) (2 Dec 2026): 686 component
  swaps and 560 should-have-been-excluded EclipsingSpectroSBx solutions; nothing on spurious low-mass companions.
- Gaia Collaboration, brown-dwarf desert, [arXiv:2612.06171](https://arxiv.org/abs/2612.06171): astrometric
  brown-dwarf candidates (Gaia-BDASOI), not eclipsing ones.
- Binnenfeld et al., [arXiv:2612.03385](https://arxiv.org/abs/2612.03385): Gaia DR4 transit candidates and their
  velocities; not the eclipsing-binary table.
- Schmidt et al. 2023, [arXiv:2310.07936](https://arxiv.org/abs/2310.07936): the DR3 analogue through TESS.
- Stellar Loci XI, [arXiv:2611.16403](https://arxiv.org/abs/2611.16403), and El-Badry 2024,
  [arXiv:2403.12146](https://arxiv.org/abs/2403.12146): blended lines shrink K in SB1 fits (DR3).
- arXiv astro-ph.EP new listing of 4 Dec 2026 and web searches for Gaia DR4 eclipsing brown dwarfs /
  EclipsingSpectroSB1 brown dwarf: no paper reports a search for eclipsing brown dwarfs in Gaia DR4's eclipsing or
  eclipsing-spectroscopic solutions.
