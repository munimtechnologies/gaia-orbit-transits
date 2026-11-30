# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
import json
import os
import tempfile
import unittest

import dr4_discovery_bar as bar


class TestShifts(unittest.TestCase):
    def test_circ_dist(self):
        self.assertAlmostEqual(bar.circ_dist(0.9, 0.1), 0.2, places=12)
        self.assertAlmostEqual(bar.circ_dist(0.1, 0.9), 0.2, places=12)
        self.assertAlmostEqual(bar.circ_dist(0.3, 0.3), 0.0, places=12)

    def test_circular_all_valid_when_narrow(self):
        self.assertEqual(bar.valid_shifts([0.0, 0.5], 0.05), list(bar.SHIFTS))

    def test_circular_wide_windows_keep_quarter_shifts(self):
        self.assertEqual(bar.valid_shifts([0.0, 0.5], 0.07), [0.25, 0.75])

    def test_eccentric_drops_overlapping_shifts(self):
        v = bar.valid_shifts([0.0, 0.3], 0.03)
        self.assertNotIn(0.25, v)
        self.assertNotIn(0.75, v)
        self.assertIn(0.125, v)


class TestFdr(unittest.TestCase):
    def setUp(self):
        self.real = [0, 2, 3, 5, 0, 0]
        self.null = [[0, 0], [2, 0], [0, 0], [0, 0], [2, 2], [0, 3]]
        self.table = bar.fdr_table(self.real, self.null)

    def test_rows(self):
        rows = {r["t"]: r for r in self.table["rows"]}
        self.assertEqual(rows[2]["n_real"], 3)
        self.assertAlmostEqual(rows[2]["e_null"], 2.0, places=6)
        self.assertAlmostEqual(rows[2]["fdr"], 2.0 / 3.0, places=5)
        self.assertEqual(rows[3]["n_real"], 2)
        self.assertAlmostEqual(rows[3]["e_null"], 0.5, places=6)
        self.assertAlmostEqual(rows[3]["fdr"], 0.25, places=6)
        self.assertAlmostEqual(rows[4]["fdr"], 0.0, places=6)
        self.assertFalse(rows[2]["candidate_ok"])
        self.assertTrue(rows[4]["candidate_ok"])
        self.assertTrue(rows[5]["candidate_ok"])

    def test_no_null_and_empty(self):
        t = bar.fdr_table([2, 0], [[], [0]])
        self.assertEqual(t["no_null"], 1)
        rows = {r["t"]: r for r in t["rows"]}
        self.assertIsNone(rows[3]["fdr"])
        self.assertFalse(rows[3]["candidate_ok"])

    def test_fdr_capped_at_one(self):
        t = bar.fdr_table([2], [[3, 3]])
        self.assertAlmostEqual(t["rows"][0]["fdr"], 1.0, places=6)

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            bar.fdr_table([1, 2], [[0]])

    def test_wording(self):
        self.assertEqual(bar.wording(5, self.table, False, False), "candidate")
        self.assertEqual(bar.wording(3, self.table, False, False), "flag")
        self.assertEqual(bar.wording(5, self.table, False, False, followup_p=1e-5, m=2),
                         "new eclipsing binary")
        self.assertEqual(bar.wording(5, self.table, False, False, followup_p=1e-3, m=2), "candidate")
        self.assertEqual(bar.wording(5, self.table, True, False), "known (listed before us)")
        self.assertTrue(bar.wording(5, self.table, False, True).startswith("flag"))


class TestStats(unittest.TestCase):
    def test_binom_tail_hd125386a(self):
        p = bar.binom_tail(22, 18, 0.24)
        self.assertGreater(p, 1.7e-8)
        self.assertLess(p, 1.95e-8)

    def test_binom_edges(self):
        self.assertEqual(bar.binom_tail(5, 0, 0.3), 1.0)
        self.assertEqual(bar.binom_tail(5, 6, 0.3), 0.0)
        self.assertAlmostEqual(bar.binom_tail(1, 1, 0.3), 0.3, places=12)

    def test_bonferroni(self):
        self.assertAlmostEqual(bar.followup_threshold(20), 5e-5, places=15)
        with self.assertRaises(ValueError):
            bar.followup_threshold(0)


class TestCli(unittest.TestCase):
    def test_roundtrip(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "flags.csv")
        out = os.path.join(d, "bar.json")
        with open(src, "w", newline="") as fh:
            fh.write("source_id,k_real,k_null\n1,2,2;0\n2,3,\n3,0,0;0\n")
        bar.main([src, "--out", out])
        with open(out) as fh:
            t = json.load(fh)
        self.assertEqual(t["n_stars"], 3)
        self.assertEqual(t["no_null"], 1)
        rows = {r["t"]: r for r in t["rows"]}
        self.assertEqual(rows[2]["n_real"], 2)
        self.assertAlmostEqual(rows[2]["e_null"], 0.5, places=6)


if __name__ == "__main__":
    unittest.main()
