# dr4_step0.py - Gaia DR4 release-day step 0: fetch once, grade the frozen tests (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Step 0 of runbook/dr4-checklist.md, written 2026-12-02 ~09:00 UTC, before Gaia DR4 was public.

1. Waits (bounded) until the ESA Gaia archive serves gaiadr4.
2. Maps every DR3 source id below to its DR4 id (gaiadr4.dr3_neighbourhood, smallest angular_distance;
   else the same id if gaiadr4.gaia_source has it).
3. Reads gaiadr4.nss_two_body_orbit and gaiadr4.vari_eclipsing_binary rows for those ids, and the
   G-band epoch photometry of each by DataLink (EPOCH_PHOTOMETRY; DATAMODEL_STANDARD, then DATAMODEL_GAIA).
4. Grades tests D1, D2 and D3 of findings/2026-11-29-neowise-pair-dr4-prereg.md for TYC 3384-347-1 and
   TYC 1316-1554-1. If this code and that text disagree, the text binds. The D3 statistic is copied
   (not imported) from asassn_grade.py 0.1.0 / pair_common.py 0.1.0 (neowise-pair-tess-v1).
5. Writes the input files of the frozen graders dr4_oos_grade.py 0.1.0 (in_oos/<id>.csv) and
   dr4_k3_followup.py 0.1.0 (in_k3/<dr3 id>.csv + k3_orbits.csv), which run as later job steps.

Epoch rejection follows runbook/dr4-datalink-rename.md (amendment of 28 Nov, before DR4):
DATAMODEL_STANDARD: drop if rejected_by_photometry or rejected_by_variability is true.
DATAMODEL_GAIA: drop if g_n_obs = 0 or g_flux is not finite and positive. Nothing else is dropped.
Times: Gaia time (BJD TCB - 2455197.5) -> BTJD = t - 1802.5 (findings/2026-11-28-dr4-time-origins.md).

