# SPDX-License-Identifier: Apache-2.0
# Transport-only re-run of the frozen toi_dr4_orbits.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v5 (7 Dec 2026): v4 ran 8.5 h on 6-7 Dec and was killed with nothing written. Its upload cross-match failed
# for two transport reasons: ARI left the async job QUEUED for 45 min twice, and ESA ran it but astropy refused the
# VOTable answer ("E01: Invalid size specifier '50x' for a char field (in field 'original_solution_types')"), a DR4
# column brought in by "o.*". The per-TOI cone fallback then crawled (ARI read time-outs, ESA HTTP 503).
#
# What this wrapper changes (transport only; the frozen module is imported UNCHANGED; build(), grade() and every
# threshold are untouched):
#   1. The frozen GAIA_SELECT text with "o.*" replaced by the explicit orbit columns build() reads.
#   2. TAP *sync* upload in chunks of 300 TOIs, answered as CSV (no VOTable parsing), ESA then ARI, 3 rounds.
#   3. A chunk that fails on both hosts falls back to per-TOI cones (CSV, both hosts) for that chunk only; TOIs that
#      still fail are recorded in /out/toi_dr4_failed_cones.json.
#   4. Rows so far are checkpointed to /out/toi_dr4_rows_partial.csv after every chunk.
# Dated deviation: findings/2026-12-07-toi-dr4-transport-v5.md in munimtechnologies/gaia-orbit-transits.
import csv
import io
import json
import os
import sys
import threading
import time
import urllib.parse

import toi_dr4_orbits as F

ESA = "https://gea.esac.esa.int/tap-server/tap"
ARI = "https://gaia.ari.uni-heidelberg.de/tap"
HOSTS = (ESA, ARI)
COLS = ("o.source_id, o.solution_type, o.period, o.period_error, o.semi_amplitude_primary, "
        "o.semi_amplitude_primary_error, o.eccentricity, o.significance, o.arg_periastron, o.t_periastron")
STATE = {"chunks": [], "cone_failed": [], "out_dir": "out"}


def explicit_query(src, r_deg):
    q = F.GAIA_SELECT.format(src=src, r=r_deg)
    if q.count("o.*") != 1:
        raise RuntimeError("frozen GAIA_SELECT changed shape")
    return q.replace("o.*", COLS)


def chunks(seq, n):
    return [seq[i:i + n] for i in range(0, len(seq), n)]


def sync_upload_csv(host, query, tab, name="tois", timeout=900):
    import requests  # noqa: WPS433  (installed with pyvo)
    buf = io.BytesIO()
    tab.write(buf, format="votable")
    data = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query,
            "UPLOAD": "%s,param:%s" % (name, name)}
    files = {name: (name + ".xml", buf.getvalue(), "application/x-votable+xml")}
    r = requests.post(host + "/sync", data=data, files=files, headers=F.UA, timeout=(60, timeout))
    r.raise_for_status()
    if r.text.lstrip().startswith("<"):
        raise RuntimeError("TAP answered a VOTable/HTML document, not CSV: " + r.text[:300])
    return F.csv_rows(r.text)


def cone_rows(t, r_deg):
    q = ("SELECT '%s' AS toi, g.phot_g_mean_mag AS g_mag, "
         "DISTANCE(POINT('ICRS', g.ra, g.dec), POINT('ICRS', %.8f, %.8f)) * 3600.0 AS dist_arcsec, %s "
         "FROM gaiadr4.gaia_source AS g JOIN gaiadr4.nss_two_body_orbit AS o ON o.source_id = g.source_id "
         "WHERE 1 = CONTAINS(POINT('ICRS', g.ra, g.dec), CIRCLE('ICRS', %.8f, %.8f, %.6f)) "
         "AND o.semi_amplitude_primary IS NOT NULL") % (t["toi"], t["ra"], t["dec"], COLS, t["ra"], t["dec"], r_deg)
    for attempt in range(4):
        host = HOSTS[attempt % 2]
        url = host + "/sync?" + urllib.parse.urlencode({"LANG": "ADQL", "FORMAT": "csv", "REQUEST": "doQuery",
                                                        "QUERY": q})
        try:
            return F.csv_rows(F.http_get(url, timeout=120))
        except Exception as exc:  # noqa: BLE001
            print("cone", t["toi"], host, "attempt", attempt, str(exc)[:120], file=sys.stderr, flush=True)
            time.sleep(5 * (attempt + 1))
    return None


def upload_v5(tois, size=300, sync=sync_upload_csv, cone=cone_rows, pause=60):
    from astropy.table import Table  # noqa: WPS433
    r_deg = F.MATCH_RADIUS_ARCSEC / 3600.0
    q = explicit_query("TAP_UPLOAD.tois AS t", r_deg)
    good = [t for t in tois if t["ra"] is not None and t["dec"] is not None]
    rows = []
    for k, part in enumerate(chunks(good, size)):
        tab = Table({"toi": [str(t["toi"]) for t in part], "ra": [t["ra"] for t in part],
                     "dec": [t["dec"] for t in part]})
        got, how = None, None
        for rnd in range(3):
            for host in HOSTS:
                try:
                    got, how = sync(host, q, tab), host
                    break
                except Exception as exc:  # noqa: BLE001
                    print("chunk", k, host, "round", rnd, "failed:", str(exc)[:300], file=sys.stderr, flush=True)
            if got is not None:
                break
            time.sleep(pause * (rnd + 1))
        if got is None:
            got, how = [], "cones"
            for t in part:
                c = cone(t, r_deg)
                if c is None:
                    STATE["cone_failed"].append(str(t["toi"]))
                else:
                    got.extend(c)
        rows.extend(got)
        STATE["chunks"].append({"chunk": k, "n_tois": len(part), "via": how, "rows": len(got)})
        print("chunk", k, "via", how, "->", len(rows), "rows", file=sys.stderr, flush=True)
        checkpoint(rows)
    return rows


def checkpoint(rows):
    out = STATE["out_dir"]
    if rows:
        keys = sorted({k for r in rows for k in r})
        with open(os.path.join(out, "toi_dr4_rows_partial.csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    dump_state()


def dump_state():
    out = STATE["out_dir"]
    with open(os.path.join(out, "toi_dr4_transport.json"), "w", encoding="utf-8") as fh:
        json.dump({"version": "transport-v5", "chunks": STATE["chunks"]}, fh, indent=1)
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
    print("frozen module", F.VERSION, "transport v5, hosts", HOSTS, file=sys.stderr, flush=True)
    threading.Thread(target=_heartbeat, daemon=True).start()
    F.gaia_matches_upload = upload_v5
    F.gaia_matches_cones = lambda tois: []  # never reached: upload_v5 falls back per chunk and does not raise
    rc = F.main(argv)
    dump_state()
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
