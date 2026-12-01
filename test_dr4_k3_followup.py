# SPDX-License-Identifier: Apache-2.0
# Unit tests for dr4_k3_followup.py (MV2, Munim, Inc.; made with AI agents). Expected values by hand.
import csv
import json
import math
import os
import tempfile
import unittest

import dr4_k3_followup as g

EPH = {"p": 1.0, "t0": 0.0, "sec": 0.5, "source": "test"}
STAR = {"id": "T1", "gaia": "1", "group": "unlisted", "P": 2.0, "tp": 1.0, "e": 0.0, "omega": 90.0}
F_CYCLE = [0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9]


def baseline_rows(amp=0.0):
    return [{"btjd": 1100 + i + F_CYCLE[i % 8], "g": 10.0 + amp * math.cos(4 * math.pi * F_CYCLE[i % 8]),
             "rejected_phot": 0, "rejected_var": 0} for i in range(40)]


IN_WINDOW_FAINT = [{"btjd": t, "g": 10.10, "rejected_phot": 0, "rejected_var": 0}
                   for t in (1000.0, 1003.01, 1010.49, 1020.02, 1030.5)]


class TestPhases(unittest.TestCase):
    def test_circular_omega90(self):
        b, f = g.conj_phases(0.0, 90.0)
        self.assertAlmostEqual(b, 0.0, places=9)
        self.assertAlmostEqual(f, 0.5, places=9)

    def test_circular_omega0(self):
        b, f = g.conj_phases(0.0, 0.0)
        self.assertAlmostEqual(b, 0.25, places=9)
        self.assertAlmostEqual(f, 0.75, places=9)

    def test_eccentric(self):
        # e = 0.5, omega = 0: E = pi/3, M = 1.0471976 - 0.4330127 = 0.6141849 -> 0.0977506
        b, f = g.conj_phases(0.5, 0.0)
        self.assertAlmostEqual(b, 0.09775, places=5)
        self.assertAlmostEqual(f, 0.90225, places=5)

    def test_missing_elements(self):
        self.assertEqual(g.conj_phases(None, None, "SB1"), (0.25, 0.75))
        self.assertEqual(g.conj_phases(None, None, "EclipsingSpectroSB1"), (0.0, 0.5))


class TestEphemeris(unittest.TestCase):
    def test_dr3(self):
        e = g.ephemeris(STAR)
        self.assertEqual(e["source"], "dr3")
        self.assertAlmostEqual(e["t0"], 390.0, places=9)
        self.assertAlmostEqual(e["sec"], 0.5, places=9)

    def test_dr4_row(self):
        row = {"period": "2.01", "t_periastron": "0.5", "eccentricity": "", "arg_periastron": "",
               "nss_solution_type": "SB1"}
        e = g.ephemeris(STAR, row)
        self.assertEqual(e["source"], "dr4")
        self.assertAlmostEqual(e["t0"], 937.8775, places=9)
        self.assertAlmostEqual(e["sec"], 0.5, places=9)

    def test_dr4_ref_epoch(self):
        row = {"period": "2.0", "t_periastron": "0.0", "eccentricity": "0", "arg_periastron": "90",
               "solution_type": "SB1", "ref_epoch": "2017.5"}
        self.assertAlmostEqual(g.ephemeris(STAR, row)["t0"], 936.875, places=9)

    def test_dr4_period_changed(self):
        row = {"period": "2.5", "t_periastron": "0.0", "eccentricity": "", "arg_periastron": ""}
        self.assertEqual(g.ephemeris(STAR, row)["source"], "dr4_period_changed")

    def test_window_fraction(self):
        self.assertAlmostEqual(g.window_fraction({"sec": 0.5}), 0.14, places=12)
        self.assertAlmostEqual(g.window_fraction({"sec": 0.05}), 0.12, places=12)
        self.assertAlmostEqual(g.window_fraction({"sec": 0.97}), 0.10, places=12)

    def test_frozen_stars(self):
        self.assertEqual(len(g.STARS), 9)
        self.assertEqual(len(g.BY_GAIA), 9)
        self.assertNotIn("5893422117806670464", g.BY_GAIA)
        for st in g.STARS:
            e = g.ephemeris(st)
            self.assertEqual(e["source"], "dr3")
            self.assertTrue(0.0 < e["sec"] < 1.0)


