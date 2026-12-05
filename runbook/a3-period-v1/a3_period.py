# a3_period.py - which period does UCAC4 468-115332 eclipse at? (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert.
"""Pre-registered 5 Dec 2026 (findings/2026-12-05-a3-period-prereg.md binds if this code and that text disagree).

UCAC4 468-115332 = Gaia DR3/DR4 4289848214689460736 = TIC 366792984 (RA 296.1308891, Dec +3.4031950).
  PA = 5.358483 d: MV2's ZTF-g ephemeris (28 Nov 2026), confirmed out of sample in ASAS-3, and the period of the
       Gaia DR3 (5.35928 d) and Gaia DR4 (5.35860 d) single-lined orbits.
  PB = 3.39914 d: Gaia DR4 vari_eclipsing_binary (frequency 0.29419195 c/d, primary depth 0.178 mag, 58 G epochs).
Question: is PB an alias of PA in Gaia's sparse photometry, or a second eclipsing period in the same light (a triple
or quadruple)?

Statistic (both datasets, each band separately): m0 = median mag, s = 1.4826 * MAD, faint if m >= m0 + max(3 s, 0.04).
C(P) = the largest number of faint epochs inside any phase window of width W = 0.05 (40 bins, two adjacent bins),
as a fraction of all faint epochs. Null: 2,000 trial periods drawn log-uniformly in 1.5-15 d (seeded), excluding
any within 0.5% of PA, PB or a 1/3, 1/2, 2/3, 3/2, 2 or 3 multiple; percentile of C(P) among them.
Note: C cannot tell P from P/2 or P/3 (a single eclipse phase folds into one window at every submultiple).
Masked test for a second period: drop faint epochs within +-0.04 orbit of PA's primary or secondary eclipse window
centres (found as the two best windows at PA), then compute C(PB) on what is left.
Scan: C on a frequency grid 1/20 to 1/0.5 c/d, step 0.05 / baseline, ZTF only; report the 10 best periods.
"""
import argparse
import csv
import io
import json
import math
import os
import random
import sys
import time
import urllib.request

import numpy as np

VERSION = "0.1.0"
RA, DEC = 296.1308891, 3.4031950
GAIA_ID = "4289848214689460736"
PA, PB = 5.358483, 1.0 / 0.29419195035222984
W_BINS = 40
NULL_N, NULL_SEED = 2000, 20261205
UA = {"User-Agent": "gaia-orbit-transits-a3-period/0.1.0 (MV2, Munim, Inc.)"}
ZTF_URL = ("https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves?POS=CIRCLE%20{ra}%20{dec}%200.00042"
           "&BANDNAME={band}&FORMAT=csv")
DATALINK = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={sid}&FORMAT=CSV"
            "&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_GAIA")


# ---------------------------------------------------------------- pure functions (tested)
def faint_mask(mag):
    mag = np.asarray(mag, float)
    m0 = float(np.median(mag))
    s = 1.4826 * float(np.median(np.abs(mag - m0)))
    thr = max(3.0 * s, 0.04)
    return mag >= m0 + thr, m0, s, thr


def concentration(t, faint, P, bins=W_BINS):
    """(fraction of faint epochs in the best window of 2 adjacent bins, window centre phase)."""
    tf = np.asarray(t, float)[np.asarray(faint, bool)]
    if len(tf) == 0:
        return 0.0, None
    ph = np.mod(tf / P, 1.0)
    h = np.bincount(np.floor(ph * bins).astype(int) % bins, minlength=bins)
    two = h + np.roll(h, -1)
    k = int(np.argmax(two))
    return float(two[k]) / len(tf), ((k + 1) / bins) % 1.0


def excluded(P):
    for base in (PA, PB):
        for r in (1.0, 0.5, 2.0, 1.5, 2.0 / 3.0, 1.0 / 3.0, 3.0):
            if abs(P / (base * r) - 1.0) < 0.005:
                return True
    return False


def null_periods(n=NULL_N, seed=NULL_SEED):
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        P = math.exp(rng.uniform(math.log(1.5), math.log(15.0)))
        if not excluded(P):
            out.append(P)
    return out


def percentile(value, null):
    null = np.asarray(null, float)
    return float(np.mean(null < value) + 0.5 * np.mean(null == value)) * 100.0


