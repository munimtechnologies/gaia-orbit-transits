# SPDX-License-Identifier: Apache-2.0
# Tests for neowise_grade.py (MV2, Munim, Inc.; made with AI agents).
import random
import unittest

import neowise_grade as ng

TYC = ng.TARGETS[0]


def synth(eclipse=True, seed=1):
    rng = random.Random(seed)
    rows = []
    p, t0 = TYC["p"], TYC["t0"]
    for i in range(22):
        start = 56700.0 + i * 182.6
        if i in (3, 8, 13, 18):
            ph = ng.offset(start + 7 * 0.0655, t0, p)
            start -= ph * p
        for j in range(15):
            mjd = start + j * 0.0655
            d = ng.offset(mjd, t0, p)
            m = 10.77 + rng.gauss(0, 0.02)
            if eclipse and abs(d) < 0.008:
                m += 0.10
            rows.append({"mjd": mjd, "w1": m, "sig": 0.02, "qual": 10})
    return rows


class TestNeowiseGrade(unittest.TestCase):
    def test_hand_phases(self):
        # values computed by hand in findings/2026-11-28-ztf-cands-neowise-graded.md
        self.assertAlmostEqual(ng.offset(57643.36130, 395.4568, 12.421463), -0.0020, delta=2e-4)
        self.assertAlmostEqual(ng.offset(58363.83547, 395.4568, 12.421463), 0.0004, delta=2e-4)
        self.assertAlmostEqual(ng.offset(60189.75233, 395.4568, 12.421463), -0.0027, delta=2e-4)
        self.assertAlmostEqual(ng.offset(59781.01466, 395.2982, 11.363060), -0.0023, delta=2e-4)
        self.assertAlmostEqual(ng.offset(57659.01857, 2929.0475, 3.100431), -0.0043, delta=2e-4)
        self.assertAlmostEqual(ng.offset(57639.23413, 395.4568, 12.421463), -0.3343, delta=2e-4)

    def test_binomial(self):
        self.assertAlmostEqual(ng.binom_tail(9, 13, 0.08) / 7.12e-8, 1.0, delta=0.03)
        self.assertAlmostEqual(ng.binom_tail(3, 6, 0.04) / 1.168e-3, 1.0, delta=0.03)
        self.assertAlmostEqual(ng.binom_tail(0, 5, 0.3), 1.0, places=12)

    def test_windows_wrap(self):
        self.assertTrue(ng.in_windows(-0.015, [[0.0, 0.02]]))
        self.assertTrue(ng.in_windows(0.41, [[0.0, 0.02], [0.3936, 0.02]]))
        self.assertFalse(ng.in_windows(0.45, [[0.0, 0.02], [0.3936, 0.02]]))
        self.assertTrue(ng.in_windows(0.49, [[-0.495, 0.02]]))

    def test_cuts(self):
        raw = [
            {"mjd": "1", "w1mpro": "10.0", "w1sigmpro": "0.02", "qual_frame": "10", "cc_flags": "0000",
             "nb": "1", "na": "0", "saa_sep": "50", "moon_masked": "00"},
            {"mjd": "2", "w1mpro": "10.0", "w1sigmpro": "0.02", "qual_frame": "0", "cc_flags": "0000",
             "nb": "1", "na": "0", "saa_sep": "50", "moon_masked": "00"},
            {"mjd": "3", "w1mpro": "10.0", "w1sigmpro": "0.02", "qual_frame": "5", "cc_flags": "d000",
             "nb": "1", "na": "0", "saa_sep": "50", "moon_masked": "00"},
            {"mjd": "4", "w1mpro": "", "w1sigmpro": "0.02", "qual_frame": "5", "cc_flags": "0000",
             "nb": "1", "na": "0", "saa_sep": "50", "moon_masked": "00"},
            {"mjd": "5", "w1mpro": "10.0", "w1sigmpro": "0.02", "qual_frame": "5", "cc_flags": "0000",
             "nb": "2", "na": "0", "saa_sep": "50", "moon_masked": "00"},
        ]
        rows, dropped = ng.good_rows(raw)
        self.assertEqual([r["mjd"] for r in rows], [1.0])
        self.assertEqual(dropped, [])
        rows2, dropped2 = ng.good_rows([{"mjd": "1", "w1mpro": "10", "w1sigmpro": "0.02", "qual_frame": "5"}])
        self.assertEqual(len(rows2), 1)
        self.assertIn("cc_flags", dropped2)

    def test_injected_eclipse_confirmed(self):
        g = ng.grade(synth(True), TYC)
        self.assertEqual(g["verdict"], "CONFIRMED")
        self.assertGreaterEqual(g["visits_with_k"], 2)
        self.assertGreater(g["median_in_minus_out"], 0.0)

    def test_no_eclipse_not_confirmed(self):
        for seed in (1, 2, 3):
            g = ng.grade(synth(False, seed), TYC)
            self.assertNotEqual(g["verdict"], "CONFIRMED")

    def test_dense_fail(self):
        rows = synth(True)
        # add a visit that densely covers the primary centre with no fading
        p, t0 = TYC["p"], TYC["t0"]
        centre = 56700.0 + 30 * 182.6
        centre -= ng.offset(centre, t0, p) * p
        for dd in (-0.004, -0.001, 0.002, 0.004):
            rows.append({"mjd": centre + dd * p, "w1": 10.77, "sig": 0.02, "qual": 10})
        g = ng.grade(rows, TYC)
        self.assertEqual(g["verdict"], "FAIL")
        self.assertEqual(len(g["dense_fail_visits"]), 1)

    def test_visits(self):
        self.assertEqual(ng.visits([1.0, 1.5, 2.0, 200.0, 201.0, 400.0]), [0, 0, 0, 1, 1, 2])


if __name__ == "__main__":
    unittest.main()
