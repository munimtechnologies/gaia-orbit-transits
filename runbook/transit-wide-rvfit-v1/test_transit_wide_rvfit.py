# test_transit_wide_rvfit.py - unit tests for the pure functions of transit_wide_rvfit.py (no network)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits (MV2, Munim, Inc.). Made with AI agents working in MV2's name; not checked by a human expert.
import math
import unittest

import toi2836_rvfit as R
import transit_wide_rvfit as W


def synth(n=40, k=0.0, p=4.0, t0=0.0, noise=0.1, err=0.5):
    rows = []
    for i in range(n):
        t = 2000.0 + 37.3 * i
        v = 20.0 + noise * math.sin(17.0 * i) - k * math.sin(2.0 * math.pi * R.phase(t, p, t0))
        rows.append({"t": t, "v": v, "e": err, "bary_ns": 0.0})
    return rows


class TestSample(unittest.TestCase):
    def test_v2_box(self):
        self.assertTrue(W.in_v2_box(11.0, 5.0, 10.0))
        self.assertFalse(W.in_v2_box(12.5, 5.0, 10.0))
        self.assertFalse(W.in_v2_box(11.0, 40.0, 10.0))
        self.assertFalse(W.in_v2_box(11.0, 5.0, 5.0))
        self.assertFalse(W.in_v2_box(11.0, 0.3, 10.0))
        self.assertFalse(W.in_v2_box(None, 5.0, 10.0))

    def test_norm_toi(self):
        r = W.norm_toi({"toi": "7728.01", "tid": "52024670", "tfopwg_disp": "PC", "ra": "10.5", "dec": "-3.25",
                        "st_tmag": "11.9", "pl_orbper": "4.374", "pl_orbpererr1": "1e-5",
                        "pl_tranmid": "2459000.5", "pl_tranmiderr1": "0.001", "pl_trandep": "2328",
                        "pl_rade": "6.27", "st_rad": "1.0", "st_logg": "4.4"})
        self.assertEqual(r["toi"], "7728.01")
        self.assertEqual(r["cat"], "TOI")
        self.assertAlmostEqual(r["tess_T0_btjd"], 2000.5, places=6)
        self.assertAlmostEqual(r["depth_ppm"], 2328.0)
        self.assertEqual(r["tfopwg_disp"], "PC")

    def test_norm_koi(self):
        r = W.norm_koi({"kepoi_name": "K00001.01", "kepid": "11446443", "koi_disposition": "CONFIRMED",
                        "ra": "286.80847", "dec": "49.316399", "koi_kepmag": "11.338", "koi_period": "2.470613377",
                        "koi_period_err1": "2.7e-08", "koi_time0bk": "122.763305", "koi_time0bk_err1": "8.7e-06",
                        "koi_depth": "14230.9", "koi_prad": "13.04", "koi_srad": "0.964", "koi_slogg": "4.457",
                        "kepler_name": "Kepler-1 b"})
        self.assertAlmostEqual(r["tess_T0_btjd"], 122.763305 + 2454833.0 - 2457000.0, places=6)
        self.assertEqual(r["tfopwg_disp"], "CP")
        self.assertEqual(r["cat"], "KOI")
        self.assertAlmostEqual(r["mag"], 11.338)

    def test_norm_k2(self):
        r = W.norm_k2({"pl_name": "EPIC 205570849.01", "epic_hostname": "EPIC 205570849", "disposition": "CANDIDATE",
                       "ra": "244.86", "dec": "-16.69", "sy_kepmag": "12.122", "pl_orbper": "16.858",
                       "pl_orbpererr1": "0.0011", "pl_tranmid": "2456894.6723", "pl_tranmiderr1": "0.0032",
                       "pl_trandep": "1.1", "pl_rade": "5.6"})
        self.assertEqual(r["tfopwg_disp"], "PC")
        self.assertAlmostEqual(r["depth_ppm"], 11000.0)
        self.assertAlmostEqual(r["tess_T0_btjd"], 2456894.6723 - 2457000.0, places=6)
        r2 = W.norm_k2({"pl_name": "x", "disposition": "CONFIRMED", "pl_trandep": ""})
        self.assertIsNone(r2["depth_ppm"])
        self.assertIsNone(r2["tess_T0_btjd"])

    def test_dedup(self):
        a = {"id": "TOI-1", "ra": 100.0, "dec": 20.0, "tess_P": 5.0}
        near_same = {"id": "K1", "ra": 100.0, "dec": 20.0 + 1.0 / 3600.0, "tess_P": 5.01}
        near_other = {"id": "K2", "ra": 100.0, "dec": 20.0 + 1.0 / 3600.0, "tess_P": 7.0}
        far = {"id": "K3", "ra": 101.0, "dec": 20.0, "tess_P": 5.0}
        keep, dropped = W.dedup([a], [near_same, near_other, far])
        self.assertEqual([k["id"] for k in keep], ["K2", "K3"])
        self.assertEqual(dropped, [["K1", "TOI-1"]])

    def test_host_mass(self):
        self.assertAlmostEqual(W.host_mass(4.438, 1.0), 1.0)
        self.assertIsNone(W.host_mass(None, 1.0))
        self.assertIsNone(W.host_mass(1.0, 0.1))


