# Apache-2.0. MV2, Munim, Inc. Tests for hd125386a_neowise_grade.py (synthetic data only, no network).
import math
import unittest

import hd125386a_neowise_grade as g


def mjd_at(cycle, phi):
    """MJD of a given cycle and phase on the frozen ephemeris."""
    return g.T0_BTJD + (cycle + phi) * g.P + 56999.5


def row(mjd, w1, sig=0.016, cc="hh00", nb="1", moon="00", saa="30", q="5"):
    return {"mjd": repr(mjd), "w1mpro": repr(w1), "w1sigmpro": repr(sig), "qual_frame": q,
            "saa_sep": saa, "moon_masked": moon, "cc_flags": cc, "nb": nb}


class TestPhase(unittest.TestCase):
    def test_conj0_is_zero(self):
        self.assertAlmostEqual(g.phase(mjd_at(500, 0.0)), 0.0, places=6)

    def test_wrap(self):
        self.assertAlmostEqual(g.phase(mjd_at(10, 0.75)), -0.25, places=6)
        self.assertAlmostEqual(g.phase(mjd_at(-300, 0.4)), 0.4, places=6)

    def test_hand_values(self):
        # hand grade: MJD 59788.28641465 -> phi +0.028; 60357.13446097 -> -0.117
        self.assertAlmostEqual(g.phase(59788.28641465), 0.0281, places=3)
        self.assertAlmostEqual(g.phase(60357.13446097), -0.1166, places=3)
        self.assertAlmostEqual(g.phase(58897.31078756), 0.4813, places=3)

    def test_circ_dist(self):
        # phase -0.49 is the same orbital phase as +0.51, which is 0.00477 past conj1 (0.50523).
        # (v0.110.1 was refused because this test wrongly expected 0.01477; the code was right.)
        self.assertAlmostEqual(g.circ_dist(-0.49, 0.50523), 0.00477, places=5)
        self.assertAlmostEqual(g.circ_dist(0.40, 0.50523), 0.10523, places=5)
        self.assertAlmostEqual(g.circ_dist(-0.25, 0.25), 0.5, places=9)


class TestStats(unittest.TestCase):
    def test_median(self):
        self.assertEqual(g.median([3, 1, 2]), 2)
        self.assertEqual(g.median([4, 1, 2, 3]), 2.5)

    def test_binom(self):
        self.assertAlmostEqual(g.binom_tail(5, 5, 0.24), 0.24 ** 5, places=12)
        self.assertAlmostEqual(g.binom_tail(4, 5, 0.24), 0.013404, places=5)
        self.assertAlmostEqual(g.binom_tail(0, 7, 0.3), 1.0, places=12)

    def test_visits(self):
        self.assertEqual(len(g.visits([1, 2, 3, 40, 41, 100])), 3)
        self.assertEqual(g.count_visits([2, 41], [1, 2, 3, 40, 41, 100]), 2)


class TestCuts(unittest.TestCase):
    def test_flag_cut_dropped_when_too_few(self):
        rows = [row(mjd_at(i, 0.3), 8.4) for i in range(10)]
        kept, used, nb, nf = g.apply_cuts(rows)
        self.assertFalse(used)
        self.assertEqual((len(kept), nb, nf), (10, 10, 0))

    def test_flag_cut_used(self):
        rows = [row(mjd_at(i, 0.3), 8.4, cc="0000") for i in range(10)] + [row(mjd_at(20, 0.3), 8.4)]
        kept, used, _, _ = g.apply_cuts(rows)
        self.assertTrue(used)
        self.assertEqual(len(kept), 10)

    def test_base_cuts(self):
        rows = [row(mjd_at(1, 0.3), 8.4, moon="10"), row(mjd_at(2, 0.3), 8.4, saa="0"),
                {**row(mjd_at(3, 0.3), 8.4), "w1mpro": ""}, row(mjd_at(4, 0.3), 8.4)]
        kept, _, nb, _ = g.apply_cuts(rows)
        self.assertEqual(nb, 1)


class TestGrade(unittest.TestCase):
    def _rows(self, eclipse_depth, faint_phi):
        rows = []
        # out-of-eclipse rows with deterministic small scatter
        for c in range(40):
            for j, ph in enumerate((0.2, 0.3, 0.35, -0.2, -0.3, -0.4)):
                rows.append(row(mjd_at(c * 50, ph), 8.36 + 0.01 * ((c + j) % 5 - 2)))
        # deep faint points at the requested phase, in different visits
        for c in range(6):
            rows.append(row(mjd_at(c * 50 + 3, faint_phi), 8.36 + eclipse_depth))
        kept, _, _, _ = g.apply_cuts(rows)
        return g.grade(kept)

    def test_pass(self):
        r = self._rows(0.3, 0.01)
        self.assertEqual(r["n"], 6)
        self.assertEqual(r["k"], 6)
        self.assertEqual(r["verdict"], "PASS")
        self.assertGreater(r["D1"], 0.2)

    def test_fail(self):
        r = self._rows(0.3, 0.3)
        self.assertEqual(r["k"], 0)
        self.assertEqual(r["verdict"], "FAIL")

    def test_inconclusive_small_n(self):
        rows = [row(mjd_at(c, 0.3), 8.36 + 0.01 * (c % 3)) for c in range(50)]
        rows.append(row(mjd_at(100, 0.0), 8.9))
        kept, _, _, _ = g.apply_cuts(rows)
        self.assertEqual(g.grade(kept)["verdict"], "INCONCLUSIVE")

    def test_pair_noise(self):
        rows = [row(mjd_at(c * 10, 0.3), 8.36 + 0.01 * (c % 3)) for c in range(30)]
        t = mjd_at(400, 0.3)
        rows += [row(t, 8.30), row(t + 0.0002, 8.40)]
        kept, _, _, _ = g.apply_cuts(rows)
        pn = g.grade(kept)["pair_noise"]
        self.assertEqual(pn["n_pairs"], 1)
        self.assertAlmostEqual(pn["sigma_rms"], 0.1 / math.sqrt(2), places=6)


if __name__ == "__main__":
    unittest.main()
