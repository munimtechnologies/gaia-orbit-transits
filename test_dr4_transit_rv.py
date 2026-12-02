# test_dr4_transit_rv.py - unit tests for dr4_transit_rv.py (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# Made with AI agents working in MV2's name. Standard library only.
import math
import random
import unittest

import dr4_transit_rv as m


def make_epochs(kind, n=30, K=5.0, P=3.0, t0=1800.0, sigma=1.0, seed=7):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        t = 1700.0 + 13.7 * i + 0.011 * i * i
        th = 2.0 * math.pi * ((t - t0) / P)
        if kind == "in":
            v = 20.0 - K * math.sin(th)
        elif kind == "anti":
            v = 20.0 + K * math.sin(th)
        elif kind == "out":
            v = 20.0 + K * math.cos(th)
        else:
            v = 20.0
        if sigma:
            v += rng.gauss(0.0, sigma)
        out.append((t, v, sigma or 1.0))
    return out


class MassTests(unittest.TestCase):
    def test_wasp18_like_mass(self):
        m2 = m.companion_mass_mjup(1.81, 0.94145, 1.22)
        self.assertTrue(9.9 < m2 < 10.15, m2)

    def test_bad_inputs(self):
        self.assertIsNone(m.companion_mass_mjup(-1.0, 3.0, 1.0))
        self.assertIsNone(m.companion_mass_mjup(1.0, 0.0, 1.0))

    def test_classify(self):
        self.assertEqual(m.classify(5.0), "planet-mass")
        self.assertEqual(m.classify(40.0), "brown-dwarf")
        self.assertEqual(m.classify(120.0), "star")
        self.assertEqual(m.classify(None), "unknown")

    def test_dwarf_table(self):
        mass, rad = m.interp_dwarf(0.82)
        self.assertAlmostEqual(mass, 1.0)
        self.assertAlmostEqual(rad, 1.0)
        self.assertEqual(m.host_params({"bp_rp": ""})[0], 1.0)


class FitTests(unittest.TestCase):
    def test_noiseless_recovery(self):
        ep = make_epochs("in", sigma=0.0)
        f = m.rv_fit(ep, 3.0, 1800.0)
        self.assertAlmostEqual(f["K"], 5.0, places=6)
        self.assertAlmostEqual(f["b"], 0.0, places=6)
        self.assertAlmostEqual(f["gamma"], 20.0, places=6)

    def test_in_phase_brown_dwarf(self):
        f, _ = m.fit_clipped(make_epochs("in"), 3.0, 1800.0)
        a = m.assess(f, 3.0, 1.0)
        self.assertEqual(a["status"], "in-phase")
        self.assertEqual(a["class"], "brown-dwarf")
        self.assertTrue(30.0 < a["m2_mjup"] < 41.0, a["m2_mjup"])

    def test_anti_and_out_of_phase(self):
        f, _ = m.fit_clipped(make_epochs("anti"), 3.0, 1800.0)
        self.assertEqual(m.assess(f, 3.0, 1.0)["status"], "anti-phase")
        f, _ = m.fit_clipped(make_epochs("out"), 3.0, 1800.0)
        self.assertEqual(m.assess(f, 3.0, 1.0)["status"], "out-of-phase")

    def test_no_detection_gives_limit(self):
        f, _ = m.fit_clipped(make_epochs("flat"), 3.0, 1800.0)
        a = m.assess(f, 3.0, 1.0)
        self.assertEqual(a["status"], "no detection")
        self.assertGreater(a["K_up"], 0.0)
        self.assertIsNotNone(a["m2_up_mjup"])
        self.assertIsNone(a["class"])

    def test_too_few(self):
        f, _ = m.fit_clipped(make_epochs("in", n=5), 3.0, 1800.0)
        self.assertEqual(m.assess(f, 3.0, 1.0)["status"], "too few epochs")
        self.assertEqual(m.assess(None, 3.0, 1.0)["status"], "too few epochs")
        self.assertEqual(m.fit_clipped([], 3.0, 1800.0), (None, 0))

    def test_clip_one_outlier(self):
        ep = make_epochs("in")
        t, v, e = ep[4]
        ep[4] = (t, v + 60.0, e)
        f, n_drop = m.fit_clipped(ep, 3.0, 1800.0)
        self.assertEqual(n_drop, 1)
        self.assertEqual(f["n"], 29)
        self.assertLess(abs(f["K"] - 5.0), 1.0)

    def test_scaled_errors(self):
        ep = [(t, v, e * 0.2) for t, v, e in make_epochs("flat")]
        f, _ = m.fit_clipped(ep, 3.0, 1800.0)
        a = m.assess(f, 3.0, 1.0)
        self.assertGreater(a["scale"], 3.0)
        self.assertEqual(a["status"], "no detection")


