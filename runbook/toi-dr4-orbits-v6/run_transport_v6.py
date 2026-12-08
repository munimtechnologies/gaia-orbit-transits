# SPDX-License-Identifier: Apache-2.0
# Transport v6 for the frozen toi_dr4_orbits.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v6 (8 Dec 2026): v5 (7 Dec 08:57-17:04 UTC) fetched 26 of 28 chunks (7,800 of 8,175 TOIs) by ESA sync upload,
# then hit its 8 h limit: chunk 25 failed on both servers (ESA HTTP 408/503, ARI 900 s read time-outs) and its
# per-TOI cone fallback took about 4 h (33 TOIs failed), and chunk 26 failed again. The frozen script writes its
# results only at the end, so nothing was graded.
#
# What v6 changes (transport only; run_transport_v5.py and the frozen toi_dr4_orbits.py 0.1.0 are unchanged):
#   1. Chunks of 150 TOIs. ESA first (900 s read limit), then ARI with a 300 s read limit (ARI never answered a
#      300-TOI sync upload within 900 s on 7 Dec, so waiting longer there only burns time).
#   2. A chunk that fails on both servers is split in half (down to 40 TOIs) before any per-TOI cones.
#   3. Every successful piece is cached by the SHA-256 of its TOI list (the job's /data volume if writable, else
#      /out), so a stopped run resumes without re-querying.
#   4. A 10 h budget: TOIs not queried by then are listed in toi_dr4_skipped_budget.json and the frozen analysis
#      runs on what was fetched (reported as incomplete coverage).
# Dated deviation: findings/2026-12-08-toi-dr4-transport-v6.md in munimtechnologies/gaia-orbit-transits.
import csv
import hashlib
import json
import os
import sys
import threading
import time

import run_transport_v5 as T5

F = T5.F
CHUNK = 150
MIN_SPLIT = 40
ESA_TIMEOUT = 900
ARI_TIMEOUT = 300
BUDGET_S = 10 * 3600
S = {"t0": None, "cache_dir": None, "out_dir": "out", "pieces": [], "cone_failed": [], "skipped_budget": [],
     "cache_hits": 0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def pick_cache_dir(out_dir, candidates=("/data/toi-dr4-cache-v6",)):
    for d in tuple(candidates) + (os.path.join(out_dir, "cache-v6"),):
        try:
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, ".writable")
            with open(p, "w") as fh:
                fh.write("ok")
            os.remove(p)
            return d
        except OSError:
            continue
    return None


def piece_key(part):
    h = hashlib.sha256()
    for t in part:
        h.update(("%s|%.8f|%.8f\n" % (t["toi"], t["ra"], t["dec"])).encode())
    return h.hexdigest()[:24]


def cache_get(k):
    if not S["cache_dir"]:
        return None
    p = os.path.join(S["cache_dir"], k + ".csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def cache_put(k, rows):
    if not S["cache_dir"]:
        return
    p = os.path.join(S["cache_dir"], k + ".csv")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        if rows:
            keys = sorted({c for r in rows for c in r})
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    os.replace(tmp, p)


def over_budget():
    return S["t0"] is not None and time.time() - S["t0"] > BUDGET_S


def sync_v6(host, q, tab):
    return T5.sync_upload_csv(host, q, tab, timeout=ARI_TIMEOUT if host == T5.ARI else ESA_TIMEOUT)


def try_hosts(q, tab, rounds, pause, sync):
    for rnd in range(rounds):
        for host in T5.HOSTS:
            try:
                return sync(host, q, tab), host
            except Exception as exc:  # noqa: BLE001
                log("piece of", len(tab), host, "round", rnd, "failed:", str(exc)[:200])
        if rnd < rounds - 1:
            time.sleep(pause * (rnd + 1))
    return None, None


def fetch_piece(part, q, r_deg, sync, cone, pause, depth=0):
    """Rows for the TOIs in `part` and a label of how they were fetched."""
    from astropy.table import Table  # noqa: WPS433
    k = piece_key(part)
    hit = cache_get(k)
    if hit is not None:
        S["cache_hits"] += 1
        return hit, "cache"
    if over_budget():
        S["skipped_budget"].extend(str(t["toi"]) for t in part)
        return [], "budget"
    tab = Table({"toi": [str(t["toi"]) for t in part], "ra": [t["ra"] for t in part],
                 "dec": [t["dec"] for t in part]})
    got, how = try_hosts(q, tab, 3 if depth == 0 else 2, pause, sync)
    if got is not None:
        cache_put(k, got)
        return got, how
    if len(part) >= 2 * MIN_SPLIT:
        half = len(part) // 2
        a, ha = fetch_piece(part[:half], q, r_deg, sync, cone, pause, depth + 1)
        b, hb = fetch_piece(part[half:], q, r_deg, sync, cone, pause, depth + 1)
        return a + b, "split(%s|%s)" % (ha, hb)
    got, complete = [], True
    for t in part:
        if over_budget():
            S["skipped_budget"].append(str(t["toi"]))
            complete = False
            continue
        c = cone(t, r_deg)
        if c is None:
            S["cone_failed"].append(str(t["toi"]))
            complete = False
        else:
            got.extend(c)
    if complete:
        cache_put(k, got)
    return got, "cones"


def upload_v6(tois, size=CHUNK, sync=sync_v6, cone=T5.cone_rows, pause=60):
    r_deg = F.MATCH_RADIUS_ARCSEC / 3600.0
    q = T5.explicit_query("TAP_UPLOAD.tois AS t", r_deg)
    good = [t for t in tois if t["ra"] is not None and t["dec"] is not None]
    rows = []
    for k, part in enumerate(T5.chunks(good, size)):
        got, how = fetch_piece(part, q, r_deg, sync, cone, pause)
        rows.extend(got)
        S["pieces"].append({"chunk": k, "n_tois": len(part), "via": how, "rows": len(got)})
        log("chunk", k, "via", how, "->", len(rows), "rows")
        checkpoint(rows)
    return rows


def checkpoint(rows):
    out = S["out_dir"]
    if rows:
        keys = sorted({c for r in rows for c in r})
        with open(os.path.join(out, "toi_dr4_rows_partial.csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    dump_state()


def dump_state():
    out = S["out_dir"]
    with open(os.path.join(out, "toi_dr4_transport_v6.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": "transport-v6", "cache_dir": S["cache_dir"], "cache_hits": S["cache_hits"],
                   "chunks": S["pieces"]}, fh, indent=1)
    with open(os.path.join(out, "toi_dr4_failed_cones.json"), "w", encoding="utf-8") as fh:
        json.dump(S["cone_failed"], fh)
    with open(os.path.join(out, "toi_dr4_skipped_budget.json"), "w", encoding="utf-8") as fh:
        json.dump(S["skipped_budget"], fh)


def _heartbeat():
    t0 = time.time()
    while True:
        time.sleep(600)
        log("heartbeat %.0f min" % ((time.time() - t0) / 60.0))


def main(argv):
    if "--out-dir" in argv:
        S["out_dir"] = argv[argv.index("--out-dir") + 1]
    os.makedirs(S["out_dir"], exist_ok=True)
    S["t0"] = time.time()
    S["cache_dir"] = pick_cache_dir(S["out_dir"])
    log("frozen module", F.VERSION, "transport v6, cache", S["cache_dir"])
    threading.Thread(target=_heartbeat, daemon=True).start()
    F.gaia_matches_upload = upload_v6
    F.gaia_matches_cones = lambda tois: []  # never reached: upload_v6 does not raise
    rc = F.main(argv)
    dump_state()
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
