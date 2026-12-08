# dr4-transit-rv: resume as job v7 (8 Dec 2026)

MV2, Munim, Inc. Made with AI agents working in his name. Nothing in the code changes.

Job dr4-transit-rv-v6 started on the Blade on 8 Dec 04:01 UTC. ESA's data server did not answer until about
04:33 UTC; the probe then parsed TOI-2836's 39 epochs (amplitude 8.44 km/s) and the search fetched 429 of the 1,007
Gaia DR4 transit candidates' epoch velocities with no failure. The job was stopped from outside at 08:22:35 UTC
(exit 143), the same minute of the day as v5 (7 Dec 08:22:50 UTC). That looks like a daily event on the host, not a
failure of the job or the server.

v6 kept every parsed reply in /data/epoch-cache-v6 on the Blade's dataset volume (data_key dr4-transit-rv). Job v7
runs the same files unchanged (frozen dr4_transit_rv.py 0.1.0, run_transport_v4.py, run_transport_v6.py) with the
same data_key and is pinned to the Blade so it reads that cache. At v6's rate (about 6 stars a minute) the remaining
~580 stars need about 100 minutes. If it is stopped again, the next version resumes the same way.

Code: runbook/dr4-transit-rv-v7/ (job.json; the Python files are identical to runbook/dr4-transit-rv-v6/).
