# test_toi2836_rvfit.py - pins toi2836_rvfit.py to the values computed on 2 Dec 2026 without it
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
"""The reference values below were computed before this code existed: the phases and the weighted sums
Sw, Sws, Swc, Sw cos(2x), Sw sin(2x), Swv, Swvs, Swvv by ADQL arithmetic on the ARI Heidelberg Gaia TAP
service (inputs rounded to 4 decimals in velocity/error and 6 in phase), Swvc and the 3x3 solution by hand.
Tolerances allow for that rounding."""
import math
import os
import random
import unittest

import toi2836_rvfit as m

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "data", "dr4-transit-orbits", "toi2836_epoch_rv.csv")


class PhaseTests(unittest.TestCase):
    def test_phases_match_adql(self):
        rows = m.load(CSV)
        self.assertEqual(len(rows), 39)
        self.assertTrue(all(r["valid"] for r in rows))
        want = {0: 0.9357878831630987, 1: 0.35165742337124073, 7: 0.5047010708221991,
                17: 0.023834036070856945, 38: 0.9189607874778118}
        for i, p in want.items():
            self.assertAlmostEqual(m.phase(rows[i]["t"]), p, places=5)


class FitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = m.load(CSV)
        cls.res = m.fit(cls.rows)

    def test_sums_match_adql(self):
        s = self.res["sums"]
        self.assertAlmostEqual(s["sw"], 5.024058737958737, delta=0.003)
        self.assertAlmostEqual(s["sws"], 0.26015837122601404, delta=0.003)
        self.assertAlmostEqual(s["swc"], -0.1260156779832432, delta=0.003)
        self.assertAlmostEqual(s["swv"], 130.1874036176006, delta=0.05)
        self.assertAlmostEqual(s["swvs"], -13.585790176723837, delta=0.05)
        self.assertAlmostEqual(s["swvv"], 3575.729618635299, delta=1.0)
        self.assertAlmostEqual(s["swvc"], -0.13805, delta=0.05)
        # Sw sin^2 = (Sw - Sw cos 2x)/2, Sw sin cos = Sw sin 2x / 2
        self.assertAlmostEqual(s["swss"], (5.024058737958737 - 0.10706613002378434) / 2.0, delta=0.003)
        self.assertAlmostEqual(s["swsc"], -1.0644983109097597 / 2.0, delta=0.003)

    def test_orbit_solution(self):
        r = self.res
        self.assertAlmostEqual(r["gamma_kms"], 26.3362, delta=0.03)
        self.assertAlmostEqual(r["K_kms"], 8.4229, delta=0.03)
        self.assertAlmostEqual(r["K_err_kms"], 0.6541, delta=0.01)
        self.assertAlmostEqual(r["b_kms"], -0.5076, delta=0.03)
        self.assertAlmostEqual(r["b_err_kms"], 0.6390, delta=0.01)
        self.assertAlmostEqual(r["K_free_phase_kms"], 8.4381, delta=0.03)
        self.assertAlmostEqual(r["rv_conjunction_minus_tess_transit_hours"], -0.744, delta=0.05)
        self.assertAlmostEqual(r["rv_conjunction_error_hours"], 0.937, delta=0.02)
        self.assertAlmostEqual(r["chi2"], 32.585, delta=0.3)
        self.assertEqual(r["dof"], 36)
        self.assertAlmostEqual(r["chi2_constant_only"], 202.21, delta=0.5)

    def test_consistent_with_gaia_pipeline(self):
        # Gaia DR4 nss_two_body_orbit: K1 = 8.6053 +- 0.6968 km/s, gamma = 26.2472 km/s
        self.assertLess(abs(self.res["K_kms"] - 8.6053) / 0.6968, 1.0)
        self.assertLess(abs(self.res["gamma_kms"] - 26.2472), 0.5)

    def test_bary_correction_is_negligible(self):
        rb = m.fit(self.rows, use_bary=True)
        # the correction is at most 0.0038 d = 0.0012 in phase, so b moves by at most K * 0.0074 rad ~ 0.06
        self.assertLess(abs(rb["K_kms"] - self.res["K_kms"]), 0.1)
        self.assertLess(abs(rb["b_kms"] - self.res["b_kms"]), 0.1)


class MassTests(unittest.TestCase):
    def test_gaia_pipeline_mass_reproduced(self):
        # dr4_transit_orbits 0.1.0: Gaia K, e = 0.0517 -> 78.16 MJup
        self.assertAlmostEqual(m.companion_mass_mjup(8.605329819489175, 3.2380373482152165, 1.322, 0.051725910351630267),
                               78.16, delta=0.05)

    def test_fixed_ephemeris_mass(self):
        doc = m.run(m.load(CSV))
        ms = doc["mass"]
        self.assertAlmostEqual(ms["m2_mjup"], 76.55, delta=0.3)
        self.assertAlmostEqual(ms["m2_mjup_K_minus_1sigma"], 70.40, delta=0.4)
        self.assertAlmostEqual(ms["m2_mjup_K_plus_1sigma"], 82.72, delta=0.4)
        self.assertAlmostEqual(ms["m2_mjup_host_minus_1sigma"], 68.16, delta=0.3)
        self.assertAlmostEqual(ms["m2_mjup_host_plus_1sigma"], 84.48, delta=0.3)

    def test_binned_means(self):
        b = m.binned(m.load(CSV))
        self.assertEqual(sum(x["n"] for x in b), 39)
        self.assertEqual([x["n"] for x in b], [3, 3, 3, 10, 1, 4, 3, 3, 2, 7])
        want = [23.811, 17.438, 18.607, 20.882, 24.292, 27.167, 36.196, 34.001, 32.331, 29.312]
        for x, w in zip(b, want):
            self.assertAlmostEqual(x["rv_mean_kms"], w, delta=0.02)


class SyntheticTests(unittest.TestCase):
    def test_recovers_injected_orbit(self):
        rng = random.Random(7)
        rows = []
        for i in range(60):
            t = 1700.0 + 31.7 * i + rng.random()
            th = 2 * math.pi * m.phase(t)
            rows.append({"t": t, "v": 10.0 - 5.0 * math.sin(th) + rng.gauss(0, 0.5), "e": 0.5,
                         "valid": True, "bary_ns": 0.0})
        r = m.fit(rows)
        self.assertAlmostEqual(r["K_kms"], 5.0, delta=0.3)
        self.assertLess(abs(r["b_kms"]), 0.3)
        self.assertAlmostEqual(r["gamma_kms"], 10.0, delta=0.2)

    def test_quarter_phase_shift_shows_in_b(self):
        rows = []
        for i in range(40):
            t = 1700.0 + 17.3 * i
            th = 2 * math.pi * m.phase(t)
            rows.append({"t": t, "v": -5.0 * math.sin(th - math.pi / 2), "e": 1.0, "valid": True, "bary_ns": 0.0})
        r = m.fit(rows)
        self.assertAlmostEqual(r["b_kms"], 5.0, delta=1e-6)
        self.assertAlmostEqual(r["K_kms"], 0.0, delta=1e-6)


if __name__ == "__main__":
    unittest.main()
