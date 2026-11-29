# SPDX-License-Identifier: Apache-2.0
# Offline tests for tyc7628_grade.py (MV2, Munim, Inc.; made with AI agents).
import random
import unittest

import neowise_grade as ng
import tyc7628_grade as tg


def synth(eclipse_depth, seed=1):
    """Synthetic NEOWISE-like visits: 12 visits of 30 exposures every 0.066 d, every 182 d."""
    rnd = random.Random(seed)
    rows = []
    base = tg.T0 + 56999.5 - 40 * tg.P_T  # MJD of a primary eclipse 40 orbits before T0
    for v in range(12):
        start = base + v * 182.0 - 1.0
        for i in range(30):
            mjd = start + i * 0.066
            d = ng.offset(mjd, tg.T0, tg.P_T)
            w1 = 9.64 + rnd.gauss(0, 0.012)
            if abs(d) <= 0.02:
                w1 += eclipse_depth
            rows.append({"mjd": mjd, "w1": w1, "sig": 0.015, "qual": 10})
    return rows


class T(unittest.TestCase):
    def test_eclipse_confirmed(self):
        g = tg.grade_star(synth(0.12), tg.TARGETS[0])
        self.assertEqual(g["T"]["verdict"], "CONFIRMED")

    def test_flat_not_confirmed(self):
        g = tg.grade_star(synth(0.0), tg.TARGETS[0])
        self.assertNotEqual(g["T"]["verdict"], "CONFIRMED")

    def test_fail_clause_small_n(self):
        g = {"n_faint": 2, "k_in_window": 0, "window_fraction": 0.06, "p_binom": 1.0, "visits_with_k": 0}
        self.assertEqual(tg.verdict(g, [0, 3]), "FAIL")
        self.assertEqual(tg.verdict(g, [3]), "INCONCLUSIVE")

    def test_fail_clause_large_n(self):
        g = {"n_faint": 20, "k_in_window": 1, "window_fraction": 0.06, "p_binom": 0.7, "visits_with_k": 1}
        self.assertEqual(tg.verdict(g, []), "FAIL")


if __name__ == "__main__":
    unittest.main()
