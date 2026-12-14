# run_with_dumps.py - run a frozen script UNCHANGED, writing a Python stack dump every 30 minutes.
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name.
"""Usage (from the frozen run/ folder):
    python -u <path>/run_with_dumps.py <dump file> <script.py> [script args ...]
The frozen script is executed with runpy exactly as `python script.py args` would run it; nothing in it is changed.
The dumps show where the process is if it stalls (the 12-13 Dec 2026 run sat silent for 24 hours at 2,000 of 2,373)."""
import faulthandler
import os
import runpy
import sys


def main():
    dump_path, script, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    fh = open(dump_path, "a", encoding="utf-8")
    faulthandler.enable(file=fh)
    faulthandler.dump_traceback_later(1800, repeat=True, file=fh)
    sys.argv = [script] + args
    sys.path[0] = os.path.dirname(os.path.abspath(script))   # as `python script.py` would set it
    try:
        runpy.run_path(script, run_name="__main__")
    finally:
        faulthandler.cancel_dump_traceback_later()
        fh.close()


if __name__ == "__main__":
    main()
