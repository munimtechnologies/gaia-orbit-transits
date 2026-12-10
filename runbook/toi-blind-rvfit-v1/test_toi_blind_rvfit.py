# SPDX-License-Identifier: Apache-2.0
# Offline tests for toi_blind_rvfit.py (MV2, Munim, Inc.; made with AI agents working in his name).
import math
import random
import unittest

import toi2836_rvfit as R
import toi_bd_rvfit as B
import toi_blind_rvfit as T


def synth(k, p, t0_btjd, n=40, err=1.0, seed=1, gamma=5.0):
    rnd = random.Random(seed)
    rows = []
    for _ in range(n):
        t = rnd.uniform(1700.0, 3700.0)                      # Gaia time
        ph = R.phase(t, p, t0_btjd)
        v = gamma - k * math.sin(2.0 * math.pi * ph) + rnd.gauss(0.0, err)
        rows.append({"t": t, "v": v, "e": err, "bary_ns": 0.0})
    return rows


class TestPure(unittest.TestCase):
    def test_toi_key(self):
        self.assertEqual(T.toi_key("4775.01"), "4775.01")
        self.assertEqual(T.toi_key(503.01), "503.01")
        self.assertIsNone(T.toi_key(""))

    def test_host_mass(self):
        self.assertAlmostEqual(T.host_mass(4.438, 1.0), 1.0, places=6)
        self.assertIsNone(T.host_mass(None, 1.0))
        self.assertIsNone(T.host_mass(6.0, 10.0))           # implausible (~3,600 Msun) -> None
        self.assertIsNone(T.host_mass(2.0, 1.0))            # implausible (~0.004 Msun) -> None

    def test_pick_gaia(self):
        rows = [{"source_id": "1", "phot_g_mean_mag": "18.0"}, {"source_id": "2", "phot_g_mean_mag": "11.2"},
                {"source_id": "3", "phot_g_mean_mag": "12.4"}]
        best, others = T.pick_gaia(rows, 10.8)
        self.assertEqual(best["source_id"], "2")
        self.assertEqual(len(others), 2)
        best, _ = T.pick_gaia(rows, 5.0)
        self.assertIsNone(best)

    def test_phase_err(self):
        pe = T.phase_err_orbits([R.GAIA_TIME_MINUS_BTJD + 2000.0], 2.0, 1e-5, 2000.0 - 1000.0, 0.001)
        self.assertAlmostEqual(pe, 500 * 1e-5 / 2.0 + 0.001 / 2.0, places=9)
        self.assertIsNone(T.phase_err_orbits([1.0], 2.0, None, 0.0, 0.001))

    def test_assess_recovers_injected_k(self):
        rows = synth(5.0, 3.0, 1500.0)
        f = B.assess(rows, 3.0, 1500.0, 1.0)
        self.assertEqual(f["status"], "verified")
        self.assertAlmostEqual(f["K_kms"], 5.0, delta=0.6)
        nul = B.assess(synth(0.0, 3.0, 1500.0, seed=3), 3.0, 1500.0, 1.0)
        self.assertEqual(nul["status"], "not verified")

    def test_wrong_sign_not_verified(self):
        rows = synth(-5.0, 3.0, 1500.0)
        self.assertEqual(B.assess(rows, 3.0, 1500.0, 1.0)["status"], "not verified")


class TestGrade(unittest.TestCase):
    def r(self, toi, disp, status, m2=None, robust=False, bd=False, pl=False, lo2=None, null=None, assumed=False):
        return {"toi": toi, "tfopwg_disp": disp, "ephem_ok": True, "bd_control": bd, "planet_control": pl,
                "host_mass_assumed": assumed, "m2_lo2_mjup": lo2, "null": null or ["not verified"] * 3,
                "fit": {"status": status, "m2_mjup": m2, "bd_robust": robust}}

    def test_grades(self):
        res = [self.r("503.01", "CP", "verified", 54, True, bd=True),
               self.r("569.01", "CP", "verified", 64, True, bd=True),
               self.r("1406.01", "CP", "not verified", bd=True),
               self.r("100.01", "KP", "verified", 10, pl=True, lo2=8),
               self.r("101.01", "KP", "not verified", pl=True),
               self.r("9000.01", "PC", "verified", 40, True),
               self.r("9001.01", "PC", "verified", 150),
               self.r("9002.01", "APC", "verified", 30, True, assumed=True)]
        g = T.grade(res)
        self.assertEqual(g["C1"]["verdict"], "PASS")
        self.assertEqual(g["C2"]["verdict"], "PASS")
        self.assertEqual(g["N1"]["verdict"], "PASS")
        self.assertEqual(g["D1"]["open_bd_robust"], ["9000.01"])
        self.assertIn("9002.01", g["D1"]["open_bd_any"])
        self.assertEqual(g["D1"]["verdict"], "PASS")
        self.assertEqual(g["D2"]["verdict"], "FAIL")

    def test_c2_fail_and_unusable(self):
        res = [self.r("100.01", "KP", "verified", 20, pl=True, lo2=14)]
        self.assertEqual(T.grade(res)["C2"]["verdict"], "FAIL")
        u = self.r("1.01", "PC", "verified", 40, True)
        u["ephem_ok"] = False
        self.assertEqual(T.grade([u])["D1"]["verdict"], "FAIL")


if __name__ == "__main__":
    unittest.main()