class TestCones(unittest.TestCase):
    def test_batch_query(self):
        q = W.batch_query([{"ra": 10.0, "dec": 10.0}, {"ra": 20.0, "dec": -20.0}, {"ra": 30.0, "dec": 30.0}])
        self.assertTrue(q.startswith("SELECT source_id,ra,dec,"))
        self.assertEqual(q.count(" OR "), 2)
        self.assertEqual(q.count("CONTAINS"), 3)
        self.assertIn("gaiadr4.gaia_source", q)

    def test_assign(self):
        t = [{"ra": 10.0, "dec": 10.0}, {"ra": 50.0, "dec": 50.0}]
        rows = [{"source_id": "1", "ra": "10.0", "dec": str(10.0 + 2.0 / 3600.0), "phot_g_mean_mag": "11"},
                {"source_id": "2", "ra": "10.0", "dec": str(10.0 + 6.0 / 3600.0), "phot_g_mean_mag": "12"},
                {"source_id": "3", "ra": "", "dec": "10.0", "phot_g_mean_mag": "12"}]
        out = W.assign(t, rows)
        self.assertEqual(len(out), 2)
        self.assertEqual([h["source_id"] for h in out[0]], ["1"])
        self.assertAlmostEqual(float(out[0][0]["dist"]), 2.0, places=2)
        self.assertEqual(out[1], [])
        self.assertNotIn("dist", rows[0])

    def test_pick_gaia(self):
        rows = [{"source_id": "a", "phot_g_mean_mag": "10.5"}, {"source_id": "b", "phot_g_mean_mag": "9.0"},
                {"source_id": "c", "phot_g_mean_mag": "13.0"}]
        best, others = W.pick_gaia(rows, 10.0)
        self.assertEqual(best["source_id"], "b")
        self.assertEqual(len(others), 2)
        best, others = W.pick_gaia(rows, 16.0)
        self.assertIsNone(best)


class TestFits(unittest.TestCase):
    def test_phase_err(self):
        self.assertIsNone(W.phase_err_orbits([1900.0], 10.0, None, 0.0, 0.01))
        pe = W.phase_err_orbits([1802.5 + 100.0], 10.0, 0.001, 0.0, 0.01)
        self.assertAlmostEqual(pe, 0.002, places=9)

    def test_k_for_mass(self):
        for p, m in ((4.0, 1.0), (40.0, 0.5), (1.2, 1.6)):
            k = W.k_for_mass(50.0, p, m)
            self.assertAlmostEqual(R.companion_mass_mjup(k, p, m), 50.0, places=5)

    def test_injection_recovered(self):
        base = synth()
        f0 = W.safe_assess(base, 4.0, 0.0, 1.0)
        self.assertEqual(f0["status"], "not verified")
        k = W.k_for_mass(50.0, 4.0, 1.0)
        self.assertGreater(k, 3.0)
        fi = W.safe_assess(W.inject(base, k, 4.0, 0.0), 4.0, 0.0, 1.0)
        self.assertEqual(fi["status"], "verified")
        self.assertAlmostEqual(fi["K_kms"], k, delta=0.2)
        self.assertAlmostEqual(fi["m2_mjup"], 50.0, delta=3.0)

    def test_singular(self):
        rows = [{"t": 2000.0, "v": 1.0, "e": 0.5, "bary_ns": 0.0} for _ in range(10)]
        f = W.safe_assess(rows, 4.0, 0.0, 1.0)      # must not raise, whatever the rounding does
        self.assertIn("status", f)


