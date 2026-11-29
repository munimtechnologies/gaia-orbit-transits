# SPDX-License-Identifier: Apache-2.0
# Tests for dr4_oos_grade.py (rules: findings/2026-11-29-dr4-oos-eclipse-prereg.md). Synthetic data only.
import csv
import itertools
import json
import os
import shutil
import tempfile
import unittest

import dr4_oos_grade as g

A1 = g.BY_ID["A1"]
P, T0 = A1["p"], A1["t0"]


def base_rows():
    """40 out-of-eclipse epochs at phase 0.25, G = 10.000 +/- 0.002, all after DR3's end."""
    return [{"btjd": T0 + (m + 0.25) * P, "g": 10.002 if m % 2 else 9.998} for m in range(200, 240)]


def eclipse_rows(cycles, mag):
    return [{"btjd": T0 + m * P, "g": mag} for m in cycles]


class TestTable(unittest.TestCase):
    def test_ids_unique(self):
        self.assertEqual(len({s["id"] for s in g.STARS}), len(g.STARS))
        self.assertEqual(len({s["gaia"] for s in g.STARS}), len(g.STARS))

    def test_windows_do_not_overlap(self):
        for s in g.STARS:
            if s["sec"] is not None:
                self.assertGreater(abs(g.wrap(s["sec"])), 2 * s["half"], s["id"])

    def test_window_fractions(self):
        want = {"A1": 0.08, "A2": 0.08, "A3": 0.12, "A4": 0.12, "O1": 0.06, "O2": 0.06,
                "O3": 0.16, "O4": 0.16, "O5": 0.16}
        for sid, w in want.items():
            self.assertAlmostEqual(g.window_fraction(g.BY_ID[sid]), w, places=12, msg=sid)


class TestPhase(unittest.TestCase):
    def test_wrap(self):
        self.assertAlmostEqual(g.wrap(0.7), -0.3, places=12)
        self.assertAlmostEqual(g.wrap(-0.2), -0.2, places=12)
        self.assertAlmostEqual(g.wrap(1.25), 0.25, places=12)
        self.assertAlmostEqual(g.wrap(-0.5), 0.5, places=12)

    def test_in_window_two_eclipses(self):
        a2 = g.BY_ID["A2"]
        self.assertTrue(g.in_window(0.39, a2))
        self.assertTrue(g.in_window(-0.019, a2))
        self.assertFalse(g.in_window(0.2, a2))
        self.assertFalse(g.in_window(0.025, a2))

    def test_in_window_primary_only(self):
        self.assertTrue(g.in_window(0.039, A1))
        self.assertFalse(g.in_window(0.5, A1))

    def test_phase_of_eclipse_time(self):
        self.assertLess(abs(g.phase(T0 + 250 * P, A1)), 1e-9)


class TestStats(unittest.TestCase):
    def test_binom(self):
        self.assertAlmostEqual(g.binom_tail(1, 5, 0.16), 1 - 0.84 ** 5, places=12)
        self.assertAlmostEqual(g.binom_tail(4, 4, 0.08), 0.08 ** 4, places=15)
        self.assertEqual(g.binom_tail(0, 3, 0.1), 1.0)

    def test_poisson_binomial_equal_w(self):
        self.assertAlmostEqual(g.poisson_binomial_tail(3, [0.1] * 6), g.binom_tail(3, 6, 0.1), places=12)

    def test_poisson_binomial_brute_force(self):
        ws = [0.08, 0.08, 0.12, 0.12, 0.12]
        for k in range(0, 7):
            brute = 0.0
            for bits in itertools.product([0, 1], repeat=len(ws)):
                if sum(bits) >= k:
                    pr = 1.0
                    for b, w in zip(bits, ws):
                        pr *= w if b else 1 - w
                    brute += pr
            self.assertAlmostEqual(g.poisson_binomial_tail(k, ws), brute, places=12, msg=k)

    def test_count_transits(self):
        self.assertEqual(g.count_transits([1000.0, 1000.074, 1010.0]), 2)
        self.assertEqual(g.count_transits([]), 0)


