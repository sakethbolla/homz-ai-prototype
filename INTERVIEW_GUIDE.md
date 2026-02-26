# Property Insight Engine — SnapHomz Interview Guide

---

## PART 1: THE 5-MINUTE LIVE DEMO SCRIPT

Follow this exact sequence. Each step builds on the last.

### Opening (30 seconds)

> "I built an AI-powered real estate decision engine — it lets users search for properties in natural language, get buy-vs-rent analysis with chain-of-thought reasoning, and go through a guided home-buying workflow. It's deployed on AWS with a serverless architecture."

Pull up: **https://d119k2siwl7r4d.cloudfront.net**

---

### Demo 1: Conversational Search (90 seconds)

**What to click:** You're already on the Search tab (default).

**What to type:** `3-bed house under $500K in Austin near good schools`

**What to say while it loads:**

> "This goes through a two-stage AI pipeline. First, the LLM extracts structured filters from natural language — bedrooms, price, city, school rating. Then those filters query a graph database. The results come back, and a second LLM call summarizes them conversationally."

**What to point out when results appear:**

1. **Extracted Filters section** — "See how the AI correctly mapped '$500K' to 500000, and 'good schools' to a minimum rating of 7? That's the structured extraction step."
2. **AI Summary** — "This is the second LLM call. It's not just listing results — it's summarizing which properties best match and why."
3. **Property cards** — "Each property shows schools with ratings and amenities — this data comes from graph relationships. A property is IN a neighborhood, the neighborhood HAS schools and is NEAR amenities."

**Key line to say:**

> "The two LLM calls use different temperatures — 0.1 for extraction because we need precision, 0.7 for the summary because we want it to sound conversational. Different tasks need different LLM configurations."

---

### Demo 2: Buy vs. Rent Decision (90 seconds)

**What to click:** Decide tab in sidebar.

**What to type:**
- Query: `Should I buy or rent in Austin with a $3000/month budget?`
- Budget: `3000`
- City: `Austin`
- Timeline: `3-5 years`

**What to say while it loads:**

> "This endpoint uses chain-of-thought prompting. Instead of asking the LLM for a simple buy-or-rent answer, the prompt instructs it to think step by step — calculate mortgage costs, compare to rent, weigh each factor independently, then synthesize a recommendation."

**What to point out:**

1. **Recommendation badge + confidence score** — "The confidence isn't made up — it's derived from how many factors favor one side."
2. **Factor Comparison table** — "Each row independently analyzes one dimension — monthly cost, equity, flexibility, tax benefits. The 'favors' column shows which option each factor supports."
3. **Chain-of-Thought Reasoning** — "These are the actual reasoning steps. This is what makes CoT powerful — you can audit the thinking process."
4. **Caveats** — "The system always includes disclaimers. This is important for a production real estate app — you never want to give financial advice without caveats."

**Key line:**

> "Chain-of-thought prompting significantly improves reasoning quality. Without it, LLMs tend to jump to conclusions. With it, they consider multiple factors systematically — exactly what a financial advisor would do."

---

### Demo 3: Guided Workflow (90 seconds)

**What to click:** Workflow tab in sidebar.

**What to do:** Click "Start Workflow" and answer all 4 steps:
- Budget: Use the example pill or type `$300-400K range, $3K/month max`
- Location: `Austin area, prefer walkable neighborhoods near good schools`
- Must-haves: `3 bedrooms, updated kitchen, garage`
- Timeline: `Looking to buy in the next 6-12 months`

**What to say:**

> "This is a session-based state machine. Each step collects one piece of the puzzle — budget, location, preferences, timeline. After each answer, the AI generates a follow-up acknowledgment so it feels conversational, not like filling out a form. At the end, all four answers are synthesized into a personalized action plan."

**What to point out:**

1. **Progress bar** — advances with each step
2. **AI follow-ups** (green italic text) — "These aren't canned responses. The LLM acknowledges what you said and adds context."
3. **Action Plan** at the end — "This is generated from ALL your previous answers. It's not a generic template — it references your specific budget, location, and timeline."

**Key line:**

> "In the context of SnapHomz, this IS the core product flow. You're onboarding a buyer — understand their needs, then give them a personalized roadmap from first search to closing. Each step feeds the next."

---

### Wrap-Up: Architecture (30 seconds)

