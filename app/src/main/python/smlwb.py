import dns.message
import dns.rdatatype
import requests
import base64
import socket
import threading
import time
import random
from doh_resolvers import select_fastest, RESOLVERS

listen_PORT = 4525

num_fragment = 300
fragment_sleep = 0.001

log_every_N_sec = 30

is_logging = False

DEFAULT_DNS_URL = 'https://sky.rethinkdns.com/?dns='
DNS_url = DEFAULT_DNS_URL
connection_mode = 'default'
RESOLVER_PROFILES = {key: value['url'] for key, value in RESOLVERS.items()}

offline_DNS = {
    'sky.rethinkdns.com': '172.67.162.27',
    'cloudflare-dns.com': '1.1.1.1',
    'dns.google': '8.8.8.8'
}

my_socket_timeout = 21
first_time_sleep = 0.1
accept_time_sleep = 0.01

DNS_cache = {}
DNS_cache_lock = threading.Lock()
IP_DL_traffic = {}
IP_UL_traffic = {}

stop_event = threading.Event()
active_sockets = set()
active_sockets_lock = threading.Lock()
server_instance = None
server_ready_event = threading.Event()

# Reuse one TLS/HTTP session for DoH queries to benefit from keep-alive.
_doh_session = None
_doh_session_lock = threading.Lock()
selected_resolver_id = None
resolver_health = {}
resolver_health_lock = threading.Lock()


def get_doh_session():
    global _doh_session
    with _doh_session_lock:
        if _doh_session is None:
            _doh_session = requests.Session()
            _doh_session.trust_env = False
        return _doh_session


def close_doh_session():
    global _doh_session
    with _doh_session_lock:
        current = _doh_session
        _doh_session = None
    if current is not None:
        try:
            current.close()
        except Exception:
            pass


def record_resolver_result(resolver_id, success, latency_ms=None, error=None):
    with resolver_health_lock:
        item = resolver_health.setdefault(resolver_id, {
            'successes': 0, 'failures': 0, 'last_success_ms': None,
            'last_error': None, 'last_checked_monotonic': None
        })
        item['last_checked_monotonic'] = time.monotonic()
        if success:
            item['successes'] += 1
            item['last_success_ms'] = round(float(latency_ms), 2) if latency_ms is not None else None
            item['last_error'] = None
        else:
            item['failures'] += 1
            item['last_error'] = str(error or 'invalid or unsuccessful DoH response')[:160]


def get_resolver_health_snapshot():
    with resolver_health_lock:
        return {key: dict(value) for key, value in resolver_health.items()}


def register_socket(sock):
    with active_sockets_lock:
        active_sockets.add(sock)


def close_tracked_socket(sock):
    if sock is None:
        return
    with active_sockets_lock:
        active_sockets.discard(sock)
    try:
        sock.close()
    except Exception:
        pass


def get_cached_dns(server_name):
    """Return a non-expired cached IPv4 answer, removing stale entries."""
    now = time.monotonic()
    with DNS_cache_lock:
        cache_entry = DNS_cache.get(server_name)
        if cache_entry is None:
            return None
        cache_ip, expires_at = cache_entry
        if now < expires_at:
            return cache_ip
        DNS_cache.pop(server_name, None)
        return None


def store_dns_cache(server_name, resolved_ip, ttl_seconds):
    """Store an IPv4 answer using its DNS TTL and a monotonic expiry clock."""
    ttl = max(1, int(ttl_seconds))
    with DNS_cache_lock:
        DNS_cache[server_name] = (resolved_ip, time.monotonic() + ttl)


def is_dns_message_content_type(content_type):
    """Accept the DNS wire media type with case/parameter variations."""
    if not isinstance(content_type, str):
        return False
    media_type = content_type.split(';', 1)[0].strip().lower()
    return media_type == 'application/dns-message'


def extract_valid_ipv4_answer(answer_message, query_message):
    if answer_message.id != query_message.id:
        return None
    if not (answer_message.flags & dns.flags.QR):
        return None
    if answer_message.rcode() != dns.rcode.NOERROR:
        return None
    if answer_message.question != query_message.question or not query_message.question:
        return None
    expected_name = query_message.question[0].name
    for rrset in answer_message.answer:
        if rrset.rdtype == dns.rdatatype.A and rrset.name == expected_name:
            for record in rrset:
                return record.address, rrset.ttl
    return None


def configure_connection_mode(mode):
    global connection_mode
    connection_mode = 'server' if mode == 'server' else 'default'


