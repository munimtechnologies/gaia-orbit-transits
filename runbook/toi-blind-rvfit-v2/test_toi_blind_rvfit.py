# SPDX-License-Identifier: Apache-2.0
# Offline tests for toi_blind_rvfit.py 0.1.1 (MV2, Munim, Inc.; made with AI agents working in his name).
# The 0.1.0 tests are kept unchanged; TestTransport is new in 0.1.1.
import math
import random
import tempfile
import unittest

import toi2836_rvfit as R
import toi_bd_rvfit as B
import toi_blind_rvfit as T


def synth(k, p, t0_btjd, n=40, err=1.0, seed=1, gamma=5.0):
    rnd = random.Random(seed)
    rows = []
    for _ in range(n):
        t = rnd.uniform(1700.0, 3700.0)                      # Gaia time
        ph = R.phase(t, p, t0_btjd)
        v = gamma - k * math.sin(2.0 * math.pi * ph) + rnd.gauss(0.0, err)
        rows.append({"t": t, "v": v, "e": err, "bary_ns": 0.0})
    return rows


class TestPure(unittest.TestCase):
    def test_toi_key(self):
        self.assertEqual(T.toi_key("4775.01"), "4775.01")
        self.assertEqual(T.toi_key(503.01), "503.01")
        self.assertIsNone(T.toi_key(""))

    def test_host_mass(self):
        self.assertAlmostEqual(T.host_mass(4.438, 1.0), 1.0, places=6)
        self.assertIsNone(T.host_mass(None, 1.0))
        self.assertIsNone(T.host_mass(6.0, 10.0))           # implausible (~3,600 Msun) -> None
        self.assertIsNone(T.host_mass(2.0, 1.0))            # implausible (~0.004 Msun) -> None

    def test_pick_gaia(self):
        rows = [{"source_id": "1", "phot_g_mean_mag": "18.0"}, {"source_id": "2", "phot_g_mean_mag": "11.2"},
                {"source_id": "3", "phot_g_mean_mag": "12.4"}]
        best, others = T.pick_gaia(rows, 10.8)
        self.assertEqual(best["source_id"], "2")
        self.assertEqual(len(others), 2)
        best, _ = T.pick_gaia(rows, 5.0)
        self.assertIsNone(best)

    def test_phase_err(self):
        pe = T.phase_err_orbits([R.GAIA_TIME_MINUS_BTJD + 2000.0], 2.0, 1e-5, 2000.0 - 1000.0, 0.001)
        self.assertAlmostEqual(pe, 500 * 1e-5 / 2.0 + 0.001 / 2.0, places=9)
        self.assertIsNone(T.phase_err_orbits([1.0], 2.0, None, 0.0, 0.001))

    def test_assess_recovers_injected_k(self):
        rows = synth(5.0, 3.0, 1500.0)
        f = B.assess(rows, 3.0, 1500.0, 1.0)
        self.assertEqual(f["status"], "verified")
        self.assertAlmostEqual(f["K_kms"], 5.0, delta=0.6)
        nul = B.assess(synth(0.0, 3.0, 1500.0, seed=3), 3.0, 1500.0, 1.0)
        self.assertEqual(nul["status"], "not verified")

    def test_wrong_sign_not_verified(self):
        rows = synth(-5.0, 3.0, 1500.0)
        self.assertEqual(B.assess(rows, 3.0, 1500.0, 1.0)["status"], "not verified")


