# Copyright 2026 Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made by AI agents working for MV2 of Munim, Inc.; not yet checked by a human expert.
"""Tests for dr4_names 0.1.0. Every expected string was written out by hand."""
import gzip
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
import urllib.request

import dr4_names as dn

BOTH = (("nss_solution_type", "solution_type"), ("goodness_of_fit", "gof"))
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"


class FakeResp(io.BytesIO):
    def geturl(self):
        return TAP


class TestDetect(unittest.TestCase):
    def test_draft_names(self):
        self.assertEqual(dn.detect({"solution_type", "gof", "period"}), BOTH)

    def test_dr3_names(self):
        self.assertEqual(dn.detect({"nss_solution_type", "goodness_of_fit"}), ())

    def test_mixed(self):
        self.assertEqual(dn.detect({"solution_type", "goodness_of_fit"}),
                         (("nss_solution_type", "solution_type"),))

    def test_empty_or_none(self):
        self.assertEqual(dn.detect(set()), ())
        self.assertEqual(dn.detect(None), ())

    def test_case(self):
        self.assertEqual(dn.detect({"SOLUTION_TYPE"}), (("nss_solution_type", "solution_type"),))


class TestRewrite(unittest.TestCase):
    def test_g8_orbit_query(self):
        q = ("SELECT o.source_id, o.nss_solution_type, o.period FROM gaiadr4.nss_two_body_orbit AS o "
             "WHERE o.nss_solution_type LIKE 'SB2%'")
        want = ("SELECT o.source_id, o.solution_type AS nss_solution_type, o.period FROM "
                "gaiadr4.nss_two_body_orbit AS o WHERE o.solution_type LIKE 'SB2%'")
        self.assertEqual(dn.rewrite(q, BOTH), (want, 2))

    def test_literal_untouched(self):
        q = ("SELECT source_id FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (1,2) "
             "AND nss_solution_type LIKE '%nss_solution_type%'")
        want = ("SELECT source_id FROM gaiadr4.nss_two_body_orbit WHERE source_id IN (1,2) "
                "AND solution_type LIKE '%nss_solution_type%'")
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_already_aliased(self):
        q = "SELECT n.solution_type AS nss_solution_type, n.gof AS goodness_of_fit FROM gaiadr4.nss_two_body_orbit AS n"
        self.assertEqual(dn.rewrite(q, BOTH), (q, 0))

    def test_no_renames(self):
        q = "SELECT o.nss_solution_type FROM gaiadr3.nss_two_body_orbit AS o"
        self.assertEqual(dn.rewrite(q, ()), (q, 0))

    def test_gof(self):
        q = "SELECT n.source_id, n.goodness_of_fit FROM gaiadr4.nss_two_body_orbit AS n"
        want = "SELECT n.source_id, n.gof AS goodness_of_fit FROM gaiadr4.nss_two_body_orbit AS n"
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_upper_case(self):
        q = "SELECT N.NSS_SOLUTION_TYPE FROM gaiadr4.nss_two_body_orbit AS N"
        want = "SELECT N.solution_type AS nss_solution_type FROM gaiadr4.nss_two_body_orbit AS N"
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_subquery_where(self):
        q = ("SELECT source_id FROM gaiadr4.gaia_source WHERE source_id IN (SELECT o.source_id FROM "
             "gaiadr4.nss_two_body_orbit AS o WHERE o.nss_solution_type = 'SB1')")
        want = ("SELECT source_id FROM gaiadr4.gaia_source WHERE source_id IN (SELECT o.source_id FROM "
                "gaiadr4.nss_two_body_orbit AS o WHERE o.solution_type = 'SB1')")
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_comment_kept(self):
        q = "SELECT o.nss_solution_type FROM gaiadr4.nss_two_body_orbit AS o /*CHUNK:o.nss_solution_type*/"
        want = ("SELECT o.solution_type AS nss_solution_type FROM gaiadr4.nss_two_body_orbit AS o "
                "/*CHUNK:o.nss_solution_type*/")
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_explicit_and_implicit_alias(self):
        q = "SELECT o.nss_solution_type AS t, o.goodness_of_fit g FROM gaiadr4.nss_two_body_orbit AS o"
        want = "SELECT o.solution_type AS t, o.gof g FROM gaiadr4.nss_two_body_orbit AS o"
        self.assertEqual(dn.rewrite(q, BOTH), (want, 2))

    def test_function_in_select(self):
        q = "SELECT COUNT(o.nss_solution_type) FROM gaiadr4.nss_two_body_orbit AS o"
        want = "SELECT COUNT(o.solution_type) FROM gaiadr4.nss_two_body_orbit AS o"
        self.assertEqual(dn.rewrite(q, BOTH), (want, 1))

    def test_touches_nss(self):
        self.assertTrue(dn.touches_nss("SELECT * FROM gaiadr4.nss_two_body_orbit_supp AS s"))
        self.assertTrue(dn.touches_nss("FROM gaiadr4.NSS_TWO_BODY_ORBIT"))
        self.assertFalse(dn.touches_nss("SELECT * FROM gaiadr4.rvs_two_body_orbit"))
        self.assertFalse(dn.touches_nss("SELECT * FROM gaiadr4.nss_two_body_orbits"))


