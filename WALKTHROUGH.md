# Property Insight Engine — Interview Walkthrough

> An AI-powered real estate decision platform built for SnapHomz-style use cases:
> conversational search, guided workflows, and intelligent buy/rent analysis.

---

## Quick Demo Setup (2 minutes)

```bash
# Option A: Docker (recommended — runs everything including Neo4j)
cp .env.example .env
# Edit .env → add your XAI_API_KEY (Groq) and LANGCHAIN_API_KEY (LangSmith)
docker-compose up --build

# Seed the graph database (first run only)
docker-compose exec backend python seed_graph.py

# Open: http://localhost:3000 (frontend), http://localhost:8000/docs (API), http://localhost:7474 (Neo4j browser)

# Option B: Without Docker
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

---

## Feature 1: Conversational Property Search

**Endpoint:** `POST /api/v1/search`

### What it does
Users type natural language queries like _"3-bed house under $500K in Austin near good schools"_. The system extracts structured filters using an LLM, queries a Neo4j graph database, then returns properties with an AI-generated conversational summary.

### What problem it solves
Traditional real estate search uses rigid dropdowns (price range, beds, city). Users think in sentences, not filters. This bridges the gap — natural language in, structured results out. In a platform like SnapHomz, this is the entry point of the home-buying journey.

### Why this approach
- **Two-stage LLM pipeline:** Extraction (temp=0.1 for precision) then summarization (temp=0.7 for conversational tone). Different tasks need different LLM temperatures.
- **Graph database:** Properties connect to neighborhoods, schools, amenities, and agents. Finding "houses in walkable areas with great schools near parks" means traversing relationships — a graph query reads like English, whereas SQL would need 4+ JOINs.
- **Versioned prompts:** Prompt templates live in `prompts/search_v1.txt`. This enables A/B testing and iteration tracking.

### Demo steps
1. Open the app → **Search** tab
2. Type: `"3-bed house under $500K in Austin near good schools"`
3. Point out:
   - **Extracted Filters** section — show the structured JSON the LLM produced
   - **AI Summary** — conversational response, not just a list
   - **Property Cards** — school ratings, amenities, walkability scores (all from graph relationships)
4. Try a follow-up: `"Show me rentals downtown"` — note how intent changes to "rent"

### Architecture deep dive
```
User query → FastAPI router (search.py)
  → LLM call #1: extract filters (JSON mode, temp=0.1)
  → Neo4j Cypher query with dynamic WHERE clauses
  → LLM call #2: summarize results (temp=0.7)
  → Response: {query, extracted_filters, results[], summary}
```

### Interview talking points
- "Why not just use embeddings?" — Structured extraction gives us explainability. Users can see AND correct the filters. Embeddings are a black box.
- "Why two LLM calls?" — Separation of concerns. Extraction needs determinism (low temp). Summarization needs creativity (high temp). One prompt can't optimize for both.
- "Why Neo4j over Postgres?" — The data is inherently relational (property → neighborhood → school). Graph queries are declarative and readable. In SQL, this would be deeply nested JOINs.

---

## Feature 2: Buy vs. Rent Decision Engine

**Endpoint:** `POST /api/v1/decide`

### What it does
Users describe their situation (_"Should I buy or rent in Austin with a $3K/month budget for 3-5 years?"_). The engine returns a structured recommendation with confidence score, factor comparison table, step-by-step reasoning, and important caveats.

### What problem it solves
Buy vs. rent is the most consequential financial decision in real estate. Most online calculators are just math — they don't explain *why*. This engine thinks step-by-step, weighs multiple factors, and shows its reasoning. For SnapHomz, this is the "guided advice" phase.

### Why this approach
- **Chain-of-thought (CoT) prompting:** The prompt explicitly instructs the LLM to reason step by step — analyze mortgages, compare to rent, weigh factors, then decide. This produces more reliable outputs than asking for a direct answer.
- **Structured JSON output:** The LLM returns a defined schema with recommendation, confidence, factors[], reasoning_steps[], and caveats[]. This makes the response programmatically usable.
- **Temperature 0.3:** Low enough for analytical consistency, high enough to avoid repetitive outputs.

### Demo steps
1. Click **Decide** tab
2. Enter: `"Should I buy or rent in Austin?"` + Budget: `3000` + City: `Austin` + Timeline: `3-5 years`
3. Point out:
   - **Recommendation badge** (BUY/RENT) with confidence bar
   - **Factor Comparison table** — each row shows buy value vs. rent value and which it favors
   - **Chain-of-Thought Reasoning** — numbered steps showing how the LLM reasoned
   - **Caveats** — the system always includes disclaimers about market uncertainty

### Architecture deep dive
```
User input → FastAPI router (decide.py)
  → Build context string (budget, city, timeline)
  → LLM call: CoT analysis (JSON mode, temp=0.3)
  → Parse into DecideResponse model
  → Response: {recommendation, confidence, factors[], reasoning_steps[], summary, caveats[]}