def select_fastest_doh_resolver():
    """Select the fastest allowlisted DoH endpoint with a validated DNS reply."""
    global DNS_url, selected_resolver_id
    DNS_url = DEFAULT_DNS_URL
    selected_resolver_id = None
    if connection_mode != 'server':
        return {'selected': 'default', 'latency_ms': None}
    query_message = dns.message.make_query('example.com', 'A')
    query_wire = query_message.to_wire()
    encoded = base64.urlsafe_b64encode(query_wire).decode('utf-8').rstrip('=')
    session = get_doh_session()
    candidates = []
    for resolver_id, url in RESOLVER_PROFILES.items():
            started = time.monotonic()
            try:
                response = session.get(url + encoded,
                    params={'ct': 'application/dns-message'},
                    headers={'accept': 'application/dns-message'}, timeout=(1.5, 2))
                if response.status_code != 200 or not is_dns_message_content_type(response.headers.get('content-type')):
                    record_resolver_result(resolver_id, False, error='invalid HTTP status or DNS content type')
                    continue
                answer = dns.message.from_wire(response.content)
                if extract_valid_ipv4_answer(answer, query_message) is None:
                    continue
                latency = (time.monotonic() - started) * 1000.0
                candidates.append({'resolver_id': resolver_id, 'latency_ms': latency, 'valid': True})
                record_resolver_result(resolver_id, True, latency_ms=latency)
            except Exception as error:
                record_resolver_result(resolver_id, False, error=error)
                continue
    resolver_id = select_fastest(candidates)
    if resolver_id is None:
        return {'selected': 'default-fallback', 'latency_ms': None}
    latency = next(item['latency_ms'] for item in candidates if item['resolver_id'] == resolver_id)
    selected_resolver_id = resolver_id
    DNS_url = RESOLVER_PROFILES[resolver_id]
    return {'selected': resolver_id, 'latency_ms': round(latency, 2)}


class DnsOverFragment:
    def __init__(self):
        self.url = DNS_url
        self.req = requests.session()
        self.fragment_proxy = {
            'https': 'http://127.0.0.1:' + str(listen_PORT)
        }

    def query(self, server_name):

        offline_ip = offline_DNS.get(server_name, None)
        if offline_ip is not None:
            if is_logging:
                print('offline DNS -->', server_name, offline_ip)
            return offline_ip

        cached_ip = get_cached_dns(server_name)
        if cached_ip is not None:
            if is_logging:
                print('cached DNS -->', server_name, cached_ip)
            return cached_ip

        query_params = {
            'type': 'A',
            'ct': 'application/dns-message',
        }
        if is_logging:
            print(f'online DNS Query', server_name)
        try:
            query_message = dns.message.make_query(server_name, 'A')
            query_wire = query_message.to_wire()
            query_base64 = base64.urlsafe_b64encode(query_wire).decode('utf-8')
            query_base64 = query_base64.replace('=', '')

            query_url = self.url + query_base64
            ans = self.req.get(query_url, params=query_params, headers={'accept': 'application/dns-message'},
                               proxies=self.fragment_proxy, timeout=(5, 10))

            if ans.status_code == 200 and is_dns_message_content_type(ans.headers.get('content-type')):
                answer_msg = dns.message.from_wire(ans.content)
                validated_answer = extract_valid_ipv4_answer(answer_msg, query_message)
                if validated_answer is None:
                    if is_logging:
                        print('Rejected mismatched or unsuccessful DNS response')
                    return None
                resolved_ip, answer_ttl = validated_answer
                store_dns_cache(server_name, resolved_ip, answer_ttl)
                if is_logging:
                    print('DNS response validated and cached')
                    print(f'online DNS --> Resolved {server_name} to {resolved_ip}')
                return resolved_ip
            else:
                if is_logging:
                    print(f'Error: {ans.status_code} {ans.reason}')
        except Exception as e:
            if is_logging:
                print(repr(e))


def my_downstream(backend_sock, client_sock):
    this_ip = backend_sock.getpeername()[0]
    if this_ip not in IP_DL_traffic:
        IP_DL_traffic[this_ip] = 0

    first_flag = True
    while True:
        try:
            if first_flag:
                first_flag = False
                data = backend_sock.recv(16384)
                if data:
                    client_sock.sendall(data)
                    IP_DL_traffic[this_ip] = IP_DL_traffic[this_ip] + len(data)
                else:
                    raise Exception('backend pipe close at first')

            else:
                data = backend_sock.recv(16384)
                if data:
                    client_sock.sendall(data)
                    IP_DL_traffic[this_ip] = IP_DL_traffic[this_ip] + len(data)
                else:
                    raise Exception('backend pipe close')

        except Exception as e:
            time.sleep(2)
            close_tracked_socket(backend_sock)
            close_tracked_socket(client_sock)
            return False