class TestGradeStar(unittest.TestCase):
    def test_confirmed(self):
        r = g.grade_star(base_rows() + eclipse_rows((250, 260, 270, 280), 10.15), A1)
        self.assertAlmostEqual(r["m0"], 10.0, places=6)
        self.assertAlmostEqual(r["thr"], 0.04, places=9)
        self.assertEqual((r["n"], r["k"], r["transits_in_window"]), (4, 4, 4))
        self.assertAlmostEqual(r["p_binom"], 0.08 ** 4, places=12)
        self.assertEqual(r["verdict"], "CONFIRMED")

    def test_pre_dr3_and_rejected_epochs_dropped(self):
        rows = base_rows() + eclipse_rows((250, 260, 270, 280), 10.15)
        rows += eclipse_rows((100,), 10.3)                       # BTJD < 901.5
        rows.append({"btjd": T0 + 290 * P, "g": 10.3, "rejected_phot": "1"})
        r = g.grade_star(rows, A1)
        self.assertEqual((r["n"], r["k"], r["n_epochs"]), (4, 4, 44))

    def test_variability_rejected_kept_in_binding_only(self):
        rows = base_rows() + eclipse_rows((250, 260, 270, 280), 10.15)
        rows.append({"btjd": T0 + 290 * P, "g": 10.15, "rejected_var": "1"})
        self.assertEqual(g.grade_star(rows, A1)["k"], 5)
        self.assertEqual(g.grade_star(rows, A1, drop_var=True)["k"], 4)

    def test_fail_ratio(self):
        rows = base_rows() + [{"btjd": T0 + (m + 0.3) * P, "g": 10.2} for m in range(300, 306)]
        r = g.grade_star(rows, A1)
        self.assertEqual((r["n"], r["k"]), (6, 0))
        self.assertTrue(r["fail_ratio"])
        self.assertEqual(r["verdict"], "FAIL")

    def test_fail_core(self):
        r = g.grade_star(base_rows() + eclipse_rows((250, 260, 270), 10.005), A1)
        self.assertEqual(r["n"], 0)
        self.assertEqual(r["n_core"], 3)
        self.assertTrue(r["fail_core"])
        self.assertEqual(r["verdict"], "FAIL")

    def test_inconclusive_few_epochs(self):
        r = g.grade_star(base_rows() + eclipse_rows((250,), 10.15), A1)
        self.assertEqual((r["n"], r["k"]), (1, 1))
        self.assertEqual(r["verdict"], "INCONCLUSIVE")

    def test_no_data(self):
        self.assertEqual(g.grade_star([], A1)["verdict"], "NO_DATA")


class TestPooled(unittest.TestCase):
    def test_confirmed_pooled(self):
        res = [{"id": "A1", "group": "claimed", "verdict": "CONFIRMED", "w": 0.08, "n": 4, "k": 4},
               {"id": "A3", "group": "claimed", "verdict": "INCONCLUSIVE", "w": 0.12, "n": 2, "k": 1},
               {"id": "O1", "group": "open", "verdict": "CONFIRMED", "w": 0.06, "n": 5, "k": 5},
               {"id": "A2", "group": "claimed", "verdict": "NO_DATA", "w": 0.08, "n": 0, "k": 0}]
        p = g.pooled(res)
        self.assertEqual(p["stars"], ["A1", "A3"])
        self.assertEqual((p["N"], p["K"]), (6, 5))
        self.assertLess(p["p"], 1e-4)
        self.assertEqual(p["verdict"], "CONFIRMED_POOLED")

    def test_fail_pooled(self):
        res = [{"id": "A1", "group": "claimed", "verdict": "FAIL", "w": 0.08, "n": 6, "k": 0},
               {"id": "A3", "group": "claimed", "verdict": "INCONCLUSIVE", "w": 0.12, "n": 5, "k": 1}]
        p = g.pooled(res)
        self.assertEqual((p["N"], p["K"]), (11, 1))
        self.assertAlmostEqual(p["expected_K"], 1.08, places=9)
        self.assertEqual(p["verdict"], "FAIL_POOLED")


class TestMain(unittest.TestCase):
    def test_main_end_to_end(self):
        d = tempfile.mkdtemp()
        try:
            ind, out = os.path.join(d, "in"), os.path.join(d, "out")
            os.makedirs(ind)
            with open(os.path.join(ind, "A1.csv"), "w", newline="") as fh:
                wr = csv.writer(fh)
                wr.writerow(["btjd", "g", "rejected_phot", "rejected_var"])
                for r in base_rows() + eclipse_rows((250, 260, 270, 280), 10.15):
                    wr.writerow([repr(r["btjd"]), repr(r["g"]), "0", "0"])
            self.assertEqual(g.main(["--in-dir", ind, "--out-dir", out]), 0)
            with open(os.path.join(out, "dr4_oos_grade.json")) as fh:
                doc = json.load(fh)
            v = {r["id"]: r["verdict"] for r in doc["binding"]}
            self.assertEqual(v["A1"], "CONFIRMED")
            self.assertEqual(v["O5"], "NO_DATA")
            self.assertEqual(doc["pooled_claimed"]["stars"], ["A1"])
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
