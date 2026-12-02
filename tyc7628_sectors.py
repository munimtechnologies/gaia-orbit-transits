# SPDX-License-Identifier: Apache-2.0
"""tyc7628_sectors 0.1.0 - are the TESS eclipses of TYC 7628-1267-1 present in every sector?

gaia-orbit-transits, MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name.
Apache-2.0. Pre-registration: findings/2026-12-02-tyc7628-sectors-prereg.md (written before this job ran).

Why: pix_vet 0.1.0 (job tier2-pixvet-v2) put 4.2-4.4% dips ON the target in sectors 87 and 88 but found
nothing within +-0.15 d of the frozen ephemeris in sectors 34 and 61. Either the ephemeris (fitted mainly
on recent data) is too imprecise to reach back two years, or the eclipses were absent before 2024.

Method (fixed): for every TESS sector, a 15x15 TESScut cutout (same cache names as pix_vet), each frame
minus its 15th-percentile background, aperture of radius 3 px around the midpoint of the target and its
31" neighbour (as pix_vet), 30-min bins, normalised and divided by a running median (+-0.75 d).
A blind single-event search with NO ephemeris: for centre times on a 0.01 d grid, dip = (median of the
side windows 0.75 dur..0.75 dur + 0.5 d on both sides - median of |t - tc| < 0.35 dur) / side median,
dur = 0.290 d. Events: dips >= max(5 sigma_dip, 0.01), strongest first, >= 0.5 d apart; time = centroid of
grid points within 0.4 d whose dip >= 0.9 x peak. Labels per sector (frozen):
  PRESENT  >= 2 events with depth >= 0.02
  ABSENT   >= 15 d of binned data, 5 sigma_dip <= 0.01 and no event at all
  UNCLEAR  anything else
Controls: sectors 87 and 88 must be PRESENT; a 4% box injected four times (one orbit apart) into sector 34
must be recovered (>= 3 within 0.05 d and depth within 30%).
Grade: CONTROLS_FAIL / PERSISTENT (34 and 61 PRESENT) / SWITCHED_ON (no early sector PRESENT and >= 4 of
6, 7, 33, 34, 61 ABSENT) / MIXED.

Usage: python tyc7628_sectors.py --data-dir /data/pix --out-dir /out
"""
import argparse
import io
import json
import math
import os
import sys
import time
import urllib.request
import zipfile

import numpy as np

VERSION = "0.1.0"
UA = "gaia-orbit-transits-tyc7628-sectors/0.1 (open research script)"
TESSCUT = "https://mast.stsci.edu/tesscut/api/v0.1"
CUT = 15
RA, DEC = 102.64189990304881, -38.15777005495868          # TYC 7628-1267-1, Gaia DR3 5576469852185715200
NRA, NDEC = 102.63929083359567, -38.16623749637011        # TYC 7628-1335-1, Gaia DR3 5576469817825978240
T0_FROZEN = 2590.837388448295                              # pix_targets.json (sb2-ffiscan-t2-v1)
P_FROZEN = 7.248554846185049
DUR = 0.28994219384740194
AP_RADIUS = 3.0
BIN = 1.0 / 48.0
DETREND_HALF = 0.75
GRID = 0.01
SEP = 0.5
CENTROID_HALF = 0.4
EVENT_MIN = 0.01
DEEP = 0.02
SPAN_MIN = 15.0
NSIG = 5.0
INJ_SECTOR = 34
INJ_DEPTH = 0.04
EARLY = (6, 7, 33, 34, 61)
CONTROL_SECTORS = (87, 88)


def fetch(url, timeout=600):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def sectors_for(ra, dec):
    js = json.loads(fetch("%s/sector?ra=%.6f&dec=%.6f&radius=0m" % (TESSCUT, ra, dec), 120))
    return sorted({int(r["sector"]) for r in js.get("results", [])})


