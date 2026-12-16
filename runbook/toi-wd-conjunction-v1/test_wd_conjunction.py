# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""Offline tests for wd_conjunction.py (toi-wd-conjunction-v1)."""
import math
import random
import struct
import unittest

import wd_conjunction as W


def _card(k, v=None):
    if v is None:
        return ("%-80s" % k).encode()
    if isinstance(v, str):
        return ("%-8s= %-70s" % (k, "'%s'" % v)).encode()
    if isinstance(v, bool):
        return ("%-8s= %20s" % (k, "T" if v else "F")).ljust(80).encode()
    return ("%-8s= %20s" % (k, v)).ljust(80).encode()


def _pad(b, fill=b" "):
    return b + fill * ((-len(b)) % 2880)


def make_fits(time_, flux, qual):
    prim = _pad(b"".join([_card("SIMPLE", True), _card("BITPIX", 8), _card("NAXIS", 0), _card("EXTEND", True),
                          _card("END")]))
    n = len(time_)
    ext = _pad(b"".join([_card("XTENSION", "BINTABLE"), _card("BITPIX", 8), _card("NAXIS", 2), _card("NAXIS1", 16),
                         _card("NAXIS2", n), _card("PCOUNT", 0), _card("GCOUNT", 1), _card("TFIELDS", 3),
                         _card("TTYPE1", "TIME"), _card("TFORM1", "D"), _card("TTYPE2", "SAP_FLUX"),
                         _card("TFORM2", "E"), _card("TTYPE3", "QUALITY"), _card("TFORM3", "J"), _card("END")]))
    data = b"".join(struct.pack(">dfi", a, b, c) for a, b, c in zip(time_, flux, qual))
    return prim + ext + _pad(data, b"\x00")


def synth(p, t0, dur_h, amp_half, amp_dip, noise, days=27.0, cad=10 / 1440.0, seed=1, start=2500.0):
    rng = random.Random(seed)
    t, f = [], []
    x = start
    while x < start + days:
        ph = ((x - t0) / p) % 1.0
        dphase = dur_h / 24.0 / p / 2.0
        v = 1.0 + rng.gauss(0, noise)
        if min(ph, 1 - ph) < dphase:
            v += amp_dip
        if abs(ph - 0.5) < dphase:
            v += amp_half
        t.append(x)
        f.append(v)
        x += cad
    return t, f


class TestFits(unittest.TestCase):
    def test_roundtrip(self):
        b = make_fits([1.5, 2.5, 3.25], [100.0, 101.5, float("nan")], [0, 0, 4])
        cols = W.parse_bintable(b)
        self.assertEqual(cols["TIME"], [1.5, 2.5, 3.25])
        self.assertAlmostEqual(cols["SAP_FLUX"][1], 101.5, places=4)
        self.assertEqual(cols["QUALITY"], [0, 0, 4])

    def test_header_string_values(self):
        b = make_fits([1.0], [1.0], [0])
        hdr, pos = W._read_header(b, 2880)
        self.assertEqual(hdr["XTENSION"], "BINTABLE")
        self.assertEqual(hdr["TTYPE2"], "SAP_FLUX")
        self.assertEqual(hdr["NAXIS2"], "1")

    def test_load_lc_filters_and_normalises(self):
        import os
        import tempfile
        t = [float(i) for i in range(100)]
        f = [200.0] * 100
        q = [0] * 100
        f[3] = float("nan")
        q[5] = 128
        with tempfile.TemporaryDirectory(prefix="mv2-wdconj-test-") as d:
            path = os.path.join(d, "x.fits")
            with open(path, "wb") as fh:
                fh.write(make_fits(t, f, q))
            tt, ff, name = W.load_lc(path)
        self.assertEqual(name, "SAP_FLUX")
        self.assertEqual(len(tt), 98)
        self.assertTrue(all(abs(x - 1.0) < 1e-9 for x in ff))

    def test_qlp_dir(self):
        self.assertEqual(W.qlp_dir(63082902, 44),
                         "https://archive.stsci.edu/hlsps/qlp/s0044/0000/0000/6308/2902/")


