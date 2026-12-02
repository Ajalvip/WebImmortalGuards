import os
import sys
import unittest
from unittest import mock

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../main/python"))
)

import smlwb


class ConnectRequestTests(unittest.TestCase):
    def test_parses_domain_and_port(self):
        request = b"CONNECT example.com:443 HTTP/1.1\\r\\nHost: example.com:443\\r\\n\\r\\n"
        self.assertEqual(("example.com", 443), smlwb.extract_server_name_and_port(request))

    def test_parses_ipv4_and_nonstandard_port(self):
        request = b"CONNECT 192.0.2.10:8443 HTTP/1.1\\r\\n\\r\\n"
        self.assertEqual(("192.0.2.10", 8443), smlwb.extract_server_name_and_port(request))

    def test_rejects_non_connect_method(self):
        with self.assertRaises(ValueError):
            smlwb.extract_server_name_and_port(b"GET example.com:443 HTTP/1.1\\r\\n")

    def test_rejects_missing_or_non_numeric_port(self):
        for request in (
            b"CONNECT example.com HTTP/1.1\\r\\n",
            b"CONNECT example.com:abc HTTP/1.1\\r\\n",
            b"CONNECT :443 HTTP/1.1\\r\\n",
        ):
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    smlwb.extract_server_name_and_port(request)

    def test_rejects_out_of_range_port(self):
        for port in (b"0", b"65536"):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    smlwb.extract_server_name_and_port(
                        b"CONNECT example.com:" + port + b" HTTP/1.1\\r\\n"
                    )

    def test_rejects_ipv6_until_upstream_socket_supports_it(self):
        with self.assertRaises(ValueError):
            smlwb.extract_server_name_and_port(
                b"CONNECT [2001:db8::1]:443 HTTP/1.1\\r\\n"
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


if __name__ == "__main__":
    unittest.main()
