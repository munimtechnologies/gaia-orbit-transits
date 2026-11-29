# SPDX-License-Identifier: Apache-2.0
"""asassn_grade 0.1.0 - pre-registered ASAS-SN Sky Patrol v2 test (amendment 1, part B) of the NEOWISE
eclipse ephemerides of TYC 3384-347-1 and TYC 1316-1554-1 (findings/2026-11-29-neowise-pair-prereg.md).

gaia-orbit-transits, MV2 of Munim, Inc. Made with AI agents working in his name. Apache-2.0.
Grading functions are stdlib only; fetching uses the public pyasassn client (installed at run time). Any
failure of the service or client makes ASAS-SN UNTESTED and the script still exits 0.
"""
import argparse
import csv
import json
import math
import os
import subprocess
import sys
import traceback

import pair_common as C

VERSION = "0.1.0"
CONE_ARCSEC = 10.0


def normalise(points):
    """points: list of (t_btjd, mag, camera). Drop cameras with < MIN_CAMERA_POINTS, subtract each camera's
    median. Returns (list of (t, dmag, camera), dropped camera dict)."""
    by = {}
    for t, m, cam in points:
        by.setdefault(cam, []).append((t, m))
    out, dropped = [], {}
    for cam, pts in by.items():
        if len(pts) < C.MIN_CAMERA_POINTS:
            dropped[cam] = len(pts)
            continue
        med = C.median([m for _, m in pts])
        out.extend((t, m - med, cam) for t, m in pts)
    out.sort()
    return out, dropped


def grade_band(tp, star):
    """tp: list of (t_btjd, dmag[, camera]). Frozen statistic of the prereg (ZTF rule, amendment 1 B)."""
    res = {"n_points": len(tp)}
    if len(tp) < C.MIN_BAND_POINTS:
        res["verdict"] = "UNUSABLE"
        return res
    ds = [x[1] for x in tp]
    m0, s = C.median(ds), C.mad_sigma(ds)
    thr = max(C.FAINT_SIGMA * s, C.FAINT_MIN)
    w = C.union_width(star)
    faint = [x for x in tp if x[1] - m0 >= thr]
    inw = [x for x in faint if C.in_window(C.phase(x[0], star["T0"], star["P"]), star)]
    n, k = len(faint), len(inw)
    nights = len({math.floor(x[0]) for x in inw})
    p = C.binom_sf(k, n, w)
    f_all = [C.phase(x[0], star["T0"], star["P"]) for x in tp]
    emp = sum(1 for f in f_all if C.in_window(f, star)) / float(len(tp))
    core_p = [x[1] for x, f in zip(tp, f_all) if C.cdist(f, 0.0) <= star["core"]]
    core_s = [x[1] for x, f in zip(tp, f_all) if C.cdist(f, star["sec"]) <= star["core"]]
    confirmed = p < C.P_CONFIRM and nights >= C.MIN_NIGHTS
    fail1 = n >= 5 and k / float(n) <= 2.0 * w
    fail2 = len(core_p) >= C.CORE_MIN_POINTS and C.median(core_p) - m0 < C.CORE_MIN_DEPTH
    if confirmed and (fail1 or fail2):
        verdict = "SPLIT"
    elif confirmed:
        verdict = "CONFIRMED"
    elif fail1 or fail2:
        verdict = "FAIL"
    else:
        verdict = "INCONCLUSIVE"
    k_pri = sum(1 for x in inw if C.cdist(C.phase(x[0], star["T0"], star["P"]), 0.0) <= star["hw"])
    res.update({
        "m0": m0, "s": s, "threshold": thr, "w": w, "n_faint": n, "k_in_window": k, "k_primary": k_pri,
        "k_secondary": k - k_pri, "nights_in_window": nights, "p_binom": p,
        "empirical_fraction": emp, "p_empirical": C.binom_sf(k, n, emp) if n else 1.0,
        "n_core_primary": len(core_p), "core_primary_minus_m0": (C.median(core_p) - m0) if core_p else None,
        "n_core_secondary": len(core_s), "core_secondary_minus_m0": (C.median(core_s) - m0) if core_s else None,
        "fail_ratio": bool(fail1), "fail_core_absent": bool(fail2), "verdict": verdict,
        "faint": [{"t_btjd": round(x[0], 5), "dmag": round(x[1] - m0, 4),
                   "phase": round(C.phase(x[0], star["T0"], star["P"]), 5),
                   "in": C.in_window(C.phase(x[0], star["T0"], star["P"]), star)} for x in faint],
    })
    return res


def ensure_client():
    try:
        import pyasassn  # noqa: F401
        return "already installed"
    except ImportError:
        pass
    log = []
    for spec in ("pyasassn", "git+https://github.com/asas-sn/skypatrol.git"):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--prefer-binary", spec],
                           capture_output=True, text=True, timeout=900)
        log.append("%s exit %d %s" % (spec, r.returncode, (r.stderr or "")[-400:]))
        if r.returncode == 0:
            try:
                import pyasassn  # noqa: F401
                return "; ".join(log)
            except ImportError as exc:
                log.append("import failed %r" % (exc,))
    raise RuntimeError("pyasassn unavailable: " + " | ".join(log))


def col(df, *names):
    low = {c.lower(): c for c in df.columns}
    for n in names:
        if n.lower() in low:
            return low[n.lower()]
    return None