```

### Interview talking points
- "Why chain-of-thought?" — Without CoT, LLMs jump to conclusions. CoT forces step-by-step analysis, which produces more nuanced and accurate recommendations. Research shows CoT significantly improves reasoning accuracy.
- "How do you ensure quality?" — Structured JSON output with Pydantic validation, low temperature for consistency, caveats always included to set proper expectations.
- "What about real market data?" — The current version uses LLM knowledge. In production (SnapHomz), you'd integrate Zillow/Redfin APIs for real-time data and feed it into the prompt.

---

## Feature 3: Guided Home-Buying Workflow

**Endpoints:** `POST /api/v1/workflow/start`, `POST /api/v1/workflow/{id}/next`

### What it does
A 4-step questionnaire (budget → location → must-haves → timeline) that collects user preferences and generates a personalized home-buying action plan. Each step has AI-generated follow-up acknowledgments for a conversational feel.

### What problem it solves
Buying a home is overwhelming — most first-time buyers don't know where to start. This workflow breaks it into digestible steps and produces a concrete action plan. For SnapHomz, this IS the core product — an end-to-end guided experience from first search to final signature.

### Why this approach
- **Session-based state machine:** Each workflow has a unique session_id. State transitions: idle → started → in_progress → completed. This keeps the backend stateless per-request while maintaining progress.
- **AI follow-ups:** After each answer, the LLM generates a brief acknowledgment (temp=0.7) to make it feel like a conversation, not a form.
- **Final synthesis:** All 4 answers are compiled into context and sent to the LLM (temp=0.5) to generate a personalized action plan — not just generic advice.

### Demo steps
1. Click **Workflow** tab
2. Click "Start Workflow"
3. Answer each question (use the example pills or type custom answers):
   - Budget: `"$300-400K, $3K/month max"`
   - Location: `"Austin area, good schools"`
   - Must-haves: `"3 bedrooms, garage, updated kitchen"`
   - Timeline: `"6-12 months"`
4. Point out:
   - **Progress bar** advancing with each step
   - **AI follow-ups** (green italic text) after each answer
   - **Personalized Action Plan** at the end — specific steps based on YOUR answers

### Architecture deep dive
```
POST /workflow/start
  → WorkflowEngine creates session (in-memory dict)
  → Returns first question + examples

POST /workflow/{id}/next  (×4)
  → Engine records answer, advances step
  → LLM generates follow-up acknowledgment
  → On final step: LLM synthesizes all answers into action plan
  → Returns action_plan[] when status = "completed"
