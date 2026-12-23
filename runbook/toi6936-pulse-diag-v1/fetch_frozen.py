# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Download the frozen wd_conjunction.py 0.1.0 from the public repository into the current folder, unchanged,
and print its SHA-256, so the diagnostic imports exactly the code that was graded."""
import hashlib
import sys
import urllib.request

URL = ("https://raw.githubusercontent.com/munimtechnologies/gaia-orbit-transits/main/runbook/"
       "toi-wd-conjunction-v1/wd_conjunction.py")


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "gaia-orbit-transits/diag"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    if b'VERSION = "0.1.0"' not in body:
        print("frozen file does not say VERSION 0.1.0; stopping", flush=True)
        return 2
    with open("wd_conjunction.py", "wb") as fh:
        fh.write(body)
    print("wd_conjunction.py sha256", hashlib.sha256(body).hexdigest(), len(body), "bytes", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
