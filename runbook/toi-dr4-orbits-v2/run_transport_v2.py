# SPDX-License-Identifier: Apache-2.0
# Transport-only re-run of the frozen toi_dr4_orbits.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
# v1 (c1f482e33284) was killed (exit 143) on 4 Dec 2026 after ARI Heidelberg's TAP left its upload cross-match
# QUEUED for 2 x 30 min. This wrapper imports the frozen module UNCHANGED and changes only the TAP host: the same
# ADQL (upload cross-match, then the frozen per-TOI cone fallback) goes to the ESA Gaia archive, which answered the
# DR4 tables on 4 Dec. No selection, threshold, mass rule, test or grading rule is touched. Dated deviation:
# findings/2026-12-04-dr4-eclipsing-bd-graded.md (section "Re-filed jobs"). A heartbeat shows progress if killed.
import sys
import threading
import time

import toi_dr4_orbits as F

F.ARI_TAP = "https://gea.esac.esa.int/tap-server/tap"


def _heartbeat():
    t0 = time.time()
    while True:
        time.sleep(600)
        print("heartbeat %.0f min" % ((time.time() - t0) / 60.0), file=sys.stderr, flush=True)


if __name__ == "__main__":
    print("frozen module", F.VERSION, "transport wrapper v2, TAP =", F.ARI_TAP, file=sys.stderr, flush=True)
    threading.Thread(target=_heartbeat, daemon=True).start()
    sys.exit(F.main(sys.argv[1:]))
