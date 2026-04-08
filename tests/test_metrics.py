import pytest
from unittest.mock import patch
from metrics import MetricsTracker


class TestMetricsTracker:
    def setup_method(self):
        self.metrics = MetricsTracker()

    def test_initial_metrics(self):
        """Test initial state of metrics."""
        metrics = self.metrics.get_metrics()
        assert metrics["total_queries"] == 0
        assert metrics["blocked_queries"] == 0
        assert metrics["sensitive_data_detected"] == 0
        assert metrics["response_time_avg"] == 0
        assert metrics["total_tokens_used"] == 0
        assert metrics["avg_tokens_per_query"] == 0
        assert metrics["injection_attempts_blocked"] == 0
        assert metrics["rate_limit_violations"] == 0
        assert metrics["model_errors"] == 0
        assert metrics["uptime_seconds"] >= 0
        assert metrics["block_rate"] == 0
        assert metrics["sensitive_detection_rate"] == 0

    def test_update_metrics_successful_query(self):
        """Test updating metrics for successful query."""
        self.metrics.update_metrics(
            query_success=True,
            response_time=1.5,
            sensitive_detected=False,
            tokens_used=150
        )

        metrics = self.metrics.get_metrics()
        assert metrics["total_queries"] == 1
        assert metrics["blocked_queries"] == 0
        assert metrics["response_time_avg"] == 1.5
        assert metrics["total_tokens_used"] == 150
        assert metrics["avg_tokens_per_query"] == 150
        assert metrics["block_rate"] == 0
        assert metrics["sensitive_detection_rate"] == 0

    def test_update_metrics_blocked_query(self):
        """Test updating metrics for blocked query."""
        self.metrics.update_metrics(
            query_success=False,
            response_time=0.1,
            rate_limit_hit=True
        )

        metrics = self.metrics.get_metrics()
        assert metrics["total_queries"] == 1
        assert metrics["blocked_queries"] == 1
        assert metrics["rate_limit_violations"] == 1
        assert metrics["block_rate"] == 1.0

    def test_update_metrics_sensitive_data_detected(self):
        """Test updating metrics when sensitive data is detected."""
        self.metrics.update_metrics(
            query_success=True,
            response_time=2.0,
            sensitive_detected=True,
            tokens_used=200
        )

        metrics = self.metrics.get_metrics()
        assert metrics["sensitive_data_detected"] == 1
        assert metrics["sensitive_detection_rate"] == 1.0

    def test_update_metrics_injection_blocked(self):
        """Test updating metrics for injection attempts."""
        self.metrics.update_metrics(
            query_success=False,
            response_time=0.05,
            injection_blocked=True
        )

        metrics = self.metrics.get_metrics()
        assert metrics["injection_attempts_blocked"] == 1

    def test_update_metrics_model_error(self):
        """Test updating metrics for model errors."""
        self.metrics.update_metrics(
            query_success=False,
            response_time=0.2,
            model_error=True
        )

        metrics = self.metrics.get_metrics()
        assert metrics["model_errors"] == 1

    def test_response_time_moving_average(self):
        """Test exponential moving average for response time."""
        # First query
        self.metrics.update_metrics(True, 1.0)
        assert self.metrics.get_metrics()["response_time_avg"] == 1.0

        # Second query
        self.metrics.update_metrics(True, 3.0)
        expected_avg = 0.9 * 1.0 + 0.1 * 3.0  # EMA formula
        assert abs(self.metrics.get_metrics()["response_time_avg"] - expected_avg) < 0.001

    def test_token_metrics_calculation(self):
        """Test token usage metrics calculation."""
        self.metrics.update_metrics(True, 1.0, tokens_used=100)
        self.metrics.update_metrics(True, 2.0, tokens_used=200)

        metrics = self.metrics.get_metrics()
        assert metrics["total_tokens_used"] == 300
        assert metrics["avg_tokens_per_query"] == 150

    def test_uptime_tracking(self):
        """Test uptime tracking."""
        initial_uptime = self.metrics.get_metrics()["uptime_seconds"]

        # Simulate time passing
        import time
        time.sleep(0.1)

        final_uptime = self.metrics.get_metrics()["uptime_seconds"]
        assert final_uptime >= initial_uptime

    def test_derived_rates_calculation(self):
        """Test calculation of derived rates."""
        # Add some successful queries
        for _ in range(8):
            self.metrics.update_metrics(True, 1.0)

        # Add some blocked queries
        for _ in range(2):
            self.metrics.update_metrics(False, 0.1)

        metrics = self.metrics.get_metrics()
        assert metrics["total_queries"] == 10
        assert metrics["blocked_queries"] == 2
        assert metrics["block_rate"] == 0.2

    def test_zero_division_protection(self):
        """Test that derived rates handle zero queries correctly."""
        # No queries yet
        metrics = self.metrics.get_metrics()
        assert metrics["block_rate"] == 0
        assert metrics["sensitive_detection_rate"] == 0