def mask_windows(t, faint, P, centres, half=0.04):
    """Faint mask with epochs within +-half orbit of any centre phase removed."""
    ph = np.mod(np.asarray(t, float) / P, 1.0)
    keep = np.ones(len(ph), bool)
    for c in centres:
        d = np.abs(((ph - c + 0.5) % 1.0) - 0.5)
        keep &= d > half
    return np.asarray(faint, bool) & keep


def two_windows(t, faint, P, bins=W_BINS):
    """Centres of the best window and of the best window at least 0.1 orbit away from it."""
    tf = np.asarray(t, float)[np.asarray(faint, bool)]
    ph = np.mod(tf / P, 1.0)
    h = np.bincount(np.floor(ph * bins).astype(int) % bins, minlength=bins)
    two = h + np.roll(h, -1)
    k1 = int(np.argmax(two))
    c1 = ((k1 + 1) / bins) % 1.0
    best, c2 = -1, None
    for k in range(bins):
        c = ((k + 1) / bins) % 1.0
        if abs(((c - c1 + 0.5) % 1.0) - 0.5) >= 0.1 and two[k] > best:
            best, c2 = int(two[k]), c
    return c1, c2


def scan(t, faint, pmin=0.5, pmax=20.0, oversample=20.0):
    t = np.asarray(t, float)
    tf = t[np.asarray(faint, bool)]
    base = float(t.max() - t.min())
    df = 1.0 / (oversample * base)
    freqs = np.arange(1.0 / pmax, 1.0 / pmin, df)
    best = np.empty(len(freqs))
    for i0 in range(0, len(freqs), 2000):
        f = freqs[i0:i0 + 2000][:, None]
        idx = np.floor(np.mod(tf[None, :] * f, 1.0) * W_BINS).astype(int)
        h = np.zeros((len(f), W_BINS))
        for j in range(W_BINS):
            h[:, j] = np.sum(idx == j, axis=1)
        best[i0:i0 + 2000] = np.max(h + np.roll(h, -1, axis=1), axis=1)
    order = np.argsort(-best)
    top, seen = [], []
    for i in order:
        P = 1.0 / freqs[i]
        if any(abs(P / q - 1.0) < 0.002 for q in seen):
            continue
        seen.append(P)
        top.append({"P": round(P, 6), "n_in_window": int(best[i]), "frac": round(best[i] / max(len(tf), 1), 3)})
        if len(top) == 10:
            break
    return top, len(freqs)


T0_PA = 2820.4166  # BTJD of primary minimum, MV2's ZTF ephemeris (findings/2026-11-28-ztf-ephemeris-confirm-graded.md)


def secondary_by_year(t, mag, faint, lo=0.62, hi=0.82):
    """EXPLORATORY (apsidal motion): per calendar year, faint epochs with PA phase in [lo, hi] (secondary
    eclipse region; primary at phase 0 by T0_PA) and their depth-weighted mean phase."""
    t, mag, faint = np.asarray(t, float), np.asarray(mag, float), np.asarray(faint, bool)
    m0 = float(np.median(mag))
    ph = np.mod((t - T0_PA) / PA, 1.0)
    year = np.floor(2014.0 + (t + 2457000.0 - 2456658.5) / 365.25).astype(int)  # BJD 2456658.5 = 2014-01-01
    out = {}
    for y in sorted(set(year.tolist())):
        sel = (year == y) & faint & (ph >= lo) & (ph <= hi)
        if sel.sum() == 0:
            continue
        wts = np.maximum(mag[sel] - m0, 1e-3)
        out[str(y)] = {"n": int(sel.sum()), "mean_phase": round(float(np.sum(ph[sel] * wts) / np.sum(wts)), 4),
                       "phases": [round(float(x), 4) for x in ph[sel]]}
    return out


