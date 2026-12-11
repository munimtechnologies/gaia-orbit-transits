# test_vet_d1.py - offline tests for vet_d1.py (synthetic data only, no network)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
import json
import math
import os
import tempfile
import unittest

import toi2836_rvfit as R
import vet_d1 as V

P = 2.0
T0 = 0.0
GOLD = 0.381966


def t_of(n, ph):
    return R.GAIA_TIME_MINUS_BTJD + T0 + P * (n + ph)


def ep(t, v, e=0.5):
    return {"t": t, "v": v, "e": e, "bary_ns": 0.0}


def golden_times(n=20):
    return [t_of(7 * i, ((i * GOLD) % 1.0) * 0.96 + 0.02) for i in range(n)]


def sinus(t, k=3.0, gamma=0.0):
    return gamma - k * math.sin(2.0 * math.pi * R.phase(t, P, T0))


class TestTrend(unittest.TestCase):
    def test_recovers_k_and_slope(self):
        ts = golden_times()
        tm = sum(ts) / len(ts)
        rows = [ep(t, 5.0 + 2.0 * (t - tm) / 365.25 + sinus(t)) for t in ts]
        f = V.fit_trend(rows, P, T0)
        self.assertEqual(f["status"], "ok")
        self.assertAlmostEqual(f["K_kms"], 3.0, places=6)
        self.assertAlmostEqual(f["slope_kms_per_yr"], 2.0, places=6)
        self.assertEqual(V.v1_verdict(f, 3.0), "pass")

    def test_drift_sampled_by_phase_is_not_a_wobble(self):
        specs = [(0, 0.2), (1, 0.25), (2, 0.3), (3, 0.22), (4, 0.28), (5, 0.35), (150, 0.5), (151, 0.02),
                 (300, 0.7), (301, 0.75), (302, 0.8), (303, 0.72), (304, 0.78), (305, 0.65)]
        ts = [t_of(n, ph) for n, ph in specs]
        tm = sum(ts) / len(ts)
        rows = [ep(t, 3.0 * (t - tm) / 365.25) for t in ts]
        frozen = R.fit(rows, p=P, t0=T0)
        self.assertGreater(frozen["K_kms"], 1.0)          # the frozen fit sees a "wobble"
        f = V.fit_trend(rows, P, T0)
        self.assertEqual(f["status"], "ok")
        self.assertLess(abs(f["K_kms"]), 1e-6)            # the trend fit does not
        self.assertEqual(V.v1_verdict(f, frozen["K_kms"]), "fail")

    def test_too_few(self):
        self.assertEqual(V.fit_trend([ep(t_of(i, 0.3), 1.0) for i in range(5)], P, T0)["status"], "too few epochs")
        self.assertEqual(V.v1_verdict({"status": "too few epochs"}, 3.0), "not testable")


class TestHalves(unittest.TestCase):
    def test_consistent_halves_pass(self):
        rows = [ep(t, sinus(t, gamma=10.0)) for t in golden_times()]
        verdict, halves = V.half_fits(rows, P, T0)
        self.assertEqual(verdict, "pass")
        self.assertAlmostEqual(halves[0]["K_kms"], 3.0, places=6)
        self.assertAlmostEqual(halves[1]["K_kms"], 3.0, places=6)

    def test_signal_only_in_second_half_fails(self):
        ts = golden_times()
        rows = [ep(t, 0.1 * (-1) ** i) if i < 10 else ep(t, sinus(t)) for i, t in enumerate(ts)]
        verdict, halves = V.half_fits(rows, P, T0)
        self.assertEqual(verdict, "fail")
        self.assertLess(abs(halves[0]["K_sig"]), V.HALF_K_SIG)

    def test_small_halves_not_testable(self):
        rows = [ep(t, sinus(t)) for t in golden_times(8)]
        verdict, _ = V.half_fits(rows, P, T0)
        self.assertEqual(verdict, "not testable")


