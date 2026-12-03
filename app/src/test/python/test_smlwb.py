import os
import sys
import unittest
from unittest import mock

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../../main/python"))
)

import smlwb


class ConnectRequestTests(unittest.TestCase):
    def test_parses_domain_and_port(self):
        request = b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n"
        self.assertEqual(("example.com", 443), smlwb.extract_server_name_and_port(request))

    def test_parses_ipv4_and_nonstandard_port(self):
        request = b"CONNECT 192.0.2.10:8443 HTTP/1.1\r\n\r\n"
        self.assertEqual(("192.0.2.10", 8443), smlwb.extract_server_name_and_port(request))

    def test_rejects_non_connect_method(self):
        with self.assertRaises(ValueError):
            smlwb.extract_server_name_and_port(b"GET example.com:443 HTTP/1.1\r\n")

    def test_rejects_missing_or_non_numeric_port(self):
        for request in (
            b"CONNECT example.com HTTP/1.1\r\n",
            b"CONNECT example.com:abc HTTP/1.1\r\n",
            b"CONNECT :443 HTTP/1.1\r\n",
        ):
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    smlwb.extract_server_name_and_port(request)

    def test_rejects_out_of_range_port(self):
        for port in (b"0", b"65536"):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    smlwb.extract_server_name_and_port(
                        b"CONNECT example.com:" + port + b" HTTP/1.1\r\n"
                    )

    def test_rejects_ipv6_until_upstream_socket_supports_it(self):
        with self.assertRaises(ValueError):
            smlwb.extract_server_name_and_port(
                b"CONNECT [2001:db8::1]:443 HTTP/1.1\r\n"
            )


class FragmentationTests(unittest.TestCase):
    class FakeSocket:
        def __init__(self):
            self.parts = []

        def sendall(self, data):
            self.parts.append(data)

    def test_short_payload_is_sent_without_invalid_split_points(self):
        fake_socket = self.FakeSocket()
        with mock.patch.object(smlwb.time, "sleep"):
            smlwb.send_data_in_fragment(b"abc", fake_socket)
        self.assertEqual(b"abc", b"".join(fake_socket.parts))

    def test_empty_payload_is_safe(self):
        fake_socket = self.FakeSocket()
        smlwb.send_data_in_fragment(b"", fake_socket)
        self.assertEqual([b""], fake_socket.parts)



class DNSCacheTests(unittest.TestCase):
    def setUp(self):
        with smlwb.DNS_cache_lock:
            smlwb.DNS_cache.clear()

    def tearDown(self):
        with smlwb.DNS_cache_lock:
            smlwb.DNS_cache.clear()

    def test_cache_hit_before_ttl_expiry(self):
        with mock.patch.object(smlwb.time, "monotonic", return_value=100.0):
            smlwb.store_dns_cache("example.test", "192.0.2.1", 10)
        with mock.patch.object(smlwb.time, "monotonic", return_value=109.9):
            self.assertEqual("192.0.2.1", smlwb.get_cached_dns("example.test"))

    def test_expired_entry_is_removed(self):
        with mock.patch.object(smlwb.time, "monotonic", return_value=100.0):
            smlwb.store_dns_cache("example.test", "192.0.2.1", 5)
        with mock.patch.object(smlwb.time, "monotonic", return_value=105.0):
            self.assertIsNone(smlwb.get_cached_dns("example.test"))
        self.assertNotIn("example.test", smlwb.DNS_cache)

    def test_zero_ttl_is_clamped_to_one_second(self):
        with mock.patch.object(smlwb.time, "monotonic", return_value=100.0):
            smlwb.store_dns_cache("example.test", "192.0.2.1", 0)
        with mock.patch.object(smlwb.time, "monotonic", return_value=100.9):
            self.assertEqual("192.0.2.1", smlwb.get_cached_dns("example.test"))
        with mock.patch.object(smlwb.time, "monotonic", return_value=101.0):
            self.assertIsNone(smlwb.get_cached_dns("example.test"))


class DnsOverHttpsTimeoutTests(unittest.TestCase):
    def test_query_uses_bounded_timeout_and_returns_none_on_timeout(self):
        doh = smlwb.DnsOverFragment()
        self.addCleanup(doh.req.close)
        doh.req.get = mock.Mock(side_effect=smlwb.requests.Timeout("simulated timeout"))

        with mock.patch.object(smlwb.dns.message, "make_query") as make_query:
            make_query.return_value.to_wire.return_value = b"query"
            with mock.patch.object(smlwb.base64, "urlsafe_b64encode", return_value=b"YWJj="):
                self.assertIsNone(doh.query("timeout.example"))

        self.assertEqual((5, 10), doh.req.get.call_args.kwargs["timeout"])




if __name__ == "__main__":
    unittest.main()
