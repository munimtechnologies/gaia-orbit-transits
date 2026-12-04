# SPDX-License-Identifier: Apache-2.0
# Transport-only re-run of the frozen dr4_transit_rv.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
# v1 (6a38f9289b17) timed out after 8 h with no output on 4 Dec 2026: ARI Heidelberg's TAP was timing out and its
# async queue left jobs QUEUED for 30+ min, and the frozen code tries ARI first (3 sync x 30 min + 3 async x 60 min
# per query) before ESA. This wrapper imports the frozen module UNCHANGED and changes only where queries are sent:
#   1. table queries: ESA first, then ARI, 2 attempts per route (frozen: ARI first, 3 attempts);
#   2. the bulk epoch-velocity query: ESA first, then ARI (frozen: ARI only).
# No selection, threshold, fit, test or grading rule is touched. Dated deviation: findings/2026-12-04-dr4-
# eclipsing-bd-graded.md (section "Re-filed jobs"). It also prints a heartbeat so a killed run shows where it was.
import functools
import sys
import threading
import time

import dr4_transit_rv as F

_orig_run_query = F.run_query
_orig_sync = F.tap_sync
F.run_query = functools.partial(_orig_run_query, bases=(F.ESA_TAP, F.ARI_TAP), attempts=2)


def _sync(base, adql, maxrec=3000000, timeout=1800):
    if adql == F.Q_EPOCH and base == F.ARI_TAP:
        try:
            return _orig_sync(F.ESA_TAP, adql, maxrec=maxrec, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            print("ESA bulk epoch query failed, trying ARI:", str(exc)[:300], flush=True)
    return _orig_sync(base, adql, maxrec=maxrec, timeout=timeout)


F.tap_sync = _sync


def _heartbeat():
    t0 = time.time()
    while True:
        time.sleep(600)
        print("heartbeat %.0f min" % ((time.time() - t0) / 60.0), flush=True)


if __name__ == "__main__":
    print("frozen module", F.VERSION, "transport wrapper v2", flush=True)
    threading.Thread(target=_heartbeat, daemon=True).start()
    sys.exit(F.main(sys.argv[1:]))
