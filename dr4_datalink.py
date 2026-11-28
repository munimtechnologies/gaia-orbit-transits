# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name.
"""dr4_datalink: adapt the frozen Gaia DR4 epoch-photometry fetchers to the ESA archive's DataLink
as it stands since the archive release of 14 October 2026.

Why (checked 28 Nov 2026):
- ESA news, 14 Oct 2026 (cosmos.esa.int/web/gaia/news): two breaking changes; the DataLink data
  structures "formerly known as RAW and INDIVIDUAL" are now DATAMODEL_GAIA and DATAMODEL_STANDARD.
- ESA programmatic-access page: DATA_STRUCTURE = DATAMODEL_STANDARD | DATAMODEL_GAIA (default
  DATAMODEL_STANDARD, one source per file); FORMAT = VOTABLE | VOTABLE_PLAIN | FITS | CSV | ECSV;
  at most 5,000 sources per DataLink call.
- Gaia DR4 data model (pre-release draft, section 11.1 epoch_photometry): the DATAMODEL_GAIA
  serialisation is one row per field-of-view transit with g_obs_time (BJD TCB - 2455197.5),
  g_flux, g_flux_error, g_mag, g_n_obs, ... There is no g_transit_time array and no
  variability_flag_g_reject column in it.

sb2_ecl_dr4 0.1.0 (af65d7b) tries DATA_STRUCTURE=INDIVIDUAL first and two guesses with
RETRIEVAL_LEVEL=RAW, and its parser does not know g_obs_time. Its control-star check (V1229 Tau,
>= 20 epochs over >= 1500 d) would stop it rather than let it run on empty data, so the risk was
a failed release-day job, not a wrong result.

Usage on DR4 day (before main() runs):
    import sb2_ecl_dr4, dr4_datalink
    dr4_datalink.install(sb2_ecl_dr4)

install() prepends the renamed-structure templates (the old ones stay as the last fallbacks)
and wraps parse_epoch_csv so that, only when the original parser returns no epochs, a
DATAMODEL_GAIA file (g_obs_time / g_mag rows) is read instead. Times are passed through
unchanged: g_obs_time has the same origin as DR3's g_transit_time (BJD TCB - 2455197.5), so
BTJD = time - 1802.5 still holds. Stdlib only.
"""
import csv
import io
import math

VERSION = "0.1.0"

_BASE = "https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY"

NEW_TEMPLATES = (
    _BASE + "&ID={sid}&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD&VALID_DATA=false",
    _BASE + "&ID=Gaia%20DR4%20{sid}&FORMAT=CSV&DATA_STRUCTURE=DATAMODEL_STANDARD&VALID_DATA=false",
    _BASE + "&ID={sid}&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_GAIA&VALID_DATA=false",
)

RENAMES = {"INDIVIDUAL": "DATAMODEL_STANDARD", "RAW": "DATAMODEL_GAIA"}


def translate(url):
    """Rewrite one DataLink URL (or URL template) to the post-14-Oct-2026 names.

    DATA_STRUCTURE=INDIVIDUAL -> DATAMODEL_STANDARD, DATA_STRUCTURE=RAW -> DATAMODEL_GAIA, and the
    non-ESA guess RETRIEVAL_LEVEL=RAW -> DATA_STRUCTURE=DATAMODEL_GAIA (dropped if a DATA_STRUCTURE
    is already given). Plain string work, so '{sid}' placeholders and %20 survive untouched."""
    if "?" not in url:
        return url
    head, query = url.split("?", 1)
    parts = query.split("&")
    has_ds = any(p.upper().startswith("DATA_STRUCTURE=") for p in parts)
    out = []
    for p in parts:
        key, _, val = p.partition("=")
        ku = key.upper()
        if ku == "DATA_STRUCTURE":
            out.append(key + "=" + RENAMES.get(val.upper(), val))
        elif ku == "RETRIEVAL_LEVEL":
            if not has_ds:
                out.append("DATA_STRUCTURE=" + RENAMES.get(val.upper(), "DATAMODEL_GAIA"))
                has_ds = True
        else:
            out.append(p)
    return head + "?" + "&".join(out)


def merged_templates(old):
    """NEW_TEMPLATES, then each old template translated, then the old ones verbatim; no repeats."""
    seen, out = set(), []
    for t in list(NEW_TEMPLATES) + [translate(t) for t in old] + list(old):
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def _num(s):
    try:
        v = float(str(s).strip())
    except (TypeError, ValueError):
        return float("nan")
    return v


def parse_dr4_gaia_csv(text):
    """DATAMODEL_GAIA epoch photometry (one row per FoV transit) -> list of (time, g_mag, rejected).

    Rows without a finite g_obs_time or g_mag are skipped. A transit counts as rejected when
    g_n_obs is 0 (all AF fluxes discarded by Gaia) or g_flux is given but not finite and positive.
    This file format carries no variability-pipeline rejection flag."""
    rows = list(csv.DictReader(io.StringIO(text or "")))
    if not rows:
        return []
    keys = {k.strip().lower(): k for k in rows[0].keys() if k is not None}
    if "g_obs_time" not in keys or "g_mag" not in keys:
        return []
    kt, km = keys["g_obs_time"], keys["g_mag"]
    kn, kf = keys.get("g_n_obs"), keys.get("g_flux")
    out = []
    for r in rows:
        t, m = _num(r.get(kt)), _num(r.get(km))
        if not (math.isfinite(t) and math.isfinite(m)):
            continue
        rej = False
        if kn is not None:
            n = _num(r.get(kn))
            if math.isfinite(n) and n == 0:
                rej = True
        if kf is not None and str(r.get(kf) or "").strip() != "":
            f = _num(r.get(kf))
            if not (math.isfinite(f) and f > 0):
                rej = True
        out.append((t, m, rej))
    return out


def install(module):
    """Patch a fetcher module in place (idempotent). Returns the module."""
    if getattr(module, "_dr4_datalink_installed", False):
        return module
    if hasattr(module, "DATALINK_TEMPLATES"):
        module.DATALINK_TEMPLATES = tuple(merged_templates(tuple(module.DATALINK_TEMPLATES)))
    if hasattr(module, "parse_epoch_csv"):
        orig = module.parse_epoch_csv

        def parse_epoch_csv(text, *a, **kw):
            out = orig(text, *a, **kw)
            if out:
                return out
            return parse_dr4_gaia_csv(text)

        parse_epoch_csv.__wrapped__ = orig
        module.parse_epoch_csv = parse_epoch_csv
    module._dr4_datalink_installed = True
    module.DR4_DATALINK_VERSION = VERSION
    return module
