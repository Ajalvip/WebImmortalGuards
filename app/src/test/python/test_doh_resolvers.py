import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../main/python")))
from doh_resolvers import select_fastest, RESOLVERS

class DohResolverSelectionTests(unittest.TestCase):
    def test_selects_fastest_valid(self):
        self.assertEqual("cloudflare", select_fastest([{"resolver_id":"google","latency_ms":90,"valid":True},{"resolver_id":"cloudflare","latency_ms":35,"valid":True}]))
    def test_ignores_invalid_and_unknown(self):
        self.assertIsNone(select_fastest([{"resolver_id":"google","latency_ms":1,"valid":False},{"resolver_id":"other","latency_ms":2,"valid":True}]))
    def test_ignores_negative_latency(self):
        self.assertIsNone(select_fastest([{"resolver_id":"google","latency_ms":-1,"valid":True}]))
    def test_fixed_allowlist(self):
        self.assertEqual({"cloudflare","google"}, set(RESOLVERS))

if __name__ == "__main__": unittest.main()
