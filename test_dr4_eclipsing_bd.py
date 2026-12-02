# SPDX-License-Identifier: Apache-2.0
# Tests for dr4_eclipsing_bd.py (gaia-orbit-transits, MV2, Munim, Inc.). Made with AI agents. Standard library only.
import math
import unittest

import dr4_eclipsing_bd as m


def synth_row(ph_shift=0.0, K=5.0, depth=0.011, sec=None, freq_ratio=1.0, model="ONEGAUSSIAN", r1=1.0):
    """A path-B joined row whose primary eclipse falls exactly on the velocity conjunction (+ ph_shift orbits)."""
    P = 3.0
    tp = 0.1
    t_conj = m.GAIA_T_REF_EPOCH + tp + 0.25 * P        # e = 0, w = 0 -> conjunction a quarter orbit after Tp
    f = 1.0 / (P * freq_ratio)
    ref = 2700.0
    ph = (((t_conj + ph_shift * P) - ref) * f) % 1.0
    return {"source_id": "1", "solution_type": "SB1", "period": str(P), "period_error": "0.00001",
            "t_periastron": str(tp), "t_periastron_error": "0.01", "eccentricity": "0", "arg_periastron": "0",
            "semi_amplitude_primary": str(K), "semi_amplitude_primary_error": "0.5", "frequency": repr(f),
            "reference_time": str(ref), "derived_primary_ecl_phase": repr(ph),
            "derived_primary_ecl_phase_error": "0.002", "derived_primary_ecl_depth": str(depth),
            "derived_secondary_ecl_depth": "" if sec is None else str(sec), "model_type": model,
            "mass_flame": "1.0", "radius_flame": str(r1), "bp_rp": "0.82", "parallax": "5", "phot_g_mean_mag": "11",
            "ra": "10.0", "dec": "-20.0"}


class PureTests(unittest.TestCase):
    def test_match_ratio(self):
        self.assertEqual(m.match_ratio(3.0, 3.0005), 1.0)
        self.assertEqual(m.match_ratio(6.0, 3.0), 2.0)
        self.assertEqual(m.match_ratio(1.5, 3.0), 0.5)
        self.assertIsNone(m.match_ratio(3.1, 3.0))
        self.assertIsNone(m.match_ratio(None, 3.0))

    def test_mass_reproduces_toi2836(self):
        # toi2836_rvfit.json: K = 8.42 km/s, P = 3.2379325 d, host 1.322 Msun -> 76.55 MJup
        self.assertAlmostEqual(m.companion_mass_mjup(8.42, 3.2379325, 1.322), 76.55, delta=0.15)
        self.assertIsNone(m.companion_mass_mjup(-1.0, 3.0, 1.0))
        # sin i < 1 raises the mass
        self.assertGreater(m.companion_mass_mjup(5.0, 3.0, 1.0, 0.0, math.sin(math.radians(60))),
                           m.companion_mass_mjup(5.0, 3.0, 1.0))

    def test_classify(self):
        self.assertEqual(m.classify(10), "planet-mass")
        self.assertEqual(m.classify(50), "brown-dwarf")
        self.assertEqual(m.classify(85), "star")
        self.assertEqual(m.classify(None), "unknown")

    def test_phase_behind(self):
        self.assertAlmostEqual(m.phase_behind(0.0, 0.0), 0.25)
        self.assertAlmostEqual(m.phase_behind(0.0, 90.0), 0.0)
        self.assertAlmostEqual(m.phase_behind(0.0, 180.0), 0.75)

    def test_wrap(self):
        self.assertAlmostEqual(m.wrap(0.98), -0.02)
        self.assertAlmostEqual(m.wrap(-19.0), 0.0)

    def test_conj_offset(self):
        x, err = m.conj_offset(synth_row(), 1.0)
        self.assertAlmostEqual(x, 0.0, places=6)
        self.assertLess(err, 0.05)
        x, _ = m.conj_offset(synth_row(ph_shift=0.03), 1.0)
        self.assertAlmostEqual(x, 0.03, places=6)
        x, _ = m.conj_offset(synth_row(ph_shift=0.5), 1.0)
        self.assertAlmostEqual(abs(x), 0.5, places=6)

    def test_depth_radius(self):
        self.assertAlmostEqual(m.r2_from_depth(0.01, 1.0), math.sqrt(1 - 10 ** (-0.004)), places=9)
        self.assertIsNone(m.r2_from_depth(None, 1.0))
        self.assertIsNone(m.depth_frac(0.0))

    def test_interp_dwarf(self):
        mm, rr = m.interp_dwarf(0.82)
        self.assertAlmostEqual(mm, 1.0)
        self.assertAlmostEqual(rr, 1.0)
        self.assertEqual(m.interp_dwarf(9.0), (0.10, 0.13))
        self.assertEqual(m.interp_dwarf(None), (None, None))

    def test_host_params(self):
        self.assertEqual(m.host_params({"mass_flame": "1.1", "radius_flame": "1.2"})[2], "FLAME")
        mass, rad, src, giant = m.host_params({"bp_rp": "1.2", "parallax": "1.0", "phot_g_mean_mag": "9.0"})
        self.assertEqual(src, "dwarf colour relation")
        self.assertTrue(giant)                       # M_G = -1 with BP-RP 1.2


