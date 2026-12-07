# SPDX-License-Identifier: Apache-2.0
# Transport-only re-run of the frozen dr4_transit_rv.py 0.1.0 (MV2, Munim, Inc.; made with AI agents in his name).
#
# Why v4 (6 Dec 2026): v3 ran 12 h on 5 Dec and was killed with no output. The frozen per-star DataLink URL asks
# for DATA_STRUCTURE=DATAMODEL_STANDARD, which the ESA data server answered with HTTP 500 when we tried it by hand
# (DATAMODEL_GAIA works), and each failed star costs 4 tries with 15+30+60+120 s of sleep, about 225 s per star, so
# 1,007 candidates could never finish. The bulk epoch table (gaiadr4.rvs_epoch_parameters_single) is not served by
# ARI Heidelberg (checked 6 Dec 2026 via tap_schema), so DataLink is the only route.
#
# What this wrapper changes (transport only; it imports the frozen module UNCHANGED):
#   1. Table queries: ARI first, then ESA, 2 attempts per route (v3: ESA first). ESA's TAP answered HTTP 503 on
#      6 Dec ~15:30 UTC while ARI answered.
#   2. Per-star epochs: DataLink with DATAMODEL_GAIA first, DATAMODEL_STANDARD second; 3 tries with 10/20 s sleeps.
#      The reply is parsed by the frozen parse_epoch_csv; only column NAMES are mapped to the frozen ones if the
#      server uses an alias (see ALIASES). The validity rule, times, fit, thresholds and grading are untouched.
#   3. A probe before the run: TOI-2836 (Gaia DR4 5595993948897473280), whose 39 velocities we fit before, must
#      parse to >= 30 epochs with a 5-12 km/s amplitude at its TESS period. If not, the raw reply headers are saved
#      to /out/probe/ and the job stops (exit 3) instead of burning 12 h. ESA outages are waited out for up to 2 h.
#   4. Progress lines every 50 stars and a heartbeat; the frozen log is written to /out even if the run fails.
# Dated deviation: findings/2026-12-06-dr4-jobs-transport-v4.md in munimtechnologies/gaia-orbit-transits.
import csv
import functools
import io
import json
import math
import os
import sys
import threading
import time
import urllib.parse
import zipfile

import dr4_transit_rv as F

VERSION = "transport-v4"
DL_GAIA = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PARAMETERS_RVS_SINGLE&ID={sid}"
           "&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_GAIA")
DL_STANDARD = F.DATALINK
PROBE_SID, PROBE_P = "5595993948897473280", 3.2379325
ALIASES = {
    "obs_time_rv": ("obs_time_rv", "rv_obs_time", "obs_time", "time", "transit_time", "rv_time"),
    "radial_velocity": ("radial_velocity", "rv", "rv_value", "radial_velocity_value"),
    "radial_velocity_error": ("radial_velocity_error", "rv_error", "rv_err", "radial_velocity_err"),
    "rv_validity_flag": ("rv_validity_flag", "validity_flag", "rv_valid", "rv_flag"),
}
STATE = {"n": 0, "fail": 0, "route": {}}


