# SPDX-License-Identifier: Apache-2.0
# Synthetic-data tests for dr4_ecc_eclipse.py (MV2, Munim, Inc.; made with AI agents working in his name). No network.
import math
import unittest

import dr4_ecc_eclipse as M

TSV = "\n".join([
    "#RESOURCE=yCat_22580016",
    "#Table J_ApJS_258_16_tess-ebs:",
    "",
    "\t".join(["TIC", "m_TIC", "RAJ2000", "DEJ2000", "pmRA", "pmDE", "Tmag", "Per", "Morph",
               "Phip-2g", "Phis-2g", "Phip-pf", "Phis-pf"]),
    "\t".join(["", "", "deg", "deg", "mas/yr", "mas/yr", "mag", "d", "", "", "", "", ""]),
    "\t".join(["----------"] * 13),
    "\t".join(["0387178621", "1", "140.41", "-55.90", "-4.2", "4.2", "11.1", "8.18", "0.30",
               "9.462e-05", "5.064e-01", "1.001", "1.508"]),
    "\t".join(["0000000002", "2", "10.0", "10.0", "", "", "10.0", "3.0", "0.30", "0.0", "0.6", "", ""]),
    "\t".join(["0000000003", "1", "20.0", "20.0", "", "", "10.0", "4.0", "0.30", "0.0", "", "", ""]),
    "\t".join(["0000000004", "1", "30.0", "30.0", "", "", "10.0", "5.0", "0.80", "0.0", "0.55", "", ""]),
    "\t".join(["0000000005", "1", "40.0", "40.0", "", "", "10.0", "6.0", "0.20", "", "", "0.25", "0.95"]),
])


class TestGeometry(unittest.TestCase):
    def test_circular_is_half(self):
        for w in (0.0, 37.0, 123.0, 300.0):
            self.assertAlmostEqual(M.dphi_gaia(0.0, w), 0.5, places=12)

    def test_matches_sterne_value_used_for_ucac4(self):
        # a3_tess.py (Sterne's closed formula) gives 0.7112075 for the Gaia DR3 orbit of UCAC4 468-115332
        self.assertAlmostEqual(M.dphi_gaia(0.41045110978713456, 36.987113979867374), 0.7112075, delta=1e-4)

    def test_omega_flip_mirrors(self):
        for e, w in ((0.3, 20.0), (0.1, 250.0), (0.6, 91.0)):
            self.assertAlmostEqual(M.dphi_gaia(e, w + 180.0), 1.0 - M.dphi_gaia(e, w), places=9)

    def test_ecosw_zero_gives_half(self):
        self.assertAlmostEqual(M.dphi_gaia(0.5, 90.0), 0.5, places=9)

    def test_small_e_first_order(self):
        e, w = 0.02, 0.0
        self.assertAlmostEqual(M.dphi_gaia(e, w) - 0.5, 2 * e * math.cos(math.radians(w)) / math.pi, delta=1e-4)

    def test_u_gaia_mc(self):
        p, s = M.u_gaia(0.3, 0.05, 30.0, 10.0, seed=1, n=500)
        self.assertGreater(p, 0.1)
        self.assertGreater(s, 0.0)
        p0, s0 = M.u_gaia(0.0, None, 0.0, None, seed=1)
        self.assertAlmostEqual(p0, 0.0, places=12)
        self.assertEqual(s0, 0.0)


class TestCatalogue(unittest.TestCase):
    def test_parse_and_records(self):
        rows = M.parse_vizier_tsv(TSV)
        ebs = M.eb_records(rows)
        tics = [e["tic"] for e in ebs]
        self.assertEqual(tics, ["387178621", "3", "4", "5"])   # m_TIC 2 dropped, units line dropped
        a = ebs[0]
        self.assertAlmostEqual(a["dphi_t"], 0.5064 - 9.462e-05, places=9)
        self.assertAlmostEqual(a["u_t"], 0.0064 - 9.462e-05, places=9)
        self.assertAlmostEqual(a["sig_t"], 0.002, places=12)            # 2g and pf differ by < floor
        self.assertIsNone(ebs[1]["u_t"])                                  # no secondary
        self.assertAlmostEqual(ebs[3]["dphi_t"], 0.70, places=9)          # polychain only
        self.assertAlmostEqual(ebs[3]["sig_t"], M.SIG_T_SINGLE)
        sel = M.select_ebs(ebs)
        self.assertEqual([e["tic"] for e in sel], ["387178621", "5"])     # morph 0.8 and no-secondary dropped

    def test_propagate(self):
        ra, dec = M.propagate(10.0, 0.0, 3600.0, -3600.0, 1.0)
        self.assertAlmostEqual(ra, 10.001, places=9)
        self.assertAlmostEqual(dec, -0.001, places=9)
        self.assertEqual(M.propagate(1.0, 2.0, None, 5.0, 10.0), (1.0, 2.0))


