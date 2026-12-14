# SPDX-License-Identifier: Apache-2.0
# Tests for transit_astro_orbits.py (MV2, Munim, Inc.; made with AI agents working in MV2's name).
import math
import unittest

import transit_astro_orbits as T


def orbit(p, inc, typ="Orbital", sig=10.0):
    return {"period": str(p), "inclination": str(inc), "solution_type": typ, "significance": str(sig),
            "semi_major_axis": "0.1", "parallax": "5"}


def toi(sid, p, disp="PC"):
    return {"toi": "1.01", "tic": "1", "disp": disp, "ra": 1.0, "dec": 1.0, "tmag": 10.0, "P": p, "source_id": sid,
            "st_logg": None, "st_rad": None, "rade": 10.0, "depth_ppm": 1000.0, "dur_h": 3.0}


class TestPure(unittest.TestCase):
    def test_fnum(self):
        self.assertEqual(T.fnum("1.5"), 1.5)
        self.assertIsNone(T.fnum(""))
        self.assertIsNone(T.fnum("nan"))
        self.assertIsNone(T.fnum(None))

    def test_angsep(self):
        self.assertAlmostEqual(T.angsep_arcsec(10.0, 0.0, 10.0, 1.0 / 3600.0), 1.0, places=6)
        self.assertAlmostEqual(T.angsep_arcsec(10.0, 60.0, 10.0 + 2.0 / 3600.0, 60.0), 1.0, places=3)

    def test_host_mass(self):
        self.assertAlmostEqual(T.host_mass(4.438, 1.0), 1.0, places=9)
        self.assertIsNone(T.host_mass(None, 1.0))
        self.assertIsNone(T.host_mass(2.0, 0.1))

    def test_keep_toi(self):
        r = T.norm_toi({"toi": "1.01", "tfopwg_disp": "FA", "ra": "1", "dec": "2", "pl_orbper": "3"})
        self.assertFalse(T.keep_toi(r))
        r = T.norm_toi({"toi": "1.01", "tfopwg_disp": "PC", "ra": "1", "dec": "2", "pl_orbper": "3"})
        self.assertTrue(T.keep_toi(r))
        r = T.norm_toi({"toi": "1.01", "tfopwg_disp": "PC", "ra": "1", "dec": "2", "pl_orbper": ""})
        self.assertFalse(T.keep_toi(r))

    def test_batch_query(self):
        q = T.batch_query([{"ra": 1.0, "dec": 2.0}, {"ra": 3.0, "dec": -4.0}])
        self.assertTrue(q.startswith("SELECT source_id,ra,dec,phot_g_mean_mag,parallax,ruwe FROM gaiadr4.gaia_source"))
        self.assertEqual(q.count("CONTAINS"), 2)
        self.assertIn(" OR ", q)

    def test_assign_and_pick(self):
        t = [{"ra": 10.0, "dec": 0.0}]
        rows = [{"source_id": "1", "ra": "10.0", "dec": str(2.0 / 3600.0), "phot_g_mean_mag": "11.0"},
                {"source_id": "2", "ra": "10.0", "dec": str(4.0 / 3600.0), "phot_g_mean_mag": "9.5"},
                {"source_id": "3", "ra": "10.0", "dec": str(9.0 / 3600.0), "phot_g_mean_mag": "10.0"}]
        mine = T.assign(t, rows)[0]
        self.assertEqual(sorted(m["source_id"] for m in mine), ["1", "2"])
        self.assertEqual(T.pick_gaia(mine, 10.5)["source_id"], "2")
        self.assertEqual(T.pick_gaia(mine, 12.5)["source_id"], "1")
        self.assertIsNone(T.pick_gaia(mine, 20.0))

    def test_choose_solution(self):
        lst = [{"solution_type": "SB1", "period": "5", "inclination": ""},
               orbit(5, 80, "OrbitalAlternative", 50), orbit(5, 85, "Orbital", 7)]
        self.assertEqual(T.choose_solution(lst)["solution_type"], "Orbital")
        self.assertIsNone(T.choose_solution([{"solution_type": "SB1", "period": "5", "inclination": ""}]))
        two = [orbit(5, 80, "Orbital", 5), orbit(6, 80, "Orbital", 9)]
        self.assertEqual(T.choose_solution(two)["period"], "6")

    def test_period_factor(self):
        self.assertEqual(T.period_factor(10.05, 10.0), 1.0)
        self.assertIsNone(T.period_factor(10.2, 10.0))
        self.assertEqual(T.period_factor(20.1, 10.0), 2.0)
        self.assertEqual(T.period_factor(5.02, 10.0), 0.5)
        self.assertIsNone(T.period_factor(None, 10.0))
        self.assertIsNone(T.period_factor(10.0, 0.0))

    def test_abs_cos(self):
        self.assertAlmostEqual(T.abs_cos_i(90.0), 0.0, places=12)
        self.assertAlmostEqual(T.abs_cos_i(180.0), 1.0, places=12)
        self.assertTrue(T.abs_cos_i(84.32) < T.COS_EDGE)
        self.assertFalse(T.abs_cos_i(70.0) < T.COS_EDGE)

    def test_m2_dark_matches_gaia(self):
        # TOI-6852 (Gaia DR4 4744209712543109376), OrbitalAlternative row; Gaia's own m2_dark is 100.38798 MJup
        m2 = T.m2_dark_mjup(0.07501880130151906, 5.404039269763165, 16.72675052255571, 0.7350088)
        self.assertAlmostEqual(m2, 100.39, delta=1.0)
        self.assertIsNone(T.m2_dark_mjup(None, 5.0, 10.0, 1.0))
        self.assertIsNone(T.m2_dark_mjup(0.1, -1.0, 10.0, 1.0))

    def test_m2_dark_roundtrip(self):
        # Sun + 1 Jupiter at 1 AU-ish: a_star = a * m/(M+m); choose M2 = 0.05 Msun, M1 = 1, P = 1 yr
        m1, m2 = 1.0, 0.05
        a = (m1 + m2) ** (1.0 / 3.0)
        a_star = a * m2 / (m1 + m2)
        got = T.m2_dark_mjup(a_star * 10.0, 10.0, 365.25, m1)
        self.assertAlmostEqual(got, m2 * T.MSUN_MJUP, delta=0.01)

    def test_binom_tail(self):
        self.assertAlmostEqual(T.binom_tail(0, 5, 0.3), 1.0)
        self.assertAlmostEqual(T.binom_tail(3, 3, 0.5), 0.125)
        self.assertAlmostEqual(T.binom_tail(1, 2, 0.5), 0.75)
        self.assertEqual(T.binom_tail(1, 0, 0.5), 1.0)

    def test_match_rows_one_per_star(self):
        tois = [toi("a", 10.0), toi("a", 10.0), toi("b", 3.0), toi("c", 7.0), toi(None, 5.0)]
        orb = {"a": orbit(10.02, 89), "b": orbit(6.01, 88), "c": orbit(9.0, 50)}
        m = T.match_rows(tois, orb, T.FACTORS)
        self.assertEqual([(r["source_id"], f) for r, _, f in m], [("a", 1.0), ("b", 2.0)])

    def test_grade_pass(self):
        real = [(toi(str(i), 10.0), orbit(10.0, 88.0), 1.0) for i in range(12)]
        nulls = [[], [(toi("x", 1.0), orbit(1.0, 30.0), 1.0)], []]
        g = T.grade(real, nulls)
        self.assertEqual(g["M1"]["verdict"], "PASS")
        self.assertEqual(g["G1"]["verdict"], "PASS")
        self.assertEqual(g["G1"]["edge_on"], 12)
        self.assertEqual(g["G2"]["verdict"], "not gradable")

    def test_grade_fail_isotropic(self):
        incs = [10, 30, 45, 60, 70, 80, 89, 100, 120, 135, 150, 170]
        real = [(toi(str(i), 10.0), orbit(10.0, x), 1.0) for i, x in enumerate(incs)]
        g = T.grade(real, [[], [], []])
        self.assertEqual(g["G1"]["edge_on"], 3)          # 80, 89 and 100 degrees
        self.assertEqual(g["G1"]["verdict"], "FAIL")

    def test_grade_small(self):
        real = [(toi(str(i), 10.0), orbit(10.0, 90.0), 1.0) for i in range(4)]
        g = T.grade(real, [[], [], []])
        self.assertEqual(g["M1"]["verdict"], "FAIL")
        self.assertEqual(g["G1"]["verdict"], "not gradable")

    def test_by_disposition(self):
        real = [(toi("a", 1.0, "PC"), orbit(1.0, 90), 1.0), (toi("b", 1.0, "FP"), orbit(1.0, 20), 1.0)]
        self.assertEqual(T.by_disposition(real), {"FP": {"n": 1, "edge_on": 0}, "PC": {"n": 1, "edge_on": 1}})

    def test_control_fraction(self):
        self.assertAlmostEqual(T.P0_CONTROL, 0.17704, places=4)
        self.assertAlmostEqual(math.cos(math.radians(78.463)), 0.2, places=3)


if __name__ == "__main__":
    unittest.main()