class PathTests(unittest.TestCase):
    def test_bd_candidate_passes(self):
        p = m.evaluate_b(synth_row())
        self.assertEqual(p["ratio"], 1.0)
        self.assertEqual(p["class"], "brown-dwarf")
        self.assertTrue(p["passes_gates"], p["gates"])
        self.assertAlmostEqual(p["P_fix"], 3.0, places=9)

    def test_gates_fail(self):
        self.assertFalse(m.evaluate_b(synth_row(ph_shift=0.2))["gates"]["B4_eclipse_at_conjunction"])
        self.assertFalse(m.evaluate_b(synth_row(sec=0.005))["gates"]["B6_no_bright_secondary"])
        self.assertFalse(m.evaluate_b(synth_row(depth=0.2))["gates"]["B5_small_eclipser"])
        self.assertFalse(m.evaluate_b(synth_row(model="ELLIPSOIDAL"))["gates"]["B3_eclipse_in_model"])
        self.assertFalse(m.evaluate_b(synth_row(r1=3.0))["gates"]["B7_dwarf_host"])
        half = m.evaluate_b(synth_row(freq_ratio=0.5))
        self.assertEqual(half["ratio"], 0.5)
        self.assertFalse(half["gates"]["B1_ratio_1_or_2"])
        dbl = m.evaluate_b(synth_row(freq_ratio=2.0))
        self.assertEqual(dbl["ratio"], 2.0)
        self.assertTrue(dbl["gates"]["B4_eclipse_at_conjunction"])
        self.assertAlmostEqual(dbl["P_fix"], 3.0, places=9)
        self.assertIsNone(m.evaluate_b(dict(synth_row(), frequency="0.31")))

    def test_path_a(self):
        row = {"source_id": "2", "solution_type": "EclipsingSpectroSB1", "period": "4.0", "eccentricity": "0",
               "semi_amplitude_primary": "6.0", "semi_amplitude_primary_error": "0.6", "inclination": "88",
               "g_luminosity_ratio": "0.001", "eclipse_time_primary": "1.5", "mass_flame": "0.9",
               "radius_flame": "0.9", "ra": "1", "dec": "2", "derived_primary_ecl_depth": "0.011",
               "derived_secondary_ecl_depth": ""}
        p = m.evaluate_a(row)
        self.assertEqual(p["class"], "brown-dwarf")
        self.assertTrue(p["passes_gates"], p["gates"])
        self.assertAlmostEqual(p["t_ecl_gaia"], m.GAIA_T_REF_EPOCH + 1.5)
        self.assertFalse(m.evaluate_a(dict(row, g_luminosity_ratio="0.2"))["passes_gates"])
        # Amendment 1: no Gaia eclipse depth, or a bright secondary eclipse, fails path A
        self.assertFalse(m.evaluate_a(dict(row, derived_primary_ecl_depth=""))["gates"]["A4_small_eclipser"])
        self.assertFalse(m.evaluate_a(dict(row, derived_secondary_ecl_depth="0.008"))["gates"]["A5_no_bright_secondary"])

    def test_path_a_exploratory_row_rejected(self):
        # Gaia DR4 1236249956118497152 as read on 2 Dec 2026 (EclipsingSpectroSB1 + vari_eclipsing_binary rows):
        # K = 4.77 km/s at P = 0.735 d looks like ~21 MJup, but both eclipses are ~0.08 mag deep -> luminous companion.
        row = {"source_id": "1236249956118497152", "solution_type": "EclipsingSpectroSB1",
               "period": "0.7347807192263867", "eccentricity": "", "semi_amplitude_primary": "4.769058065911283",
               "semi_amplitude_primary_error": "0.6110135", "inclination": "83.67051494450445",
               "g_luminosity_ratio": "0.00680665", "bp_rp": "0.51431465", "parallax": "3.346424811733888",
               "phot_g_mean_mag": "9.516605", "derived_primary_ecl_depth": "0.07902743",
               "derived_secondary_ecl_depth": "0.072033346"}
        p = m.evaluate_a(row)
        self.assertEqual(p["class"], "brown-dwarf")              # the naive mass is brown-dwarf-like ...
        self.assertTrue(p["gates"]["A2_faint_companion"])        # ... and Gaia's luminosity ratio does not object ...
        self.assertFalse(p["gates"]["A4_small_eclipser"])        # ... but the eclipse depth does
        self.assertFalse(p["gates"]["A5_no_bright_secondary"])
        self.assertFalse(p["passes_gates"])


