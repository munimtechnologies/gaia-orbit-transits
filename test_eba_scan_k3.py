# SPDX-License-Identifier: Apache-2.0
"""Hand-checked tests for eba_scan_k3 0.1.0 (MV2, Munim, Inc.; made with AI agents). Apache-2.0."""
import os
import tempfile
import unittest
import zipfile

import eba_scan_k3 as e


class TestParse(unittest.TestCase):
    def test_parse_tic_tsv(self):
        text = ("#comment\nTIC\tGAIA\n\t\n----------\t-------------------\n"
                "300539729\t4318964656978448768\n300539730\t4318964656978448000\n")
        self.assertEqual(e.parse_tic_tsv(text, "4318964656978448768"), [300539729])
        self.assertEqual(e.parse_tic_tsv(text, "999"), [])

    def test_parse_no_header(self):
        self.assertEqual(e.parse_tic_tsv("#only comments\n", "1"), [])


class TestTokens(unittest.TestCase):
    def test_whole_digit_tokens(self):
        self.assertEqual(e.token_hits("a 123 b\n1234\nx123\n", ["123"]), {"123": [1, 3]})
        self.assertEqual(e.token_hits("1234\n", ["123"]), {})


class TestVerdict(unittest.TestCase):
    def test_verdicts_and_grade(self):
        targets = [("1", 0, 0, "unlisted", None), ("2", 0, 0, "control", None), ("3", 0, 0, "unlisted", None)]
        hits = {"55": [{"file": "a.csv"}], "2": [{"file": "b.csv"}, {"file": "b.csv"}]}
        v = e.verdicts(targets, {"1": [55]}, hits)
        self.assertTrue(v["1"]["in_eba"])
        self.assertEqual(v["1"]["eba_files"], ["a.csv"])
        self.assertEqual(v["2"]["eba_files"], ["b.csv"])
        self.assertFalse(v["3"]["in_eba"])
        g = e.grade(v, {"n_text": 3, "n_scanned": 2, "skipped_large": [["x", 1]], "errors": {}})
        self.assertTrue(g["E0_controls_found"])
        self.assertEqual(g["E1_complete"], "SCAN_COMPLETE")
        self.assertEqual(g["listed"], ["1"])
        self.assertEqual(g["unlisted"], ["3"])

    def test_incomplete(self):
        g = e.grade({}, {"n_text": 3, "n_scanned": 1, "skipped_large": [], "errors": {}})
        self.assertEqual(g["E1_complete"], "SCAN_INCOMPLETE")
        self.assertFalse(g["E0_controls_found"])


class TestZip(unittest.TestCase):
    def test_scan_zip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.zip")
            with zipfile.ZipFile(p, "w") as zf:
                zf.writestr("repo-abc/a.csv", "x,4318964656978448768\ny,1\n")
                zf.writestr("repo-abc/img.png", "4318964656978448768")
            r = e.scan_zip(p, ["4318964656978448768"])
            self.assertEqual(r["n_text"], 1)
            self.assertEqual(r["n_scanned"], 1)
            self.assertEqual(r["hits"]["4318964656978448768"][0]["file"], "a.csv")
            self.assertEqual(r["hits"]["4318964656978448768"][0]["lines"], [1])


class TestTargets(unittest.TestCase):
    def test_target_list(self):
        groups = [t[3] for t in e.TARGETS]
        self.assertEqual(groups.count("unlisted"), 5)
        self.assertEqual(groups.count("other_variable"), 5)
        self.assertEqual(groups.count("mv2_earlier"), 3)
        self.assertEqual(groups.count("control"), 2)
        self.assertEqual(len({t[0] for t in e.TARGETS}), 15)


if __name__ == "__main__":
    unittest.main()
