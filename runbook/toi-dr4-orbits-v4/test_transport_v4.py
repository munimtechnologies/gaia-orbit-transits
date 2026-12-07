# SPDX-License-Identifier: Apache-2.0
# Tests for run_transport_v4.py with no network (MV2, Munim, Inc.; made with AI agents in his name).
import os
import tempfile
import unittest
from unittest import mock

import toi_dr4_orbits as F
import run_transport_v4 as W


class TestV4(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="toi-v4-test-")
        self.addCleanup(self.tmp.cleanup)
        W.STATE.update({"upload_chunks": [], "cone_failed": [], "cone_host_ok": {}, "out_dir": self.tmp.name})

    def test_cone_failure_recorded_and_host_alternates(self):
        calls = []

        def boom(url, timeout=300):
            calls.append(url.split("/sync?")[0])
            raise OSError("HTTP Error 503")
        with mock.patch.object(F, "http_get", boom), mock.patch.object(W.time, "sleep", lambda s: None):
            rows = W.cones_v4([{"toi": "101.01", "ra": 10.0, "dec": -5.0}])
        self.assertEqual(rows, [])
        self.assertEqual(W.STATE["cone_failed"], ["101.01"])
        self.assertEqual(len(calls), 6)
        self.assertEqual(set(calls), {W.ARI, W.ESA})
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "toi_dr4_failed_cones.json")))

    def test_cone_second_host_succeeds(self):
        n = {"i": 0}

        def flaky(url, timeout=300):
            n["i"] += 1
            if url.startswith(W.ARI):
                raise OSError("HTTP Error 503")
            return "toi,g_mag,source_id\n101.01,11.2,123\n"
        with mock.patch.object(F, "http_get", flaky), mock.patch.object(W.time, "sleep", lambda s: None):
            rows = W.cones_v4([{"toi": "101.01", "ra": 10.0, "dec": -5.0}, {"toi": "x", "ra": None, "dec": None}])
        self.assertEqual(len(rows), 1)
        self.assertEqual(W.STATE["cone_failed"], [])
        self.assertEqual(W.STATE["cone_host_ok"], {W.ESA: 1})

    def test_frozen_query_text_used(self):
        self.assertIn("TAP_UPLOAD.tois", F.GAIA_SELECT.format(src="TAP_UPLOAD.tois AS t", r=0.001))


if __name__ == "__main__":
    unittest.main()