> "Under the hood: React frontend with Tailwind, FastAPI backend running on Lambda, Neo4j graph database for relationship-heavy property data, Groq for LLM inference, LangSmith for observability. The whole thing is containerized with Docker and deployed via Terraform to AWS — CloudFront CDN serves the frontend, API Gateway routes to Lambda."

Point to the **LangSmith Traces** link in the sidebar:

> "Every LLM call is automatically traced to LangSmith — token usage, latency, full prompt/response pairs. Zero custom instrumentation — it hooks into the LangChain SDK automatically."

---

## PART 2: TECHNICAL DEEP DIVES

Use these when they ask follow-up questions.

---

### Why Docker? How did it help here?

**The answer:**

> "Docker solved three problems for me. First, **reproducible environments** — Neo4j, the FastAPI backend, and the React frontend all run with `docker-compose up`, no manual setup. Second, **Lambda deployment** — AWS Lambda supports Docker images directly. I built the backend on the Lambda base image (`public.ecr.aws/lambda/python:3.12`), so the same Dockerfile works for both local development and production. Third, **database isolation** — Neo4j runs in its own container with a named volume for data persistence. I don't need to install Neo4j on my machine."

**If they push deeper:**

> "The docker-compose file has a `depends_on` with `condition: service_healthy`. The backend waits until Neo4j's health check passes before starting — so there's no race condition where the app tries to connect before the database is ready."

**Key detail:** The Dockerfile uses the Lambda base image by default (`CMD ["main.handler"]`), but docker-compose overrides it with `command: uvicorn main:app --reload` for local development. Same image, two use cases.

---

### Why Lambda? How did it help here?

**The answer:**

> "Lambda was the right choice because of the usage pattern. A real estate search app has bursty traffic — someone searches, gets results, maybe runs one more query, then leaves. Lambda scales to zero when nobody's using it, and scales up automatically under load. I'm not paying for idle servers."

> "The backend uses Mangum, which is a Lambda adapter for ASGI apps. FastAPI is an ASGI framework, so Mangum translates Lambda events (JSON payloads from API Gateway) into HTTP requests that FastAPI understands. The same code runs on Lambda in production and with uvicorn locally."

**Trade-offs to mention if asked:**

> "The downside is cold starts — the first request after idle takes 2-3 seconds because Lambda needs to load the Docker image. For a production SnapHomz app with consistent traffic, you'd use Lambda provisioned concurrency or consider ECS Fargate for always-warm containers. But for a demo/early-stage product, Lambda's cost-efficiency is unbeatable."

---

### The Data Question: Mock Data vs Neo4j

**Where the data lives right now:**

> "In production on AWS, the app uses mock data. The mock data is hardcoded in `backend/services/graph_service.py` in the `_get_mock_data()` method — it returns 3 Austin properties with neighborhoods, schools, and amenities. When the backend starts and can't connect to Neo4j, it falls back to this mock data automatically."

**Where the Neo4j seed data is:**

> "The full seed data is in `backend/seed_graph.py`. It creates 7 neighborhoods across Austin and Dallas, 10 schools, 14 amenities, 4 real estate agents, and 10 properties — all connected with graph relationships. Running `docker-compose up` starts Neo4j, then `docker-compose exec backend python seed_graph.py` populates it."

**Why Neo4j isn't running in production:**

> "Neo4j requires a persistent server — it's not serverless. For AWS, the options are Neo4j Aura (managed cloud, $65/month minimum) or running it on EC2. For a demo, that cost didn't make sense. The architecture is designed so swapping from mock data to a live Neo4j is a one-line config change — just set `NEO4J_URI` to point at Neo4j Aura instead of localhost."

**How it would differ with real Neo4j:**

> "With Neo4j running, the search becomes truly dynamic. Right now, mock data always returns the same 3 properties regardless of filters. With Neo4j, the Cypher queries actually filter — `WHERE p.bedrooms >= 3 AND p.price <= 500000 AND s.rating >= 7` returns different results for different queries. The graph traversal also enables things mock data can't — like 'find properties where the agent specializes in first-time buyers AND the neighborhood has parks within walking distance.' That's a 3-hop traversal that's natural in a graph but would be a nightmare in SQL."

**Key detail for interview:**

> "The graph data model is: Property → IN → Neighborhood → HAS → School, Neighborhood → NEAR → Amenity, Property → LISTED_BY → Agent. This models real estate naturally — everything is connected through location. The power shows when you ask complex relationship questions."

---

### Why Groq instead of OpenAI?

