# Apache-2.0. MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Which of MV2's 20 pre-DR4 eclipse flags appear in Banyal et al.'s Zenodo deposit 10.5281/zenodo.24547891?

Non-binding check for the step-0 article (prior work). Standard library only. Downloads the one ZIP, checks its MD5
against the Zenodo record, and searches every text member for each Gaia DR3 source_id (as a whole number) and for
the stars' catalogue names. Writes out/overlap.json, out/members.json and a copy of the README.
"""
import argparse
import hashlib
import io
import json
import re
import sys
import time
import urllib.request
import zipfile

VERSION = "0.1.0"
URL = "https://zenodo.org/api/records/24547891/files/tess_gaia_dr3_predictions_v1.zip/content"
MD5 = "c1e941d762c1510e19d0d825c7fdf608"

# id, name, Gaia DR3 source_id (from data/dr4-step0/dr4_eb_catalogue_crosscheck.json)
STARS = [
    ("A1", "HD 125386", "5854558019550047872"),
    ("A2", "TYC 2091-796-1", "4576721896566803072"),
    ("A3", "UCAC4 468-115332", "4289848214689460736"),
    ("A4", "UCAC4 544-021692", "3350386649103238016"),
    ("O1", "UCAC4 583-070217", "4535010166315168640"),
    ("O2", "UCAC4 677-002225", "391817260687992960"),
    ("O3", "UCAC4 153-142748", "5890772462234597504"),
    ("O4", "UCAC4 174-122012", "5893422117806670464"),
    ("O5", "UCAC4 162-129072", "5891565832921994240"),
    ("U1", "", "2000830001125603968"),
    ("U2", "", "4318964656978448768"),
    ("U3", "", "5593964250420651904"),
    ("U4", "", "5788341516611358720"),
    ("V1", "ASASSN-V J215733.02+532636.5", "1981522645662869504"),
    ("V2", "", "3331368263337545984"),
    ("V3", "", "3699571785236018944"),
    ("V4", "", "4118543341091840512"),
    ("V5", "", "5742769435400278528"),
    ("N1", "TYC 3384-347-1", "968093290740779008"),
    ("N2", "TYC 1316-1554-1", "3350075697770930304"),
]

TEXT_EXT = (".csv", ".txt", ".md", ".json", ".tsv", ".dat", ".ecsv", ".py", ".tex", ".yaml", ".yml", "SUMS")


def find_matches(text, stars=STARS):
    """Return {star_id: [(line_no, line[:300]), ...]} for whole-number source_id or exact name hits."""
    hits = {}
    lines = text.splitlines()
    for sid, name, gid in stars:
        pat = re.compile(r"(?<!\d)" + re.escape(gid) + r"(?!\d)")
        npat = re.compile(re.escape(name), re.IGNORECASE) if name else None
        for i, line in enumerate(lines, 1):
            if pat.search(line) or (npat is not None and npat.search(line)):
                hits.setdefault(sid, []).append((i, line[:300]))
    return hits


def download(url, tries=4):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "mv2-research-check/0.1"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as exc:  # network flakiness
            last = exc
            print(f"download attempt {k + 1} failed: {exc}", flush=True)
            time.sleep(10 * (k + 1))
    raise RuntimeError(f"download failed: {last}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    import os
    os.makedirs(a.out_dir, exist_ok=True)
    blob = download(URL)
    md5 = hashlib.md5(blob).hexdigest()
    sha = hashlib.sha256(blob).hexdigest()
    print(f"downloaded {len(blob)} bytes md5 {md5} sha256 {sha}", flush=True)
    zf = zipfile.ZipFile(io.BytesIO(blob))
    members, overlap = [], {}
    for info in zf.infolist():
        rec = {"name": info.filename, "size": info.file_size}
        if not info.is_dir() and info.filename.endswith(TEXT_EXT):
            text = zf.read(info).decode("utf-8", errors="replace")
            lines = text.splitlines()
            rec["lines"] = len(lines)
            rec["header"] = lines[0][:500] if lines else ""
            for sid, hl in find_matches(text).items():
                overlap.setdefault(sid, []).extend({"file": info.filename, "line": n, "text": t} for n, t in hl)
            if info.filename.lower().endswith("readme.md"):
                with open(os.path.join(a.out_dir, "banyal_README.md"), "w", encoding="utf-8") as f:
                    f.write(text)
        members.append(rec)
    result = {
        "version": VERSION, "url": URL, "bytes": len(blob), "md5": md5, "md5_expected": MD5,
        "md5_ok": md5 == MD5, "sha256": sha, "n_members": len(members),
        "stars_checked": len(STARS), "stars_found": sorted(overlap), "matches": overlap,
        "made_by": "MV2, Munim, Inc.; AI agents working in his name; not checked by a human expert",
    }
    with open(os.path.join(a.out_dir, "overlap.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    with open(os.path.join(a.out_dir, "members.json"), "w", encoding="utf-8") as f:
        json.dump(members, f, indent=1)
    print(json.dumps({k: result[k] for k in ("md5_ok", "n_members", "stars_found")}), flush=True)
    return 0 if result["md5_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
