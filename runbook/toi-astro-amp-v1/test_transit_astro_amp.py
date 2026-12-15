# SPDX-License-Identifier: Apache-2.0
# Tests of the pure functions of transit_astro_amp.py (no network). Made with AI agents working in MV2's name.
import math
import unittest

import transit_astro_amp as A


def row(toi, group, k_ast, k_rv, k_sig, sig, usable=True, st=None):
    return {"toi": toi, "group": group, "solution_type": st or ("Orbital" if group == "astro_only" else
                                                                "AstroSpectroSB1"),
            "significance": sig, "usable": usable, "K_ast0_kms": k_ast, "K_ast_e_kms": k_ast, "K_rv_kms": k_rv,
            "K_rv_err_kms": (abs(k_rv) / k_sig) if k_sig else 1.0, "K_sig": k_sig}


class TestAmplitude(unittest.TestCase):
    def test_k_ast0_toi6852(self):
        # a0 0.075078 mas, parallax 5.40419 mas, i 84.322 deg, P 16.72674 d -> about 9.0 km/s
        k = A.k_ast0(0.07507756853746855, 5.40418662526948, 84.32196487054476, 16.72674265497783)
        self.assertAlmostEqual(k, 8.99, delta=0.03)

    def test_k_ast0_scaling(self):
        k1 = A.k_ast0(1.0, 10.0, 90.0, 10.0)
        self.assertAlmostEqual(k1, 2.0 * math.pi * 1731.4568 * 0.1 / 10.0, delta=0.01)
        self.assertAlmostEqual(A.k_ast0(2.0, 10.0, 90.0, 10.0), 2.0 * k1, places=9)
        self.assertAlmostEqual(A.k_ast0(1.0, 10.0, 30.0, 10.0), 0.5 * k1, places=9)
        self.assertAlmostEqual(A.k_ast0(1.0, 10.0, 150.0, 10.0), 0.5 * k1, places=9)

    def test_k_ast0_missing(self):
        self.assertIsNone(A.k_ast0(None, 1.0, 90.0, 1.0))
        self.assertIsNone(A.k_ast0(1.0, 0.0, 90.0, 1.0))
        self.assertIsNone(A.k_ast0(1.0, 1.0, 90.0, 0.0))

    def test_k_ast_e(self):
        self.assertAlmostEqual(A.k_ast_e(10.0, 0.0), 10.0)
        self.assertAlmostEqual(A.k_ast_e(10.0, 0.6), 12.5)
        self.assertIsNone(A.k_ast_e(10.0, 1.0))
        self.assertIsNone(A.k_ast_e(None, 0.1))
        self.assertIsNone(A.k_ast_e(10.0, None))

    def test_select_rows(self):
        base = {"kind": "real", "toi": "6852.01", "tic": "1", "disp": "PC", "source_id": "42", "G": "13.1",
                "factor": "1.0", "solution_type": "Orbital", "P_tess": "16.738", "P_orb": "16.727",
                "inclination": "84.3", "inclination_error": "7.8", "e": "0.19", "a0_mas": "0.075",
                "a0_err_mas": "0.011", "parallax": "5.4", "significance": "6.76", "K_kms": "", "m1": "0.71",
                "m2_dark_mjup": "98.4"}
        rows = [dict(base),
                dict(base, kind="null_0.7373"),
                dict(base, factor="2.0"),
                dict(base, solution_type="EclipsingBinary"),
                dict(base, a0_mas=""),
                dict(base, toi="665.01", solution_type="AstroSpectroSB1", K_kms="12.3"),
                dict(base, toi="9.01", solution_type="OrbitalAlternative")]
        out = A.select_rows(rows)
        self.assertEqual([r["toi"] for r in out], ["6852.01", "665.01", "9.01"])
        self.assertEqual([r["group"] for r in out], ["astro_only", "astro_spectro", "astro_only"])
        self.assertIsNone(out[0]["K_gaia_sb1_kms"])
        self.assertAlmostEqual(out[1]["K_gaia_sb1_kms"], 12.3)
        self.assertAlmostEqual(out[0]["significance"], 6.76)

    def test_phase_err(self):
        self.assertIsNone(A.phase_err_orbits([100.0], 10.0, None, 0.0, 0.01))
        self.assertIsNone(A.phase_err_orbits([], 10.0, 0.001, 0.0, 0.01))
        # Gaia time 1802.5 + 1000 -> BTJD 1000; t0 = 0; 100 cycles of P = 10
        pe = A.phase_err_orbits([2802.5], 10.0, 0.001, 0.0, 0.02)
        self.assertAlmostEqual(pe, 100 * 0.001 / 10.0 + 0.02 / 10.0, places=9)

    def test_median(self):
        self.assertIsNone(A.median([]))
        self.assertEqual(A.median([3.0, 1.0, 2.0]), 2.0)
        self.assertEqual(A.median([4.0, 1.0, 2.0, 3.0]), 2.5)

    def test_ranks_ties(self):
        self.assertEqual(A.ranks([10.0, 30.0, 20.0]), [1.0, 3.0, 2.0])
        self.assertEqual(A.ranks([5.0, 5.0, 1.0, 9.0]), [2.5, 2.5, 1.0, 4.0])

    def test_spearman(self):
        self.assertAlmostEqual(A.spearman([1, 2, 3, 4], [10, 20, 35, 50]), 1.0)
        self.assertAlmostEqual(A.spearman([1, 2, 3, 4], [9, 7, 5, 1]), -1.0)
        self.assertIsNone(A.spearman([1, 2], [1, 2]))
        self.assertIsNone(A.spearman([1, 1, 1], [1, 2, 3]))

    def test_mann_whitney(self):
        hi = [2.0, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7]
        lo = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7]
        self.assertLess(A.mann_whitney_greater(hi, lo), 0.001)
        self.assertGreater(A.mann_whitney_greater(lo, hi), 0.999)
        same = A.mann_whitney_greater([1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0])
        self.assertTrue(0.4 < same < 0.7)
        self.assertIsNone(A.mann_whitney_greater([], [1.0]))

    def test_grade_pass(self):
        res = []
        for i in range(10):          # low significance, astrometry too large by 30%
            k = 10.0 + i
            res.append(row("L%d" % i, "astro_only", 1.3 * k, k, 8.0, 7.0))
        for i in range(10):          # high significance, right-sized
            k = 20.0 + 2 * i
            res.append(row("H%d" % i, "astro_only", (1.0 + 0.01 * i) * k, k, 12.0, 25.0))
        res.append(row("S1", "astro_spectro", 30.0, 30.0, 20.0, 40.0))
        res.append(row("U1", "astro_only", 30.0, 3.0, 20.0, 40.0, usable=False))
        g = A.grade(res)
        self.assertEqual(g["A1"]["n"], 20)
        self.assertEqual(g["A1"]["verdict"], "PASS")
        self.assertEqual(g["A2"]["verdict"], "PASS")
        self.assertEqual(g["A3"]["n"], 20)
        self.assertEqual(g["A3"]["verdict"], "PASS")
        self.assertEqual(g["A4"]["n_low_sig"], 10)
        self.assertEqual(g["A4"]["n_high_sig"], 10)
        self.assertEqual(g["A4"]["verdict"], "PASS")
        self.assertEqual(g["E_astro_spectro"]["n_ratio"], 1)
        self.assertEqual(len(g["E_rows"]), 20)

    def test_grade_fail_and_not_gradable(self):
        res = []
        for i in range(16):          # velocities show nothing: K_sig 1, random order
            res.append(row("N%d" % i, "astro_only", 10.0 + i, 5.0 - 0.3 * ((i * 7) % 16), 1.0, 8.0))
        g = A.grade(res)
        self.assertEqual(g["A1"]["verdict"], "FAIL")
        self.assertEqual(g["A3"]["verdict"], "not gradable")
        self.assertEqual(g["A4"]["verdict"], "not gradable")
        g2 = A.grade(res[:5])
        self.assertEqual(g2["A1"]["verdict"], "not gradable")
        self.assertEqual(g2["A2"]["verdict"], "not gradable")
        self.assertEqual(A.grade([])["A1"]["verdict"], "not gradable")

    def test_grade_scale_fail(self):
        res = [row("B%d" % i, "astro_only", 2.0 * (10.0 + i), 10.0 + i, 10.0, 20.0) for i in range(12)]
        g = A.grade(res)
        self.assertEqual(g["A3"]["verdict"], "FAIL")
        self.assertAlmostEqual(g["A3"]["median_q"], 2.0)
        self.assertEqual(g["A4"]["verdict"], "not gradable")


if __name__ == "__main__":
    unittest.main()
