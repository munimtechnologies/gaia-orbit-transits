# SPDX-License-Identifier: Apache-2.0
# Tests for dr4_transit_orbits.py (MV2, Munim, Inc.). Made with AI agents working in MV2's name.
# The expected numbers were computed by hand on 2 Dec 2026 and are the ones published in
# data/dr4-transit-orbits/toi2836_graded.json; the code must reproduce them.
import json
import os
import shutil
import tempfile
import unittest

import dr4_transit_orbits as d

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "data", "dr4-transit-orbits", "transit_x_orbit.csv")
JSN = os.path.join(HERE, "data", "dr4-transit-orbits", "toi2836_graded.json")


class MatchTests(unittest.TestCase):
    def test_ratios(self):
        self.assertEqual(d.match_ratio(3.238027, 3.238037), 1.0)
        self.assertEqual(d.match_ratio(2.752092, 5.504562), 0.5)
        self.assertEqual(d.match_ratio(26.59574, 13.29606), 2.0)
        self.assertIsNone(d.match_ratio(2.736877, 2.837018))
        self.assertIsNone(d.match_ratio(6.523157, 2.174307))  # 1:3 is not in the rule

    def test_census(self):
        c = d.census(d.load_rows(CSV))
        self.assertEqual(c["n_rows"], 81)
        self.assertEqual(c["counts"], {"1": 21, "2": 1, "0.5": 2, "none": 57})
        self.assertEqual(c["n_matched"], 24)
        self.assertEqual(c["n_matched_K_below_10"], 3)
        for sid in ("4955371367334610048", "2881784280929695360", "5595993948897473280"):
            self.assertIn(sid, c["matched_source_ids"])


class MassTests(unittest.TestCase):
    def test_sun_jupiter_scale(self):
        # 1 M_Jup around 1 M_sun at 1 yr gives K = 28.43 m/s
        self.assertAlmostEqual(d.companion_mass_mjup(0.0284329, 365.25, 1.0 - 1.0 / 1047.57), 1.0, places=3)

    def test_controls(self):
        c = d.controls()
        self.assertAlmostEqual(c["WASP-18"]["gaia_m2_mjup"], 10.12, delta=0.05)
        self.assertAlmostEqual(c["WASP-18"]["gaia_m2_err"], 1.03, delta=0.05)
        self.assertAlmostEqual(c["KELT-1"]["gaia_m2_mjup"], 31.53, delta=0.05)
        self.assertAlmostEqual(c["KELT-1"]["gaia_m2_err"], 3.74, delta=0.05)
        self.assertLess(abs(c["WASP-18"]["diff_sigma"]), 0.1)
        self.assertAlmostEqual(c["KELT-1"]["diff_sigma"], 1.08, delta=0.03)
        self.assertEqual(c["WASP-18"]["match"], 1.0)
        self.assertEqual(c["KELT-1"]["match"], 1.0)


class Toi2836Tests(unittest.TestCase):
    def setUp(self):
        self.r = d.toi2836()

    def test_period(self):
        self.assertAlmostEqual(self.r["period_orbit_minus_toi_d"], 0.0001048, delta=2e-7)
        self.assertAlmostEqual(self.r["period_orbit_minus_toi_sigma"], 0.52, delta=0.01)

    def test_mass(self):
        self.assertAlmostEqual(self.r["m2_mjup"], 78.16, delta=0.1)
        self.assertAlmostEqual(self.r["m2_msun"], 0.0746, delta=0.0002)
        self.assertAlmostEqual(self.r["m2_mjup_K_minus_1sigma"], 71.62, delta=0.1)
        self.assertAlmostEqual(self.r["m2_mjup_K_plus_1sigma"], 84.74, delta=0.1)
        self.assertAlmostEqual(self.r["m2_mjup_host_minus_1sigma"], 69.60, delta=0.1)
        self.assertAlmostEqual(self.r["m2_mjup_host_plus_1sigma"], 86.26, delta=0.1)

    def test_conjunction(self):
        self.assertAlmostEqual(self.r["gaia_conj_behind_phase_after_tp"], 0.048252, delta=2e-5)
        self.assertAlmostEqual(self.r["gaia_conj_front_minus_behind_orbits"], 0.5109, delta=5e-4)
        self.assertAlmostEqual(self.r["gaia_conj_behind_btjd"], 937.0191, delta=2e-4)
        self.assertEqual(self.r["toi_cycle"], -406)
        self.assertAlmostEqual(self.r["toi_transit_btjd_at_cycle"], 937.0674, delta=2e-4)
        self.assertAlmostEqual(self.r["conj_minus_transit_d"], -0.0484, delta=3e-4)
        self.assertAlmostEqual(self.r["conj_minus_transit_orbits"], -0.0149, delta=2e-4)
        self.assertAlmostEqual(self.r["toi_ephemeris_error_at_cycle_d"], 0.0026, delta=1e-4)

    def test_gaia_transit_time(self):
        self.assertAlmostEqual(self.r["gaia_transit_btjd"], 969.4448, delta=2e-4)
        self.assertAlmostEqual(self.r["gaia_transit_minus_toi_min"], -2.9, delta=0.2)

    def test_host(self):
        self.assertAlmostEqual(self.r["host_distance_pc"], 394.30, delta=0.05)
        self.assertAlmostEqual(self.r["host_abs_G_no_extinction"], 3.836, delta=0.002)

    def test_published_json_agrees(self):
        with open(JSN, encoding="utf-8") as fh:
            pub = json.load(fh)
        res = pub["toi2836"]["results"]
        self.assertAlmostEqual(res["m2_mjup"], self.r["m2_mjup"], delta=0.1)
        self.assertAlmostEqual(res["conj_minus_transit_d"], self.r["conj_minus_transit_d"], delta=3e-4)
        self.assertEqual(pub["census"]["counts"], d.census(d.load_rows(CSV))["counts"])


class MainTests(unittest.TestCase):
    def test_main_writes(self):
        tmp = tempfile.mkdtemp(prefix="mv2-dr4-transit-orbits-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(d.main(["--csv", CSV, "--out-dir", tmp]), 0)
        self.assertTrue(os.path.exists(os.path.join(tmp, "toi2836_graded_code.json")))


if __name__ == "__main__":
    unittest.main()
