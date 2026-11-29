# SPDX-License-Identifier: Apache-2.0
"""Unit tests for pair_common, pair_grade and asassn_grade (gaia-orbit-transits, MV2 of Munim, Inc.;
made with AI agents working in his name)."""
import json
import math
import os
import tempfile
import unittest

import asassn_grade as A
import pair_common as C
import pair_grade as G

S34 = C.STARS["TYC 3384-347-1"]
S13 = C.STARS["TYC 1316-1554-1"]


def noise(i):
    return 0.01 * math.sin(1.7 * i) * math.cos(0.31 * i)


class TestCommon(unittest.TestCase):
    def test_phase_wrap(self):
        self.assertAlmostEqual(C.phase(S34["T0"], S34["T0"], S34["P"]), 0.0)
        self.assertAlmostEqual(C.phase(S34["T0"] + 3.25 * S34["P"], S34["T0"], S34["P"]), 0.25, places=9)
        self.assertAlmostEqual(C.phase(S34["T0"] + 3.75 * S34["P"], S34["T0"], S34["P"]), -0.25, places=9)
        f = C.phase(S34["T0"] - 0.6 * S34["P"], S34["T0"], S34["P"])
        self.assertTrue(-0.5 < f <= 0.5)
        self.assertAlmostEqual(f, 0.4, places=9)

    def test_cdist(self):
        self.assertAlmostEqual(C.cdist(0.49, -0.49), 0.02, places=12)
        self.assertAlmostEqual(C.cdist(-0.4993, 0.5007), 0.0, places=12)
        self.assertAlmostEqual(C.cdist(0.1, 0.0), 0.1, places=12)

    def test_windows(self):
        self.assertAlmostEqual(C.union_width(S34), 0.14)
        self.assertAlmostEqual(C.union_width(S13), 0.24)
        self.assertTrue(C.in_window(0.03, S34))
        self.assertTrue(C.in_window(0.47, S34))
        self.assertFalse(C.in_window(0.2, S34))
        self.assertTrue(C.in_window(0.43, S13))
        self.assertFalse(C.in_window(0.40, S13))

    def test_binom(self):
        self.assertAlmostEqual(C.binom_sf(5, 6, 0.30), 0.010935, places=6)
        self.assertAlmostEqual(C.binom_sf(0, 6, 0.3), 1.0)
        self.assertEqual(C.binom_sf(7, 6, 0.3), 0.0)
        self.assertAlmostEqual(C.binom_sf(18, 22, 0.24), 1.8e-8, delta=0.3e-8)

    def test_median_mad(self):
        self.assertEqual(C.median([3, 1, 2]), 2)
        self.assertEqual(C.median([4, 1, 2, 3]), 2.5)
        self.assertAlmostEqual(C.mad_sigma([1, 2, 3, 4, 100]), 1.4826)


