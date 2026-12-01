#!/usr/bin/env python3
# Copyright 2026 Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made by AI agents working for MV2 of Munim, Inc.; not yet checked by a human expert.
"""dr4_names 0.1.0 - run a frozen DR3-era script against Gaia DR4 when only column NAMES changed.

Why: ESA's Gaia DR4 draft data model (2026-06-26, section 10.8) calls the model column of
nss_two_body_orbit `solution_type` and its goodness of fit `gof`; Gaia DR3 called them
`nss_solution_type` and `goodness_of_fit`. Frozen scripts sb2_ecl_dr4 0.1.0 (g8),
dr4_sb1_reality 0.1.1 (a1) and dr4_fetch 0.2.0 require `nss_solution_type` and would stop with
exit 4 (schema gate) on release day if the final archive keeps the draft names.

What it does, and nothing more:
  1. Asks the archive's TAP_SCHEMA which columns <schema>.nss_two_body_orbit really has.
  2. A rename is ACTIVE only if the DR3 name is absent AND the DR4 name is present.
     No active rename -> urllib is not touched at all (identical behaviour to before).
  3. With active renames it wraps urllib.request.urlopen for TAP requests only:
       - ADQL that reads nss_two_body_orbit(_supp): DR3 names become DR4 names; in a SELECT list
         the column keeps its DR3 name through "AS", so result headers are unchanged;
       - TAP_SCHEMA answers (CSV) for nss_two_body_orbit(_supp) get one extra row with the DR3
         name next to each renamed DR4 column, so the scripts' own schema gates pass.
  4. Runs the script unchanged (runpy, __main__), with its own arguments and exit code.
No detection rule, threshold, sample cut or grade is changed. corr_vec is deliberately NOT
aliased to DR4 `correlations`: the element order differs (dr4_rows.py converts it properly).

Usage:  python dr4_names.py [--schema gaiadr4] [--tap-url URL] [--columns-file F]
                            [--report /out/dr4_names.json] -- script.py [script args...]
Stdlib only.
"""
import argparse
import csv
import gzip
import io
import json
import os
import re
import runpy
import sys
import urllib.parse
import urllib.request

VERSION = "0.1.0"
RENAMES = (("nss_solution_type", "solution_type"), ("goodness_of_fit", "gof"))
NSS_TABLES = ("nss_two_body_orbit", "nss_two_body_orbit_supp")
TAP_SYNC = "https://gea.esac.esa.int/tap-server/tap/sync"
UA = "gaia-orbit-transits/dr4_names (MV2, Munim, Inc.; open research)"

TOKEN = re.compile(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|/\*.*?\*/|--[^\n]*|"
                   r"[A-Za-z_][A-Za-z0-9_]*|\S", re.S)
NSS_REF = re.compile(r"\bnss_two_body_orbit(?:_supp)?\b", re.I)
SCHEMA_REF = re.compile(r"\btap_schema\s*\.", re.I)
QUERY_TABLE = re.compile(r"table_name\s*=\s*'([^']+)'", re.I)
ALIAS_OK_AFTER = (",", "from", "")


def detect(columns):
    """columns: names present in nss_two_body_orbit -> tuple of active (old, new) renames."""
    have = {str(c).strip().lower() for c in (columns or ())}
    return tuple((o, n) for o, n in RENAMES if o not in have and n in have)


def touches_nss(adql):
    return bool(NSS_REF.search(adql or ""))


