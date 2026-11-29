# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
"""Unit tests for tyc3384_wasp_grade.py. Phases are compared modulo 1; synthetic light curves only."""
import random
import unittest

import tyc3384_wasp_grade as g


def synth(eclipse=True, n=2500, seed=1, outliers=0):
    rng = random.Random(seed)
    lines = ['HJD,camera,magnitude,"magnitude error"']
    for i in range(n):
        h = rng.uniform(2453832.0, 2454570.0)
        cam = "201" if i % 2 else "202"
        m = 11.66 + (0.05 if cam == "202" else 0.0) + rng.gauss(0.0, 0.01)
        if eclipse:
            f = g.phase(h - 2457000.0, g.EN)
            if g.circ_dist(f, 0.0) <= 0.03 or g.circ_dist(f, g.EN["c1"]) <= 0.03:
                m += 0.2
        if i < outliers:
            m += 0.1
        lines.append("%.6f,%s,%.5f,%.4f" % (h, cam, m, 0.01))
    return "\n".join(lines) + "\n"


class TestBasics(unittest.TestCase):
    def test_phase_mod1(self):
        t = g.EN["T0"] - 800 * g.EN["P"] + 0.1 * g.EN["P"]
        self.assertLess(g.circ_dist(g.phase(t, g.EN), 0.1), 1e-6)

    def test_circ_and_signed(self):
        self.assertAlmostEqual(g.circ_dist(0.98, 0.01), 0.03, places=9)
        self.assertAlmostEqual(g.signed_off(0.98, 0.0), -0.02, places=9)
        self.assertAlmostEqual(g.signed_off(0.52, 0.5007), 0.0193, places=9)

    def test_windows(self):
        self.assertEqual(g.which_window(0.97, g.EN["c1"]), 0)
        self.assertEqual(g.which_window(0.55, g.EN["c1"]), 1)
        self.assertIsNone(g.which_window(0.25, g.EN["c1"]))
        self.assertEqual(g.which_window(0.25, g.EN["c1"], 0.25), 0)

    def test_binom(self):
        self.assertAlmostEqual(g.binom_tail(0, 10, 0.3), 1.0)
        self.assertAlmostEqual(g.binom_tail(10, 10, 0.5), 0.5 ** 10)
        self.assertLess(abs(g.binom_tail(16, 30, 0.24) - 5.0e-4), 1.0e-4)

    def test_reduced_hjd(self):
        self.assertAlmostEqual(g.to_hjd(3900.5), 2453900.5)
        self.assertAlmostEqual(g.to_hjd(2453900.5), 2453900.5)

    def test_parse_skips_header(self):
        rows = g.parse('HJD,camera,magnitude,"magnitude error"\n2453900.1,201,11.6,0.01\nbad,row,x,y\n')
        self.assertEqual(len(rows), 1)


class TestSynthetic(unittest.TestCase):
    def test_eclipsing_confirms(self):
        res = g.grade(g.clean(g.parse(synth(True))))
        self.assertEqual(res["verdict"], "CONFIRMED")
        self.assertTrue(res["P2a_pass"])
        self.assertGreater(res["k0"], 0)
        self.assertGreater(res["k1"], 0)
        self.assertLess(res["k_null"], res["k"])

    def test_constant_star_not_confirmed(self):
        res = g.grade(g.clean(g.parse(synth(False, outliers=20))))
        self.assertNotEqual(res["verdict"], "CONFIRMED")

    def test_camera_offset_removed(self):
        kept = g.clean(g.parse(synth(False)))
        meds = {}
        for d in kept:
            meds.setdefault(d["cam"], []).append(d["dm"])
        for v in meds.values():
            v.sort()
            self.assertLess(abs(v[len(v) // 2]), 0.005)


def nightly_rows(ingress=True, seed=3):
    """Ground-survey-like sampling: nights 2454387-2454447, HJD fraction .55-.79, two cameras."""
    rng = random.Random(seed)
    rows = []
    for night in range(2454387, 2454448):
        for j in range(49):
            h = night + 0.55 + 0.005 * j
            for cam in ("143", "145"):
                m = 11.63 + rng.gauss(0.0, 0.003)
                if ingress:
                    dt = min(abs(tc - h) for tc, _ in g.conj_centres_hjd(h, g.EN))
                    if dt < 0.12:
                        m += 0.2 * (1.0 - dt / 0.12)
                rows.append((h, cam, m, 0.01))
    return rows


class TestAmendment1(unittest.TestCase):
    def test_centres_mod1(self):
        for tc, kind in g.conj_centres_hjd(2454420.7, g.EN):
            f = g.phase(tc - 2457000.0, g.EN)
            target = 0.0 if kind == 0 else g.EN["c1"]
            self.assertLess(g.circ_dist(f, target), 1e-6)

    def test_ingress_detected(self):
        units = g.ingress_units(nightly_rows(True))
        res = g.ingress_test(units, shuffles=2000)
        self.assertGreaterEqual(res["n_A"], 3)
        self.assertGreater(res["n_C"], 3)
        self.assertGreater(res["mean_A"], res["mean_C"])
        self.assertEqual(res["verdict"], "PASS")

    def test_no_ingress_not_pass(self):
        units = g.ingress_units(nightly_rows(False))
        res = g.ingress_test(units, shuffles=2000)
        self.assertNotEqual(res["verdict"], "PASS")

    def test_holdout_excludes(self):
        units = g.ingress_units(nightly_rows(True), exclude=g.HOLDOUT_EXCLUDE)
        self.assertFalse(any(u["night"] in g.HOLDOUT_EXCLUDE for u in units))

    def test_core_checks(self):
        flat = g.clean(g.parse(synth(False)))
        self.assertEqual(g.core_check(flat, g.EG)["verdict"], "EXCLUDED")
        ecl = g.clean(g.parse(synth(True)))
        self.assertEqual(g.core_check(ecl, g.EN)["verdict"], "SUPPORTED")


if __name__ == "__main__":
    unittest.main()