Exit codes: 0 done; 3 gaiadr4 not served within --wait-minutes; 4 id map or orbit query failed.
"""
import argparse
import csv
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
import zipfile

VERSION = "0.1.0"
ESA_TAP = "https://gea.esac.esa.int/tap-server/tap"
AIP_TAP = "https://gaia.aip.de/tap"
DATALINK = "https://gea.esac.esa.int/data-server/data"
UA = {"User-Agent": "gaia-orbit-transits-dr4-step0/0.1.0"}
GAIA_TIME_MINUS_BTJD = 1802.5
DR3_END_BTJD = 901.5
D2_REL_TOL = 0.001

# ---- copied from pair_common.py 0.1.0 (frozen NEOWISE ephemerides; gaia_* = DR3, reported only) ----
STARS = {
    "TYC 3384-347-1": {
        "source_id": "968093290740779008",
        "P": 4.000757, "T0": 389.4197, "sec": 0.5007, "hw": 0.035, "core": 0.015,
        "gaia_P": 4.00116087, "gaia_T0": 389.4465, "gaia_sec": 0.4797, "gaia_P_err": 0.000204,
    },
    "TYC 1316-1554-1": {
        "source_id": "3350075697770930304",
        "P": 1.6261734, "T0": 387.9711, "sec": 0.488, "hw": 0.060, "core": 0.020,
        "gaia_P": 1.62628433, "gaia_T0": 387.9941, "gaia_sec": 0.4558, "gaia_P_err": 0.0000141,
    },
}
FAINT_MIN = 0.04
FAINT_SIGMA = 3.0
P_CONFIRM = 1e-3
MIN_NIGHTS = 3
MIN_BAND_POINTS = 20
CORE_MIN_POINTS = 10
CORE_MIN_DEPTH = 0.02

# dr4_oos_grade.py 0.1.0 ids (files named <id>.csv) and dr4_k3_followup.py 0.1.0 ids (files <dr3 id>.csv)
OOS = {"A1": "5854558019550047872", "A2": "4576721896566803072", "A3": "4289848214689460736",
       "A4": "3350386649103238016", "O1": "4535010166315168640", "O2": "391817260687992960",
       "O3": "5890772462234597504", "O4": "5893422117806670464", "O5": "5891565832921994240"}
K3 = ["2000830001125603968", "4318964656978448768", "5593964250420651904", "5788341516611358720",
      "1981522645662869504", "3331368263337545984", "3699571785236018944", "4118543341091840512",
      "5742769435400278528"]
# Reported only: TYC 7628-1267-1 (withdrawn; sectors test pending) and HD 125386 B (which-star test).
REPORT_ONLY = {"TYC 7628-1267-1": "5576469852185715200", "HD 125386 B": "5854558023859109760"}


def phase(t, T0, P):
    """Phase of time t on (T0, P), wrapped to (-0.5, 0.5]."""
    x = ((t - T0) / P) % 1.0
    if x > 0.5:
        x -= 1.0
    return x


def cdist(a, b):
    d = (a - b) % 1.0
    return min(d, 1.0 - d)


def in_window(f, star):
    return cdist(f, 0.0) <= star["hw"] or cdist(f, star["sec"]) <= star["hw"]


def union_width(star):
    return min(1.0, 4.0 * star["hw"])


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return float("nan")
    m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def mad_sigma(xs):
    m = median(xs)
    return 1.4826 * median([abs(x - m) for x in xs])


def binom_sf(k, n, p):
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return min(1.0, sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1)))


def grade_band(tp, star):
    """tp: list of (t_btjd, mag). Frozen statistic (asassn_grade.grade_band 0.1.0, unchanged)."""
    res = {"n_points": len(tp)}
    if len(tp) < MIN_BAND_POINTS:
        res["verdict"] = "UNUSABLE"
        return res
    ds = [x[1] for x in tp]
    m0, s = median(ds), mad_sigma(ds)
    thr = max(FAINT_SIGMA * s, FAINT_MIN)
    w = union_width(star)
    faint = [x for x in tp if x[1] - m0 >= thr]
    inw = [x for x in faint if in_window(phase(x[0], star["T0"], star["P"]), star)]
    n, k = len(faint), len(inw)
    nights = len({math.floor(x[0]) for x in inw})
    p = binom_sf(k, n, w)
    f_all = [phase(x[0], star["T0"], star["P"]) for x in tp]
    core_p = [x[1] for x, f in zip(tp, f_all) if cdist(f, 0.0) <= star["core"]]
    core_s = [x[1] for x, f in zip(tp, f_all) if cdist(f, star["sec"]) <= star["core"]]
    confirmed = p < P_CONFIRM and nights >= MIN_NIGHTS
    fail1 = n >= 5 and k / float(n) <= 2.0 * w
    fail2 = len(core_p) >= CORE_MIN_POINTS and median(core_p) - m0 < CORE_MIN_DEPTH
    if confirmed and (fail1 or fail2):
        verdict = "SPLIT"
    elif confirmed:
        verdict = "CONFIRMED"
    elif fail1 or fail2:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    k_pri = sum(1 for x in inw if cdist(phase(x[0], star["T0"], star["P"]), 0.0) <= star["hw"])
    res.update({
        "m0": m0, "s": s, "threshold": thr, "w": w, "n_faint": n, "k_in_window": k, "k_primary": k_pri,
        "k_secondary": k - k_pri, "nights_in_window": nights, "p_binom": p,
        "n_core_primary": len(core_p), "core_primary_minus_m0": (median(core_p) - m0) if core_p else None,
        "n_core_secondary": len(core_s), "core_secondary_minus_m0": (median(core_s) - m0) if core_s else None,
        "fail_ratio": bool(fail1), "fail_core_absent": bool(fail2), "verdict": verdict,
        "faint": [{"t_btjd": round(x[0], 5), "dmag": round(x[1] - m0, 4),
                   "phase": round(phase(x[0], star["T0"], star["P"]), 5),
                   "in": in_window(phase(x[0], star["T0"], star["P"]), star)} for x in faint],
    })
    return res
# ---- end of copied code ----


def fnum(x):
    if x is None:
        return None
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "null", "none", "--"):
        return None
    try:
        y = float(s)
    except ValueError:
        return None
    return y if math.isfinite(y) else None


def flag(x):
    return str(x).strip().lower() in ("1", "true", "t", "yes")


def d1_verdict(p4, s4, p_neowise, p_dr3):
    """Test D1. p4/s4 None -> ABSENT (counted as NEITHER)."""
    if p4 is None or s4 is None:
        return "ABSENT"
    dn, dd = abs(p4 - p_neowise), abs(p4 - p_dr3)
    if dn < dd and dn <= 3.0 * s4:
        return "NEOWISE_FAVOURED"
    if dd < dn and dd <= 3.0 * s4:
        return "DR3_FAVOURED"
    return "NEITHER"


def d2_verdict(frequency, p_neowise):
    """Test D2 from a vari_eclipsing_binary frequency (1/d). None -> ABSENT."""
    if frequency is None:
        return "ABSENT", None
    if frequency <= 0:
        return "OTHER_PERIOD", None
    pv = 1.0 / frequency
    for x in (p_neowise, 2.0 * p_neowise, 0.5 * p_neowise):
        if abs(pv / x - 1.0) <= D2_REL_TOL:
            return "PASS", pv
    return "OTHER_PERIOD", pv


def pick_orbit(rows):
    """Spectroscopic or combined solution (type contains 'SB') with the smallest period_error."""
    best = None
    for r in rows:
        st = str(r.get("solution_type") or r.get("nss_solution_type") or "")
        p, e = fnum(r.get("period")), fnum(r.get("period_error"))
        if "SB" not in st or p is None or e is None:
            continue
        if best is None or e < best[0]:
            best = (e, r)
    return best[1] if best else None


def pick_dr4_id(rows, dr3_id):
    """dr3_neighbourhood rows for one DR3 id -> DR4 source_id with the smallest angular_distance
    (ties: the row whose DR4 id equals the DR3 id)."""
    best = None
    for r in rows:
        if str(r.get("dr3_source_id")).strip() != dr3_id:
            continue
        d = fnum(r.get("angular_distance"))
        d = 1e9 if d is None else d
        key = (d, 0 if str(r.get("source_id")).strip() == dr3_id else 1)
        if best is None or key < best[0]:
            best = (key, str(r.get("source_id")).strip())
    return best[1] if best else None


def parse_epochs(text):
    """Epoch photometry CSV/ECSV text -> (mode, columns, rows). Each row: btjd, g, rejected_phot,
    rejected_var, noisy (None if no flags column). G band only."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return "EMPTY", [], []
    rd = csv.DictReader(lines)
    cols = [c.strip().lower() for c in (rd.fieldnames or [])]
    out = []
    if "g_obs_time" in cols:
        mode = "DATAMODEL_GAIA"
        for raw in rd:
            r = {k.strip().lower(): v for k, v in raw.items() if k}
            t, m = fnum(r.get("g_obs_time")), fnum(r.get("g_mag"))
            if t is None or m is None:
                continue
            nobs, fl = fnum(r.get("g_n_obs")), fnum(r.get("g_flux"))
            rej = (nobs is not None and nobs == 0) or fl is None or fl <= 0
            out.append(_row(t, m, rej, False, r.get("g_other_flags")))
    elif "time" in cols and "mag" in cols:
        mode = "DATAMODEL_STANDARD"
        for raw in rd:
            r = {k.strip().lower(): v for k, v in raw.items() if k}
            if "band" in r and str(r.get("band")).strip().upper() != "G":
                continue
            t, m = fnum(r.get("time")), fnum(r.get("mag"))
            if t is None or m is None:
                continue
            out.append(_row(t, m, flag(r.get("rejected_by_photometry", 0)),
                            flag(r.get("rejected_by_variability", 0)),
                            r.get("other_flags", r.get("g_other_flags"))))
    else:
        raise ValueError("unknown epoch columns: %s" % cols)
    out.sort(key=lambda x: x["btjd"])
    return mode, cols, out


