# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 MV2, Munim, Inc. Made with AI agents working in MV2's name.
"""Tests for dr4_datalink (stdlib unittest; no network, no other repo modules needed)."""
import math
import types
import unittest

import dr4_datalink as d

# The three templates exactly as frozen in sb2_ecl_dr4 0.1.0 (af65d7b).
OLD = (
    "https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={sid}"
    "&FORMAT=CSV&RELEASE=Gaia%20DR4&DATA_STRUCTURE=INDIVIDUAL&VALID_DATA=false",
    "https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID={sid}"
    "&FORMAT=CSV&VALID_DATA=false&RETRIEVAL_LEVEL=RAW&RELEASE=Gaia%20DR4",
    "https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID=Gaia%20DR4%20{sid}"
    "&FORMAT=CSV&VALID_DATA=false&RETRIEVAL_LEVEL=RAW",
)

GAIA_MODEL_CSV = (
    "solution_id,source_id,transit_id,g_n_obs,g_obs_time,g_flux,g_flux_error,g_flux_over_error,g_mag,"
    "bp_obs_time,bp_flux,bp_mag\n"
    "1,42,100,9,1700.25,12000.0,10.0,1200.0,11.50,1700.25,5000.0,11.9\n"
    "1,42,101,0,1701.50,11000.0,10.0,1100.0,11.60,1701.50,,\n"
    "1,42,102,9,1702.75,,,,,1702.75,,\n"
    "1,42,103,8,2900.125,-5.0,10.0,0.5,11.55,2900.125,4900.0,11.95\n"
)

STANDARD_CSV = (
    "source_id,transit_id,band,time,mag,flux,rejected_by_photometry\n"
    "42,100,G,1700.25,11.5,12000,false\n"
    "42,100,BP,1700.25,11.9,5000,false\n"
)


def fake_original_parser(text):
    """Mimics sb2_ecl_dr4.parse_epoch_csv: knows time/mag rows and g_transit_time arrays only."""
    lines = [l for l in (text or "").splitlines() if l.strip()]
    if not lines:
        return []
    head = [h.strip().lower() for h in lines[0].split(",")]
    if "time" not in head or "mag" not in head:
        return []
    it, im, ib = head.index("time"), head.index("mag"), head.index("band")
    out = []
    for l in lines[1:]:
        c = l.split(",")
        if c[ib] == "G":
            out.append((float(c[it]), float(c[im]), False))
    return out


def fake_module():
    m = types.ModuleType("fake_sb2_ecl_dr4")
    m.DATALINK_TEMPLATES = OLD
    m.parse_epoch_csv = fake_original_parser
    return m


class TestTranslate(unittest.TestCase):
    def test_individual_becomes_standard(self):
        t = d.translate(OLD[0])
        self.assertIn("DATA_STRUCTURE=DATAMODEL_STANDARD", t)
        self.assertNotIn("INDIVIDUAL", t)
        self.assertEqual(t, d.NEW_TEMPLATES[0])

    def test_retrieval_level_raw_becomes_datamodel_gaia(self):
        for old in OLD[1:]:
            t = d.translate(old)
            self.assertIn("DATA_STRUCTURE=DATAMODEL_GAIA", t)
            self.assertNotIn("RETRIEVAL_LEVEL", t)
            self.assertNotIn("=RAW", t)

    def test_placeholder_and_encoding_survive(self):
        t = d.translate(OLD[2])
        self.assertIn("ID=Gaia%20DR4%20{sid}", t)
        url = t.format(sid=3450611154067089408)
        self.assertIn("ID=Gaia%20DR4%203450611154067089408", url)

    def test_existing_structure_not_duplicated(self):
        u = d._BASE + "&ID=1&DATA_STRUCTURE=RAW&RETRIEVAL_LEVEL=RAW"
        t = d.translate(u)
        self.assertEqual(t.count("DATA_STRUCTURE="), 1)
        self.assertIn("DATA_STRUCTURE=DATAMODEL_GAIA", t)

    def test_no_query_unchanged(self):
        self.assertEqual(d.translate("https://example.org/x"), "https://example.org/x")


class TestMerged(unittest.TestCase):
    def test_order_and_uniqueness(self):
        m = d.merged_templates(OLD)
        self.assertEqual(m[0], d.NEW_TEMPLATES[0])
        self.assertEqual(len(m), len(set(m)))
        for t in OLD:
            self.assertIn(t, m)
        # every renamed template comes before every old (pre-rename) template
        last_new = max(i for i, t in enumerate(m) if "DATAMODEL_" in t)
        first_old = min(m.index(t) for t in OLD)
        self.assertLess(last_new, first_old)

    def test_new_templates_use_current_names(self):
        for t in d.NEW_TEMPLATES:
            self.assertNotIn("INDIVIDUAL", t)
            self.assertNotIn("RETRIEVAL_LEVEL", t)
            self.assertIn("RETRIEVAL_TYPE=EPOCH_PHOTOMETRY", t)
            self.assertIn("{sid}", t)
            self.assertIn("FORMAT=CSV", t)


class TestParseGaiaModel(unittest.TestCase):
    def test_rows(self):
        ep = d.parse_dr4_gaia_csv(GAIA_MODEL_CSV)
        self.assertEqual(len(ep), 3)  # the row with empty g_mag is skipped
        self.assertEqual(ep[0], (1700.25, 11.5, False))
        self.assertEqual(ep[1], (1701.5, 11.6, True))   # g_n_obs = 0
        self.assertEqual(ep[2], (2900.125, 11.55, True))  # non-positive g_flux

    def test_times_pass_through_unchanged(self):
        ep = d.parse_dr4_gaia_csv(GAIA_MODEL_CSV)
        self.assertTrue(all(math.isfinite(t) for t, _, _ in ep))
        self.assertAlmostEqual(ep[0][0] - 1802.5, -102.25)

    def test_not_gaia_model(self):
        self.assertEqual(d.parse_dr4_gaia_csv(STANDARD_CSV), [])
        self.assertEqual(d.parse_dr4_gaia_csv(""), [])
        self.assertEqual(d.parse_dr4_gaia_csv(None), [])


class TestInstall(unittest.TestCase):
    def test_install_patches_and_is_idempotent(self):
        m = fake_module()
        d.install(m)
        n = len(m.DATALINK_TEMPLATES)
        self.assertEqual(m.DATALINK_TEMPLATES[0], d.NEW_TEMPLATES[0])
        self.assertIsInstance(m.DATALINK_TEMPLATES, tuple)
        d.install(m)
        self.assertEqual(len(m.DATALINK_TEMPLATES), n)
        self.assertIs(m.parse_epoch_csv.__wrapped__, fake_original_parser)
        self.assertEqual(m.DR4_DATALINK_VERSION, d.VERSION)

    def test_wrapper_prefers_original_then_falls_back(self):
        m = d.install(fake_module())
        self.assertEqual(m.parse_epoch_csv(STANDARD_CSV), [(1700.25, 11.5, False)])
        self.assertEqual(len(m.parse_epoch_csv(GAIA_MODEL_CSV)), 3)
        self.assertEqual(m.parse_epoch_csv(""), [])

    def test_module_without_hooks(self):
        m = types.ModuleType("bare")
        d.install(m)
        self.assertTrue(m._dr4_datalink_installed)
        self.assertFalse(hasattr(m, "DATALINK_TEMPLATES"))


if __name__ == "__main__":
    unittest.main()