def load_cutout(ra, dec, sector, data_dir):
    """-> (t, flux cube [n, ny, nx], quality, wcs). Cached as the TESScut zip (pix_vet's file names)."""
    from astropy.io import fits
    from astropy.wcs import WCS
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, "cut_%.5f_%+.5f_s%04d.zip" % (ra, dec, sector))
    if not os.path.exists(path):
        blob = fetch("%s/astrocut?ra=%.6f&dec=%.6f&y=%d&x=%d&sector=%d"
                     % (TESSCUT, ra, dec, CUT, CUT, sector), 1800)
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(blob)
        os.replace(tmp, path)
    with zipfile.ZipFile(path) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".fits")]
        if not names:
            raise RuntimeError("no FITS in TESScut zip for sector %d" % sector)
        raw = zf.read(names[0])
    with fits.open(io.BytesIO(raw)) as hd:
        d = hd[1].data
        t = np.array(d["TIME"], dtype=float)
        f = np.array(d["FLUX"], dtype=float)
        q = np.array(d["QUALITY"], dtype=int)
        w = WCS(hd[2].header)
    return t, f, q, w


def clean(t, f, q):
    """Good frames only, each frame minus a robust background (15th percentile of its pixels)."""
    f = f.copy()
    dead = ~np.any(np.isfinite(f), axis=0)
    f[:, dead] = 0.0
    good = (q == 0) & np.isfinite(t) & np.all(np.isfinite(f.reshape(len(t), -1)), axis=1)
    t, f = t[good], f[good]
    bkg = np.nanpercentile(f.reshape(len(t), -1), 15, axis=1)
    return t, f - bkg[:, None, None]


def circle(shape, x0, y0, r):
    yy, xx = np.indices(shape)
    return (xx - x0) ** 2 + (yy - y0) ** 2 <= r * r


def bin_lc(t, y, width=BIN):
    """Mean in fixed bins of `width` days -> (t_bin, y_bin, counts), sorted by time."""
    o = np.argsort(t)
    t, y = np.asarray(t, float)[o], np.asarray(y, float)[o]
    k = np.floor((t - t[0]) / width).astype(int)
    _, idx, cnt = np.unique(k, return_index=True, return_counts=True)
    return np.add.reduceat(t, idx) / cnt, np.add.reduceat(y, idx) / cnt, cnt


def detrend(t, y, half=DETREND_HALF):
    """y divided by its running median over |t' - t| <= half (t sorted)."""
    lo = np.searchsorted(t, t - half, side="left")
    hi = np.searchsorted(t, t + half, side="right")
    tr = np.array([np.median(y[a:b]) for a, b in zip(lo, hi)])
    return y / tr


def dip_series(t, y, dur=DUR, grid=GRID):
    """Blind box-dip statistic on a grid of centre times (t sorted) -> (tcs, dips; nan if not computable)."""
    hin, lo, hi = 0.35 * dur, 0.75 * dur, 0.75 * dur + 0.5
    tcs = np.arange(t[0], t[-1] + grid / 2.0, grid)
    dips = np.full(len(tcs), np.nan)
    for i, tc in enumerate(tcs):
        a, b = np.searchsorted(t, [tc - hin, tc + hin])
        l0, l1 = np.searchsorted(t, [tc - hi, tc - lo])
        r0, r1 = np.searchsorted(t, [tc + lo, tc + hi])
        if b - a < 3 or l1 - l0 < 3 or r1 - r0 < 3:
            continue
        out = float(np.median(np.concatenate([y[l0:l1], y[r0:r1]])))
        if out <= 0:
            continue
        dips[i] = (out - float(np.median(y[a:b]))) / out
    return tcs, dips