def _row(t, m, rej_phot, rej_var, other):
    btjd = t - 2457000.0 if t > 2400000.0 else t - GAIA_TIME_MINUS_BTJD
    o = fnum(other)
    noisy = None if o is None else bool((int(o) >> 12) & 1)
    return {"btjd": btjd, "g": m, "rejected_phot": 1 if rej_phot else 0, "rejected_var": 1 if rej_var else 0,
            "noisy": noisy}


def usable(rows, after_dr3=True):
    return [(r["btjd"], r["g"]) for r in rows
            if not r["rejected_phot"] and not r["rejected_var"] and (not after_dr3 or r["btjd"] > DR3_END_BTJD)]


def unpack(blob):
    """DataLink reply bytes -> list of (name, text). Zip archives are opened; XML errors raise."""
    if blob[:2] == b"PK":
        out = []
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for n in z.namelist():
                if n.lower().endswith((".csv", ".ecsv", ".txt")):
                    out.append((n, z.read(n).decode("utf-8", "replace")))
        return out
    text = blob.decode("utf-8", "replace")
    if text.lstrip().startswith("<"):
        raise RuntimeError("XML reply: " + text[:400])
    return [("reply.csv", text)]


def grade_pair_star(name, star, dr4_id, orbit_rows, eb_rows, epochs):
    orb = pick_orbit(orbit_rows)
    p4 = fnum(orb.get("period")) if orb else None
    s4 = fnum(orb.get("period_error")) if orb else None
    d1 = d1_verdict(p4, s4, star["P"], star["gaia_P"])
    freq = fnum(eb_rows[0].get("frequency")) if eb_rows else None
    d2, pv = d2_verdict(freq, star["P"])
    after = usable(epochs, True)
    d3 = grade_band(after, star)
    dr3_star = dict(star, P=star["gaia_P"], T0=star["gaia_T0"], sec=star["gaia_sec"])
    rep_all = grade_band(usable(epochs, False), star)
    rep_dr3 = grade_band(after, dr3_star)
    noisy_in = sum(1 for r in epochs if r["noisy"] and r["btjd"] > DR3_END_BTJD
                   and in_window(phase(r["btjd"], star["T0"], star["P"]), star))
    overall = ("CONFIRMED_GAIA_AND_NEOWISE" if d3["verdict"] == "CONFIRMED" and d1 != "DR3_FAVOURED"
               else "NOT_CONFIRMED_BY_D3" if d3["verdict"] != "CONFIRMED" else "D1_DR3_FAVOURED")
    return {"name": name, "dr3_source_id": star["source_id"], "dr4_source_id": dr4_id,
            "D1": {"verdict": d1, "P4": p4, "s4": s4, "solution_type": (orb or {}).get("solution_type")
                   or (orb or {}).get("nss_solution_type"), "P_neowise": star["P"], "P_dr3": star["gaia_P"],
                   "n_orbit_rows": len(orbit_rows)},
            "D2": {"verdict": d2, "period": pv, "frequency": freq, "n_rows": len(eb_rows),
                   "row": eb_rows[0] if eb_rows else None},
            "D3": d3,
            "reported_all_dr4_epochs": {k: rep_all.get(k) for k in ("verdict", "n_points", "n_faint",
                                                                     "k_in_window", "p_binom")},
            "reported_dr3_ephemeris": {k: rep_dr3.get(k) for k in ("verdict", "n_points", "n_faint",
                                                                    "k_in_window", "p_binom")},
            "n_epochs_g": len(epochs), "n_usable_after_dr3": len(after),
            "noisy_flagged_in_window_reported": noisy_in, "overall": overall}