class TestStats(unittest.TestCase):
    def test_event_amp_recovers_box(self):
        t, f = synth(10.0, 2505.0, 2.0, 0.0, -0.004, 0.0005)
        e = W.event_amp(t, f, 2505.0, 2.0 / 24)
        self.assertIsNotNone(e)
        self.assertLess(abs(e["amp"] + 0.004), 4 * e["sig"])

    def test_event_amp_needs_both_sides(self):
        t, f = synth(10.0, 2505.0, 2.0, 0.0, 0.0, 0.0005)
        self.assertIsNone(W.event_amp(t, f, t[0] + 0.01, 2.0 / 24))

    def test_combine(self):
        c = W.combine([{"amp": 1.0, "sig": 1.0}, {"amp": 3.0, "sig": 1.0}])
        self.assertAlmostEqual(c["amp"], 2.0)
        self.assertAlmostEqual(c["sig"], 1 / math.sqrt(2))

    def test_stack_detects_injected_half_signal(self):
        tgt = {"p": 5.0, "t0_bjd": 2457000.0 + 2501.0, "dur_h": 2.0, "sign": 1, "lo": 0.4, "hi": 1.4}
        lcs = [synth(5.0, 2501.0, 2.0, 0.0009, -0.004, 0.0006, seed=s, start=2500.0 + 30 * s) for s in range(4)]
        dip, _ = W.stack_at_phase(lcs, tgt, 0.0)
        half, _ = W.stack_at_phase(lcs, tgt, 0.5)
        self.assertLess(dip["amp"], -0.003)
        self.assertGreater(half["amp"] / half["sig"], 3.0)
        self.assertLess(abs(half["amp"] - 0.0009), 4 * half["sig"])

    def test_dip_mask_excludes_dip_points(self):
        tgt = {"p": 2.0, "t0_bjd": 2457000.0 + 2501.0, "dur_h": 2.0, "sign": -1, "lo": -3, "hi": -0.6}
        lcs = [synth(2.0, 2501.0, 2.0, 0.0, -0.05, 0.0005)]
        half, _ = W.stack_at_phase(lcs, tgt, 0.5)
        self.assertLess(abs(half["amp"]), 5 * half["sig"])


class TestGrade(unittest.TestCase):
    tgt = {"sign": 1, "lo": 0.40, "hi": 1.40}

    def _nulls(self, n=40, sig=0.0002):
        rng = random.Random(3)
        nb = [{"z_signed": rng.gauss(0, 1) + 1.0, "amp": 0, "sig": sig} for _ in range(n)]
        nf = [{"amp": rng.gauss(0, sig), "sig": sig, "n_events": 5} for _ in range(n)]
        return nb, nf

    def test_pass(self):
        nb, nf = self._nulls()
        g = W.grade_target({"amp": -0.004, "sig": 0.0002, "n_events": 8},
                           {"amp": 0.0011, "sig": 0.0002, "n_events": 8, "z_signed": 5.5, "phase": 0.5}, nb, nf,
                           self.tgt)
        self.assertEqual(g["control"], "PASS")
        self.assertEqual(g["L"], "PASS")

    def test_control_fail_blocks(self):
        nb, nf = self._nulls()
        g = W.grade_target({"amp": -0.0005, "sig": 0.0002, "n_events": 8},
                           {"amp": 0.0009, "sig": 0.0002, "n_events": 8, "z_signed": 4.5, "phase": 0.5}, nb, nf,
                           self.tgt)
        self.assertEqual(g["control"], "FAIL")
        self.assertEqual(g["L"], "NOT GRADABLE")

    def test_fail_when_excluded(self):
        nb, nf = self._nulls(sig=0.0001)
        g = W.grade_target({"amp": -0.004, "sig": 0.0002, "n_events": 8},
                           {"amp": 0.0, "sig": 0.0001, "n_events": 8, "z_signed": 0.0, "phase": 0.5}, nb, nf,
                           self.tgt)
        self.assertEqual(g["L"], "FAIL")

    def test_fail_opposite_sign(self):
        nb, nf = self._nulls()
        g = W.grade_target({"amp": -0.004, "sig": 0.0002, "n_events": 8},
                           {"amp": -0.001, "sig": 0.0002, "n_events": 8, "z_signed": -5.0, "phase": 0.5}, nb, nf,
                           self.tgt)
        self.assertEqual(g["L"], "FAIL")

    def test_inconclusive_when_noisy(self):
        nb, nf = self._nulls(sig=0.0004)
        g = W.grade_target({"amp": -0.004, "sig": 0.0002, "n_events": 8},
                           {"amp": 0.0004, "sig": 0.0004, "n_events": 8, "z_signed": 1.0, "phase": 0.5}, nb, nf,
                           self.tgt)
        self.assertEqual(g["L"], "INCONCLUSIVE")

    def test_no_data(self):
        g = W.grade_target(None, None, [], [], self.tgt)
        self.assertEqual(g["L"], "NOT GRADABLE")

    def test_targets_frozen(self):
        self.assertEqual([t["toi"] for t in W.TARGETS], ["6936.01", "5761.01", "6493.01", "7689.01"])
        self.assertEqual(len(W.NULL_CENTRES), 40)
        self.assertTrue(all(0.1 < c < 0.4 or 0.6 < c < 0.9 for c in W.NULL_CENTRES))


if __name__ == "__main__":
    unittest.main()
