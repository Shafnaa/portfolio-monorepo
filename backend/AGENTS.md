# Backend AGENTS.md

## Overview

- This directory contains the FastAPI backend for the portfolio application.
- The project requires Python 3.12.
- The FastAPI application is defined in `app/main.py`.
- LangGraph and retrieval/LLM logic is defined in `app/agents/portfolio.py`.

## Application Layout

- `app/main.py`: application assembly, middleware, lifespan, and router registration.
- `app/env.py`: typed environment settings, dotenv loading, validation, and caching.
- `app/dependencies.py`: shared blog service and graph providers.
- `app/routers/`: HTTP handlers, status codes, and chat SSE formatting.
- `app/schemas/`: public API request and response models.
- `app/services/`: blog caching/lookup and chat graph invocation/stream processing.
- `app/integrations/`: external SDK access and data mapping (Notion).
- `app/agents/`: portfolio graph construction and agent logic.
- `app/utils/pagination.py`: pure helpers for collection slicing and page metadata.
- `tests/`: backend unit and HTTP regression tests.

Blog requests flow through router -> service -> Notion integration. Chat requests
flow through router -> service -> agent graph. Keep HTTP response formatting in
routers and shared instance ownership in `dependencies.py`.

## Pagination

- `schemas/pagination.py` defines `PaginationParams` and `PaginatedResponse[T]`.
- Use `utils.pagination.paginate_sequence()` for a complete ordered collection;
  use `build_page()` for already-paginated database results and their matching total.
- `GET /api/v1/blogs?page=1&items_per_page=10` returns `items`, `total`, `page`,
  `items_per_page`, `total_pages`, `has_next`, and `has_previous`. Consumers must
  read `response.items` instead of treating the response as an array.
- Pages start at 1; page size defaults to 10 and is limited to 1–100. Invalid
  parameters return HTTP 422. Out-of-range pages return HTTP 200 with empty items.
- Empty collections have zero total pages and both navigation flags false.
- Blogs sort by `sort_order` ascending (unset values last), then `id` ascending.
- Notion cursor pagination is internal: fetch the complete collection before
  updating the 10-minute cache. Page requests share this cached collection; new
  Notion edits appear after cache expiry or a backend restart.
- The detail endpoint still returns one post; it can look up any cached result.

## Chat History

- Both chat response modes pass the complete request history as LangChain messages
  into the portfolio graph. Clients send the full conversation with each request.
- History must end with a user message containing text. Empty histories, blank or
  image-only final messages, and unsupported tool messages return HTTP 422 before
  streaming starts. Tool-call metadata is not supported by the current API schema.
- The gatekeeper derives `question` from the final user message and uses earlier
  turns to produce a standalone retrieval `query` when needed.
- Saujana receives the system prompt plus the full history, replacing only the
  final message's text with the refined query (or original question). Image blocks
  and message metadata are preserved, and input history is not mutated.
- Persona/background belongs in the system prompt, not a synthetic assistant turn.
- Relevant conversation without a retrieval query can use persona and history;
  attempted retrieval with no results retains the insufficient-context fallback.

## Environment

- Always use the backend virtual environment at `backend/.venv`.
- Run backend commands from the `backend/` directory.
- Activate the environment before running Python, Uvicorn, or dependency commands:

  ```bash
  source .venv/bin/activate
  ```

- Never read, expose, or commit secrets from `.env.local`.
- Use `.env.example` as the reference for required environment variables.

## Dependencies

- Use the existing `.venv` for all development and verification.
- Keep `pyproject.toml` and `requirements.txt` synchronized when changing dependencies.
- Use Python 3.12 for dependency installation and execution.

## Development

- Start the backend directly with:

  ```bash
  source .venv/bin/activate
  uvicorn app.main:app --reload
  ```

- `dev.sh` builds the frontend and starts Uvicorn on port `8080` with reload enabled.
- The application exposes `GET /health` for a basic health check.
- The primary API endpoint is `POST /api/v1/chat/completions`.

## Code Changes

- Keep backend changes scoped to `backend/` unless the task explicitly requires cross-area changes.
- Preserve the FastAPI application entry point: `app.main:app`.
- Treat changes to `app/agents/portfolio.py` as changes to the LLM and LangGraph flow.
- Load configuration through environment variables; do not hardcode credentials, API keys, or database settings.
- Keep environment reads in `app/env.py`. Pass `PortfolioSettings` to `build_graph()`;
  construct the Notion integration with explicit parameters in `dependencies.py`.

## Configuration

`get_settings()` in `app/env.py` returns frozen `Settings`, `NotionSettings`, and
`PortfolioSettings` dataclasses. Configuration precedence is process environment
over `backend/.env.local` over code defaults. The repository-root `.env.local`
is for OpenCode and is not loaded by the backend. No local file is required when
the deployment supplies environment variables.

Settings are cached per process and loaded when `app.main` is imported, before
CORS middleware registration. Restart the backend after configuration changes.
Missing required variables and invalid database ports fail application import
with an error naming the affected variables.

Required variables:

- `NOTION_API_TOKEN`, `NOTION_DATABASE_ID`
- `OPENAI_API_KEY`, `OPENAI_SMALL_MODEL`, `OPENAI_LARGE_MODEL`, `OPENAI_EMBEDDINGS_MODEL`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`

Optional variables:

| Variable | Default / behavior |
| --- | --- |
| `OPENAI_BASE_URL` | Unset: SDK default endpoint |
| `DB_HOST` | `localhost` |
| `DB_PORT` | `5432`; integer from 1 to 65535 |
| `DB_SSLMODE` | Omitted from connection options when unset |
| `DB_CHANNEL_BINDING` | Omitted from connection options when unset |
| `CORS_ALLOW_ORIGIN` | `http://localhost:5173`; semicolon-separated origins |

Database passwords preserve their exact characters and are URL-encoded when
constructing the connection string. Credential fields are excluded from settings
representations. Do not log connection strings.

Tests must mock dotenv loading or use temporary fixture files. Use
`get_settings.cache_clear()` around tests that vary the environment, and provide
fixture settings before importing `app.main`.

## Verification

- Activate `backend/.venv` before verification.
- Run tests with `.venv/bin/python -m unittest discover -s tests -v` after activation.
- Confirm the application imports and starts successfully with Uvicorn.
- Check the health endpoint, for example:

  ```bash
  curl http://localhost:8000/health
  ```

- When relevant, also verify the frontend build performed by `dev.sh`.
