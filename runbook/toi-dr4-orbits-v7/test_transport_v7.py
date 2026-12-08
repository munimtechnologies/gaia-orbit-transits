# SPDX-License-Identifier: Apache-2.0
# Offline tests of the v7 transport wrapper (MV2, Munim, Inc.; made with AI agents working in his name).
import csv
import io
import math
import os
import random
import re
import tempfile
import time
import unittest

import run_transport_v7 as R

COLS = ["g_ra", "g_dec", "g_mag"] + [c.split(".", 1)[1] for c in R.ORBIT_COLS]


def catalogue(n=1000, seed=1):
    rng = random.Random(seed)
    rows = []
    for sid in range(n):
        rows.append({"g_ra": rng.uniform(0, 360), "g_dec": math.degrees(math.asin(rng.uniform(-1, 1))),
                     "g_mag": "%.3f" % rng.uniform(6, 16), "source_id": str(sid), "solution_type": "SB1",
                     "period": "%.5f" % rng.uniform(1, 100), "period_error": "0.001",
                     "semi_amplitude_primary": "%.3f" % rng.uniform(1, 50), "semi_amplitude_primary_error": "0.5",
                     "eccentricity": "0.1", "significance": "20", "arg_periastron": "30", "t_periastron": "1.0"})
    return rows


def to_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS)
    w.writeheader()
    for r in rows:
        w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in r.items()})
    return buf.getvalue()


def tois_near(cat, k=40, seed=2, r_arcsec=5.0):
    """TOIs placed at known offsets from catalogue sources (inside, on and outside the radius) plus far ones."""
    rng = random.Random(seed)
    tois = []
    for i, g in enumerate(rng.sample(cat, k)):
        off = rng.choice([0.5, 3.0, 4.99, 5.01, 8.0]) / 3600.0
        dec = g["g_dec"] + off if g["g_dec"] < 80 else g["g_dec"] - off
        tois.append({"toi": "%d.01" % (1000 + i), "ra": g["g_ra"], "dec": dec})
    tois.append({"toi": "9.01", "ra": 359.99999, "dec": 0.0})
    tois.append({"toi": "10.01", "ra": None, "dec": None})
    return tois


def brute(cat, tois, r_deg):
    out = set()
    for t in tois:
        if t["ra"] is None:
            continue
        for g in cat:
            if R.sep_deg(t["ra"], t["dec"], g["g_ra"], g["g_dec"]) <= r_deg:
                out.add((t["toi"], g["source_id"]))
    return out


class FakeServer:
    def __init__(self, cat, cap=None, fail_first=()):
        self.cat, self.cap, self.calls, self.fail = cat, cap, [], set(fail_first)

    def __call__(self, host, query, timeout):
        self.calls.append(query)
        if "COUNT(*)" in query:
            return "n\n%d\n" % len(self.cat)
        lo, hi = map(int, re.search(r"source_id >= (\d+) AND o.source_id < (\d+)", query).groups())
        if (lo, hi) in self.fail:
            self.fail.discard((lo, hi))
            raise RuntimeError("HTTP 408")
        rows = [g for g in self.cat if lo <= int(g["source_id"]) < hi]
        if self.cap is not None:
            rows = rows[:self.cap]
        return to_csv(rows)


