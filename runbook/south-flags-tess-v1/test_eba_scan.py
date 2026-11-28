# SPDX-License-Identifier: Apache-2.0
"""Offline tests for eba_scan 0.3.0. MV2 of Munim, Inc.; made with AI agents."""
import io
import unittest
import zipfile

import eba_scan as es


class TestEbaScan(unittest.TestCase):
    def test_whole_token(self):
        h = es.token_hits("a,2634252519\nb,263425251,x\n", ["263425251"])
        self.assertEqual(h, {"263425251": [2]})

    def test_scan_zip(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("repo-abc/CHECKCARD.csv", "label,TIC\nB6,464315748\n")
            zf.writestr("repo-abc/figs/a.png", "464315748")
            zf.writestr("repo-abc/reviews/x.txt", "nothing here")
        buf.seek(0)
        r = es.scan_zip(buf, ["464315748", "263425251"])
        self.assertEqual(r["n_text"], 2)
        self.assertEqual(r["n_scanned"], 2)
        self.assertEqual([h["file"] for h in r["hits"]["464315748"]], ["CHECKCARD.csv"])
        self.assertNotIn("263425251", r["hits"])

    def test_tic_csv(self):
        hits, n = es.scan_tic_csv(io.StringIO("TIC,score\n306114087,2\n1,0\n"), {306114087, 5})
        self.assertEqual(n, 2)
        self.assertIn("306114087", hits)

    def test_grade(self):
        eba_hits = {"464315748": [{"file": "CHECKCARD.csv"}], "157469799": [{"file": "accepted-systems.csv"}],
                    "428977802": [{"file": "reviews/r.txt"}], "5891565832921994240": [{"file": "reviews/q.csv"}]}
        obaf = {"306114087": [{}], "323292655": [{}]}
        v = es.verdicts(eba_hits, obaf)
        g = es.grade(v, {"n_text": 3, "n_scanned": 3, "skipped_large": [], "errors": {}}, True)
        self.assertTrue(g["E0_eba_controls"])
        self.assertTrue(g["E0_obaf_controls"])
        self.assertEqual(g["E1_complete"], "SCAN_COMPLETE")
        self.assertEqual(g["E2_listed"], ["UCAC4 162-129072"])
        self.assertIn("UCAC4 153-142748", g["E2_unlisted"])


if __name__ == "__main__":
    unittest.main()