> "Three reasons: it's free (important for a demo), it's fast (Groq does LPU inference, significantly lower latency than OpenAI), and it's OpenAI-compatible (same SDK, same API format). There's zero vendor lock-in — I can swap to OpenAI, Anthropic, or any OpenAI-compatible provider by changing one environment variable. The code doesn't change at all."

---

### Why LangSmith for observability?

> "I originally built a custom SQLite-based logging dashboard — every LLM call was logged with tokens, latency, and prompt version. It worked, but LangSmith gives me 10x more for free: visual trace explorer, cost tracking, prompt comparison, error filtering, team collaboration. The migration was minimal — I swapped the `openai` SDK for `langchain-openai`'s `ChatOpenAI`, set three environment variables, and deleted the custom logger. Every call is now auto-traced."

---

### Why FastAPI?

> "FastAPI gives me three things no other Python framework does simultaneously: **automatic API documentation** (Swagger at `/docs`), **Pydantic validation** (requests are validated against type-safe models before my code even runs), and **async support** (LLM calls are I/O-bound, async lets the server handle multiple requests concurrently). Plus, it works perfectly with Mangum for Lambda deployment."

---

### Why Tailwind CSS?

> "Two reasons: **speed** and **consistency**. With Tailwind, styling is co-located with components — I see `bg-orange-500 rounded-xl px-4 py-3` and know exactly what it looks like. No jumping between CSS files. And the design system is enforced by the utility classes — spacing, colors, and typography are consistent across the entire app without any custom CSS variables or themes."

---

### Why a graph database over PostgreSQL?

> "The data model is inherently graph-shaped. A property is IN a neighborhood, the neighborhood HAS schools and is NEAR amenities, the property is LISTED BY an agent. In PostgreSQL, answering 'find 3-bed houses in walkable neighborhoods with good schools near parks' requires 4 JOINs across 5 tables. In Neo4j Cypher, it reads like English:"

```cypher
MATCH (p:Property)-[:IN]->(n:Neighborhood)-[:HAS]->(s:School)
WHERE p.bedrooms >= 3 AND s.rating > 7 AND n.walkability > 75
OPTIONAL MATCH (n)-[:NEAR]->(a:Amenity {type: "park"})
RETURN p, n, s, a
```

> "The performance difference grows with relationship depth. Finding 'properties where the listing agent also listed homes in top-rated school districts' is trivial in a graph — it's just following edges. In SQL, it's a self-join nightmare."

---

### The Two-Call LLM Pattern — Why?

> "The search endpoint makes two separate LLM calls. Call 1 extracts structured filters — it uses temperature 0.1 and JSON response format because we need deterministic, parseable output. Call 2 generates a conversational summary — it uses temperature 0.7 because we want natural language that sounds human."

> "You can't optimize one prompt for both tasks. Extraction needs precision. Summarization needs creativity. Different temperatures, different system prompts, different output formats. This is a common pattern in production AI systems — pipeline stages with different LLM configurations."

---

### Prompt Engineering — What's the strategy?

> "Three techniques used across the app:"

1. **Versioned prompt files** (`prompts/search_v1.txt`, `decide_v1.txt`) — "Prompts live in separate files, not inline strings. Each has a version label. This enables A/B testing and regression tracking via LangSmith."

2. **Few-shot examples** in search extraction — "The prompt includes 3 example input-output pairs. This grounds the LLM — instead of guessing the output format, it follows the pattern."

3. **Chain-of-thought in decide** — "The prompt explicitly says 'think step by step' and breaks the analysis into 4 stages: analyze buying, analyze renting, compare factors, generate recommendation. This forces systematic reasoning."

---

### How would you scale this for production?

> "Five changes for a production SnapHomz:"

1. **Sessions:** In-memory dict → Redis for multi-server workflow state
2. **Database:** Mock data → Neo4j Aura (managed cloud) or real property API (Zillow/Redfin)
3. **LLM calls:** Add a queue with rate limiting (SlowAPI middleware) to handle burst traffic
4. **Cold starts:** Lambda provisioned concurrency, or migrate to ECS Fargate for always-warm containers
5. **Streaming:** Add WebSocket support so LLM responses stream token-by-token instead of waiting for the full response

---

## PART 3: SNAPHOMZ-SPECIFIC FRAMING

### How does this map to what SnapHomz is building?

