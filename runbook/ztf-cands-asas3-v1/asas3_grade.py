# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2, mv2@munimtech.com)
"""Re-grade, in code, the pre-registered ASAS-3 out-of-sample test of two ZTF eclipse candidates.

Rules: findings/2026-11-28-ztf-cands-asas3-prereg.md (frozen before the data were fetched).
The hand grade (findings/2026-11-28-ztf-cands-asas3-graded.md) read the ASAS-3 files through a
web summariser; this script fetches the raw files, applies the same rules and lists every
difference from the hand tables (data/ztf-cands-asas3/*.csv).
Made with AI agents working for MV2 of Munim, Inc.
"""
import argparse
import csv
import json
import math
import os
import re
import statistics
import time
import urllib.request

VERSION = "0.1.0"
ASAS_URL = "http://www.astrouw.edu.pl/cgi-asas/asas_cgi_get_data?{id},asas3"
HAND_URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
            "data/ztf-cands-asas3/{name}")

STARS = [
    {
        "name": "TYC 2091-796-1", "gaia": "4576721896566803072", "tic": "135364450",
        "asas_ids": ["180448+2232.9", "180448+2233.0"], "desigs": ["180448+2233.0"],
        "t0_btjd": 395.4568, "p": 12.421463, "p_gaia": 12.42320,
        "faint_dmag": 0.07, "half": 0.035,
        "windows": {"primary": 0.0, "secondary": 0.3936, "null_0.20": 0.20, "null_0.70": 0.70},
        "hand_csv": "tyc2091_asas3_faint.csv", "hand_kind": "phase",
    },
    {
        "name": "UCAC4 583-070217", "gaia": "4535010166315168640", "tic": "358858602",
        "asas_ids": ["185538+2624.5"], "desigs": ["185538+2624.5"],
        "t0_btjd": 2929.0475, "p": 3.100431, "p_gaia": 3.10003,
        "faint_dmag": 0.05, "half": 0.05,
        "windows": {"primary": 0.0, "null_0.25": 0.25, "null_0.75": 0.75},
        "hand_csv": "ucac4_583_asas3_faint.csv", "hand_kind": "offset",
    },
]


def parse_asas(text):
    """Return rows [{desig, hjd, mag[5], mer[5], grade}] from an ASAS-3 light-curve file."""
    rows, desig = [], None
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = re.match(r"#\s*desig\s*=\s*(\S+)", s)
            if m:
                desig = m.group(1)
            continue
        tok = s.split()
        if len(tok) < 12:
            continue
        try:
            hjd = float(tok[0])
            mag = [float(x) for x in tok[1:6]]
            mer = [float(x) for x in tok[6:11]]
        except ValueError:
            continue
        rows.append({"desig": desig, "hjd": hjd, "mag": mag, "mer": mer, "grade": tok[11]})
    return rows


def wrap(x):
    """Wrap to (-0.5, 0.5]."""
    y = x - math.floor(x)
    return y - 1.0 if y > 0.5 else y


def phase(hjd, t0_btjd, p):
    return wrap(((hjd - 7000.0) - t0_btjd) / p)