def robust_sigma(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan")
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def find_events(tcs, dips, sigma, min_depth=EVENT_MIN, sep=SEP, nsig=NSIG):
    """Strongest-first single events -> list of {tc, depth, tc_peak}."""
    thr = max(nsig * sigma, min_depth) if math.isfinite(sigma) else min_depth
    ok = np.isfinite(dips) & (dips >= thr)
    order = [int(i) for i in np.argsort(-np.where(ok, dips, -np.inf)) if ok[i]]
    taken = []
    for i in order:
        if any(abs(tcs[i] - e["tc_peak"]) < sep for e in taken):
            continue
        peak = float(dips[i])
        near = np.isfinite(dips) & (np.abs(tcs - tcs[i]) <= CENTROID_HALF) & (dips >= 0.9 * peak)
        taken.append({"tc": float(np.mean(tcs[near])), "depth": peak, "tc_peak": float(tcs[i])})
    return sorted(taken, key=lambda e: e["tc"])


def classify(events, span, sigma):
    deep = [e for e in events if e["depth"] >= DEEP]
    if len(deep) >= 2:
        return "PRESENT"
    if span >= SPAN_MIN and math.isfinite(sigma) and NSIG * sigma <= EVENT_MIN and not events:
        return "ABSENT"
    return "UNCLEAR"


def phase_frozen(tc, t0=T0_FROZEN, p=P_FROZEN):
    """Phase of tc on the frozen ephemeris, wrapped to [-0.5, 0.5) orbits -> (orbits, days)."""
    ph = ((tc - t0) / p + 0.5) % 1.0 - 0.5
    return float(ph), float(ph * p)


def inject(t, y, times, depth, dur=DUR):
    box = np.zeros(len(t), bool)
    for tk in times:
        box |= np.abs(t - tk) < dur / 2.0
    return y * np.where(box, 1.0 - depth, 1.0)


def injection_times(t, p=P_FROZEN, n=4, start=2.0):
    out = []
    for k in range(n):
        tk = t[0] + start + k * p
        if tk < t[-1] - 1.0:
            out.append(float(tk))
    return out


def recovered(events, times, depth, tol=0.05, rel=0.3):
    hits = 0
    for tk in times:
        if any(abs(e["tc"] - tk) <= tol and abs(e["depth"] - depth) <= rel * depth for e in events):
            hits += 1
    return hits


def analyse_lc(t, y):
    """Binned, normalised light curve -> detrended curve, dips, sigma, events, label, span."""
    yd = detrend(t, y)
    tcs, dips = dip_series(t, yd)
    sig = robust_sigma(dips)
    ev = find_events(tcs, dips, sig)
    span = len(t) * BIN
    return {"yd": yd, "sigma_dip": sig, "sigma_bin": robust_sigma(yd), "events": ev, "span_d": span,
            "label": classify(ev, span, sig)}


def link(events, p_lo=7.240, p_hi=7.260, step=2e-6):
    """Reported only: period that best puts the given event times on one linear ephemeris."""
    if len(events) < 3:
        return None
    ev = sorted(events, key=lambda e: -e["depth"])
    ref = ev[0]["tc"]
    tt = np.array([e["tc"] for e in ev]) - ref
    ps = np.arange(p_lo, p_hi + step / 2.0, step)
    n = np.round(tt[None, :] / ps[:, None])
    r = tt[None, :] - n * ps[:, None]
    rms = np.sqrt(np.mean(r ** 2, axis=1))
    j = int(np.argmin(rms))
    return {"P": float(ps[j]), "T_ref": float(ref), "rms_d": float(rms[j]), "n": int(len(ev)),
            "cycles": [int(v) for v in n[j]]}


def grade(labels, inj_ok):
    controls = all(labels.get(s) == "PRESENT" for s in CONTROL_SECTORS) and bool(inj_ok)
    early = {s: labels.get(s) for s in EARLY if s in labels}
    if not controls:
        v = "CONTROLS_FAIL"
    elif labels.get(34) == "PRESENT" and labels.get(61) == "PRESENT":
        v = "PERSISTENT"
    elif not any(l == "PRESENT" for l in early.values()) and sum(l == "ABSENT" for l in early.values()) >= 4:
        v = "SWITCHED_ON"
    else:
        v = "MIXED"
    return {"controls_ok": controls, "early": {str(k): v_ for k, v_ in early.items()}, "verdict": v}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    res = {"version": VERSION, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sectors": {}}
    try:
        secs = sectors_for(RA, DEC)
    except Exception as exc:  # noqa: BLE001
        secs = [6, 7, 33, 34, 61, 87, 88, 109]
        res["sector_list_error"] = repr(exc)
    res["sectors_available"] = secs
    labels, linkable, inj = {}, [], None
    for sec in secs:
        try:
            t, f, q, w = load_cutout(RA, DEC, sec, a.data_dir)
        except Exception as exc:  # noqa: BLE001
            res["sectors"][str(sec)] = {"skip": "download: %r" % exc}
            print("s%d download failed: %r" % (sec, exc), flush=True)
            continue
        t, f = clean(t, f, q)
        if len(t) < 100:
            res["sectors"][str(sec)] = {"skip": "too few good frames", "n_frames": int(len(t))}
            continue
        tx, ty = [float(v) for v in w.all_world2pix([[RA, DEC]], 0)[0]]
        nx, ny = [float(v) for v in w.all_world2pix([[NRA, NDEC]], 0)[0]]
        apm = circle(f.shape[1:], (tx + nx) / 2.0, (ty + ny) / 2.0, AP_RADIUS)
        flux = f[:, apm].sum(axis=1)
        tb, yb, cnt = bin_lc(t, flux)
        keep = np.isfinite(yb) & (yb > 0)
        tb, yb = tb[keep], yb[keep] / np.median(yb[keep])
        r = analyse_lc(tb, yb)
        for e in r["events"]:
            e["phase_frozen"], e["offset_frozen_d"] = phase_frozen(e["tc"])
        labels[sec] = r["label"]
        if r["label"] == "PRESENT":
            mx = max(e["depth"] for e in r["events"])
            linkable += [dict(e, sector=sec) for e in r["events"] if e["depth"] >= 0.75 * mx]
        res["sectors"][str(sec)] = {"n_frames": int(len(t)), "n_bins": int(len(tb)), "span_d": r["span_d"],
                                    "t_first": float(tb[0]), "t_last": float(tb[-1]),
                                    "sigma_bin": r["sigma_bin"], "sigma_dip": r["sigma_dip"],
                                    "aperture_px": int(apm.sum()), "target_px": [tx, ty],
                                    "label": r["label"], "events": r["events"]}
        with open(os.path.join(a.out_dir, "lc_s%03d.csv" % sec), "w") as fh:
            fh.write("t_btjd,flux_norm,flux_detrended\n")
            for ti, yi, di in zip(tb, yb, r["yd"]):
                fh.write("%.5f,%.6f,%.6f\n" % (ti, yi, di))
        print("s%d: %s, %d bins, sigma_dip %.5f, events %s" % (
            sec, r["label"], len(tb), r["sigma_dip"],
            ", ".join("%.3f(%.3f, ph %.3f)" % (e["tc"], e["depth"], e["phase_frozen"]) for e in r["events"])),
            flush=True)
        if sec == INJ_SECTOR:
            times = injection_times(tb)
            ri = analyse_lc(tb, inject(tb, yb, times, INJ_DEPTH))
            got = recovered(ri["events"], times, INJ_DEPTH)
            inj = {"sector": sec, "times": times, "recovered": got,
                   "ok": len(times) >= 3 and got >= 3, "events": ri["events"]}
    res["injection"] = inj
    res["grade"] = grade(labels, inj is not None and inj["ok"])
    res["labels"] = {str(k): v for k, v in labels.items()}
    res["link_reported"] = link(linkable)
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(a.out_dir, "tyc7628_sectors.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=float)
    print(json.dumps({"labels": res["labels"], "injection_ok": inj and inj["ok"], "grade": res["grade"],
                      "link_reported": res["link_reported"]}, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
