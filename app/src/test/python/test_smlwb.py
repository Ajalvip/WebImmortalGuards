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


class DNSResponseValidationTests(unittest.TestCase):
    def setUp(self):
        self.query = smlwb.dns.message.make_query("example.test", "A")

    def test_accepts_matching_successful_ipv4_answer_and_ttl(self):
        response = smlwb.dns.message.make_response(self.query)
        response.answer.append(smlwb.dns.rrset.from_text("example.test.", 75, "IN", "A", "192.0.2.25"))
        self.assertEqual(("192.0.2.25", 75), smlwb.extract_valid_ipv4_answer(response, self.query))

    def test_rejects_mismatched_transaction_id(self):
        response = smlwb.dns.message.make_response(self.query)
        response.id = (self.query.id + 1) % 65536
        response.answer.append(smlwb.dns.rrset.from_text("example.test.", 60, "IN", "A", "192.0.2.25"))
        self.assertIsNone(smlwb.extract_valid_ipv4_answer(response, self.query))

    def test_rejects_mismatched_question(self):
        other_query = smlwb.dns.message.make_query("other.test", "A")
        other_query.id = self.query.id
        response = smlwb.dns.message.make_response(other_query)
        response.answer.append(smlwb.dns.rrset.from_text("other.test.", 60, "IN", "A", "192.0.2.25"))
        self.assertIsNone(smlwb.extract_valid_ipv4_answer(response, self.query))

    def test_rejects_nxdomain_response(self):
        response = smlwb.dns.message.make_response(self.query)
        response.set_rcode(smlwb.dns.rcode.NXDOMAIN)
        self.assertIsNone(smlwb.extract_valid_ipv4_answer(response, self.query))

    def test_rejects_packet_without_response_flag(self):
        response = smlwb.dns.message.make_response(self.query)
        response.flags &= ~smlwb.dns.flags.QR
        self.assertIsNone(smlwb.extract_valid_ipv4_answer(response, self.query))

    def test_rejects_unrelated_answer_name(self):
        response = smlwb.dns.message.make_response(self.query)
        response.answer.append(smlwb.dns.rrset.from_text("unrelated.test.", 60, "IN", "A", "192.0.2.25"))
        self.assertIsNone(smlwb.extract_valid_ipv4_answer(response, self.query))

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


class DNSContentTypeTests(unittest.TestCase):
    def test_accepts_dns_wire_media_type_variants(self):
        for value in (
            "application/dns-message",
            "Application/DNS-Message",
            "application/dns-message; charset=binary",
            " application/dns-message ; charset=binary",
        ):
            with self.subTest(value=value):
                self.assertTrue(smlwb.is_dns_message_content_type(value))

    def test_rejects_unexpected_or_missing_media_type(self):
        for value in (None, "", "text/plain", "application/json", "application/dns-messagex"):
            with self.subTest(value=value):
                self.assertFalse(smlwb.is_dns_message_content_type(value))


class UpstreamFailureCleanupTests(unittest.TestCase):
    class FakeClient:
        def __init__(self):
            self.closed = False
            self.responses = []

        def recv(self, _size):
            return b"CONNECT unresolved.example:443 HTTP/1.1\r\n\r\n"

        def sendall(self, data):
            self.responses.append(data)
            raise BrokenPipeError("simulated client disconnect")

        def close(self):
            self.closed = True

    class FakeUpstream:
        def __init__(self):
            self.closed = False

        def settimeout(self, _value):
            pass

        def setsockopt(self, *_args):
            pass

        def connect(self, _address):
            raise AssertionError("must not connect when DNS resolution fails")

        def close(self):
            self.closed = True

    def test_dns_failure_and_broken_client_still_close_both_sockets(self):
        server = smlwb.ThreadedServer.__new__(smlwb.ThreadedServer)
        server.DoH = mock.Mock()
        server.DoH.query.return_value = None
        client = self.FakeClient()
        upstream = self.FakeUpstream()
        with smlwb.active_sockets_lock:
            smlwb.active_sockets.clear()
        with mock.patch.object(smlwb.socket, "socket", return_value=upstream), \
             mock.patch.object(smlwb.socket, "inet_aton", side_effect=OSError("not IPv4")):
            result = server.handle_client_request(client)
        self.assertIsNone(result)
        self.assertTrue(client.closed)
        self.assertTrue(upstream.closed)
        self.assertTrue(any(response.startswith(b"HTTP/1.1 502") for response in client.responses))
        with smlwb.active_sockets_lock:
            self.assertNotIn(client, smlwb.active_sockets)
            self.assertNotIn(upstream, smlwb.active_sockets)


if __name__ == "__main__":
    unittest.main()


class ProxyReadinessTests(unittest.TestCase):
    def setUp(self):
        smlwb.server_ready_event.clear()
        smlwb.stop_event.clear()
        smlwb.server_instance = None

    def tearDown(self):
        smlwb.server_ready_event.clear()
        smlwb.stop_event.clear()
        smlwb.server_instance = None

    def test_not_ready_before_listener_is_bound(self):
        self.assertFalse(smlwb.is_ready())

    def test_ready_only_when_server_exists_and_listener_is_active(self):
        smlwb.server_instance = object()
        smlwb.server_ready_event.set()
        self.assertTrue(smlwb.is_ready())

    def test_stopped_server_is_not_ready(self):
        smlwb.server_instance = object()
        smlwb.server_ready_event.set()
        smlwb.stop_event.set()
        self.assertFalse(smlwb.is_ready())


