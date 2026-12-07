# SPDX-License-Identifier: Apache-2.0
# Tests for a3_period.py (MV2, Munim, Inc.; made with AI agents working in his name).
# v2 (6 Dec 2026): test_mask_windows had a wrong expectation in v1 (it expected all three epochs masked, but the
# epoch half an orbit away from the masked window is correctly kept). Only this test changed; a3_period.py is
# byte-for-byte the v1 code, which never ran on data (v1 stopped at the unit tests).
import unittest

import numpy as np

import a3_period as A


def fake(P, n=600, depth=0.3, width=0.02, seed=1, P2=None, depth2=0.2):
    rng = np.random.default_rng(seed)
    t = np.sort(rng.uniform(0, 2000, n))
    m = 12.1 + rng.normal(0, 0.01, n)
    ph = np.mod(t / P, 1.0)
    m[np.abs(ph - 0.3) < width] += depth
    if P2:
        ph2 = np.mod(t / P2, 1.0)
        m[np.abs(ph2 - 0.6) < width] += depth2
    return t, m


class TestA3(unittest.TestCase):
    def test_faint(self):
        f, m0, s, thr = A.faint_mask([12.0] * 20 + [12.5])
        self.assertEqual(int(f.sum()), 1)
        self.assertAlmostEqual(thr, 0.04)

    def test_concentration_true_period(self):
        t, m = fake(A.PA)
        f, *_ = A.faint_mask(m)
        c, centre = A.concentration(t, f, A.PA)
        self.assertEqual(c, 1.0)
        self.assertAlmostEqual(centre, 0.3, delta=0.03)
        cb, _ = A.concentration(t, f, A.PB)
        self.assertLess(cb, 0.5)

    def test_null_excludes(self):
        ps = A.null_periods(200)
        self.assertEqual(len(ps), 200)
        self.assertFalse(any(A.excluded(p) for p in ps))
        self.assertTrue(A.excluded(A.PA * 2.001))
        self.assertTrue(all(1.5 <= p <= 15.0 for p in ps))

    def test_evaluate_single(self):
        t, m = fake(A.PA)
        res, _ = A.evaluate(t, m, "x")
        self.assertGreater(res["PA"]["percentile"], 99.0)
        self.assertLess(res["masked_PB"]["n_faint_left"], 3)

    def test_evaluate_triple(self):
        t, m = fake(A.PA, P2=A.PB)
        res, _ = A.evaluate(t, m, "x")
        self.assertGreater(res["masked_PB"]["percentile"], 99.0)

    def test_scan_finds_period(self):
        t, m = fake(A.PA, n=400)
        f, *_ = A.faint_mask(m)
        top, nf = A.scan(t, f, pmin=2.0, pmax=10.0, oversample=20.0)
        self.assertTrue(any(abs(x["P"] / (r * A.PA) - 1) < 0.001 for x in top[:3] for r in (0.5, 1.0, 2.0)))
        self.assertGreater(top[0]["frac"], 0.6)

    def test_secondary_by_year(self):
        t = np.array([A.T0_PA + 0.71 * A.PA, A.T0_PA + 100 * A.PA + 0.72 * A.PA] + [A.T0_PA + 3.0 + i for i in range(9)])
        m = np.array([12.2, 12.2] + [12.1] * 9)
        out = A.secondary_by_year(t, m, np.array([True, True] + [False] * 9))
        self.assertEqual(sum(v["n"] for v in out.values()), 2)
        self.assertTrue(all(0.70 < v["mean_phase"] < 0.73 for v in out.values()))

    def test_mask_windows(self):
        # epochs at phases 0.3, 0.8, 0.3; masking +-0.04 around 0.3 keeps only the phase-0.8 epoch
        t = np.array([0.0, 0.5, 1.0]) * A.PA
        f = np.array([True, True, True])
        left = A.mask_windows(t + 0.3 * A.PA, f, A.PA, [0.3])
        self.assertEqual(left.tolist(), [False, True, False])
        # masking both 0.3 and 0.8 removes everything; a faint=False epoch stays False
        both = A.mask_windows(t + 0.3 * A.PA, np.array([True, True, False]), A.PA, [0.3, 0.8])
        self.assertEqual(int(both.sum()), 0)
        # an epoch 0.05 orbit from the centre is outside the +-0.04 window
        edge = A.mask_windows(np.array([0.35 * A.PA]), np.array([True]), A.PA, [0.3])
        self.assertEqual(edge.tolist(), [True])


if __name__ == "__main__":
    unittest.main()
