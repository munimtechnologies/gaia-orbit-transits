# Copyright 2026 Munim, Inc. (MV2). Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Unit tests for overlap_check.py (no network)."""
import unittest

import overlap_check as oc


class T(unittest.TestCase):
    def test_self_test(self):
        ok, bad = oc.self_test()
        self.assertTrue(ok, bad)

    def test_whole_token_only(self):
        # a longer number that contains a TIC id must not match
        self.assertEqual(oc.find_hits([("f", 1, "99102106754799,1")]), [])
        hits = oc.find_hits([("f", 1, "TIC,1021067547,3.67")])
        self.assertEqual([h["target"] for h in hits], ["HD 125386A"])

    def test_period_column_names(self):
        pr = oc.period_range([{"P_orb": "2.0", "name": "a"}, {"P_orb": "30", "name": "b"}])
        self.assertEqual(pr["P_orb"]["n_below_15d"], 1)
        self.assertEqual(oc.period_range([]), None)


if __name__ == "__main__":
    unittest.main()