def rewrite(adql, renames):
    """Return (adql', n_changes). DR3 column names -> DR4 names outside literals and comments."""
    ren = {o.lower(): n for o, n in renames or ()}
    if not ren or not adql:
        return adql, 0
    toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN.finditer(adql)]
    out, pos, n = [], 0, 0
    depth, in_select = 0, {0: False}
    for i, (s, e, t) in enumerate(toks):
        low = t.lower()
        if t == "(":
            depth += 1
            in_select[depth] = False
            continue
        if t == ")":
            in_select.pop(depth, None)
            depth = max(0, depth - 1)
            continue
        if low == "select":
            in_select[depth] = True
            continue
        if low == "from":
            in_select[depth] = False
            continue
        if low not in ren:
            continue
        prev = toks[i - 1][2].lower() if i > 0 else ""
        nxt = toks[i + 1][2].lower() if i + 1 < len(toks) else ""
        if prev == "as" or nxt == ".":
            continue
        rep = ren[low]
        if in_select.get(depth) and nxt in ALIAS_OK_AFTER:
            rep = rep + " AS " + low
        out.append(adql[pos:s])
        out.append(rep)
        pos = e
        n += 1
    out.append(adql[pos:])
    return "".join(out), n


def _bare(table):
    return str(table or "").strip().strip('"').split(".")[-1].lower()


def _text(raw):
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return raw.decode("utf-8", "replace")


def augment_schema_csv(text, renames, query_table=""):
    """Add a DR3-name row beside each renamed DR4 column of nss_two_body_orbit(_supp)."""
    if not renames or not text:
        return text, 0
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return text, 0
    head = [h.strip().lower() for h in rows[0]]
    if "column_name" not in head:
        return text, 0
    ci = head.index("column_name")
    ti = head.index("table_name") if "table_name" in head else None
    new_to_old = {nw.lower(): o for o, nw in renames}

    def tab(r):
        return _bare(r[ti]) if ti is not None and len(r) > ti else _bare(query_table)

    have = {(tab(r), r[ci].strip().lower()) for r in rows[1:] if len(r) > ci}
    extra = []
    for r in rows[1:]:
        if len(r) <= ci:
            continue
        t, c = tab(r), r[ci].strip().lower()
        if t in NSS_TABLES and c in new_to_old and (t, new_to_old[c]) not in have:
            r2 = list(r)
            r2[ci] = new_to_old[c]
            extra.append(r2)
            have.add((t, new_to_old[c]))
    if not extra:
        return text, 0
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows + extra)
    return buf.getvalue(), len(extra)


class _Resp(io.BytesIO):
    """Stand-in for an urlopen response whose body we already read."""

    def __init__(self, raw, orig):
        super().__init__(raw)
        self.status = getattr(orig, "status", 200)
        self.code = getattr(orig, "code", self.status)
        self.headers = getattr(orig, "headers", {})
        try:
            self._url = orig.geturl()
        except Exception:
            self._url = getattr(orig, "url", "")
        try:
            orig.close()
        except Exception:
            pass

    def geturl(self):
        return self._url

    def getcode(self):
        return self.code

    def info(self):
        return self.headers


class Shim:
    def __init__(self, renames, orig_urlopen):
        self.renames = tuple(renames)
        self.orig = orig_urlopen
        self.log = {"tap_queries": 0, "rewritten": 0, "schema_rows_added": 0}

    def _call(self, url, data, a, kw):
        return self.orig(url, data, *a, **kw) if data is not None else self.orig(url, *a, **kw)

    def urlopen(self, url, data=None, *a, **kw):
        is_req = isinstance(url, urllib.request.Request)
        full = url.full_url if is_req else str(url)
        body = data if data is not None else (url.data if is_req else None)
        parts = urllib.parse.urlsplit(full)
        if not self.renames or "/tap" not in parts.path.lower():
            return self._call(url, data, a, kw)
        if body is not None:
            if not isinstance(body, (bytes, bytearray)):
                return self._call(url, data, a, kw)
            params = urllib.parse.parse_qsl(bytes(body).decode("utf-8", "replace"),
                                            keep_blank_values=True)
        else:
            params = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        qi = [i for i, (k, _) in enumerate(params) if k.upper() == "QUERY"]
        if not qi:
            return self._call(url, data, a, kw)
        self.log["tap_queries"] += 1
        q = params[qi[0]][1]
        if SCHEMA_REF.search(q):
            resp = self._call(url, data, a, kw)
            raw = resp.read()
            m = QUERY_TABLE.search(q)
            try:
                new, k = augment_schema_csv(_text(raw), self.renames, m.group(1) if m else "")
            except Exception:
                new, k = None, 0
            if k:
                self.log["schema_rows_added"] += k
                return _Resp(new.encode("utf-8"), resp)
            return _Resp(raw, resp)
        if not touches_nss(q):
            return self._call(url, data, a, kw)
        nq, k = rewrite(q, self.renames)
        if not k:
            return self._call(url, data, a, kw)
        self.log["rewritten"] += 1
        params[qi[0]] = (params[qi[0]][0], nq)
        enc = urllib.parse.urlencode(params)
        if body is not None:
            newbody = enc.encode("utf-8")
            if is_req:
                req = urllib.request.Request(full, data=newbody, headers=dict(url.header_items()),
                                             method=url.get_method())
                return self.orig(req, *a, **kw)
            return self.orig(full, newbody, *a, **kw)
        newurl = urllib.parse.urlunsplit(parts._replace(query=enc))
        if is_req:
            req = urllib.request.Request(newurl, headers=dict(url.header_items()),
                                         method=url.get_method())
            return self.orig(req, *a, **kw)
        return self.orig(newurl, *a, **kw)


