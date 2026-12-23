# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
import random
import unittest

import diag_6936 as d
import wd_conjunction as wc


class TestPhysics(unittest.TestCase):
    def test_pulse_hand_values(self):
        m = d.pulse_ppt(1.08, 0.66, 10.29862, 0.67, 0.7, 0.45, 0.20, 0.4)
        self.assertAlmostEqual(m["lens_ppt"], 0.9788, delta=0.002)
        self.assertAlmostEqual(m["occ_ppt"], 0.0915, delta=0.001)
        self.assertAlmostEqual(m["ld_factor"], 1.1768, delta=0.001)
        self.assertAlmostEqual(m["net_ppt"], 1.0441, delta=0.005)

    def test_bigger_wd_smaller_pulse(self):
        a = d.pulse_ppt(1.08, 0.66, 10.29862, 0.67, 0.7, 0.45, 0.20, 0.4)["net_ppt"]
        b = d.pulse_ppt(1.08, 0.66, 10.29862, 0.67, 1.54, 0.45, 0.20, 0.4)["net_ppt"]
        self.assertLess(b, a)
        self.assertAlmostEqual(b, 0.6304, delta=0.005)

    def test_conj_offset_circular(self):
        self.assertAlmostEqual(d.conj_offset(0.0, 123.0), 0.5, places=9)

    def test_conj_offset_dr3(self):
        self.assertAlmostEqual(d.conj_offset(0.0217092631984674, 297.939834462673), 0.4935, delta=0.0006)

    def test_upper_limit_monotonic(self):
        self.assertLess(d.r_wd_upper(1.3, 0.1), d.r_wd_upper(1.0, 0.1))


class TestProfile(unittest.TestCase):
    def test_profile_recovers_box(self):
        tgt = {"p": 10.0, "t0_bjd": wc.BJD0 + 1.0, "dur_h": 2.0}
        rng = random.Random(1)
        t = [i / 144.0 for i in range(0, 144 * 30)]
        f = []
        for ti in t:
            ph = ((ti - 1.0) / 10.0) % 1.0
            f.append(1.0 + rng.gauss(0.0, 1e-5) + (0.002 if abs(ph - 0.4925) * 10.0 < 1.0 / 24.0 else 0.0))
        rows = d.profile([(t, f)], tgt, 0.4925)
        centre = [r for r in rows if abs(r[0]) < 0.6]
        self.assertTrue(centre)
        for r in centre:
            self.assertAlmostEqual(r[1], 2.0, delta=0.05)
        c, _ = wc.stack_at_phase([(t, f)], tgt, 0.4925)
        self.assertAlmostEqual(c["amp"] * 1e3, 2.0, delta=0.05)


if __name__ == "__main__":
    unittest.main()