class TestOtherChecks(unittest.TestCase):
    def test_coverage(self):
        rows = [ep(t_of(i, ph), 0.0) for i, ph in enumerate([0.2, 0.3, 0.7, 0.8, 0.5])]
        self.assertEqual(V.quad_counts(rows, P, T0), (2, 2))
        self.assertEqual(V.v3_verdict(2, 2), "pass")
        self.assertEqual(V.v3_verdict(3, 1), "fail")

    def test_ruwe(self):
        self.assertEqual(V.ruwe_verdict({"gaia": {"ruwe": "8.176557"}})[0], "fail")
        self.assertEqual(V.ruwe_verdict({"gaia": {"ruwe": "1.02"}})[0], "pass")
        self.assertEqual(V.ruwe_verdict({})[0], "not testable")

    def test_neighbours(self):
        base = {"gaia": {"phot_g_mean_mag": "9.8"}}
        self.assertEqual(V.neighbour_verdict(dict(base, neighbours_5as=[["1", 14.0, 3.0]]))[0], "pass")
        self.assertEqual(V.neighbour_verdict(dict(base, neighbours_5as=[["1", 11.0, 2.0]]))[0], "fail")
        self.assertEqual(V.neighbour_verdict(dict(base, neighbours_5as=[["1", None, 2.0]]))[0], "pass")
        self.assertEqual(V.neighbour_verdict(dict(base, neighbours_5as=[]))[0], "pass")
        self.assertEqual(V.neighbour_verdict(base)[0], "not testable")

    def test_solver(self):
        m = [[4.0, 1.0, 0.0, 0.0], [1.0, 3.0, 1.0, 0.0], [0.0, 1.0, 2.0, 0.5], [0.0, 0.0, 0.5, 1.0]]
        x = [1.0, -2.0, 0.5, 3.0]
        y = [sum(m[i][j] * x[j] for j in range(4)) for i in range(4)]
        for a, b in zip(V.solve(m, y), x):
            self.assertAlmostEqual(a, b, places=10)
        inv = V.inverse(m)
        for i in range(4):
            for j in range(4):
                s = sum(m[i][k] * inv[k][j] for k in range(4))
                self.assertAlmostEqual(s, 1.0 if i == j else 0.0, places=10)

    def test_frozen_constants(self):
        self.assertEqual(V.VERSION, "0.1.0")
        self.assertEqual((V.TREND_K_SIG, V.TREND_K_FRAC, V.HALF_MIN_N, V.HALF_K_SIG, V.SPLIT_SIG),
                         (5.0, 0.5, 5, 2.0, 3.0))
        self.assertEqual((V.QUAD_HALF_WIDTH, V.QUAD_MIN, V.RUWE_MAX, V.NEIGH_DG), (0.125, 2, 1.4, 3.0))
        self.assertEqual((V.BD_MIN, V.STAR_MIN, V.OPEN), (13.0, 80.0, ("PC", "APC")))


class TestEndToEnd(unittest.TestCase):
    def test_main_on_synthetic_run(self):
        with tempfile.TemporaryDirectory(prefix="mv2-vet-d1-test-") as d:
            os.makedirs(os.path.join(d, "epochs"))
            with open(os.path.join(d, "epochs", "123.csv"), "w", encoding="utf-8", newline="") as fh:
                fh.write("obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n")
                for t in golden_times():
                    fh.write("%r,%r,0.5,true\n" % (t, sinus(t, gamma=10.0)))
            good = {"toi": "9999.01", "tic": "1", "tfopwg_disp": "PC", "source_id": "123", "tess_P": P,
                    "tess_T0_btjd": T0, "ephem_ok": True, "host_mass": 1.0, "depth_ppm": 10000.0, "st_rad": 1.0,
                    "gaia": {"ruwe": "1.0", "phot_g_mean_mag": "9.0"}, "neighbours_5as": [],
                    "fit": {"status": "verified", "K_kms": 3.0, "m2_mjup": 40.0, "m2_plus_2sigma_mjup": 50.0}}
            planet = dict(good, toi="9998.01", fit={"status": "verified", "K_kms": 0.4, "m2_mjup": 5.0})
            badeph = dict(good, toi="9997.01", ephem_ok=False)
            with open(os.path.join(d, "toi_blind_rvfit.json"), "w", encoding="utf-8") as fh:
                json.dump({"version": "0.1.1", "results": [good, planet, badeph]}, fh)
            out = os.path.join(d, "o")
            self.assertEqual(V.main(["--in-dir", d, "--out-dir", out]), 0)
            with open(os.path.join(out, "vet_toi_blind_rvfit.json"), encoding="utf-8") as fh:
                res = json.load(fh)
            self.assertEqual(len(res["vets"]), 1)
            v = res["vets"][0]
            self.assertEqual(v["toi"], "9999.01")
            self.assertEqual(v["n_epochs"], 20)
            self.assertTrue(v["vetted_rv"])
            self.assertTrue(v["vetted"])
            self.assertEqual(res["grades"]["VD"]["open_vetted"], ["9999.01"])
            self.assertEqual(res["grades"]["VD"]["open_vetted_and_robust"], ["9999.01"])
            self.assertEqual(res["grades"]["VC"]["verdict"], "not gradable")
            self.assertTrue(os.path.exists(os.path.join(out, "vet_toi_blind_rvfit.csv")))


if __name__ == "__main__":
    unittest.main()
