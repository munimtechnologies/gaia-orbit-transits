# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
import unittest

import tyc3614_neowise_grade as g

MJD = g.MJD_TO_BTJD


class TestPhase(unittest.TestCase):
    def test_conj0_is_zero(self):
        self.assertLess(g.circ_dist(g.phase(g.CONJ0_BTJD), 0.0), 1e-9)
        self.assertLess(g.circ_dist(g.phase(g.CONJ0_BTJD + 7 * g.P), 0.0), 1e-9)

    def test_conj1(self):
        self.assertLess(g.circ_dist(g.phase(g.CONJ0_BTJD + 1.6455), g.CONJ1_PHASE), 1e-3)

    def test_hand_phases_mod1(self):
        # hand-graded phases (compared modulo 1, so sign conventions cannot fail the test)
        cases = [(56650.70728626, 0.48967), (58456.62686840, 0.00348), (57930.87878198, 0.51984),
                 (60485.81815591, 0.97186), (59026.64727052, 0.66432)]
        for mjd, ph in cases:
            self.assertLess(g.circ_dist(g.phase(mjd - MJD), ph), 2e-3, msg=str(mjd))

    def test_circ_dist(self):
        self.assertAlmostEqual(g.circ_dist(0.98, 0.0), 0.02, places=9)
        self.assertAlmostEqual(g.circ_dist(-0.03, 0.0), 0.03, places=9)


class TestBinom(unittest.TestCase):
    def test_values(self):
        self.assertAlmostEqual(g.binom_tail(3, 3, 0.4), 0.064, places=9)
        self.assertEqual(g.binom_tail(0, 5, 0.4), 1.0)
        self.assertAlmostEqual(g.binom_tail(8, 8, 0.4), 0.4 ** 8, places=12)
        p = g.binom_tail(23, 26, 0.4)
        self.assertTrue(3.5e-7 < p < 5.5e-7, p)


class TestGrade(unittest.TestCase):
    def _base(self, n=200):
        # flat light curve at 8.535 with small alternating scatter, spread over phases
        pts = []
        for i in range(n):
            t = 100.0 + i * 0.37
            pts.append((t, 8.535 + (0.01 if i % 2 else -0.01), 0.015))
        return pts

    def test_pass_on_injected_eclipses(self):
        pts = self._base()
        for j in range(10):  # faint points exactly at conj0 / conj1 in different years
            t0 = g.CONJ0_BTJD + (j * 60) * g.P + (0 if j % 2 else g.CONJ1_PHASE * g.P)
            pts.append((t0, 8.70, 0.015))
        r = g.grade(pts)
        self.assertEqual(r["n"], 10)
        self.assertEqual(r["k"], 10)
        self.assertGreaterEqual(r["k0"], 1)
        self.assertEqual(r["verdict"], "PASS")

    def test_fail_when_faint_points_avoid_windows(self):
        pts = self._base()
        for j in range(8):
            t0 = g.CONJ0_BTJD + (j * 60) * g.P + 0.25 * g.P
            pts.append((t0, 8.70, 0.015))
        r = g.grade(pts)
        self.assertEqual(r["k"], 0)
        self.assertEqual(r["verdict"], "FAIL")

    def test_flag_cut_rule(self):
        rows = [{"cc_flags": "h000", "nb": "1"}] * 9 + [{"cc_flags": "0000", "nb": "1"}]
        kept, info = g.flag_cut(rows)
        self.assertFalse(info["applied"])
        self.assertEqual(len(kept), 10)
        rows = [{"cc_flags": "0000", "nb": "1"}] * 9 + [{"cc_flags": "h000", "nb": "1"}]
        kept, info = g.flag_cut(rows)
        self.assertTrue(info["applied"])
        self.assertEqual(len(kept), 9)


if __name__ == "__main__":
    unittest.main()
