import pytest
import os
from unittest.mock import patch
from config import Config


class TestConfig:
    def test_config_has_required_attributes(self):
        """Test that Config class has all required attributes."""
        required_attrs = [
            'AZURE_OPENAI_ENDPOINT',
            'AZURE_OPENAI_API_KEY',
            'AZURE_OPENAI_CHAT_DEPLOYMENT',
            'AZURE_SEARCH_ENDPOINT',
            'AZURE_SEARCH_API_KEY',
            'INDEX_NAME',
            'MAX_INPUT_LENGTH',
            'RATE_LIMIT_QUERIES',
            'RATE_LIMIT_WINDOW',
            'SENSITIVE_PATTERNS'
        ]

        for attr in required_attrs:
            assert hasattr(Config, attr), f"Config missing attribute: {attr}"

    def test_config_default_values(self):
        """Test that Config has reasonable default values."""
        assert Config.MAX_INPUT_LENGTH == 1000
        assert Config.RATE_LIMIT_QUERIES == 10
        assert Config.RATE_LIMIT_WINDOW == 60
        assert isinstance(Config.SENSITIVE_PATTERNS, list)
        assert len(Config.SENSITIVE_PATTERNS) == 3  # SSN, Credit Card, Email

    def test_config_sensitive_patterns_valid(self):
        """Test that sensitive patterns are valid regex."""
        import re
        for pattern in Config.SENSITIVE_PATTERNS:
            # Should not raise exception
            re.compile(pattern)

    @patch.dict(os.environ, {
        'AZURE_OPENAI_ENDPOINT': 'https://custom.openai.azure.com/',
        'AZURE_OPENAI_API_KEY': 'custom-key',
        'AZURE_OPENAI_CHAT_DEPLOYMENT': 'custom-deployment',
        'AZURE_SEARCH_ENDPOINT': 'https://custom.search.windows.net',
        'AZURE_SEARCH_API_KEY': 'custom-search-key'
    })
    def test_config_uses_environment_variables(self):
        """Test that Config reads from environment variables."""
        # Need to reload the module to pick up new env vars
        import importlib
        import config
        importlib.reload(config)

        assert config.Config.AZURE_OPENAI_ENDPOINT == 'https://custom.openai.azure.com/'
        assert config.Config.AZURE_OPENAI_API_KEY == 'custom-key'
        assert config.Config.AZURE_OPENAI_CHAT_DEPLOYMENT == 'custom-deployment'
        assert config.Config.AZURE_SEARCH_ENDPOINT == 'https://custom.search.windows.net'
        assert config.Config.AZURE_SEARCH_API_KEY == 'custom-search-key'

    def test_config_fallback_values(self):
        """Test that Config has correct default fallback values."""
        # The defaults are baked into the class definition
        # When env vars are not set, these defaults are used
        assert Config.AZURE_OPENAI_ENDPOINT == "https://testragapp.openai.azure.com/"
        assert Config.AZURE_OPENAI_API_KEY == ""
        assert Config.AZURE_OPENAI_CHAT_DEPLOYMENT == "gpt-4o"
        assert Config.AZURE_SEARCH_ENDPOINT == "https://test-rag-search-2026.search.windows.net"
        assert Config.AZURE_SEARCH_API_KEY == ""

    def test_config_index_name_constant(self):
        """Test that INDEX_NAME is set correctly."""
        assert Config.INDEX_NAME == "pdf-index"

    def test_config_rate_limit_values_reasonable(self):
        """Test that rate limit values are reasonable."""
        assert Config.RATE_LIMIT_QUERIES > 0
        assert Config.RATE_LIMIT_WINDOW > 0
        assert Config.MAX_INPUT_LENGTH > 0

    def test_config_sensitive_patterns_comprehensive(self):
        """Test that sensitive patterns cover common PII."""
        patterns_str = ' '.join(Config.SENSITIVE_PATTERNS)

        # Should contain patterns for common PII
        assert 'email' in patterns_str.lower() or '@' in patterns_str
        assert 'ssn' in patterns_str.lower() or r'\d{3}-\d{2}-\d{4}' in patterns_str
        assert 'credit' in patterns_str.lower() or r'\d{4}' in patterns_str