# SPDX-License-Identifier: Apache-2.0
# Tests for dr4_ebd_diag.py (MV2, Munim, Inc.; made with AI agents working in his name).
import math
import unittest

import dr4_eclipsing_bd as F
import dr4_ebd_diag as D


def row(P=2.0, tp=0.3, e=0.0, w=90.0, ecl_shift=0.0, sec=0.5, f=None):
    # Primary-behind conjunction time in Gaia time; eclipse placed ecl_shift orbits after it.
    tc = F.GAIA_T_REF_EPOCH + tp + D.conj_phase(e, w) * P
    f = f or 1.0 / P
    ref = 2700.0
    te = tc + ecl_shift * P
    ph = ((te - ref) * f) % 1.0
    return {"period": P, "t_periastron": tp, "eccentricity": e, "arg_periastron": w, "frequency": f,
            "reference_time": ref, "derived_primary_ecl_phase": ph,
            "derived_secondary_ecl_phase": (ph + sec) % 1.0 if sec is not None else None}


class TestDiag(unittest.TestCase):
    def test_circular_conjunctions_half_apart(self):
        self.assertAlmostEqual(D.conj_phase(0.0, 90.0), 0.0, places=9)
        self.assertAlmostEqual(D.conj_phase(0.0, 90.0, True), 0.5, places=9)
        self.assertAlmostEqual(D.spec_sep(0.0, 37.0), 0.0, places=9)

    def test_offsets_primary(self):
        o1, o2 = D.offsets(row(e=0.0))
        self.assertAlmostEqual(o1, 0.0, places=6)
        self.assertAlmostEqual(abs(o2), 0.5, places=6)

    def test_offsets_opposite_eccentric(self):
        e, w = 0.3, 20.0
        shift = (D.conj_phase(e, w, True) - D.conj_phase(e, w)) % 1.0
        o1, o2 = D.offsets(row(e=e, w=w, ecl_shift=shift))
        self.assertAlmostEqual(o2, 0.0, places=6)
        self.assertGreater(abs(o1), 0.05)

    def test_spec_sep_ecosw(self):
        # Small e: secondary displaced from 0.5 by about (2/pi) e cos w.
        e, w = 0.02, 0.0
        self.assertAlmostEqual(D.spec_sep(e, w), 2.0 / math.pi * e, places=3)
        self.assertAlmostEqual(D.spec_sep(0.3, 90.0), 0.0, places=9)

    def test_phot_sep(self):
        self.assertAlmostEqual(D.phot_sep(row(sec=0.5)), 0.0, places=9)
        self.assertAlmostEqual(D.phot_sep(row(sec=0.42)), 0.08, places=9)
        self.assertIsNone(D.phot_sep(row(sec=None)))

    def test_frozen_offset_agrees(self):
        r = row(e=0.1, w=200.0, ecl_shift=0.03)
        x, _ = F.conj_offset(dict(r, period_error=0.0, t_periastron_error=0.0, derived_primary_ecl_phase_error=0.0), 1.0)
        o1, _ = D.offsets(r)
        self.assertAlmostEqual(x, o1, places=9)
        self.assertAlmostEqual(o1, 0.03, places=6)

    def test_summarise(self):
        recs = [{"e_bin": "0.00-0.05", "off_primary": 0.01, "off_opposite": 0.49, "phot_sep": 0.0, "spec_sep": 0.0},
                {"e_bin": "0.20-1.00", "off_primary": 0.2, "off_opposite": 0.01, "phot_sep": 0.0, "spec_sep": 0.2},
                {"e_bin": "0.20-1.00", "off_primary": 0.2, "off_opposite": 0.3, "phot_sep": None, "spec_sep": 0.2}]
        s = D.summarise(recs)
        self.assertEqual(s["0.00-0.05"]["near_primary_behind"], 1)
        self.assertEqual(s["0.20-1.00"]["near_opposite_only"], 1)
        self.assertEqual(s["0.20-1.00"]["near_neither"], 1)
        self.assertEqual(s["0.20-1.00"]["phot_circular_but_spec_eccentric"], 1)

    def test_ids(self):
        txt = "source_id,x\n1236249956118497152,1\n\"5407287723150193792\",2\nfoo,3\n"
        self.assertEqual(D.ids_from_text(txt), {"1236249956118497152", "5407287723150193792"})


if __name__ == "__main__":
    unittest.main()