class TestStats(unittest.TestCase):
    def test_binom(self):
        self.assertAlmostEqual(g.binom_tail(5, 5, 0.14), 5.37824e-5, places=10)
        self.assertEqual(g.binom_tail(0, 5, 0.14), 1.0)

    def test_poisson_binomial(self):
        self.assertAlmostEqual(g.poisson_binomial_tail(2, [0.5, 0.5]), 0.25, places=12)
        self.assertAlmostEqual(g.poisson_binomial_tail(1, [0.5, 0.5]), 0.75, places=12)

    def test_transits(self):
        self.assertEqual(g.count_transits([1000.0, 1000.07, 1003.0]), 2)

    def test_ell_fit_exact(self):
        rows = [{"btjd": 1000 + f, "g": 10.0 + 0.05 * math.cos(4 * math.pi * f)}
                for f in (0.0625, 0.1875, 0.3125, 0.4375, 0.5625, 0.6875, 0.8125, 0.9375)]
        fit = g.ell_fit(rows, EPH)
        self.assertAlmostEqual(fit["a"], 0.05, places=9)
        self.assertAlmostEqual(fit["b"], 0.0, places=9)
        self.assertAlmostEqual(fit["c0"], 10.0, places=9)

    def test_ell_fit_too_few(self):
        self.assertIsNone(g.ell_fit([{"btjd": 1000.1, "g": 10.0}] * 7, EPH))


class TestGrade(unittest.TestCase):
    def test_confirmed_eclipse(self):
        r = g.grade_star(baseline_rows() + IN_WINDOW_FAINT, STAR, EPH)
        self.assertEqual((r["n"], r["k"], r["transits_in_window"]), (5, 5, 5))
        self.assertAlmostEqual(r["m0"], 10.0, places=9)
        self.assertAlmostEqual(r["thr"], 0.04, places=9)
        self.assertEqual(r["verdict"], "CONFIRMED")
        self.assertFalse(r["ellipsoidal_signal"])
        self.assertEqual(r["label"], "ECLIPSE_CANDIDATE")

    def test_confirmed_ellipsoidal(self):
        r = g.grade_star(baseline_rows(0.03) + IN_WINDOW_FAINT, STAR, EPH)
        self.assertEqual(r["verdict"], "CONFIRMED")
        self.assertAlmostEqual(r["ellipsoidal_fit"]["a"], 0.03, places=9)
        self.assertTrue(r["ellipsoidal_signal"])
        self.assertEqual(r["label"], "CONJUNCTION_DIMMING_ELLIPSOIDAL_POSSIBLE")

    def test_fail(self):
        off = [{"btjd": 1200.25 + i, "g": 10.10, "rejected_phot": 0, "rejected_var": 0} for i in range(5)]
        r = g.grade_star(baseline_rows() + off, STAR, EPH)
        self.assertEqual((r["n"], r["k"]), (5, 0))
        self.assertEqual(r["verdict"], "FAIL")

    def test_phot_rejected_dropped_var_kept(self):
        rows = baseline_rows() + [dict(x, rejected_phot=1) for x in IN_WINDOW_FAINT]
        self.assertEqual(g.grade_star(rows, STAR, EPH)["k"], 0)
        rows = baseline_rows() + [dict(x, rejected_var=1) for x in IN_WINDOW_FAINT]
        self.assertEqual(g.grade_star(rows, STAR, EPH)["k"], 5)
        self.assertEqual(g.grade_star(rows, STAR, EPH, drop_var=True)["k"], 0)

    def test_no_data(self):
        self.assertEqual(g.grade_star([], STAR, EPH)["verdict"], "NO_DATA")
        old = [{"btjd": 800.0, "g": 10.0}]
        self.assertEqual(g.grade_star(old, STAR, EPH)["verdict"], "NO_DATA")

    def test_pooled(self):
        res = [{"id": "a", "verdict": "CONFIRMED", "n": 5, "k": 5, "w": 0.14, "group": "unlisted"},
               {"id": "b", "verdict": "FAIL", "n": 5, "k": 0, "w": 0.14, "group": "other_variable"}]
        p = g.pooled(res)
        self.assertEqual((p["K"], p["N"]), (5, 10))
        self.assertAlmostEqual(p["expected_K"], 1.4, places=9)
        self.assertTrue(1e-4 < p["p"] < 0.05)
        self.assertEqual(p["verdict"], "INCONCLUSIVE")
        self.assertEqual(g.pooled(res, "unlisted")["K"], 5)


class TestMain(unittest.TestCase):
    def test_smoke(self):
        with tempfile.TemporaryDirectory(prefix="mv2-k3-test-") as d:
            ind, out = os.path.join(d, "in"), os.path.join(d, "out")
            os.makedirs(ind)
            with open(os.path.join(ind, "2000830001125603968.csv"), "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=["btjd", "g", "rejected_phot", "rejected_var"])
                w.writeheader()
                for r in baseline_rows():
                    w.writerow(r)
            self.assertEqual(g.main(["--in-dir", ind, "--out-dir", out]), 0)
            with open(os.path.join(out, "dr4_k3_followup.json")) as fh:
                doc = json.load(fh)
            self.assertEqual(len(doc["binding"]), 9)
            self.assertEqual(doc["binding"][0]["ephemeris"]["source"], "dr3")
            self.assertEqual(doc["binding"][1]["verdict"], "NO_DATA")


if __name__ == "__main__":
    unittest.main()
