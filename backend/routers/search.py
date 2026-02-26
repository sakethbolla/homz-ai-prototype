"""
Conversational Property Search Endpoint.

Teaching: This endpoint demonstrates the full AI pipeline:
1. User sends natural language query
2. LLM extracts structured filters (intent extraction)
3. Filters query the Neo4j graph database
4. Results + context go back to the LLM for conversational summary
5. Everything is logged by the observability layer

This is a RAG-like pattern (Retrieval-Augmented Generation):
- Retrieval: Neo4j provides relevant property data
- Augmented: We inject that data into the prompt context
- Generation: The LLM generates a human-friendly response

The key insight: The AI doesn't "know" about properties. It reads
the data we give it and generates a summary. This means the response
is grounded in real data, not hallucinated.
"""

from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.openai_client import ai_client
from services.graph_service import graph_service

router = APIRouter()

# Load the versioned prompt template
SEARCH_PROMPT = (Path(__file__).parent.parent / "prompts" / "search_v1.txt").read_text()


# --- Pydantic Models ---
# Teaching: Pydantic models define the shape of request/response data.
# FastAPI uses them for:
# 1. Automatic validation (reject bad requests with helpful errors)
# 2. Auto-generated API docs (visible at /docs)
# 3. Type hints (your IDE gives autocomplete)

class SearchRequest(BaseModel):
    """
    Teaching: BaseModel fields can have:
    - Type annotations (str, int, etc.) — enforced at runtime
    - Field(...) — adds description (shown in API docs) and constraints
    - Default values — makes the field optional

    Example valid request:
    {"query": "3-bed house under $500K in Austin near good schools"}
    """
    query: str = Field(
        ...,  # ... means required (no default)
        description="Natural language property search query",
        min_length=3,
        max_length=500,
        json_schema_extra={"examples": ["3-bed house under $500K in Austin near good schools"]},
    )


class PropertyResult(BaseModel):
    """A single property from the search results."""
    name: str
    price: int
    bedrooms: int
    sqft: int
    description: str
    neighborhood: str
    city: str
    walkability: int
    schools: list[dict] = []
    amenities: list[dict] = []


class SearchResponse(BaseModel):
    """
    Teaching: Response model ensures consistent API output.
    Even if the AI fails, the response shape is predictable.
    """
    query: str
    extracted_filters: dict
    results: list[dict]
    summary: str
    result_count: int


# --- Endpoint ---

@router.post("/search", response_model=SearchResponse)
async def search_properties(request: SearchRequest):
    """
    Conversational property search.

    Teaching — The flow:
    1. Take user's natural language query
    2. Send to LLM with few-shot prompt → get structured JSON filters
    3. Use those filters to query Neo4j
    4. Send results back to LLM → get conversational summary
    5. Return everything to the frontend

    Why two LLM calls? Separation of concerns:
    - Call 1 (extraction): Deterministic, structured output → low temperature
    - Call 2 (summary): Creative, conversational output → higher temperature
    """

    # --- Step 1: Extract structured filters from natural language ---
    extraction_result = ai_client.chat_json(
        messages=[
            {"role": "system", "content": SEARCH_PROMPT},
            {"role": "user", "content": request.query},
        ],
        endpoint="/search",
        prompt_version="search_v1",
        temperature=0.1,  # Low temp = more deterministic extraction
    )

    # Handle extraction failure gracefully
    if extraction_result["error"]:
        return SearchResponse(
            query=request.query,
            extracted_filters={},
            results=[],
            summary=f"I'm having trouble understanding that query. Could you rephrase? (Error: {extraction_result['error']})",
            result_count=0,
        )

    filters = extraction_result["content"]

    # --- Step 2: Query Neo4j with extracted filters ---
    properties = graph_service.search_properties(
        bedrooms=filters.get("bedrooms"),
        max_price=filters.get("max_price"),
        city=filters.get("city"),
        min_school_rating=filters.get("min_school_rating"),
    )

    # --- Step 3: Generate conversational summary ---
    if properties:
        # Format property data as context for the LLM
        context = "MATCHING PROPERTIES:\n"
        for i, p in enumerate(properties, 1):
            prop = p["property"]
            hood = p["neighborhood"]
            schools = p.get("schools", [])
            context += (
                f"\n{i}. {prop['name']} — ${prop['price']:,}\n"
                f"   {prop['bedrooms']} bed, {prop['sqft']} sqft, built {prop['year_built']}\n"
                f"   Neighborhood: {hood['name']} ({hood['city']}), "
                f"walkability: {hood['walkability']}/100\n"
                f"   {prop['description']}\n"
            )
            if schools:
                school_list = ", ".join(
                    f"{s['name']} (rated {s['rating']}/10)" for s in schools
                )
                context += f"   Schools: {school_list}\n"

        summary_result = ai_client.chat(
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a friendly real estate assistant. The user searched for "
                        "properties and here are the matching results. Summarize them "
                        "conversationally, highlighting the best options and why they "
                        "match the user's needs. Be concise but helpful. Mention specific "
                        "property names, prices, and standout features."
                    ),
                },
                {
                    "role": "user",
                    "content": f"My search: {request.query}\n\n{context}",
                },
            ],
            endpoint="/search",
            prompt_version="search_summary_v1",
            temperature=0.7,  # Higher temp = more natural conversation
        )

        summary = summary_result["content"] or "Here are the matching properties."
    else:
        summary = (
            "I couldn't find any properties matching those criteria. "
            "Try broadening your search — maybe increase the budget or "
            "remove some filters?"
        )

    return SearchResponse(
        query=request.query,
        extracted_filters=filters,
        results=properties,
        summary=summary,
        result_count=len(properties),
    )
