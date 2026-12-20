import json
import os
from datetime import UTC, datetime
from urllib.request import urlopen

from prometheus_client import CollectorRegistry, start_http_server
from prometheus_client.core import GaugeMetricFamily


class OrderStatsCollector:
    def __init__(self, stats_url: str):
        self.stats_url = stats_url

    def collect(self) -> list[GaugeMetricFamily]:
        with urlopen(self.stats_url, timeout=3) as response:
            stats = json.load(response)

        metrics = [
            GaugeMetricFamily(
                "shop_stats_orders_new", "Заказы в ожидании обработки", stats["orders_new"]
            ),
            GaugeMetricFamily(
                "shop_stats_orders_processing",
                "Заказы в обработке",
                stats["orders_processing"],
            ),
            GaugeMetricFamily(
                "shop_stats_orders_done", "Завершённые заказы", stats["orders_done"]
            ),
        ]

        if stats["last_processed_at"] is not None:
            last_processed = datetime.fromisoformat(stats["last_processed_at"])
            metrics.append(
                GaugeMetricFamily(
                    "shop_stats_seconds_since_last_processed",
                    "Секунды с момента завершения последнего заказа",
                    (datetime.now(UTC) - last_processed).total_seconds(),
                )
            )

        return metrics


if __name__ == "__main__":
    stats_url = os.getenv("STATS_URL", "http://127.0.0.1:8080/internal/stats")
    registry = CollectorRegistry()
    registry.register(OrderStatsCollector(stats_url))
    server, thread = start_http_server(9102, registry=registry)
    thread.join()
