# SPDX-License-Identifier: Apache-2.0
# Offline tests of the v6 epoch cache (MV2, Munim, Inc.; made with AI agents working in his name).
import os
import tempfile
import unittest

import run_transport_v6 as R

GOOD = ("source_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n"
        "1,100.0,5.0,0.5,true\n1,101.0,-5.0,0.5,true\n")
EMPTY = "source_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n"


class TestCacheV6(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mv2-trv-v6-test-")
        R.CACHE.update({"dir": self._tmp.name, "hits": 0, "writes": 0})
        self.calls = []
        self._saved = R._orig

    def tearDown(self):
        R._orig = self._saved
        R.CACHE.update({"dir": None, "hits": 0, "writes": 0})
        self._tmp.cleanup()

    def fake(self, reply):
        def f(sid, url_fmt, tries=3):
            self.calls.append(sid)
            return reply
        R._orig = f

    def test_good_reply_cached_then_served(self):
        self.fake((GOOD, None))
        self.assertEqual(R.fetch_text_cached("42", "u{sid}"), (GOOD, None))
        self.assertEqual(R.fetch_text_cached("42", "u{sid}"), (GOOD, None))
        self.assertEqual(self.calls, ["42"])
        self.assertEqual((R.CACHE["writes"], R.CACHE["hits"]), (1, 1))

    def test_routes_cached_separately(self):
        self.fake((GOOD, None))
        R.fetch_text_cached("42", "a{sid}")
        R.fetch_text_cached("42", "b{sid}")
        self.assertEqual(len(self.calls), 2)

    def test_empty_or_failed_not_cached(self):
        self.fake((EMPTY, None))
        R.fetch_text_cached("7", "u{sid}")
        self.fake((None, "HTTP 503"))
        self.assertEqual(R.fetch_text_cached("7", "u{sid}"), (None, "HTTP 503"))
        self.assertEqual(R.CACHE["writes"], 0)
        self.assertEqual(len(self.calls), 2)

    def test_probe_star_never_cached(self):
        self.fake((GOOD, None))
        R.fetch_text_cached(R.T.PROBE_SID, "u{sid}")
        R.fetch_text_cached(R.T.PROBE_SID, "u{sid}")
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(R.CACHE["writes"], 0)

    def test_patch_installed_and_probe_wait(self):
        self.assertIs(R.T.fetch_text, R.fetch_text_cached)
        self.assertEqual(R.T.probe.__defaults__, (6 * 3600,))

    def test_pick_cache_dir_falls_back_to_out(self):
        d = R.pick_cache_dir(self._tmp.name, candidates=(os.path.join(self._tmp.name, "f", "x"),))
        self.assertTrue(d.startswith(self._tmp.name))
        with tempfile.NamedTemporaryFile(prefix="mv2-trv-v6-file-", delete=False) as fh:
            blocker = fh.name
        try:
            d2 = R.pick_cache_dir(self._tmp.name, candidates=(os.path.join(blocker, "sub"),))
            self.assertEqual(d2, os.path.join(self._tmp.name, "epoch-cache-v6"))
        finally:
            os.remove(blocker)


if __name__ == "__main__":
    unittest.main()
