# Tests for wise2010_grade.py 0.1.0 -- MV2, Munim, Inc. Apache-2.0. Made with AI agents.
import os
import unittest

import wise2010_grade as g

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_CANDIDATES = [os.path.join(HERE, "wise2010_exposures.csv"),
                  os.path.join(HERE, "data", "neowise-pair-wise2010", "wise2010_exposures.csv")]


def row(mjd, mag, cc="0000", moon="0000", q="10", nb="1", na="0", saa="50"):
    return dict(mjd=str(mjd), w1mpro=str(mag), w1sigmpro="0.02", qual_frame=q, cc_flags=cc, nb=nb, na=na,
                saa_sep=saa, moon_masked=moon)


class TestBasics(unittest.TestCase):
    def test_phase_wrap(self):
        self.assertAlmostEqual(g.phase(10.0, 4.0, 2.0), 0.0)
        self.assertAlmostEqual(g.phase(4.0, 4.0, 2.0), 0.5)
        self.assertAlmostEqual(g.phase(5.0, 4.0, 2.0), -0.25)

    def test_circ(self):
        self.assertAlmostEqual(g.circ(0.98, 0.0), 0.02)
        self.assertAlmostEqual(g.circ(-0.4877, 0.5007), 0.0116, places=4)

    def test_cuts(self):
        self.assertTrue(g.passes_cuts(row(55000, 10)))
        self.assertTrue(g.passes_cuts(row(55000, 10, cc="000l")))
        self.assertFalse(g.passes_cuts(row(55000, 10, cc="D000")))
        self.assertFalse(g.passes_cuts(row(55000, 10, moon="1000")))
        self.assertFalse(g.passes_cuts(row(55000, 10, q="0")))
        self.assertFalse(g.passes_cuts(row(55000, 10, nb="2")))
        self.assertFalse(g.passes_cuts(row(55000, 10, saa="0")))
        self.assertFalse(g.passes_cuts(row(55000, "")))

    def test_binom(self):
        self.assertAlmostEqual(g.binom_tail(4, 4, 0.3), 0.0081)
        self.assertAlmostEqual(g.binom_tail(0, 5, 0.3), 1.0)
        self.assertAlmostEqual(g.binom_tail(3, 4, 0.25926), 0.05615, places=4)

    def test_untested(self):
        self.assertEqual(g.grade_star("TYC 3384-347-1", [row(55000 + i, 10) for i in range(5)])["verdict"],
                         "UNTESTED")

    def test_synthetic_confirm(self):
        # 40 flat exposures off-eclipse plus 8 faint ones at primary centre on 4 different cycles
        cfg = g.STARS["TYC 3384-347-1"]
        rows = []
        for i in range(40):
            t = cfg["T0"] + (i * 0.37 % 1 * 0.3 + 0.1) * cfg["P"] + i * cfg["P"] * 3
            rows.append(row(t + 56999.5, 10.0 + (0.005 if i % 2 else -0.005)))
        for c in range(4):
            for dt in (-0.002, 0.002):
                rows.append(row(cfg["T0"] + (c * 7 + dt) * cfg["P"] + 56999.5, 10.25))
        r = g.grade_star("TYC 3384-347-1", rows)
        self.assertEqual(r["n"], 8)
        self.assertEqual(r["k"], 8)
        self.assertEqual(r["verdict"], "CONFIRMED")

    def test_synthetic_covered_absent(self):
        cfg = g.STARS["TYC 1316-1554-1"]
        rows = [row(cfg["T0"] + (i + 0.3) * cfg["P"] + 56999.5, 9.3) for i in range(20)]
        rows += [row(cfg["T0"] + (i * 5 + 0.01) * cfg["P"] + 56999.5, 9.3) for i in range(3)]
        r = g.grade_star("TYC 1316-1554-1", rows)
        self.assertEqual(r["inner_n"], 3)
        self.assertEqual(r["verdict"], "FAIL")


class TestHandAgreement(unittest.TestCase):
    def setUp(self):
        self.path = next((p for p in CSV_CANDIDATES if os.path.exists(p)), None)
        if self.path is None:
            self.skipTest("committed CSV not present")
        self.by = g.load_csv(self.path)

    def test_tyc3384(self):
        r = g.grade_star("TYC 3384-347-1", self.by["TYC 3384-347-1"])
        self.assertEqual(r["kept"], 27)
        self.assertAlmostEqual(r["m0"], 10.183, places=4)
        self.assertEqual((r["n"], r["k"], r["k_secondary"]), (4, 3, 3))
        self.assertAlmostEqual(r["w_eff"], 7 / 27, places=4)
        self.assertAlmostEqual(r["p"], 0.0561, places=3)
        self.assertEqual((r["inner_n"], r["inner_faint"]), (1, 1))
        self.assertEqual(r["events"], 2)
        self.assertEqual(r["verdict"], "INCONCLUSIVE")

    def test_tyc1316(self):
        r = g.grade_star("TYC 1316-1554-1", self.by["TYC 1316-1554-1"])
        self.assertEqual(r["kept"], 24)
        self.assertAlmostEqual(r["m0"], 9.2925, places=4)
        self.assertEqual((r["n"], r["k"], r["k_primary"], r["k_secondary"]), (4, 4, 3, 1))
        self.assertAlmostEqual(r["w_eff"], 0.30, places=4)
        self.assertAlmostEqual(r["p"], 0.0081, places=4)
        self.assertEqual((r["inner_n"], r["inner_faint"]), (2, 2))
        self.assertEqual(r["events"], 3)
        self.assertEqual(r["verdict"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