class MatchTests(unittest.TestCase):
    def test_ratios(self):
        self.assertEqual(m.match_ratio(3.0, 3.002), 1.0)
        self.assertEqual(m.match_ratio(6.0, 3.0), 2.0)
        self.assertEqual(m.match_ratio(3.0, 6.0), 0.5)
        self.assertIsNone(m.match_ratio(3.0, 3.1))
        self.assertIsNone(m.match_ratio(None, 3.0))

    def test_pipeline_prefers_ratio_one(self):
        orbs = [{"period": "6.0", "solution_type": "SB1"}, {"period": "3.0", "solution_type": "SB1"}]
        r, o = m.pipeline_match(orbs, 3.0)
        self.assertEqual(r, 1.0)
        self.assertEqual(o["period"], "3.0")
        self.assertEqual(m.pipeline_match([], 3.0), (None, None))


class ParseTests(unittest.TestCase):
    def test_parse_csv(self):
        txt = ("# comment\nobs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n"
               "1764.7,27.9,4.4,true\n1795.2,17.7,2.6,false\n1795.3,23.7,0,true\n1800.0,20.0,2.0,true\n")
        self.assertEqual(m.parse_epoch_csv(txt), [(1764.7, 27.9, 4.4), (1800.0, 20.0, 2.0)])

    def test_group(self):
        rows = [{"source_id": "1", "obs_time_rv": "1.0", "radial_velocity": "2.0", "radial_velocity_error": "1.0",
                 "rv_validity_flag": "True"},
                {"source_id": "1", "obs_time_rv": "2.0", "radial_velocity": "2.0", "radial_velocity_error": "1.0",
                 "rv_validity_flag": "False"},
                {"source_id": "2", "obs_time_rv": "2.0", "radial_velocity": "3.0", "radial_velocity_error": "1.0"}]
        g = m.group_epochs(rows)
        self.assertEqual(len(g["1"]), 1)
        self.assertEqual(len(g["2"]), 1)


def res(status, cls=None, K=0.0, kerr=1.0, ratio=None, ptype=None, pk=None, pke=None, null=("no detection",) * 3,
        sid="x", m2=None):
    return {"source_id": sid, "fit": {"status": status, "class": cls, "K": K, "K_err_scaled": kerr, "m2_mjup": m2},
            "pipe_ratio": ratio, "pipe_type": ptype, "pipe_K": pk, "pipe_K_err": pke,
            "pipe_K_sig": (pk / pke) if (pk and pke) else None, "null": list(null), "epoch_fetch_failed": False}


class GradeTests(unittest.TestCase):
    def test_grade(self):
        rs = [res("in-phase", "star", K=20.0, ratio=1.0, ptype="SB1", pk=20.5, pke=1.0, sid="p%d" % i) for i in range(5)]
        rs += [res("in-phase", "brown-dwarf", K=5.0, sid="bd1", m2=40.0)]
        rs += [res("no detection", sid="n%d" % i) for i in range(30)]
        rs += [res("too few epochs", sid="f")]
        g = m.grade(rs, [])
        self.assertEqual(g["T1"]["n_with_8_epochs"], 36)
        self.assertEqual(g["T1"]["verdict"], "FAIL")
        self.assertEqual(g["T2"]["n"], 5)
        self.assertEqual(g["T2"]["verdict"], "PASS")
        self.assertEqual(g["T3"]["n"], 0)
        self.assertEqual(g["T4"]["verdict"], "PASS")
        self.assertEqual(g["T5"]["verdict"], "not gradable")
        self.assertEqual(g["T6"]["source_ids"], ["bd1"])
        self.assertEqual(g["T6"]["verdict"], "PASS")

    def test_null_fail(self):
        rs = [res("in-phase", "star", K=20.0, null=("in-phase",) * 3, sid="s%d" % i) for i in range(4)]
        rs += [res("no detection", sid="n%d" % i) for i in range(10)]
        self.assertEqual(m.grade(rs, [])["T4"]["verdict"], "FAIL")

    def test_known_controls(self):
        rs = [{"source_id": "a", "ra": 10.0, "dec": 20.0, "P": 3.0, "fit": {"status": "no detection", "m2_up_mjup": 9.0}}]
        known = [{"pl_name": "X b", "ra": "10.0002", "dec": "20.0001", "pl_orbper": "3.01", "pl_bmassj": "1.2"},
                 {"pl_name": "Y b", "ra": "10.0", "dec": "20.0", "pl_orbper": "3.0", "pl_bmassj": "30"}]
        c = m.match_known(rs, known)
        self.assertEqual(len(c), 1)
        self.assertFalse(c[0]["false_call"])
        self.assertTrue(c[0]["gradable"])

    def test_predictions_frozen(self):
        self.assertEqual(sorted(m.PREDICTIONS), ["T1", "T2", "T3", "T4", "T5", "T6"])
        self.assertEqual(m.VERSION, "0.1.0")


if __name__ == "__main__":
    unittest.main()
