# SPDX-License-Identifier: Apache-2.0
# Offline tests of the v6 transport wrapper (MV2, Munim, Inc.; made with AI agents working in his name).
import os
import tempfile
import time
import unittest

import run_transport_v6 as R


def tois(n, start=0):
    return [{"toi": "%d.01" % i, "ra": 10.0 + i * 0.01, "dec": -5.0} for i in range(start, start + n)]


class TestTransportV6(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mv2-toi-v6-test-")
        R.S.update({"t0": time.time(), "cache_dir": os.path.join(self._tmp.name, "cache"), "out_dir": self._tmp.name,
                    "pieces": [], "cone_failed": [], "skipped_budget": [], "cache_hits": 0})
        os.makedirs(R.S["cache_dir"])
        self.sync_sizes = []

    def tearDown(self):
        R.S["t0"] = None
        self._tmp.cleanup()

    def sync_ok_below(self, limit):
        def sync(host, q, tab):
            self.sync_sizes.append(len(tab))
            if len(tab) > limit:
                raise RuntimeError("HTTP 408")
            return [{"toi": t, "period": "1.5"} for t in tab["toi"]]
        return sync

    def test_query_is_explicit(self):
        q = R.T5.explicit_query("TAP_UPLOAD.tois AS t", 5.0 / 3600.0)
        self.assertNotIn("o.*", q)

    def test_split_then_cache(self):
        part = tois(100)
        rows = R.upload_v6(part, size=100, sync=self.sync_ok_below(50), cone=lambda t, r: None, pause=0)
        self.assertEqual(sorted(r["toi"] for r in rows), sorted(t["toi"] for t in part))
        self.assertIn("split", R.S["pieces"][0]["via"])
        n_before = len(self.sync_sizes)
        rows2 = R.upload_v6(part, size=100, sync=self.sync_ok_below(50), cone=lambda t, r: None, pause=0)
        self.assertEqual(len(rows2), 100)
        self.assertEqual(len(self.sync_sizes), n_before + 6)  # whole chunk fails 3 rounds x 2 hosts, halves cached
        self.assertGreaterEqual(R.S["cache_hits"], 2)

    def test_cones_when_small_piece_fails(self):
        part = tois(30)

        def cone(t, r):
            return None if t["toi"] == "3.01" else [{"toi": t["toi"], "period": "2.0"}]
        rows = R.upload_v6(part, size=30, sync=self.sync_ok_below(0), cone=cone, pause=0)
        self.assertEqual(len(rows), 29)
        self.assertEqual(R.S["cone_failed"], ["3.01"])
        self.assertEqual(R.S["pieces"][0]["via"], "cones")
        self.assertFalse([f for f in os.listdir(R.S["cache_dir"]) if f.endswith(".csv")])  # incomplete: not cached

    def test_empty_answer_cached_and_reused(self):
        part = tois(5)
        calls = []

        def sync(host, q, tab):
            calls.append(1)
            return []
        R.upload_v6(part, size=5, sync=sync, cone=lambda t, r: None, pause=0)
        R.upload_v6(part, size=5, sync=sync, cone=lambda t, r: None, pause=0)
        self.assertEqual(len(calls), 1)

    def test_budget(self):
        R.S["t0"] = time.time() - R.BUDGET_S - 10
        rows = R.upload_v6(tois(10), size=5, sync=self.sync_ok_below(100), cone=lambda t, r: None, pause=0)
        self.assertEqual(rows, [])
        self.assertEqual(len(R.S["skipped_budget"]), 10)
        for f in ("toi_dr4_transport_v6.json", "toi_dr4_failed_cones.json", "toi_dr4_skipped_budget.json"):
            self.assertTrue(os.path.exists(os.path.join(self._tmp.name, f)))

    def test_ari_gets_short_timeout(self):
        seen = {}
        saved = R.T5.sync_upload_csv

        def fake(host, q, tab, name="tois", timeout=900):
            seen[host] = timeout
            return []
        R.T5.sync_upload_csv = fake
        try:
            R.sync_v6(R.T5.ARI, "q", None)
            R.sync_v6(R.T5.ESA, "q", None)
        finally:
            R.T5.sync_upload_csv = saved
        self.assertEqual(seen, {R.T5.ARI: 300, R.T5.ESA: 900})


if __name__ == "__main__":
    unittest.main()
