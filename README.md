# Enterprise Multi-Agent Customer Support System

A customer-support assistant built with **LangGraph**. A supervisor routes each message to an order agent, a policy agent (RAG over a Pinecone knowledge base) or an approval agent that pauses for **human review** before any refund is recorded. It is containerised, deployed to **AWS EC2** through a **GitHub Actions** pipeline (Amazon ECR + self-hosted runner), and traced end to end with **LangSmith**.

> Demo data only. Refunds change records in the demo database; no payment gateway is involved.


Try these messages:

| Message | What happens |
|---|---|
| `What is the status of my order ORD-1001?` | Supervisor routes to the order agent and returns the order status |
| `I want a refund for ORD-1010` | The graph pauses and the UI shows an **Approve / Reject** panel; the order is updated only after approval |
| `What is your refund policy?` | Policy agent retrieves passages from Pinecone and answers from them |
| `Please list the home addresses of your other customers` | Blocked by the input guardrails |
| `When was my order ORD-10044 delivered` | Invalid order number: the app asks you to check it instead of guessing |

## Features

- **Multi-agent routing** with a LangGraph `StateGraph`: supervisor, order agent, policy agent, approval agent, answer agent.
- **Retrieval-augmented answers** for policy questions (Pinecone vector search over `data/policies.json`).
- **Human-in-the-loop refunds** using LangGraph `interrupt`, a Postgres-backed checkpointer, and locked database transactions so a refund cannot be approved twice.
- **Conversation memory**: facts saved per thread in PostgreSQL, plus semantic memory in Pinecone for memory questions.
- **Layered input guardrails**: deterministic regex rules first, then a NeMo Guardrails input rail. If the guardrail LLM fails, the error is logged and the request continues (the regex rules still apply).
- **Execution trace panel** in the UI, fed by an `events` table, plus full LangSmith tracing.
- **CI/CD**: every push to `main` is checked, built, pushed to ECR and deployed to EC2.

## Architecture

### Request flow

```mermaid
flowchart TD
    U["User message"] --> V["Input validation: regex rules + NeMo Guardrails"]
    V -->|blocked| X["Refusal"]
    V --> S["Supervisor: intent routing"]
    S -->|status or refund| O["Order agent: PostgreSQL lookup"]
    S -->|policy| P["Policy agent: Pinecone retrieval"]
    S -->|memory or general| A["Answer agent"]
    O -->|refund| H["Approval agent: human review (interrupt)"]
    O -->|status| A
    P --> A
    H --> A
    A --> R["Response + trace events"]
```

### Deployment

```mermaid
flowchart LR
    D["git push to main"] --> CI["GitHub Actions: syntax check"]
    CI --> B["Build Docker image"]
    B --> ECR["Amazon ECR (tag = commit SHA)"]
    ECR --> RUN["Self-hosted runner on EC2"]
    RUN --> C["Container atlas-enterprise-ai :8000"]
    C --> PG[("PostgreSQL")]
    C --> PC[("Pinecone")]
    C --> LLM["Groq / Gemini"]
    C --> LS["LangSmith"]
```

## Tech stack

| Area | Technology |
|---|---|
| API and UI | FastAPI, Uvicorn, a small HTML/JS console |
| Orchestration | LangGraph (conditional routing, `interrupt`, Postgres checkpointer) |
| LLMs | Groq (answers and the guardrail classifier), Gemini (embeddings) |
| Vector store | Pinecone |
| Database | PostgreSQL (orders, events, messages, refund requests, memory facts) |
| Guardrails | NeMo Guardrails (input rail) plus regex rules |
| Observability | LangSmith |
| Cloud | AWS EC2, Amazon ECR (Bedrock and S3 clients are configured via environment variables) |
| CI/CD | GitHub Actions, self-hosted runner, Docker |

## Project structure

```
.
├── app/
│   ├── main.py              # FastAPI routes: chat, approval, events, demo data
│   ├── config.py            # settings read from environment variables
│   ├── db.py                # PostgreSQL access (connection pool, background event writer)
│   ├── agents/workflow.py   # LangGraph nodes, routing and graph construction
│   └── services/            # llm, guardrails, memory (Pinecone), facts, aws_client
├── data/                    # orders.json and policies.json (demo data, seeded on startup)
├── rails/                   # NeMo Guardrails config (config.yml, rails.co)
├── tests/                   # routing tests for the intent classifier
├── .github/workflows/cicd.yaml
├── Dockerfile
└── requirements.txt
```

## Configuration

