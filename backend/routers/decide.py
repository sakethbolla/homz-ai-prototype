"""
Decision Summary Endpoint — Buy vs. Rent Analysis.

Teaching: This endpoint showcases chain-of-thought (CoT) prompting.

Normal prompting: "Should I buy or rent?" → model gives a quick answer
Chain-of-thought: "Think step by step..." → model reasons through each factor

Why CoT works better for analytical tasks:
- Forces the model to consider multiple factors
- Produces more nuanced, accurate recommendations
- Makes the reasoning transparent (you can verify each step)
Temperature = 0.3 here (not 0.7) because we want CONSISTENT analytical
output. If you ran this twice with the same input, you'd want similar results.
"""

from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.openai_client import ai_client

router = APIRouter()

DECIDE_PROMPT = (Path(__file__).parent.parent / "prompts" / "decide_v1.txt").read_text()


# --- Request/Response Models ---

class DecideRequest(BaseModel):
    """
    Teaching: Notice how Pydantic handles validation:
    - query is required (...)
    - monthly_budget has a default (None = optional)
    - city has a default (None = optional)
    - timeline has a default (None = optional)

    FastAPI auto-generates docs from these models.
    Try visiting /docs when the app is running.
    """
    query: str = Field(
        ...,
        description="Natural language question about buying vs renting",
        json_schema_extra={"examples": ["Should I buy or rent in Austin with a $3K/month budget?"]},
    )
    monthly_budget: float | None = Field(
        None,
        description="Monthly budget in USD",
    )
    city: str | None = Field(None, description="City for the analysis")
    timeline: str | None = Field(None, description="How long they plan to stay")


class DecisionFactor(BaseModel):
    """One factor in the buy vs rent comparison."""
    name: str
    buy_value: str
    rent_value: str
    favors: str  # "buy", "rent", or "neutral"


class DecideResponse(BaseModel):
    query: str
    recommendation: str
    confidence: float
    factors: list[DecisionFactor]
    reasoning_steps: list[str]
    summary: str
    caveats: list[str]


# --- Endpoint ---

@router.post("/decide", response_model=DecideResponse)
async def decide_buy_or_rent(request: DecideRequest):
    """
    AI-powered buy vs. rent decision analysis.

    Teaching — How this works:
    1. We build a detailed context from the user's input
    2. The system prompt uses chain-of-thought (step-by-step reasoning)
    3. We force JSON output for structured, parseable results
    4. Temperature = 0.3 for consistent, analytical responses

    The chain-of-thought prompt says "Think step by step" and provides
    a framework: analyze buying, analyze renting, compare factors, decide.
    This structure guides the model to be thorough and systematic.
    """

    # Build context with all available info
    context_parts = [f"Question: {request.query}"]
    if request.monthly_budget:
        context_parts.append(f"Monthly budget: ${request.monthly_budget:,.0f}")
    if request.city:
        context_parts.append(f"City: {request.city}")
    if request.timeline:
        context_parts.append(f"Timeline/duration: {request.timeline}")

    user_context = "\n".join(context_parts)

    # Call LLM with chain-of-thought prompt
    result = ai_client.chat_json(
        messages=[
            {"role": "system", "content": DECIDE_PROMPT},
            {"role": "user", "content": user_context},
        ],
        endpoint="/decide",
        prompt_version="decide_v1",
        temperature=0.3,  # Low temp for consistent analytical output
    )

    # Handle errors gracefully
    if result["error"] or not result["content"]:
        return DecideResponse(
            query=request.query,
            recommendation="unable_to_analyze",
            confidence=0.0,
            factors=[],
            reasoning_steps=[],
            summary=f"I couldn't complete the analysis. Error: {result.get('error', 'Unknown')}",
            caveats=["Analysis could not be completed."],
        )

    data = result["content"]

    # Map the AI response to our Pydantic model
    factors = [
        DecisionFactor(
            name=f.get("name", ""),
            buy_value=f.get("buy_value", ""),
            rent_value=f.get("rent_value", ""),
            favors=f.get("favors", "neutral"),
        )
        for f in data.get("factors", [])
    ]

    return DecideResponse(
        query=request.query,
        recommendation=data.get("recommendation", "uncertain"),
        confidence=data.get("confidence", 0.5),
        factors=factors,
        reasoning_steps=data.get("reasoning_steps", []),
        summary=data.get("summary", "Analysis complete."),
        caveats=data.get("caveats", []),
    )