# ------------------------------------------------------------------ network
def tap(base, query, timeout=240):
    data = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
                                   "QUERY": query}).encode()
    req = urllib.request.Request(base + "/sync", data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read().decode("utf-8", "replace")
    if text.lstrip().startswith("<"):
        raise RuntimeError("TAP error: " + text[:600])
    return list(csv.DictReader(io.StringIO(text)))


def tap_any(query, log, tries=3):
    last = None
    for base in (ESA_TAP, AIP_TAP):
        for i in range(tries):
            try:
                rows = tap(base, query)
                log.append({"tap": base, "query": query[:300], "rows": len(rows)})
                return rows, base
            except Exception as exc:  # noqa: BLE001
                last = exc
                log.append({"tap": base, "query": query[:300], "error": repr(exc)[:400]})
                time.sleep(10 * (i + 1))
    raise RuntimeError("all TAP services failed: %r" % (last,))


def wait_for_dr4(minutes, log):
    t_end = time.time() + 60.0 * minutes
    while True:
        try:
            tap_any("SELECT TOP 1 source_id FROM gaiadr4.dr3_neighbourhood", log, tries=1)
            return True
        except Exception:  # noqa: BLE001
            if time.time() > t_end:
                return False
            time.sleep(300)


def fetch_epochs(dr4_id, log):
    templates = [
        "RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={sid}&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD",
        "RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={sid}&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_GAIA",
        "RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID=Gaia%20DR4%20{sid}&FORMAT=CSV&DATA_STRUCTURE=DATAMODEL_STANDARD",
    ]
    for tpl in templates:
        url = DATALINK + "?" + tpl.format(sid=dr4_id)
        for i in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=240) as r:
                    blob = r.read()
                parts = unpack(blob)
                for name, text in parts:
                    mode, cols, rows = parse_epochs(text)
                    if rows:
                        log.append({"datalink": url, "file": name, "mode": mode, "rows": len(rows)})
                        return mode, cols, rows, text
                log.append({"datalink": url, "error": "no G epochs in %d file(s)" % len(parts)})
                break
            except Exception as exc:  # noqa: BLE001
                log.append({"datalink": url, "error": repr(exc)[:400]})
                time.sleep(10 * (i + 1))
    return "NONE", [], [], ""


