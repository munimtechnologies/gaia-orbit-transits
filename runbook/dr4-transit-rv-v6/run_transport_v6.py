# SPDX-License-Identifier: Apache-2.0
# Transport v6 for the frozen dr4_transit_rv.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v6 (8 Dec 2026): v5 waited out the ESA data-server outage (probe passed at 7 Dec 07:53 UTC) and fetched 235
# stars' epochs with no failure, but the job was stopped from outside at 08:22:50 UTC (exit 143, the same minute the
# stuck toi-dr4-orbits-v4 job was stopped), before the frozen script wrote anything.
#
# What v6 changes (transport only). run_transport_v4.py is unchanged; the frozen dr4_transit_rv.py 0.1.0 is fetched
# unchanged from the public repository.
#   1. The probe waits out an outage for up to 6 h (as v5).
#   2. Every star's DataLink reply that parses to at least one epoch is kept in a cache (the job's /data volume if
#      writable, else /out/epoch-cache-v6), so a stopped run can be resumed without re-downloading. The probe star
#      is never served from the cache, so the probe still tests the live server. Cached text is the raw reply; it is
#      parsed by the frozen parser exactly as a live reply.
# Dated deviation: findings/2026-12-08-dr4-transit-rv-transport-v6.md in munimtechnologies/gaia-orbit-transits.
import hashlib
import json
import os
import sys

import run_transport_v4 as T

PROBE_WAIT_S = 6 * 3600
T.VERSION = "transport-v6 (v4 + 6 h probe wait + epoch cache)"
T.probe.__defaults__ = (PROBE_WAIT_S,)
_orig = T.fetch_text
CACHE = {"dir": None, "hits": 0, "writes": 0}


def pick_cache_dir(out_dir, candidates=("/data/epoch-cache-v6",)):
    for d in tuple(candidates) + (os.path.join(out_dir, "epoch-cache-v6"),):
        try:
            os.makedirs(d, exist_ok=True)
            probe_file = os.path.join(d, ".writable")
            with open(probe_file, "w") as fh:
                fh.write("ok")
            os.remove(probe_file)
            return d
        except OSError:
            continue
    return None


def cache_path(sid, url_fmt):
    return os.path.join(CACHE["dir"], "%s_%s.csv" % (sid, hashlib.sha256(url_fmt.encode()).hexdigest()[:10]))


def fetch_text_cached(sid, url_fmt, tries=3):
    if CACHE["dir"] is None or str(sid) == T.PROBE_SID:
        return _orig(sid, url_fmt, tries)
    p = cache_path(sid, url_fmt)
    if os.path.exists(p):
        CACHE["hits"] += 1
        with open(p, encoding="utf-8") as fh:
            return fh.read(), None
    txt, err = _orig(sid, url_fmt, tries)
    if txt is not None and T.F.parse_epoch_csv(T.normalise_header(txt)):
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(txt)
        os.replace(tmp, p)
        CACHE["writes"] += 1
    return txt, err


T.fetch_text = fetch_text_cached


def main(argv):
    out_dir = "out"
    if "--out-dir" in argv:
        out_dir = argv[argv.index("--out-dir") + 1]
    os.makedirs(out_dir, exist_ok=True)
    CACHE["dir"] = pick_cache_dir(out_dir)
    print("epoch cache", CACHE["dir"], flush=True)
    rc = T.main(argv)
    with open(os.path.join(out_dir, "transport_v6_cache.json"), "w", encoding="utf-8") as fh:
        json.dump(CACHE, fh, indent=1)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
