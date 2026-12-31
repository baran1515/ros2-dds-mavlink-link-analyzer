"""Additional tests for channel_model_sim, generate_report, and linkmetrics edge cases."""
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import channel_model_sim as cms  # noqa: E402
import generate_report as gr  # noqa: E402
from linkmetrics import JitterEstimator, LossCounter, Summary  # noqa: E402


class ChannelAndReportTest(unittest.TestCase):
    def test_synthetic_simulation_and_html_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            for prof in ("ideal", "burst", "bad"):
                for qos in ("best_effort_d1", "reliable_d10"):
                    res = cms.simulate_profile(prof, count=120, qos=qos, seed=42)
                    self.assertEqual(res["sent"], 120)
                    cms.write_csv(res, tmp)
            runs = gr.load_runs(tmp)
            self.assertEqual(len(runs), 6)
            out_html = os.path.join(tmp, "link_report.html")
            html = gr.render_html(runs, out_html, synthetic=True)
            self.assertIn("<svg", html)
            self.assertIn("Sentetik kanal simülasyonu", html)
            self.assertTrue(os.path.exists(out_html))

    def test_16bit_wrap_and_empty_summary(self):
        lc = LossCounter(bits=16)
        for s in (65534, 65535, 2):
            lc.update(s)
        self.assertEqual(lc.lost, 2)
        self.assertAlmostEqual(lc.loss_pct, 40.0)

        empty = Summary.of([])
        self.assertEqual(empty.n, 0)
        self.assertTrue(math.isnan(empty.p95))

        single = Summary.of([12.5])
        self.assertEqual(single.min, 12.5)
        self.assertEqual(single.max, 12.5)

    def test_jitter_spike_decays(self):
        je = JitterEstimator()
        je.update(0.0, 0.01)
        spike = je.update(0.1, 0.21)   # +0.10 s deviation
        self.assertGreater(spike, 0.0)
        for i in range(2, 200):
            after = je.update(i * 0.1, i * 0.1 + 0.01)
        self.assertLess(after, spike / 10.0)


if __name__ == "__main__":
    unittest.main()