class RvTests(unittest.TestCase):
    def epochs(self, K=8.0, shift=0.0, n=30):
        P, t0 = 3.0, 2000.0
        out = []
        for i in range(n):
            t = 1700.0 + 37.3 * i + 0.61 * (i * i % 7)
            ph = (t - t0) / P
            v = 20.0 - K * math.sin(2 * math.pi * (ph - shift)) + (0.3 if i % 2 else -0.3)
            out.append((t, v, 1.0))
        return out, P, t0

    def test_fit_recovers(self):
        ep, P, t0 = self.epochs()
        f = m.rv_fit(ep, P, t0)
        self.assertAlmostEqual(f["K"], 8.0, delta=0.4)
        self.assertLess(abs(f["b"]), 0.5)
        self.assertTrue(m.rv_check(f)["pass"])

    def test_fit_rejects_wrong_phase(self):
        ep, P, t0 = self.epochs(shift=0.5)          # velocity orbit half an orbit out: K comes out negative
        self.assertFalse(m.rv_check(m.rv_fit(ep, P, t0))["pass"])
        ep, P, t0 = self.epochs(shift=0.25)         # quarter orbit out: large b
        self.assertFalse(m.rv_check(m.rv_fit(ep, P, t0))["pass"])

    def test_fit_needs_signal(self):
        ep, P, t0 = self.epochs(K=0.0)
        self.assertFalse(m.rv_check(m.rv_fit(ep, P, t0))["pass"])
        self.assertIsNone(m.rv_fit(ep[:3], P, t0))
        self.assertFalse(m.rv_check(None)["pass"])

    def test_parse_epoch_csv(self):
        txt = ("# comment\nsource_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag\n"
               "1,2000.5,10.0,2.0,true\n1,2001.5,12.0,2.0,false\n1,2002.5,,2.0,true\n1,2003.5,11.0,1.5,True\n")
        self.assertEqual(m.parse_epoch_csv(txt), [(2000.5, 10.0, 2.0), (2003.5, 11.0, 1.5)])


class GradeTests(unittest.TestCase):
    def test_shuffle_null_small(self):
        import random
        rng = random.Random(1)
        p = [rng.uniform(0.5, 20.0) for _ in range(300)]
        self.assertLess(m.shuffle_null(p, p, n=50), 5.0)   # ~1 fixed point + ~0.6 chance matches per shuffle

    def test_grade(self):
        pairs = [m.evaluate_b(synth_row()) for _ in range(4)] + [m.evaluate_b(synth_row(ph_shift=0.2))]
        g = m.grade(pairs, 0.01, pairs[:3], [{"within_3sigma": True}] * 2)
        self.assertEqual(g["H1"]["verdict"], "FAIL")
        self.assertEqual(g["H2"]["verdict"], "PASS")
        self.assertAlmostEqual(g["H3"]["fraction"], 0.8)
        self.assertEqual(g["H3"]["verdict"], "PASS")
        self.assertEqual(g["H4"]["verdict"], "PASS")
        self.assertEqual(g["H6"]["verdict"], "not gradable")

    def test_controls(self):
        p = m.evaluate_b(synth_row())
        known = [{"pl_name": "X b", "ra": "10.0001", "dec": "-20.0001", "pl_orbper": "3.001",
                  "pl_bmassj": str(round(p["m2_mjup"], 3)), "pl_bmassjerr1": "1", "pl_bmassjerr2": "-1"},
                 {"pl_name": "far", "ra": "11", "dec": "-20", "pl_orbper": "3.0", "pl_bmassj": "1"}]
        c = m.controls_for([p], known)
        self.assertEqual(len(c), 1)
        self.assertTrue(c[0]["within_3sigma"])

    def test_queries(self):
        self.assertIn("gaiadr4.vari_eclipsing_binary", m.query_b())
        self.assertIn("gaiadr4.ap_xp", m.query_b())
        self.assertNotIn("ap_xp", m.query_b(False))
        self.assertIn("EclipsingSpectroSB1", m.query_a())


if __name__ == "__main__":
    unittest.main()