def normalise_header(text):
    """Rename alias columns to the frozen names (case-insensitive). Data rows are not touched."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines:
        return ""
    head = next(csv.reader([lines[0]]))
    low = [h.strip().lower() for h in head]
    out = list(head)
    for frozen, names in ALIASES.items():
        if frozen in low:
            out[low.index(frozen)] = frozen
            continue
        for alt in names:
            if alt in low:
                out[low.index(alt)] = frozen
                break
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow(out)
    return buf.getvalue() + "\n".join(lines[1:])


def unpack(raw):
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        names = [n for n in z.namelist() if n.lower().endswith((".csv", ".ecsv"))] or z.namelist()
        if not names:
            return ""
        raw = z.read(names[0])
    return raw.decode("utf-8", "replace")


def fetch_text(sid, url_fmt, tries=3):
    last = None
    for attempt in range(tries):
        try:
            raw, _ = F.http(url_fmt.format(sid=sid), timeout=120)
            return unpack(raw), None
        except Exception as exc:  # noqa: BLE001
            last = str(exc)[:200]
            time.sleep(10 * (attempt + 1))
    return None, last


def fetch_epochs_v4(sid, log):
    STATE["n"] += 1
    errs = []
    for name, fmt in (("gaia", DL_GAIA), ("standard", DL_STANDARD)):
        txt, err = fetch_text(sid, fmt)
        if txt is None:
            errs.append("%s: %s" % (name, err))
            continue
        ep = F.parse_epoch_csv(normalise_header(txt))
        STATE["route"][name] = STATE["route"].get(name, 0) + 1
        if STATE["n"] % 50 == 0:
            print("stars %d failed %d routes %s" % (STATE["n"], STATE["fail"], STATE["route"]), flush=True)
        return ep
    STATE["fail"] += 1
    log.append("epochs %s failed: %s" % (sid, "; ".join(errs)))
    return None


def amplitude(ep, P):
    f = F.rv_fit(ep, P, 0.0)
    return None if f is None else math.hypot(f["K"], f["b"])


def probe(out_dir, max_wait_s=7200):
    os.makedirs(os.path.join(out_dir, "probe"), exist_ok=True)
    t_end = time.time() + max_wait_s
    report = {"sid": PROBE_SID, "tries": []}
    while True:
        for name, fmt in (("gaia", DL_GAIA), ("standard", DL_STANDARD)):
            txt, err = fetch_text(PROBE_SID, fmt, tries=2)
            entry = {"route": name, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "error": err}
            if txt is not None:
                with open(os.path.join(out_dir, "probe", "toi2836_%s.csv" % name), "w", encoding="utf-8") as fh:
                    fh.write(txt[:20000])
                ep = F.parse_epoch_csv(normalise_header(txt))
                amp = amplitude(ep, PROBE_P)
                entry.update({"n_epochs": len(ep), "amplitude_kms": amp,
                              "header": (txt.splitlines() or [""])[0][:500]})
                if len(ep) >= 30 and amp is not None and 5.0 <= amp <= 12.0:
                    entry["ok"] = True
                    report["tries"].append(entry)
                    report["chosen"] = name
                    dump(os.path.join(out_dir, "probe", "probe.json"), report)
                    return name
            report["tries"].append(entry)
            dump(os.path.join(out_dir, "probe", "probe.json"), report)
        parsed = any(t.get("n_epochs") is not None for t in report["tries"])
        if parsed or time.time() > t_end:
            return None
        print("probe: server not answering, waiting 10 min", flush=True)
        time.sleep(600)


def dump(path, doc):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)


def _heartbeat():
    t0 = time.time()
    while True:
        time.sleep(600)
        print("heartbeat %.0f min stars %d failed %d" % ((time.time() - t0) / 60.0, STATE["n"], STATE["fail"]),
              flush=True)


def install(route):
    F.run_query_orig = getattr(F, "run_query_orig", F.run_query)
    F.run_query = functools.partial(F.run_query_orig, bases=(F.ARI_TAP, F.ESA_TAP), attempts=2)
    F.fetch_epochs = fetch_epochs_v4
    if route == "standard":
        globals()["DL_GAIA"], globals()["DL_STANDARD"] = DL_STANDARD, DL_GAIA


def main(argv):
    out_dir = "out"
    if "--out-dir" in argv:
        out_dir = argv[argv.index("--out-dir") + 1]
    os.makedirs(out_dir, exist_ok=True)
    print("frozen module", F.VERSION, VERSION, flush=True)
    threading.Thread(target=_heartbeat, daemon=True).start()
    route = probe(out_dir)
    if route is None:
        print("probe failed: see probe/probe.json; stopping without running the frozen search", flush=True)
        return 3
    print("probe ok, route", route, flush=True)
    install(route)
    rc = F.main(argv)
    dump(os.path.join(out_dir, "transport_v4_stats.json"), STATE)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
