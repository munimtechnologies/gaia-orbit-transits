# SPDX-License-Identifier: Apache-2.0
# Offline tests of the v5 transport wrapper (MV2, Munim, Inc.; made with AI agents working in his name).
import os
import tempfile
import unittest

import run_transport_v5 as T


class TestTransportV5(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mv2-toi-v5-test-")
        T.STATE.update({"chunks": [], "cone_failed": [], "out_dir": self._tmp.name})

    def tearDown(self):
        self._tmp.cleanup()

    def test_explicit_query_has_every_column_build_reads(self):
        q = T.explicit_query("TAP_UPLOAD.tois AS t", 5.0 / 3600.0)
        self.assertNotIn("o.*", q)
        for c in ("source_id", "solution_type", "period", "period_error", "semi_amplitude_primary",
                  "semi_amplitude_primary_error", "eccentricity", "significance", "arg_periastron", "t_periastron"):
            self.assertIn("o." + c, q)
        self.assertIn("dist_arcsec", q)
        self.assertIn("g_mag", q)

    def test_chunks(self):
        self.assertEqual([len(c) for c in T.chunks(list(range(7)), 3)], [3, 3, 1])

    def test_upload_sync_then_cone_fallback(self):
        tois = [{"toi": "%d.01" % i, "ra": 10.0 + i, "dec": -5.0} for i in range(5)]
        tois.append({"toi": "99.01", "ra": None, "dec": None})
        calls = {"n": 0}

        def sync(host, q, tab):
            calls["n"] += 1
            if "100.01" in list(tab["toi"]) or "3.01" in list(tab["toi"]):
                raise RuntimeError("HTTP 503")
            return [{"toi": t, "period": "1.0"} for t in tab["toi"]]

        def cone(t, r):
            return None if t["toi"] == "4.01" else [{"toi": t["toi"], "period": "2.0"}]

        rows = T.upload_v5(tois, size=3, sync=sync, cone=cone, pause=0)
        self.assertEqual(sorted(r["toi"] for r in rows), ["0.01", "1.01", "2.01", "3.01"])
        self.assertEqual(T.STATE["cone_failed"], ["4.01"])
        self.assertEqual([c["via"] for c in T.STATE["chunks"]], [T.ESA, "cones"])
        self.assertTrue(os.path.exists(os.path.join(self._tmp.name, "toi_dr4_rows_partial.csv")))
        self.assertTrue(os.path.exists(os.path.join(self._tmp.name, "toi_dr4_transport.json")))


if __name__ == "__main__":
    unittest.main()
