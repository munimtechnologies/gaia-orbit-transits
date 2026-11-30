# Apache-2.0. MV2, Munim, Inc. Tests for dr4_which_star.py (synthetic data only, no network).
import os
import tempfile
import unittest

import dr4_which_star as w

BASE_PHASES = (0.2, 0.3, 0.35, -0.2, -0.3, -0.35)


def t_at(cycle, phi):
    return w.T0_BTJD + (cycle + phi) * w.P


def star(m, ecl_dm, n_ecl=4, extra=()):
    """150 baseline epochs (+-0.01 mag, median exactly m) plus n_ecl eclipse-window epochs."""
    ep = []
    for c in range(25):
        for j, ph in enumerate(BASE_PHASES):
            ep.append((t_at(c, ph), m + 0.005 * ((c + j) % 5 - 2)))
    for i, ph in enumerate((0.0, 0.01, -0.01, 0.02)[:n_ecl]):
        ep.append((t_at(100 * (i + 1), ph), m + ecl_dm))
    ep.extend(extra)
    return ep


class TestBasics(unittest.TestCase):
    def test_phase(self):
        self.assertAlmostEqual(w.phase(w.T0_BTJD), 0.0, places=9)
        self.assertAlmostEqual(w.phase(t_at(7, 0.75)), -0.25, places=6)
        self.assertAlmostEqual(w.phase(t_at(-40, 0.3)), 0.3, places=6)

    def test_orbit_number(self):
        self.assertEqual(w.orbit_number(t_at(100, 0.01)), 100)
        self.assertEqual(w.orbit_number(t_at(100, -0.01)), 100)

    def test_circ_dist(self):
        self.assertAlmostEqual(w.circ_dist(-0.49, 0.50523), 0.00477, places=5)
        self.assertAlmostEqual(w.circ_dist(-0.25, 0.25), 0.5, places=9)

    def test_threshold_floor(self):
        d = w.describe(star(10.0, 0.0))
        self.assertEqual(d["n_base"], 150)
        self.assertAlmostEqual(d["m0"], 10.0, places=9)
        self.assertAlmostEqual(d["s"], 1.4826 * 0.005, places=6)
        self.assertAlmostEqual(d["thr"], 0.04, places=9)


class TestVerdicts(unittest.TestCase):
    def test_a_is_eclipser(self):
        r = w.grade(star(9.49, 0.15), star(10.23, 0.01))
        self.assertEqual(r["verdict"], "A_IS_ECLIPSER")
        self.assertTrue(r["W1"] and r["W2"] and r["W3"])
        self.assertEqual(len(r["A"]["ecl_dips"]), 4)
        self.assertAlmostEqual(r["leak_ratio_DB_over_DA"], 0.01 / 0.15, places=3)

    def test_b_involved(self):
        r = w.grade(star(9.49, 0.15), star(10.23, 0.30))
        self.assertEqual(r["verdict"], "B_INVOLVED")
        self.assertEqual(r["b_deep_orbits"], 4)

    def test_a_not_confirmed(self):
        r = w.grade(star(9.49, 0.0), star(10.23, 0.0))
        self.assertFalse(r["W1"])
        self.assertEqual(r["verdict"], "A_NOT_CONFIRMED")

    def test_too_few_epochs(self):
        r = w.grade(star(9.49, 0.15, n_ecl=2), star(10.23, 0.0, n_ecl=2))
        self.assertEqual(r["verdict"], "INCONCLUSIVE")

    def test_strong_leak_inconclusive(self):
        r = w.grade(star(9.49, 0.06), star(10.23, 0.05))
        self.assertTrue(r["W1"])
        self.assertFalse(r["W2"])
        self.assertEqual(r["verdict"], "INCONCLUSIVE")

    def test_noisy_null_reported(self):
        extra = [(t_at(500, 0.25), 9.69), (t_at(600, -0.25), 9.69)]
        r = w.grade(star(9.49, 0.15, extra=extra), star(10.23, 0.0))
        self.assertFalse(r["W3"])
        self.assertEqual(r["verdict"], "A_IS_ECLIPSER")
        self.assertIn("noisy null", r["note"])

    def test_merged_void(self):
        self.assertEqual(w.grade([], [], merged=True)["verdict"], "VOID")


class TestLoad(unittest.TestCase):
    def test_flags_and_bad_rows_dropped(self):
        text = ("btjd,g,rejected_phot,rejected_var\n"
                "100.0,9.5,False,False\n"
                "101.0,9.6,True,False\n"
                "102.0,9.7,false,1\n"
                "103.0,nan,False,False\n"
                "104.0,,False,False\n"
                "105.0,9.8,0,0\n")
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            self.assertEqual(w.load(path), [(100.0, 9.5), (105.0, 9.8)])
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