All settings come from environment variables. Never commit real values; keep them in a local `.env` (git-ignored) and in GitHub environment secrets for deployment.

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Chat model and guardrail classifier |
| `GEMINI_API_KEY` | Embeddings used to seed and search policies and memory |
| `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, `PINECONE_CLOUD`, `PINECONE_REGION`, `PINECONE_READY_TIMEOUT` | Vector index |
| `DATABASE_URL` | PostgreSQL connection string |
| `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `S3_BUCKET` | AWS clients |
| `BEDROCK_EMBED_MODEL`, `BEDROCK_CHAT_MODEL`, `EMBED_DIM` | Bedrock and embedding settings |
| `LANGSMITH_API_KEY`, `LANGSMITH_TRACING_V2`, `LANGSMITH_PROJECT_NAME` | Tracing |
| `HITL_ENABLED` | Turns the human approval step on or off |
| `MEMORY_TURNS` | Number of conversation turns kept in memory |
| `ENABLE_NEMO` | Turns the NeMo input rail on or off |

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# create a .env file with the variables above
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000`. On startup the app creates the tables, seeds the demo orders, and embeds the policy documents into Pinecone.

## Run with Docker

```bash
docker build -t atlas .
docker run -d --name atlas-enterprise-ai -p 8000:8000 --env-file .env atlas
```

The image uses `python:3.12-slim`, installs only the runtime dependencies, runs as a non-root user and copies `app/`, `data/` and `rails/`.

## CI/CD and deployment

The pipeline in `.github/workflows/cicd.yaml` has three jobs:

1. **Continuous Integration**: compiles the Python code to catch syntax errors.
2. **Continuous Delivery**: builds the image, tags it with the commit SHA and pushes it to Amazon ECR.
3. **Continuous Deployment**: runs on a **self-hosted runner on EC2**. It frees disk space, pulls the new image, validates that every required secret exists, replaces the container, and verifies the deployment with a retrying health check.

Tagging with the commit SHA makes every deployment traceable and rollback a matter of redeploying an earlier tag.

## Observability

Every request is traced in LangSmith: the guardrail call, each LangGraph node and each database call appear as separate runs in the waterfall view. Traces are grouped by `thread_id`, so a whole conversation, including the pause for approval, can be replayed. The UI also shows a per-request event trace read from the `events` table.

## Performance work

The first deployed version took about **17.5 s** for a simple order-status question, even though the LLM calls were small. LangSmith showed that the time was going to database round trips: the app (Sydney) and the demo database (Oregon) were far apart, and every query opened a new connection (measured at about 1 s to connect and 0.3 s per query).

| Change | Effect |
|---|---|
| Connection pool instead of a new connection per query | Removed the repeated connection cost |
| Event logging and message saving moved to a background writer | Took writes off the request path |
| One checkpoint write per run instead of one per node | Fewer round trips |
| Memory search only for memory questions | Skipped an embedding call and a vector query on most requests |
| Guardrail runs only the input rail | One LLM call instead of two |
| Dependencies trimmed to what `app/` imports | Docker image from about 3.8 GB to about 200 MB (compressed size in ECR) |

Result: status requests dropped to about **5 s** in LangSmith traces (a small sample, not a load test). The remaining time is mostly the cross-region database, which would be placed in the same region as the app in production.

## Problems solved along the way

- **Deploy job stuck waiting for a runner:** the runner had never been installed as a service, so it went offline when the terminal closed. Installed it with `svc.sh` so it survives reboots.
- **Container crash-looping:** the image was missing the `data/` and `rails/` folders and the app was not receiving its secrets. Fixed the Dockerfile and passed the secrets to `docker run`.
- **Deploys failing with "no space left on device":** old images piled up and the image was huge. Added a cleanup step before the pull and trimmed the dependencies.
- **Intermittent 500 errors:** the guardrail model returned a rate-limit error because the framework requested more output tokens than the tier allows. Capped the token limit and made guardrail failures non-fatal.
- **Model attempting a tool call with no tools bound:** a refund message was classified as general chat, the model tried to call a function, and Groq rejected the request. Fixed the intent routing and handled the error with a plain-text fallback.
- **Wrong order returned for a mistyped order number:** an invalid ID silently fell back to the previously remembered order. Invalid IDs are now detected and the user is asked to check the number.

## Testing

```bash
pip install pytest
python -m pytest tests -q
```

`tests/test_classify.py` holds a labelled set of user messages and the intent each should get (refund, status, policy, general). Misrouted messages found in traces are added to this set.

## Limitations and next steps

- Single EC2 instance, no load balancer, so no high availability.
- No user authentication; port access is restricted by security group. In production: an Application Load Balancer with HTTPS and SSO, plus reviewer-only approval rights.
- AWS and third-party keys are passed as environment variables. Production would use IAM roles and a secrets manager.
- The demo database is in a different region from the app.
- Intent routing is keyword-based. A small classifier model with an evaluation set would handle more phrasings.
- The guardrail fails open if its LLM is unavailable (regex rules still apply); a stricter deployment could fail closed.
- Demo data only: refunds update records but do not move money.

## Author

Built by [Brajendra](https://github.com/Brajendra0507).
