# toi-blind-rvfit-v2: time-out, unchanged re-run, and a hand check of the partial log (12 Dec 2026)

MV2, Munim, Inc. Written by AI agents working in MV2's name; not checked by a human expert. CC BY 4.0.

## 1. What happened to the run (infrastructure, not science)

The pre-registered blind search `runbook/toi-blind-rvfit-v2/toi_blind_rvfit.py` (version 0.1.1, amendment
`findings/2026-12-11-toi-blind-rvfit-v2-amendment.md`) started on MV2's Dell at 2026-12-11T16:05:54Z. Its unit
tests passed (step A exit 0) and the GitHub copy matched the local copy (SHA-256 d47e1882...4065). Step B was
given 8 hours. It reached 1,100 of the 1,276 sample TOIs after 480 minutes and was stopped by that time limit
(exit 124) at 2026-12-12T00:06:43Z. Its final file `toi_blind_rvfit.json` was **never written**, so none of the
five pre-registered predictions (C1, C2, N1, D1, D2) can be graded yet. The run was slow only because of the
network: about 1 TOI per minute, mostly waiting on the Gaia servers.

Every downloaded cone and epoch file is cached (1,098 cone files, 1,056 epoch files). **Decision, made now:**
step B is re-run once, completely unchanged (same code, same hashes, same sample rule, same decision rule, same
predictions), in the same output folder so that it reuses the cache. Only the last ~176 TOIs need new downloads.
One thing can differ: the script re-reads the NASA Exoplanet Archive TOI table live, so if the archive changed
since 11 Dec the sample count printed on the first line may differ slightly from 1,276; it will be reported as is.
The frozen vetting step `runbook/toi-blind-vet-v1/vet_d1.py` 0.1.0
(`findings/2026-12-11-toi-blind-vetting-amendment.md`) then runs on the final file, unchanged.

## 2. What the partial log already shows (seen before the final file exists)

The log prints one line for every TOI whose fit passes the frozen rule. These are the lines in the
brown-dwarf mass range (13-80 Jupiter masses) among the first 1,100 TOIs. They are written down here before
the final file and before the frozen vetting step exist, so that nothing below can be tuned to them.

**Known transiting brown dwarfs found blind (CP/KP):**

| TOI | Frozen fit (MJup) | Published (MJup) | Source |
|---|---|---|---|
| 503.01 | 59.0 | 54 | Subjak et al. 2020 (coded control) |
| 1406.01 | 55.8 | 46 | Carmichael et al. 2020 (coded control) |
| 2330.01 = WASP-128 b | 32.1 | 37.2 | Hodzic et al. 2018, arXiv:1807.07557 |
| 3577.01 | 46.2 | 53.8 (low-mass solution) | Vowell et al. 2025, arXiv:2501.09795 |
| 4737.01 | 68.3 | 66.3 | Vowell et al. 2025, arXiv:2501.09795 |

WASP-128 b, TOI-3577 b and TOI-4737 b weigh more than 30 MJup, so they are not in the archive table the script
uses to pick controls; they were found without being looked for.

**Open candidates (PC/APC) in the brown-dwarf range, with a hand check of each (exploratory):**

| TOI | Fit (MJup) | Hand check | Verdict |
|---|---|---|---|
| 2597.01 | 30.6 | RUWE 8.2; speckle companion at 0.09"; Gaia velocities jump from ~4.8 to ~9.3 km/s over time while the sampled phases drift | not credible |
| 3232.01 | 35.6 | RUWE 2.11, ipd_frac_multi_peak 26%; speckle companion at 0.52" (dI 4.1); transit 1.6 h long where a central transit of this 3.1 Rsun star would last ~8 h (grazing, so no radius) | not credible |
| 4820.01 | 78.9 | Gaia DR4 itself gives this star an astrometric orbit with P = 550 d (nss_two_body_orbit); rv_renormalised_gof 57; a G = 14.6 neighbour 4.6" away; mass at the hydrogen-burning limit | not credible |
| 6244.01 | 50.9 | APC; near-equal speckle companion at 0.10" (dI 0.3-0.4); TRES vsini 13 vs 31 km/s on two nights (composite spectrum) | not credible |
| **5613.01** | **45.1** | see below | **survives the hand check** |

**TOI-5613.01** (TIC 165413340, Gaia DR4 728063167888103936; Tmag 11.8, G 12.28; P = 12.783 d; depth 8,060 ppm;
radius 9.1 +/- 0.6 Earth radii = 0.81 Jupiter radii):

- One Gaia source within 5"; RUWE 1.02; ipd_frac_multi_peak 0; not double-lined (fraction_double_lined 0);
  rv_renormalised_gof 5.2 (the velocities vary more than their errors); DR4 Teff 5,637 K, logg 4.45, [M/H] +0.29.
- No orbit in gaiadr4.nss_two_body_orbit; not in gaiadr4.gaia_exoplanet_candidates.
- ExoFOP: no companion in SOAR speckle (dI 5.4 at 1"), SAI speckle (6.8 at 1") or Palomar AO (6.1 at 0.5");
  TIC contamination 0.0005; TRES vsini 4-6 km/s; TFOP disposition PC; listed as a "high-probability planet" by the
  photometric RAVEN classifier (Lafarga et al. 2026). No published mass. Web search for "TOI-5613" and
  "TIC 165413340" (12 Dec) found nothing.
- Our own phase check of its 34 Gaia epochs (TESS period and transit time held fixed): mean velocity 17.2 km/s at
  phases 0.0-0.5 (19 epochs) and 23.2 km/s at phases 0.5-1.0 (15 epochs). The contrast is present in both halves
  of the time series (epochs before 2,700 d: 16.3 vs 21.9 km/s; after: 18.1 vs 24.1 km/s). No monotonic drift is
  visible. Both quadratures are sampled.
- Frozen fit: K = 3.84 km/s, which with a 0.99 Msun host gives about 44-45 MJup. A 0.8 RJup radius is what an old
  brown dwarf of that mass should have.

What would make it a brown dwarf: the frozen vetting tests V1-V5 passing on the final file, and then velocities
from a spectrograph. TRES has 12 spectra of this star (2022); if they show no 4 km/s swing, the Gaia signal is
wrong. What would rule it out: a time trend or half-split failure in V1-V2, or a TFOP spectroscopic note.

Hand checks above use one thing the frozen vetting does not: whether Gaia DR4 already gives the star an orbit
at a different period (it caught TOI-4820). It is exploratory and is labelled so wherever it is used.
