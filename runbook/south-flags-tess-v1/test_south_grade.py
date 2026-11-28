# SPDX-License-Identifier: Apache-2.0
"""Offline tests for south_grade 0.1.0. MV2 of Munim, Inc.; made with AI agents."""
import math
import unittest

import south_grade as sg


class TestSouthGrade(unittest.TestCase):
    def test_circular(self):
        p, s = sg.conjunctions(4.0, 1.0, 0.0, 90.0)
        self.assertAlmostEqual(p, 390.0, places=9)
        self.assertAlmostEqual((s - p) % 4.0, 2.0, places=9)
        p, s = sg.conjunctions(4.0, 1.0, 0.0, 0.0)
        self.assertAlmostEqual(p, 391.0, places=9)

    def test_known_value(self):
        # Gaia DR3 4497399653101181184: conj_map 0.2.0 gave BTJD 393.1949 (job ztf-cands-tess-v1 targets)
        p, s = sg.conjunctions(6.5640588, 3.0828308, 0.018947117, 27.075675)
        self.assertAlmostEqual(p, 393.1949, delta=0.001)

    def test_secondary_first_order(self):
        e, w = 0.12, 324.475
        p, s = sg.conjunctions(7.34, 0.0, e, w)
        approx = 0.5 + 2.0 / math.pi * e * math.cos(math.radians(w))
        self.assertAlmostEqual(((s - p) / 7.34) % 1.0, approx, delta=0.003)

    def test_wrap(self):
        self.assertAlmostEqual(sg.wrap(5.5, 2.0), -0.5)
        self.assertAlmostEqual(sg.wrap(-0.9, 2.0), -0.9)
        self.assertAlmostEqual(sg.wrap(1.0, 2.0), 1.0)

    def test_hand_check_runs(self):
        rows = sg.check_hand()
        self.assertEqual(len(rows), 5)
        for r in rows:
            self.assertIn("mismatch", r)

    def _row(self, star, t0, pt, label="EB_LIKE", pf="1.0"):
        return {"source_id": star[1], "label": label, "P_tess": repr(pt), "t0_btjd": repr(t0),
                "period_factor": pf, "snr": "20", "depth": "0.05", "sec_depth": "0.01", "gaia_offset_d": "0.1"}

    def test_grade_primary_pass(self):
        star = sg.STARS[0]
        tp, ts = sg.conjunctions(star[3], star[5], star[6], star[7])
        pt = star[3] * (1 + 0.0002)
        r = sg.grade_star(star, self._row(star, tp + 400 * pt + 0.05 * star[3], pt))
        self.assertTrue(r["T1"])
        self.assertTrue(r["T2"])
        self.assertEqual(r["nearest_conjunction"], "primary")
        self.assertEqual(r["verdict"], "PASS")

    def test_grade_secondary_pass(self):
        star = sg.STARS[2]
        tp, ts = sg.conjunctions(star[3], star[5], star[6], star[7])
        pt = star[3]
        r = sg.grade_star(star, self._row(star, ts + 300 * pt - 0.03 * star[3], pt))
        self.assertTrue(r["T2"])
        self.assertEqual(r["nearest_conjunction"], "secondary")

    def test_grade_timing_fail(self):
        star = sg.STARS[0]
        tp, ts = sg.conjunctions(star[3], star[5], star[6], star[7])
        pt = star[3]
        r = sg.grade_star(star, self._row(star, tp + 300 * pt + 0.25 * star[3], pt))
        self.assertTrue(r["T1"])
        self.assertFalse(r["T2"])
        self.assertEqual(r["verdict"], "T1_ONLY")

    def test_grade_period_fail(self):
        star = sg.STARS[1]
        r = sg.grade_star(star, self._row(star, 2000.0, star[3] * 1.004))
        self.assertFalse(r["T1"])
        self.assertEqual(r["verdict"], "NOT_CONFIRMED")
        r = sg.grade_star(star, self._row(star, 2000.0, star[3] * 0.5, label="SURVIVES_OTHER_P", pf="0.5"))
        self.assertFalse(r["T1"])

    def test_untested(self):
        star = sg.STARS[3]
        self.assertEqual(sg.grade_star(star, None)["verdict"], "ERROR")
        r = sg.grade_star(star, {"source_id": star[1], "label": "NO_TESS"})
        self.assertEqual(r["verdict"], "UNTESTED")


if __name__ == "__main__":
    unittest.main()