def evaluate(t, mag, label):
    faint, m0, s, thr = faint_mask(mag)
    null = [concentration(t, faint, P)[0] for P in null_periods()]
    res = {"label": label, "n": int(len(mag)), "n_faint": int(faint.sum()), "m0": round(m0, 4),
           "robust_sigma": round(s, 4), "faint_threshold": round(thr, 4),
           "null_p99": round(float(np.percentile(null, 99)), 3), "null_median": round(float(np.median(null)), 3)}
    for name, P in (("PA", PA), ("PB", PB)):
        c, centre = concentration(t, faint, P)
        res[name] = {"P": P, "C": round(c, 3), "centre_phase": centre, "percentile": round(percentile(c, null), 2)}
    if faint.sum() >= 3:
        c1, c2 = two_windows(t, faint, PA)
        left = mask_windows(t, faint, PA, [x for x in (c1, c2) if x is not None])
        cB, _ = concentration(t, left, PB)
        nullB = [concentration(t, left, P)[0] for P in null_periods()]
        res["masked_PB"] = {"pa_windows": [c1, c2], "n_faint_left": int(left.sum()), "C": round(cB, 3),
                            "percentile": round(percentile(cB, nullB), 2) if left.sum() else None}
    res["exploratory_secondary_by_year"] = secondary_by_year(t, mag, faint)
    return res, faint


# ---------------------------------------------------------------- network (not unit-tested)
def get(url, tries=5, timeout=300):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("retry", i, url[:90], str(exc)[:200], flush=True)
            time.sleep(30 * (i + 1))
    raise RuntimeError("download failed: %s" % last)


def load_ztf(band):
    txt = get(ZTF_URL.format(ra=RA, dec=DEC, band=band))
    rows = list(csv.DictReader(io.StringIO(txt)))
    t, m, oids = [], [], set()
    for r in rows:
        try:
            if int(float(r.get("catflags", "1"))) != 0:
                continue
            t.append(float(r["hjd"]) - 2457000.0)
            m.append(float(r["mag"]))
            oids.add(r.get("oid"))
        except (KeyError, ValueError):
            continue
    return np.array(t), np.array(m), sorted(oids), len(rows)


def load_gaia():
    txt = get(DATALINK.format(sid=GAIA_ID))
    t, m = [], []
    for r in csv.DictReader(io.StringIO(txt)):
        r = {k.strip().lower(): v for k, v in r.items() if k}
        try:
            nobs, fl = float(r.get("g_n_obs") or 0), float(r.get("g_flux") or "nan")
            if nobs == 0 or not (fl > 0):
                continue
            t.append(float(r["g_obs_time"]) - 1802.5)
            m.append(float(r["g_mag"]))
        except (KeyError, ValueError):
            continue
    return np.array(t), np.array(m)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    doc = {"version": VERSION, "star": "UCAC4 468-115332", "gaia": GAIA_ID, "PA": PA, "PB": PB, "results": {},
           "made_by": "MV2, Munim, Inc.; AI agents working in his name; not checked by a human expert"}
    path = os.path.join(a.out_dir, "a3_period.json")
    sets = []
    try:
        t, m = load_gaia()
        sets.append(("gaia_dr4_G", t, m))
        print("gaia epochs", len(t), flush=True)
    except Exception as exc:  # noqa: BLE001
        doc["results"]["gaia_dr4_G"] = {"error": str(exc)[:300]}
    for band in ("g", "r"):
        try:
            t, m, oids, nrows = load_ztf(band)
            sets.append(("ztf_" + band, t, m))
            doc.setdefault("ztf_meta", {})[band] = {"rows": nrows, "kept_catflags0": int(len(t)), "oids": oids}
            print("ztf", band, len(t), flush=True)
        except Exception as exc:  # noqa: BLE001
            doc["results"]["ztf_" + band] = {"error": str(exc)[:300]}
    for label, t, m in sets:
        if len(t) < 10:
            doc["results"][label] = {"error": "fewer than 10 epochs", "n": int(len(t))}
            continue
        res, faint = evaluate(t, m, label)
        if label.startswith("ztf"):
            res["scan_top10"], res["scan_n_freq"] = scan(t, faint)
        doc["results"][label] = res
        with open(os.path.join(a.out_dir, label + ".csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["btjd", "mag", "faint"])
            for x, y, f in zip(t, m, faint):
                w.writerow(["%.6f" % x, "%.4f" % y, int(f)])
        with open(path, "w") as fh:
            json.dump(doc, fh, indent=1, default=float)
        print(json.dumps(res, default=float), flush=True)
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=1, default=float)
    return 0 if sets else 2


if __name__ == "__main__":
    sys.exit(main())
