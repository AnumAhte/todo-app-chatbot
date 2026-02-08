# Implementation Plan: Phase III — Todo AI Chatbot

**Branch**: `003-todo-ai-chatbot` | **Date**: 2026-02-07 | **Spec**: `specs/sp.specify.phase3.todo_ai_chatbot.md`
**Input**: Feature specification from Phase III spec + existing codebase review
**Constitution**: v2.0.0 (Phase III: AI & MCP Governance applies)

## Summary

Add a conversational AI chatbot to the existing multi-user Todo application. Users manage tasks via natural language through an OpenAI ChatKit interface. The backend orchestrates an OpenAI Agents SDK agent that invokes MCP tools for all task operations. The server is fully stateless — all conversation context is persisted in and loaded from the database. Phase I/II infrastructure (Task model, JWT auth, API patterns) is reused without modification except for adding a `description` field to the Task model.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript 5.7+ (frontend)
**Primary Dependencies**:
- Backend: FastAPI, OpenAI Agents SDK (`openai-agents`), MCP SDK (`mcp`), SQLModel, asyncpg
- Frontend: Next.js 15, React 19, OpenAI ChatKit (`@openai/chat-widget`)
**Storage**: Neon Serverless PostgreSQL (existing)
**Testing**: pytest + pytest-asyncio (backend), manual integration testing
**Target Platform**: Web (Linux/Docker server backend, Vercel frontend)
**Project Type**: Web application (frontend + backend)
**Performance Goals**: Chat response under 10 seconds end-to-end (per SC-001)
**Constraints**: Stateless backend (zero in-memory state), bounded context (last 50 messages), MCP-only agent data access
**Scale/Scope**: Single-user concurrent chat, multi-user isolation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Spec-Driven Development | PASS | Constitution → Spec → Plan (this document) → Tasks → Implement |
| II. Security-First Design | PASS | JWT on all chat endpoints, user-scoped MCP tools, no direct agent DB access |
| III. JWT Authentication Protocol | PASS | Chat endpoint enforces same JWT flow as task endpoints via `get_current_user` dependency |
| IV. Clean Architecture | PASS | Layers: ChatKit UI → FastAPI → Agent → MCP Server → Database. Agent cannot bypass MCP. |
| V. API Contract Compliance | PASS | Chat endpoint follows REST semantics (200, 401, 403, 404) |
| VI. Deterministic Builds | PASS | New dependencies pinned in requirements.txt and package.json |
| VII. Typed Data Models | PASS | New Conversation/Message models use SQLModel with type hints; MCP tools have typed schemas |
| VIII. Production Readiness | PASS | Stateless design, conversation persistence, graceful error handling |
| Phase III §1. Agent Authority | PASS | Agent uses MCP tools exclusively; no direct DB access |
| Phase III §2. MCP-First Design | PASS | All 5 task tools exposed via MCP; tools are stateless |
| Phase III §3. Stateless Backend | PASS | All context loaded from DB per request; no in-memory state |
| Phase III §4. Conversation Persistence | PASS | Conversation and Message models stored in PostgreSQL |
| Phase III §5. Natural Language Contract | PASS | Agent maps intent to tools; ambiguity triggers clarification |
| Phase III §6. Error Handling Doctrine | PASS | Tool errors surfaced as friendly messages |
| Phase III §7. Security & Identity | PASS | JWT validated before any tool invocation; user_id scopes all tools |
| Phase III §8. Non-Negotiables | PASS | No direct DB writes by agents, no in-memory state, no assumed intent |

## Existing Architecture Review

### What Exists (Reusable)

**Backend** (`backend/app/`):
- `main.py` — FastAPI app with CORS, lifespan manager, health check
- `config.py` — Settings: DATABASE_URL, JWT_SECRET, BETTER_AUTH_URL, ALLOWED_ORIGINS, CLOCK_SKEW_SECONDS
- `database.py` — Async SQLAlchemy engine with asyncpg, Neon SSL, session factory
- `models/task.py` — Task SQLModel: id (UUID), user_id (str), title (str, max 500), is_completed (bool), created_at, updated_at
- `schemas/task.py` — TaskCreate, TaskUpdate, TaskResponse, TaskListResponse (Pydantic)
- `auth/dependencies.py` — `get_current_user()`: JWKS-based JWT verification, EdDSA algorithm, returns user_id (str)
- `auth/middleware.py` — `verify_user_access()`: compares authenticated vs resource user_id
- `auth/logging.py` — Structured JSON auth event logging
- `routers/tasks.py` — Full CRUD: GET/POST/PUT/DELETE/PATCH at `/api/{user_id}/tasks`

