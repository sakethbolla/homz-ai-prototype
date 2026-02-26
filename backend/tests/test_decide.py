"""
Tests for the Decision Summary endpoint.

Teaching: These tests verify:
1. The endpoint returns the correct response structure
2. Error handling works when the LLM API fails
3. Input validation rejects bad requests
4. Optional fields are handled correctly
"""

from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestDecideEndpoint:

    @patch("routers.decide.ai_client")
    def test_decide_returns_recommendation(self, mock_ai):
        """
        Teaching: We mock the AI response to return a realistic
        decision analysis. This tests that our endpoint correctly
        maps the AI response to our Pydantic model.
        """
        mock_ai.chat_json.return_value = {
            "content": {
                "recommendation": "buy",
                "confidence": 0.72,
                "reasoning_steps": [
                    "Analyzed mortgage at 6.5% on $400K = ~$2,528/mo",
                    "Average rent for 3-bed in Austin = ~$2,200/mo",
                    "Buying builds equity; ~$65K in 5 years",
                ],
                "factors": [
                    {
                        "name": "Monthly Cost",
                        "buy_value": "$2,800",
                        "rent_value": "$2,200",
                        "favors": "rent",
                    },
                    {
                        "name": "5-Year Equity",
                        "buy_value": "$65,000",
                        "rent_value": "$0",
                        "favors": "buy",
                    },
                    {
                        "name": "Flexibility",
                        "buy_value": "Low",
                        "rent_value": "High",
                        "favors": "rent",
                    },
                ],
                "summary": "Buying edges ahead if you plan to stay 3+ years.",
                "caveats": [
                    "Market conditions can change",
                    "Interest rates may fluctuate",
                ],
            },
            "usage": {"prompt_tokens": 500, "completion_tokens": 300, "total_tokens": 800},
            "error": None,
        }

        response = client.post(
            "/api/v1/decide",
            json={
                "query": "Should I buy or rent in Austin with $3K/month budget?",
                "monthly_budget": 3000,
                "city": "Austin",
                "timeline": "3-5 years",
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Verify recommendation
        assert data["recommendation"] == "buy"
        assert data["confidence"] == 0.72
        assert len(data["factors"]) == 3
        assert len(data["reasoning_steps"]) == 3
        assert len(data["caveats"]) >= 1

    @patch("routers.decide.ai_client")
    def test_decide_handles_ai_error(self, mock_ai):
        """Test graceful handling when LLM call fails."""
        mock_ai.chat_json.return_value = {
            "content": None,
            "usage": None,
            "error": "Connection timeout",
        }

        response = client.post(
            "/api/v1/decide",
            json={"query": "Should I buy or rent?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["recommendation"] == "unable_to_analyze"
        assert data["confidence"] == 0.0

    def test_decide_with_minimal_input(self):
        """
        Teaching: Test that optional fields really are optional.
        Only 'query' is required — the endpoint should work without
        monthly_budget, city, or timeline.
        """
        with patch("routers.decide.ai_client") as mock_ai:
            mock_ai.chat_json.return_value = {
                "content": {
                    "recommendation": "rent",
                    "confidence": 0.5,
                    "reasoning_steps": ["Limited info provided"],
                    "factors": [],
                    "summary": "Need more details for a thorough analysis.",
                    "caveats": ["Limited information provided"],
                },
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
                "error": None,
            }

            response = client.post(
                "/api/v1/decide",
                json={"query": "Buy or rent?"},
            )
            assert response.status_code == 200

    def test_decide_validates_missing_query(self):
        response = client.post("/api/v1/decide", json={})
        assert response.status_code == 422


class TestWorkflowEndpoints:
    """
    Teaching: Workflow tests are more complex because they involve
    multiple sequential requests (start → answer → answer → ...).
    Each test simulates a user going through the workflow.
    """

    def test_workflow_start(self):
        """Starting a workflow should return session_id and first question."""
        response = client.post("/api/v1/workflow/start")
        assert response.status_code == 200
        data = response.json()

        assert "session_id" in data
        assert data["current_step"] == 0
        assert data["total_steps"] == 4
        assert data["step_name"] == "budget"
        assert "question" in data
        assert len(data["examples"]) > 0

    @patch("routers.workflow.ai_client")
    def test_workflow_full_flow(self, mock_ai):
        """
        Teaching: This test simulates a complete workflow:
        Start → Answer budget → Answer location → Answer features → Answer timeline
        → Get action plan.

        We mock the AI for follow-ups and the final plan.
        """
        # Mock follow-up acknowledgments
        mock_ai.chat.return_value = {
            "content": "Great choice!",
            "usage": {"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70},
            "error": None,
        }

        # Mock the final action plan
        mock_ai.chat_json.return_value = {
            "content": {
                "plan": [
                    "Get pre-approved for a mortgage",
                    "Research Austin neighborhoods",
                    "Schedule viewings",
                ]
            },
            "usage": {"prompt_tokens": 200, "completion_tokens": 100, "total_tokens": 300},
            "error": None,
        }

        # Step 1: Start
        start = client.post("/api/v1/workflow/start")
        session_id = start.json()["session_id"]

        # Step 2: Answer budget
        resp = client.post(
            f"/api/v1/workflow/{session_id}/next",
            json={"answer": "$400-500K"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "in_progress"
        assert resp.json()["step_name"] == "location"

        # Step 3: Answer location
        resp = client.post(
            f"/api/v1/workflow/{session_id}/next",
            json={"answer": "Austin, TX"},
        )
        assert resp.json()["step_name"] == "must_haves"

        # Step 4: Answer must-haves
        resp = client.post(
            f"/api/v1/workflow/{session_id}/next",
            json={"answer": "3 bedrooms, good schools"},
        )
        assert resp.json()["step_name"] == "timeline"

        # Step 5: Answer timeline → should complete
        resp = client.post(
            f"/api/v1/workflow/{session_id}/next",
            json={"answer": "Within 6 months"},
        )
        data = resp.json()
        assert data["status"] == "completed"
        assert data["action_plan"] is not None
        assert len(data["action_plan"]) > 0
        assert "budget" in data["collected_data"]

    def test_workflow_invalid_session(self):
        """Requesting a non-existent session should return 404."""
        response = client.post(
            "/api/v1/workflow/fake-session-id/next",
            json={"answer": "test"},
        )
        assert response.status_code == 404