def fetch_star(client, star):
    try:
        lcs = client.cone_search(ra_deg=star["ra"], dec_deg=star["dec"], radius=CONE_ARCSEC, units="arcsec",
                                 catalog="master_list", download=True)
    except TypeError:
        lcs = client.cone_search(star["ra"], star["dec"], CONE_ARCSEC / 3600.0, download=True)
    df, info = lcs.data, getattr(lcs, "catalog_info", None)
    if df is None or len(df) == 0:
        raise RuntimeError("no light-curve rows in cone")
    idc = col(df, "asas_sn_id")
    chosen, chosen_sep = None, None
    if info is not None and len(info) and idc:
        ra_c, de_c, iid = col(info, "ra_deg", "ra"), col(info, "dec_deg", "dec"), col(info, "asas_sn_id")
        if ra_c and de_c and iid:
            best = None
            for _, r in info.iterrows():
                dra = (float(r[ra_c]) - star["ra"]) * math.cos(math.radians(star["dec"]))
                sep = 3600.0 * math.hypot(dra, float(r[de_c]) - star["dec"])
                if best is None or sep < best[0]:
                    best = (sep, str(r[iid]))
            chosen_sep, chosen = best
    if idc and chosen is None:
        chosen = str(df[idc].astype(str).value_counts().idxmax())
    if idc:
        df = df[df[idc].astype(str) == chosen]
    return df, chosen, chosen_sep


def clean_points(df):
    jc, mc, ec = col(df, "jd", "hjd"), col(df, "mag"), col(df, "mag_err")
    lc, qc, fc, cc = col(df, "limit"), col(df, "quality"), col(df, "phot_filter", "filter"), col(df, "camera")
    if not (jc and mc):
        raise RuntimeError("missing jd/mag columns: %s" % list(df.columns))
    bands, n_raw = {}, 0
    for _, r in df.iterrows():
        n_raw += 1
        try:
            t, m = float(r[jc]), float(r[mc])
        except (TypeError, ValueError):
            continue
        if not (math.isfinite(t) and math.isfinite(m)):
            continue
        if qc and str(r[qc]).strip().upper() != "G":
            continue
        if ec:
            try:
                e = float(r[ec])
            except (TypeError, ValueError):
                continue
            if not (math.isfinite(e) and e < 0.1):
                continue
        if lc:
            try:
                lim = float(r[lc])
                if math.isfinite(lim) and m >= lim:
                    continue
            except (TypeError, ValueError):
                pass
        band = str(r[fc]).strip() if fc else "V"
        cam = str(r[cc]).strip() if cc else "all"
        t_btjd = t - 2457000.0 if t > 2400000.0 else t
        bands.setdefault(band, []).append((t_btjd, m, cam))
    return bands, n_raw


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="/out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    out = {"version": VERSION, "common_version": C.VERSION, "stars": []}
    try:
        out["install"] = ensure_client()
        from pyasassn.client import SkyPatrolClient
        client = SkyPatrolClient()
    except Exception as exc:  # noqa: BLE001
        out["verdict_all"] = "UNTESTED"
        out["error"] = "%r" % (exc,)
        out["trace"] = traceback.format_exc()[-2000:]
        client = None
    for name, star in C.STARS.items():
        res = {"name": name}
        if client is None:
            res["verdict"] = "UNTESTED"
            out["stars"].append(res)
            continue
        try:
            df, aid, sep = fetch_star(client, star)
            bands, n_raw = clean_points(df)
            res.update({"asas_sn_id": aid, "sep_arcsec": sep, "n_raw": n_raw, "bands": {}})
            verdicts = []
            for band, pts in sorted(bands.items()):
                tp, dropped = normalise(pts)
                g = grade_band(tp, star)
                g["dropped_cameras"] = dropped
                res["bands"][band] = g
                verdicts.append(g["verdict"])
                fn = os.path.join(a.out_dir, "asassn_%s_%s.csv" % (name.replace(" ", "_"), band))
                with open(fn, "w", newline="") as fh:
                    wr = csv.writer(fh)
                    wr.writerow(["t_btjd", "dmag_camnorm", "camera", "phase_neowise"])
                    for t, d, cam in tp:
                        wr.writerow(["%.6f" % t, "%.4f" % d, cam, "%.5f" % C.phase(t, star["T0"], star["P"])])
            usable = [v for v in verdicts if v != "UNUSABLE"]
            if not usable:
                res["verdict"] = "UNTESTED"
            elif "FAIL" in usable:
                res["verdict"] = "FAIL" if "CONFIRMED" not in usable else "SPLIT"
            elif "CONFIRMED" in usable and "SPLIT" not in usable:
                res["verdict"] = "CONFIRMED"
            elif "SPLIT" in usable:
                res["verdict"] = "SPLIT"
            else:
                res["verdict"] = "INCONCLUSIVE"
        except Exception as exc:  # noqa: BLE001
            res.update({"verdict": "UNTESTED", "error": "%r" % (exc,), "trace": traceback.format_exc()[-2000:]})
        out["stars"].append(res)
    with open(os.path.join(a.out_dir, "asassn_grade.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=str)
    for s in out["stars"]:
        line = [s["name"], s.get("verdict")]
        for b, g in (s.get("bands") or {}).items():
            line.append("%s:%s n%s k%s p%s" % (b, g.get("verdict"), g.get("n_faint"), g.get("k_in_window"),
                                              g.get("p_binom")))
        print(" ".join(str(x) for x in line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
