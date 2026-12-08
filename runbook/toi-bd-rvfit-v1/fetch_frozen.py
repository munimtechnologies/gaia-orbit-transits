# SPDX-License-Identifier: Apache-2.0
# Fetches frozen search code unchanged from gaia-orbit-transits main, refuses a file without the frozen VERSION
# line, and records each file's SHA-256 so the run can be matched to the public copy.
# Usage: python fetch_frozen.py 0.1.0 file1.py [file2.py ...]   (the first file must hold VERSION = "0.1.0")
# MV2 of Munim, Inc.; made with AI agents working in his name.
import hashlib
import json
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
        with open(f, "wb") as fh:
            fh.write(blob)
        shas[f] = hashlib.sha256(blob).hexdigest()
        print(f, len(blob), shas[f], flush=True)
    with open("frozen_sha256.json", "w") as fh:
        json.dump(shas, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
