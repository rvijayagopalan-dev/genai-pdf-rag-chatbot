import pytest
import json
import os
import tempfile
from logging_utils import StructuredLogger


class TestStructuredLogger:
    def setup_method(self):
        # Create a temporary file for testing
        self.temp_file = tempfile.NamedTemporaryFile(mode='w+', delete=False)
        self.temp_file.close()
        self.logger = StructuredLogger(self.temp_file.name)

    def teardown_method(self):
        # Clean up temporary file
        if os.path.exists(self.temp_file.name):
            os.unlink(self.temp_file.name)

    def test_log_basic_structure(self):
        """Test that log entries have the correct basic structure."""
        self.logger.log("INFO", "test_event", key="value")

        with open(self.temp_file.name, 'r') as f:
            content = f.read()
            log_entry = json.loads(content.strip())

        assert "timestamp" in log_entry
        assert isinstance(log_entry["timestamp"], (int, float))
        assert log_entry["level"] == "INFO"
        assert log_entry["event"] == "test_event"
        assert log_entry["key"] == "value"

    def test_log_multiple_entries(self):
        """Test logging multiple entries."""
        self.logger.log("INFO", "event1", data="first")
        self.logger.log("WARNING", "event2", data="second")

        with open(self.temp_file.name, 'r') as f:
            lines = f.readlines()

        assert len(lines) == 2

        entry1 = json.loads(lines[0])
        entry2 = json.loads(lines[1])

        assert entry1["event"] == "event1"
        assert entry2["event"] == "event2"

    def test_log_complex_data(self):
        """Test logging complex data structures."""
        complex_data = {
            "user_id": "12345",
            "query": "What is AI?",
            "metadata": {
                "source": "test",
                "version": "1.0"
            },
            "numbers": [1, 2, 3],
            "boolean": True
        }

        self.logger.log("INFO", "complex_test", **complex_data)

        with open(self.temp_file.name, 'r') as f:
            content = f.read()
            log_entry = json.loads(content.strip())

        assert log_entry["user_id"] == "12345"
        assert log_entry["query"] == "What is AI?"
        assert log_entry["metadata"]["source"] == "test"
        assert log_entry["numbers"] == [1, 2, 3]
        assert log_entry["boolean"] is True

    def test_log_timestamps_increasing(self):
        """Test that timestamps are increasing."""
        import time
        time.sleep(0.001)  # Small delay
        self.logger.log("INFO", "first")
        time.sleep(0.001)  # Small delay
        self.logger.log("INFO", "second")

        with open(self.temp_file.name, 'r') as f:
            lines = f.readlines()

        entry1 = json.loads(lines[0])
        entry2 = json.loads(lines[1])

        assert entry2["timestamp"] > entry1["timestamp"]

    def test_log_file_persistence(self):
        """Test that logs persist across logger instances."""
        self.logger.log("INFO", "persistent_test", value="data")

        # Create new logger instance with same file
        new_logger = StructuredLogger(self.temp_file.name)
        new_logger.log("INFO", "second_entry", value="more_data")

        with open(self.temp_file.name, 'r') as f:
            lines = f.readlines()

        assert len(lines) == 2
        entry1 = json.loads(lines[0])
        entry2 = json.loads(lines[1])

        assert entry1["value"] == "data"
        assert entry2["value"] == "more_data"

    def test_log_empty_extra_data(self):
        """Test logging with no extra data."""
        self.logger.log("INFO", "minimal")

        with open(self.temp_file.name, 'r') as f:
            content = f.read()
            log_entry = json.loads(content.strip())

        assert log_entry["level"] == "INFO"
        assert log_entry["event"] == "minimal"
        assert len(log_entry) == 3  # timestamp, level, event

    def test_log_special_characters(self):
        """Test logging with special characters and unicode."""
        special_data = {
            "message": "Hello, 世界! 🌍",
            "special_chars": "!@#$%^&*()",
            "newlines": "line1\nline2",
            "quotes": '"single" and \'double\''
        }

        self.logger.log("INFO", "special_chars_test", **special_data)

        with open(self.temp_file.name, 'r') as f:
            content = f.read()
            log_entry = json.loads(content.strip())

        assert log_entry["message"] == "Hello, 世界! 🌍"
        assert log_entry["special_chars"] == "!@#$%^&*()"
        assert log_entry["newlines"] == "line1\nline2"
        assert log_entry["quotes"] == '"single" and \'double\''

    def test_log_numeric_values(self):
        """Test logging numeric values."""
        numeric_data = {
            "integer": 42,
            "float": 3.14159,
            "zero": 0,
            "negative": -123
        }

        self.logger.log("INFO", "numeric_test", **numeric_data)

        with open(self.temp_file.name, 'r') as f:
            content = f.read()
            log_entry = json.loads(content.strip())

        assert log_entry["integer"] == 42
        assert log_entry["float"] == 3.14159
        assert log_entry["zero"] == 0
        assert log_entry["negative"] == -123