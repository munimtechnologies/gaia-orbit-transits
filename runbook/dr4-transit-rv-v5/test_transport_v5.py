# SPDX-License-Identifier: Apache-2.0
# Tests for run_transport_v5.py (MV2, Munim, Inc.; made with AI agents in his name).
import unittest

import run_transport_v4 as T
import run_transport_v5 as V


class TestV5(unittest.TestCase):
    def test_probe_wait_is_six_hours(self):
        self.assertEqual(T.probe.__defaults__, (6 * 3600,))
        self.assertEqual(V.PROBE_WAIT_S, 21600)

    def test_main_is_v4_main(self):
        self.assertIs(V.T.main, T.main)
        self.assertIn("v5", T.VERSION)


if __name__ == "__main__":
    unittest.main()