class DoHWireForwardingTests(unittest.TestCase):
    class FakeSession:
        def __init__(self, response):
            self.response = response
            self.trust_env = True
            self.closed = False
            self.request = None

        def get(self, *args, **kwargs):
            self.request = (args, kwargs)
            return self.response

        def close(self):
            self.closed = True

    def test_forwards_raw_dns_query_and_returns_matching_validated_reply(self):
        query = smlwb.dns.message.make_query("example.test", "A")
        answer = smlwb.dns.message.make_response(query)
        answer.answer.append(
            smlwb.dns.rrset.from_text("example.test.", 60, "IN", "A", "192.0.2.44")
        )
        response = mock.Mock(
            status_code=200,
            headers={"content-type": "application/dns-message"},
            content=answer.to_wire()
        )
        session = self.FakeSession(response)
        session.trust_env = False
        with mock.patch.object(smlwb, "get_doh_session", return_value=session), \
             mock.patch.object(smlwb, "DNS_url", "https://resolver.example/dns-query?dns="):
            wire = smlwb.resolve_dns_wire(query.to_wire())
        self.assertIsNotNone(wire)
        parsed = smlwb.dns.message.from_wire(wire)
        self.assertEqual(query.id, parsed.id)
        self.assertEqual(query.question, parsed.question)
        self.assertEqual("192.0.2.44", parsed.answer[0][0].address)
        self.assertFalse(session.trust_env)
        self.assertFalse(session.closed)
        self.assertEqual((2, 3), session.request[1]["timeout"])

    def test_rejects_mismatched_dns_reply(self):
        query = smlwb.dns.message.make_query("example.test", "A")
        other = smlwb.dns.message.make_query("other.test", "A")
        answer = smlwb.dns.message.make_response(other)
        response = mock.Mock(
            status_code=200,
            headers={"content-type": "application/dns-message"},
            content=answer.to_wire()
        )
        session = self.FakeSession(response)
        session.trust_env = False
        with mock.patch.object(smlwb, "get_doh_session", return_value=session), \
             mock.patch.object(smlwb, "DNS_url", "https://resolver.example/dns-query?dns="):
            self.assertIsNone(smlwb.resolve_dns_wire(query.to_wire()))
        self.assertFalse(session.closed)


class DohSessionAndFallbackTests(unittest.TestCase):
    def setUp(self):
        smlwb.close_doh_session()
        smlwb.configure_connection_mode("server")
        smlwb.selected_resolver_id = "cloudflare"
        smlwb.DNS_url = smlwb.RESOLVER_PROFILES["cloudflare"]

    def tearDown(self):
        smlwb.close_doh_session()
        smlwb.configure_connection_mode("default")

    def test_shared_session_is_reused_and_environment_proxies_are_disabled(self):
        first = smlwb.get_doh_session()
        second = smlwb.get_doh_session()
        self.assertIs(first, second)
        self.assertFalse(first.trust_env)

    def test_resolver_health_records_success_and_failure(self):
        with smlwb.resolver_health_lock:
            smlwb.resolver_health.clear()
        smlwb.record_resolver_result("cloudflare", True, latency_ms=12.5)
        smlwb.record_resolver_result("cloudflare", False, error="timeout")
        snapshot = smlwb.get_resolver_health_snapshot()["cloudflare"]
        self.assertEqual(1, snapshot["successes"])
        self.assertEqual(1, snapshot["failures"])
        self.assertEqual("timeout", snapshot["last_error"])

    def test_wire_query_falls_back_to_second_resolver_after_failure(self):
        query = smlwb.dns.message.make_query("example.test", "A")
        valid = smlwb.dns.message.make_response(query).to_wire()
        class Response:
            status_code = 200
            headers = {"content-type": "application/dns-message"}
            content = valid
        session = mock.Mock()
        session.get.side_effect = [smlwb.requests.Timeout("first timed out"), Response()]
        with mock.patch.object(smlwb, "get_doh_session", return_value=session):
            result = smlwb.resolve_dns_wire(query.to_wire())
        self.assertEqual(valid, result)
        self.assertEqual(2, session.get.call_count)
        self.assertEqual((2, 3), session.get.call_args.kwargs["timeout"])

    def test_wire_query_rejects_mismatched_response(self):
        query = smlwb.dns.message.make_query("example.test", "A")
        other = smlwb.dns.message.make_query("other.test", "A")
        response_wire = smlwb.dns.message.make_response(other).to_wire()
        class Response:
            status_code = 200
            headers = {"content-type": "application/dns-message"}
            content = response_wire
        session = mock.Mock()
        session.get.return_value = Response()
        with mock.patch.object(smlwb, "get_doh_session", return_value=session):
            self.assertIsNone(smlwb.resolve_dns_wire(query.to_wire()))
