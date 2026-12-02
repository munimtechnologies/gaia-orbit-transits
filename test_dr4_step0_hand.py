# test_dr4_step0_hand.py - the frozen grader must reproduce the release-day hand grade (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Every expected value below was computed by hand (twice) on 2 Dec 2026 from the rows in dr4_step0_hand.py,
# before this code ran.
import unittest

import dr4_step0_hand as h


class HandGrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = h.grade()
        cls.r = {x["name"]: x for x in cls.doc["pair"]}

    def test_epoch_counts(self):
        a, b = self.r["TYC 3384-347-1"], self.r["TYC 1316-1554-1"]
        self.assertEqual(a["epoch_mode"], "DATAMODEL_GAIA")
        self.assertEqual(a["n_epochs_g"], 66)
        self.assertEqual(a["n_usable_after_dr3"], 35)
        self.assertEqual(b["n_epochs_g"], 56)
        self.assertEqual(b["n_usable_after_dr3"], 23)

    def test_d1(self):
        a, b = self.r["TYC 3384-347-1"]["D1"], self.r["TYC 1316-1554-1"]["D1"]
        self.assertEqual(a["verdict"], "NEOWISE_FAVOURED")
        self.assertEqual(b["verdict"], "NEOWISE_FAVOURED")
        self.assertAlmostEqual(a["sigmas_from_neowise"], 0.3665, places=3)
        self.assertAlmostEqual(a["sigmas_from_dr3"], 6.579, places=2)
        self.assertAlmostEqual(b["sigmas_from_neowise"], 1.192, places=2)
        self.assertAlmostEqual(b["sigmas_from_dr3"], 5.957, places=2)
        self.assertAlmostEqual(b["dr3_sigmas_dr4_minus_dr3"], -6.556, places=2)

    def test_d2(self):
        a, b = self.r["TYC 3384-347-1"]["D2"], self.r["TYC 1316-1554-1"]["D2"]
        self.assertEqual(a["verdict"], "PASS")
        self.assertEqual(b["verdict"], "PASS")
        self.assertAlmostEqual(a["period"], 4.00075013, places=7)
        self.assertAlmostEqual(b["period"], 1.62617148, places=7)
        self.assertAlmostEqual(a["ppm_from_neowise"], -1.72, delta=0.05)
        self.assertAlmostEqual(b["ppm_from_neowise"], -1.18, delta=0.05)

    def test_d3_tyc3384(self):
        d = self.r["TYC 3384-347-1"]["D3"]
        self.assertEqual(d["n_points"], 35)
        self.assertAlmostEqual(d["m0"], 11.485415, places=6)
        self.assertAlmostEqual(d["s"], 1.4826 * 0.002529, places=6)
        self.assertAlmostEqual(d["threshold"], 0.04, places=9)
        self.assertEqual((d["n_faint"], d["k_in_window"], d["k_primary"], d["k_secondary"]), (3, 3, 2, 1))
        self.assertEqual(d["nights_in_window"], 3)
        self.assertAlmostEqual(d["p_binom"], 0.14 ** 3, places=9)
        self.assertEqual(d["verdict"], "INCONCLUSIVE")

    def test_d3_tyc1316(self):
        d = self.r["TYC 1316-1554-1"]["D3"]
        self.assertEqual(d["n_points"], 23)
        self.assertAlmostEqual(d["m0"], 10.577386, places=6)
        self.assertAlmostEqual(d["s"], 1.4826 * 0.006728, places=6)
        self.assertEqual((d["n_faint"], d["k_in_window"]), (0, 0))
        self.assertEqual(d["p_binom"], 1.0)
        self.assertEqual(d["verdict"], "INCONCLUSIVE")

    def test_reported(self):
        a = self.r["TYC 3384-347-1"]
        ra, rd = a["reported_all_dr4_epochs"], a["reported_dr3_ephemeris"]
        self.assertEqual((ra["n_points"], ra["n_faint"], ra["k_in_window"]), (66, 8, 8))
        self.assertAlmostEqual(ra["p_binom"], 0.14 ** 8, places=12)
        self.assertEqual(ra["verdict"], "CONFIRMED")
        self.assertEqual((rd["n_faint"], rd["k_in_window"]), (3, 2))
        self.assertAlmostEqual(rd["p_binom"], 3 * 0.14 ** 2 * 0.86 + 0.14 ** 3, places=9)
        self.assertEqual(rd["verdict"], "INCONCLUSIVE")

    def test_overall(self):
        for name in ("TYC 3384-347-1", "TYC 1316-1554-1"):
            self.assertEqual(self.r[name]["overall"], "NOT_CONFIRMED_BY_D3")

    def test_eb_timing_reported(self):
        t = self.doc["reported_eb_timing"]
        self.assertAlmostEqual(t["TYC 3384-347-1"]["primary"]["phase_neowise"], 0.0029, delta=0.001)
        self.assertAlmostEqual(t["TYC 3384-347-1"]["primary"]["phase_dr3"], -0.0184, delta=0.001)
        # secondaries sit near the +-0.5 wrap point: compare circular distances, not signed phases
        self.assertAlmostEqual(h.s0.cdist(t["TYC 3384-347-1"]["secondary"]["phase_neowise"], 0.5), 0.0005,
                               delta=0.0004)
        self.assertAlmostEqual(t["TYC 1316-1554-1"]["primary"]["phase_neowise"], -0.0085, delta=0.001)
        self.assertAlmostEqual(t["TYC 1316-1554-1"]["primary"]["phase_dr3"], -0.0434, delta=0.001)
        self.assertAlmostEqual(h.s0.cdist(t["TYC 1316-1554-1"]["secondary"]["phase_neowise"], 0.5), 0.0003,
                               delta=0.0004)


if __name__ == "__main__":
    unittest.main()
