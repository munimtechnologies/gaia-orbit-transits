# SPDX-License-Identifier: Apache-2.0
# Offline tests of toi_bd_rvfit.py on synthetic velocities (MV2, Munim, Inc.; made with AI agents in his name).
import math
import random
import unittest

import toi_bd_rvfit as T

P, T0 = 2.4732088, 2248.828614   # BTJD


def synth(K=4.4, b=0.0, n=30, err=0.6, seed=1, p=P, t0=T0):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        t_btjd = t0 - 1500.0 + rng.uniform(0, 1000.0)
        t_gaia = t_btjd + 1802.5
        ph = 2.0 * math.pi * (((t_btjd - t0) / p) % 1.0)
        v = 20.0 - K * math.sin(ph) + b * math.cos(ph) + rng.gauss(0, err)
        rows.append({"t": t_gaia, "v": v, "e": err, "bary_ns": 0.0})
    return rows


class TestAssess(unittest.TestCase):
    def test_in_phase_orbit_verified(self):
        r = T.assess(synth(), P, T0, 1.4)
        self.assertEqual(r["status"], "verified")
        self.assertAlmostEqual(r["K_kms"], 4.4, delta=0.6)
        self.assertEqual(r["class"], "brown-dwarf")
        self.assertTrue(20 < r["m2_mjup"] < 60)

    def test_quadrature_orbit_not_verified(self):
        r = T.assess(synth(K=0.0, b=5.0), P, T0, 1.4)
        self.assertEqual(r["status"], "not verified")

    def test_flat_not_verified(self):
        r = T.assess(synth(K=0.0), P, T0, 1.4)
        self.assertEqual(r["status"], "not verified")

    def test_too_few(self):
        self.assertEqual(T.assess(synth(n=5), P, T0, 1.4)["status"], "too few epochs")

    def test_null_periods_rarely_verified(self):
        rows = synth(n=40, seed=3)
        st = [T.assess(rows, f * P, T0, 1.4)["status"] for f in T.NULL_FACTORS]
        self.assertLessEqual(st.count("verified"), 1)

    def test_bd_robust_needs_upper_bound_below_80(self):
        heavy = T.assess(synth(K=11.0), P, T0, 1.4)
        self.assertFalse(heavy["bd_robust"])
        light = T.assess(synth(K=4.4, err=0.3), P, T0, 1.4)
        self.assertTrue(light["bd_robust"])

    def test_mass_matches_known_value(self):
        # 1 MJup around 1 Msun at P = 365.25 d gives K = 28.4329 m/s
        m = T.R.companion_mass_mjup(0.0284329, 365.25, 1.0)
        self.assertAlmostEqual(m, 1.0, delta=0.002)


class TestGrade(unittest.TestCase):
    def _r(self, toi, status, m2=50.0, robust=True, null=("not verified",) * 3):
        return {"toi": toi, "fit": {"status": status, "m2_mjup": m2, "m2_plus_2sigma_mjup": m2 + 10,
                                    "bd_robust": robust}, "null": list(null)}

    def test_all_pass(self):
        res = [self._r(t, "verified", m2=75.0) for t in T.TRIGGERED] + [self._r("2836.01", "verified")]
        g = T.grade(res)
        self.assertEqual(g["F1"]["verdict"], "PASS")
        self.assertEqual(g["F2"]["verdict"], "PASS")
        self.assertEqual(g["F3"]["verdict"], "PASS")
        self.assertEqual(g["F4"]["verdict"], "PASS")
        self.assertEqual(g["C0"]["verdict"], "PASS")

    def test_failures(self):
        res = [self._r(t, "not verified", robust=False, null=("verified", "verified", "x")) for t in T.TRIGGERED]
        res.append(self._r("2836.01", "not verified", robust=False))
        g = T.grade(res)
        self.assertEqual(g["F1"]["verdict"], "FAIL")
        self.assertEqual(g["F2"]["verdict"], "not gradable")
        self.assertEqual(g["F3"]["verdict"], "FAIL")
        self.assertEqual(g["F4"]["verdict"], "FAIL")
        self.assertEqual(g["C0"]["verdict"], "FAIL")

    def test_f2_mass_tolerance(self):
        res = [self._r("2533.01", "verified", m2=40.0), self._r("2521.01", "verified", m2=77.0)]
        self.assertEqual(T.grade(res)["F2"]["verdict"], "FAIL")


class TestParse(unittest.TestCase):
    def test_validity_rule(self):
        txt = ("solution_id,source_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n"
               "1,2,3000.0,10.0,0.5,true\n1,2,3001.0,11.0,0.5,false\n1,2,3002.0,,0.5,true\n")
        self.assertEqual(T.F.parse_epoch_csv(txt), [(3000.0, 10.0, 0.5)])


if __name__ == "__main__":
    unittest.main()
