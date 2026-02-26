"""
LLM Observability Layer — logs every LLM call to SQLite.

Teaching: Observability means "can you see what your system is doing?"
In production LLM apps, you NEED to track:
- Token usage and cost
- Latency (how fast are responses?)
- Error rates (is the API failing?)
- Prompt versions (which prompt is performing better?)

This is what tools like LangSmith, Weights & Biases, and Helicone do.
We're building a lightweight version to show why observability matters
for AI apps.

Why SQLite? It's a file-based database — zero setup, no extra Docker container.
In production you'd use PostgreSQL or a dedicated observability platform.
"""

import sqlite3
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter


# --- Data Model ---

@dataclass
class LLMCallLog:
    """
    Teaching: @dataclass auto-generates __init__, __repr__, etc.
    Each field becomes a constructor parameter.

    This is a "data transfer object" — it just holds data, no methods.
    """
    timestamp: str
    endpoint: str           # Which API route triggered this (/search, /decide)
    model: str              # gpt-4o-mini, gpt-4o, etc.
    prompt_tokens: int      # Tokens in the input (you pay for these)
    completion_tokens: int  # Tokens in the output (you pay for these too)
    total_tokens: int       # prompt + completion
    latency_ms: float       # How long the call took in milliseconds
    temperature: float      # The randomness setting used
    prompt_version: str     # "search_v1", "decide_v2" — tracks prompt iterations
    success: bool           # Did the call succeed?
    error: str | None       # Error message if it failed


# --- Logger Class ---

class LLMLogger:
    """
    Stores LLM call logs in SQLite and provides analytics.

    Teaching: This class follows the Repository Pattern —
    it abstracts away the database details. The rest of the app
    just calls logger.log_call() and logger.get_stats() without
    knowing anything about SQL.
    """

    def __init__(self, db_path: str | None = None):
        # Lambda only allows writing to /tmp — detect it automatically
        import os
        if db_path:
            self.db_path = db_path
        elif os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
            self.db_path = "/tmp/llm_logs.db"
        else:
            self.db_path = "llm_logs.db"
        self._init_db()

    def _init_db(self):
        """
        Teaching: CREATE TABLE IF NOT EXISTS is idempotent —
        it only creates the table if it doesn't already exist.
        This means you can run this code multiple times safely.
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS llm_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                model TEXT NOT NULL,
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                latency_ms REAL DEFAULT 0,
                temperature REAL DEFAULT 0.7,
                prompt_version TEXT DEFAULT 'v1',
                success BOOLEAN DEFAULT 1,
                error TEXT
            )
        """)
        conn.commit()
        conn.close()

    def log_call(
        self,
        endpoint: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
        temperature: float,
        prompt_version: str,
        success: bool,
        error: str | None = None,
    ):
        """
        Record a single LLM call.

        Teaching: We use parameterized queries (? placeholders) instead of
        f-strings to prevent SQL injection attacks. NEVER do:
            f"INSERT INTO ... VALUES ('{user_input}')"
        An attacker could put SQL in user_input to drop your tables.
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            """
            INSERT INTO llm_calls
                (timestamp, endpoint, model, prompt_tokens, completion_tokens,
                 total_tokens, latency_ms, temperature, prompt_version, success, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                endpoint,
                model,
                prompt_tokens,
                completion_tokens,
                prompt_tokens + completion_tokens,
                round(latency_ms, 2),
                temperature,
                prompt_version,
                success,
                error,
            ),
        )
        conn.commit()
        conn.close()

    def get_stats(self) -> dict:
        """
        Aggregate statistics across all LLM calls.

        Teaching: SQL aggregate functions (COUNT, AVG, SUM) are computed
        by the database engine — much faster than loading all rows into
        Python and computing manually.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return dicts instead of tuples

        # Overall stats
        row = conn.execute("""
            SELECT
                COUNT(*) as total_calls,
                SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_calls,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_calls,
                ROUND(AVG(latency_ms), 2) as avg_latency_ms,
                SUM(total_tokens) as total_tokens,
                SUM(prompt_tokens) as total_prompt_tokens,
                SUM(completion_tokens) as total_completion_tokens
            FROM llm_calls
        """).fetchone()

        # Per-endpoint breakdown
        endpoint_rows = conn.execute("""
            SELECT
                endpoint,
                COUNT(*) as calls,
                ROUND(AVG(latency_ms), 2) as avg_latency_ms,
                SUM(total_tokens) as tokens_used
            FROM llm_calls
            GROUP BY endpoint
            ORDER BY calls DESC
        """).fetchall()

        # Per-prompt-version breakdown
        version_rows = conn.execute("""
            SELECT
                prompt_version,
                COUNT(*) as calls,
                ROUND(AVG(latency_ms), 2) as avg_latency_ms,
                SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successes
            FROM llm_calls
            GROUP BY prompt_version
            ORDER BY calls DESC
        """).fetchall()

        # Recent calls (last 20)
        recent_rows = conn.execute("""
            SELECT * FROM llm_calls
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

        conn.close()

        # Estimate cost (xAI Grok free tier — $0 for free credits)
        total_prompt = row["total_prompt_tokens"] or 0
        total_completion = row["total_completion_tokens"] or 0
        estimated_cost = 0.0  # Free tier

        return {
            "overview": {
                "total_calls": row["total_calls"],
                "successful_calls": row["successful_calls"],
                "failed_calls": row["failed_calls"],
                "success_rate": (
                    round(row["successful_calls"] / row["total_calls"] * 100, 1)
                    if row["total_calls"] > 0 else 0
                ),
                "avg_latency_ms": row["avg_latency_ms"] or 0,
                "total_tokens": row["total_tokens"] or 0,
                "estimated_cost_usd": round(estimated_cost, 4),
            },
            "by_endpoint": [dict(r) for r in endpoint_rows],
            "by_prompt_version": [dict(r) for r in version_rows],
            "recent_calls": [dict(r) for r in recent_rows],
        }

    def get_recent_calls(self, limit: int = 50) -> list[dict]:
        """Get the most recent LLM calls."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM llm_calls ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


# Singleton logger instance
llm_logger = LLMLogger()

# --- API Endpoints for Observability Dashboard ---

observability_router = APIRouter()


@observability_router.get("/observability/stats")
async def get_observability_stats():
    """
    Teaching: This endpoint powers the React observability dashboard.
    It returns aggregate metrics so the frontend can display:
    - Total calls, success rate, avg latency
    - Token usage and estimated cost
    - Per-endpoint and per-prompt-version breakdowns
    """
    return llm_logger.get_stats()


@observability_router.get("/observability/calls")
async def get_recent_calls(limit: int = 50):
    """Get recent LLM call logs."""
    return llm_logger.get_recent_calls(limit=limit)
