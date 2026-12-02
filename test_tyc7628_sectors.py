# SPDX-License-Identifier: Apache-2.0
"""Unit tests for tyc7628_sectors 0.1.0 (synthetic data only; no network). MV2 of Munim, Inc.; made with AI
agents working in his name. Every expected value was worked out by hand before the code ran."""
import unittest

import numpy as np

import tyc7628_sectors as S

CENTRES = [3.0, 10.25, 17.5, 24.75]


def grid():
    return np.arange(0.0, 27.0, 1.0 / 48.0)


def boxes(t, centres, depth=0.04, half=0.145):
    b = np.zeros(len(t), bool)
    for c in centres:
        b |= np.abs(t - c) < half
    return np.where(b, 1.0 - depth, 1.0)


class TestBasics(unittest.TestCase):
    def test_bin_lc(self):
        tb, yb, cnt = S.bin_lc(np.array([0.0, 0.01, 0.03, 0.05]), np.array([1.0, 3.0, 5.0, 7.0]))
        self.assertEqual(list(cnt), [2, 1, 1])
        self.assertAlmostEqual(tb[0], 0.005, places=9)
        self.assertAlmostEqual(yb[0], 2.0, places=9)
        self.assertAlmostEqual(yb[1], 5.0, places=9)
        self.assertAlmostEqual(yb[2], 7.0, places=9)

    def test_robust_sigma(self):
        self.assertAlmostEqual(S.robust_sigma([1, 2, 3, 4, 100]), 1.4826, places=6)

    def test_phase_frozen(self):
        ph, d = S.phase_frozen(S.T0_FROZEN + 3 * S.P_FROZEN + 0.1)
        self.assertAlmostEqual(ph, 0.013796, places=5)
        self.assertAlmostEqual(d, 0.1, places=6)
        ph, d = S.phase_frozen(S.T0_FROZEN - 0.2)
        self.assertAlmostEqual(ph, -0.027592, places=5)
        self.assertAlmostEqual(d, -0.2, places=6)


class TestSearch(unittest.TestCase):
    def test_noise_free_boxes(self):
        t = grid()
        y = boxes(t, CENTRES)
        tcs, dips = S.dip_series(t, y)
        sig = S.robust_sigma(dips)
        self.assertEqual(sig, 0.0)
        ev = S.find_events(tcs, dips, sig)
        self.assertEqual(len(ev), 4)
        for e, c in zip(ev, CENTRES):
            self.assertLess(abs(e["tc"] - c), 0.03)
            self.assertAlmostEqual(e["depth"], 0.04, places=3)
        self.assertEqual(S.classify(ev, len(t) * S.BIN, sig), "PRESENT")

    def test_detrended_sine(self):
        t = grid()
        y = (1.0 + 0.01 * np.sin(2 * np.pi * t / 5.0)) * boxes(t, CENTRES)
        r = S.analyse_lc(t, y)
        self.assertEqual(r["label"], "PRESENT")
        self.assertEqual(len(r["events"]), 4)
        for e, c in zip(r["events"], CENTRES):
            self.assertLess(abs(e["tc"] - c), 0.03)
            self.assertLess(abs(e["depth"] - 0.04), 0.005)

    def test_flat_is_absent(self):
        t = grid()
        r = S.analyse_lc(t, np.ones(len(t)))
        self.assertEqual(r["events"], [])
        self.assertEqual(r["label"], "ABSENT")

    def test_injection_recovered(self):
        t = grid()
        times = S.injection_times(t)
        self.assertEqual(len(times), 4)
        self.assertAlmostEqual(times[0], 2.0, places=9)
        self.assertAlmostEqual(times[3], 2.0 + 3 * S.P_FROZEN, places=9)
        r = S.analyse_lc(t, S.inject(t, np.ones(len(t)), times, 0.04))
        self.assertEqual(S.recovered(r["events"], times, 0.04), 4)


class TestRules(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(S.classify([{"depth": 0.04}, {"depth": 0.041}], 20.0, 0.001), "PRESENT")
        self.assertEqual(S.classify([], 20.0, 0.001), "ABSENT")
        self.assertEqual(S.classify([], 10.0, 0.001), "UNCLEAR")
        self.assertEqual(S.classify([], 20.0, 0.003), "UNCLEAR")
        self.assertEqual(S.classify([{"depth": 0.015}], 20.0, 0.001), "UNCLEAR")
        self.assertEqual(S.classify([{"depth": 0.04}], 20.0, 0.001), "UNCLEAR")

    def test_link(self):
        ref = 3000.0
        ks = [0, 1, 2, 100, 101, 250, 251]
        ev = [{"tc": ref + k * 7.25, "depth": 0.05 if k == 0 else 0.04} for k in ks]
        r = S.link(ev)
        self.assertLess(abs(r["P"] - 7.25), 4e-6)
        self.assertLess(r["rms_d"], 1e-3)
        self.assertEqual(r["n"], 7)
        self.assertEqual(r["cycles"][0], 0)
        self.assertIsNone(S.link(ev[:2]))

    def test_grade(self):
        P, A, U = "PRESENT", "ABSENT", "UNCLEAR"
        self.assertEqual(S.grade({87: P, 88: P, 34: P, 61: P, 6: U}, True)["verdict"], "PERSISTENT")
        self.assertEqual(S.grade({87: P, 88: P, 6: A, 7: A, 33: A, 34: A, 61: U}, True)["verdict"],
                         "SWITCHED_ON")
        self.assertEqual(S.grade({87: P, 88: U, 34: P, 61: P}, True)["verdict"], "CONTROLS_FAIL")
        self.assertEqual(S.grade({87: P, 88: P, 34: P, 61: P}, False)["verdict"], "CONTROLS_FAIL")
        self.assertEqual(S.grade({87: P, 88: P, 34: P, 61: A, 6: A, 7: A, 33: A}, True)["verdict"], "MIXED")


if __name__ == "__main__":
    unittest.main()
