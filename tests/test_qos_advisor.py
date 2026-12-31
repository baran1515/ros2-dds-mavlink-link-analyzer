import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import batch_compare as bc  # noqa: E402
import channel_model_sim as cms  # noqa: E402
import qos_advisor as qa  # noqa: E402


class QosAdvisorAndCompareTest(unittest.TestCase):
    def test_advisor_recommendations(self):
        good = qa.advise({"profile": "ideal", "qos": "reliable_d10", "loss_pct": 0.0, "rtt_p95": 4.0, "jitter_ms": 0.2})
        self.assertEqual(good["recommended"], "RELIABLE")
        self.assertEqual(good["depth"], 10)

        mid = qa.advise({"profile": "degraded", "qos": "best_effort_d1", "loss_pct": 2.1, "rtt_p95": 95.0, "jitter_ms": 12.0})
        self.assertIn("BEST_EFFORT", mid["recommended"])
        self.assertEqual(mid["depth"], 5)

        bad = qa.advise({"profile": "bad", "qos": "best_effort_d1", "loss_pct": 8.5, "rtt_p95": 240.0, "jitter_ms": 30.0})
        self.assertEqual(bad["recommended"], "BEST_EFFORT")
        self.assertEqual(bad["depth"], 1)
        self.assertGreaterEqual(bad["deadline_ms"], 600)

    def test_batch_compare_matching_runs(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            cms.write_csv(cms.simulate_profile("ideal", count=60, seed=1), d1)
            cms.write_csv(cms.simulate_profile("ideal", count=60, seed=2), d2)
            cms.write_csv(cms.simulate_profile("bad", count=60, seed=1), d1)
            cms.write_csv(cms.simulate_profile("bad", count=60, seed=2), d2)
            rows = bc.compare_dirs(d1, d2)
            self.assertEqual(len(rows), 2)
            self.assertEqual({r["profile"] for r in rows}, {"ideal", "bad"})


if __name__ == "__main__":
    unittest.main()
