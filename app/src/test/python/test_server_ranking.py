import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../main/python")))
from server_ranking import ServerMeasurement


class ServerRankingTests(unittest.TestCase):
    def test_missing_measurements_remain_unknown(self):
        self.assertIsNone(ServerMeasurement(protocol="unknown").score(1000))

    def test_score_uses_only_available_measured_components(self):
        measured = ServerMeasurement(protocol="https", latency_ms=100, success_pct=80)
        # Latency component is 50; success component is 80. Weights are 20 and 15.
        self.assertEqual(62.86, measured.score(1000))

    def test_freshness_decays_to_zero_after_one_day(self):
        measured = ServerMeasurement(protocol="https", last_checked_epoch=0)
        self.assertEqual(100.0, measured.score(0))
        self.assertEqual(0.0, measured.score(86400))
        self.assertFalse(measured.is_fresh(86401))

    def test_invalid_percentages_are_rejected(self):
        with self.assertRaises(ValueError):
            ServerMeasurement(protocol="https", success_pct=101).score(1000)

    def test_negative_latency_is_rejected(self):
        with self.assertRaises(ValueError):
            ServerMeasurement(protocol="https", latency_ms=-1).score(1000)


if __name__ == "__main__":
    unittest.main()
