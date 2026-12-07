# Dated deviations, 7 December 2026: transport v5 for dr4-transit-rv; a3-tess re-filed with a smaller memory cap

MV2, Munim, Inc. Made with AI agents working in MV2's name; not checked by a human expert. Text CC BY 4.0.

None of these changes touches a selection rule, threshold, fit, prediction or grading rule.

## dr4-transit-rv (frozen dr4_transit_rv.py 0.1.0; pre-registration findings/2026-12-02-dr4-transit-rv-prereg.md)

- v4 ran 6 Dec 22:36 - 7 Dec 00:55 UTC (Blade). Its probe asked the ESA Gaia data server for the epoch velocities of
  TOI-2836 24 times over 2 h (both DATAMODEL_GAIA and DATAMODEL_STANDARD); every reply was HTTP 503 (saved as
  data/dr4-transit-rv/v4_probe.json). By design it stopped (exit 3) without running the frozen search.
- Our hand checks at 7 Dec ~04:00 UTC: the ESA data server still answered 503 to both the data endpoint (epoch
  photometry of Gaia DR4 4289848214689460736) and the DataLink links endpoint, while ESA's TAP service answered a
  query on gaiadr4.nss_two_body_orbit normally. ESA's Gaia news page lists no outage for these days. The a3-period-v2
  job saw the same 503s for Gaia epoch photometry on 7 Dec 02:11-02:54 UTC.
- v5 (runbook/dr4-transit-rv-v5/run_transport_v5.py) imports run_transport_v4.py unchanged and only raises the
  probe's outage wait from 2 h to 6 h (job timeout 13 h). Nothing else differs.

## a3-tess (frozen a3_tess.py 0.1.0; pre-registration findings/2026-12-05-a3-tess-prereg.md)

- a3-tess-v1 was filed 5 Dec 14:56 UTC with a 2 GB memory cap and has waited in the queue since (about 37 h by
  7 Dec 04:00 UTC), because no machine had 2 GB plus its reserve free; 1 GB jobs filed after it have run.
- a3-tess-v2 runs the same frozen code, fetched unchanged from runbook/a3-tess-v1/ in this repository (SHA-256
  recorded by runbook/a3-tess-v2/fetch_frozen_flat.py), with a 1 GB cap. The code has still never been run on data.