class TestAugment(unittest.TestCase):
    def test_table_name_column(self):
        t = ("table_name,column_name\ngaiadr4.nss_two_body_orbit,source_id\n"
             "gaiadr4.nss_two_body_orbit,solution_type\ngaiadr4.gaia_source,solution_type\n")
        want = t + "gaiadr4.nss_two_body_orbit,nss_solution_type\n"
        self.assertEqual(dn.augment_schema_csv(t, BOTH), (want, 1))

    def test_query_table(self):
        t = "column_name,unit,description\nsolution_type,,NSS model adopted\ngof,,goodness of fit\n"
        want = t + "nss_solution_type,,NSS model adopted\ngoodness_of_fit,,goodness of fit\n"
        self.assertEqual(dn.augment_schema_csv(t, BOTH, "gaiadr4.nss_two_body_orbit"), (want, 2))

    def test_other_table_untouched(self):
        t = "column_name,unit,description\nsolution_type,,x\n"
        self.assertEqual(dn.augment_schema_csv(t, BOTH, "gaiadr4.gaia_source"), (t, 0))

    def test_old_name_already_there(self):
        t = ("table_name,column_name\ngaiadr4.nss_two_body_orbit,nss_solution_type\n"
             "gaiadr4.nss_two_body_orbit,solution_type\n")
        self.assertEqual(dn.augment_schema_csv(t, BOTH), (t, 0))

    def test_not_column_listing(self):
        t = "source_id,period\n1,2.5\n"
        self.assertEqual(dn.augment_schema_csv(t, BOTH, "gaiadr4.nss_two_body_orbit"), (t, 0))


def _body(q):
    return urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv",
                                   "QUERY": q}).encode()


