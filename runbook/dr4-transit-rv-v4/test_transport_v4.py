# SPDX-License-Identifier: Apache-2.0
# Tests for run_transport_v4.py on synthetic data (MV2, Munim, Inc.; made with AI agents in his name).
import io
import math
import unittest
import zipfile

import dr4_transit_rv as F
import run_transport_v4 as W


def synth(header, n=39, K=8.4, P=3.2379325):
    rows = [header]
    for i in range(n):
        t = 1000.0 + 17.3 * i
        v = 12.0 - K * math.sin(2 * math.pi * ((t / P) % 1.0))
        rows.append("%d,%.5f,%.3f,%.3f,true" % (5595993948897473280, t, v, 2.5))
    return "\n".join(rows)


class TestV4(unittest.TestCase):
    def test_frozen_names_pass_through(self):
        txt = synth("source_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag")
        ep = F.parse_epoch_csv(W.normalise_header(txt))
        self.assertEqual(len(ep), 39)

    def test_alias_names_mapped(self):
        txt = synth("source_id,rv_obs_time,rv,rv_error,validity_flag")
        self.assertEqual(len(F.parse_epoch_csv(txt)), 0)  # frozen parser alone cannot read it
        ep = F.parse_epoch_csv(W.normalise_header(txt))
        self.assertEqual(len(ep), 39)

    def test_comment_lines_dropped(self):
        txt = "# comment\n" + synth("SOURCE_ID,OBS_TIME_RV,RADIAL_VELOCITY,RADIAL_VELOCITY_ERROR,RV_VALIDITY_FLAG")
        self.assertEqual(len(F.parse_epoch_csv(W.normalise_header(txt))), 39)

    def test_amplitude(self):
        ep = F.parse_epoch_csv(synth("source_id,obs_time_rv,radial_velocity,radial_velocity_error,rv_validity_flag"))
        self.assertAlmostEqual(W.amplitude(ep, W.PROBE_P), 8.4, delta=0.05)

    def test_unpack_zip(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("x.csv", "a,b\n1,2")
        self.assertEqual(W.unpack(buf.getvalue()), "a,b\n1,2")
        self.assertEqual(W.unpack(b"a,b\n1,2"), "a,b\n1,2")

    def test_empty(self):
        self.assertEqual(W.normalise_header(""), "")


if __name__ == "__main__":
    unittest.main()
