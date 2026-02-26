"""
Guided Workflow Endpoints — Multi-step home buying wizard.

Teaching: This demonstrates session-based state management.
HTTP is "stateless" — the server doesn't remember previous requests.
To build a multi-step flow, you need to:
1. Create a session (POST /workflow/start → returns session_id)
2. Include session_id in subsequent requests
3. Server looks up session state on each request

This is the same pattern used by shopping carts, multi-page forms,
and onboarding wizards.

The two endpoints:
- POST /workflow/start — creates session, returns first question
- POST /workflow/{session_id}/next — answers current step, gets next one
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.openai_client import ai_client
from services.workflow_engine import workflow_engine

router = APIRouter()

WORKFLOW_PROMPT = (Path(__file__).parent.parent / "prompts" / "workflow_v1.txt").read_text()


# --- Models ---

class WorkflowStartResponse(BaseModel):
    """Returned when a new workflow session is created."""
    session_id: str
    current_step: int
    total_steps: int
    step_name: str
    question: str
    examples: list[str]


class WorkflowNextRequest(BaseModel):
    """User's answer to the current step."""
    answer: str = Field(
        ...,
        description="User's answer to the current workflow question",
        min_length=1,
    )


class WorkflowNextResponse(BaseModel):
    """Returned after processing an answer."""
    session_id: str
    current_step: int
    total_steps: int
    status: str  # "in_progress" or "completed"
    step_name: str | None = None
    question: str | None = None
    examples: list[str] | None = None
    ai_follow_up: str | None = None
    # Only present when workflow is completed:
    action_plan: list[str] | None = None
    collected_data: dict | None = None


# --- Endpoints ---

@router.post("/workflow/start", response_model=WorkflowStartResponse)
async def start_workflow():
    """
    Start a new home-buying workflow.

    Teaching — What happens:
    1. WorkflowEngine creates a new session with a UUID
    2. Returns the first step's question
    3. Client stores the session_id for subsequent requests

    The session_id is like a ticket number — you show it each time
    to continue where you left off.
    """
    session, first_step = workflow_engine.start_session()

    return WorkflowStartResponse(
        session_id=session.session_id,
        current_step=0,
        total_steps=len(workflow_engine.steps),
        step_name=first_step.name,
        question=first_step.question,
        examples=first_step.examples,
    )


@router.post(
    "/workflow/{session_id}/next",
    response_model=WorkflowNextResponse,
)
async def next_workflow_step(session_id: str, request: WorkflowNextRequest):
    """
    Submit an answer and get the next step (or final action plan).

    Teaching — Path parameters:
    {session_id} in the URL becomes a function parameter.
    FastAPI extracts it automatically. So:
    POST /workflow/abc-123/next → session_id = "abc-123"

    Teaching — HTTP status codes:
    - 200 = success (default)
    - 404 = not found (session doesn't exist)
    - 400 = bad request (workflow already completed)
    - 500 = server error (something broke)

    We use HTTPException to return proper error codes instead of
    just returning {"error": "..."} with a 200 status.
    """
    # Look up the session
    session = workflow_engine.get_session(session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Workflow session '{session_id}' not found",
        )

    if session.status == "completed":
        raise HTTPException(
            status_code=400,
            detail="This workflow has already been completed",
        )

    # Advance to the next step
    try:
        session, next_step = workflow_engine.advance_session(session_id, request.answer)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    total_steps = len(workflow_engine.steps)

    # --- Workflow completed: Generate action plan ---
    if session.status == "completed":
        action_plan = await _generate_action_plan(session)
        return WorkflowNextResponse(
            session_id=session_id,
            current_step=total_steps,
            total_steps=total_steps,
            status="completed",
            action_plan=action_plan,
            collected_data=session.data,
        )

    # --- More steps to go: Return next question ---
    # Optionally generate an AI follow-up to the previous answer
    context = workflow_engine.get_context_summary(session)
    ai_follow_up = await _generate_follow_up(request.answer, context)

    return WorkflowNextResponse(
        session_id=session_id,
        current_step=session.current_step,
        total_steps=total_steps,
        status="in_progress",
        step_name=next_step.name,
        question=next_step.question,
        examples=next_step.examples,
        ai_follow_up=ai_follow_up,
    )


async def _generate_follow_up(answer: str, context: str) -> str | None:
    """
    Generate a brief AI acknowledgment of the user's answer.

    Teaching: This makes the workflow feel conversational, not robotic.
    Instead of just showing the next question, we acknowledge what they said.
    Example: "Great choice! Austin has been seeing strong growth..."
    """
    result = ai_client.chat(
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a friendly real estate assistant in a guided workflow. "
                    "The user just answered a question. Give a brief (1-2 sentence) "
                    "acknowledgment of their answer with a relevant tip or insight. "
                    "Be encouraging and helpful."
                ),
            },
            {
                "role": "user",
                "content": f"Previous context:\n{context}\n\nMy answer: {answer}",
            },
        ],
        endpoint="/workflow/next",
        prompt_version="workflow_followup_v1",
        temperature=0.7,
    )
    return result["content"] if not result["error"] else None


async def _generate_action_plan(session) -> list[str]:
    """
    Generate a personalized action plan from all collected data.

    Teaching: This is the "synthesis" step — combining all the user's
    answers into a cohesive plan. This is where the AI adds real value
    by connecting the dots between budget, location, features, and timeline.
    """
    # Build a summary of everything the user told us
    summary_parts = []
    for step in workflow_engine.steps:
        answer = session.data.get(step.name, "Not provided")
        summary_parts.append(f"{step.question}\nAnswer: {answer}")

    full_summary = "\n\n".join(summary_parts)

    result = ai_client.chat_json(
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a real estate advisor. Based on the user's answers to a "
                    "home-buying questionnaire, create a personalized action plan.\n\n"
                    "Return JSON with a 'plan' key containing a list of 5-7 specific, "
                    "actionable steps. Each step should be a concrete task they can do.\n\n"
                    "Example: {\"plan\": [\"Get pre-approved for a mortgage...\", ...]}\n\n"
                    "Make each step specific to THEIR answers (mention their budget, "
                    "location, features, timeline)."
                ),
            },
            {
                "role": "user",
                "content": f"Here are my answers:\n\n{full_summary}",
            },
        ],
        endpoint="/workflow/plan",
        prompt_version="workflow_plan_v1",
        temperature=0.5,
    )

    if result["error"] or not result["content"]:
        return [
            "Get pre-approved for a mortgage within your budget range",
            "Research neighborhoods that match your criteria",
            "Connect with a local real estate agent",
            "Schedule property viewings",
            "Review and compare your top options",
        ]

    return result["content"].get("plan", [])
