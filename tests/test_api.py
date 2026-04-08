# test_api.py - Unit tests for the REST API
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import json
from datetime import datetime, timedelta
import jwt

from api import app, create_access_token, authenticate_user, JWT_SECRET, JWT_ALGORITHM

client = TestClient(app)

class TestAuthentication:
    """Test authentication endpoints and functions."""

    def test_create_access_token(self):
        """Test JWT token creation."""
        data = {"sub": "testuser"}
        token, expires_at = create_access_token(data)

        # Verify token structure
        assert isinstance(token, str)
        assert len(token) > 0

        # Verify expiration
        assert isinstance(expires_at, datetime)
        assert expires_at > datetime.utcnow()

        # Verify token can be decoded
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        assert payload["sub"] == "testuser"
        assert "exp" in payload

    def test_authenticate_user_valid(self):
        """Test valid user authentication."""
        result = authenticate_user("admin", "admin123")
        assert result == "admin"

        result = authenticate_user("user", "user123")
        assert result == "user"

    def test_authenticate_user_invalid(self):
        """Test invalid user authentication."""
        # Wrong password
        result = authenticate_user("admin", "wrongpassword")
        assert result is False

        # Non-existent user
        result = authenticate_user("nonexistent", "password")
        assert result is False

    def test_login_success(self):
        """Test successful login."""
        response = client.post("/auth/login", json={
            "username": "admin",
            "password": "admin123"
        })

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["user_role"] == "admin"

    def test_login_failure(self):
        """Test login failure."""
        # Wrong password
        response = client.post("/auth/login", json={
            "username": "admin",
            "password": "wrongpassword"
        })
        assert response.status_code == 401

        # Non-existent user
        response = client.post("/auth/login", json={
            "username": "nonexistent",
            "password": "password"
        })
        assert response.status_code == 401

class TestAPIEndpoints:
    """Test protected API endpoints."""

    def get_auth_token(self, username="admin"):
        """Helper to get authentication token."""
        data = {"sub": username}
        token, _ = create_access_token(data)
        return token

    def test_query_without_auth(self):
        """Test query endpoint without authentication."""
        response = client.post("/api/v1/query", json={"question": "test"})
        assert response.status_code == 403  # FastAPI returns 403 for missing bearer token

    def test_query_with_auth(self):
        """Test query endpoint with authentication."""
        token = self.get_auth_token()

        with patch('api.get_chatbot') as mock_get_chatbot:
            mock_chatbot = MagicMock()
            mock_chatbot.ask_question.return_value = "Mock answer"
            mock_get_chatbot.return_value = mock_chatbot

            response = client.post(
                "/api/v1/query",
                json={"question": "What is AI?"},
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert "answer" in data
            assert "processing_time" in data
            assert "tokens_used" in data
            assert "sensitive_data_detected" in data
            assert "timestamp" in data

    def test_query_validation_error(self):
        """Test query with invalid input."""
        token = self.get_auth_token()

        # Empty question
        response = client.post(
            "/api/v1/query",
            json={"question": ""},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 422  # Pydantic validation error

        # Too long question
        long_question = "a" * 1001
        response = client.post(
            "/api/v1/query",
            json={"question": long_question},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 422

    def test_metrics_endpoint(self):
        """Test metrics endpoint."""
        token = self.get_auth_token()

        with patch('api.get_chatbot') as mock_get_chatbot:
            mock_chatbot = MagicMock()
            mock_metrics = {
                "total_queries": 100,
                "blocked_queries": 5,
                "sensitive_data_detected": 3,
                "response_time_avg": 1.2,
                "total_tokens_used": 15000,
                "avg_tokens_per_query": 150,
                "injection_attempts_blocked": 2,
                "rate_limit_violations": 1,
                "model_errors": 0,
                "uptime_seconds": 3600.0,
                "block_rate": 0.05,
                "sensitive_detection_rate": 0.03
            }
            mock_chatbot.metrics.get_metrics.return_value = mock_metrics
            mock_get_chatbot.return_value = mock_chatbot

            response = client.get(
                "/api/v1/metrics",
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["total_queries"] == 100
            assert data["blocked_queries"] == 5
            assert data["block_rate"] == 0.05

    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert "uptime_seconds" in data
        assert "timestamp" in data

    def test_logs_endpoint(self):
        """Test logs endpoint."""
        token = self.get_auth_token()

        # Create a temporary log file for testing
        log_data = {
            "timestamp": "2024-01-01T00:00:00Z",
            "level": "INFO",
            "message": "Test log entry",
            "user": "admin"
        }

        with patch('builtins.open', create=True) as mock_open:
            mock_file = MagicMock()
            mock_file.readlines.return_value = [json.dumps(log_data)]
            mock_open.return_value.__enter__.return_value = mock_file

            response = client.get(
                "/api/v1/logs",
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            data = response.json()
            assert "logs" in data
            assert len(data["logs"]) == 1
            assert data["logs"][0]["message"] == "Test log entry"

class TestErrorHandling:
    """Test error handling."""

    def get_auth_token(self, username="admin"):
        """Helper to get authentication token."""
        data = {"sub": username}
        token, _ = create_access_token(data)
        return token

    def test_invalid_token(self):
        """Test invalid JWT token."""
        response = client.post(
            "/api/v1/query",
            json={"question": "test"},
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401

    def test_expired_token(self):
        """Test expired JWT token."""
        # Create expired token
        expired_data = {"sub": "testuser", "exp": datetime.utcnow() - timedelta(hours=1)}
        expired_token = jwt.encode(expired_data, JWT_SECRET, algorithm=JWT_ALGORITHM)

        response = client.post(
            "/api/v1/query",
            json={"question": "test"},
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        assert response.status_code == 401

    def test_query_processing_error(self):
        """Test query processing error."""
        token = self.get_auth_token()

        with patch('api.get_chatbot') as mock_get_chatbot:
            mock_chatbot = MagicMock()
            mock_chatbot.ask_question.side_effect = Exception("Processing error")
            mock_get_chatbot.return_value = mock_chatbot

            response = client.post(
                "/api/v1/query",
                json={"question": "test"},
                headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

class TestSecurity:
    """Test security features."""

    def get_auth_token(self, username="admin"):
        """Helper to get authentication token."""
        data = {"sub": username}
        token, _ = create_access_token(data)
        return token

    def test_sql_injection_attempt(self):
        """Test that SQL injection attempts are handled."""
        token = self.get_auth_token()

        with patch('api.get_chatbot') as mock_get_chatbot:
            mock_chatbot = MagicMock()
            mock_chatbot.ask_question.return_value = "Safe response"
            mock_get_chatbot.return_value = mock_chatbot

            response = client.post(
                "/api/v1/query",
                json={"question": "'; DROP TABLE users; --"},
                headers={"Authorization": f"Bearer {token}"}
            )

            # Should still process (security handled in chatbot logic)
            assert response.status_code == 200

    def test_xss_attempt(self):
        """Test that XSS attempts are handled."""
        token = self.get_auth_token()

        with patch('api.get_chatbot') as mock_get_chatbot:
            mock_chatbot = MagicMock()
            mock_chatbot.ask_question.return_value = "Safe response"
            mock_get_chatbot.return_value = mock_chatbot

            response = client.post(
                "/api/v1/query",
                json={"question": "<script>alert('xss')</script>"},
                headers={"Authorization": f"Bearer {token}"}
            )

            # Should still process (security handled in chatbot logic)
            assert response.status_code == 200

if __name__ == "__main__":
    pytest.main([__file__])