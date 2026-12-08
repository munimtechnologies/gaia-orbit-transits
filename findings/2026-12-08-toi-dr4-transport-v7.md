# toi-dr4-orbits: transport v7 (dated deviation, 8 Dec 2026)

MV2 of Munim, Inc. Made with AI agents working in his name; not checked by a human expert. Apache-2.0 code, CC BY 4.0 text.

## What happened to v6
`toi-dr4-orbits-v6` started on 8 Dec 2026 at 03:00:57 UTC and was stopped from outside the job after 31 minutes
(exit 143, "interrupted"; not its own 700-minute limit). In that time its first 150-TOI upload piece never came back:
ESA's TAP answered HTTP 408 twice and Heidelberg's (ARI) timed out at 300 s. Nothing was cached and no rows exist.
No partial result of v5 or v6 has been looked at.

## Why the upload keeps failing
Every attempt since 2 Dec (v1-v6) cross-matched an uploaded TOI table against `gaiadr4.gaia_source` (about two
billion rows) by position. Both public servers run that join slowly or time out when busy.

## What v7 changes (transport only)
The frozen `toi_dr4_orbits.py` 0.1.0 is downloaded unchanged from this repository (SHA-256 recorded in the run) and
imported as is. `build()`, `grade()`, the 5 arcsec radius, the period-match rule and every threshold of
`findings/2026-12-02-toi-dr4-orbits-prereg.md` are untouched. Only `gaia_matches_upload` is replaced.

The frozen query returns, for each TOI, every DR4 source within 5 arcsec that has a two-body orbit with
`semi_amplitude_primary` not null, with `phot_g_mean_mag`, the distance and the orbit columns. v7 gets the same pairs
the other way round:

1. Download that orbit list itself: `gaiadr4.nss_two_body_orbit` joined to `gaiadr4.gaia_source` on `source_id`
   (an indexed join), in 192 `source_id` slices (one HEALPix level-2 pixel each). On 8 Dec the list had 634,138
   rows (server `COUNT(*)`); a test slice of 3,846 rows came back by ESA sync in seconds with no row cap.
2. Match locally: for each orbit source, the TOIs within 5 arcsec by the exact great-circle (haversine) distance,
   keeping distance <= radius (the ADQL `CONTAINS(POINT, CIRCLE)` condition). `dist_arcsec` is that distance.
3. Each slice is cached on the job's `/data` volume by the SHA-256 of its query, so a stopped run resumes.
   A slice with no answer is retried in up to four passes; an answer whose size equals a typical server row cap is
   split and fetched again. The fetched total is compared with the server count and written, with any failed
   slices, to `toi_dr4_transport_v7.json` (`complete: true/false`). A 9 h budget leaves time for the analysis.

The run summary's `gaia_method` field is written by the frozen code and still says "ARI TAP upload"; the real
transport is the one described here and in `toi_dr4_transport_v7.json`.

Offline tests (`test_transport_v7.py`): local match equals brute force on a synthetic catalogue (including pairs at
4.99 and 5.01 arcsec and RA wrap), the cache prevents refetching, capped answers are split, failed slices are
retried in later passes, the budget stops fetching, and the frozen `build()` reads the rows.
