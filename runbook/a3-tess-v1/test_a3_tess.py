# SPDX-License-Identifier: Apache-2.0
# Tests for a3_tess.py on synthetic data only (no network). MV2, Munim, Inc.
import math
import unittest

import numpy as np

import a3_tess as A


def synth(t, dphi=0.715, dp=0.06, ds=0.02, wp=0.008, ws=0.011, noise=0.001, seed=1, extra=None):
    rng = np.random.default_rng(seed)
    ph = A.phase(t)
    phc = (ph + 0.5) % 1 - 0.5
    y = 1 - dp * np.exp(-0.5 * (phc / wp) ** 2) - ds * np.exp(-0.5 * ((ph - dphi) / ws) ** 2)
    if extra is not None:
        y = y + extra
    return y + rng.normal(0, noise, len(t))


class Geometry(unittest.TestCase):
    def test_circular(self):
        self.assertAlmostEqual(A.dphi_model(0.0, 0.0), 0.5, places=12)
        self.assertAlmostEqual(A.dphi_from_ew(0.3, 90.0), 0.5, places=12)

    def test_dr3_dr4_points(self):
        # hand values computed for the pre-registration (Sterne, i = 90 deg)
        self.assertAlmostEqual(A.dphi_from_ew(A.DR3["e"], A.DR3["w"]), 0.7111, places=3)
        self.assertAlmostEqual(A.dphi_from_ew(A.DR4["e"], A.DR4["w"]), 0.6219, places=3)

    def test_small_e_limit(self):
        e = 0.01
        self.assertAlmostEqual(A.dphi_from_ew(e, 0.0) - 0.5, 2 * e / math.pi, places=5)

    def test_inverse(self):
        for x, y in [(0.3, 0.2), (-0.1, 0.05), (0.0, -0.3)]:
            d = A.dphi_model(x, y)
            self.assertAlmostEqual(A.solve_ecosw(d, y), x, places=6)

    def test_predict(self):
        p = A.predict_dphi(A.DR3, n=4000)
        self.assertTrue(0.68 < p["mean"] < 0.74)
        self.assertTrue(0.0 < p["sd"] < 0.06)


class Fitting(unittest.TestCase):
    def setUp(self):
        self.t = np.arange(2770.0, 2796.0, 600 / 86400.0)
        self.t = self.t[(self.t < 2782.5) | (self.t > 2783.8)]  # orbit gap

    def test_fit_primary_secondary(self):
        y = synth(self.t, dphi=0.7150)
        m = A.measure_sector(self.t, y)
        self.assertLess(abs(m["primary"]["c"]), 0.001)
        self.assertLess(abs(m["secondary"]["c"] - 0.7150), 0.001)
        self.assertLess(abs(m["dphi"] - 0.7150), 0.0015)
        self.assertGreater(m["primary"]["snr"], 7)
        self.assertGreater(m["secondary"]["snr"], 5)
        self.assertTrue(m["dphi_sig"] > 0)

    def test_shifted_primary(self):
        y = synth(self.t, dphi=0.7150)
        t2 = self.t - 0.004 * A.PA  # same flux, labelled 0.004 orbit earlier: eclipses appear at phase -0.004
        m = A.measure_sector(t2, y)
        self.assertLess(abs(m["primary"]["c"] + 0.004), 0.001)

    def test_widths_give_esinw_sign(self):
        y = synth(self.t, wp=0.006, ws=0.012, noise=0.0005)
        m = A.measure_sector(self.t, y)
        o = A.tess_orbit({54: m})["54"]
        self.assertGreater(o["esinw_from_widths"], 0.1)

    def test_detrend_flat(self):
        f = 1000 * (1 + 0.01 * (self.t - self.t.min()) / 26) * synth(self.t, noise=0.0005)
        rel, keep = A.detrend(self.t, f, A.eclipse_mask(self.t))
        out = ~A.eclipse_mask(self.t)
        self.assertLess(np.std(rel[out]), 0.002)
        self.assertGreater(keep.mean(), 0.99)


class SecondPeriod(unittest.TestCase):
    def setUp(self):
        t1 = np.arange(2770.0, 2796.0, 600 / 86400.0)
        t2 = np.arange(3500.0, 3526.0, 200 / 86400.0)
        self.t = np.concatenate([t1, t2])
        self.rng = np.random.default_rng(3)

    def test_null_no_signal(self):
        r = self.rng.normal(0, 0.001, len(self.t))
        s = A.second_period_test(self.t, r, nnull=200)
        self.assertTrue(s["power_ok"])
        self.assertGreater(s["frac_null_above_PB"], 0.0)  # pure noise: PB is not above every null period

    def test_detects_real_signal(self):
        r = self.rng.normal(0, 0.001, len(self.t))
        d = ((self.t - 2771.1) / A.PB + 0.5) % 1 - 0.5
        r[np.abs(d) < 0.012] -= 0.005
        s = A.second_period_test(self.t, r, nnull=200)
        self.assertGreater(s["z_PB"], s["null_p99"])

    def test_null_excludes_aliases(self):
        for p in A.null_periods(300):
            self.assertFalse(A.excluded(p, (A.PA, A.PB)))
            self.assertTrue(1.5 <= p <= 15.0)


class Grading(unittest.TestCase):
    def test_grade_shapes(self):
        pri = {"c": 0.001, "snr": 50.0, "w": 0.008}
        sec = {"c": 0.716, "snr": 20.0, "w": 0.011}
        per = {54: {"primary": pri, "secondary": sec, "dphi": 0.715, "dphi_sig": 0.001},
               81: {"primary": pri, "secondary": sec, "dphi": 0.716, "dphi_sig": 0.001}}
        second = {"z_PB": 2.0, "null_p99": 4.0, "power_ok": True}
        p3 = {"mean": 0.711, "sd": 0.02}
        p4 = {"mean": 0.622, "sd": 0.03}
        g = A.grade(per, second, p3, p4)
        self.assertTrue(g["R1"]["pass"])
        self.assertTrue(g["R2"]["pass"])
        self.assertTrue(g["R3"]["pass"])
        self.assertTrue(g["R4"]["pass"])
        per[81]["dphi"] = 0.70
        self.assertFalse(A.grade(per, second, p3, p4)["R4"]["pass"])
        second["power_ok"] = False
        self.assertIsNone(A.grade(per, second, p3, p4)["R2"]["pass"])


if __name__ == "__main__":
    unittest.main()
