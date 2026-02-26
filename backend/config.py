"""
Application configuration using pydantic-settings.

Teaching: pydantic-settings automatically reads from environment variables
or .env files. This is the 12-factor app approach — config comes from the
environment, not hardcoded values.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    All configuration lives here. Values are read from environment variables
    or a .env file. This means:
    - Local dev: reads from .env file
    - Docker: reads from docker-compose environment section
    - Production: reads from environment variables set by Terraform
    """

    # Groq — free, fast LLM inference (OpenAI-compatible API)
    xai_api_key: str = ""
    xai_base_url: str = "https://api.groq.com/openai/v1"
    xai_model: str = "llama-3.3-70b-versatile"  # Free on Groq, fast

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"

    # LangSmith Observability
    langchain_tracing_v2: str = "true"
    langchain_api_key: str = ""
    langchain_project: str = "property-insight-engine"
    langchain_endpoint: str = "https://api.smith.langchain.com"

    # App
    app_name: str = "Property Insight Engine"
    debug: bool = True

    model_config = {
        "env_file": ".env",       # Look for .env file
        "env_file_encoding": "utf-8",
        "case_sensitive": False,   # XAI_API_KEY or xai_api_key both work
    }


# Singleton instance — import this everywhere
settings = Settings()
