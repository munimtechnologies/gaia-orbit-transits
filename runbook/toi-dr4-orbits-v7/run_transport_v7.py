# SPDX-License-Identifier: Apache-2.0
# Transport v7 for the frozen toi_dr4_orbits.py 0.1.0 (MV2, Munim, Inc.; made with AI agents working in his name).
#
# Why v7 (8 Dec 2026): v6 started 03:00 UTC on 8 Dec and was stopped from outside after 31 min (exit 143) before
# its first 150-TOI upload piece came back: ESA answered HTTP 408 twice and ARI timed out at 300 s. Every upload
# attempt since 2 Dec has suffered the same way: the cost is the positional join of the uploaded TOIs against the
# 2-billion-row gaiadr4.gaia_source table, which both servers run slowly or not at all when busy.
#
# What v7 changes (transport only; the frozen module is imported UNCHANGED; build(), grade(), the 5 arcsec radius
# and every threshold are untouched):
#   The same rows are obtained the other way round. The frozen query returns, for every TOI, each Gaia DR4 source
#   within 5 arcsec that has a two-body orbit with semi_amplitude_primary not null, with g_mag, the distance and the
#   orbit columns. v7 downloads that orbit list itself (gaiadr4.nss_two_body_orbit joined to gaiadr4.gaia_source
#   ON source_id: an indexed join, a few seconds per slice) in 192 source_id slices (one HEALPix level-2 pixel each),
#   caches each slice on /data, and does the 5 arcsec match locally with the exact great-circle distance (the
#   ADQL DISTANCE), keeping pairs with distance <= radius (the CONTAINS/CIRCLE condition).
#   Completeness: the total row count is compared with a server COUNT(*); a slice whose size equals a typical server
#   row cap is split and fetched again; failed slices are listed and the analysis still runs (reported as partial).
# Dated deviation: findings/2026-12-08-toi-dr4-transport-v7.md in munimtechnologies/gaia-orbit-transits.
import bisect
import csv
import hashlib
import io
import json
import math
import os
import sys
import threading
import time

import toi_dr4_orbits as F

ESA = "https://gea.esac.esa.int/tap-server/tap"
ARI = "https://gaia.ari.uni-heidelberg.de/tap"
HOSTS = (ESA, ARI)
TIMEOUT = {ESA: 300, ARI: 300}
ORBIT_COLS = ("o.source_id", "o.solution_type", "o.period", "o.period_error", "o.semi_amplitude_primary",
              "o.semi_amplitude_primary_error", "o.eccentricity", "o.significance", "o.arg_periastron",
              "o.t_periastron")
SLICE_SELECT = ("SELECT g.ra AS g_ra, g.dec AS g_dec, g.phot_g_mean_mag AS g_mag, " + ", ".join(ORBIT_COLS) + " "
                "FROM gaiadr4.nss_two_body_orbit AS o JOIN gaiadr4.gaia_source AS g ON g.source_id = o.source_id "
                "WHERE o.semi_amplitude_primary IS NOT NULL AND o.source_id >= {lo} AND o.source_id < {hi}")
COUNT_SELECT = "SELECT COUNT(*) AS n FROM gaiadr4.nss_two_body_orbit WHERE semi_amplitude_primary IS NOT NULL"
SID_PER_HPX12 = 2 ** 35
N_HPX12 = 12 * 4 ** 12
N_SLICES = 192                      # HEALPix level 2: 2**55 source_id values each
SLICE_W = SID_PER_HPX12 * N_HPX12 // N_SLICES
SUSPECT_CAPS = {1000, 2000, 3000, 5000, 10000, 20000, 50000, 100000, 1000000}
MIN_WIDTH = SLICE_W // 16
BUDGET_S = 9 * 3600
S = {"t0": None, "cache_dir": None, "out_dir": "out", "slices": [], "failed": [], "cache_hits": 0,
     "server_count": None, "fetched_rows": 0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def pick_cache_dir(out_dir, candidates=("/data/toi-dr4-cache-v7",)):
    for d in tuple(candidates) + (os.path.join(out_dir, "cache-v7"),):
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


def sync_csv(host, query, timeout):
    import requests  # noqa: WPS433
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query}
    r = requests.post(host + "/sync", data=data, headers=F.UA, timeout=(60, timeout))
    r.raise_for_status()
    if r.text.lstrip().startswith("<"):
        raise RuntimeError("TAP answered a VOTable/HTML document, not CSV: " + r.text[:300])
    return r.text


def slice_key(lo, hi):
    return hashlib.sha256((SLICE_SELECT.format(lo=lo, hi=hi)).encode()).hexdigest()[:24]


def over_budget():
    return S["t0"] is not None and time.time() - S["t0"] > BUDGET_S


def fetch_text(query, fetch, rounds=4, pause=30):
    for rnd in range(rounds):
        for host in HOSTS:
            try:
                return fetch(host, query, TIMEOUT[host]), host
            except Exception as exc:  # noqa: BLE001
                log("query", host, "round", rnd, "failed:", str(exc)[:200])
        if rnd < rounds - 1:
            time.sleep(pause * (rnd + 1))
    return None, None