**Frontend** (`frontend/`):
- `lib/auth.ts` / `lib/auth-client.ts` — Better Auth with JWT plugin, signIn/signUp/signOut
- `lib/api.ts` — `fetchWithAuth()` with auto token refresh, retry, session expiration handling
- `lib/types.ts` — Task, TaskCreate, TaskUpdate, TaskListResponse, AuthSession interfaces
- `app/(dashboard)/tasks/page.tsx` — Tasks page with full CRUD UI
- `components/` — AuthForm, TaskForm, TaskList, TaskItem, LogoutButton

### Gaps Identified

| Gap | Impact | Resolution |
|-----|--------|------------|
| Task model lacks `description` field | Spec MCP tools expect `description` parameter | Add optional `description` column to Task model via migration |
| Task model uses `is_completed` not `completed` | MCP tool spec uses `completed` | MCP tools use `is_completed` internally; map to `completed` in tool output |
| No Conversation model | Required for Phase III | Create new SQLModel entity |
| No Message model | Required for Phase III | Create new SQLModel entity |
| No chat API endpoint | Required for Phase III | Create new router at `/api/{user_id}/chat` |
| No conversations listing endpoint | Required per clarification | Create GET `/api/{user_id}/conversations` |
| No MCP server | Required for Phase III | Create MCP server with 5 task tools |
| No AI agent integration | Required for Phase III | Integrate OpenAI Agents SDK with MCP tools |
| No ChatKit UI | Required for Phase III | Add OpenAI ChatKit widget to frontend |
| No OPENAI_API_KEY in config | Required for agent | Add to backend config and .env |

## Project Structure

### Documentation (this feature)

```text
specs/
├── sp.specify.phase3.todo_ai_chatbot.md    # Feature spec
├── sp.plan.phase3.todo_ai_chatbot.md       # This file
└── sp.tasks.phase3.todo_ai_chatbot.md      # Task breakdown (sp.tasks output)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py                    # UPDATE: register chat router
│   ├── config.py                  # UPDATE: add OPENAI_API_KEY
│   ├── database.py                # REUSE: no changes
│   ├── models/
│   │   ├── __init__.py            # UPDATE: export new models
│   │   ├── task.py                # UPDATE: add description field
│   │   ├── conversation.py        # NEW: Conversation SQLModel
│   │   └── message.py             # NEW: Message SQLModel
│   ├── schemas/
│   │   ├── __init__.py            # UPDATE: export new schemas
│   │   ├── task.py                # UPDATE: add description to TaskCreate/TaskUpdate/TaskResponse
│   │   ├── chat.py                # NEW: ChatRequest, ChatResponse schemas
│   │   └── conversation.py        # NEW: ConversationResponse, ConversationListResponse
│   ├── auth/
│   │   ├── dependencies.py        # REUSE: no changes
│   │   ├── middleware.py           # REUSE: no changes
│   │   └── logging.py             # REUSE: no changes
│   ├── routers/
│   │   ├── tasks.py               # REUSE: no changes
│   │   └── chat.py                # NEW: POST /chat + GET /conversations
│   ├── mcp/
│   │   ├── __init__.py            # NEW: MCP package init
│   │   ├── server.py              # NEW: MCP server with tool registration
│   │   └── tools.py               # NEW: 5 MCP tool implementations
│   └── agent/
│       ├── __init__.py            # NEW: Agent package init
│       └── runner.py              # NEW: OpenAI Agent setup and execution
├── requirements.txt               # UPDATE: add openai-agents, mcp dependencies
└── .env.example                   # UPDATE: add OPENAI_API_KEY

frontend/
├── lib/
│   ├── api.ts                     # UPDATE: add chat API functions
│   └── types.ts                   # UPDATE: add chat-related types
├── app/
│   └── (dashboard)/
│       └── chat/
│           └── page.tsx           # NEW: Chat page with ChatKit widget
├── components/
│   └── ChatWidget.tsx             # NEW: ChatKit integration component
└── package.json                   # UPDATE: add @openai/chat-widget
```

