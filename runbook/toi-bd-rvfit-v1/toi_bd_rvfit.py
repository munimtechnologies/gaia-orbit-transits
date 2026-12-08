# toi_bd_rvfit.py - Gaia DR4 epoch velocities of the open TOI brown-dwarf candidates, TESS ephemeris held fixed
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Pre-registered follow-up (frozen 8 Dec 2026, before any epoch velocity of these stars was fetched):
findings/2026-12-08-toi-bd-rvfit-prereg.md.

toi_dr4_orbits.py 0.1.0 (graded 8 Dec 2026) found 15 open TOIs whose Gaia DR4 spectroscopic orbit matches the TESS
period with a companion below 80 MJup. Its pre-registration says each such TOI gets the fixed-ephemeris check used
for TOI-2836 before it is called a transiting brown dwarf. This script runs that check with the frozen
toi2836_rvfit.fit() (fetched unchanged from the public repository): the Gaia DR4 epoch velocities are fitted with
v = gamma + a sin(2 pi phi) + b cos(2 pi phi), phi = 0 at the TESS transit (TESS period and T0 from the NASA
Exoplanet Archive TOI table, never used by Gaia). A companion that transits gives a = -K < 0 and b = 0.

    python toi_bd_rvfit.py --out-dir /out
"""
import argparse
import csv
import io
import json
import math
import os
import time
import urllib.parse
import urllib.request
import zipfile

import dr4_transit_rv as F           # frozen 0.1.0: parse_epoch_csv (validity rule), http, fnum
import toi2836_rvfit as R            # frozen 0.1.0: fit(rows, p, t0), companion_mass_mjup, GAIA_TIME_MINUS_BTJD

VERSION = "0.1.0"
DL = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PARAMETERS_RVS_SINGLE&ID={sid}"
      "&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_GAIA")
TOI_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# ------------------------------------------------------------------ frozen criteria (see the pre-registration)
MIN_EPOCHS = 8
DCHI2_MIN = 25.0           # (chi2_const - chi2_fit) / s^2
K_SIG_MIN = 5.0            # K / (sigma_K s)
B_SIG_MAX = 3.0            # |b| / (sigma_b s)
NULL_FACTORS = (0.7373, 1.2913, 1.6180)
BD_MIN, STAR_MIN = 13.0, 80.0
TRIGGERED = ("6285.01", "2533.01", "2521.01", "2817.01", "4775.01")   # |conj - transit| <= 0.05 orbits in v7
PUBLISHED = {"2533.01": (72.0, "Schmidt et al. 2023, AJ 166, 245 (arXiv:2310.07936)"),
             "2521.01": (77.5, "Lin et al. 2023, MNRAS 523, 6162 (arXiv:2210.13939)")}
F1_MIN, F2_TOL, F4_MAX = 4, 0.25, 1

# Candidates: open_substellar of toi_dr4_orbits v7 (out/toi_dr4_summary.json), host mass by its frozen rule
# 10^(logg - 4.438) R^2 from the TOI table. TOI-2836.01 is the positive control (host mass as in toi2836_rvfit.py).
CANDS = [
    ("6218.01", "202283090", "392652614647892736", 0.6930746483576524, 65.2064067585117),
    ("6285.01", "308778563", "407026701955865344", 1.3635520538242736, 70.7726413926303),
    ("1719.01", "293617835", "1036060018624478464", 1.1541761876911754, 5.067582907889668),
    ("2533.01", "418012030", "1259922196651254272", 1.1699219438367832, 76.9544139116487),
    ("6887.01", "39174810", "1532796827769047936", 1.1801897297354833, 67.79045803995378),
    ("1818.01", "330799746", "1516635729123165184", 1.1971334338688497, 50.849944611239415),
    ("1139.01", "202563254", "2054104156982151936", 1.9359858531570115, 63.42290828379595),
    ("852.01", "29918916", "2477737362860954752", 0.9729537723448676, 48.08961460936889),
    ("6117.01", "436508469", "2838654459861938944", 1.1794721647356023, 74.64175915715646),
    ("2521.01", "72556406", "3005862518856922752", 0.7639358547973395, 65.06790099218817),
    ("299.01", "156075294", "4975111792941945728", 0.9894082593726794, 53.88029958386741),
    ("2817.01", "285526706", "5533960327479902976", 1.0579183528835765, 71.80302596689529),
    ("4775.01", "412521892", "5619470446285405312", 1.398566795439583, 36.62761017916299),
    ("6974.01", "348684814", "5733885317024700928", 1.0223684572862988, 59.19258937075394),
    ("138.01", "277683130", "6409051049221805952", 1.0196848283210276, 9.766361999980688),
]
CONTROL = ("2836.01", "144628120", "5595993948897473280", 1.322, None)


def assess(rows, p, t0, m_host):
    """Frozen fit + frozen decision rule. Returns a flat dict."""
    if len(rows) < MIN_EPOCHS:
        return {"status": "too few epochs", "n": len(rows)}
    f = R.fit(rows, p=p, t0=t0)
    s = math.sqrt(max(1.0, f["chi2_reduced"]))
    dchi2 = f["delta_chi2_orbit"] / (s * s)
    k, ke, b, be = f["K_kms"], f["K_err_kms"] * s, f["b_kms"], f["b_err_kms"] * s
    k_sig = k / ke if ke > 0 else 0.0
    b_sig = abs(b) / be if be > 0 else float("inf")
    ok = dchi2 >= DCHI2_MIN and k > 0 and k_sig >= K_SIG_MIN and b_sig < B_SIG_MAX
    m2 = R.companion_mass_mjup(max(k, 0.0), p, m_host)
    m2_lo = R.companion_mass_mjup(max(k - ke, 0.0), p, m_host)
    m2_hi = R.companion_mass_mjup(k + ke, p, m_host)
    m2_hi2 = R.companion_mass_mjup(k + 2.0 * ke, p, m_host)
    cls = "planet-mass" if m2 < BD_MIN else ("brown-dwarf" if m2 < STAR_MIN else "star")
    return {"status": "verified" if ok else "not verified", "n": f["n"], "K_kms": k, "K_err_kms_scaled": ke,
            "b_kms": b, "b_err_kms_scaled": be, "b_sig": b_sig, "K_sig": k_sig, "dchi2_scaled": dchi2,
            "chi2_reduced": f["chi2_reduced"], "gamma_kms": f["gamma_kms"],
            "conj_minus_transit_hours": f.get("rv_conjunction_minus_tess_transit_hours"),
            "m2_mjup": m2, "m2_err_mjup": 0.5 * (m2_hi - m2_lo), "m2_plus_2sigma_mjup": m2_hi2, "class": cls,
            "bd_robust": bool(ok and BD_MIN <= m2 and m2_hi2 < STAR_MIN)}


def fetch_text(url, tries=4, timeout=120):
    last = None
    for i in range(tries):
        try:
            raw, _ = F.http(url, timeout=timeout)
            if raw[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(raw))
                names = [n for n in z.namelist() if n.lower().endswith(".csv")] or z.namelist()
                raw = z.read(names[0]) if names else b""
            return raw.decode("utf-8", "replace"), None
        except Exception as exc:  # noqa: BLE001
            last = str(exc)[:200]
            time.sleep(15 * (i + 1))
    return None, last


def toi_ephemerides(tois, log):
    q = ("select toi,tid,tfopwg_disp,pl_orbper,pl_orbpererr1,pl_tranmid,pl_tranmiderr1,pl_trandep,st_rad,st_logg "
         "from toi where toi in (%s)" % ",".join(tois))
    txt, err = fetch_text(TOI_TAP + "?" + urllib.parse.urlencode({"query": q, "format": "csv"}))
    if txt is None:
        log.append("TOI table failed: %s" % err)
        return {}
    out = {}
    for d in csv.DictReader(io.StringIO(txt)):
        key = "%.2f" % float(d["toi"])
        out[key] = d
    return out


def epochs_for(sid, cache_dir, log):
    p = os.path.join(cache_dir, "%s.csv" % sid)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            txt = fh.read()
    else:
        txt, err = fetch_text(DL.format(sid=sid))
        if txt is None:
            log.append("epochs %s failed: %s" % (sid, err))
            return None
        if F.parse_epoch_csv(txt):
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(txt)
        else:
            log.append("epochs %s: reply had no valid epoch (%d chars)" % (sid, len(txt)))
        time.sleep(1.0)
    ep = F.parse_epoch_csv(txt)
    return [{"t": t, "v": v, "e": e, "bary_ns": 0.0} for (t, v, e) in ep]


def binned(rows, p, t0, nbins=10):
    """Weighted mean velocity in 10 TESS-phase bins (for plots only)."""
    out = []
    for k in range(nbins):
        sel = [r for r in rows if k / nbins <= R.phase(r["t"], p, t0) < (k + 1) / nbins]
        if not sel:
            continue
        sw = sum(1.0 / r["e"] ** 2 for r in sel)
        out.append({"phase_mid": (k + 0.5) / nbins, "n": len(sel),
                    "rv_mean_kms": sum(r["v"] / r["e"] ** 2 for r in sel) / sw, "rv_err_kms": 1.0 / math.sqrt(sw)})
    return out


def grade(results):
    by = {r["toi"]: r for r in results}
    g = {}
    trig = [by.get(t) for t in TRIGGERED]
    n_ok = sum(1 for r in trig if r and r["fit"].get("status") == "verified")
    n_have = sum(1 for r in trig if r and r["fit"].get("status") not in (None, "too few epochs", "no data"))
    g["F1"] = {"verified": n_ok, "with_data": n_have,
               "verdict": "not gradable" if n_have < F1_MIN else ("PASS" if n_ok >= F1_MIN else "FAIL")}
    f2 = {}
    for toi, (lit, _) in PUBLISHED.items():
        r = by.get(toi)
        if r and r["fit"].get("status") == "verified":
            f2[toi] = {"ours": r["fit"]["m2_mjup"], "published": lit,
                       "ok": abs(r["fit"]["m2_mjup"] - lit) <= F2_TOL * lit}
        else:
            f2[toi] = {"ours": None, "published": lit, "ok": None}
    gradable = [v for v in f2.values() if v["ok"] is not None]
    g["F2"] = {"detail": f2, "verdict": "not gradable" if not gradable else
               ("PASS" if all(v["ok"] for v in gradable) else "FAIL")}
    r = by.get("4775.01")
    if not r or r["fit"].get("status") in (None, "too few epochs", "no data"):
        g["F3"] = {"verdict": "not gradable"}
    else:
        g["F3"] = {"status": r["fit"]["status"], "m2_mjup": r["fit"].get("m2_mjup"),
                   "m2_plus_2sigma_mjup": r["fit"].get("m2_plus_2sigma_mjup"),
                   "verdict": "PASS" if r["fit"].get("bd_robust") else "FAIL"}
    n_null = sum(1 for t in trig if t for s in t.get("null", []) if s == "verified")
    n_null_fits = sum(len(t.get("null", [])) for t in trig if t)
    g["F4"] = {"null_verified": n_null, "null_fits": n_null_fits,
               "verdict": "not gradable" if n_null_fits == 0 else ("PASS" if n_null <= F4_MAX else "FAIL")}
    c = by.get(CONTROL[0])
    g["C0"] = {"status": c["fit"].get("status") if c else None,
               "verdict": "PASS" if c and c["fit"].get("status") == "verified" else "FAIL"}
    return g


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cache = os.path.join(a.out_dir, "epochs")
    os.makedirs(cache, exist_ok=True)
    log = []
    allc = CANDS + [CONTROL]
    eph = toi_ephemerides([c[0] for c in allc], log)
    results = []
    for toi, tic, sid, m_host, m2_v7 in allc:
        d = eph.get(toi)
        row = {"toi": toi, "tic": tic, "source_id": sid, "host_mass": m_host, "m2_v7_mjup": m2_v7,
               "triggered": toi in TRIGGERED, "control": toi == CONTROL[0]}
        if not d or not F.fnum(d.get("pl_orbper")) or not F.fnum(d.get("pl_tranmid")):
            row.update({"fit": {"status": "no data"}, "null": [], "why": "no TESS ephemeris"})
            results.append(row)
            continue
        p, t0 = F.fnum(d["pl_orbper"]), F.fnum(d["pl_tranmid"]) - 2457000.0
        row.update({"tess_P": p, "tess_P_err": F.fnum(d.get("pl_orbpererr1")), "tess_T0_btjd": t0,
                    "tess_T0_err": F.fnum(d.get("pl_tranmiderr1")), "tfopwg_disp": d.get("tfopwg_disp"),
                    "depth_ppm": F.fnum(d.get("pl_trandep")), "st_rad": F.fnum(d.get("st_rad"))})
        rows = epochs_for(sid, cache, log)
        if rows is None:
            row.update({"fit": {"status": "no data"}, "null": [], "why": "epoch fetch failed"})
            results.append(row)
            continue
        row["fit"] = assess(rows, p, t0, m_host)
        row["null"] = [assess(rows, fac * p, t0, m_host).get("status") for fac in NULL_FACTORS]
        if row["fit"].get("status") == "verified" and row.get("st_rad") and row.get("depth_ppm"):
            row["radius_rjup_from_depth"] = math.sqrt(row["depth_ppm"] * 1e-6) * row["st_rad"] * 9.731
        row["binned"] = binned(rows, p, t0)
        row["epochs"] = [[round(R.phase(r["t"], p, t0), 5), r["v"], r["e"]] for r in rows]
        results.append(row)
        print(toi, row["fit"].get("status"), "K=%s" % row["fit"].get("K_kms"), "m2=%s" % row["fit"].get("m2_mjup"),
              "b_sig=%s" % row["fit"].get("b_sig"), "null=%s" % row["null"], flush=True)
    grades = grade(results)
    doc = {"version": VERSION, "frozen_fit": "toi2836_rvfit.py 0.1.0 fit()", "epoch_validity": "dr4_transit_rv.py "
           "0.1.0 parse_epoch_csv", "criteria": {"MIN_EPOCHS": MIN_EPOCHS, "DCHI2_MIN": DCHI2_MIN,
           "K_SIG_MIN": K_SIG_MIN, "B_SIG_MAX": B_SIG_MAX, "NULL_FACTORS": NULL_FACTORS},
           "triggered": TRIGGERED, "published": PUBLISHED, "grades": grades, "results": results, "log": log}
    with open(os.path.join(a.out_dir, "toi_bd_rvfit.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    print(json.dumps(grades, default=str), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
