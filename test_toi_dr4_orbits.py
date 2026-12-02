# test_toi_dr4_orbits.py - offline tests of the frozen rules in toi_dr4_orbits.py
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
import unittest

import toi_dr4_orbits as m


class RuleTests(unittest.TestCase):
    def test_match_ratio(self):
        self.assertEqual(m.match_ratio(3.2379325, 3.2380373), 1.0)
        self.assertEqual(m.match_ratio(2.0, 1.0005), 2.0)
        self.assertEqual(m.match_ratio(1.0, 2.0011), 0.5)
        self.assertIsNone(m.match_ratio(1.0, 1.01))
        self.assertIsNone(m.match_ratio(None, 1.0))

    def test_host_mass(self):
        self.assertAlmostEqual(m.host_mass(4.438, 1.0), 1.0, places=6)
        self.assertAlmostEqual(m.host_mass(4.138, 2.0), 4.0 * 10 ** -0.3, places=6)
        self.assertIsNone(m.host_mass(None, 1.0))

    def test_mass_reproduces_toi2836(self):
        self.assertAlmostEqual(m.companion_mass_mjup(8.605329819489175, 3.2380373482152165, 1.322, 0.0517259),
                               78.16, delta=0.05)
        self.assertAlmostEqual(m.companion_mass_mjup(1.8085507730507389, 0.9414783416870856, 1.24), 10.12, delta=0.05)

    def test_classify(self):
        self.assertEqual(m.classify(5.0), "planet-mass")
        self.assertEqual(m.classify(40.0), "brown-dwarf")
        self.assertEqual(m.classify(80.0), "star")
        self.assertEqual(m.classify(None), "unknown")

    def test_conj_timing_toi2836(self):
        # dr4_transit_orbits 0.1.0: conjunction 0.0484 d (0.0149 orbits) before the TESS transit
        x = m.conj_minus_transit_orbits(3.2380373482152165, 0.051725910351630267, 70.74366456456066,
                                        -0.012181674737792038, 2251.668032, 3.2379325)
        self.assertAlmostEqual(x, -0.0149, delta=0.001)

    def test_sexagesimal(self):
        self.assertAlmostEqual(m.sexa_to_deg("08:05:55.757", True), 121.482321, places=4)
        self.assertAlmostEqual(m.sexa_to_deg("-30:56:18.54", False), -30.938483, places=4)
        self.assertAlmostEqual(m.sexa_to_deg("121.5", True), 121.5)

    def test_disp_open(self):
        self.assertTrue(m.disp_open("PC"))
        self.assertTrue(m.disp_open(""))
        self.assertTrue(m.disp_open(None))
        self.assertFalse(m.disp_open("FP"))
        self.assertFalse(m.disp_open("CP"))


class NullTests(unittest.TestCase):
    def test_shuffle_null_small_for_unrelated_periods(self):
        tp = [1.0 + 0.37 * i for i in range(200)]
        op = [1.0 + 0.37 * i for i in range(200)]      # all match before shuffling
        null = m.shuffle_null(tp, op, n=200)
        self.assertLess(null, 3.0)
        self.assertEqual(sum(1 for a, b in zip(tp, op) if m.match_ratio(a, b)), 200)

    def test_deterministic(self):
        tp = [1.1, 2.2, 3.3, 4.4]
        op = [2.2, 1.1, 4.4, 3.3]
        self.assertEqual(m.shuffle_null(tp, op, n=50), m.shuffle_null(tp, op, n=50))


class BuildAndGradeTests(unittest.TestCase):
    def test_build_and_grade_synthetic(self):
        tois = [
            {"toi": "2836.01", "tic": "144628120", "tfopwg_disp": "PC", "ra": 1.0, "dec": 1.0, "period": 3.2379325,
             "t0_bjd": 2459251.668032, "rp_re": 11.2, "tmag": 11.3, "rstar": 1.19, "logg": 4.408, "teff": 6434},
            {"toi": "100.01", "tic": "1", "tfopwg_disp": "PC", "ra": 2.0, "dec": 2.0, "period": 2.0,
             "t0_bjd": None, "rp_re": 20.0, "tmag": 10.0, "rstar": 1.0, "logg": 4.438, "teff": 5800},
            {"toi": "200.01", "tic": "2", "tfopwg_disp": "", "ra": 3.0, "dec": 3.0, "period": 5.0,
             "t0_bjd": None, "rp_re": 10.0, "tmag": 10.0, "rstar": 1.0, "logg": 4.438, "teff": 5800},
            {"toi": "300.01", "tic": "3", "tfopwg_disp": "CP", "ra": 4.0, "dec": 4.0, "period": 0.9414512,
             "t0_bjd": None, "rp_re": 13.0, "tmag": 9.0, "rstar": 1.0, "logg": 4.5, "teff": 6400},
        ]
        grows = [
            {"toi": "2836.01", "source_id": 5595993948897473280, "period": 3.2380373482152165,
             "semi_amplitude_primary": 8.605, "semi_amplitude_primary_error": 0.697, "eccentricity": 0.0517,
             "arg_periastron": 70.74, "t_periastron": -0.01218, "dist_arcsec": 0.1, "g_mag": 11.8, "solution_type": "SB1"},
            {"toi": "100.01", "source_id": 1, "period": 1.0003, "semi_amplitude_primary": 40.0,
             "semi_amplitude_primary_error": 1.0, "eccentricity": 0.0, "dist_arcsec": 0.2, "g_mag": 10.3,
             "solution_type": "SB1"},
            {"toi": "200.01", "source_id": 2, "period": 17.0, "semi_amplitude_primary": 3.0,
             "semi_amplitude_primary_error": 1.0, "eccentricity": 0.0, "dist_arcsec": 0.2, "g_mag": 10.3,
             "solution_type": "SB1"},
            {"toi": "300.01", "source_id": 3, "period": 0.9414783, "semi_amplitude_primary": 1.8086,
             "semi_amplitude_primary_error": 0.18, "eccentricity": 0.0, "dist_arcsec": 0.1, "g_mag": 9.2,
             "solution_type": "SB1"},
        ]
        known = {"3": [{"pl_name": "WASP-18 b", "m": 10.11, "e1": 0.24, "e2": -0.24, "p": 0.9414526}]}
        pairs, matches, controls, null_mean = m.build(tois, grows, known)
        self.assertEqual(len(pairs), 4)
        self.assertEqual(sorted(x["toi"] for x in matches), ["100.01", "2836.01", "300.01"])
        cls = {x["toi"]: x["class"] for x in matches}
        self.assertEqual(cls["2836.01"], "brown-dwarf")
        self.assertEqual(cls["100.01"], "star")
        self.assertEqual(cls["300.01"], "planet-mass")
        self.assertEqual(len(controls), 1)
        self.assertTrue(controls[0]["within_3sigma"])
        g = m.grade(matches, null_mean, controls)
        self.assertEqual(g["P2"]["n_open"], 2)
        self.assertEqual(g["P2"]["verdict"], "FAIL")        # 1 of 2 open matches is stellar
        self.assertEqual(g["P3"]["verdict"], "FAIL")        # TOI-2836 itself does not count
        self.assertEqual(g["P5"]["verdict"], "not gradable")
        t2836 = [x for x in matches if x["toi"] == "2836.01"][0]
        self.assertAlmostEqual(t2836["conj_minus_transit_orbits"], -0.0149, delta=0.002)


if __name__ == "__main__":
    unittest.main()