**Structure Decision**: Web application pattern (existing). Phase III adds new modules to both backend and frontend while preserving all existing files. The MCP server and agent runner are backend-internal modules, not separate services.

## Architecture Design

### Component Interaction Diagram

```
┌─────────────┐     POST /api/{user_id}/chat      ┌──────────────┐
│  ChatKit UI │ ──────────────────────────────────► │  FastAPI      │
│  (frontend) │ ◄────────────────────────────────── │  chat router  │
└─────────────┘     { response, conversation_id }   └──────┬───────┘
                                                           │
                                                    ┌──────▼───────┐
                                                    │  Agent Runner │
                                                    │  (OpenAI SDK) │
                                                    └──────┬───────┘
                                                           │ MCP tool calls
                                                    ┌──────▼───────┐
                                                    │  MCP Server   │
                                                    │  (in-process) │
                                                    └──────┬───────┘
                                                           │ SQLModel queries
                                                    ┌──────▼───────┐
                                                    │  Neon         │
                                                    │  PostgreSQL   │
                                                    └──────────────┘
```

### MCP Server Architecture

The MCP server runs **in-process** within the FastAPI application using the `mcp` SDK's stdio transport. This avoids the complexity of a separate service while maintaining the constitutional boundary: the AI agent can only call MCP tools, never access the database directly.

**Tool Registration**:
Each tool is registered with the MCP server with typed input/output schemas. The server receives the authenticated `user_id` as context for every tool invocation.

**Tools**:
1. `add_task(user_id, title, description?)` → Task
2. `list_tasks(user_id, status?)` → Task[]
3. `update_task(user_id, task_id, title?, description?)` → Task
4. `complete_task(user_id, task_id, completed?)` → Task
5. `delete_task(user_id, task_id)` → { deleted, id, title }

Each tool performs its database operation through the existing SQLModel/asyncpg infrastructure. Tools map between the spec's field names (`completed`) and the model's field names (`is_completed`).

### Agent Runner Architecture

The agent runner uses the OpenAI Agents SDK to:
1. Create an Agent with a system prompt defining its role as a todo assistant
2. Connect the agent to the MCP server's tools
3. Pass conversation history (last 50 messages) as context
4. Execute the agent's run loop
5. Return the agent's text response

**System Prompt** (defined in runner.py):
The agent is instructed to be a helpful todo assistant that manages tasks via MCP tools. It must confirm actions, ask for clarification on ambiguity, request confirmation before deletes, and handle errors gracefully.

### Chat Router Architecture

The chat router (`routers/chat.py`) implements two endpoints:

**GET /api/{user_id}/conversations**:
1. Validate JWT, verify user access
2. Query conversations WHERE user_id = authenticated_user, ORDER BY updated_at DESC
3. Return conversation list

**POST /api/{user_id}/chat**:
1. Validate JWT, verify user access
2. Resolve conversation (create new or load existing, verify ownership)
3. Load last 50 messages for this conversation from DB
4. Persist user message to DB
5. Run agent with conversation history + MCP tools
6. Persist assistant response to DB
7. Return response + conversation_id

### Data Model Additions

**Conversation**:
```
id: UUID (PK, auto-generated)
user_id: str (indexed, Better Auth string ID)
created_at: datetime (default utcnow)
updated_at: datetime (default utcnow, updated on new message)
```

**Message**:
```
id: UUID (PK, auto-generated)
user_id: str (indexed, Better Auth string ID)
conversation_id: UUID (FK → conversations.id, indexed)
role: str ("user" or "assistant")
content: str (text, not null)
created_at: datetime (default utcnow)
```

**Task (modification)**:
```
+ description: Optional[str] (max 2000 chars, nullable, default None)
```

### Frontend Integration

The frontend adds a new `/chat` page under the dashboard route group. This page embeds the OpenAI ChatKit widget configured to:
- Send messages to `POST /api/{user_id}/chat`
- Include JWT Authorization header
- Display conversation history
- Support creating new conversations and continuing existing ones

The existing `fetchWithAuth` pattern from `lib/api.ts` is reused for the chat API calls, inheriting token refresh, retry, and session expiration handling.

### New Dependencies

**Backend** (add to `requirements.txt`):
```
openai-agents>=0.1.0        # OpenAI Agents SDK
mcp>=1.0.0                  # MCP SDK for tool server
```