class TestTransportV7(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="mv2-toi-v7-test-")
        R.S.update({"t0": time.time(), "cache_dir": os.path.join(self._tmp.name, "cache"), "out_dir": self._tmp.name,
                    "slices": [], "failed": [], "cache_hits": 0, "server_count": None, "fetched_rows": 0})
        os.makedirs(R.S["cache_dir"])
        self.cat = catalogue()
        self.r = R.F.MATCH_RADIUS_ARCSEC / 3600.0

    def tearDown(self):
        R.S["t0"] = None
        self._tmp.cleanup()

    def run_v7(self, server, **kw):
        return R.upload_v7(self.tois, fetch=server, pause=0, n_slices=10, width=100, **kw)

    def test_radius_is_frozen_value(self):
        self.assertEqual(R.F.MATCH_RADIUS_ARCSEC, 5.0)

    def test_slices_cover_all_source_ids(self):
        self.assertEqual(R.SLICE_W * R.N_SLICES, 2 ** 35 * 12 * 4 ** 12)
        self.assertGreater(R.SLICE_W * R.N_SLICES, 6917523843616561536)  # largest DR4 orbit source_id on 8 Dec

    def test_sep_deg(self):
        self.assertAlmostEqual(R.sep_deg(10, 20, 10, 20 + 1 / 3600.0) * 3600, 1.0, places=6)
        self.assertAlmostEqual(R.sep_deg(359.9999, 0, 0.0001, 0) * 3600, 0.72, places=4)
        self.assertAlmostEqual(R.sep_deg(0, 89.9, 180, 89.9), 0.2, places=9)

    def test_local_match_equals_brute_force(self):
        self.tois = tois_near(self.cat)
        rows = self.run_v7(FakeServer(self.cat))
        got = {(r["toi"], r["source_id"]) for r in rows}
        self.assertEqual(got, brute(self.cat, self.tois, self.r))
        self.assertTrue(got)
        for r in rows:
            self.assertLessEqual(float(r["dist_arcsec"]), 5.0)
            for key in ("toi", "g_mag", "dist_arcsec", "source_id", "solution_type", "period", "period_error",
                        "semi_amplitude_primary", "semi_amplitude_primary_error", "eccentricity", "significance",
                        "arg_periastron", "t_periastron"):
                self.assertIn(key, r)
        self.assertEqual(R.S["server_count"], 1000)
        self.assertEqual(R.S["fetched_rows"], 1000)

    def test_cache_means_no_second_fetch(self):
        self.tois = tois_near(self.cat)
        self.run_v7(FakeServer(self.cat))
        R.S.update({"slices": [], "failed": [], "cache_hits": 0, "fetched_rows": 0})
        srv = FakeServer(self.cat)
        rows = self.run_v7(srv, check_count=False)
        self.assertEqual(srv.calls, [])
        self.assertEqual(R.S["cache_hits"], 10)
        self.assertEqual({(r["toi"], r["source_id"]) for r in rows}, brute(self.cat, self.tois, self.r))

    def test_cap_answers_are_split(self):
        self.tois = tois_near(self.cat)
        saved = (R.SUSPECT_CAPS, R.MIN_WIDTH)
        R.SUSPECT_CAPS, R.MIN_WIDTH = {60}, 10
        try:
            rows = self.run_v7(FakeServer(self.cat, cap=60))
        finally:
            R.SUSPECT_CAPS, R.MIN_WIDTH = saved
        self.assertEqual(R.S["fetched_rows"], 1000)
        self.assertEqual({(r["toi"], r["source_id"]) for r in rows}, brute(self.cat, self.tois, self.r))
        self.assertTrue(any("split" in s["via"] for s in R.S["slices"]))

    def test_failed_slice_retried_in_later_pass(self):
        self.tois = tois_near(self.cat)
        orig = FakeServer(self.cat)
        fails = {"n": 0}

        def flaky(host, query, timeout):
            if "source_id >= 300 AND" in query and fails["n"] < 4:  # 2 rounds x 2 hosts in pass 0
                fails["n"] += 1
                raise RuntimeError("HTTP 408")
            return orig(host, query, timeout)
        rows = self.run_v7(flaky)
        self.assertEqual(R.S["fetched_rows"], 1000)
        self.assertEqual([s["slice"] for s in R.S["slices"]][-1], 3)
        self.assertEqual({(r["toi"], r["source_id"]) for r in rows}, brute(self.cat, self.tois, self.r))
        self.assertEqual(R.S["failed"], [])

    def test_dead_server_ends_with_failed_list(self):
        self.tois = tois_near(self.cat)

        def dead(host, query, timeout):
            raise RuntimeError("HTTP 503")
        rows = self.run_v7(dead, passes=2)
        self.assertEqual(rows, [])
        self.assertEqual(len(R.S["failed"]), 10)
        self.assertTrue(os.path.exists(os.path.join(self._tmp.name, "toi_dr4_transport_v7.json")))

    def test_budget(self):
        self.tois = tois_near(self.cat)
        R.S["t0"] = time.time() - R.BUDGET_S - 10
        srv = FakeServer(self.cat)
        rows = self.run_v7(srv, check_count=False, passes=1)
        self.assertEqual(rows, [])
        self.assertEqual(srv.calls, [])

    def test_frozen_build_reads_v7_rows(self):
        cat = catalogue(50)
        g = cat[7]
        self.tois = [{"toi": "2836.01", "tic": "1", "tfopwg_disp": "PC", "ra": g["g_ra"], "dec": g["g_dec"],
                      "period": float(g["period"]), "t0_bjd": None, "rp_re": 10.0, "tmag": 9.0, "rstar": 1.0,
                      "logg": 4.438, "teff": 5800.0}]
        rows = R.upload_v7(self.tois, fetch=FakeServer(cat), pause=0, n_slices=1, width=100)
        self.assertEqual(len(rows), 1)
        pairs, matches, controls, null_mean = R.F.build(self.tois, rows, {})
        self.assertEqual(len(matches), 1)
        self.assertIsNotNone(matches[0]["m2_mjup"])
        self.assertEqual(matches[0]["source_id"], "7")


if __name__ == "__main__":
    unittest.main()
