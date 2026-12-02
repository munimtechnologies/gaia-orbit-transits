# SPDX-License-Identifier: Apache-2.0
# Unit tests for dr4_step0.py 0.1.0 (gaia-orbit-transits, MV2 of Munim, Inc.; made with AI agents).
# Every expected value is worked out by hand in the comments.
import io
import unittest
import zipfile

import dr4_step0 as S

PN_1316, PD_1316 = 1.6261734, 1.62628433
PN_3384 = 4.000757
TOY = {"P": 10.0, "T0": 0.0, "sec": 0.5, "hw": 0.035, "core": 0.015}


def base_points():
    # t = 2.5 + 10 j -> phase exactly 0.25 (out of window); 25 at 10.000, 25 at 10.002
    return [(2.5 + 10.0 * j, 10.0 if j % 2 == 0 else 10.002) for j in range(50)]


class TestD1(unittest.TestCase):
    def test_neowise(self):
        # dn = 6e-7 < dd = 1.1033e-4 and 6e-7 <= 3 * 5e-6
        self.assertEqual(S.d1_verdict(1.6261740, 0.000005, PN_1316, PD_1316), "NEOWISE_FAVOURED")

    def test_dr3(self):
        # dd = 4.33e-6 < dn = 1.066e-4 and 4.33e-6 <= 3e-5
        self.assertEqual(S.d1_verdict(1.62628, 0.00001, PN_1316, PD_1316), "DR3_FAVOURED")

    def test_neither(self):
        # dn = 2.66e-5 < dd = 8.433e-5 but 2.66e-5 > 3e-6
        self.assertEqual(S.d1_verdict(1.6262, 0.000001, PN_1316, PD_1316), "NEITHER")

    def test_absent(self):
        self.assertEqual(S.d1_verdict(None, None, PN_1316, PD_1316), "ABSENT")


class TestD2(unittest.TestCase):
    def test_double(self):
        v, p = S.d2_verdict(1.0 / 8.001514, PN_3384)
        self.assertEqual(v, "PASS")
        self.assertAlmostEqual(p, 8.001514, places=6)

    def test_other(self):
        self.assertEqual(S.d2_verdict(1.0 / 3.0, PN_3384)[0], "OTHER_PERIOD")

    def test_tolerance(self):
        self.assertEqual(S.d2_verdict(1.0 / (PN_3384 * 1.0009), PN_3384)[0], "PASS")
        self.assertEqual(S.d2_verdict(1.0 / (PN_3384 * 1.0011), PN_3384)[0], "OTHER_PERIOD")

    def test_absent(self):
        self.assertEqual(S.d2_verdict(None, PN_3384), ("ABSENT", None))


class TestPick(unittest.TestCase):
    def test_dr4_id(self):
        rows = [{"source_id": "111", "dr3_source_id": "999", "angular_distance": "50.0"},
                {"source_id": "222", "dr3_source_id": "999", "angular_distance": "3.0"},
                {"source_id": "333", "dr3_source_id": "888", "angular_distance": "0.1"}]
        self.assertEqual(S.pick_dr4_id(rows, "999"), "222")
        self.assertEqual(S.pick_dr4_id(rows, "888"), "333")
        self.assertIsNone(S.pick_dr4_id(rows, "777"))

    def test_orbit(self):
        rows = [{"solution_type": "Orbital", "period": "4.0", "period_error": "0.00001"},
                {"solution_type": "SB1", "period": "4.0007", "period_error": "0.0003"},
                {"solution_type": "AstroSpectroSB1", "period": "4.0008", "period_error": "0.0001"}]
        self.assertEqual(S.pick_orbit(rows)["period"], "4.0008")
        self.assertIsNone(S.pick_orbit(rows[:1]))
        self.assertEqual(S.pick_orbit([{"nss_solution_type": "SB2", "period": "2", "period_error": "1"}])["period"],
                         "2")


STANDARD = """# %ECSV 1.0
source_id,transit_id,band,time,mag,flux,flux_error,flux_over_error,rejected_by_photometry,rejected_by_variability,other_flags,solution_id
1,10,G,2800.0,10.5,1,1,1,false,false,4096,1
1,10,BP,2800.0,10.9,1,1,1,false,false,0,1
1,11,G,2801.0,10.6,1,1,1,true,false,0,1
1,12,G,2600.0,10.4,1,1,1,false,true,,1
"""

GAIA = """solution_id,source_id,transit_id,g_n_obs,g_obs_time,g_flux,g_flux_error,g_mag
1,1,10,9,2800.0,1000.0,1.0,10.5
1,1,11,0,2801.0,1000.0,1.0,10.6
1,1,12,9,2802.0,,,10.7
1,1,13,9,2803.0,-5,1.0,10.8
"""


