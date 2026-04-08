# logging_utils.py - Logging utilities following SRP
import time
import json

class StructuredLogger:
    """Handles structured JSON logging for SecOps."""
    
    def __init__(self, filename: str):
        self.filename = filename
    
    def log(self, level: str, event: str, **kwargs) -> None:
        """Log an event with structured data."""
        log_entry = {
            "timestamp": time.time(),
            "level": level,
            "event": event,
            **kwargs
        }
        with open(self.filename, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')