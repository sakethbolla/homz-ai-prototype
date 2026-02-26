"""
Workflow Engine — Manages multi-step guided workflows.

Teaching: This is a STATE MACHINE. At any point, a workflow session has:
- Current step (which question are we on?)
- Collected data (what has the user answered so far?)
- Status (in_progress, completed)

State management approaches (from simplest to most robust):
1. In-memory dict (what we use here) — lost on restart, single server only
2. Redis — fast, shared across servers, auto-expiration
3. Database — persistent, queryable, but slower
4. JWT/signed cookies — stateless, but limited data size

For a demo, in-memory dict is perfect. The README mentions Redis as
a production upgrade, which shows the CTO you understand the tradeoff.

The workflow pattern:
1. POST /workflow/start → creates a session, returns first question
2. POST /workflow/{id}/next → user answers, engine returns next question
3. Repeat until all steps are done → engine generates action plan
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class WorkflowStep:
    """
    Defines one step in the workflow.

    Teaching: Each step has:
    - name: identifier (used as dict key)
    - question: what we ask the user
    - description: context for the AI when generating follow-ups
    - examples: sample answers to help the user
    """
    name: str
    question: str
    description: str
    examples: list[str]


@dataclass
class WorkflowSession:
    """
    Teaching: This holds ALL the state for one user's workflow.

    session_id: unique identifier (UUID — universally unique ID)
    current_step: index into the steps list
    data: dict of {step_name: user_answer} — builds up as they answer
    status: "in_progress" or "completed"
    created_at: when the session started (for cleanup of stale sessions)
    """
    session_id: str
    current_step: int = 0
    data: dict = field(default_factory=dict)
    status: str = "in_progress"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


# Define the home-buying workflow steps
HOME_BUYING_STEPS = [
    WorkflowStep(
        name="budget",
        question="What's your budget range for a home?",
        description="Determine the buyer's budget to narrow down property search",
        examples=["$300-400K", "$500K-$600K", "Up to $450,000"],
    ),
    WorkflowStep(
        name="location",
        question="What city or area are you interested in?",
        description="Identify preferred locations for property search",
        examples=["Austin, TX", "Dallas or Austin", "Anywhere in Central Texas"],
    ),
    WorkflowStep(
        name="must_haves",
        question="What are your must-have features?",
        description="Identify non-negotiable features the property must have",
        examples=[
            "3+ bedrooms, good schools nearby",
            "Garage, big yard, quiet neighborhood",
            "Modern kitchen, walkable area, near transit",
        ],
    ),
    WorkflowStep(
        name="timeline",
        question="What's your timeline for purchasing?",
        description="Understand urgency and planning timeframe",
        examples=["Within 3 months", "6-12 months", "Just exploring for now"],
    ),
]


class WorkflowEngine:
    """
    Manages workflow sessions.

    Teaching — Thread safety note:
    In production with multiple workers (processes), an in-memory dict
    wouldn't work because each process has its own memory. You'd need
    Redis or a database. For a demo with a single uvicorn worker, this is fine.
    """

    def __init__(self):
        # Teaching: This dict maps session_id → WorkflowSession
        # In production, this would be Redis: redis.get(session_id)
        self._sessions: dict[str, WorkflowSession] = {}
        self.steps = HOME_BUYING_STEPS

    def start_session(self) -> tuple[WorkflowSession, WorkflowStep]:
        """
        Create a new workflow session and return the first step.

        Teaching: uuid4() generates a random UUID like
        "550e8400-e29b-41d4-a716-446655440000"
        UUIDs are practically guaranteed unique — collision probability is
        astronomically low (you'd need to generate 2.71 quintillion to have
        a 50% chance of one collision).
        """
        session_id = str(uuid.uuid4())
        session = WorkflowSession(session_id=session_id)
        self._sessions[session_id] = session
        return session, self.steps[0]

    def get_session(self, session_id: str) -> WorkflowSession | None:
        return self._sessions.get(session_id)

    def advance_session(
        self, session_id: str, answer: str
    ) -> tuple[WorkflowSession, WorkflowStep | None]:
        """
        Record the user's answer and advance to the next step.

        Returns (session, next_step) where next_step is None if workflow is complete.

        Teaching: This is the core state machine logic:
        1. Find the session
        2. Save the answer for the current step
        3. Move to the next step
        4. If no more steps, mark as completed
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        if session.status == "completed":
            raise ValueError("Workflow already completed")

        # Save the answer
        current_step = self.steps[session.current_step]
        session.data[current_step.name] = answer

        # Advance
        session.current_step += 1

        if session.current_step >= len(self.steps):
            session.status = "completed"
            return session, None

        return session, self.steps[session.current_step]

    def get_context_summary(self, session: WorkflowSession) -> str:
        """
        Build a summary of all answers so far.
        This gets injected into the AI prompt for context.
        """
        if not session.data:
            return "No previous answers yet."

        lines = []
        for step in self.steps[: session.current_step]:
            answer = session.data.get(step.name, "Not answered")
            lines.append(f"- {step.question} → {answer}")
        return "\n".join(lines)


# Singleton
workflow_engine = WorkflowEngine()
