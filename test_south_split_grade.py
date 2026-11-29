# SPDX-License-Identifier: Apache-2.0
# Tests for south_split_grade.py: the hand grade of 2026-11-29 must be reproduced from the event times.
# 2026-11-29 (run 129): phases are compared modulo 1. The code wraps phases to (-0.5, 0.5] while the hand
# table wrote some as 0-1 (0.69204 == -0.30796); the first filing failed on that convention only.
import unittest

import south_split_grade as g

FR = {s["id"]: s["frozen"] for s in g.STARS}
HAND_TEST = {
    "A": [(58692.65061472, 10.598), (60518.84769003, 10.620)],
    "B": [(58692.91305772, 11.367), (59423.99004439, 11.380), (59626.59868569, 11.281),
          (59787.89625185, 11.268), (60519.80425179, 11.278)],
    "C": [(58691.73505674, 11.035), (58893.18898161, 11.080), (58893.71221362, 11.038),
          (58896.65601525, 11.051), (59260.89024861, 11.098), (59787.83054557, 11.125),
          (60356.48949341, 11.160), (60518.27454297, 11.190), (60518.91174096, 11.040)],
}


def rows_from(evs):
    return [{"mjd": m, "w1": w} for m, w in evs]


def cyc_diff(a, b):
    """Difference of two phases modulo 1, in (-0.5, 0.5]."""
    d = (a - b) % 1.0
    return d - 1.0 if d > 0.5 else d


class TestPhases(unittest.TestCase):
    def ph(self, sid, mjd):
        f = FR[sid]
        return g.phase(mjd, f["t"], f["p"])

    def near(self, got, want, delta=3e-4):
        self.assertLessEqual(abs(cyc_diff(got, want)), delta, "%r vs %r (mod 1)" % (got, want))

    def test_wrap_range(self):
        for x in (-1.7, -0.5, -0.2, 0.0, 0.3, 0.5, 0.69204, 3.25):
            w = g.wrap(x)
            self.assertTrue(-0.5 < w <= 0.5 + 1e-12, x)
            self.assertAlmostEqual(cyc_diff(w, x), 0.0, places=9)

    def test_b_hand_phases(self):
        self.near(self.ph("B", 59626.59868569), -0.02095)
        self.near(self.ph("B", 59787.89625185), -0.04528)
        self.near(self.ph("B", 58692.91305772), -0.22913)

    def test_c_hand_phases(self):
        self.near(self.ph("C", 58893.18898161), 0.69204)
        self.near(self.ph("C", 60356.48949341), 0.65146)
        self.near(self.ph("C", 60518.27454297), 0.60920)

    def test_a_hand_phases(self):
        self.near(self.ph("A", 58692.65061472), 0.04754)

    def test_window(self):
        self.assertTrue(g.in_window(-0.0209, 0.5733))
        self.assertFalse(g.in_window(-0.0453, 0.5733))
        self.assertTrue(g.in_window(0.6920, 0.6628))
        self.assertTrue(g.in_window(-0.3080, 0.6628))
        self.assertFalse(g.in_window(0.6092, 0.6628))


class TestHandGrade(unittest.TestCase):
    def test_hand_verdicts(self):
        for sid, evs in HAND_TEST.items():
            f = FR[sid]
            ev = g.events(rows_from(evs), f["m0"], f["thr"])
            self.assertEqual(len(ev), g.HAND[sid]["n"], sid)
            r = g.grade_events(ev, f["t"], f["p"], f["sec"])
            self.assertEqual(r["k"], g.HAND[sid]["k"], sid)
            self.assertEqual(r["verdict"], g.HAND[sid]["verdict"], sid)

    def test_binomial(self):
        self.assertAlmostEqual(g.binom_tail(1, 5, 0.16), 1 - 0.84 ** 5, places=9)
        self.assertAlmostEqual(g.binom_tail(4, 4, 0.16), 0.16 ** 4, places=12)


class TestCutsAndEvents(unittest.TestCase):
    def row(self, mjd, w, cc="0000", nb="1", q="5", moon="00"):
        return {"mjd": str(mjd), "w1mpro": str(w), "w1sigmpro": "0.02", "qual_frame": q, "cc_flags": cc,
                "nb": nb, "na": "0", "saa_sep": "30", "moon_masked": moon}

    def test_cuts(self):
        self.assertTrue(g.passes_cuts(self.row(1, 10, cc="hh00", nb="2"), 2))
        self.assertFalse(g.passes_cuts(self.row(1, 10, cc="hh00", nb="1"), 2))
        self.assertFalse(g.passes_cuts(self.row(1, 10, cc="g000"), 1))
        self.assertFalse(g.passes_cuts(self.row(1, 10, cc="dh00"), 1))
        self.assertFalse(g.passes_cuts(self.row(1, 10, q="0"), 1))
        self.assertTrue(g.passes_cuts(self.row(1, 10, cc="h000"), 1))

    def test_twins(self):
        raw = [self.row(100.0, 10.0), self.row(100.0005, 10.2), self.row(101.0, 10.0),
               self.row(101.0004, 10.3, cc="g000"), self.row(102.0, 10.1)]
        kept = g.good_rows(raw, 1)
        self.assertEqual([r["mjd"] for r in kept], [101.0, 102.0])

    def test_nb_mode(self):
        raw = [self.row(1, 10, cc="hh00", nb="2"), self.row(2, 10, cc="hh00", nb="2"),
               self.row(3, 10, cc="hh00", nb="1")]
        self.assertEqual(g.nb_mode_of(raw), 2)

    def test_event_chaining(self):
        rows = [{"mjd": 10.0, "w1": 11.1}, {"mjd": 10.2, "w1": 11.2}, {"mjd": 10.6, "w1": 11.15},
                {"mjd": 10.7, "w1": 11.0}, {"mjd": 200.0, "w1": 11.3}]
        ev = g.events(rows, 11.0, 0.06)
        self.assertEqual([e["mjd"] for e in ev], [10.2, 10.6, 200.0])
        self.assertEqual([e["visit"] for e in ev], [0, 0, 1])

    def test_baseline(self):
        rows = [{"mjd": i, "w1": w} for i, w in enumerate([10.0, 10.01, 10.02, 10.03, 10.5])]
        m0, s, thr = g.baseline(rows)
        self.assertAlmostEqual(m0, 10.02)
        self.assertAlmostEqual(s, 1.4826 * 0.01, places=9)
        self.assertAlmostEqual(thr, 0.04)


if __name__ == "__main__":
    unittest.main()
