# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Fetch the inputs of job dr3-fdr-shifts-v1 from the public repo: the frozen rule sb2_ecl_dr4.py
(0.1.0) and the Gaia DR3 search sample written by job g8-dr3-sb1-v1 (7,978 single-lined orbits,
their epoch photometry). Records sha256 of each file in inputs.json. Exit 2 if anything is missing.

  python fetch_fdr_inputs.py --dest . --out-dir /out
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
FILES = {
    "sb2_ecl_dr4.py": RAW + "sb2_ecl_dr4.py",
    "g8_dr3_sb1_stars.csv.gz": RAW + "data/g8-dr3-sb1-v1/g8_dr3_sb1_stars.csv.gz",
    "g8_dr3_sb1_epochs.csv.gz": RAW + "data/g8-dr3-sb1-v1/g8_dr3_sb1_epochs.csv.gz",
}
UA = "gaia-orbit-transits/fetch_fdr_inputs (MV2, Munim, Inc.; open research)"


def get(url, tries=5):
    last = None
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("retry", a + 1, url, repr(exc)[:160], flush=True)
            time.sleep(5 * (a + 1))
    raise RuntimeError("download failed: %s %r" % (url, last))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=".")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    info = {}
    for name, url in FILES.items():
        try:
            raw = get(url)
        except RuntimeError as exc:
            print("MISSING", name, exc, flush=True)
            return 2
        with open(os.path.join(a.dest, name), "wb") as fh:
            fh.write(raw)
        info[name] = {"url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        print(name, len(raw), info[name]["sha256"], flush=True)
    with open(os.path.join(a.out_dir, "inputs.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
