# Pre-registration: brown dwarfs that eclipse their stars, found and weighed by Gaia DR4 alone (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Frozen 2 Dec 2026, the evening (UTC) of Gaia DR4 release day.
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0; code Apache-2.0.
Code: dr4_eclipsing_bd.py 0.1.1 (see Amendment 1) + test_dr4_eclipsing_bd.py (standard library only). Job: runbook/dr4-eclipsing-bd-v1.

## State of knowledge when frozen
- No row of the tables below had been seen by MV2 for this search. Both Gaia DR4 TAP services were unreachable or
  rate-limited while this was written (ARI Heidelberg: timeouts, then connection refused; ESA: HTTP 429).
- Seen before: the 81 rows of gaiadr4.vari_planetary_transit x nss_two_body_orbit (findings/2026-12-02-toi2836-
  gaia-dr4-mass.md), which are a different catalogue (Gaia's transit search, not its eclipsing-binary search).
- Column names and time origins are from the Gaia DR4 data model pages (gea.esac.esa.int/archive/documentation/GDR4,
  read 2 Dec 2026): vari_eclipsing_binary.reference_time is BJD(TCB) - 2455197.5 and the primary eclipse phase is
  relative to it; nss_two_body_orbit.t_periastron and eclipse_time_primary are days from gaia_source.ref_epoch
  (J2017.5 in DR4); DR4 has EclipsingSpectroSB1 solutions (joint light + velocity fits with inclination);
  FLAME masses are in gaiadr4.ap_xp.

## Prior work (searched 2 Dec 2026)
- "Verification of Gaia DR3 Single-lined Spectroscopic Binary Solutions With Three Transiting Low-mass
  Secondaries", AJ 2023, doi:10.3847/1538-3881/ad0135 (arXiv 2310.07936): Gaia DR3 SB1 orbits consistent with brown-dwarf mass x the
  TOI list and the TESS EB catalogue -> TOI-2533 b (72 MJup) and two very-low-mass stars. Our search uses Gaia's own
  DR4 eclipse catalogue and Gaia's own DR4 eclipsing-spectroscopic solutions, so it needs no TESS detection.
- Gaia Collaboration, Arenou et al. 2023 (DR3 multiplicity): built EB + SB combined solutions in DR3.
- Our own DR3 screen (eblm_screen.py, README "EBLM"): 1,408 DR3 SB1 x EB pairs at 1%; no brown-dwarf-mass eclipser.
- Gaia DR4 papers (2 Dec 2026): Binnenfeld et al. (transit candidates), Sozzetti et al. (exoplanet candidates),
  Segransan et al. (brown-dwarf desert, astrometric, within 200 pc). Full texts were not readable to us (A&A 403);
  the ESA summary pages do not mention eclipsing brown dwarfs from SB1 x EB. To be re-checked before any claim.
- The pre-registered TOI x DR4 census (findings/2026-12-02-toi-dr4-orbits-prereg.md) covers TESS candidates; this
  search covers everything Gaia itself saw eclipse, TOI or not.

## Method (frozen in code)
Path B. gaiadr4.vari_eclipsing_binary JOIN nss_two_body_orbit (semi_amplitude_primary not null), solution types
SB1, SB1ScanAngleK1, SB1ScanAngleK12, AstroSpectroSB1, one row per source. Period match: (1/frequency) / period
within 0.1% of 1, 2 or 1/2. Gates for a brown-dwarf candidate:
- B1 ratio 1 or 2 (ratio 1/2 means two equal eclipses per orbit, i.e. a luminous companion);
- B2 K / sigma_K >= 5;
- B3 the eclipse model has an eclipse (not ELLIPSOIDAL) with a primary depth;
- B4 primary eclipse within 0.05 orbits of the velocity conjunction with the primary behind, timing error <= 0.05;
- B5 eclipsing-body radius R2 = R1 sqrt(1 - 10^(-0.4 depth)) <= 0.20 Rsun;
- B6 for ratio 1: secondary depth <= 0.10 x primary depth (or no secondary);
- B7 host radius <= 2.0 Rsun and not a giant.
Path A. nss_two_body_orbit EclipsingSpectroSB1 solutions. Gates: A1 K/sigma_K >= 5; A2 g_luminosity_ratio <= 0.01
(or null); A3 dwarf host as B7; A4 and A5 added by Amendment 1 below. Mass uses Gaia's inclination.
Mass: K, P, e, sin i (1 for path B; it eclipses) and host mass from FLAME (ap_xp), else an approximate dwarf colour
relation (flagged). Brown dwarf = 13-80 MJup.
Second check, every brown-dwarf candidate that passes its gates (up to 400, highest K/sigma_K first): Gaia DR4 epoch
velocities (DataLink EPOCH_PARAMETERS_RVS_SINGLE, valid epochs only) fitted with the photometric period and primary
eclipse time held fixed, v = gamma + a sin 2 pi phi + b cos 2 pi phi. Pass: >= 8 epochs, delta chi2 (vs constant)
>= 25, |b| / sigma_b <= 3, K = -a > 0. For path B the ephemeris comes from Gaia photometry, independent of the
velocity orbit; for path A it comes from the same joint fit (stated as not independent).
Controls: period-matched systems within 3" of a NASA Exoplanet Archive pscomppars host with the period within 1%.

## Predictions (graded by the code, except H5)
- H1: path B finds >= 1,500 period-matched pairs.
- H2: shuffling eclipse periods among the joined pairs (1,000 times) gives < 1% as many matches as observed.
- H3: of ratio-1 path-B matches with K/sigma_K >= 5, an eclipse in the model and a gradable timing test, >= 75% have
  the primary eclipse within 0.05 orbits of the velocity conjunction.
- H4: >= 3 brown-dwarf-mass companions pass every gate of their path and the epoch-velocity check.
- H5 (by hand, after the job): >= 1 H4 candidate has no published companion mass (SIMBAD, ExoFOP, NASA Exoplanet
  Archive, arXiv/ADS searched by Gaia, TIC and catalogue names).
- H6: of the controls, >= 80% have a Gaia mass within 3 sigma of the published one (needs >= 3 controls).

## Amendment 1 (2 Dec 2026, evening; after the text above was written, before any job ran or anything was public)
When ARI came back, we took one exploratory look at path A only: the 23 EclipsingSpectroSB1 solutions with K < 20
km/s and g_luminosity_ratio < 0.02 (ARI TAP). Nine have K = 2.2-6.7 km/s at P = 0.68-1.53 d around F-type stars
(BP-RP 0.35-0.68), which taken at face value means 13-35 Jupiter masses. Their Gaia DR4 vari_eclipsing_binary rows
say otherwise: primary eclipses 0.045-0.81 mag deep and, in eight of nine, secondary eclipses 0.5-0.9 times as deep,
i.e. luminous stellar companions whose blended lines make K far too small. One is the known variable ASAS
J084356-1133.5 (VSX: EA/EL, P = 0.792833 d, 0.14 mag). Gaia's g_luminosity_ratio did not flag them (0.0007-0.019).
Data: data/dr4-eclipsing-bd/exploratory_path_a_lowk.csv.
Change (code 0.1.1, stricter only): path A now also reads the vari_eclipsing_binary row and must pass
A4 (R2 from the primary depth <= 0.20 Rsun) and A5 (secondary depth <= 0.10 x primary). A path-A source with no
Gaia eclipse depth cannot become a candidate. Path B, every threshold and H1-H6 are unchanged. Nothing about path B
rows was seen. A unit test pins that 1236249956118497152 (naive mass ~27 MJup) is rejected.
Side result, exploratory: low K plus a low g_luminosity_ratio in a DR4 EclipsingSpectroSB1 solution is not by itself
evidence of a substellar companion; the eclipse depths must be checked.
Access note: ARI's gaiadr4 schema has no ap_xp (FLAME); the job tries ESA for FLAME masses and otherwise uses the
frozen colour relation.

## What would count
A brown dwarf is only called a candidate in public if it passes H4's gates; only "new" after H5's search; and only
"confirmed" by spectroscopy from another instrument, which this search cannot provide. Failures are reported as
failures. Any change to code or thresholds after the data are seen is a dated deviation in a new findings file.
