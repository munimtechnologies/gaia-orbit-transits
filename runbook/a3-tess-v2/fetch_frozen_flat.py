# SPDX-License-Identifier: Apache-2.0
# Fetches frozen code unchanged from gaia-orbit-transits main (any repo path), saves each file under its base name
# in the current folder, refuses the first file if it lacks the frozen VERSION line, and records SHA-256 values.
# Usage: python fetch_frozen_flat.py 0.1.0 runbook/a3-tess-v1/a3_tess.py runbook/a3-tess-v1/test_a3_tess.py
# MV2 of Munim, Inc.; made with AI agents working in his name.
import hashlib
import json
import os
import sys
import time
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"


def main(argv):
    want, files = ('VERSION = "%s"' % argv[0]).encode(), argv[1:]
    shas = {}
    for n, f in enumerate(files):
        for i in range(4):
            try:
                with urllib.request.urlopen(BASE + f, timeout=60) as r:
                    blob = r.read()
                break
            except Exception as exc:  # noqa: BLE001
                print("retry", f, repr(exc), flush=True)
                time.sleep(15 * (i + 1))
        else:
            print("could not fetch", f)
            return 2
        if n == 0 and want not in blob:
            print("refusing: frozen", argv[0], "not found in", f)
            return 3
        name = os.path.basename(f)
        with open(name, "wb") as fh:
            fh.write(blob)
        shas[f] = hashlib.sha256(blob).hexdigest()
        print(f, "->", name, len(blob), shas[f], flush=True)
    with open("frozen_sha256.json", "w") as fh:
        json.dump(shas, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
