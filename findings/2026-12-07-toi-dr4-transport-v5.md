# toi-dr4-orbits: transport-only deviation v5 (7 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name. Pre-registration: findings/2026-12-02-toi-dr4-orbits-prereg.md.
The frozen analysis (toi_dr4_orbits.py 0.1.0: TOI list, period matching, masses, null, grades) is unchanged and is
fetched from this repository by fetch_frozen.py, which records its SHA-256. No TOI x Gaia DR4 orbit table has been
seen by us: v4 wrote no results.

## What happened to v4

Compete job toi-dr4-orbits-v4 ran on the Blade from 6 Dec 23:53 to 7 Dec 08:22 UTC and was stopped (exit 143) with
only its transport log written. Its upload cross-match failed on both servers:
- ARI Heidelberg left the async job in phase QUEUED for the full 45 minutes, twice.
- ESA ran it, but astropy refused the VOTable answer: "E01: Invalid size specifier '50x' for a char field (in field
  'original_solution_types')". That DR4 column came in through "o.*" in the frozen query.
The per-TOI cone fallback then ran for about 8 hours against ARI read time-outs and ESA HTTP 503 answers (1,966
cones answered by ARI and 34 by ESA before the stop), and kept nothing because the frozen script writes only at the end.

## What v5 changes (transport only)

1. "o.*" in the frozen query text is replaced by the ten orbit columns the frozen build() reads (source_id,
   solution_type, period, period_error, semi_amplitude_primary and its error, eccentricity, significance,
   arg_periastron, t_periastron). Selection, radius and joins are the frozen text.
2. TAP sync uploads of 300 TOIs at a time, answered as CSV (no VOTable parsing), ESA first and then ARI, three rounds.
3. Only a chunk that fails on both servers falls back to per-TOI cones; TOIs that still fail are listed in
   toi_dr4_failed_cones.json and reported with the results.
4. Rows are checkpointed to toi_dr4_rows_partial.csv after every chunk, so a stopped run keeps what it fetched.

Code: runbook/toi-dr4-orbits-v5/run_transport_v5.py and test_transport_v5.py (offline tests), job.json.
