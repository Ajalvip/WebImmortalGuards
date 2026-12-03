"""Allowlisted public DNS-over-HTTPS resolver metadata and ranking."""
RESOLVERS = {
    "cloudflare": {"name": "Cloudflare DoH", "url": "https://cloudflare-dns.com/dns-query?dns=", "bootstrap_ip": "1.1.1.1"},
    "google": {"name": "Google Public DNS", "url": "https://dns.google/dns-query?dns=", "bootstrap_ip": "8.8.8.8"},
}

def select_fastest(measurements):
    candidates = []
    for item in measurements:
        if not isinstance(item, dict):
            continue
        resolver_id, latency = item.get("resolver_id"), item.get("latency_ms")
        if resolver_id not in RESOLVERS or not item.get("valid") or not isinstance(latency, (int, float)) or latency < 0:
            continue
        candidates.append((float(latency), resolver_id))
    return min(candidates)[1] if candidates else None
