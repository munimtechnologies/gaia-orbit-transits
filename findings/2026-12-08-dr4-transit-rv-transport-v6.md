# dr4-transit-rv: transport-only deviation v6 (8 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name. The frozen dr4_transit_rv.py 0.1.0 and
run_transport_v4.py are unchanged.

## What happened to v5

Compete job dr4-transit-rv-v5 started on the Blade on 7 Dec 05:17 UTC. Its probe found ESA's Gaia data server
answering HTTP 503 until 07:53 UTC, then parsed TOI-2836's 39 epoch velocities (amplitude 8.44 km/s), and the search
fetched 235 stars' epochs with no failure. The job was stopped from outside at 08:22:50 UTC (exit 143, the same
minute the stuck toi-dr4-orbits-v4 job was stopped), before the frozen script wrote any result. Not a failure of the
job or of the server.

## What v6 changes (transport only)

1. The probe still waits out an outage for up to 6 h (as v5).
2. Every star's DataLink reply that parses to at least one epoch is cached on the job's /data volume (or /out), so a
   stopped run resumes without downloading again. The probe star is never served from the cache. Cached text is the
   raw reply and goes through the frozen parser exactly like a live reply.

Code: runbook/dr4-transit-rv-v6/run_transport_v6.py and test_transport_v6.py (offline tests), job.json.