**Frontend** (add to `package.json`):
```
"@openai/chat-widget": "^0.1.0"   # OpenAI ChatKit widget
```

**Environment Variables** (add to backend `.env`):
```
OPENAI_API_KEY=sk-...       # Required for OpenAI Agents SDK
```

### API Contracts

#### GET /api/{user_id}/conversations

**Auth**: Bearer JWT (same as existing task endpoints)

**Response 200**:
```json
{
  "conversations": [
    {
      "id": "uuid",
      "created_at": "2026-02-07T10:00:00Z",
      "updated_at": "2026-02-07T11:30:00Z"
    }
  ],
  "count": 1
}
```

**Response 401**: `{"detail": "Could not validate credentials"}`
**Response 403**: `{"detail": "You do not have permission to access this resource"}`

#### POST /api/{user_id}/chat

**Auth**: Bearer JWT (same as existing task endpoints)

**Request**:
```json
{
  "message": "Add a task to buy groceries",
  "conversation_id": "uuid-or-null"
}
```

**Response 200**:
```json
{
  "response": "I've added 'Buy groceries' to your tasks.",
  "conversation_id": "uuid"
}
```

**Response 401**: `{"detail": "Could not validate credentials"}`
**Response 403**: `{"detail": "You do not have permission to access this resource"}`
**Response 404**: `{"detail": "Conversation not found"}` (if conversation_id provided but invalid/other user)

### Error Handling Strategy

| Error Source | Handling | User-Facing Message |
|--------------|----------|---------------------|
| JWT missing/invalid | FastAPI middleware returns 401 | Frontend redirects to login |
| User ID mismatch | `verify_user_access()` returns 403 | "You do not have permission" |
| Conversation not found | Chat router returns 404 | "Conversation not found" |
| MCP tool: task not found | Tool returns error; agent translates | "I couldn't find that task. Would you like to see your current tasks?" |
| MCP tool: validation error | Tool returns error; agent translates | "I couldn't process that. Could you rephrase?" |
| OpenAI API failure | Agent runner catches, returns fallback | "I'm having trouble right now. Please try again in a moment." |
| Database error | Router catches, returns 500 | "An error occurred processing your request" |

### Security Model

All existing security patterns are reused:
- `get_current_user()` dependency extracts user_id from JWT via JWKS
- `verify_user_access()` compares token user_id with path user_id
- Every database query filters by user_id
- MCP tools receive user_id and scope all queries

New security considerations:
- OPENAI_API_KEY stored in environment variables (never hardcoded)
- Agent system prompt does not contain user data or secrets
- Conversation content is user-scoped in DB
- No conversation data crosses user boundaries

## Complexity Tracking

| Item | Justification | Alternative Rejected |
|------|---------------|---------------------|
| MCP server in-process (not separate service) | Simplest deployment; single process handles HTTP + MCP | Separate MCP service adds network complexity, deployment overhead, and latency without benefit at this scale |
| OpenAI Agents SDK (not raw API) | Provides structured agent loop with tool calling, retries, and error handling out of the box | Raw OpenAI API requires manual tool loop implementation, state management, and error handling |
| Adding `description` to Task model | Spec requires MCP tools to support description; aligns with future usability | Leaving description out would make MCP tools inconsistent with spec and limit natural language task creation |

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| OpenAI API latency exceeds 10s target | Degraded UX | Set agent timeout; return graceful timeout message |
| OpenAI API downtime | Chat feature unavailable | Return friendly error; existing task CRUD UI remains functional |
| Conversation history grows large | Memory/cost increase | Bounded to last 50 messages per spec clarification |
| MCP SDK version compatibility | Build failures | Pin specific versions in requirements.txt |
| Task model migration breaks existing data | Data loss | Additive change only (nullable description column); no destructive migration |

## Implementation Order

1. **Database models** — Conversation, Message, Task description field
2. **MCP server + tools** — All 5 tools with DB integration
3. **Agent runner** — OpenAI Agents SDK integration with MCP tools
4. **Chat router** — POST /chat + GET /conversations endpoints
5. **Frontend chat page** — ChatKit widget integration
6. **Integration testing** — End-to-end flow verification

This order ensures each layer builds on the previous one, with the database foundation first and the UI last.
