# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""toi-wd-conjunction-v1 (version 0.1.0): is there a hidden white dwarf behind four TESS "planet candidates"?

Pre-registration: findings/2026-12-16-toi-wd-conjunction-prereg.md in munimtechnologies/gaia-orbit-transits.

For four TOIs, Gaia DR4 epoch velocities put the TESS dip at the conjunction where the Gaia star is IN FRONT,
so the dip is the eclipse (occultation) of the companion, and Gaia says the companion is dark and about as
massive as the star or more. If the companion is a white dwarf, the OTHER conjunction (phase ~0.5 from the dip)
shows the white dwarf crossing the star: a small transit dip (area ratio) minus gravitational self-lensing
(a brightening ~ 2 (R_E/R*)^2). This code measures the flux change at that conjunction in public TESS QLP
light curves (MAST HLSP), with the dip itself as a positive control and off-conjunction phases as nulls.

Pure Python standard library. Usage: python -u wd_conjunction.py --out-dir OUT [--no-gate]
"""
import argparse
import bisect
import json
import math
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
PREREG_URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/findings/"
              "2026-12-16-toi-wd-conjunction-prereg.md")
QLP_DIR = "https://archive.stsci.edu/hlsps/qlp/s{sec:04d}/{a}/{b}/{c}/{d}/"
SECTORS = range(1, 100)
BJD0 = 2457000.0

# Frozen targets. t0/p from the NASA Exoplanet Archive TOI table (16 Dec 2026), dur_h = TOI duration.
# sign = predicted sign of the flux change at the opposite conjunction (+ lensing wins, - WD transit wins);
# lo/hi = predicted signed range in ppt (parts per thousand), from the white-dwarf model in the prereg.
TARGETS = [
    {"toi": "6936.01", "tic": 63082902, "t0_bjd": 2460266.812702, "p": 10.298566, "dur_h": 2.022,
     "sign": 1, "lo": 0.40, "hi": 1.40, "headline": True},
    {"toi": "5761.01", "tic": 428703516, "t0_bjd": 2459722.313637, "p": 19.5422056, "dur_h": 3.465,
     "sign": 1, "lo": 0.10, "hi": 0.60, "headline": False},
    {"toi": "6493.01", "tic": 445522339, "t0_bjd": 2460007.949022, "p": 3.0667073, "dur_h": 1.486,
     "sign": -1, "lo": -0.60, "hi": -0.05, "headline": False},
    {"toi": "7689.01", "tic": 12999193, "t0_bjd": 2460908.553430, "p": 1.4826121, "dur_h": 0.339,
     "sign": -1, "lo": -3.00, "hi": -0.60, "headline": False},
]

SCAN_HALF = 0.025          # search the opposite conjunction over phase 0.5 +/- 0.025
SCAN_STEP = 0.0025
NULL_CENTRES = [0.12 + i * (0.26 / 19) for i in range(20)] + [0.62 + i * (0.26 / 19) for i in range(20)]
BASE_HALF_D = 0.5          # baseline extends 0.5 d beyond the event window on each side
MIN_IN = 2
MIN_SIDE = 4
CONTROL_Z = 8.0
Z_DET = 3.0
P_MAX = 0.05


# ----------------------------------------------------------------------------------------------- FITS
def _cards(block_bytes):
    txt = block_bytes.decode("ascii", "replace")
    return [txt[i:i + 80] for i in range(0, len(txt), 80)]


def _read_header(buf, pos):
    hdr = {}
    while True:
        if pos + 2880 > len(buf):
            raise ValueError("truncated FITS header")
        block = buf[pos:pos + 2880]
        pos += 2880
        done = False
        for card in _cards(block):
            key = card[:8].strip()
            if key == "END":
                done = True
                break
            if card[8:10] == "= ":
                s = card[10:].strip()
                if s.startswith("'"):
                    m = re.match(r"'((?:[^']|'')*)'", s)
                    val = m.group(1).rstrip() if m else s
                else:
                    val = s.split("/")[0].strip()
                hdr[key] = val
        if done:
            return hdr, pos


def _data_size(hdr):
    naxis = int(hdr.get("NAXIS", "0"))
    if naxis == 0:
        return 0
    n = abs(int(hdr.get("BITPIX", "8"))) // 8
    for i in range(1, naxis + 1):
        n *= int(hdr["NAXIS%d" % i])
    n += int(hdr.get("PCOUNT", "0"))
    return n


_FMT = {"L": ("?", 1), "B": ("B", 1), "I": ("h", 2), "J": ("i", 4), "K": ("q", 8), "E": ("f", 4),
        "D": ("d", 8), "A": ("s", 1)}


def parse_bintable(buf):
    """Return {column name: list of first-element values} of the first BINTABLE extension."""
    hdr, pos = _read_header(buf, 0)
    size = _data_size(hdr)
    pos += ((size + 2879) // 2880) * 2880
    while pos < len(buf):
        hdr, pos = _read_header(buf, pos)
        size = _data_size(hdr)
        if hdr.get("XTENSION", "").strip() == "BINTABLE":
            nrow, rowlen, nf = int(hdr["NAXIS2"]), int(hdr["NAXIS1"]), int(hdr["TFIELDS"])
            fmt, names, keep = ">", [], []
            for i in range(1, nf + 1):
                tf = hdr["TFORM%d" % i].strip()
                m = re.match(r"(\d*)([LBIJKEDA])", tf)
                if not m:
                    raise ValueError("unsupported TFORM " + tf)
                rep = int(m.group(1) or "1")
                code, width = _FMT[m.group(2)]
                if code == "s":
                    fmt += "%ds" % rep
                    keep.append(True)
                else:
                    fmt += code + ("%dx" % (width * (rep - 1)) if rep > 1 else "")
                    keep.append(rep > 0)
                names.append(hdr.get("TTYPE%d" % i, "COL%d" % i).strip())
            if struct.calcsize(fmt) != rowlen:
                raise ValueError("row length mismatch %d != %d" % (struct.calcsize(fmt), rowlen))
            data = buf[pos:pos + nrow * rowlen]
            cols = {n: [] for n in names}
            for row in struct.iter_unpack(fmt, data):
                for n, v in zip(names, row):
                    cols[n].append(v)
            return cols
        pos += ((size + 2879) // 2880) * 2880
    raise ValueError("no BINTABLE")


# ----------------------------------------------------------------------------------------------- data
def _get(url, tries=4, timeout=90):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gaia-orbit-transits/" + VERSION})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, b""
            last = e
        except Exception as e:  # network hiccup
            last = e
        time.sleep(5 * (k + 1))
    raise RuntimeError("GET failed %s: %s" % (url, last))


def qlp_dir(tic, sec):
    s = "%016d" % tic
    return QLP_DIR.format(sec=sec, a=s[0:4], b=s[4:8], c=s[8:12], d=s[12:16])


def fetch_target(tic, cache):
    os.makedirs(cache, exist_ok=True)
    files = []
    for sec in SECTORS:
        local = os.path.join(cache, "tic%d_s%04d.fits" % (tic, sec))
        miss = local + ".none"
        if os.path.exists(local):
            files.append((sec, local))
            continue
        if os.path.exists(miss):
            continue
        st, body = _get(qlp_dir(tic, sec))
        names = sorted(set(re.findall(r'href="(hlsp_qlp_[^"]+_llc\.fits)"', body.decode("latin-1")))) if st == 200 else []
        if not names:
            open(miss, "w").close()
            continue
        st2, fits = _get(qlp_dir(tic, sec) + names[0])
        if st2 != 200 or not fits:
            open(miss, "w").close()
            continue
        with open(local, "wb") as fh:
            fh.write(fits)
        files.append((sec, local))
    return files


def load_lc(path):
    with open(path, "rb") as fh:
        cols = parse_bintable(fh.read())
    flux_name = "SAP_FLUX" if "SAP_FLUX" in cols else "KSPSAP_FLUX"
    t, f = [], []
    for ti, fi, q in zip(cols["TIME"], cols[flux_name], cols.get("QUALITY", [0] * len(cols["TIME"]))):
        if q == 0 and ti == ti and fi == fi and fi > 0 and math.isfinite(ti) and math.isfinite(fi):
            t.append(ti)
            f.append(fi)
    if len(f) < 50:
        return [], [], flux_name
    order = sorted(range(len(t)), key=t.__getitem__)
    t, f = [t[i] for i in order], [f[i] for i in order]
    med = sorted(f)[len(f) // 2]
    return t, [x / med for x in f], flux_name


# ----------------------------------------------------------------------------------------------- stats
def linfit(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx if sxx > 0 else 0.0
    return my - b * mx, b


def event_amp(t, f, tc, dur_d, mask=None):
    """Mean flux change inside |t-tc| < dur/2 relative to a local linear baseline. t must be sorted.
    Returns dict or None."""
    half = dur_d / 2.0
    lo, hi = tc - half - BASE_HALF_D, tc + half + BASE_HALF_D
    i0, i1 = bisect.bisect_left(t, lo), bisect.bisect_right(t, hi)
    xin, yin, xb, yb = [], [], [], []
    for ti, fi in zip(t[i0:i1], f[i0:i1]):
        if mask is not None and mask(ti):
            continue
        d = abs(ti - tc)
        if d < half:
            xin.append(ti - tc)
            yin.append(fi)
        elif d > 1.5 * half:
            xb.append(ti - tc)
            yb.append(fi)
    left = sum(1 for x in xb if x < 0)
    right = len(xb) - left
    if len(xin) < MIN_IN or left < MIN_SIDE or right < MIN_SIDE:
        return None
    for _ in range(2):                                   # one 5-sigma clip of flares/outliers
        a, b = linfit(xb, yb)
        res = [y - (a + b * x) for x, y in zip(xb, yb)]
        rms = math.sqrt(sum(r * r for r in res) / max(1, len(res) - 2))
        keep = [abs(r) <= 5 * rms for r in res]
        if all(keep):
            break
        xb = [x for x, k in zip(xb, keep) if k]
        yb = [y for y, k in zip(yb, keep) if k]
        if len(xb) < 2 * MIN_SIDE:
            return None
    a, b = linfit(xb, yb)
    res = [y - (a + b * x) for x, y in zip(xb, yb)]
    rms = math.sqrt(sum(r * r for r in res) / max(1, len(res) - 2))
    n_in = len(xin)
    amp = sum(y - (a + b * x) for x, y in zip(xin, yin)) / n_in
    beta = 1.0
    if n_in >= 2 and len(res) >= 4 * n_in:
        means = [sum(res[k:k + n_in]) / n_in for k in range(0, len(res) - n_in + 1, n_in)]
        if len(means) >= 4:
            mm = sum(means) / len(means)
            sb = math.sqrt(sum((m - mm) ** 2 for m in means) / (len(means) - 1))
            beta = max(1.0, sb / (rms / math.sqrt(n_in))) if rms > 0 else 1.0
    sig = rms * beta / math.sqrt(n_in)
    if not (sig > 0):
        return None
    return {"amp": amp, "sig": sig, "n_in": n_in, "n_base": len(xb), "beta": beta, "rms": rms}


def combine(events):
    ws = [1.0 / (e["sig"] ** 2) for e in events]
    if not ws:
        return None
    a = sum(w * e["amp"] for w, e in zip(ws, events)) / sum(ws)
    return {"amp": a, "sig": 1.0 / math.sqrt(sum(ws)), "n_events": len(events)}


def stack_at_phase(lcs, tgt, phase):
    """Combined amplitude of all events at the given phase (0 = TESS dip)."""
    p, t0 = tgt["p"], tgt["t0_bjd"] - BJD0
    dur = tgt["dur_h"] / 24.0
    dip_mask = None
    if abs(((phase + 0.5) % 1.0) - 0.5) > 1e-9:
        def dip_mask(ti):
            ph = ((ti - t0) / p) % 1.0
            return min(ph, 1.0 - ph) * p < 0.75 * dur
    evs = []
    for t, f in lcs:
        if not t:
            continue
        n0 = math.floor((t[0] - t0) / p) - 1
        n1 = math.ceil((t[-1] - t0) / p) + 1
        for n in range(n0, n1 + 1):
            tc = t0 + (n + phase) * p
            if tc < t[0] - 1 or tc > t[-1] + 1:
                continue
            e = event_amp(t, f, tc, dur, dip_mask)
            if e:
                e["tc"] = tc
                evs.append(e)
    c = combine(evs)
    return c, evs


def mad_sigma(vals):
    v = sorted(vals)
    if not v:
        return None
    med = v[len(v) // 2]
    d = sorted(abs(x - med) for x in v)
    return 1.4826 * d[len(d) // 2]


def scan(lcs, tgt, centre):
    best = None
    k = int(round(SCAN_HALF / SCAN_STEP))
    for i in range(-k, k + 1):
        c, _ = stack_at_phase(lcs, tgt, (centre + i * SCAN_STEP) % 1.0)
        if not c:
            continue
        z = tgt["sign"] * c["amp"] / c["sig"]
        if best is None or z > best["z_signed"]:
            best = dict(c, phase=(centre + i * SCAN_STEP) % 1.0, z_signed=z)
    return best


def grade_target(control, best, null_best, null_fixed, tgt):
    out = {"control": None, "L": None}
    if not control or control["n_events"] < 2:
        out["control"] = "NO DATA"
        out["L"] = "NOT GRADABLE"
        return out
    zc = control["amp"] / control["sig"]
    out["control"] = "PASS" if (control["amp"] < 0 and -zc >= CONTROL_Z) else "FAIL"
    if out["control"] != "PASS" or not best:
        out["L"] = "NOT GRADABLE"
        return out
    sig_emp = mad_sigma([n["amp"] for n in null_fixed if n]) or 0.0
    sig = max(best["sig"], sig_emp)
    a_ppt = best["amp"] * 1e3
    z = tgt["sign"] * best["amp"] / sig
    nb = [n["z_signed"] for n in null_best if n]
    p = (1 + sum(1 for x in nb if x >= best["z_signed"])) / (1 + len(nb))
    out.update({"amp_ppt": a_ppt, "sigma_ppt": sig * 1e3, "sigma_emp_ppt": sig_emp * 1e3, "z": z, "p_look": p,
                "phase": best["phase"], "n_events": best["n_events"], "n_null": len(nb)})
    # in units of the predicted sign: near/far edges of the predicted range, measured signed amplitude
    near, far = sorted((abs(tgt["lo"]), abs(tgt["hi"])))
    s_amp, s_sig = tgt["sign"] * a_ppt, sig * 1e3
    if z >= Z_DET and p <= P_MAX and (near - s_sig) <= s_amp <= (far + s_sig):
        out["L"] = "PASS"
    elif z <= -Z_DET or s_amp + 2.0 * s_sig < near or s_amp - 3.0 * s_sig > far:
        out["L"] = "FAIL"
    else:
        out["L"] = "INCONCLUSIVE"
    return out


def folded(lcs, tgt, nbin=200):
    p, t0 = tgt["p"], tgt["t0_bjd"] - BJD0
    sums, cnt = [0.0] * nbin, [0] * nbin
    for t, f in lcs:
        for ti, fi in zip(t, f):
            b = int((((ti - t0) / p) % 1.0) * nbin) % nbin
            sums[b] += fi
            cnt[b] += 1
    return [((i + 0.5) / nbin, (sums[i] / cnt[i] - 1.0) * 1e3 if cnt[i] else None, cnt[i]) for i in range(nbin)]


# ----------------------------------------------------------------------------------------------- main
def gate(out_dir):
    for k in range(36):
        try:
            st, body = _get(PREREG_URL, tries=1, timeout=60)
            if st == 200 and b"toi-wd-conjunction-v1" in body:
                return True
        except Exception as e:
            print("gate try %d: %s" % (k, e), flush=True)
        time.sleep(300)
    return False


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--no-gate", action="store_true")
    ap.add_argument("--cache-dir", default=None, help="light-curve cache (default OUT/lc)")
    a = ap.parse_args(argv)
    cache = a.cache_dir or os.path.join(a.out_dir, "lc")
    os.makedirs(a.out_dir, exist_ok=True)
    if not a.no_gate and not gate(a.out_dir):
        print("pre-registration not public; stopping", flush=True)
        return 4
    summary = {"version": VERSION, "targets": {}, "criteria": {"SCAN_HALF": SCAN_HALF, "SCAN_STEP": SCAN_STEP,
               "CONTROL_Z": CONTROL_Z, "Z_DET": Z_DET, "P_MAX": P_MAX, "BASE_HALF_D": BASE_HALF_D,
               "n_null_centres": len(NULL_CENTRES)}}
    for tgt in TARGETS:
        files = fetch_target(tgt["tic"], cache)
        lcs, secs, fname = [], [], None
        for sec, path in files:
            try:
                t, f, fname = load_lc(path)
            except Exception as e:
                print("TOI-%s s%d unreadable: %s" % (tgt["toi"], sec, e), flush=True)
                continue
            if t:
                lcs.append((t, f))
                secs.append(sec)
        print("TOI-%s TIC %d sectors %s" % (tgt["toi"], tgt["tic"], secs), flush=True)
        control, cev = stack_at_phase(lcs, tgt, 0.0)
        best = scan(lcs, tgt, 0.5)
        fixed, fev = stack_at_phase(lcs, tgt, 0.5)
        null_best = [scan(lcs, tgt, c) for c in NULL_CENTRES]
        null_fixed = [stack_at_phase(lcs, tgt, c)[0] for c in NULL_CENTRES]
        g = grade_target(control, best, null_best, null_fixed, tgt)
        summary["targets"][tgt["toi"]] = {
            "tic": tgt["tic"], "sectors": secs, "flux_column": fname, "prediction": {k: tgt[k] for k in
                                                                                       ("sign", "lo", "hi")},
            "control_dip_ppt": control["amp"] * 1e3 if control else None,
            "control_sigma_ppt": control["sig"] * 1e3 if control else None,
            "control_events": control["n_events"] if control else 0,
            "fixed_half_ppt": fixed["amp"] * 1e3 if fixed else None,
            "fixed_half_sigma_ppt": fixed["sig"] * 1e3 if fixed else None,
            "grades": g}
        with open(os.path.join(a.out_dir, "events_%s.csv" % tgt["toi"]), "w") as fh:
            fh.write("kind,tc_btjd,amp_ppt,sigma_ppt,n_in,n_base,beta\n")
            for kind, evs in (("dip", cev), ("half", fev)):
                for e in evs:
                    fh.write("%s,%.5f,%.4f,%.4f,%d,%d,%.3f\n" % (kind, e["tc"], e["amp"] * 1e3, e["sig"] * 1e3,
                                                                e["n_in"], e["n_base"], e["beta"]))
        with open(os.path.join(a.out_dir, "folded_%s.csv" % tgt["toi"]), "w") as fh:
            fh.write("phase,flux_ppt,n\n")
            for ph, v, n in folded(lcs, tgt):
                fh.write("%.4f,%s,%d\n" % (ph, "" if v is None else "%.4f" % v, n))
        print("TOI-%s %s" % (tgt["toi"], json.dumps(g)), flush=True)
    with open(os.path.join(a.out_dir, "wd_conjunction_summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps({k: v["grades"] for k, v in summary["targets"].items()}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
