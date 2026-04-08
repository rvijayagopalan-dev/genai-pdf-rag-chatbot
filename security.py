# security.py - Security utilities following SRP
import re
import time
from collections import defaultdict
from config import Config

class InputSecurity:
    """Handles input validation and sanitization."""
    
    @staticmethod
    def sanitize_input(user_input: str) -> str:
        """Sanitize user input to prevent prompt injection and other attacks."""
        # Remove potential prompt injection attempts
        injection_patterns = [
            r'(?i)system\s*:',
            r'(?i)assistant\s*:',
            r'(?i)ignore\s+previous\s+instructions',
            r'(?i)override\s+system\s+prompt',
            r'(?i)you\s+are\s+now\s+.*?(?=\n|$)',
        ]
        for pattern in injection_patterns:
            user_input = re.sub(pattern, '[FILTERED]', user_input)
        
        # Limit length
        if len(user_input) > Config.MAX_INPUT_LENGTH:
            raise ValueError(f"Input too long. Maximum {Config.MAX_INPUT_LENGTH} characters allowed.")
        
        # Strip whitespace
        return user_input.strip()

class OutputSecurity:
    """Handles output filtering and sanitization."""
    
    @staticmethod
    def filter_sensitive_output(output: str) -> str:
        """Filter sensitive information from output."""
        for pattern in Config.SENSITIVE_PATTERNS:
            output = re.sub(pattern, '[REDACTED]', output)
        return output

class RateLimiter:
    """Handles rate limiting functionality."""
    
    def __init__(self):
        self.user_queries = defaultdict(list)
    
    def check_rate_limit(self, user_id='default') -> None:
        """Check if user has exceeded rate limit."""
        current_time = time.time()
        queries = self.user_queries[user_id]
        
        # Remove old queries outside the window
        queries[:] = [q for q in queries if current_time - q < Config.RATE_LIMIT_WINDOW]
        
        if len(queries) >= Config.RATE_LIMIT_QUERIES:
            raise ValueError(f"Rate limit exceeded. Maximum {Config.RATE_LIMIT_QUERIES} queries per {Config.RATE_LIMIT_WINDOW} seconds.")
        
        queries.append(current_time)