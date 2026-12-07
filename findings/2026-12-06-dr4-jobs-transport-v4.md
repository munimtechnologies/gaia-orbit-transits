# Dated deviations, 6 December 2026: transport v4 for two DR4 jobs, and a test fix for a3-period

MV2, Munim, Inc. Made with AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0.

None of these changes touches a selection rule, threshold, fit, prediction or grading rule. The frozen analysis
modules are fetched unchanged from this repository and imported as they are.

## dr4-transit-rv (frozen dr4_transit_rv.py 0.1.0; pre-registration findings/2026-12-02-dr4-transit-rv-prereg.md)

- v3 ran 12 h (5 Dec 09:20 - 21:28 UTC, Blade) and was killed at its timeout with no output, printing only heartbeats.
- Cause (our reading): ARI Heidelberg does not serve the bulk epoch table gaiadr4.rvs_epoch_parameters_single
  (its tap_schema lists 58 gaiadr4 tables on 6 Dec, not that one), so the frozen code falls back to per-star DataLink.
  The frozen DataLink URL asks for DATA_STRUCTURE=DATAMODEL_STANDARD, which the ESA data server answered with
  HTTP 500 in our earlier hand checks (DATAMODEL_GAIA worked). Each failing star costs 4 tries and 225 s of sleep, so
  1,007 candidates need about 63 h.
- v4 (runbook/dr4-transit-rv-v4/run_transport_v4.py): table queries ARI first, then ESA; per-star DataLink tries
  DATAMODEL_GAIA, then DATAMODEL_STANDARD, 3 tries each with short sleeps; column names are mapped to the frozen ones
  only if the server uses an alias (tested in test_transport_v4.py). Before the search it runs a probe on TOI-2836
  (Gaia DR4 5595993948897473280, already fitted by hand): at least 30 epochs and a 5-12 km/s amplitude at the TESS
  period, or the job stops at once and saves the raw reply. ESA outages are waited out for up to 2 h.

## toi-dr4-orbits (frozen toi_dr4_orbits.py 0.1.0; pre-registration findings/2026-12-02-toi-dr4-orbits-prereg.md)

- v3 (ESA only) ran 12 h (5 Dec 12:56 - 6 Dec 00:58 UTC) and was killed at its timeout; ESA answered most per-TOI
  cone queries with HTTP 503, and the frozen cone fallback drops a TOI silently after 3 failures.
- v4 (runbook/toi-dr4-orbits-v4/run_transport_v4.py): the frozen upload cross-match goes to ARI, then ESA, each chunk
  an async job with up to 45 min; the cone fallback (same ADQL) alternates ARI and ESA, up to 6 tries per TOI, and
  RECORDS every TOI that still fails in toi_dr4_failed_cones.json. If any TOI fails, the grade will report how many and
  whether the result could change.

## a3-period (a3_period.py 0.1.0; pre-registration findings/2026-12-05-a3-period-prereg.md)

- v1 (Tango, 6 Dec 08:18 UTC) stopped at its unit tests: test_mask_windows expected all three synthetic epochs to be
  masked, but one sits half an orbit from the masked window and is correctly kept. The test was wrong, not the code.
- v2: only the test changed (now checks the exact mask, a two-window mask and the window edge). a3_period.py is the v1
  code unchanged, and it has still never been run on data.
