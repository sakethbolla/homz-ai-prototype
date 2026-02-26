"""
Tests for the Conversational Property Search endpoint.

Teaching: Testing AI-powered endpoints is tricky because:
1. LLM API calls use up free tier credits
2. Responses are non-deterministic (same input → different output)
3. Tests should be fast (not waiting for API calls)

Solution: MOCKING. We replace the real LLM client with a fake one
that returns predetermined responses. This lets us test our code's logic
without actually calling the API.

Key testing concepts:
- unittest.mock.patch — temporarily replaces an object with a fake
- TestClient — FastAPI's test helper (sends fake HTTP requests)
- Assertions — verify the response matches expectations
"""

import json
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient

from main import app

# TestClient simulates HTTP requests without starting a real server
client = TestClient(app)


class TestSearchEndpoint:
    """
    Teaching: We group related tests in a class. Each method tests
    one scenario. Test names should describe WHAT they test.
    """

    @patch("routers.search.ai_client")
    def test_search_returns_results(self, mock_ai):
        """
        Teaching: @patch replaces ai_client in search.py with our mock.
        We control exactly what the mock returns, so our test is deterministic.

        The mock has two calls:
        1. chat_json (filter extraction) — returns structured filters
        2. chat (summary generation) — returns conversational text
        """
        # Mock the filter extraction (first AI call)
        mock_ai.chat_json.return_value = {
            "content": {
                "bedrooms": 3,
                "max_price": 500000,
                "city": "Austin",
                "min_school_rating": 7,
                "priorities": ["school_quality"],
                "intent": "buy",
            },
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            "error": None,
        }

        # Mock the summary generation (second AI call)
        mock_ai.chat.return_value = {
            "content": "I found 3 properties matching your criteria in Austin.",
            "usage": {"prompt_tokens": 200, "completion_tokens": 100, "total_tokens": 300},
            "error": None,
        }

        response = client.post(
            "/api/v1/search",
            json={"query": "3-bed house under $500K in Austin near good schools"},
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "query" in data
        assert "extracted_filters" in data
        assert "results" in data
        assert "summary" in data
        assert "result_count" in data

        # Verify extracted filters
        assert data["extracted_filters"]["bedrooms"] == 3
        assert data["extracted_filters"]["max_price"] == 500000
        assert data["extracted_filters"]["city"] == "Austin"

    @patch("routers.search.ai_client")
    def test_search_handles_ai_error(self, mock_ai):
        """
        Teaching: Always test error cases! What happens if the LLM API is down?
        The app should NOT crash — it should return a helpful error message.
        This is called "graceful degradation."
        """
        mock_ai.chat_json.return_value = {
            "content": None,
            "usage": None,
            "error": "API rate limit exceeded",
        }

        response = client.post(
            "/api/v1/search",
            json={"query": "houses in Austin"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["result_count"] == 0
        assert "rephrase" in data["summary"].lower() or "error" in data["summary"].lower()

    def test_search_validates_empty_query(self):
        """
        Teaching: Pydantic validation should reject queries that are too short.
        FastAPI returns 422 (Unprocessable Entity) for validation errors.
        """
        response = client.post("/api/v1/search", json={"query": ""})
        assert response.status_code == 422

    def test_search_validates_missing_query(self):
        """Missing 'query' field should return 422."""
        response = client.post("/api/v1/search", json={})
        assert response.status_code == 422


class TestHealthEndpoint:
    def test_health_check(self):
        """
        Teaching: Health check should always return 200 and a status.
        It's the simplest endpoint — if this fails, something is very wrong.
        """
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
