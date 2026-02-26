# Property Insight Engine

> An AI-powered real estate decision engine — conversational search, decision summaries, and guided workflows built with FastAPI, xAI Grok, React, Neo4j, and Terraform.

## Architecture

```
[User] → [React + TypeScript (Vite)]
                    ↓
           [FastAPI Backend]
           ↙     ↓        ↘
   /search    /decide    /workflow
      ↓          ↓           ↓
 [Grok LLM + [Grok LLM + [Multi-step
  Prompt       Decision    guided workflow
  Engineering] Framework]  engine]
      ↓                        ↓
 [Neo4j Graph DB]        [Session state]
      ↓
 [LLM Observability Layer — logs every call]
      ↓
 [Docker + GitHub Actions CI + Terraform]
```

## Quick Start

```bash
# 1. Clone and configure
git clone https://github.com/yourusername/property-insight-engine.git
cd property-insight-engine
cp .env.example .env
# Edit .env and add your XAI_API_KEY (free at https://console.x.ai/)

# 2. Run everything with Docker
docker-compose up --build

# 3. Open the app
# Frontend: http://localhost:3000
# Backend API docs: http://localhost:8000/docs
# Neo4j Browser: http://localhost:7474

# 4. Seed the graph database (first run only)
docker-compose exec backend python seed_graph.py
```

### Running Without Docker

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Tech Stack

| Technology | Purpose | Why This Choice |
|-----------|---------|-----------------|
| **FastAPI** | Backend API framework | Async-first, auto-generates OpenAPI docs, Pydantic validation |
| **xAI Grok** | LLM for NLP tasks | Free tier available, fast, OpenAI-compatible API |
| **React + TypeScript** | Frontend SPA | Type safety, component-based, industry standard |
| **Vite** | Build tool | Near-instant HMR, faster than Webpack |
| **Neo4j** | Graph database | Natural fit for relationship-heavy real estate data |
| **SQLite** | Observability storage | Zero-config, file-based, perfect for logging |
| **Docker** | Containerization | One-command setup, consistent environments |
| **GitHub Actions** | CI/CD pipeline | Native GitHub integration, parallel jobs |
| **Terraform** | Infrastructure as Code | Multi-cloud IaC, declarative, widely adopted |

## Features

### 1. Conversational Property Search (`POST /api/v1/search`)

Natural language queries are processed through a two-stage AI pipeline:

```
"3-bed house under $500K in Austin near good schools"
    ↓ (Grok: intent extraction, temp=0.1)
{bedrooms: 3, max_price: 500000, city: "Austin", min_school_rating: 7}
    ↓ (Neo4j: graph query)
[matching properties with schools, amenities, agents]
    ↓ (Grok: conversational summary, temp=0.7)
"I found 4 properties that match..."
```

### 2. Decision Summary (`POST /api/v1/decide`)

Chain-of-thought reasoning for buy vs. rent analysis:

- Step-by-step financial analysis (mortgage, taxes, equity)
- Factor comparison table with "favors buy/rent" indicators
- Confidence score and actionable recommendation
- Important caveats about market uncertainty

### 3. Guided Workflow (`POST /api/v1/workflow/start`, `POST /api/v1/workflow/{id}/next`)

Multi-step home-buying wizard with session state:

- 4-step questionnaire (budget, location, features, timeline)
- AI-generated follow-up acknowledgments
- Personalized action plan synthesized from all answers
- In-memory session management (Redis-ready for production)

### 4. LLM Observability Dashboard (`GET /api/v1/observability/stats`)

Every LLM call is logged with:

- Token usage and latency tracking
- Per-endpoint breakdowns
- Prompt version labels for A/B testing
- Success/failure rates
- Recent call history with error details

### 5. Neo4j Graph Data Model

```
(:Property {name, price, bedrooms, sqft, year_built, description})
    -[:IN]->(:Neighborhood {name, city, walkability, crime_rate})
    -[:HAS]->(:School {name, rating, type})
    -[:NEAR]->(:Amenity {name, type})

(:Property)-[:LISTED_BY]->(:Agent {name, rating, specialization})
(:Buyer)-[:INTERESTED_IN]->(:Property)
(:Buyer)-[:PREFERS]->(:Neighborhood)
```

