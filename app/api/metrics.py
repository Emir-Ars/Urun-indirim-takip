"""API sürecinin bellek içi istek ölçümleri (sır, IP, parametre tutmaz)."""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
import math
import threading

WINDOW_SIZE = 500
METRICS_ROUTE = "/api/v1/metrics"
UNMATCHED_ROUTE = "(eşleşmeyen)"
# İstemcinin uydurduğu yöntem adları kayıt anahtarını sınırsız büyütmesin.
KNOWN_METHODS = frozenset(
    {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"}
)
OTHER_METHOD = "OTHER"
STATUS_CLASSES = ("2xx", "3xx", "4xx", "5xx")


@dataclass
class _RouteStats:
    count: int = 0
    durations: deque = field(default_factory=lambda: deque(maxlen=WINDOW_SIZE))


def percentile(values, ratio: float) -> float:
    """En yakın sıra (nearest-rank) yöntemiyle yüzdelik; ara değer üretmez."""
    ordered = sorted(values)
    rank = max(1, math.ceil(ratio * len(ordered)))
    return ordered[rank - 1]


class RequestMetrics:
    """Uç şablonu bazında sayaçlar ve son WINDOW_SIZE isteğin süreleri."""

    def __init__(self, started_at: datetime):
        self.started_at = started_at
        self._lock = threading.Lock()
        self._total = 0
        self._classes = dict.fromkeys(STATUS_CLASSES, 0)
        self._etag_responses = 0
        self._not_modified = 0
        self._routes: dict[tuple[str, str], _RouteStats] = {}

    def record(
        self,
        method: str,
        route: str | None,
        status: int,
        duration_ms: float,
        has_etag: bool,
    ) -> None:
        if route == METRICS_ROUTE:
            return
        method = method if method in KNOWN_METHODS else OTHER_METHOD
        key = (route or UNMATCHED_ROUTE, method)
        status_class = f"{min(max(status // 100, 2), 5)}xx"
        with self._lock:
            self._total += 1
            self._classes[status_class] += 1
            if has_etag:
                self._etag_responses += 1
                if status == 304:
                    self._not_modified += 1
            stats = self._routes.setdefault(key, _RouteStats())
            stats.count += 1
            stats.durations.append(max(0.0, float(duration_ms)))

    def snapshot(self, now: datetime) -> dict:
        with self._lock:
            routes = [
                (route, method, stats.count, tuple(stats.durations))
                for (route, method), stats in sorted(self._routes.items())
            ]
            total = self._total
            classes = dict(self._classes)
            etag_responses = self._etag_responses
            not_modified = self._not_modified
        return {
            "started_at": self.started_at,
            "uptime_seconds": max(0.0, (now - self.started_at).total_seconds()),
            "total_requests": total,
            **{f"status_{name}": count for name, count in classes.items()},
            "etag_responses": etag_responses,
            "not_modified": not_modified,
            "not_modified_ratio": (
                not_modified / etag_responses if etag_responses else None
            ),
            "window_size": WINDOW_SIZE,
            "endpoints": tuple(
                {
                    "route": route,
                    "method": method,
                    "count": count,
                    "window_count": len(durations),
                    "avg_ms": round(sum(durations) / len(durations), 3),
                    "p95_ms": round(percentile(durations, 0.95), 3),
                }
                for route, method, count, durations in routes
            ),
            "generated_at": now,
        }
