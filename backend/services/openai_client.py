"""
LLM Client Wrapper with LangSmith Observability.

Uses langchain-openai's ChatOpenAI which automatically traces every LLM call
to LangSmith when LANGCHAIN_TRACING_V2=true is set in the environment.
This replaces the custom SQLite-based observability layer with a production-grade
tracing platform — richer insights, zero custom code.
"""

import json
import os
from typing import Any

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from config import settings

# LangSmith reads these from environment — set them so the SDK picks them up
os.environ.setdefault("LANGCHAIN_TRACING_V2", settings.langchain_tracing_v2)
os.environ.setdefault("LANGCHAIN_API_KEY", settings.langchain_api_key)
os.environ.setdefault("LANGCHAIN_PROJECT", settings.langchain_project)
os.environ.setdefault("LANGCHAIN_ENDPOINT", settings.langchain_endpoint)


class LLMClient:
    """
    Wraps the Groq API via LangChain's ChatOpenAI.
    Every call is automatically traced to LangSmith — token usage, latency,
    prompt/response pairs, and errors are all captured without manual logging.
    """

    def __init__(self):
        self.client = (
            ChatOpenAI(
                api_key=settings.xai_api_key,
                base_url=settings.xai_base_url,
                model=settings.xai_model,
            )
            if settings.xai_api_key
            else None
        )
        self.model = settings.xai_model

    def chat(
        self,
        messages: list[dict[str, str]],
        endpoint: str = "unknown",
        prompt_version: str = "v1",
        temperature: float = 0.7,
        response_format: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """
        Send a chat completion request. Same interface as before — callers
        don't need to change. LangSmith tracing happens automatically.
        """
        if not self.client:
            return {
                "content": "API key not configured. Set XAI_API_KEY in .env",
                "usage": None,
                "error": "no_api_key",
            }

        try:
            lc_messages = []
            for m in messages:
                if m["role"] == "system":
                    lc_messages.append(SystemMessage(content=m["content"]))
                else:
                    lc_messages.append(HumanMessage(content=m["content"]))

            kwargs: dict[str, Any] = {"temperature": temperature}
            if response_format:
                kwargs["response_format"] = response_format

            # LangSmith metadata — shows up in the trace dashboard for filtering
            config = {
                "metadata": {
                    "endpoint": endpoint,
                    "prompt_version": prompt_version,
                },
                "run_name": f"{endpoint}:{prompt_version}",
            }

            response = self.client.invoke(lc_messages, config=config, **kwargs)

            usage_metadata = response.usage_metadata or {}

            return {
                "content": response.content,
                "usage": {
                    "prompt_tokens": usage_metadata.get("input_tokens", 0),
                    "completion_tokens": usage_metadata.get("output_tokens", 0),
                    "total_tokens": usage_metadata.get("total_tokens", 0),
                },
                "error": None,
            }

        except Exception as e:
            return {
                "content": None,
                "usage": None,
                "error": str(e),
            }

    def chat_json(
        self,
        messages: list[dict[str, str]],
        endpoint: str = "unknown",
        prompt_version: str = "v1",
        temperature: float = 0.7,
    ) -> dict[str, Any]:
        """
        Same as chat() but forces JSON output and parses it.
        """
        result = self.chat(
            messages=messages,
            endpoint=endpoint,
            prompt_version=prompt_version,
            temperature=temperature,
            response_format={"type": "json_object"},
        )

        if result["content"] and not result["error"]:
            try:
                result["content"] = json.loads(result["content"])
            except json.JSONDecodeError:
                result["error"] = "Failed to parse LLM response as JSON"

        return result


# Singleton — import this everywhere
ai_client = LLMClient()
