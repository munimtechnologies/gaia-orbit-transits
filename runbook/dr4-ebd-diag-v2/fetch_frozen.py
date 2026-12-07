# SPDX-License-Identifier: Apache-2.0
# Fetches the frozen dr4-eclipsing-bd search code unchanged from gaia-orbit-transits main, refuses anything but
# VERSION 0.1.1, and records each file's SHA-256 (graded run d7168de7495d had dr4_eclipsing_bd.py
# 9b6c1abeb1ba5be8d9a1611d3604fe70ada47be5d6e689bdf01b18efae3f511f).
# MV2 of Munim, Inc.; made with AI agents working in his name.
import hashlib
import json
import sys
import time
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
FILES = ["dr4_eclipsing_bd.py", "test_dr4_eclipsing_bd.py"]
WANT_VERSION = b'VERSION = "0.1.1"'
GRADED_SHA = "9b6c1abeb1ba5be8d9a1611d3604fe70ada47be5d6e689bdf01b18efae3f511f"


def main():
    shas = {}
    for f in FILES:
        for i in range(4):
            try:
                with urllib.request.urlopen(BASE + f, timeout=60) as r:
                    blob = r.read()
                break
            except Exception as exc:  # noqa: BLE001
                print("retry", f, repr(exc))
                time.sleep(15 * (i + 1))
        else:
            print("could not fetch", f)
            return 2
        if f == "dr4_eclipsing_bd.py" and WANT_VERSION not in blob:
            print("refusing: frozen VERSION 0.1.1 not found in", f)
            return 3
        with open(f, "wb") as fh:
            fh.write(blob)
        shas[f] = hashlib.sha256(blob).hexdigest()
        print(f, len(blob), shas[f])
    print("same as graded run:", shas.get("dr4_eclipsing_bd.py") == GRADED_SHA)
    with open("frozen_sha256.json", "w") as fh:
        json.dump(shas, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
