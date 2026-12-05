#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# a3_tess.py 0.1.0 -- MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Pre-registered TESS test of UCAC4 468-115332 (Gaia DR3/DR4 4289848214689460736, TIC 366792984).

Frozen in findings/2026-12-05-a3-tess-prereg.md before any TESS data of this star were looked at.
Questions:
  R1  the 5.358483 d primary eclipses are in TESS sectors 54 and 81 at the ZTF ephemeris;
  R2  no eclipse signal at Gaia DR4's vari_eclipsing_binary period 3.39914 d once the 5.36 d eclipses are masked
      (no second eclipsing system), with an injection check that the test has power;
  R3  the secondary-eclipse phase lies in the ZTF range 0.70-0.74 and is nearer the value predicted by the
      Gaia DR3 SB1 orbit (e 0.41, omega 37 deg) than by the Gaia DR4 SB1 orbit (e 0.28, omega 47 deg);
  R4  no change of the secondary phase between sector 54 (2022) and sector 81 (2024) beyond 3 sigma.
Data: TESScut FFI cutouts (MAST), simple aperture photometry. numpy + astropy only.
"""
import argparse
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
import zipfile

import numpy as np

VERSION = "0.1.0"
RA, DEC = 296.1308890650866, 3.4031949820252834
SECTORS = [54, 81]
PA = 5.358483          # d, ZTF g (findings/2026-11-28-ztf-ephemeris-confirm-graded.md)
PA_ERR = 0.00007
T0 = 2820.4166         # BTJD of primary minimum
PB = 3.39914           # d, Gaia DR4 vari_eclipsing_binary
DR3 = dict(e=0.41045110978713456, e_err=0.042918295, w=36.987113979867374, w_err=6.5460563)
DR4 = dict(e=0.27580981704304436, e_err=0.059641887, w=46.82424348179199, w_err=14.864103)
SEED = 20261205
ZTF_RANGE = (0.70, 0.74)
TESSCUT = "https://mast.stsci.edu/tesscut/api/v0.1/astrocut"


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ---------------------------------------------------------------- orbit geometry
def dphi_model(x, y):
    """Phase of secondary minimum after primary for i = 90 deg (Sterne). x = e cos w, y = e sin w."""
    e2 = x * x + y * y
    if e2 >= 1.0:
        return float("nan")
    s = math.sqrt(1.0 - e2)
    return 0.5 + (math.atan(x / s) + x * s / (1.0 - y * y)) / math.pi


def dphi_from_ew(e, w_deg):
    w = math.radians(w_deg)
    return dphi_model(e * math.cos(w), e * math.sin(w))


def solve_ecosw(dphi, esinw):
    """Invert dphi_model for x = e cos w at fixed y = e sin w (bisection; model is monotonic in x)."""
    ymax = math.sqrt(max(0.0, 0.97 ** 2 - esinw ** 2))
    lo, hi = -ymax, ymax
    flo = dphi_model(lo, esinw) - dphi
    fhi = dphi_model(hi, esinw) - dphi
    if not (flo <= 0 <= fhi):
        return float("nan")
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        fm = dphi_model(mid, esinw) - dphi
        if fm > 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def predict_dphi(par, n=20000, seed=SEED):
    rng = np.random.default_rng(seed)
    e = np.clip(rng.normal(par["e"], par["e_err"], n), 0.0, 0.95)
    w = rng.normal(par["w"], par["w_err"], n)
    d = np.array([dphi_from_ew(a, b) for a, b in zip(e, w)])
    d = d[np.isfinite(d)]
    return {"point": dphi_from_ew(par["e"], par["w"]), "mean": float(d.mean()), "sd": float(d.std(ddof=1)),
            "p2.5": float(np.percentile(d, 2.5)), "p97.5": float(np.percentile(d, 97.5))}


# ---------------------------------------------------------------- data
def download_cutout(sector, cache_dir, size=15, retries=4):
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "tess-s%04d-cutout.fits" % sector)
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    q = urllib.parse.urlencode({"ra": RA, "dec": DEC, "y": size, "x": size, "units": "px", "sector": sector})
    url = TESSCUT + "?" + q
    last = None
    for k in range(retries):
        try:
            log("GET %s" % url)
            req = urllib.request.Request(url, headers={"User-Agent": "mv2-a3-tess/" + VERSION})
            with urllib.request.urlopen(req, timeout=600) as r:
                blob = r.read()
            zf = zipfile.ZipFile(io.BytesIO(blob))
            names = [n for n in zf.namelist() if n.endswith(".fits")]
            if not names:
                raise RuntimeError("no FITS in TESScut zip: %s" % zf.namelist())
            with open(path, "wb") as f:
                f.write(zf.read(names[0]))
            log("sector %d: %s (%d bytes)" % (sector, names[0], os.path.getsize(path)))
            return path
        except Exception as exc:  # network flakiness: retry
            last = exc
            log("download failed (%s), retry %d" % (exc, k + 1))
            time.sleep(30 * (k + 1))
    raise RuntimeError("TESScut sector %d failed: %s" % (sector, last))


def aperture_photometry(t, cube, quality):
    """Sum of a small aperture around the brightest pixel near the centre minus a per-cadence median background."""
    med = np.nanmedian(cube, axis=0)
    ny, nx = med.shape
    cy, cx = ny // 2, nx // 2
    yy, xx = np.mgrid[0:ny, 0:nx]
    near = (np.abs(yy - cy) <= 2) & (np.abs(xx - cx) <= 2)
    sub = np.where(near, med, -np.inf)
    py, px = np.unravel_index(np.argmax(sub), sub.shape)
    dist = np.maximum(np.abs(yy - py), np.abs(xx - px))
    bkg_mask = (med < np.nanpercentile(med, 40)) & (dist >= 4)
    bkg_level = np.nanmedian(med[bkg_mask])
    peak = med[py, px] - bkg_level
    ap = (dist <= 1) | ((dist <= 2) & (med - bkg_level > 0.2 * peak))
    bkg = np.nanmedian(cube[:, bkg_mask], axis=1)
    flux = np.nansum(cube[:, ap] - bkg[:, None], axis=1)
    good = (quality == 0) & np.isfinite(t) & np.isfinite(flux) & (flux > 0) & np.isfinite(bkg)
    info = {"peak_pixel": [int(py), int(px)], "n_aperture": int(ap.sum()), "n_background": int(bkg_mask.sum()),
            "n_cadences": int(len(t)), "n_good": int(good.sum())}
    return t[good], flux[good], info


def load_sector(path):
    from astropy.io import fits
    with fits.open(path) as h:
        d = h[1].data
        t = np.array(d["TIME"], dtype=float)
        cube = np.array(d["FLUX"], dtype=float)
        q = np.array(d["QUALITY"], dtype=int)
    return aperture_photometry(t, cube, q)


def phase(t, period=PA, t0=T0):
    return ((t - t0) / period) % 1.0


def eclipse_mask(t):
    ph = phase(t)
    return (ph < 0.05) | (ph > 0.95) | ((ph > 0.60) & (ph < 0.82))


def detrend(t, flux, mask, bin_days=1.0, clip=5.0):
    """Divide by a median trend built only from points outside `mask`, in bins of bin_days, linearly interpolated."""
    out = ~mask
    edges = np.arange(t.min(), t.max() + bin_days, bin_days)
    cen, val = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        m = out & (t >= a) & (t < b)
        if m.sum() >= 5:
            cen.append(np.median(t[m]))
            val.append(np.median(flux[m]))
    if len(cen) < 2:
        trend = np.full_like(flux, np.median(flux[out]) if out.any() else np.median(flux))
    else:
        trend = np.interp(t, np.array(cen), np.array(val))
    rel = flux / trend
    o = rel[out]
    sd = 1.4826 * np.median(np.abs(o - np.median(o)))
    if not sd > 0:
        return rel, np.ones(len(rel), bool)
    keep = ~(out & (np.abs(rel - np.median(o)) > clip * sd))  # clip outliers out of eclipse only
    return rel, keep


# ---------------------------------------------------------------- dip fitting
def _profile(ph, y, cgrid, w):
    """chi2(c) for y = b0 + b1*g, g = gaussian(ph; c, w), with b1 <= 0 (a dip)."""
    n = len(y)
    sy, syy = y.sum(), (y * y).sum()
    chi_const = syy - sy * sy / n
    out = np.empty(len(cgrid))
    b1s = np.empty(len(cgrid))
    for i0 in range(0, len(cgrid), 200):
        cg = cgrid[i0:i0 + 200]
        g = np.exp(-0.5 * ((ph[None, :] - cg[:, None]) / w) ** 2)
        sg = g.sum(axis=1)
        sgg = (g * g).sum(axis=1)
        sgy = (g * y[None, :]).sum(axis=1)
        det = n * sgg - sg * sg
        with np.errstate(divide="ignore", invalid="ignore"):
            b0 = (sgg * sy - sg * sgy) / det
            b1 = (n * sgy - sg * sy) / det
            chi = syy - b0 * sy - b1 * sgy
        bad = ~np.isfinite(chi) | (b1 >= 0) | (det <= 0)
        chi[bad] = chi_const
        b1[bad] = 0.0
        out[i0:i0 + 200] = chi
        b1s[i0:i0 + 200] = b1
    return out, b1s


def fit_dip(ph, y, cmin, cmax, step=0.0002, wgrid=None, fine=0.00005):
    """Grid fit of a Gaussian dip centre c in [cmin, cmax] and width w; returns centre, width, depth, chi2 info."""
    if wgrid is None:
        wgrid = np.geomspace(0.002, 0.03, 20)
    sel = (ph > cmin - 0.06) & (ph < cmax + 0.06)
    p, v = ph[sel], y[sel]
    if len(v) < 30:
        return None
    best = (np.inf, None, None, None)
    cgrid = np.arange(cmin, cmax + step / 2, step)
    for w in wgrid:
        chi, b1 = _profile(p, v, cgrid, w)
        i = int(np.argmin(chi))
        if chi[i] < best[0]:
            best = (chi[i], cgrid[i], w, -b1[i])
    _, c0, w0, _ = best
    if c0 is None:
        return None
    cf = np.arange(max(cmin, c0 - 0.003), min(cmax, c0 + 0.003) + fine / 2, fine)
    wf = w0 * np.array([0.8, 0.9, 1.0, 1.1, 1.25])
    prof = np.full(len(cf), np.inf)
    depth_at = np.zeros(len(cf))
    w_at = np.zeros(len(cf))
    for w in wf:
        chi, b1 = _profile(p, v, cf, w)
        better = chi < prof
        prof[better] = chi[better]
        depth_at[better] = -b1[better]
        w_at[better] = w
    i = int(np.argmin(prof))
    chimin = prof[i]
    dof = max(1, len(v) - 4)
    s2 = chimin / dof
    inside = cf[prof <= chimin + s2]
    sig_formal = max(fine, 0.5 * (inside.max() - inside.min())) if len(inside) else float("nan")
    c = cf[i]
    w = w_at[i]
    depth = depth_at[i]
    out_pts = np.abs(p - c) > 4 * w
    sd = 1.4826 * np.median(np.abs(v[out_pts] - np.median(v[out_pts]))) if out_pts.sum() > 10 else math.sqrt(s2)
    n_in = int((np.abs(p - c) < w).sum())
    snr = depth / (sd / math.sqrt(max(n_in, 1))) if sd > 0 else float("nan")
    return {"c": float(c), "w": float(w), "depth": float(depth), "sig_formal": float(sig_formal),
            "snr": float(snr), "n": int(len(v)), "n_in": n_in, "rms": float(sd)}


def jackknife_centre(t, y, centred, cmin, cmax, best):
    """Leave-one-cycle-out scatter of the dip centre."""
    ph = phase(t)
    if centred:
        ph = (ph + 0.5) % 1.0 - 0.5
    cyc = np.floor((t - T0) / PA + (0.5 if centred else 0.0)).astype(int)
    near = np.abs(ph - best["c"]) < 3 * best["w"]
    cycles = [k for k in np.unique(cyc) if (near & (cyc == k)).sum() >= 10]
    if len(cycles) < 3:
        return float("nan"), len(cycles)
    cs = []
    lo, hi = max(cmin, best["c"] - 0.01), min(cmax, best["c"] + 0.01)
    for k in cycles:
        m = cyc != k
        r = fit_dip(ph[m], y[m], lo, hi, step=0.0001, wgrid=np.array([best["w"]]))
        if r is not None:
            cs.append(r["c"])
    cs = np.array(cs)
    n = len(cs)
    if n < 3:
        return float("nan"), n
    return float(math.sqrt((n - 1) / n * ((cs - cs.mean()) ** 2).sum())), n


def measure_sector(t, rel):
    ph = phase(t)
    phc = (ph + 0.5) % 1.0 - 0.5
    pri = fit_dip(phc, rel, -0.03, 0.03)
    sec = fit_dip(ph, rel, 0.55, 0.85)
    res = {"primary": pri, "secondary": sec}
    if pri is not None:
        sj, nj = jackknife_centre(t, rel, True, -0.03, 0.03, pri)
        pri["sig_jack"], pri["n_cycles"] = sj, nj
        pri["sig"] = float(np.nanmax([pri["sig_formal"], sj]))
    if sec is not None:
        sj, nj = jackknife_centre(t, rel, False, 0.55, 0.85, sec)
        sec["sig_jack"], sec["n_cycles"] = sj, nj
        sec["sig"] = float(np.nanmax([sec["sig_formal"], sj]))
    if pri is not None and sec is not None:
        res["dphi"] = sec["c"] - pri["c"]
        res["dphi_sig"] = math.hypot(pri["sig"], sec["sig"])
    return res


# ---------------------------------------------------------------- box search for a second period
def box_z(t, r, period, t0=0.0, width=0.03, step=0.005, min_in=10):
    """Largest dip significance of a box of `width` (phase) over centres; white-noise z, calibrated by a null."""
    ph = ((t - t0) / period) % 1.0
    o = np.argsort(ph)
    ph, rr = ph[o], r[o]
    ph2 = np.concatenate([ph - 1.0, ph, ph + 1.0])
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([rr, rr, rr]))])
    med = np.median(r)
    sd = 1.4826 * np.median(np.abs(r - med))
    best, bestc = -np.inf, float("nan")
    for c in np.arange(0.0, 1.0, step):
        a = np.searchsorted(ph2, c - width / 2)
        b = np.searchsorted(ph2, c + width / 2)
        n = b - a
        if n < min_in:
            continue
        z = (med - (cs[b] - cs[a]) / n) / (sd / math.sqrt(n))
        if z > best:
            best, bestc = z, c
    return float(best), float(bestc)


def excluded(p, bases, frac=0.005):
    for base in bases:
        for m in (1 / 3, 1 / 2, 2 / 3, 1, 3 / 2, 2, 3):
            if abs(p / (base * m) - 1) < frac:
                return True
    return False


def null_periods(n=1000, lo=1.5, hi=15.0, seed=SEED):
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        p = float(math.exp(rng.uniform(math.log(lo), math.log(hi))))
        if not excluded(p, (PA, PB)):
            out.append(p)
    return out


def second_period_test(t, r, nnull=1000, inject_depth=0.01):
    zb, cb = box_z(t, r, PB)
    nulls = np.array([box_z(t, r, p)[0] for p in null_periods(nnull)])
    p99 = float(np.percentile(nulls, 99))
    # power check: inject a box dip of inject_depth at PB, 0.03 in phase, arbitrary epoch
    ri = r.copy()
    t0i = float(t.min()) + 0.3
    d = ((t - t0i) / PB + 0.5) % 1.0 - 0.5
    ri[np.abs(d) < 0.015] -= inject_depth
    zi, _ = box_z(t, ri, PB)
    return {"z_PB": zb, "phase_PB": cb, "z_PB_half": box_z(t, r, PB / 2)[0], "z_PB_double": box_z(t, r, 2 * PB)[0],
            "null_p99": p99, "null_p50": float(np.percentile(nulls, 50)), "null_max": float(nulls.max()),
            "n_null": int(len(nulls)), "z_injected": zi, "inject_depth": inject_depth,
            "power_ok": bool(zi > p99), "frac_null_above_PB": float((nulls >= zb).mean())}


# ---------------------------------------------------------------- grading
def wmean(vals, sigs):
    v, s = np.array(vals), np.array(sigs)
    w = 1 / s ** 2
    return float((v * w).sum() / w.sum()), float(1 / math.sqrt(w.sum()))


def grade(per_sector, second, pred3, pred4):
    g = {}
    ok_secs = [s for s in per_sector if per_sector[s].get("primary")]
    r1 = [per_sector[s]["primary"]["snr"] >= 7 and abs(per_sector[s]["primary"]["c"]) <= 0.01 for s in ok_secs]
    g["R1"] = {"pass": bool(len(ok_secs) == len(SECTORS) and all(r1)), "per_sector": dict(zip(map(str, ok_secs), r1)),
               "gradable": bool(ok_secs)}
    if second is None:
        g["R2"] = {"pass": None, "gradable": False}
    else:
        g["R2"] = {"pass": bool(second["z_PB"] < second["null_p99"]) if second["power_ok"] else None,
                   "gradable": bool(second["power_ok"]), "z_PB": second["z_PB"], "null_p99": second["null_p99"]}
    secs = [s for s in per_sector if "dphi" in per_sector[s] and per_sector[s]["secondary"]["snr"] >= 5]
    if secs:
        dm, ds = wmean([per_sector[s]["dphi"] for s in secs], [per_sector[s]["dphi_sig"] for s in secs])
        in_range = ZTF_RANGE[0] <= dm <= ZTF_RANGE[1]
        nearer3 = abs(dm - pred3["mean"]) < abs(dm - pred4["mean"])
        g["R3"] = {"pass": bool(in_range and nearer3), "gradable": True, "dphi": dm, "dphi_sig": ds,
                   "in_ztf_range": bool(in_range), "nearer_dr3": bool(nearer3),
                   "z_vs_dr3": (dm - pred3["mean"]) / math.hypot(ds, pred3["sd"]),
                   "z_vs_dr4": (dm - pred4["mean"]) / math.hypot(ds, pred4["sd"])}
    else:
        g["R3"] = {"pass": None, "gradable": False}
    if len(secs) == 2:
        a, b = per_sector[secs[0]], per_sector[secs[1]]
        diff = b["dphi"] - a["dphi"]
        sig = math.hypot(a["dphi_sig"], b["dphi_sig"])
        g["R4"] = {"pass": bool(abs(diff) < 3 * sig), "gradable": True, "diff": diff, "sig": sig}
    else:
        g["R4"] = {"pass": None, "gradable": False}
    return g


def tess_orbit(per_sector):
    """Exploratory: e sin w from eclipse widths, e cos w from the secondary phase."""
    out = {}
    for s, r in per_sector.items():
        if "dphi" not in r:
            continue
        wp, ws = r["primary"]["w"], r["secondary"]["w"]
        y = (ws - wp) / (ws + wp)
        x = solve_ecosw(r["dphi"], y)
        e = math.hypot(x, y) if math.isfinite(x) else float("nan")
        out[str(s)] = {"esinw_from_widths": y, "ecosw": x, "e": e,
                       "omega_deg": math.degrees(math.atan2(y, x)) if math.isfinite(x) else float("nan")}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--cache-dir", default=None)
    ap.add_argument("--nnull", type=int, default=1000)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cache = a.cache_dir or os.path.join(a.out_dir, "raw")
    try:  # fall back to the output folder if the cache folder is not writable
        os.makedirs(cache, exist_ok=True)
        open(os.path.join(cache, ".write-test"), "w").close()
    except OSError:
        cache = os.path.join(a.out_dir, "raw")
    result = {"version": VERSION, "target": {"ra": RA, "dec": DEC, "gaia": "4289848214689460736",
                                             "tic": "366792984", "name": "UCAC4 468-115332"},
              "ephemeris": {"PA": PA, "T0_btjd": T0, "PB": PB}, "sectors": {}, "errors": {}}
    pred3, pred4 = predict_dphi(DR3), predict_dphi(DR4)
    result["predicted_dphi"] = {"gaia_dr3": pred3, "gaia_dr4": pred4}
    log("predicted secondary phase: DR3 %.4f +- %.4f, DR4 %.4f +- %.4f" % (pred3["mean"], pred3["sd"],
                                                                           pred4["mean"], pred4["sd"]))
    per, allt, allr = {}, [], []
    for s in SECTORS:
        try:
            path = download_cutout(s, cache)
            t, f, info = load_sector(path)
            rel, keep = detrend(t, f, eclipse_mask(t))
            t, f, rel = t[keep], f[keep], rel[keep]
            np.savetxt(os.path.join(a.out_dir, "lc_s%02d.csv" % s), np.column_stack([t, f, rel]), delimiter=",",
                       header="btjd,flux_aperture,flux_rel", comments="", fmt="%.6f")
            m = measure_sector(t, rel)
            m["photometry"] = info
            m["btjd_range"] = [float(t.min()), float(t.max())]
            per[s] = m
            log("sector %d: %s" % (s, json.dumps({k: v for k, v in m.items() if k != "photometry"}, default=str)))
            # residuals for the second-period test: drop points near the measured 5.36 d eclipses
            ph = phase(t)
            phc = (ph + 0.5) % 1.0 - 0.5
            keep2 = np.ones(len(t), bool)
            if m.get("primary"):
                keep2 &= np.abs(phc - m["primary"]["c"]) > max(3 * m["primary"]["w"], 0.02)
            else:
                keep2 &= np.abs(phc) > 0.05
            if m.get("secondary"):
                keep2 &= np.abs(ph - m["secondary"]["c"]) > max(3 * m["secondary"]["w"], 0.02)
            else:
                keep2 &= ~((ph > 0.60) & (ph < 0.82))
            allt.append(t[keep2])
            allr.append(rel[keep2] - np.median(rel[keep2]))
        except Exception as exc:
            result["errors"][str(s)] = repr(exc)
            log("sector %d failed: %r" % (s, exc))
    result["sectors"] = {str(k): v for k, v in per.items()}
    second = None
    if allt:
        tt, rr = np.concatenate(allt), np.concatenate(allr)
        second = second_period_test(tt, rr, nnull=a.nnull)
        log("second-period test: %s" % json.dumps(second))
    result["second_period"] = second
    result["grades"] = grade(per, second, pred3, pred4)
    result["tess_orbit_exploratory"] = tess_orbit(per)
    with open(os.path.join(a.out_dir, "a3_tess.json"), "w") as f:
        json.dump(result, f, indent=1, default=float)
    log("grades: %s" % json.dumps(result["grades"], default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