def install(renames, orig=None):
    """Patch urllib.request.urlopen only when there is at least one active rename."""
    shim = Shim(renames, orig or urllib.request.urlopen)
    if shim.renames:
        urllib.request.urlopen = shim.urlopen
    return shim


def probe(tap_url, schema, orig, timeout=60):
    """Column names of <schema>.nss_two_body_orbit from TAP_SCHEMA, or None if unreachable."""
    q = ("SELECT table_name, column_name FROM tap_schema.columns WHERE table_name = '%s.%s'"
         % (schema, NSS_TABLES[0]))
    body = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
                                   "QUERY": q}).encode()
    try:
        req = urllib.request.Request(tap_url, data=body, headers={"User-Agent": UA}, method="POST")
        with orig(req, timeout=timeout) as r:
            text = _text(r.read())
        return {str(row.get("column_name", "")).strip().lower()
                for row in csv.DictReader(io.StringIO(text)) if row.get("column_name")}
    except Exception as exc:  # network, HTTP, archive offline
        print("dr4_names: probe failed: %r" % (exc,), file=sys.stderr)
        return None


def read_columns_file(path):
    with open(path, encoding="utf-8") as fh:
        return {ln.strip().split(",")[0].lower() for ln in fh if ln.strip()}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        print(__doc__)
        return 2
    k = argv.index("--")
    opts, rest = argv[:k], argv[k + 1:]
    ap = argparse.ArgumentParser(prog="dr4_names")
    ap.add_argument("--schema", default="gaiadr4")
    ap.add_argument("--tap-url", default=TAP_SYNC)
    ap.add_argument("--columns-file", default="")
    ap.add_argument("--report", default="")
    a = ap.parse_args(opts)
    if not rest:
        print("dr4_names: no script given after --")
        return 2
    orig = urllib.request.urlopen
    if a.columns_file:
        cols, status = read_columns_file(a.columns_file), "columns_file"
    else:
        cols = probe(a.tap_url, a.schema, orig)
        status = "probe_ok" if cols is not None else "probe_failed"
    renames = detect(cols or set())
    shim = install(renames, orig)
    print("dr4_names %s: %s, %d columns seen, active renames %s"
          % (VERSION, status, len(cols or ()), list(renames) or "none (urllib untouched)"))

    def _report():
        if not a.report:
            return
        d = os.path.dirname(a.report)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as fh:
            json.dump({"version": VERSION, "schema": a.schema, "status": status,
                       "n_columns": len(cols or ()), "renames": [list(r) for r in renames],
                       "script": rest[0], "log": shim.log}, fh, indent=1)

    script = rest[0]
    sys.argv = list(rest)
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    try:
        runpy.run_path(script, run_name="__main__")
    finally:                      # also on the script's own sys.exit(code)
        _report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