class TestGrade(unittest.TestCase):
    def r(self, toi, disp, status, m2=None, robust=False, bd=False, pl=False, lo2=None, null=None, assumed=False):
        return {"toi": toi, "tfopwg_disp": disp, "ephem_ok": True, "bd_control": bd, "planet_control": pl,
                "host_mass_assumed": assumed, "m2_lo2_mjup": lo2, "null": null or ["not verified"] * 3,
                "fit": {"status": status, "m2_mjup": m2, "bd_robust": robust}}

    def test_grades(self):
        res = [self.r("503.01", "CP", "verified", 54, True, bd=True),
               self.r("569.01", "CP", "verified", 64, True, bd=True),
               self.r("1406.01", "CP", "not verified", bd=True),
               self.r("100.01", "KP", "verified", 10, pl=True, lo2=8),
               self.r("101.01", "KP", "not verified", pl=True),
               self.r("9000.01", "PC", "verified", 40, True),
               self.r("9001.01", "PC", "verified", 150),
               self.r("9002.01", "APC", "verified", 30, True, assumed=True)]
        g = T.grade(res)
        self.assertEqual(g["C1"]["verdict"], "PASS")
        self.assertEqual(g["C2"]["verdict"], "PASS")
        self.assertEqual(g["N1"]["verdict"], "PASS")
        self.assertEqual(g["D1"]["open_bd_robust"], ["9000.01"])
        self.assertIn("9002.01", g["D1"]["open_bd_any"])
        self.assertEqual(g["D1"]["verdict"], "PASS")
        self.assertEqual(g["D2"]["verdict"], "FAIL")

    def test_c2_fail_and_unusable(self):
        res = [self.r("100.01", "KP", "verified", 20, pl=True, lo2=14)]
        self.assertEqual(T.grade(res)["C2"]["verdict"], "FAIL")
        u = self.r("1.01", "PC", "verified", 40, True)
        u["ephem_ok"] = False
        self.assertEqual(T.grade([u])["D1"]["verdict"], "FAIL")


class TestTransport(unittest.TestCase):
    """New in 0.1.1: the cone query no longer names a column gaiadr4.gaia_source lacks, and a run whose cone
    queries all fail stops early instead of running for hours."""

    def test_cone_query_columns(self):
        q = T.CONE_Q.format(ra=0.36196, dec=39.38381, r=5.0 / 3600.0)
        self.assertNotIn("teff_gspphot", q)
        self.assertTrue(q.startswith("SELECT source_id,ra,dec,phot_g_mean_mag,grvs_mag,rv_nb_transits,ruwe,"))
        self.assertIn("FROM gaiadr4.gaia_source", q)
        self.assertIn("AS dist", q)
        self.assertNotIn("{", q)

    def test_frozen_constants_unchanged(self):
        self.assertEqual((T.TMAG_MAX, T.P_MIN, T.P_MAX, T.RADE_MIN, T.RADE_MAX), (12.0, 0.5, 30.0, 6.0, 30.0))
        self.assertEqual((T.CONE_ARCSEC, T.DMAG_MAX, T.RV_NB_MIN, T.PHASE_ERR_MAX), (5.0, 2.0, 8, 0.10))
        self.assertEqual((T.C2_MAX_FRAC, T.N1_MAX_FRAC, T.D1_MIN, T.D2_MIN), (0.02, 0.01, 1, 10))
        self.assertEqual(T.DISPS, ("PC", "APC", "CP", "KP"))

    def test_abort_when_all_cones_fail(self):
        sample = [{"toi": "%d.01" % (1000 + i), "tid": str(i), "tfopwg_disp": "PC", "ra": str(10.0 + i),
                   "dec": "5.0", "st_tmag": "10.0", "pl_orbper": "3.0", "pl_orbpererr1": "1e-5",
                   "pl_tranmid": "2459000.0", "pl_tranmiderr1": "0.001", "st_rad": "1.0", "st_logg": "4.4"}
                  for i in range(30)]
        calls = []
        saved = (T.load_sample, T.load_archive_masses, T.cone)
        try:
            T.load_sample = lambda log: (list(sample), 30, 0)
            T.load_archive_masses = lambda log: {}
            T.cone = lambda ra, dec, cache, log: calls.append(ra) or None
            with tempfile.TemporaryDirectory(prefix="mv2-toi-blind-test-") as d:
                with self.assertRaises(SystemExit) as cm:
                    T.main(["--out-dir", d])
            self.assertEqual(cm.exception.code, 3)
            self.assertEqual(len(calls), T.ABORT_AFTER_FIRST_CONE_FAILS)
        finally:
            T.load_sample, T.load_archive_masses, T.cone = saved


if __name__ == "__main__":
    unittest.main()