```

### Interview talking points
- "Why not just a form?" — A form is static. This is conversational — AI acknowledges answers and the final plan is personalized, not template-based.
- "How would this scale?" — Current: in-memory dict. Production: Redis for multi-server session state. The WorkflowEngine interface is already abstraction-ready.
- "In the SnapHomz context?" — This is the onboarding funnel. Collect preferences → generate plan → connect to agent → track progress. Each step feeds the next feature.

---

## Feature 4: LangSmith LLM Observability

### What it does
Every LLM call across all features is automatically traced to LangSmith — token usage, latency, full prompt/response pairs, metadata (endpoint, prompt version), and errors.

### Why LangSmith over custom SQLite
The original version used a custom SQLite logger. LangSmith provides:
- **Visual trace explorer** — see the full prompt/response chain for each request
- **Latency and cost dashboards** — no custom aggregation needed
- **Prompt versioning and comparison** — built-in A/B testing
- **Error tracking** — filter failed runs, see exact error messages
- **Zero instrumentation code** — set env vars and LangChain auto-traces

### How to access traces
1. Go to [smith.langchain.com](https://smith.langchain.com)
2. Open the `property-insight-engine` project
3. Each trace shows: endpoint metadata, prompt version, tokens, latency, full I/O

### Interview talking points
- "Why switch from custom observability?" — Build vs. buy. Custom SQLite was fine for a demo but doesn't scale. LangSmith gives production-grade tracing, cost tracking, prompt testing, and team collaboration — for free.
- "How does it integrate?" — `langchain-openai`'s `ChatOpenAI` class wraps the OpenAI SDK. When `LANGCHAIN_TRACING_V2=true`, every `.invoke()` call is automatically traced. Zero manual instrumentation.
- "What would you monitor in production?" — Latency per endpoint, token cost trends, error rates by prompt version, regression detection after prompt updates.

---

## Feature 5: Neo4j Knowledge Graph

### Why graph over relational
Real estate data is relationship-heavy:
```
(Property)-[:IN]->(Neighborhood)-[:HAS]->(School)
(Neighborhood)-[:NEAR]->(Amenity)
(Property)-[:LISTED_BY]->(Agent)
```

Finding "3-bed houses in walkable neighborhoods with good schools near parks":
- **SQL:** 4+ JOINs, deeply nested, hard to read
- **Cypher (Neo4j):** Reads like English:
```cypher
MATCH (p:Property)-[:IN]->(n:Neighborhood)-[:HAS]->(s:School)
WHERE p.bedrooms >= 3 AND s.rating > 7 AND n.walkability > 75
OPTIONAL MATCH (n)-[:NEAR]->(a:Amenity {type: "park"})
RETURN p, n, s, a
```

### Data model
- **10 Properties** with price, bedrooms, sqft, year_built
- **7 Neighborhoods** with walkability scores and crime rates
- **10 Schools** with ratings and types
- **14 Amenities** (parks, restaurants, gyms, transit)
- **4 Agents** with specializations and ratings

### How to explore (Neo4j Browser)
1. Open `http://localhost:7474` (user: neo4j, password: password)
2. Try: `MATCH (n) RETURN n LIMIT 50` — see the full graph visually
3. Try: `MATCH (p:Property)-[:IN]->(n:Neighborhood) RETURN p.name, n.name, p.price ORDER BY p.price`

### Interview talking points
- "When would you NOT use a graph DB?" — Simple tabular data, heavy aggregations, or when relationships are shallow. Neo4j shines when traversal depth matters.
- "How does this map to SnapHomz?" — Properties, neighborhoods, schools, agents are all interconnected. A buyer's preferences create subgraphs of matching options. Graph traversal finds the best fits naturally.

---

## Architecture Overview

```
┌──────────────┐     ┌────────────────────────────┐     ┌──────────────┐
│   React +    │────→│    FastAPI Backend          │────→│   Neo4j      │
│   Tailwind   │     │  /search  /decide  /workflow│     │   Graph DB   │
│   (Vite)     │←────│                             │←────│              │
└──────────────┘     └──────────┬───────────────────┘     └──────────────┘
                                │
                    ┌───────────┴───────────┐
                    │    Groq (LLM API)     │
                    │  llama-3.3-70b        │
                    └───────────┬───────────┘
                                │
                    ┌───────────┴───────────┐
                    │    LangSmith          │
                    │  (auto-tracing)       │
                    └───────────────────────┘
```

