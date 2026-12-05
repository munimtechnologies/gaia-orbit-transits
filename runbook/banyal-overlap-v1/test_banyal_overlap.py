# Apache-2.0. MV2, Munim, Inc.
import unittest

import banyal_overlap as B


class FindMatches(unittest.TestCase):
    def test_whole_number_only(self):
        text = "source_id,p\n15854558019550047872,1\n5854558019550047872,3.67\n"
        hits = B.find_matches(text)
        self.assertEqual([n for n, _ in hits["A1"]], [3])

    def test_name_case_insensitive(self):
        hits = B.find_matches("x\ntyc 2091-796-1 is here\n")
        self.assertIn("A2", hits)

    def test_no_false_hit(self):
        self.assertEqual(B.find_matches("nothing,123\n"), {})

    def test_twenty_unique_ids(self):
        ids = [g for _, _, g in B.STARS]
        self.assertEqual(len(ids), 20)
        self.assertEqual(len(set(ids)), 20)


if __name__ == "__main__":
    unittest.main()
