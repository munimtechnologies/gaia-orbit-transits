# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for dr4_fdr_shifts.py. Hand values in comments. A stub stands in for the frozen
sb2_ecl_dr4 rule, so these tests need no network and no Gaia data."""
import csv
import json
import os
import tempfile
import unittest

import dr4_fdr_shifts as fs

bar = fs.bar

try:
    import dr4_discovery_bar as orig
except ImportError:  # the publish test folder may hold only changed files
    orig = None


class TestSameAsDiscoveryBar(unittest.TestCase):
    @unittest.skipIf(orig is None, "dr4_discovery_bar.py not present")
    def test_copy_matches(self):
        self.assertEqual(bar.SHIFTS, orig.SHIFTS)
        self.assertEqual(bar.THRESHOLDS, orig.THRESHOLDS)
        self.assertEqual(bar.FDR_CANDIDATE, orig.FDR_CANDIDATE)
        for conj in ((0.25, 0.75), (0.10, 0.35), (0.0, 0.9), (0.4, 0.45)):
            for hw in (0.02, 0.035, 0.06):
                self.assertEqual(bar.valid_shifts(conj, hw), orig.valid_shifts(conj, hw))
        real = [2, 2, 2, 3, 4, 5, 0, 0]
        null = [[2] * 6, [2, 0, 0], [], [0], [3, 3, 0, 0], [1], [5], [0, 0]]
        self.assertEqual(bar.fdr_table(real, null), orig.fdr_table(real, null))


def dip(tp, P, n, c, dph, w=0):
    """A dip at offset dph from conjunction phase c in orbit n."""
    return {"t": tp + P * (n + c + dph), "resid": 0.1, "dphase": dph, "conj": w}


class StubG8:
    """Mimics sb2_ecl_dr4: classify() returns scripted dips per shift."""
    WINDOW = 0.035
    VERSION = "stub"

    def __init__(self, conj, script, few=False):
        self.conj = conj
        self.script = script  # shift -> list of (n, dphase, w)
        self.few = few

    def conjunction_phases(self, e, omega):
        return self.conj

    def classify(self, times, mags, P, tp, e, omega, shift=0.0):
        if self.few:
            return {"label": "FEW_EPOCHS", "dips": []}
        conj = [(c + shift) % 1.0 for c in self.conj]
        dips = [dip(tp, P, n, conj[w], d, w) for n, d, w in self.script.get(shift, [])]
        return {"label": "ECL_GAIA" if len(dips) >= 2 else "NONE", "conj": conj, "dips": dips}


class TestKOrbits(unittest.TestCase):
    def test_two_conjunctions_same_orbit_count_once(self):
        tp, P = 0.0, 2.0
        res = {"label": "ECL_GAIA", "conj": [0.25, 0.75],
               "dips": [dip(tp, P, 3, 0.25, 0.01, 0), dip(tp, P, 3, 0.75, -0.02, 1),
                        dip(tp, P, 5, 0.25, 0.0, 0), dip(tp, P, 7, 0.25, 0.2, 0)]}
        # orbits 3 and 5 in window; the 0.2 dip is outside the 0.035 window -> k = 2
        self.assertEqual(fs.k_orbits(res, tp, P, 0.035), 2)

    def test_conjunction_near_one(self):
        tp, P = 100.0, 3.0
        res = {"label": "NONE", "conj": [0.95, 0.45],
               "dips": [dip(tp, P, 7, 0.95, 0.02, 0), dip(tp, P, 8, 0.95, -0.02, 0)]}
        # x = 7.97 -> round(7.02) = 7; x = 8.93 -> round(7.98) = 8 -> two orbits
        self.assertEqual(fs.k_orbits(res, tp, P, 0.035), 2)

    def test_few_epochs(self):
        self.assertIsNone(fs.k_orbits({"label": "FEW_EPOCHS", "dips": []}, 0.0, 1.0, 0.035))


class TestSets(unittest.TestCase):
    def test_pulsators(self):
        self.assertTrue(fs.is_pulsator("LPV"))
        self.assertTrue(fs.is_pulsator("DSCT|GDOR|SXPHE"))
        self.assertTrue(fs.is_pulsator("SOLAR_LIKE"))
        self.assertTrue(fs.is_pulsator("RR"))
        self.assertFalse(fs.is_pulsator("ACV|CP|MCP|ROAM|ROAP|SXARI"))
        self.assertFalse(fs.is_pulsator("BCEP"))
        self.assertFalse(fs.is_pulsator(""))
        self.assertFalse(fs.is_pulsator("RS"))

    def test_star_set(self):
        self.assertEqual(fs.star_set({"gaia_known": "True", "gaia_class": "LPV"}), "known")
        self.assertEqual(fs.star_set({"gaia_known": "False", "gaia_class": "LPV"}), "pulsator")
        self.assertEqual(fs.star_set({"gaia_known": "False", "gaia_class": ""}), "search")


class TestAnalyse(unittest.TestCase):
    ROW = {"P": "2.0", "Tp": "10.0", "e": "nan", "omega": "nan"}

    def test_circular_all_six_shifts(self):
        g = StubG8((0.25, 0.75), {0.0: [(1, 0.01, 0), (2, 0.0, 1), (4, -0.01, 0)],
                                  0.25: [(1, 0.0, 0)], 0.875: [(2, 0.0, 0), (3, 0.0, 1)]})
        out = fs.analyse(self.ROW, [1.0] * 30, [10.0] * 30, 0.0, g)
        self.assertEqual(out["k_real"], 3)
        # order follows SHIFTS (0.125, 0.25, 0.375, 0.625, 0.75, 0.875)
        self.assertEqual(out["k_null"], [0, 1, 0, 0, 0, 2])
        self.assertEqual(out["k_q"], 1)
        self.assertEqual(out["n_valid"], 6)

    def test_quarter_reported_even_when_invalid(self):
        # conj 0.10 and 0.35: shift 0.25 moves 0.10 onto 0.35 -> invalid for B2, still reported
        g = StubG8((0.10, 0.35), {0.25: [(1, 0.0, 0), (2, 0.0, 0)]})
        out = fs.analyse(self.ROW, [1.0] * 30, [10.0] * 30, 0.0, g)
        self.assertNotIn(0.25, bar.valid_shifts((0.10, 0.35), 0.035))
        self.assertEqual(out["k_q"], 2)
        self.assertEqual(len(out["k_null"]), len(bar.valid_shifts((0.10, 0.35), 0.035)))
        self.assertTrue(all(k == 0 for k in out["k_null"]))

    def test_few_epochs_dropped(self):
        g = StubG8((0.25, 0.75), {}, few=True)
        self.assertIsNone(fs.analyse(self.ROW, [], [], 0.0, g))


class TestTables(unittest.TestCase):
    def test_grade_hand(self):
        real = [2, 2, 2, 3, 4, 5, 0, 0, 0, 0]
        z = [0] * 6
        null = [[2] * 6, [2, 0, 0, 0, 0, 0], z, z, z, z, [3, 3, 0, 0, 0, 0], z, z, z]
        tab = bar.fdr_table(real, null)
        rows = {r["t"]: r for r in tab["rows"]}
        # t=2: N=6, E = 1 + 1/6 + 2/6 = 1.5 -> 0.25; t=3: N=3, E=2/6 -> 0.111111; t=4,5: 0
        self.assertAlmostEqual(rows[2]["fdr"], 0.25, places=6)
        self.assertAlmostEqual(rows[3]["fdr"], 0.111111, places=6)
        self.assertEqual(rows[4]["fdr"], 0.0)
        rec = fs.recall_table([4, 1, 0, 6, 2])
        self.assertEqual([r["n_ge"] for r in rec], [3, 2, 2, 1])  # t=2,3,4,5
        g = fs.grade(tab, rec, {"pass": True})
        self.assertTrue(g["C1_fdr2_in_0.15_0.60"])
        self.assertTrue(g["C2_fdr_non_increasing"])
        self.assertTrue(g["C3_fdr_le_0.10_at_t_3_4_or_5"])
        self.assertEqual(g["t_star"], 4)
        self.assertTrue(g["C4_known_recall_ge_0.20_at_t_star"])  # 2 of 5 = 0.4

    def test_grade_no_threshold(self):
        tab = bar.fdr_table([2, 3], [[2, 2], [3, 3]])
        g = fs.grade(tab, fs.recall_table([5]), {"pass": True})
        self.assertIsNone(g["t_star"])
        self.assertFalse(g["C3_fdr_le_0.10_at_t_3_4_or_5"])
        self.assertFalse(g["C4_known_recall_ge_0.20_at_t_star"])

    def test_histogram(self):
        h = fs.histogram([0, 1, 2, 9], [[0, 1], [], [2, 2], [9]])
        self.assertEqual(h[0], {"k": 0, "n_real": 1, "e_null": 0.5})
        self.assertEqual(h[1], {"k": 1, "n_real": 1, "e_null": 0.5})
        self.assertEqual(h[2], {"k": 2, "n_real": 1, "e_null": 1.0})
        self.assertEqual(h[8], {"k": "8+", "n_real": 1, "e_null": 1.0})


class TestRun(unittest.TestCase):
    def test_end_to_end_stub(self):
        g = StubG8((0.25, 0.75), {0.0: [(1, 0.0, 0), (2, 0.0, 0), (3, 0.0, 1)]})
        with tempfile.TemporaryDirectory() as d:
            sp, ep, od = os.path.join(d, "s.csv"), os.path.join(d, "e.csv"), os.path.join(d, "o")
            with open(sp, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["source_id", "P", "Tp", "e", "omega", "gaia_known", "gaia_class",
                            "label", "null_label"])
                w.writerow(["1", "2.0", "0", "nan", "nan", "False", "", "ECL_GAIA", "NONE"])
                w.writerow(["2", "3.0", "0", "0.1", "40", "True", "ECL", "ECL_GAIA", "NONE"])
                w.writerow(["3", "4.0", "0", "", "", "False", "LPV", "ECL_GAIA", "NONE"])
            with open(ep, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["source_id", "t", "g_mag", "rej"])
                for sid in ("1", "2", "3"):
                    for i in range(25):
                        w.writerow([sid, repr(1.0 + i), "10.0", "1" if i == 0 else "0"])

            class A:
                stars, epochs, tp_ref, out_dir = sp, ep, 0.0, od
            self.assertEqual(fs.run(A, g), 0)
            with open(os.path.join(od, "fdr_bar.json")) as fh:
                out = json.load(fh)
            self.assertEqual((out["n_classified"], out["n_search"], out["n_pulsator"],
                              out["n_known"]), (3, 1, 1, 1))
            self.assertEqual(out["known_recall"][1]["n_ge"], 1)  # k_real 3 >= 3
            self.assertIsNone(out["grades"]["R0_label_reproduction"]["pass"])
            with open(os.path.join(od, "fdr_flags.csv")) as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(rows[0]["k_null"], "0;0;0;0;0;0")


if __name__ == "__main__":
    unittest.main()