### Tech stack rationale
| Choice | Why |
|--------|-----|
| **FastAPI** | Async, auto-OpenAPI docs, Pydantic validation — best Python API framework |
| **Groq** | Free tier, fast inference, OpenAI-compatible API — no vendor lock-in |
| **React + Vite** | Industry standard SPA, near-instant HMR, TypeScript support |
| **Tailwind CSS** | Utility-first, no context switching, matches SnapHomz's modern aesthetic |
| **Neo4j** | Graph queries for relationship-heavy real estate data |
| **LangSmith** | Production-grade LLM observability with zero instrumentation |
| **Docker** | One-command local setup, consistent environments |
| **Terraform** | Declarative AWS infra (Lambda, API Gateway, S3, CloudFront) |

---

## Design Decisions

| Decision | Rationale | Alternative Considered |
|----------|-----------|----------------------|
| Two-call LLM pattern for search | Different tasks need different temperatures | Single large prompt (less control) |
| Chain-of-thought for decisions | Forces step-by-step reasoning, more reliable | Direct answer (less transparent) |
| Versioned prompt files | Track iterations, enable A/B testing | Inline strings (harder to manage) |
| Neo4j over PostgreSQL | Graph traversal for relationship-heavy data | SQL with JOINs (harder to read/scale) |
| LangSmith over custom logging | Production-grade, zero custom code | SQLite (limited, manual aggregation) |
| In-memory sessions | Simple for demo, easy to swap | Redis (overkill for single-server demo) |
| Groq over OpenAI | Free tier, fast, OpenAI-compatible | OpenAI (costs money, same SDK) |
| Sidebar nav over tabs | Better visual hierarchy, room for growth | Tabs (works but feels like a demo) |

---

## SnapHomz Framing

How this project maps to a production real estate platform:

| This Project | SnapHomz Equivalent |
|-------------|-------------------|
| Conversational Search | Property discovery — "Tell us what you want" |
| Buy vs. Rent Decision | Financial guidance — "Should you buy or rent?" |
| Guided Workflow | Buyer onboarding — "Let's build your plan" |
| Neo4j Graph | Knowledge layer — properties, neighborhoods, schools, agents |
| LangSmith Observability | Production monitoring — track costs, latency, quality |
| Action Plan | Personalized buyer timeline — from search to closing |

The system demonstrates the AI backbone that powers an end-to-end guided real estate platform: understand what the user wants (Search), help them decide (Decide), and guide them through the process (Workflow).

---

## Common Interview Questions

**"Why did you build this?"**
Real estate platforms today are search engines — they help you find listings but don't guide decisions. This project demonstrates how LLMs can power a genuinely helpful real estate co-pilot: understand natural language, reason about financial decisions, and guide users step-by-step.

**"How would this scale?"**
- Sessions → Redis
- Neo4j → Neo4j Aura (managed cloud)
- LLM calls → queue + rate limiting (SlowAPI)
- Frontend → CDN (CloudFront, already in Terraform)
- Backend → Lambda (already containerized, Mangum adapter ready)

**"What would you add next?"**
1. Streaming responses (WebSockets) for real-time AI output
2. Embedding-based semantic search alongside structured extraction
3. Real market data integration (Zillow/Redfin APIs)
4. User accounts and saved searches (Supabase auth)
5. Agent matching based on specialization and user preferences

**"How do you test LLM outputs?"**
- Unit tests mock the LLM client and verify response handling
- LangSmith enables evaluation datasets — run prompts against known inputs, compare outputs
- Temperature control ensures consistency (low temp for extraction, higher for summaries)
- Pydantic models validate structure — if the LLM returns malformed JSON, it fails fast

**"Why Groq instead of OpenAI?"**
Free tier with fast inference, OpenAI-compatible API (same SDK, same code), no vendor lock-in. Swap the base URL and API key to switch providers.
