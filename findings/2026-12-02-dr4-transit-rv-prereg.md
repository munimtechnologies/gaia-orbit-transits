# Pre-registration: every Gaia DR4 transit candidate weighed by Gaia's own epoch velocities (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2 Dec 2026, ~22 UTC, the evening of Gaia DR4 release day, before
the job below has run. Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0; code Apache-2.0. Code: dr4_transit_rv.py 0.1.0 + test_dr4_transit_rv.py (standard library only).
Job: runbook/dr4-transit-rv-v1/job.json.

## Question
Gaia DR4 lists 1,007 planetary-transit candidates found in Gaia's own photometry (gaiadr4.vari_planetary_transit;
488 of them new, per ESA's DR4 exoplanet summary). Gaia's pipeline fitted a spectroscopic orbit for only 81 of
them. But Gaia also publishes the star's individual RVS velocities (epoch RVs, new in DR4) for almost all of them.
**What do those velocities say each transiting body weighs?** Held to the transit period and transit time that
Gaia's own photometry measured, the velocities either swing in step with the transit (a mass) or do not (an upper
limit). The wow, if it works: a release-week mass or mass limit for every Gaia transit candidate, from Gaia alone,
including transiting brown dwarfs and stellar impostors that Gaia's orbit pipeline did not flag.

## What we had already seen (so the predictions are not blind to it)
- The 81 candidates with a pipeline orbit (nss_two_body_orbit), their periods and K (data/dr4-transit-orbits/
  transit_x_orbit.csv): 24 period matches, 21 with K > 10 km/s, plus WASP-18 b, KELT-1 b and TOI-2836.01.
- The 39 epoch velocities of TOI-2836 (Gaia DR4 5595993948897473280), fitted with the TESS ephemeris.
- Two counts from ARI TAP today: 1,007 rows in vari_planetary_transit; 992 of them have rv_nb_transits >= 8 in
  gaia_source. T1 below is therefore a pipeline check, not a discovery prediction.
- No epoch velocity of any other transit candidate.

## Prior work (searched 2 Dec 2026)
- Binnenfeld, Zucker, Mazeh et al. 2026 (A&A, doi:10.1051/0004-6361/202662746), Gaia DR4 transit candidates:
  vetted with Gaia and TESS photometry; the abstract reports no velocities or masses. Full text not readable (403).
- Gaia Collaboration, Sozzetti et al. 2026, DR4 exoplanet catalogue (ESA summary page): no transit vetting with
  velocities described.
- Tarrants & Mendes 2023 (arXiv 2310.12380): Gaia DR3 orbits vs TESS/K2 candidates (orbit table only, no epochs).
- Our own transit_rv_screen.py 0.1.0 (this repo, pre-DR4): used only summary RV statistics (radial_velocity_error,
  rv_chisq_pvalue), never epoch velocities or the transit phase.
- github.com/coracle-us/gaia-dr4: DR4 epoch astrometry for outer companions of known transiting giants; not this.
- Web search "Gaia DR4 transit candidates epoch radial velocities RVS companion mass vetting": nothing doing this.

## Method (frozen in code)
1. Sample: every vari_planetary_transit row (ARI Heidelberg TAP; ESA fallback), with gaia_source colour, parallax,
   magnitudes and RV counts, and any nss_two_body_orbit rows of the same source.
2. Epochs: Gaia DR4 per-transit RVS velocities, from the bulk table gaiadr4.rvs_epoch_parameters_single on ARI if it
   answers for at least half the expected sources, else DataLink EPOCH_PARAMETERS_RVS_SINGLE per source. Only
   rv_validity_flag = true and error > 0. Times as published (Gaia time, BJD(TCB) - 2455197.5, the same scale as
   transit_reference_time); the barycentric-correction column (<= ~0.002 d) is not added.
3. Fit: v = gamma + a sin 2 pi phi + b cos 2 pi phi, phi = (t - transit_reference_time) / transit_period, weighted
   least squares; K = -a. One clipping pass drops epochs with |resid|/err > 5 x max(1, 1.4826 median |resid/err|),
   only if at most 10% of epochs go. Error scale s = sqrt(max(1, chi2/dof)).
4. Status (needs >= 8 epochs): detection if (chi2_const - chi2) / s^2 >= 25; **in-phase** if detected,
   |b| / (sigma_b s) <= 3 and K > 0; anti-phase if the same with K < 0 (the transit would be at the other
   conjunction); out-of-phase if detected otherwise; else no detection, with K_up = max(K, 0) + 2 sigma_K s.
5. Mass: sin i = 1 (it transits), circular orbit, host mass from a dwarf colour relation (BP-RP; Pecaut & Mamajek
   table; ignores reddening; giants flagged). Classes: < 13 MJup planet-mass, 13-80 brown dwarf, >= 80 star.
6. Pipeline match: any nss_two_body_orbit period within 0.1% of the transit period at ratio 1, 2 or 1/2.
7. Null: the same fit at three wrong periods (0.7373, 1.2913, 1.6180 x P) with the same transit time.
8. Reported, not graded: the fit at 2P (two equal eclipses per orbit); counts of candidates whose 2-sigma limit
   excludes a stellar (>= 80 MJup) or any non-planetary (>= 13 MJup) companion.

## Predictions (graded by the code, thresholds frozen)
- T1: at least 850 of the 1,007 candidates have >= 8 valid epoch velocities (not gradable if > 5% of downloads fail).
- T2: of candidates with a pipeline single-lined orbit at ratio 1 and K/sigma_K >= 5, at least 90% are in-phase
  detections whose K agrees with the pipeline K within 3 sigma (needs >= 5). This checks our fit and the time scales.
- T3: at least 20 candidates with no period-matched pipeline orbit are in-phase detections with m2 >= 80 MJup
  (stellar impostors that Gaia's orbit pipeline did not flag).
- T4: among candidates with no period-matched pipeline orbit, the in-phase detection rate at the three wrong periods
  is below 20% of the rate at the transit period.
- T5: of candidates that are known planets (NASA Exoplanet Archive pscomppars within 3", period within 1%,
  mass < 13 MJup), at least 90% are not in-phase detections of >= 13 MJup (needs >= 10).
- T6: at least 1 candidate with no period-matched pipeline orbit is an in-phase detection of 13-80 MJup.
  Afterwards, by hand: each T6 object is searched (SIMBAD/VizieR, ExoFOP, NASA Exoplanet Archive, arXiv, web, by
  Gaia, TIC and catalogue names) before anything is called new.

## What would count
A body is only called a brown-dwarf candidate in public if it is an in-phase T6 detection that survives the hand
checks (host not a giant, no sign of a blended or double-lined spectrum, transit depth consistent with a body
<= ~0.2 Rsun); "confirmed" needs another spectrograph. Failed predictions are reported as failures. Any change to
code or thresholds after the data are seen is a dated deviation in a new findings file.