class TestParse(unittest.TestCase):
    def test_standard(self):
        mode, cols, rows = S.parse_epochs(STANDARD)
        self.assertEqual(mode, "DATAMODEL_STANDARD")
        self.assertEqual([r["btjd"] for r in rows], [797.5, 997.5, 998.5])  # t - 1802.5, BP dropped
        self.assertEqual([r["rejected_phot"] for r in rows], [0, 0, 1])
        self.assertEqual([r["rejected_var"] for r in rows], [1, 0, 0])
        self.assertEqual([r["noisy"] for r in rows], [None, True, False])  # 4096 >> 12 & 1 = 1
        self.assertEqual(S.usable(rows, True), [(997.5, 10.5)])
        self.assertEqual(S.usable(rows, False), [(997.5, 10.5)])

    def test_gaia(self):
        mode, cols, rows = S.parse_epochs(GAIA)
        self.assertEqual(mode, "DATAMODEL_GAIA")
        self.assertEqual([r["btjd"] for r in rows], [997.5, 998.5, 999.5, 1000.5])
        self.assertEqual([r["rejected_phot"] for r in rows], [0, 1, 1, 1])  # g_n_obs 0, no flux, flux <= 0
        self.assertEqual(S.usable(rows), [(997.5, 10.5)])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            S.parse_epochs("a,b\n1,2\n")

    def test_bjd(self):
        self.assertAlmostEqual(S._row(2458000.0, 10.0, False, False, None)["btjd"], 1000.0)

    def test_unpack(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("EPOCH_PHOTOMETRY-Gaia DR4 1.csv", "x")
            z.writestr("readme.xml", "<a/>")
        self.assertEqual(S.unpack(buf.getvalue()), [("EPOCH_PHOTOMETRY-Gaia DR4 1.csv", "x")])
        self.assertEqual(S.unpack(b"a,b\n"), [("reply.csv", "a,b\n")])
        with self.assertRaises(RuntimeError):
            S.unpack(b"<?xml version='1.0'?><VOTABLE/>")


class TestGrade(unittest.TestCase):
    def test_phase(self):
        self.assertAlmostEqual(S.phase(389.4197 + 3.75 * PN_3384, 389.4197, PN_3384), -0.25, places=9)
        self.assertLess(S.cdist(S.phase(389.4197 + 2.5 * PN_3384, 389.4197, PN_3384), 0.5), 1e-9)

    def test_confirmed(self):
        # 56 points: m0 = 10.002, MAD 0.002 -> thr 0.04; 6 faint (depth 0.198) at phase 0 on 6 days
        tp = base_points() + [(10.0 * j, 10.2) for j in range(1, 7)]
        g = S.grade_band(tp, TOY)
        self.assertAlmostEqual(g["m0"], 10.002)
        self.assertAlmostEqual(g["threshold"], 0.04)
        self.assertEqual((g["n_faint"], g["k_in_window"], g["k_primary"], g["nights_in_window"]), (6, 6, 6, 6))
        self.assertAlmostEqual(g["p_binom"] / 0.14 ** 6, 1.0, places=9)
        self.assertEqual(g["n_core_primary"], 6)
        self.assertEqual(g["verdict"], "CONFIRMED")

    def test_fail(self):
        # same baseline, 6 faint epochs at phase 0.25: k = 0 of n = 6 <= 2w = 0.28 -> FAIL
        tp = base_points() + [(2.5 + 10.0 * j, 10.2) for j in range(50, 56)]
        g = S.grade_band(tp, TOY)
        self.assertEqual((g["n_faint"], g["k_in_window"]), (6, 0))
        self.assertEqual(g["verdict"], "FAIL")

    def test_unusable(self):
        self.assertEqual(S.grade_band(base_points()[:10], TOY)["verdict"], "UNUSABLE")

    def test_pair_star(self):
        star = S.STARS["TYC 1316-1554-1"]
        r = S.grade_pair_star("TYC 1316-1554-1", star, "3350075697770930304",
                              [{"solution_type": "SB1", "period": "1.6261740", "period_error": "0.000005"}],
                              [], [])
        self.assertEqual(r["D1"]["verdict"], "NEOWISE_FAVOURED")
        self.assertEqual(r["D2"]["verdict"], "ABSENT")
        self.assertEqual(r["D3"]["verdict"], "UNUSABLE")
        self.assertEqual(r["overall"], "NOT_CONFIRMED_BY_D3")


if __name__ == "__main__":
    unittest.main()