def write_grader_csv(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["btjd", "g", "rejected_phot", "rejected_var"])
        for r in rows:
            w.writerow(["%.6f" % r["btjd"], "%.5f" % r["g"], r["rejected_phot"], r["rejected_var"]])


def ids_sql(ids):
    return ",".join(str(int(x)) for x in ids)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/out")
    ap.add_argument("--wait-minutes", type=float, default=150.0)
    a = ap.parse_args(argv)
    for sub in ("raw", "in_oos", "in_k3"):
        os.makedirs(os.path.join(a.out_dir, sub), exist_ok=True)
    log = []
    doc = {"version": VERSION, "rules": "findings/2026-11-29-neowise-pair-dr4-prereg.md",
           "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "log": log}

    def save():
        with open(os.path.join(a.out_dir, "dr4_step0.json"), "w") as fh:
            json.dump(doc, fh, indent=1, default=str)

    if not wait_for_dr4(a.wait_minutes, log):
        doc["status"] = "DR4_NOT_SERVED"
        save()
        print("gaiadr4 not served within %.0f min" % a.wait_minutes)
        return 3
    doc["dr4_seen_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    dr3_ids = sorted({s["source_id"] for s in STARS.values()} | set(OOS.values()) | set(K3)
                     | set(REPORT_ONLY.values()))
    try:
        nb, _ = tap_any("SELECT source_id, dr3_source_id, angular_distance, magnitude_difference "
                        "FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN (%s)" % ids_sql(dr3_ids), log)
        idmap = {d: pick_dr4_id(nb, d) for d in dr3_ids}
        missing = [d for d in dr3_ids if not idmap[d]]
        if missing:
            gs, _ = tap_any("SELECT source_id FROM gaiadr4.gaia_source WHERE source_id IN (%s)"
                            % ids_sql(missing), log)
            have = {str(r.get("source_id")).strip() for r in gs}
            for d in missing:
                if d in have:
                    idmap[d] = d
        doc["id_map"] = idmap
        doc["neighbourhood_rows"] = nb
        dr4_ids = sorted({v for v in idmap.values() if v})
        orbits, _ = tap_any("SELECT * FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (%s)"
                            % ids_sql(dr4_ids), log)
    except Exception as exc:  # noqa: BLE001
        doc["status"] = "QUERY_FAILED"
        doc["error"] = repr(exc)
        save()
        return 4
    try:
        ebs, _ = tap_any("SELECT * FROM gaiadr4.vari_eclipsing_binary WHERE source_id IN (%s)"
                         % ids_sql(dr4_ids), log)
    except Exception as exc:  # noqa: BLE001
        ebs = []
        doc["vari_eclipsing_binary_error"] = repr(exc)
    try:
        cls, _ = tap_any("SELECT * FROM gaiadr4.vari_classifier_result WHERE source_id IN (%s)"
                         % ids_sql(dr4_ids), log, tries=1)
        doc["vari_classifier_rows_reported"] = cls
    except Exception as exc:  # noqa: BLE001
        doc["vari_classifier_error_reported"] = repr(exc)[:300]

    def rows_for(table, dr4_id):
        return [r for r in table if str(r.get("source_id")).strip() == dr4_id]

    with open(os.path.join(a.out_dir, "dr4_orbits_raw.csv"), "w", newline="") as fh:
        if orbits:
            keys = sorted({k for r in orbits for k in r})
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in orbits:
                w.writerow(r)
    doc["vari_eclipsing_binary_rows"] = ebs

    epochs = {}
    doc["epoch_files"] = {}
    for d in dr3_ids:
        dr4_id = idmap.get(d)
        if not dr4_id:
            epochs[d] = []
            doc["epoch_files"][d] = {"mode": "NO_DR4_ID"}
            continue
        mode, cols, rows, text = fetch_epochs(dr4_id, log)
        epochs[d] = rows
        doc["epoch_files"][d] = {"dr4_id": dr4_id, "mode": mode, "columns": cols, "n_g": len(rows)}
        if text:
            with open(os.path.join(a.out_dir, "raw", "%s.csv" % d), "w") as fh:
                fh.write(text)
        time.sleep(2)

    doc["pair"] = []
    for name, star in STARS.items():
        d = star["source_id"]
        dr4_id = idmap.get(d)
        res = grade_pair_star(name, star, dr4_id, rows_for(orbits, dr4_id) if dr4_id else [],
                              rows_for(ebs, dr4_id) if dr4_id else [], epochs.get(d, []))
        doc["pair"].append(res)
        print(name, "D1", res["D1"]["verdict"], "D2", res["D2"]["verdict"], "D3", res["D3"]["verdict"],
              "n=%s k=%s p=%s" % (res["D3"].get("n_faint"), res["D3"].get("k_in_window"),
                                  res["D3"].get("p_binom")), "->", res["overall"])

    for sid, d in OOS.items():
        write_grader_csv(os.path.join(a.out_dir, "in_oos", sid + ".csv"), epochs.get(d, []))
    k3_orbit_rows = []
    for d in K3:
        write_grader_csv(os.path.join(a.out_dir, "in_k3", d + ".csv"), epochs.get(d, []))
        dr4_id = idmap.get(d)
        orb = pick_orbit(rows_for(orbits, dr4_id)) if dr4_id else None
        if orb:
            k3_orbit_rows.append(dict(orb, dr3_source_id=d))
    with open(os.path.join(a.out_dir, "k3_orbits.csv"), "w", newline="") as fh:
        keys = sorted({k for r in k3_orbit_rows for k in r}) or ["dr3_source_id"]
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in k3_orbit_rows:
            w.writerow(r)

    doc["report_only"] = {}
    for name, d in REPORT_ONLY.items():
        dr4_id = idmap.get(d)
        orows = rows_for(orbits, dr4_id) if dr4_id else []
        doc["report_only"][name] = {
            "dr3_source_id": d, "dr4_source_id": dr4_id,
            "orbits": [{k: r.get(k) for k in ("solution_type", "nss_solution_type", "period", "period_error",
                                              "eccentricity", "t_periastron")} for r in orows],
            "n_epochs_g": len(epochs.get(d, [])),
            "n_usable_after_dr3": len(usable(epochs.get(d, []), True))}
    doc["status"] = "DONE"
    save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
