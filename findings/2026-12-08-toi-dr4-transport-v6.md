# toi-dr4-orbits: transport-only deviation v6 (8 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name. Pre-registration: findings/2026-12-02-toi-dr4-orbits-prereg.md.
The frozen analysis (toi_dr4_orbits.py 0.1.0) is unchanged and fetched from this repository by fetch_frozen.py.
run_transport_v5.py is unchanged. We have not looked at the v5 partial rows and no grade has been computed.

## What happened to v5

Compete job toi-dr4-orbits-v5 ran on the Blade from 7 Dec 08:57 to 17:04 UTC and hit its 8 h limit (exit 124). It
read 8,175 TOIs from the NASA Exoplanet Archive and fetched chunks 0-24 (7,500 TOIs) by ESA sync upload in about
2.7 h (ESA answered HTTP 408/503 at times; ARI never answered a 300-TOI sync upload within its 900 s read limit).
Chunk 25 failed on both servers in 3 rounds; its per-TOI cone fallback took about 4 h, and 33 TOIs failed. Chunk 26
then failed again until the limit. The frozen script writes results only at the end, so nothing was graded.

## What v6 changes (transport only)

1. 150 TOIs per chunk; ESA first (900 s read limit), then ARI with a 300 s read limit.
2. A chunk that fails on both servers is split in half (down to 40 TOIs) before per-TOI cones are used.
3. Each fetched piece is cached by the SHA-256 of its TOI list on the job's /data volume (or /out), so a stopped run
   can resume without re-querying.
4. A 10 h budget: TOIs not queried by then are listed in toi_dr4_skipped_budget.json, and the frozen analysis runs
   on what was fetched; any such gap is reported with the grades.

Code: runbook/toi-dr4-orbits-v6/run_transport_v6.py and test_transport_v6.py (offline tests), job.json.