def binom_sf(k, n, p):
    """P(X >= k), X ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def year_of(hjd):
    return int(2000 + (hjd + 2450000.0 - 2451544.5) / 365.25)


def choose_aperture(rows):
    best, meds = None, {}
    for a in range(5):
        vals = [r["mer"][a] for r in rows if r["grade"] in ("A", "B") and r["mag"][a] < 29]
        if vals:
            meds[a] = statistics.median(vals)
    best = min(meds, key=lambda a: meds[a])
    return best, meds


def grade_star(star, rows):
    rows = [r for r in rows if r["desig"] in star["desigs"]]
    ap, meds = choose_aperture(rows)
    kept = [r for r in rows if r["grade"] in ("A", "B") and r["mag"][ap] < 29]
    kept.sort(key=lambda r: r["hjd"])
    gmed = statistics.median(r["mag"][ap] for r in kept)
    years = {}
    for r in kept:
        years.setdefault(year_of(r["hjd"]), []).append(r["mag"][ap])
    year_meds = {y: (len(v), statistics.median(v)) for y, v in sorted(years.items())}
    per_year = any(n >= 20 and abs(m - gmed) > 0.03 for n, m in year_meds.values())

    def ref(r):
        if per_year and len(years[year_of(r["hjd"])]) >= 20:
            return year_meds[year_of(r["hjd"])][1]
        return gmed

    faint = [r for r in kept if r["mag"][ap] >= ref(r) + star["faint_dmag"] - 1e-9]
    out = {"name": star["name"], "aperture": ap, "median_mer": meds, "n_kept": len(kept),
           "median": gmed, "year_medians": {str(y): v for y, v in year_meds.items()},
           "median_mode": "per_year" if per_year else "global", "n_faint": len(faint),
           "windows": {}}
    n, h = len(faint), star["half"]
    for pname, period in (("ztf", star["p"]), ("gaia", star["p_gaia"])):
        res = {}
        for wname, c in star["windows"].items():
            inw = [r for r in faint if abs(wrap(phase(r["hjd"], star["t0_btjd"], period) - c)) <= h + 1e-12]
            all_in = sum(1 for r in kept if abs(wrap(phase(r["hjd"], star["t0_btjd"], period) - c)) <= h + 1e-12)
            p0 = max(2 * h, all_in / len(kept))
            k = len(inw)
            nights = len({math.floor(r["hjd"] + 0.5) for r in inw})
            res[wname] = {"k": k, "nights": nights, "p0_width": 2 * h, "p0_sampling": all_in / len(kept),
                          "p0_used": p0, "p": binom_sf(k, n, p0),
                          "hjd": [round(r["hjd"], 5) for r in inw]}
        out["windows"][pname] = res
    z = out["windows"]["ztf"]

    def b1(w):
        return w["k"] >= 5 and w["nights"] >= 4 and w["p"] < 1e-3

    out["B1"] = b1(z["primary"])
    out["B3"] = not any(b1(w) for name, w in z.items() if name.startswith("null"))
    if "secondary" in z:
        s = z["secondary"]
        out["B2"] = s["k"] >= 3 and s["nights"] >= 3 and s["p"] < 1e-2
    if not out["B3"]:
        verdict = "VOID"
    elif not out["B1"]:
        verdict = "INCONCLUSIVE"
    elif out.get("B2") is False:
        verdict = "PRIMARY_CONFIRMED"
    else:
        verdict = "CONFIRMED"
    out["verdict"] = verdict
    out["faint_points"] = [{"hjd": r["hjd"], "mag": r["mag"][ap], "mer": r["mer"][ap], "grade": r["grade"],
                            "phase_ztf": phase(r["hjd"], star["t0_btjd"], star["p"])} for r in faint]
    return out


def compare_hand(star, graded, hand_rows):
    code = {round(f["hjd"], 4): f for f in graded["faint_points"]}
    hand = {}
    for r in hand_rows:
        t = float(r["hjd_minus_2450000"])
        if star["hand_kind"] == "phase":
            ph = float(r["phase_ztf"])
        else:
            ph = wrap(float(r["offset_mod_p_d"]) / star["p"])
        hand[round(t, 4)] = (float(r["mag2"]), ph)
    mism = []
    for t, (m, ph) in hand.items():
        f = code.get(t)
        if f is None:
            mism.append({"hjd": t, "issue": "hand_only"})
            continue
        if abs(f["mag"] - m) > 0.0005:
            mism.append({"hjd": t, "issue": "mag", "hand": m, "code": f["mag"]})
        if abs(wrap(f["phase_ztf"] - ph)) > 0.0006:
            mism.append({"hjd": t, "issue": "phase", "hand": ph, "code": f["phase_ztf"]})
    for t in code:
        if t not in hand:
            mism.append({"hjd": t, "issue": "code_only"})
    return mism


def fetch(star, data_dir):
    os.makedirs(data_dir, exist_ok=True)
    for aid in star["asas_ids"]:
        path = os.path.join(data_dir, aid.replace("+", "p") + ".txt")
        if not os.path.exists(path):
            for attempt in range(4):
                try:
                    req = urllib.request.Request(ASAS_URL.format(id=aid), headers={"User-Agent": "asas3-grade/0.1"})
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        txt = resp.read().decode("latin-1")
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(txt)
                    break
                except Exception as exc:  # retry, then give up on this id
                    print("fetch", aid, "attempt", attempt, exc)
                    time.sleep(10 * (attempt + 1))
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                rows = parse_asas(fh.read())
            if any(r["desig"] in star["desigs"] for r in rows):
                return rows, path
    return [], None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="/data/asas3")
    ap.add_argument("--hand-dir", default="hand")
    ap.add_argument("--out-dir", default="/out")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    report = {"version": VERSION, "stars": []}
    for star in STARS:
        rows, path = fetch(star, a.data_dir)
        if not rows:
            report["stars"].append({"name": star["name"], "verdict": "NO_DATA"})
            continue
        g = grade_star(star, rows)
        g["source_file"] = os.path.basename(path)
        hp = os.path.join(a.hand_dir, star["hand_csv"])
        if not os.path.exists(hp):
            try:
                os.makedirs(a.hand_dir, exist_ok=True)
                with urllib.request.urlopen(HAND_URL.format(name=star["hand_csv"]), timeout=60) as resp:
                    with open(hp, "wb") as fh:
                        fh.write(resp.read())
            except Exception as exc:
                print("hand table not fetched", star["hand_csv"], exc)
        if os.path.exists(hp):
            with open(hp, newline="") as fh:
                g["hand_mismatches"] = compare_hand(star, g, list(csv.DictReader(fh)))
            g["n_mismatches"] = len(g["hand_mismatches"])
        report["stars"].append(g)
        print(star["name"], g["verdict"], "n_kept", g["n_kept"], "n_faint", g["n_faint"],
              "primary", g["windows"]["ztf"]["primary"]["k"], "mismatches", g.get("n_mismatches"))
    with open(os.path.join(a.out_dir, "asas3_grade.json"), "w") as fh:
        json.dump(report, fh, indent=1, default=str)


if __name__ == "__main__":
    main()