def eb(tic, per, u_t, sig_t=0.002):
    return {"tic": tic, "per": per, "u_t": u_t, "sig_t": sig_t, "tmag": 10.0, "morph": 0.3, "dphi_t": 0.5 + u_t}


def gaia(tic, per, e, ee, w, we, st="SB1", dist=0.5):
    return {"tic": tic, "period": per, "eccentricity": e, "eccentricity_error": ee, "arg_periastron": w,
            "arg_periastron_error": we, "solution_type": st, "dist_arcsec": dist, "source_id": "9" + tic}


class TestCompareGrade(unittest.TestCase):
    def test_best_per_tic(self):
        b = M.best_per_tic([gaia("1", 3.0, 0, None, None, None, dist=2.0), gaia("1", 5.0, 0, None, None, None, dist=1.0)])
        self.assertEqual(b["1"]["period"], 5.0)

    def test_compare(self):
        sel = [eb("1", 3.0, 0.0), eb("2", 6.0, 0.05), eb("3", 4.0, 0.0)]
        best = {"1": gaia("1", 3.001, 0.0, None, None, None, st="SB1C"),
                "2": gaia("2", 6.0, 0.3, 0.02, 40.0, 5.0),
                "3": gaia("3", 8.0, 0.2, 0.02, 0.0, 5.0)}
        c = {r["tic"]: r for r in M.compare(sel, best)}
        self.assertTrue(c["1"]["period_match"])
        self.assertFalse(c["1"]["free_e"])
        self.assertAlmostEqual(c["1"]["d"], 0.0, places=12)
        self.assertTrue(c["2"]["free_e"])
        self.assertGreater(c["2"]["d"], 0.0)
        self.assertFalse(c["3"]["period_match"])
        self.assertIsNone(c["3"]["z"])

    def _rec(self, tic, z, d, per=5.0, ecl=False):
        return {"tic": tic, "z": z, "d": d, "per_gaia": per, "period_match": True, "free_e": True,
                "eclipsing_solution": ecl, "solution_type": "EclipsingSpectroSB1" if ecl else "SB1", "e": 0.1,
                "e_err": 0.01, "omega": 10.0, "u_g": 0.02, "source_id": "9" + tic, "u_t": 0.01, "ratio": 1.0}

    def test_grade_pass_paths(self):
        comp4 = [self._rec(str(i), (i % 7 - 3) * 1.0, 0.01 if i % 4 else -0.01) for i in range(40)]
        comp4 += [self._rec("e%d" % i, 0.1, 0.001, ecl=True) for i in range(12)]
        comp3 = [self._rec(str(i), 10.0, 0.02) for i in range(25)]
        g = M.grade(comp4, comp3)
        self.assertEqual(g["C1"]["verdict"], "PASS")
        self.assertEqual(g["Q1"]["verdict"], "PASS")       # robust sd of -3..3 spread > 1.5
        self.assertEqual(g["Q2"]["n_gaia_larger"], 30)
        self.assertEqual(g["Q2"]["verdict"], "PASS")       # 30 of 40, p ~ 0.001
        self.assertEqual(g["Q3"]["verdict"], "PASS")       # DR4 |z| <= 3 vs DR3 10
        self.assertNotIn("convention_suspect", g["Q1"])

    def test_grade_fail_and_suspect(self):
        comp4 = [self._rec(str(i), 0.1 * (i % 3), -0.01) for i in range(40)]
        comp4 += [self._rec("e%d" % i, 9.0, 0.05, ecl=True) for i in range(12)]
        g = M.grade(comp4, [])
        self.assertEqual(g["C1"]["verdict"], "FAIL")
        self.assertEqual(g["Q1"]["verdict"], "FAIL")
        self.assertEqual(g["Q2"]["verdict"], "FAIL")
        self.assertEqual(g["Q3"]["verdict"], "not gradable")
        self.assertTrue(g["Q1"]["convention_suspect"])

    def test_not_gradable_small(self):
        g = M.grade([self._rec("1", 1.0, 0.01)], [])
        self.assertEqual(g["Q1"]["verdict"], "not gradable")
        self.assertEqual(g["C1"]["verdict"], "not gradable")

    def test_binom(self):
        self.assertAlmostEqual(M.binom_sf(10, 10), 1 / 1024.0)
        self.assertAlmostEqual(M.binom_sf(0, 5), 1.0)
        self.assertLess(M.binom_sf(30, 40), 0.01)

    def test_report(self):
        comp = [self._rec("1", 6.0, 0.02), self._rec("2", 0.5, 0.0)]
        r = M.report(comp, "gaiadr4")
        self.assertEqual(r["n_main"], 2)
        self.assertEqual(len(r["outliers_abs_z_gt5"]), 1)
        self.assertEqual(r["period_ratio_counts"]["1"], 2)


if __name__ == "__main__":
    unittest.main()