class TestShim(unittest.TestCase):
    def setUp(self):
        self.calls = []

        def fake(req, *a, **kw):
            self.calls.append((req, a, kw))
            if isinstance(req, str):
                return FakeResp(b"abc")
            q = dict(urllib.parse.parse_qsl(req.data.decode()))["QUERY"] if req.data else ""
            if "tap_schema" in q:
                return FakeResp(self.schema_reply)
            return FakeResp(b"source_id,nss_solution_type\n1,SB2\n")
        self.schema_reply = b"table_name,column_name\ngaiadr4.nss_two_body_orbit,solution_type\n"
        self.fake = fake

    def sent_query(self):
        return dict(urllib.parse.parse_qsl(self.calls[-1][0].data.decode()))

    def test_orbit_query_rewritten(self):
        sh = dn.Shim(BOTH, self.fake)
        q = "SELECT o.source_id, o.nss_solution_type FROM gaiadr4.nss_two_body_orbit AS o"
        req = urllib.request.Request(TAP, data=_body(q), headers={"User-Agent": "t"}, method="POST")
        with sh.urlopen(req, timeout=5) as r:
            self.assertEqual(r.read(), b"source_id,nss_solution_type\n1,SB2\n")
        p = self.sent_query()
        self.assertEqual(p["QUERY"], "SELECT o.source_id, o.solution_type AS nss_solution_type "
                                     "FROM gaiadr4.nss_two_body_orbit AS o")
        self.assertEqual(p["FORMAT"], "csv")
        self.assertEqual(p["REQUEST"], "doQuery")
        self.assertEqual(self.calls[-1][0].get_header("User-agent"), "t")
        self.assertEqual(self.calls[-1][0].get_method(), "POST")
        self.assertEqual(self.calls[-1][2], {"timeout": 5})
        self.assertEqual(sh.log, {"tap_queries": 1, "rewritten": 1, "schema_rows_added": 0})

    def test_schema_reply_augmented(self):
        sh = dn.Shim(BOTH, self.fake)
        q = ("SELECT table_name, column_name FROM tap_schema.columns WHERE table_name IN "
             "('gaiadr4.nss_two_body_orbit')")
        req = urllib.request.Request(TAP, data=_body(q), method="POST")
        with sh.urlopen(req, timeout=5) as r:
            got = r.read()
            self.assertEqual(r.geturl(), TAP)
        self.assertEqual(got, b"table_name,column_name\ngaiadr4.nss_two_body_orbit,solution_type\n"
                              b"gaiadr4.nss_two_body_orbit,nss_solution_type\n")
        self.assertEqual(self.sent_query()["QUERY"], q)
        self.assertEqual(sh.log["schema_rows_added"], 1)

    def test_schema_reply_gzip(self):
        self.schema_reply = gzip.compress(
            b"column_name,unit,description\nsolution_type,,m\n")
        sh = dn.Shim(BOTH, self.fake)
        q = "SELECT column_name, unit, description FROM tap_schema.columns WHERE table_name = 'gaiadr4.nss_two_body_orbit'"
        got = sh.urlopen(urllib.request.Request(TAP, data=_body(q))).read()
        self.assertEqual(got, b"column_name,unit,description\nsolution_type,,m\nnss_solution_type,,m\n")

    def test_other_tables_and_urls_pass(self):
        sh = dn.Shim(BOTH, self.fake)
        q = "SELECT source_id FROM gaiadr4.gaia_source WHERE nss_solution_type = 1"
        sh.urlopen(urllib.request.Request(TAP, data=_body(q)))
        self.assertEqual(self.sent_query()["QUERY"], q)
        url = "https://gea.esac.esa.int/data-server/data?ID=1&QUERY=nss_two_body_orbit"
        self.assertEqual(sh.urlopen(url).read(), b"abc")
        self.assertEqual(self.calls[-1][0], url)
        self.assertEqual(sh.log["rewritten"], 0)

    def test_get_query_rewritten(self):
        sh = dn.Shim(BOTH, self.fake)
        q = "SELECT nss_solution_type FROM gaiadr4.nss_two_body_orbit"
        url = TAP + "?" + urllib.parse.urlencode({"LANG": "ADQL", "QUERY": q})
        sh.urlopen(url)
        sent = urllib.parse.parse_qs(urllib.parse.urlsplit(self.calls[-1][0]).query)
        self.assertEqual(sent["QUERY"], ["SELECT solution_type AS nss_solution_type FROM gaiadr4.nss_two_body_orbit"])
        self.assertEqual(sent["LANG"], ["ADQL"])

    def test_install_noop_without_renames(self):
        before = urllib.request.urlopen
        sh = dn.install((), self.fake)
        self.assertIs(urllib.request.urlopen, before)
        self.assertEqual(sh.renames, ())

    def test_probe(self):
        self.schema_reply = (b"table_name,column_name\ngaiadr4.nss_two_body_orbit,solution_type\n"
                             b"gaiadr4.nss_two_body_orbit,GOF\n")
        self.assertEqual(dn.probe(TAP, "gaiadr4", self.fake), {"solution_type", "gof"})
        self.assertIn("table_name = 'gaiadr4.nss_two_body_orbit'", self.sent_query()["QUERY"])

        def boom(*a, **kw):
            raise OSError("offline")
        self.assertIsNone(dn.probe(TAP, "gaiadr4", boom))


class TestMain(unittest.TestCase):
    def setUp(self):
        self.orig = urllib.request.urlopen
        self.argv, self.path = list(sys.argv), list(sys.path)
        self.tmp = tempfile.mkdtemp()
        self.script = os.path.join(self.tmp, "child.py")
        with open(self.script, "w") as fh:
            fh.write("import sys, urllib.request\n"
                     "open(sys.argv[1], 'w').write(type(urllib.request.urlopen).__name__ + ' ' + sys.argv[2])\n"
                     "sys.exit(3)\n")
        self.out = os.path.join(self.tmp, "child_out.txt")
        self.rep = os.path.join(self.tmp, "rep", "dr4_names.json")

    def tearDown(self):
        urllib.request.urlopen = self.orig
        sys.argv[:] = self.argv
        sys.path[:] = self.path

    def run_main(self, cols):
        cf = os.path.join(self.tmp, "cols.txt")
        with open(cf, "w") as fh:
            fh.write(cols)
        with self.assertRaises(SystemExit) as cm:
            dn.main(["--columns-file", cf, "--report", self.rep, "--", self.script, self.out, "x"])
        self.assertEqual(cm.exception.code, 3)
        with open(self.out) as fh:
            child = fh.read()
        with open(self.rep) as fh:
            rep = json.load(fh)
        return child, rep

    def test_dr4_names_patch(self):
        child, rep = self.run_main("source_id\nsolution_type\ngof\n")
        self.assertEqual(child, "method x")
        self.assertEqual(rep["renames"], [["nss_solution_type", "solution_type"], ["goodness_of_fit", "gof"]])
        self.assertEqual(rep["status"], "columns_file")
        self.assertEqual(rep["n_columns"], 3)

    def test_dr3_names_untouched(self):
        child, rep = self.run_main("source_id\nnss_solution_type\n")
        self.assertEqual(child, "function x")
        self.assertEqual(rep["renames"], [])

    def test_usage_without_separator(self):
        self.assertEqual(dn.main(["--schema", "gaiadr4"]), 2)


if __name__ == "__main__":
    unittest.main()
