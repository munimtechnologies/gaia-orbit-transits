# SPDX-License-Identifier: Apache-2.0
# Transport-only re-run of the frozen toi_dr4_orbits.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v4 (6 Dec 2026): v1 (ARI only) stalled when ARI left the upload cross-match QUEUED; v3 (ESA only) ran 12 h on
# 5-6 Dec and was killed while ESA answered most per-TOI cone queries with HTTP 503 (the frozen cone fallback skips a
# TOI silently after 3 failures). On 6 Dec ~15:30 UTC ESA's TAP answered 503 and ARI answered.
#
# What this wrapper changes (transport only; the frozen module is imported UNCHANGED, the ADQL text is the frozen
# GAIA_SELECT / cone query, and build(), grade() and every threshold are untouched):
#   1. Upload cross-match: ARI, then ESA; each chunk is an async job given up to 45 min, 2 tries per host.
#   2. Cone fallback (only if the upload fails on both hosts): each TOI tries ARI and ESA in turn, up to 6 tries,
#      and every TOI that still fails is RECORDED in /out/toi_dr4_failed_cones.json instead of silently dropped.
#   3. Progress lines, a heartbeat, and /out/toi_dr4_transport.json (host used per chunk, failures).
# Dated deviation: findings/2026-12-06-dr4-jobs-transport-v4.md in munimtechnologies/gaia-orbit-transits.
import json
import os
import sys
import threading
import time
import urllib.parse

import toi_dr4_orbits as F

ARI = "https://gaia.ari.uni-heidelberg.de/tap"
ESA = "https://gea.esac.esa.int/tap-server/tap"
HOSTS = (ARI, ESA)
STATE = {"upload_chunks": [], "cone_failed": [], "cone_host_ok": {}, "out_dir": "out"}


def table_rows(t):
    import numpy as np  # noqa: WPS433
    rows = []
    for rec in t:
        d = {}
        for name in t.colnames:
            v = rec[name]
            if v is np.ma.masked:
                v = None
            elif hasattr(v, "item"):
                v = v.item()
            if isinstance(v, bytes):
                v = v.decode()
            d[name] = v
        rows.append(d)
    return rows


def upload_v4(tois, chunk=1000, wait_s=2700):
    import pyvo  # noqa: WPS433
    from astropy.table import Table  # noqa: WPS433
    rows = []
    r_deg = F.MATCH_RADIUS_ARCSEC / 3600.0
    good = [t for t in tois if t["ra"] is not None and t["dec"] is not None]
    q = F.GAIA_SELECT.format(src="TAP_UPLOAD.tois AS t", r=r_deg)
    for i in range(0, len(good), chunk):
        part = good[i:i + chunk]
        tab = Table({"toi": [str(t["toi"]) for t in part], "ra": [t["ra"] for t in part],
                     "dec": [t["dec"] for t in part]})
        got = None
        for host in HOSTS:
            for attempt in range(2):
                job = None
                try:
                    svc = pyvo.dal.TAPService(host)
                    job = svc.submit_job(q, uploads={"tois": tab}, maxrec=1000000)
                    job.run()
                    job.wait(phases=["COMPLETED", "ERROR", "ABORTED"], timeout=wait_s)
                    job.raise_if_error()
                    got = table_rows(job.fetch_result().to_table())
                    STATE["upload_chunks"].append({"chunk": i, "host": host, "rows": len(got)})
                    break
                except Exception as exc:  # noqa: BLE001
                    print("upload chunk", i, host, "attempt", attempt, "failed:", str(exc)[:300], file=sys.stderr,
                          flush=True)
                    try:
                        if job is not None:
                            job.delete()
                    except Exception:  # noqa: BLE001
                        pass
                    time.sleep(30 * (attempt + 1))
            if got is not None:
                break
        if got is None:
            raise RuntimeError("upload crossmatch failed on both hosts at chunk %d" % i)
        rows.extend(got)
        print("chunk", i, "->", len(rows), "rows", file=sys.stderr, flush=True)
        dump_state()
    return rows


def cones_v4(tois):
    rows = []
    r_deg = F.MATCH_RADIUS_ARCSEC / 3600.0
    for k, t in enumerate(tois):
        if t["ra"] is None or t["dec"] is None:
            continue
        q = ("SELECT '%s' AS toi, g.phot_g_mean_mag AS g_mag, "
             "DISTANCE(POINT('ICRS', g.ra, g.dec), POINT('ICRS', %.8f, %.8f)) * 3600.0 AS dist_arcsec, o.* "
             "FROM gaiadr4.gaia_source AS g JOIN gaiadr4.nss_two_body_orbit AS o ON o.source_id = g.source_id "
             "WHERE 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', %.8f, %.8f, %.6f)) "
             "AND o.semi_amplitude_primary IS NOT NULL") % (t["toi"], t["ra"], t["dec"], t["ra"], t["dec"], r_deg)
        ok = False
        for attempt in range(6):
            host = HOSTS[attempt % 2]
            url = host + "/sync?" + urllib.parse.urlencode({"LANG": "ADQL", "FORMAT": "csv", "REQUEST": "doQuery",
                                                            "QUERY": q})
            try:
                rows.extend(F.csv_rows(F.http_get(url, timeout=120)))
                STATE["cone_host_ok"][host] = STATE["cone_host_ok"].get(host, 0) + 1
                ok = True
                break
            except Exception as exc:  # noqa: BLE001
                print("cone", t["toi"], host, "attempt", attempt, str(exc)[:120], file=sys.stderr)
                time.sleep(5 * (attempt + 1))
        if not ok:
            STATE["cone_failed"].append(str(t["toi"]))
        if k % 200 == 0:
            print("cones", k, len(rows), "failed", len(STATE["cone_failed"]), file=sys.stderr, flush=True)
            dump_state()
    dump_state()
    return rows


def dump_state():
    out = STATE["out_dir"]
    with open(os.path.join(out, "toi_dr4_transport.json"), "w", encoding="utf-8") as fh:
        json.dump({k: v for k, v in STATE.items() if k != "cone_failed"}, fh, indent=1)
    with open(os.path.join(out, "toi_dr4_failed_cones.json"), "w", encoding="utf-8") as fh:
        json.dump(STATE["cone_failed"], fh)


def _heartbeat():
    t0 = time.time()
    while True:
        time.sleep(600)
        print("heartbeat %.0f min" % ((time.time() - t0) / 60.0), file=sys.stderr, flush=True)


def main(argv):
    if "--out-dir" in argv:
        STATE["out_dir"] = argv[argv.index("--out-dir") + 1]
    os.makedirs(STATE["out_dir"], exist_ok=True)
    print("frozen module", F.VERSION, "transport v4, hosts", HOSTS, file=sys.stderr, flush=True)
    threading.Thread(target=_heartbeat, daemon=True).start()
    F.gaia_matches_upload = upload_v4
    F.gaia_matches_cones = cones_v4
    rc = F.main(argv)
    dump_state()
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
