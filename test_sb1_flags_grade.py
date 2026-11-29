# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2, mv2@munimtech.com). Made with AI agents working in MV2's name.
"""Offline tests for sb1_flags_grade.py (no network)."""
import unittest

import sb1_flags_grade as g


def star(**kw):
    st = {"star": "TEST", "t0": 100.0, "p": 2.0, "sig_p": 1e-4, "half": 0.05, "n_max": None, "conj1": 0.5}
    st.update(kw)
    return st


def mjd(st, cycles):
    return 56999.5 + st["t0"] + cycles * st["p"]


class Helpers(unittest.TestCase):
    def test_wrap(self):
        self.assertAlmostEqual(g.wrap(0.6), -0.4)
        self.assertAlmostEqual(g.wrap(-0.3), -0.3)
        self.assertAlmostEqual(g.wrap(3.25), 0.25)

    def test_binom_hand_values(self):
        # values used in the hand grade (findings/2026-11-29-sb1-flags-neowise-graded.md)
        self.assertAlmostEqual(g.binom_tail(6, 24, 0.14), 0.1086, delta=0.001)
        self.assertAlmostEqual(g.binom_tail(4, 10, 0.12), 0.0239, delta=0.001)
        self.assertAlmostEqual(g.binom_tail(5, 6, 0.30), 0.01094, delta=0.0002)
        self.assertAlmostEqual(g.binom_tail(0, 6, 0.30), 1.0)

    def test_threshold_floor(self):
        m0, s, thr = g.threshold([10.0] * 9 + [10.01])
        self.assertAlmostEqual(m0, 10.0)
        self.assertAlmostEqual(thr, 0.035)


class Frozen(unittest.TestCase):
    def rows(self, st, dip_d):
        rows = []
        for v in range(5):
            n0 = v * 100
            for d in (-0.4, -0.3, -0.2, 0.2, 0.3, 0.4, 0.15, -0.15):
                rows.append({"mjd": mjd(st, n0 + d), "w1": 10.0 + 0.002 * ((v + int(d * 10)) % 3)})
            rows.append({"mjd": mjd(st, n0 + dip_d), "w1": 10.2})
        rows.sort(key=lambda r: r["mjd"])
        return rows

    def test_confirmed(self):
        st = star()
        res = g.grade_frozen(self.rows(st, 0.0), st)
        self.assertEqual(res["n_faint"], 5)
        self.assertEqual(res["k_in_window"], 5)
        self.assertEqual(res["visits_with_k"], 5)
        self.assertEqual(res["verdict"], "CONFIRMED")

    def test_fail(self):
        st = star()
        res = g.grade_frozen(self.rows(st, 0.3), st)
        self.assertEqual(res["n_faint"], 5)
        self.assertEqual(res["k_in_window"], 0)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertEqual(res["faint_in_secondary_window"], 0)

    def test_binding_cycles(self):
        st = star(n_max=150)
        res = g.grade_frozen(self.rows(st, 0.0), st)
        self.assertEqual(res["n_faint"], 2)  # visits at cycles 0 and 100 only


class PostHoc(unittest.TestCase):
    def test_pair_score(self):
        ph = [0.0, 0.001, 0.002, -0.001, 0.003, 0.5, 0.501, 0.499, 0.502, 0.25]
        sc, cc = g.pair_score(ph)
        self.assertEqual(sc, 9)
        self.assertTrue(min(abs(g.wrap(c)) for c in cc) <= 0.035)
        self.assertTrue(min(abs(g.wrap(c - 0.5)) for c in cc) <= 0.035)

    def test_fit_tracks(self):
        st = star(p=1.5)
        rows, faint = [], []
        for n in (0, 100, 200, 300, 400):
            a = {"mjd": mjd(st, n), "w1": 10.3}
            b = {"mjd": mjd(st, n + 0.48), "w1": 10.2}
            c = {"mjd": mjd(st, n + 0.25), "w1": 10.0}
            rows += [a, b, c]
            faint += [a, b]
        rows.sort(key=lambda r: r["mjd"])
        fit = g.fit_tracks(rows, faint, 1.5, (0.0, 0.48), st)
        self.assertAlmostEqual(fit["p_fit"], 1.5, places=6)
        self.assertAlmostEqual(fit["t0_primary"], st["t0"], places=4)
        self.assertAlmostEqual(fit["secondary_offset"], 0.48, places=4)
        self.assertEqual(fit["n_points"], [5, 5])


class Asas(unittest.TestCase):
    def test_parse(self):
        txt = ("#ndata= 2\n#dataset= 1\n#desig= 055236+1741.3\n# HJD MAG_3 MAG_0 MAG_1 MAG_2 MAG_4\n"
               " 2621.70000 10.70 10.69 10.68 10.67 10.66 0.03 0.03 0.03 0.03 0.03 A 1\n"
               " 2622.70000 10.71 10.70 10.69 10.68 10.67 0.03 0.03 0.03 0.03 0.03 D 2\n")
        rows = g.parse_asas(txt)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["desig"], "055236+1741.3")
        self.assertAlmostEqual(rows[0]["mag"][2], 10.68)
        self.assertEqual(rows[1]["grade"], "D")

    def test_hand_test_a(self):
        # the six frozen faint points (findings/2026-11-26-tyc1316-asas3.md) on the NEOWISE ephemeris
        pts = [{"hjd": 2600.0 + 0.77 * i, "mag": 10.686 + 0.01 * ((i % 5) - 2), "grade": "A"} for i in range(330)]
        for t in g.ASAS["hand_faint_hjd"]:
            pts.append({"hjd": t, "mag": 11.0, "grade": "A"})
        res = g.asas_test_a(pts, g.ASAS)
        self.assertEqual(res["n_faint"], 6)
        self.assertEqual(res["k_in_windows"], 5)
        self.assertEqual(res["k_primary_only"], 5)
        self.assertEqual(res["verdict"], "NOT_SUPPORTED")
        self.assertTrue(res["faint_match_hand"])

    def test_b_confirms_synthetic_eclipse(self):
        cfg = g.ASAS
        pts = []
        for i in range(400):
            hjd = 2600.0 + 0.37 * i
            f = g.asas_phase(hjd, cfg["t0_new"], cfg["p_new"])
            mag = 10.7 + 0.001 * (((i * 7) % 5) - 2) + (0.1 if abs(f) <= 0.03 else 0.0)
            pts.append({"hjd": hjd, "mag": mag, "grade": "A"})
        res = g.asas_test_b(pts, cfg["t0_new"], cfg["p_new"], cfg["sec_new"])
        self.assertEqual(res["verdict"], "CONFIRMS")
        flat = [dict(q, mag=10.7 + 0.001 * ((i % 5) - 2)) for i, q in enumerate(pts)]
        self.assertNotEqual(g.asas_test_b(flat, cfg["t0_new"], cfg["p_new"], cfg["sec_new"])["verdict"], "CONFIRMS")


if __name__ == "__main__":
    unittest.main()
