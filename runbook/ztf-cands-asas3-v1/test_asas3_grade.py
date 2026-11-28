# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2, mv2@munimtech.com)
import math
import unittest

import asas3_grade as g

SAMPLE = """#Created by ASAS
#dataset= 1
#desig= 180448+2233.0
#cra= 18:04:48.4
#ndata= 3
#   HJD      MAG_0  MAG_1  MAG_2  MAG_3  MAG_4    MER_0 MER_1 MER_2 MER_3 MER_4 GRADE FRAME
 2709.90379 12.296 12.283 12.271 12.262 12.267    0.030 0.031 0.026 0.028 0.033  A 44684
 2760.82000 99.999 99.999 99.999 99.999 99.999    0.100 0.100 0.100 0.100 0.100  C 44700
 3159.74422 12.418 12.517 12.505 12.500 12.490    0.050 0.045 0.041 0.044 0.050  B 45000
#desig= 180448+2233.1
 2709.90379 12.700 12.680 12.670 12.660 12.650    0.060 0.060 0.060 0.060 0.060  C 44684
"""


class T(unittest.TestCase):
    def test_parse(self):
        rows = g.parse_asas(SAMPLE)
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["desig"], "180448+2233.0")
        self.assertEqual(rows[3]["desig"], "180448+2233.1")
        self.assertEqual(rows[2]["grade"], "B")
        self.assertAlmostEqual(rows[2]["mag"][2], 12.505)

    def test_wrap(self):
        self.assertAlmostEqual(g.wrap(0.7), -0.3)
        self.assertAlmostEqual(g.wrap(-0.2), -0.2)
        self.assertAlmostEqual(g.wrap(3.5), 0.5)

    def test_hand_phases_tyc2091(self):
        # hand values from data/ztf-cands-asas3/tyc2091_asas3_faint.csv
        for hjd, ph in ((3159.74422, 0.00051), (2724.89268, -0.00757), (4257.68482, 0.39111),
                        (4662.67568, -0.00477), (3817.88413, -0.01540)):
            self.assertLess(abs(g.wrap(g.phase(hjd, 395.4568, 12.421463) - ph)), 3e-4, hjd)

    def test_hand_offsets_ucac4(self):
        p = 3.100431
        for hjd, off in ((5067.57523, 0.003538), (2732.91007, 3.063352), (3866.77466, 2.170196)):
            self.assertLess(abs(g.wrap(g.phase(hjd, 2929.0475, p) - off / p)), 3e-4, hjd)

    def test_binom(self):
        self.assertAlmostEqual(g.binom_sf(0, 10, 0.3), 1.0)
        self.assertAlmostEqual(g.binom_sf(10, 10, 0.5), 0.5 ** 10)
        self.assertAlmostEqual(g.binom_sf(1, 5, 0.2), 1 - 0.8 ** 5)
        # hand value in the graded note: 4 of 32 at p0 = 0.07
        self.assertAlmostEqual(g.binom_sf(4, 32, 0.07), 0.183, places=2)

    def test_grade_synthetic(self):
        star = dict(g.STARS[1])
        rows = []
        p, t0 = star["p"], star["t0_btjd"]
        for i in range(400):
            hjd = 2700.0 + i * 5.37 + 0.1 * math.sin(i)
            ph = g.phase(hjd, t0, p)
            mag = 12.40 + (0.20 if abs(ph) < 0.02 else 0.0) + 0.01 * ((i * 7) % 5 - 2)
            rows.append({"desig": star["desigs"][0], "hjd": hjd, "mag": [mag] * 5,
                         "mer": [0.05, 0.04, 0.03, 0.04, 0.05], "grade": "A"})
        out = g.grade_star(star, rows)
        self.assertEqual(out["aperture"], 2)
        self.assertTrue(out["B1"])
        self.assertTrue(out["B3"])
        self.assertEqual(out["verdict"], "CONFIRMED")


if __name__ == "__main__":
    unittest.main()