| This Project | SnapHomz Feature |
|-------------|-----------------|
| Conversational Search | Property discovery — users describe what they want in words |
| Buy vs. Rent Decision | Financial guidance — the "should I?" question every buyer has |
| Guided Workflow | Buyer onboarding — collect preferences, generate a personalized plan |
| Graph Database | Knowledge layer — properties, schools, neighborhoods are all connected |
| LangSmith | Production monitoring — every AI decision is traceable and auditable |
| Action Plan | Personalized timeline — what SnapHomz calls "first search to final signature" |

### What makes this approach unique vs. Zillow/Redfin?

> "Zillow and Redfin are search engines — type filters, get listings. They don't help you DECIDE. This project has three layers that traditional platforms lack:"

1. **Understanding** (Search) — "You say what you want in plain English. The AI interprets, extracts, and queries."
2. **Reasoning** (Decide) — "Not just data, but analysis. Step-by-step reasoning about whether to buy or rent."
3. **Guidance** (Workflow) — "A structured process that turns a confused first-time buyer into someone with a plan."

> "SnapHomz's value proposition is being a co-pilot, not a search engine. This project demonstrates that AI backbone."

---

## PART 4: LIKELY QUESTIONS AND ANSWERS

### "What was the hardest part?"

> "Getting the two-stage search pipeline to work reliably. The extraction LLM sometimes returns filters that don't match the graph schema — like extracting a city name the graph doesn't have. I had to handle graceful degradation: if extraction fails, return an empty result with a helpful message instead of crashing. If the graph returns nothing, the summary explains that instead of showing a blank page. Every failure mode has a user-friendly fallback."

### "What would you do differently?"

> "Three things: First, I'd add streaming responses — right now the user waits 2-3 seconds for the full LLM response. Streaming token-by-token feels much faster. Second, I'd add embedding-based semantic search alongside the structured extraction — some queries are vague ('nice area for families') and don't map well to structured filters. Third, I'd use a proper state management library (Zustand or Redux) on the frontend instead of local component state."

### "How do you handle errors?"

> "Every layer has fallback behavior. LLM fails? Return a friendly error message, not a 500. Neo4j disconnected? Fall back to mock data automatically. JSON parsing fails? The `chat_json()` method catches `JSONDecodeError` and sets an error flag. The frontend shows red error banners for any failed request but never crashes. LangSmith captures every error with full context for debugging."

### "How do you test this?"

> "Backend has pytest tests that mock the LLM client. Tests verify: successful responses have the right shape, error responses are handled gracefully, input validation rejects bad requests. The CI pipeline (GitHub Actions) runs linting + tests on every push. For LLM output quality, LangSmith supports evaluation datasets — you can run prompts against known inputs and compare outputs across prompt versions."

### "Why not use LangChain for the whole pipeline?"

> "LangChain adds complexity I didn't need. The core operations — send messages to an LLM, parse JSON, query a database — are straightforward with raw Python. I only use `langchain-openai` for the LangSmith auto-tracing integration. If I needed LangChain agents (multi-tool reasoning) or complex chains, I'd use it. But for direct API calls with prompt templates, plain Python is simpler and easier to debug."

### "How does the Terraform infrastructure work?"

> "Terraform creates 6 AWS resources: ECR (container registry for the Docker image), Lambda (runs the FastAPI backend via Mangum), API Gateway (HTTP routing to Lambda), S3 (hosts the React static files), CloudFront (CDN that routes `/api/*` to API Gateway and everything else to S3), and Secrets Manager (stores API keys). A single `./deploy.sh` script runs Terraform, builds and pushes the Docker image, uploads the frontend to S3, and invalidates the CloudFront cache."

---

## PART 5: NUMBERS TO REMEMBER

- **3 AI endpoints:** Search (2 LLM calls), Decide (1 call), Workflow (1 call per step + 1 for action plan)
- **7 neighborhoods, 10 schools, 14 amenities, 10 properties** in the seed data
- **4-step workflow:** Budget → Location → Must-haves → Timeline
- **Temperature settings:** 0.1 (extraction), 0.3 (decision), 0.5 (action plan), 0.7 (summaries and follow-ups)
- **Model:** llama-3.3-70b-versatile on Groq (free tier, OpenAI-compatible)
- **AWS resources:** Lambda, API Gateway, S3, CloudFront, ECR, Secrets Manager
- **LangSmith project:** `property-insight-engine`
- **Live URL:** `https://d119k2siwl7r4d.cloudfront.net`