**Why graph over relational?** Finding "3-bed houses in walkable neighborhoods with good schools near parks" requires traversing multiple relationships. In SQL, this means 4+ JOINs. In Cypher, it reads like English:

```cypher
MATCH (p:Property)-[:IN]->(n:Neighborhood)-[:HAS]->(s:School)
WHERE p.bedrooms >= 3 AND s.rating > 7 AND n.walkability > 75
OPTIONAL MATCH (n)-[:NEAR]->(a:Amenity {type: "park"})
RETURN p, n, s, a
```

### 6. Terraform Infrastructure (Conceptual)

Located in `infra/` — a deployable config covering:

| AWS Service | Maps To | Purpose |
|------------|---------|---------|
| Lambda | `uvicorn main:app` | Serverless backend |
| API Gateway | FastAPI router | HTTP routing + CORS |
| S3 | `npm run build` output | Static file hosting |
| CloudFront | Vite dev server | CDN + HTTPS |
| Secrets Manager | `.env` file | Secure API key storage |

See [`infra/README.md`](infra/README.md) for deployment details.

## API Documentation

Start the backend and visit `http://localhost:8000/docs` for interactive Swagger UI.

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/search` | Conversational property search |
| `POST` | `/api/v1/decide` | Buy vs. rent decision analysis |
| `POST` | `/api/v1/workflow/start` | Start guided workflow |
| `POST` | `/api/v1/workflow/{id}/next` | Submit answer, get next step |
| `GET` | `/api/v1/observability/stats` | LLM metrics dashboard |
| `GET` | `/health` | Health check |

### Example Request

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "3-bed house under $500K in Austin near good schools"}'
```

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Two-call pattern for search** | Separation of concerns: extraction (deterministic) vs. summary (creative) need different temperatures |
| **Prompt versioning** | Labels like `search_v1` enable A/B testing and regression tracking |
| **Mock data fallback** | App runs without Neo4j for easier development and testing |
| **SQLite for observability** | Zero-config, no extra infrastructure. Production would use PostgreSQL or a dedicated platform |
| **In-memory sessions** | Simplest approach for a demo. Production would use Redis for multi-server support |
| **Terraform not deployed** | Demonstrates infrastructure knowledge without incurring costs |

## Project Structure

```
property-insight-engine/
├── README.md
├── docker-compose.yml
├── .github/workflows/ci.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Environment configuration
│   ├── routers/
│   │   ├── search.py            # Conversational search
│   │   ├── decide.py            # Decision summaries
│   │   └── workflow.py          # Guided workflows
│   ├── services/
│   │   ├── openai_client.py     # LLM wrapper (xAI Grok) + observability
│   │   ├── graph_service.py     # Neo4j queries
│   │   └── workflow_engine.py   # Session + step management
│   ├── middleware/
│   │   └── llm_logger.py        # Observability layer
│   ├── prompts/
│   │   ├── search_v1.txt        # Versioned prompts
│   │   ├── decide_v1.txt
│   │   └── workflow_v1.txt
│   ├── seed_graph.py            # Neo4j seed data
│   └── tests/
│       ├── test_search.py
│       └── test_decide.py
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   └── src/
│       ├── App.tsx
│       ├── components/
│       │   ├── SearchChat.tsx
│       │   ├── DecisionView.tsx
│       │   ├── WorkflowWizard.tsx
│       │   └── ObsDashboard.tsx
│       ├── api/client.ts
│       └── types/index.ts
└── infra/
    ├── main.tf              # Terraform resources
    ├── variables.tf         # Configurable values
    ├── outputs.tf           # Deployment outputs
    └── README.md
```

## What I'd Add With More Time

- **LangChain agents** for multi-tool reasoning (search + decide in one query)
- **LangSmith integration** for production-grade LLM tracing
- **Embedding-based semantic search** with Pinecone or Weaviate
- **Redis sessions** for scalable multi-server workflow state
- **WebSocket streaming** for real-time AI response streaming
- **Deploy via the included Terraform config** to AWS
- **End-to-end tests** with Playwright
- **Rate limiting** with SlowAPI middleware