class TestTessGrade(unittest.TestCase):
    def row(self, P_tess, t0, label="SURVIVES", snr=50.0):
        return {"label": label, "P_tess": str(P_tess), "t0_btjd": str(t0), "snr": str(snr), "depth": "0.2"}

    def test_pass_half_period_secondary(self):
        t0 = S34["T0"] + (700 + S34["sec"]) * S34["P"]
        r = G.grade_star("TYC 3384-347-1", self.row(S34["P"] / 2 * (1 + 1e-5), t0), "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["factor"], 0.5)
        self.assertEqual(r["matched"], "secondary")
        self.assertTrue(r["CONFIRMED_TESS"])

    def test_pass_full_period_primary_needs_controls(self):
        t0 = S13["T0"] + 1500 * S13["P"] + 0.02 * S13["P"]
        r = G.grade_star("TYC 1316-1554-1", self.row(S13["P"], t0, label="EB_LIKE"), "CONTROLS_FAIL")
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["matched"], "primary")
        self.assertFalse(r["CONFIRMED_TESS"])

    def test_timing_miss(self):
        t0 = S34["T0"] + 600.2 * S34["P"]
        r = G.grade_star("TYC 3384-347-1", self.row(S34["P"], t0), "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "T1_ONLY")
        self.assertFalse(r["CONFIRMED_TESS"])

    def test_wrong_period_and_low_snr(self):
        r = G.grade_star("TYC 3384-347-1", self.row(3.0, S34["T0"]), "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "NOT_CONFIRMED")
        r = G.grade_star("TYC 3384-347-1", self.row(S34["P"], S34["T0"], snr=5.0), "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "NOT_CONFIRMED")
        r = G.grade_star("TYC 3384-347-1", self.row(S34["P"], S34["T0"], label="NOT_DETECTED"), "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "NOT_CONFIRMED")

    def test_untested(self):
        self.assertEqual(G.grade_star("TYC 3384-347-1", None, "CONTROLS_PASS")["verdict"], "UNTESTED")
        r = G.grade_star("TYC 3384-347-1", {"label": "NO_TESS"}, "CONTROLS_PASS")
        self.assertEqual(r["verdict"], "UNTESTED")

    def test_main_files(self):
        d = tempfile.mkdtemp()
        fu = os.path.join(d, "fu.csv")
        with open(fu, "w") as fh:
            fh.write("name,label,P_tess,t0_btjd,snr\n")
            fh.write("TYC 3384-347-1,SURVIVES,%.7f,%.5f,40\n" % (S34["P"], S34["T0"] + 400 * S34["P"]))
        sm = os.path.join(d, "s.json")
        with open(sm, "w") as fh:
            json.dump({"grade": {"controls_label": "CONTROLS_PASS"}}, fh)
        G.main(["--fu", fu, "--summary", sm, "--out-dir", d])
        with open(os.path.join(d, "pair_tess_grade.json")) as fh:
            out = json.load(fh)
        v = {s["name"]: s for s in out["stars"]}
        self.assertTrue(v["TYC 3384-347-1"]["CONFIRMED_TESS"])
        self.assertEqual(v["TYC 1316-1554-1"]["verdict"], "UNTESTED")


class TestAsassnGrade(unittest.TestCase):
    def series(self, star, eclipse, n=600, outliers=False):
        pts = []
        for i in range(n):
            t = 2000.0 + 0.37 * i + 0.013 * (i % 7)
            f = C.phase(t, star["T0"], star["P"])
            d = noise(i)
            if eclipse and (C.cdist(f, 0.0) <= 0.02 or C.cdist(f, star["sec"]) <= 0.02):
                d += 0.2
            if outliers and i % 50 == 0:
                d += 0.1
            pts.append((t, 12.0 + d, "bA" if i % 2 else "bB"))
        return pts

    def test_normalise(self):
        pts = [(float(i), 11.0 + (0.3 if i % 2 else 0.0), "c%d" % (i % 2)) for i in range(60)]
        pts.append((99.0, 11.0, "lonely"))
        tp, dropped = A.normalise(pts)
        self.assertEqual(dropped, {"lonely": 1})
        self.assertEqual(len(tp), 60)
        self.assertTrue(all(abs(x[1]) < 1e-12 for x in tp))

    def test_eclipsing_confirmed(self):
        tp, _ = A.normalise(self.series(S34, True))
        g = A.grade_band(tp, S34)
        self.assertEqual(g["verdict"], "CONFIRMED")
        self.assertEqual(g["k_in_window"], g["n_faint"])
        self.assertGreater(g["k_primary"], 0)
        self.assertGreater(g["k_secondary"], 0)

    def test_flat_fails(self):
        tp, _ = A.normalise(self.series(S34, False, outliers=True))
        g = A.grade_band(tp, S34)
        self.assertEqual(g["verdict"], "FAIL")
        self.assertTrue(g["fail_core_absent"])

    def test_unusable(self):
        g = A.grade_band([(1.0, 0.0, "a")] * 5, S34)
        self.assertEqual(g["verdict"], "UNUSABLE")

    def test_clean_points_plain_dicts(self):
        class DF:
            columns = ["jd", "mag", "mag_err", "limit", "quality", "phot_filter", "camera"]

            def __init__(self, rows):
                self.rows = rows

            def iterrows(self):
                for i, r in enumerate(self.rows):
                    yield i, dict(zip(self.columns, r))

        df = DF([[2459000.5, 11.5, 0.02, 15.0, "G", "g", "bA"],
                 [2459001.5, 11.6, 0.02, 15.0, "B", "g", "bA"],
                 [2459002.5, 16.0, 0.02, 15.0, "G", "g", "bA"],
                 [2459003.5, 11.4, 0.5, 15.0, "G", "V", "bB"],
                 [2459004.5, 11.3, 0.02, 15.0, "G", "V", "bB"]])
        bands, n_raw = A.clean_points(df)
        self.assertEqual(n_raw, 5)
        self.assertEqual(len(bands["g"]), 1)
        self.assertAlmostEqual(bands["g"][0][0], 2000.5)
        self.assertEqual(len(bands["V"]), 1)


if __name__ == "__main__":
    unittest.main()
