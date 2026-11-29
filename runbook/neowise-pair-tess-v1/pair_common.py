# SPDX-License-Identifier: Apache-2.0
"""pair_common 0.1.0 - frozen NEOWISE ephemerides and shared helpers for the TESS and ASAS-SN tests of
TYC 3384-347-1 and TYC 1316-1554-1 (findings/2026-11-29-neowise-pair-prereg.md, amendment 1).

gaia-orbit-transits, MV2 of Munim, Inc. Made with AI agents working in his name. Apache-2.0. Stdlib only.
"""
import math

VERSION = "0.1.0"
GAIA_TIME_MINUS_BTJD = 1802.5   # Gaia time (BJD - 2455197.5) = BTJD + 1802.5

# Frozen from NEOWISE W1 only (findings/2026-11-29-sb1-flags-neowise-graded.md + the prereg derivation).
# gaia_*: Gaia DR3 nss_two_body_orbit conjunctions (reported only).
STARS = {
    "TYC 3384-347-1": {
        "source_id": "968093290740779008", "tic": 470962307,
        "ra": 96.98320342909, "dec": 49.95867186056, "vmag": 11.54,
        "P": 4.000757, "T0": 389.4197, "sec": 0.5007,
        "hw": 0.035, "core": 0.015,
        "gaia_P": 4.00116087, "gaia_T0": 389.4465, "gaia_sec": 0.4797,
    },
    "TYC 1316-1554-1": {
        "source_id": "3350075697770930304", "tic": 247947719,
        "ra": 88.14925068268, "dec": 17.68858536923, "vmag": 10.96,
        "P": 1.6261734, "T0": 387.9711, "sec": 0.488,
        "hw": 0.060, "core": 0.020,
        "gaia_P": 1.62628433, "gaia_T0": 387.9941, "gaia_sec": 0.4558,
    },
}

TESS_PERIOD_TOL = 0.001
TESS_T2_TOL = 0.03
FAINT_MIN = 0.04
FAINT_SIGMA = 3.0
P_CONFIRM = 1e-3
MIN_NIGHTS = 3
MIN_BAND_POINTS = 20
MIN_CAMERA_POINTS = 20
CORE_MIN_POINTS = 10
CORE_MIN_DEPTH = 0.02


def phase(t, T0, P):
    """Phase of time t on (T0, P), wrapped to (-0.5, 0.5]."""
    x = ((t - T0) / P) % 1.0
    if x > 0.5:
        x -= 1.0
    return x


def cdist(a, b):
    """Circular distance between two phases (0 <= d <= 0.5)."""
    d = (a - b) % 1.0
    return min(d, 1.0 - d)


def in_window(f, star):
    return cdist(f, 0.0) <= star["hw"] or cdist(f, star["sec"]) <= star["hw"]


def union_width(star):
    """Fraction of the orbit inside the two windows (they never overlap here)."""
    return min(1.0, 4.0 * star["hw"])


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return float("nan")
    m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])


def mad_sigma(xs):
    m = median(xs)
    return 1.4826 * median([abs(x - m) for x in xs])


def binom_sf(k, n, p):
    """P(K >= k) for K ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return min(1.0, sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1)))
