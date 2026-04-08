# metrics.py - Metrics tracking following SRP
import time

class MetricsTracker:
    """Tracks and manages security and performance metrics."""
    
    def __init__(self):
        self.metrics = {
            "total_queries": 0,
            "blocked_queries": 0,
            "sensitive_data_detected": 0,
            "response_time_avg": 0,
            "total_tokens_used": 0,
            "avg_tokens_per_query": 0,
            "injection_attempts_blocked": 0,
            "rate_limit_violations": 0,
            "model_errors": 0,
            "uptime_seconds": 0
        }
        self.start_time = time.time()
    
    def update_metrics(self, query_success: bool, response_time: float, 
                      sensitive_detected: bool = False, tokens_used: int = 0, 
                      injection_blocked: bool = False, rate_limit_hit: bool = False, 
                      model_error: bool = False) -> None:
        """Update metrics based on query results."""
        self.metrics["total_queries"] += 1
        self.metrics["uptime_seconds"] = time.time() - self.start_time
        
        if not query_success:
            self.metrics["blocked_queries"] += 1
            if rate_limit_hit:
                self.metrics["rate_limit_violations"] += 1
            if injection_blocked:
                self.metrics["injection_attempts_blocked"] += 1
            if model_error:
                self.metrics["model_errors"] += 1
        
        if sensitive_detected:
            self.metrics["sensitive_data_detected"] += 1
        
        # Update response time (exponential moving average)
        if self.metrics["response_time_avg"] == 0:
            self.metrics["response_time_avg"] = response_time
        else:
            self.metrics["response_time_avg"] = 0.9 * self.metrics["response_time_avg"] + 0.1 * response_time
        
        # Update token metrics
        self.metrics["total_tokens_used"] += tokens_used
        if self.metrics["total_queries"] > 0:
            self.metrics["avg_tokens_per_query"] = self.metrics["total_tokens_used"] / self.metrics["total_queries"]
    
    def get_metrics(self) -> dict:
        """Get current metrics with derived calculations."""
        metrics_copy = self.metrics.copy()
        if self.metrics["total_queries"] > 0:
            metrics_copy["block_rate"] = self.metrics["blocked_queries"] / self.metrics["total_queries"]
            metrics_copy["sensitive_detection_rate"] = self.metrics["sensitive_data_detected"] / self.metrics["total_queries"]
        else:
            metrics_copy["block_rate"] = 0
            metrics_copy["sensitive_detection_rate"] = 0
        
        return metrics_copy