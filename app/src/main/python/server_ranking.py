"""Measured-only server ranking primitives.

This module deliberately does not discover, trust, or connect to servers.
Callers must validate provenance and protocol compatibility before ranking.
Missing measurements stay unknown and are excluded from the weighted denominator.
"""
from dataclasses import dataclass
from typing import Optional


WEIGHTS = {
    "speed": 25,
    "stability": 25,
    "latency": 20,
    "success": 15,
    "trust": 10,
    "freshness": 5,
}
FRESHNESS_WINDOW_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class ServerMeasurement:
    protocol: str
    latency_ms: Optional[float] = None
    throughput_mbps: Optional[float] = None
    stability_pct: Optional[float] = None
    success_pct: Optional[float] = None
    source_trust_pct: Optional[float] = None
    last_checked_epoch: Optional[float] = None

    def score(self, now_epoch: float) -> Optional[float]:
        """Return a 0..100 weighted score, or None when nothing is measured."""
        components = {}

        if self.throughput_mbps is not None:
            if self.throughput_mbps < 0:
                raise ValueError("throughput_mbps must be non-negative")
            components["speed"] = min(100.0, self.throughput_mbps)

        if self.latency_ms is not None:
            if self.latency_ms < 0:
                raise ValueError("latency_ms must be non-negative")
            components["latency"] = 100.0 / (1.0 + self.latency_ms / 100.0)

        for key, value in (
            ("stability", self.stability_pct),
            ("success", self.success_pct),
            ("trust", self.source_trust_pct),
        ):
            if value is not None:
                if not 0.0 <= value <= 100.0:
                    raise ValueError(key + " percentage must be between 0 and 100")
                components[key] = float(value)

        if self.last_checked_epoch is not None:
            age = max(0.0, now_epoch - self.last_checked_epoch)
            freshness = max(0.0, 100.0 * (1.0 - age / FRESHNESS_WINDOW_SECONDS))
            components["freshness"] = freshness

        if not components:
            return None

        total_weight = sum(WEIGHTS[key] for key in components)
        weighted_total = sum(components[key] * WEIGHTS[key] for key in components)
        return round(weighted_total / total_weight, 2)

    def is_fresh(self, now_epoch: float) -> bool:
        if self.last_checked_epoch is None:
            return False
        age = now_epoch - self.last_checked_epoch
        return 0 <= age <= FRESHNESS_WINDOW_SECONDS