class TestNss(unittest.TestCase):
    def test_period_related(self):
        self.assertTrue(W.period_related(10.1, 5.0, 0.02))
        self.assertTrue(W.period_related(2.51, 5.0, 0.02))
        self.assertFalse(W.period_related(7.0, 5.0, 0.02))
        self.assertFalse(W.period_related(None, 5.0, 0.02))

    def test_nss_flags(self):
        f = W.nss_flags(5.0, [{"solution_type": "SB1", "period": "5.05"}],
                        [{"nss_solution_type": "SB1", "period": "5.03", "eccentricity": "0.4"},
                         {"nss_solution_type": "SB1", "period": "5.2"}])
        self.assertEqual(f["V6"], "pass")
        self.assertEqual(len(f["dr4_same_period"]), 1)
        self.assertEqual(len(f["dr3_at_period"]), 1)
        self.assertAlmostEqual(f["dr3_at_period"][0]["e"], 0.4)
        g = W.nss_flags(5.0, [{"solution_type": "Orbital", "period": "550"}], [])
        self.assertEqual(g["V6"], "fail")
        self.assertEqual(g["dr4_other_period"], [["Orbital", 550.0]])
        h = W.nss_flags(5.0, [], [])
        self.assertEqual(h["V6"], "pass")

    def test_archive_match(self):
        idx = {20: [{"pl_name": "X b", "ra": "100.0", "dec": "20.0001", "pl_orbper": "5.0", "pl_bmassj": "1.0"}]}
        self.assertEqual(W.archive_match(idx, {"ra": 100.0, "dec": 20.0, "tess_P": 5.02})["pl_name"], "X b")
        self.assertIsNone(W.archive_match(idx, {"ra": 100.0, "dec": 20.0, "tess_P": 6.0}))
        self.assertIsNone(W.archive_match(idx, {"ra": 100.1, "dec": 20.0, "tess_P": 5.0}))


class TestGrade(unittest.TestCase):
    def _row(self, i, **kw):
        r = {"cat": "TOI", "id": "T%d" % i, "mag": 11.0, "tess_P": 5.0, "ephem_ok": True, "tfopwg_disp": "CP",
             "fit": {"status": "not verified", "m2_mjup": 1.0}, "null": ["not verified"] * 3,
             "inj_verified": i < 15, "host_mass_assumed": False}
        r.update(kw)
        return r

    def test_grade(self):
        rows = [self._row(i) for i in range(25)]
        rows.append(self._row(99, tfopwg_disp="PC", fit={"status": "verified", "m2_mjup": 40.0, "bd_robust": True},
                              vet={"vetted": True}, nss={"V6": "pass"}, inj_verified=None))
        rows.append(self._row(98, tfopwg_disp="PC", fit={"status": "verified", "m2_mjup": 40.0, "bd_robust": True},
                              vet={"vetted": True}, nss={"V6": "fail"}, inj_verified=None))
        rows.append(self._row(97, ephem_ok=False, fit={"status": "verified", "m2_mjup": 40.0, "bd_robust": True}))
        g = W.grade(rows)
        self.assertEqual(g["N1"]["verdict"], "PASS")
        self.assertEqual(g["N1"]["null_fits"], 81)
        self.assertEqual(g["C2"]["verdict"], "not gradable")
        self.assertEqual(g["I1"]["n"], 25)
        self.assertEqual(g["I1"]["recovered"], 15)
        self.assertEqual(g["I1"]["verdict"], "PASS")
        self.assertEqual(g["D1"]["open_bd_vetted"], ["T99"])
        self.assertEqual(g["D1"]["verdict"], "PASS")
        self.assertEqual(sorted(g["D1"]["open_bd_any"]), ["T98", "T99"])
        self.assertEqual(g["D2"]["verdict"], "FAIL")
        self.assertEqual(g["E_injection_by_bin"]["TOI|mag<=11|3-10"], {"n": 25, "recovered": 15})


if __name__ == "__main__":
    unittest.main()
