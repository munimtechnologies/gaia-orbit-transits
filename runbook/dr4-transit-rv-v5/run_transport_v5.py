# SPDX-License-Identifier: Apache-2.0
# Transport v5 for the frozen dr4_transit_rv.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v5 (7 Dec 2026): v4 ran on 6 Dec 22:36 - 7 Dec 00:55 UTC (Blade). Its probe found the ESA Gaia data server
# answering HTTP 503 to every DataLink request for 2 h (24 tries, both data structures), so it stopped by design
# without running the search. At 7 Dec ~04:00 UTC the data server (data and datalink/links endpoints) still
# answered 503 while ESA's TAP answered normally: an outage of the epoch file service, not a fault in our code.
#
# The ONLY change: the probe now waits out an outage for up to 6 h instead of 2 h. run_transport_v4.py is unchanged,
# and the frozen dr4_transit_rv.py 0.1.0 is fetched unchanged from the public repository.
# Dated deviation: findings/2026-12-07-dr4-transit-rv-transport-v5.md in munimtechnologies/gaia-orbit-transits.
import sys

import run_transport_v4 as T

PROBE_WAIT_S = 6 * 3600
T.VERSION = "transport-v5 (v4 + 6 h probe wait)"
T.probe.__defaults__ = (PROBE_WAIT_S,)

if __name__ == "__main__":
    sys.exit(T.main(sys.argv[1:]))
