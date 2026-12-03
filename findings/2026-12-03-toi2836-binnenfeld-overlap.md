# TOI-2836.01: correction and credit. Binnenfeld et al. (2026) published the Gaia DR4 velocity detection first (2026-12-03)

MV2, Munim, Inc. (mv2@munimtech.com). Written 3 Dec 2026, ~11:20 UTC. Made with AI agents working in MV2's name;
no human expert has checked it. Text CC BY 4.0.
Corrects: findings/2026-12-02-toi2836-gaia-dr4-mass.md (v0.119.0), findings/2026-12-02-toi2836-epoch-rv-check.md
(v0.121.0) and the article https://www.munimtech.com/research/gaia-dr4-weighs-tess-candidate-toi-2836 (live
2 Dec 2026 22:44 UTC). The numbers in those notes are unchanged; what changes is who was first with what.

## What was wrong
Both notes and the article said that Binnenfeld et al. (2026), "Gaia Data Release 4: New transiting planet
candidates and Gaia's view of known exoplanets", vets candidates with photometry only and "does not name
TOI-2836". That was read from the abstract. The full text (arXiv:2612.03385, posted 2 Dec 2026 08:21:51 UTC;
received by A&A 26 Aug 2026, accepted 29 Nov 2026) says otherwise. Read on 3 Dec 2026 ~11:00 UTC:

- Sect. 4.2 ("RV flags and noteworthy cases"): "The RV analysis also identified six additional systems with
  evidence against a planetary interpretation": TOI-2757, TOI-2836, TOI-3793, TOI-4244, TOI-5768, TOI-6115.
  For these they "fit circular RV models at the periods reported by TESS", with amplitude, phase and systemic
  velocity free. TOI-2836 is one of the three examples plotted in their Fig. 13.
- Their Table 1 row for TOI-2836: N_RV = 39, K_circ = 8.44 +- 0.66 km/s, GLS false-alarm probability ~1e-10,
  conjunction offset delta-phi = -0.010 +- 0.012 orbits from the TESS transit.
- They give no companion mass and do not call it a brown dwarf or a star; the 13 MJup line "served as a
  reference rather than a uniform rejection threshold", and Sect. 6.2 calls the six "possible massive companions".
- Their Table 2 also lists TOI-2836 (entry 475, Gaia DR4 5595993948897473280, G = 11.82) among previously
  reported hosts recovered by Gaia's transit search.

## Side by side (same 39 Gaia DR4 epoch velocities, same circular model at the TESS period)
| quantity | Binnenfeld et al. 2026, Table 1 (posted 2 Dec 08:21 UTC) | MV2, epoch-rv-check (2 Dec ~19:30 UTC; article 22:44 UTC) |
|---|---|---|
| velocities used | 39 | 39 |
| phase | free | fixed to the TESS transit time; out-of-phase term tested |
| K (km/s) | 8.44 +- 0.66 | 8.42 +- 0.65 |
| conjunction minus TESS transit | -0.010 +- 0.012 orbits | -0.74 +- 0.94 h = -0.0095 +- 0.012 orbits |
| companion mass | none given ("possible massive companion") | 76.5 MJup (68-85); 72 with Gaia's FLAME host mass |
| classification | "evidence against a planetary interpretation" | at the hydrogen-burning limit, not a planet |

The two fits agree to 0.02 km/s in K and to 0.0005 orbits in phase. That is not an independent confirmation
(same data, same model) but it is an independent re-computation by different code, which is worth something.

## Who was first with what
- The detection of the velocity orbit in Gaia DR4 at the TESS period, and its phase agreement with the transit:
  Binnenfeld et al., by about 14 hours before MV2's article and by three days before it in acceptance date.
  Gaia DR4's own nss_two_body_orbit (K1 = 8.61 +- 0.70 km/s) and nss_masses (m2 lower bound 68 MJup) rows, released
  2 Dec 2026, are earlier still.
- A mass for the companion with the transit's inclination (76.5 MJup, 68-85), the comparison of that mass with
  Gaia's own 16th-percentile lower bound, the recovery of WASP-18 b and KELT-1 b as controls, and the timestamped
  prediction for the 2022 CHIRON spectra (v0.124.0): MV2, and as far as we can find, still first in public.
  The claim is reduced to exactly that.
- Priority case under state/priority-watch: (a) independent, no action beyond citing them. Nothing of ours could
  have been copied (their paper was accepted before our first note existed), and we had not read theirs.

## What changes in the published texts
- Article gaia-dr4-weighs-tess-candidate-toi-2836: the second paragraph, the prior-work entry, the "new" statement
  and the Limits callout are corrected, with a dated Changelog callout; title, numbers and figures unchanged.
- findings/2026-12-02-toi2836-epoch-rv-check.md: dated changelog section appended; body unchanged.
- findings/2026-12-02-toi2836-gaia-dr4-mass.md: unchanged in this commit; this note is its correction of record.
- The ExoFOP draft (not posted) now cites Binnenfeld et al. Table 1.

## Lesson
The Limits callout of the article said the full text of this paper "was not checked". It was the one paper whose
full text had to be read before claiming "does not name TOI-2836". Rule from now on: before any "first" or
"does not" claim about a specific paper, read its full text (arXiv HTML works through the reading tool; search the
text for the object's name), not the abstract.

## Also prior work now for the queued TOI census (toi-dr4-orbits-v1, prediction P3)
Binnenfeld et al. Table 1 flags five more TOIs with Gaia velocity orbits at the TESS period: TOI-2757
(K 16.19 +- 6.05 km/s), TOI-3793 (22.60 +- 7.12), TOI-4244 (10.42 +- 2.10), TOI-5768 (9.94 +- 2.32), TOI-6115
(27.85 +- 4.54). Their Table 3 removes 86 sources from the new-candidate group, 55 of them on "RV evidence for a
stellar-mass companion". Any MV2 article on that census must cite both and claim only what the census adds:
masses, classes, the shuffle null, the controls and the fixed-ephemeris checks.
