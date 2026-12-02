# SPDX-License-Identifier: Apache-2.0
# Download the frozen step-0 graders unchanged from gaia-orbit-transits main and record their SHA-256.
# MV2 of Munim, Inc.; made with AI agents working in his name.
import hashlib
import json
import sys
import time
import urllib.request

BASE = "https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/"
FILES = ["dr4_k3_followup.py", "test_dr4_k3_followup.py", "dr4_oos_grade.py", "test_dr4_oos_grade.py"]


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
        with open(f, "wb") as fh:
            fh.write(blob)
        shas[f] = hashlib.sha256(blob).hexdigest()
        print(f, len(blob), shas[f])
    with open("graders_sha256.json", "w") as fh:
        json.dump(shas, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
