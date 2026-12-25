"""MON-001 unit tests: Prometheus metrics registry."""

from __future__ import annotations

from app.services.metrics import metrics_registry


class TestMetricsRegistry:
    def test_increment_request(self):
        metrics_registry.increment_request(
            method="GET", endpoint="/health", status="200", workspace="ws-1"
        )
        # No exception means counter accepted the labels

    def test_observe_request_duration(self):
        metrics_registry.observe_request_duration(
            method="GET", endpoint="/health", seconds=0.123
        )

    def test_increment_error(self):
        metrics_registry.increment_error(
            type="validation", endpoint="/upload", workspace="ws-1"
        )

    def test_set_queue_depth(self):
        metrics_registry.set_queue_depth(queue_name="ingestion", depth=5)

    def test_increment_job(self):
        metrics_registry.increment_job(job_type="render", status="success", provider="local")

    def test_observe_ai_provider_latency(self):
        metrics_registry.observe_ai_provider_latency(
            provider="deepgram", model="nova-2", seconds=0.5
        )

    def test_increment_ai_provider_cost(self):
        metrics_registry.increment_ai_provider_cost(
            provider="groq", model="llama-3", usd=0.002
        )

    def test_observe_ffmpeg_render(self):
        metrics_registry.observe_ffmpeg_render(
            preset="9:16", output_format="mp4", seconds=12.5
        )

    def test_set_storage_usage(self):
        metrics_registry.set_storage_usage(storage_type="s3", bucket="clips", bytes=1024)

    def test_set_db_pool_connections(self):
        metrics_registry.set_db_pool_connections(state="active", count=10)

    def test_generate_latest_returns_bytes(self):
        payload = metrics_registry.generate_latest()
        assert isinstance(payload, bytes)


__all__ = ["TestMetricsRegistry"]