def extract_server_name_and_port(data):
    """Parse an HTTP CONNECT request target as a hostname/IPv4 address and TCP port.

    IPv6 literals are rejected for now because the current upstream socket is
    AF_INET-only; accepting them here would falsely advertise unsupported support.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError('CONNECT request must be bytes')

    first_line = bytes(data).split(b'\r\n', 1)[0]
    try:
        request_line = first_line.decode('ascii')
    except UnicodeDecodeError:
        raise ValueError('CONNECT request line must be ASCII')

    parts = request_line.split()
    if len(parts) != 3 or parts[0] != 'CONNECT' or not parts[2].startswith('HTTP/'):
        raise ValueError('Malformed CONNECT request line')

    authority = parts[1]
    if authority.startswith('[') or authority.count(':') != 1 or '@' in authority:
        raise ValueError('Unsupported or malformed CONNECT authority')

    host, port_text = authority.rsplit(':', 1)
    if not host or not port_text.isdigit():
        raise ValueError('CONNECT authority must include a numeric port')

    port = int(port_text)
    if port < 1 or port > 65535:
        raise ValueError('CONNECT port is out of range')

    return host, port


class ThreadedServer(object):
    def __init__(self, host, port):
        self.DoH = DnsOverFragment()
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.settimeout(1.0)

    def listen(self):
        self.sock.listen(128)
        server_ready_event.set()

        while not stop_event.is_set():
            try:
                client_sock, client_addr = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                if stop_event.is_set():
                    break
                raise

            client_sock.settimeout(my_socket_timeout)
            register_socket(client_sock)

            thread_up = threading.Thread(target=self.my_upstream, args=(client_sock,))
            thread_up.daemon = True
            thread_up.start()

    def shutdown(self):
        server_ready_event.clear()
        stop_event.set()
        try:
            self.sock.close()
        except Exception:
            pass
        with active_sockets_lock:
            sockets_to_close = list(active_sockets)
            active_sockets.clear()
        for active_socket in sockets_to_close:
            try:
                active_socket.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                active_socket.close()
            except Exception:
                pass
        try:
            self.DoH.req.close()
        except Exception:
            pass
        close_doh_session()

    def handle_client_request(self, client_socket):
        data = client_socket.recv(16384)
        if not data:
            close_tracked_socket(client_socket)
            return None

        request_method = data.split(b' ', 1)[0]
        if request_method == b'CONNECT':
            try:
                server_name, server_port = extract_server_name_and_port(data)
            except ValueError as error:
                if is_logging:
                    print('Invalid CONNECT request:', str(error))
                response_data = b'HTTP/1.1 400 Bad Request\r\nProxy-agent: MyProxy/1.0\r\n\r\n'
                try:
                    client_socket.sendall(response_data)
                finally:
                    close_tracked_socket(client_socket)
                return None
        elif (request_method == b'GET') or (request_method == b'POST'):
            q_line = str(data).split('\r\n')
            q_url = q_line[0].split()[1]
            q_url = q_url.replace('http://', 'https://')
            if is_logging:
                print('redirect http to HTTPS', q_url)
            response_data = 'HTTP/1.1 302 Found\r\nLocation: ' + q_url + '\r\nProxy-agent: MyProxy/1.0\r\n\r\n'
            client_socket.sendall(response_data.encode())
            close_tracked_socket(client_socket)
            return None
        else:
            if is_logging:
                print('Unknown Method', str(data[:10]))
            response_data = b'HTTP/1.1 400 Bad Request\r\nProxy-agent: MyProxy/1.0\r\n\r\n'
            client_socket.sendall(response_data)
            close_tracked_socket(client_socket)
            return None

        if is_logging:
            print(server_name, '-->', server_port)

        server_socket = None
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(my_socket_timeout)
            server_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            register_socket(server_socket)
            try:
                socket.inet_aton(server_name)
                server_ip = server_name
            except socket.error:
                server_ip = self.DoH.query(server_name)

            server_socket.connect((server_ip, server_port))
            response_data = b'HTTP/1.1 200 Connection established\r\nProxy-agent: MyProxy/1.0\r\n\r\n'
            client_socket.sendall(response_data)
            return server_socket
        except Exception as e:
            if is_logging:
                print(repr(e))
            response_data = b'HTTP/1.1 502 Bad Gateway\r\nProxy-agent: MyProxy/1.0\r\n\r\n'
            try:
                client_socket.sendall(response_data)
            except Exception:
                pass
            finally:
                close_tracked_socket(client_socket)
                close_tracked_socket(server_socket)
            return None

    def my_upstream(self, client_sock):
        first_flag = True
        backend_sock = self.handle_client_request(client_sock)

        if backend_sock is None:
            close_tracked_socket(client_sock)
            return False

        this_ip = backend_sock.getpeername()[0]
        if this_ip not in IP_UL_traffic:
            IP_UL_traffic[this_ip] = 0

        while True:
            try:
                if first_flag:
                    first_flag = False

                    time.sleep(first_time_sleep)
                    data = client_sock.recv(16384)

                    if data:
                        thread_down = threading.Thread(target=my_downstream, args=(backend_sock, client_sock))
                        thread_down.daemon = True
                        thread_down.start()
                        send_data_in_fragment(data, backend_sock)
                        IP_UL_traffic[this_ip] = IP_UL_traffic[this_ip] + len(data)

                    else:
                        raise Exception('cli syn close')

                else:
                    data = client_sock.recv(16384)
                    if data:
                        backend_sock.sendall(data)
                        IP_UL_traffic[this_ip] = IP_UL_traffic[this_ip] + len(data)
                    else:
                        raise Exception('cli pipe close')

            except Exception as e:
                time.sleep(2)
                close_tracked_socket(client_sock)
                close_tracked_socket(backend_sock)
                return False


def send_data_in_fragment(data, sock):
    l_data = len(data)
    if l_data <= 2 or num_fragment <= 1:
        sock.sendall(data)
        return

    fragment_count = min(num_fragment, l_data - 1)
    indices = random.sample(range(1, l_data - 1), fragment_count - 1)
    indices.sort()

    i_pre = 0
    for i in indices:
        fragment_data = data[i_pre:i]
        i_pre = i
        sock.sendall(fragment_data)
        time.sleep(fragment_sleep)
    fragment_data = data[i_pre:l_data]
    sock.sendall(fragment_data)
    if is_logging:
        print('----------finish------------')


def reset():
    global server_instance, selected_resolver_id, DNS_url
    if server_instance is None:
        server_ready_event.clear()
        stop_event.clear()
        selected_resolver_id = None
        DNS_url = DEFAULT_DNS_URL
        close_doh_session()


def resolve_dns_wire(query_wire):
    """Resolve DNS using the selected allowlisted DoH endpoint with bounded fallback."""
    try:
        query_message = dns.message.from_wire(bytes(query_wire))
        if not query_message.question or (query_message.flags & dns.flags.QR):
            return None
        encoded = base64.urlsafe_b64encode(query_message.to_wire()).decode('ascii').rstrip('=')

        if connection_mode == 'server':
            ordered_ids = []
            if selected_resolver_id in RESOLVERS:
                ordered_ids.append(selected_resolver_id)
            ordered_ids.extend(item for item in RESOLVERS if item not in ordered_ids)
            candidates = [(item, RESOLVER_PROFILES[item]) for item in ordered_ids]
            # Keep the existing default resolver as the final safety fallback.
            candidates.append(('default-fallback', DEFAULT_DNS_URL))
        else:
            candidates = [('default', DEFAULT_DNS_URL)]

        session = get_doh_session()
        for resolver_id, url in candidates:
            started = time.monotonic()
            try:
                response = session.get(
                    url + encoded,
                    params={'ct': 'application/dns-message'},
                    headers={'accept': 'application/dns-message'},
                    timeout=(2, 3)
                )
                if response.status_code != 200:
                    raise ValueError('HTTP status ' + str(response.status_code))
                if not is_dns_message_content_type(response.headers.get('content-type')):
                    raise ValueError('unexpected DNS response content type')
                answer = dns.message.from_wire(response.content)
                if answer.id != query_message.id:
                    raise ValueError('DNS transaction ID mismatch')
                if not (answer.flags & dns.flags.QR):
                    raise ValueError('DNS response flag missing')
                if answer.rcode() not in (dns.rcode.NOERROR, dns.rcode.NXDOMAIN):
                    raise ValueError('DNS response code is not supported')
                if answer.question != query_message.question:
                    raise ValueError('DNS question mismatch')
                latency = (time.monotonic() - started) * 1000.0
                if resolver_id in RESOLVERS:
                    record_resolver_result(resolver_id, True, latency_ms=latency)
                return answer.to_wire()
            except Exception as error:
                if resolver_id in RESOLVERS:
                    record_resolver_result(resolver_id, False, error=error)
                if is_logging:
                    print('DoH resolver failed:', resolver_id, repr(error))
        return None
    except Exception as error:
        if is_logging:
            print('DoH wire query rejected:', repr(error))
        return None


def is_ready():
    """Return true after the selected DoH resolver is initialized."""
    return server_ready_event.is_set() and not stop_event.is_set()


def main():
    selection = select_fastest_doh_resolver()
    if is_logging:
        print('DoH resolver selection:', selection)
    server_ready_event.set()
    try:
        stop_event.wait()
    finally:
        server_ready_event.clear()


def stop():
    global server_instance
    stop_event.set()
    close_doh_session()
    current_server = server_instance
    if current_server is not None:
        current_server.shutdown()