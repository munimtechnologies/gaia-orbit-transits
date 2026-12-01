# SPDX-License-Identifier: Apache-2.0
"""eba_scan_k3 0.1.0 - are the DR3 conjunction-eclipse flags at k >= 3 that no catalogue lists as
eclipsing named anywhere in the open Eclipses by Appointment (EbA) catalogue?

gaia-orbit-transits, MV2 of Munim, Inc. Made with AI agents working in his name. Apache-2.0.
Context: findings/2026-12-01-dr3-fdr-shifts-graded.md (10-catalogue VizieR check by hand left
10 of the 42 k >= 3 search-set flags with no eclipsing listing; this scans EbA for them, plus
MV2's 3 earlier finds and 2 EbA-listed controls). Same search as eba_scan 0.1.0 (whole-digit
tokens in every text file of one codeload zip of EbA HEAD), with TIC ids resolved from the TIC 8.2
(VizieR IV/39/tic82) by Gaia DR3 id. Stdlib only.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile

VERSION = "0.1.0"
UA = "gaia-orbit-transits-eba-scan-k3/0.1 (open research script)"
EBA_REPO = "Snowstar38/eclipses-by-appointment"
VIZ = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
TEXT_EXT = (".csv", ".tsv", ".json", ".md", ".html", ".txt")
MAX_BYTES = 60 * 1024 * 1024

# (Gaia DR3 id, ra, dec, group, TIC already known from a by-hand VizieR cone or None)
TARGETS = [
    ("2000830001125603968", 333.69399, 50.528701, "unlisted", None),
    ("4318964656978448768", 289.91559, 12.357957, "unlisted", 300539729),
    ("5593964250420651904", 117.795672, -33.762305, "unlisted", None),
    ("5788341516611358720", 180.64565, -79.039614, "unlisted", 357160160),
    ("5893422117806670464", 221.52359, -55.342094, "unlisted", None),
    ("1981522645662869504", 329.38761, 53.443467, "other_variable", None),
    ("3331368263337545984", 96.227802, 12.21527, "other_variable", 438188407),
    ("3699571785236018944", 182.75635, 1.3658953, "other_variable", None),
    ("4118543341091840512", 267.11529, -21.929911, "other_variable", None),
    ("5742769435400278528", 139.48547, -9.9275554, "other_variable", None),
    ("3350075697770930304", 88.149251, 17.688585, "mv2_earlier", None),
    ("968093290740779008", 96.983203, 49.958672, "mv2_earlier", None),
    ("5854558019550047872", 215.32952, -61.648862, "mv2_earlier", None),
    ("366777910588089728", 7.9424895, 36.871167, "control", None),
    ("4194510008113220864", 293.89191, -8.8465737, "control", 242656909),
]


def fetch(url, timeout=300):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout)


def parse_tic_tsv(text, gaia_id):
    """Return the TIC ids whose GAIA column equals gaia_id in a VizieR asu-tsv answer."""
    header, out = None, []
    for ln in text.splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        cells = [c.strip() for c in ln.split("\t")]
        if header is None:
            if "TIC" in cells and "GAIA" in cells:
                header = cells
            continue
        if len(cells) < len(header) or not cells[header.index("TIC")].isdigit():
            continue
        if cells[header.index("GAIA")] == gaia_id:
            out.append(int(cells[header.index("TIC")]))
    return out


def resolve_tic(gid, ra, dec):
    q = urllib.parse.urlencode({"-source": "IV/39/tic82", "-c": "%.6f %+.6f" % (ra, dec),
                                "-c.rs": "5", "-out": "TIC GAIA", "-out.max": "50"})
    for attempt in range(3):
        try:
            return parse_tic_tsv(fetch(VIZ + "?" + q, 120).read().decode("utf-8", "replace"), gid), None
        except Exception as exc:  # noqa: BLE001
            err = repr(exc)
            time.sleep(5 * (attempt + 1))
    return [], err


def token_hits(text, tokens):
    out = {}
    for tok in tokens:
        if tok in text:
            pat = re.compile(r"(?<!\d)" + re.escape(tok) + r"(?!\d)")
            lines = [i + 1 for i, ln in enumerate(text.splitlines()) if pat.search(ln)]
            if lines:
                out[tok] = lines
    return out


def scan_zip(src, tokens):
    res = {"n_text": 0, "n_scanned": 0, "skipped_large": [], "errors": {}, "hits": {}}
    with zipfile.ZipFile(src) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename.split("/", 1)[1] if "/" in info.filename else info.filename
            if not name.lower().endswith(TEXT_EXT):
                continue
            res["n_text"] += 1
            if info.file_size > MAX_BYTES:
                res["skipped_large"].append([name, info.file_size])
                continue
            try:
                text = zf.read(info).decode("utf-8", "replace")
            except Exception as exc:  # noqa: BLE001
                res["errors"][name] = repr(exc)
                continue
            res["n_scanned"] += 1
            ls = text.splitlines()
            for tok, lines in token_hits(text, tokens).items():
                res["hits"].setdefault(tok, []).append(
                    {"file": name, "lines": lines[:20], "snippet": [ls[i - 1][:300] for i in lines[:3]]})
    return res


def verdicts(targets, tics, hits):
    v = {}
    for gid, _ra, _dec, group, _known in targets:
        files = []
        for tok in [gid] + [str(t) for t in tics.get(gid, [])]:
            files += [h["file"] for h in hits.get(tok, [])]
        v[gid] = {"group": group, "tic": tics.get(gid, []), "in_eba": bool(files),
                  "eba_files": sorted(set(files))}
    return v


def grade(v, eba):
    controls = [g for g, d in v.items() if d["group"] == "control"]
    complete = bool(eba) and not eba.get("errors") and \
        eba.get("n_scanned", 0) == eba.get("n_text", -1) - len(eba.get("skipped_large", []))
    return {"E0_controls_found": bool(controls) and all(v[g]["in_eba"] for g in controls),
            "E1_complete": "SCAN_COMPLETE" if complete else "SCAN_INCOMPLETE",
            "listed": sorted(g for g, d in v.items() if d["group"] != "control" and d["in_eba"]),
            "unlisted": sorted(g for g, d in v.items() if d["group"] != "control" and not d["in_eba"])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--data-dir", default="data")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    os.makedirs(a.data_dir, exist_ok=True)
    out = {"version": VERSION, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "tic_resolution": {}}
    tics = {}
    for gid, ra, dec, _group, known in TARGETS:
        found, err = resolve_tic(gid, ra, dec)
        ids = sorted(set(found) | ({known} if known else set()))
        tics[gid] = ids
        out["tic_resolution"][gid] = {"vizier": found, "known": known, "error": err,
                                      "agree": (known in found) if (known and found) else None}
    tokens = sorted({t[0] for t in TARGETS} | {str(x) for ids in tics.values() for x in ids})
    try:
        sha = json.load(fetch("https://api.github.com/repos/%s/commits?per_page=1" % EBA_REPO, 120))[0]["sha"]
        path = os.path.join(a.data_dir, "eba-%s.zip" % sha)
        if not os.path.exists(path):
            with fetch("https://codeload.github.com/%s/zip/%s" % (EBA_REPO, sha), 1800) as r, \
                    open(path + ".part", "wb") as fh:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    fh.write(chunk)
            os.replace(path + ".part", path)
        out["eba"] = scan_zip(path, tokens)
        out["eba"]["sha"] = sha
    except Exception as exc:  # noqa: BLE001
        out["eba"] = {"error": repr(exc)}
    hits = out["eba"].get("hits", {}) if "error" not in out["eba"] else {}
    v = verdicts(TARGETS, tics, hits)
    out["verdict"] = v
    out["grade"] = grade(v, out["eba"] if "error" not in out["eba"] else {})
    out["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(a.out_dir, "eba_scan_k3.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out["grade"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