def fetch_slice(lo, hi, fetch=sync_csv, pause=30, rounds=2):
    """(rows, how) for orbit sources with lo <= source_id < hi; rows is None when no server answered.

    A network failure is NOT split (the caller retries the slice in a later pass); only an answer whose size equals
    a typical server row cap is split in halves and fetched again, down to MIN_WIDTH."""
    k = slice_key(lo, hi)
    p = os.path.join(S["cache_dir"], k + ".csv") if S["cache_dir"] else None
    if p and os.path.exists(p):
        S["cache_hits"] += 1
        with open(p, encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh)), "cache"
    if over_budget():
        return None, "budget"
    text, how = fetch_text(SLICE_SELECT.format(lo=lo, hi=hi), fetch, rounds=rounds, pause=pause)
    if text is None:
        return None, "no answer"
    rows = F.csv_rows(text)
    if len(rows) in SUSPECT_CAPS and hi - lo > MIN_WIDTH:
        mid = lo + (hi - lo) // 2
        a, ha = fetch_slice(lo, mid, fetch, pause, rounds)
        b, hb = fetch_slice(mid, hi, fetch, pause, rounds)
        if a is None or b is None:
            return None, "split(%s|%s)" % (ha, hb)
        return a + b, "split(%s|%s)" % (ha, hb)
    if len(rows) in SUSPECT_CAPS:  # still at a cap value at the smallest width: keep, but flag
        S["failed"].append({"lo": lo, "hi": hi, "why": "row count %d equals a typical cap" % len(rows)})
    if p:
        with open(p + ".tmp", "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        os.replace(p + ".tmp", p)
    return rows, how


def sep_deg(ra1, dec1, ra2, dec2):
    """Great-circle distance in degrees (haversine, as ADQL DISTANCE)."""
    r1, d1, r2, d2 = map(math.radians, (ra1, dec1, ra2, dec2))
    h = math.sin((d2 - d1) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((r2 - r1) / 2) ** 2
    return math.degrees(2 * math.asin(min(1.0, math.sqrt(h))))


class ToiIndex:
    def __init__(self, tois):
        good = sorted((t for t in tois if t["ra"] is not None and t["dec"] is not None), key=lambda t: t["dec"])
        self.tois = good
        self.decs = [t["dec"] for t in good]

    def near(self, ra, dec, r_deg):
        i = bisect.bisect_left(self.decs, dec - r_deg)
        j = bisect.bisect_right(self.decs, dec + r_deg)
        out = []
        for t in self.tois[i:j]:
            d = sep_deg(t["ra"], t["dec"], ra, dec)
            if d <= r_deg:
                out.append((t, d))
        return out


def match_rows(index, rows, r_deg):
    out = []
    for g in rows:
        try:
            ra, dec = float(g["g_ra"]), float(g["g_dec"])
        except (TypeError, ValueError, KeyError):
            continue
        for t, d in index.near(ra, dec, r_deg):
            rec = {"toi": str(t["toi"]), "g_mag": g.get("g_mag", ""), "dist_arcsec": repr(d * 3600.0)}
            for c in ORBIT_COLS:
                n = c.split(".", 1)[1]
                rec[n] = g.get(n, "")
            out.append(rec)
    return out


def upload_v7(tois, fetch=sync_csv, pause=30, n_slices=N_SLICES, width=SLICE_W, check_count=True, passes=4):
    r_deg = F.MATCH_RADIUS_ARCSEC / 3600.0
    index = ToiIndex(tois)
    if check_count:
        text, _ = fetch_text(COUNT_SELECT, fetch, rounds=3, pause=pause)
        try:
            S["server_count"] = int(F.csv_rows(text)[0]["n"]) if text else None
        except (KeyError, IndexError, ValueError):
            S["server_count"] = None
    matched = []
    pending = list(range(n_slices))
    for npass in range(passes):
        still = []
        for k in pending:
            lo, hi = k * width, (k + 1) * width
            rows, how = fetch_slice(lo, hi, fetch, pause)
            if rows is None:
                still.append(k)
                log("slice", k, "pass", npass, "->", how, "(will retry)" if npass < passes - 1 else "")
                continue
            S["fetched_rows"] += len(rows)
            got = match_rows(index, rows, r_deg)
            matched.extend(got)
            S["slices"].append({"slice": k, "pass": npass, "via": how, "orbit_rows": len(rows), "toi_pairs": len(got)})
            log("slice", k, "via", how, "rows", len(rows), "pairs", len(got), "total pairs", len(matched))
            if len(S["slices"]) % 8 == 0:
                dump_state(matched)
        pending = still
        if not pending:
            break
        if npass < passes - 1 and not over_budget():
            time.sleep(pause * 10)
    for k in pending:
        S["failed"].append({"lo": k * width, "hi": (k + 1) * width, "why": "no answer after %d passes" % passes})
    dump_state(matched)
    return matched


def dump_state(matched=None):
    out = S["out_dir"]
    doc = {"version": "transport-v7", "cache_dir": S["cache_dir"], "cache_hits": S["cache_hits"],
           "server_count": S["server_count"], "fetched_rows": S["fetched_rows"],
           "complete": (S["server_count"] is not None and S["fetched_rows"] == S["server_count"] and not S["failed"]),
           "failed_slices": S["failed"], "slices": S["slices"]}
    with open(os.path.join(out, "toi_dr4_transport_v7.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    if matched is not None:
        with open(os.path.join(out, "toi_dr4_rows_partial.csv"), "w", encoding="utf-8", newline="") as fh:
            if matched:
                keys = sorted({c for r in matched for c in r})
                w = csv.DictWriter(fh, fieldnames=keys)
                w.writeheader()
                for r in matched:
                    w.writerow(r)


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
    log("frozen module", F.VERSION, "transport v7 (orbit list + local match), cache", S["cache_dir"])
    threading.Thread(target=_heartbeat, daemon=True).start()
    F.gaia_matches_upload = upload_v7
    F.gaia_matches_cones = lambda tois: []  # never reached: upload_v7 does not raise
    rc = F.main(argv)
    dump_state()
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
