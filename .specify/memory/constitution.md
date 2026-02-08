<!--
============================================================================
SYNC IMPACT REPORT
============================================================================
Version Change: 1.0.0 → 2.0.0 (MAJOR - Phase III governance additions
  introduce new non-negotiable constraints on data access patterns,
  agent authority boundaries, and stateless backend requirements that
  materially change how all future features MUST be designed)

Modified Principles:
  - IV. Clean Architecture → expanded to include MCP and AI Agent layers
  - VIII. Production Readiness → expanded to include AI chatbot readiness

Added Sections:
  - Phase III: AI & MCP Governance (8 sub-sections)
  - Security Constitution: AI Agent Security Requirements table
  - Security Constitution: Prohibited Actions (AI-specific additions)

Removed Sections: None

Templates Status:
  ✅ plan-template.md - Constitution Check section supports new principles;
     future plans MUST verify MCP-first and stateless backend compliance
  ✅ spec-template.md - Requirements section supports AI/MCP requirements;
     no structural changes needed
  ✅ tasks-template.md - Foundational phase supports MCP infrastructure;
     no structural changes needed
  ✅ phr-template.prompt.md - No constitution-specific changes needed

Follow-up TODOs: None
============================================================================
-->

# Multi-User Todo Web Application Constitution

## Core Principles

### I. Spec-Driven Development (NON-NEGOTIABLE)

Every feature MUST follow the complete spec-driven workflow without exception:

1. **Constitution** - Establishes project principles and constraints
2. **Specification** - Defines requirements, user stories, acceptance criteria
3. **Plan** - Documents technical approach, architecture, dependencies
4. **Task Breakdown** - Decomposes plan into actionable, testable tasks
5. **Claude Code Generation** - Implementation via AI-assisted coding only

**Rationale**: This ensures traceability, reproducibility, and quality gates at every phase. No code exists without a traceable path to requirements.

### II. Security-First Design (NON-NEGOTIABLE)

All system design decisions MUST prioritize security:

- **Zero Trust Between Services**: Backend MUST never trust frontend without JWT verification
- **Zero Trust for AI Agents**: Agents MUST never access data or mutate state without validated user identity and tool-mediated authorization
- **User Isolation**: All data access MUST be user-scoped and verified
- **Stateless Authentication**: Authentication MUST be stateless using JWT tokens
- **Environment-Based Secrets**: All secrets (BETTER_AUTH_SECRET, JWT_SECRET, DATABASE_URL) MUST be stored in environment variables, never hardcoded
- **Tool-Mediated Access Only**: AI agents MUST NOT access the database directly; all data operations MUST flow through authorized MCP tools

**Rationale**: Security vulnerabilities in authentication and data access are the highest-risk attack vectors. Defense in depth prevents cross-user data leakage. AI agents introduce a new trust boundary that MUST be explicitly governed.

### III. JWT Authentication Protocol (NON-NEGOTIABLE)

All API endpoints MUST enforce JWT-based authentication:

- All endpoints require valid JWT token in `Authorization: Bearer <token>` header
- JWT MUST be verified in FastAPI middleware before any request processing
- User ID from decoded token MUST match the user_id in the request URL/context
- All database queries MUST be filtered by authenticated user ID only
- **401 Unauthorized** on missing or invalid token
- **403 Forbidden** on user ID mismatch (token user ≠ requested resource owner)
- Token expiry MUST be enforced; expired tokens are rejected
- AI chat endpoints MUST enforce the same JWT authentication as all other endpoints

**Rationale**: Consistent authentication prevents authorization bypass vulnerabilities and ensures audit trails. AI-powered endpoints are not exempt from authentication requirements.

### IV. Clean Architecture

System design MUST maintain clear separation of concerns:

- **Frontend (Next.js 16+ App Router)**: UI/UX, client-side state, API integration, chat interface
- **Backend (Python FastAPI)**: Business logic, API endpoints, JWT verification, AI agent orchestration
- **MCP Server**: Tool-based interface for all task operations; the sole authority for task mutations
- **AI Agent Layer**: Natural language understanding, intent mapping, tool selection, response generation
- **Database (Neon PostgreSQL)**: Data persistence, schema integrity, user isolation, conversation history
- **ORM (SQLModel)**: Typed models, query safety, migration management

Each layer has explicit responsibilities. Cross-layer coupling MUST be minimized. The AI agent layer MUST NOT bypass the MCP server to access the database directly.

**Rationale**: Separation enables independent testing, deployment, and evolution of each layer. The MCP server acts as a controlled gateway preventing unauthorized data access by AI agents.

### V. API Contract Compliance

All REST APIs MUST follow HTTP semantics and status codes:

- **200 OK**: Successful GET/PUT/PATCH
- **201 Created**: Successful POST creating a resource
- **204 No Content**: Successful DELETE
- **400 Bad Request**: Invalid request body/parameters
- **401 Unauthorized**: Missing or invalid authentication
- **403 Forbidden**: Authenticated but not authorized
- **404 Not Found**: Resource does not exist
- **422 Unprocessable Entity**: Validation failure
- **500 Internal Server Error**: Unexpected server failure

All API behavior MUST be traceable to specifications.

**Rationale**: Consistent API semantics enable reliable frontend integration and debugging.

### VI. Deterministic Builds

All builds MUST be deterministic and reproducible:

- Lock files (package-lock.json, requirements.txt with pinned versions) MUST be committed
- Environment configuration MUST be documented in `.env.example` files
- Database schema MUST be version-controlled via migrations
- All dependencies MUST have explicit versions

**Rationale**: Reproducibility ensures consistent behavior across development, testing, and production environments.

### VII. Typed Data Models

All data models MUST be explicitly typed:

- **Backend**: SQLModel for database entities with Python type hints
- **Frontend**: TypeScript interfaces for API responses and component props
- **API**: Pydantic schemas for request/response validation
- **MCP Tools**: Input and output schemas MUST be explicitly typed

**Rationale**: Type safety catches errors at compile time and improves code maintainability.

### VIII. Production Readiness

The system MUST be designed for production deployment:

- Clean modular project structure (frontend/, backend/, specs/)
- Clear API contracts documented via OpenAPI/Swagger
- Environment-based configuration for all deployment targets
- Architecture supports AI-agent chatbot with MCP tool integration
- Conversation persistence for audit trails and context reconstruction
- Graceful error handling for AI agent failures

**Rationale**: Production-grade practices from the start prevent technical debt accumulation.

## Phase III: AI & MCP Governance

This section establishes non-negotiable rules for the AI chatbot, MCP server architecture, and agent behavior introduced in Phase III. These rules have constitutional authority and override any conflicting guidance in specifications, plans, or tasks.

### 1. Agent Authority (NON-NEGOTIABLE)

AI agents operate under strict authority boundaries:

- AI agents MUST NOT directly access the database for any read or write operation
- All task mutations (create, update, delete, complete, uncomplete) MUST occur exclusively via MCP tools
- Agents MUST follow a reason → select tool → execute → confirm cycle for every action
- Agents MUST NOT assume user intent; ambiguous requests MUST trigger clarification
- Agents MUST NOT perform actions beyond the scope of available MCP tools
- Agent responses MUST be deterministic given the same input and tool results

**Rationale**: Constraining agent authority to tool-mediated operations creates an auditable, controllable boundary that prevents unauthorized data access and unintended mutations.

### 2. MCP-First Design (NON-NEGOTIABLE)

The MCP Server is the sole interface for all task operations:

- All task CRUD operations MUST be exposed as MCP tools
- MCP tools MUST be stateless; no tool may retain state between invocations
- MCP tools MUST persist all state exclusively via the database
- MCP tool definitions MUST include explicit input schemas, output schemas, and error types
- The MCP server MUST validate user identity before executing any tool
- No alternative path (direct API call from agent, raw SQL, in-memory cache) is permitted for task operations by AI agents

**Rationale**: A single, well-defined interface for task operations enables consistent authorization, auditing, and error handling regardless of the calling agent or context.

### 3. Stateless Backend Rule (NON-NEGOTIABLE)

The FastAPI server MUST hold zero in-memory conversation state:

- No conversation context, chat history, or session data may be stored in server memory
- All conversation context MUST be persisted to and reloaded from the database on every request
- Any request MUST be independently reproducible given the same authentication and input parameters
- Server restarts MUST NOT result in loss of conversation context
- Horizontal scaling MUST be possible without shared memory or sticky sessions

**Rationale**: Stateless design enables horizontal scaling, eliminates single-point-of-failure risks, and ensures conversation context survives process restarts and deployments.

### 4. Conversation Persistence (NON-NEGOTIABLE)

All conversations and messages MUST be durably stored:

- Conversations MUST be stored as first-class database entities with user ownership
- Every message (user and assistant) MUST be persisted with timestamp and role
- Agents MUST reconstruct full conversation context from stored history on every request
- Conversation history MUST be user-scoped; no cross-user conversation access is permitted
- Message ordering MUST be preserved and deterministic
- Conversation metadata (creation time, last activity, title) MUST be maintained

**Rationale**: Persistent conversations enable context continuity across sessions, provide audit trails, and support the stateless backend requirement by externalizing all state to the database.

### 5. Natural Language Contract

User intent is processed through a defined interpretation pipeline:

- User input is free-form natural language; no structured command syntax is required
- Agents MUST map user intent to specific MCP tool invocations deterministically
- When intent is ambiguous, agents MUST request clarification rather than assuming
- When multiple valid interpretations exist, agents MUST present options to the user
- Tool selection MUST be traceable: given the same input, the same tool MUST be selected
- Agents MUST confirm destructive actions (delete, bulk update) before execution

**Rationale**: Deterministic intent mapping ensures predictable behavior and prevents accidental data loss from misinterpreted natural language.

### 6. Error Handling Doctrine

All errors MUST be handled gracefully and communicated clearly:

- MCP tool errors MUST be surfaced to the user in polite, actionable language
- Task-not-found errors MUST indicate the specific task and suggest alternatives
- Invalid input errors MUST describe what was wrong and what is expected
- Authentication failures MUST return appropriate HTTP status codes without leaking details
- Agent failures (tool timeout, unexpected response) MUST be caught and reported gracefully
- No error may result in an unhandled exception visible to the end user
- Error messages MUST NOT expose internal system details, stack traces, or database information

**Rationale**: Graceful error handling maintains user trust and prevents information leakage that could aid attackers.

### 7. Security & Identity for AI Operations

User identity MUST be validated before any AI-mediated operation:

- User identity MUST be authenticated via JWT before any MCP tool invocation
- Every MCP tool invocation MUST include the authenticated user's identity
- Tools MUST enforce user-scoped data access; no tool may return or modify another user's data
- Cross-user data access is prohibited under all circumstances, including error conditions
- AI agent prompts and conversation history MUST NOT leak between users
- Rate limiting MUST be applied to AI chat endpoints to prevent abuse

**Rationale**: AI-mediated operations introduce new attack surfaces. Strict identity validation at every tool boundary prevents privilege escalation and data leakage.

### 8. Phase III Non-Negotiables

The following rules have absolute authority and cannot be overridden by any specification, plan, or task:

- **No manual coding outside Claude Code** - All implementation via AI-assisted generation
- **No direct database writes outside MCP tools** - AI agents access data exclusively through MCP tools
- **No state stored in memory between requests** - All state persisted in database
- **Constitution overrides all future specs** - In case of conflict, this constitution governs
- **No cross-user data access** - User isolation is absolute, including in AI conversations
- **No unauthenticated AI operations** - Every chat request requires valid JWT authentication
- **No assumed intent** - Ambiguous user input triggers clarification, never assumption

## Security Constitution

This section contains non-negotiable security requirements that override all other considerations.

### Authentication Requirements

| Requirement | Implementation | Enforcement |
|-------------|----------------|-------------|
| Valid JWT required | All API endpoints including chat | FastAPI middleware |
| Token signature verification | HMAC-SHA256 with shared secret | JWT library |
| Token expiry validation | exp claim checked | JWT library |
| User ID matching | Token user_id = URL user_id | Route handlers |
| Query filtering | WHERE user_id = authenticated_user | SQLModel queries |
| MCP tool user scoping | user_id passed to every tool | MCP server middleware |

### AI Agent Security Requirements

| Requirement | Implementation | Enforcement |
|-------------|----------------|-------------|
| No direct DB access by agents | All queries via MCP tools | Architecture enforcement |
| User-scoped tool results | Tools filter by authenticated user_id | MCP tool implementation |
| Conversation isolation | Conversations filtered by user_id | Database queries |
| Destructive action confirmation | Agent confirms before delete/bulk ops | Agent logic |
| Rate limiting on chat endpoints | Request throttling per user | FastAPI middleware |
| No prompt/history leakage | Conversations are user-private | Database access control |

### Response Codes

| Scenario | HTTP Status | Response |
|----------|-------------|----------|
| No token provided | 401 | `{"detail": "Not authenticated"}` |
| Invalid/expired token | 401 | `{"detail": "Invalid token"}` |
| Token user ≠ resource owner | 403 | `{"detail": "Forbidden"}` |
| Resource not found | 404 | `{"detail": "Not found"}` |
| AI agent error | 500 | `{"detail": "An error occurred processing your request"}` |

### Prohibited Actions

- No storing tokens in localStorage (XSS vulnerability)
- No hardcoding secrets in source code
- No querying data without user_id filter
- No trusting client-provided user IDs without JWT verification
- No logging sensitive token contents
- No direct database access by AI agents (bypassing MCP tools)
- No cross-user conversation or message access
- No storing conversation state in server memory
- No exposing internal error details or stack traces to users
- No AI operations without authenticated user context

## Development Workflow

### Phase Execution (NON-NEGOTIABLE)

1. **No code outside Claude Code output** - All implementation via AI-assisted generation
2. **No skipping phases** - Constitution → Spec → Plan → Tasks → Implement
3. **No unauthenticated access** - Every endpoint enforces JWT (including AI chat)
4. **No cross-user data leakage** - Every query filtered by user_id
5. **No direct DB access by AI agents** - All task operations via MCP tools
6. **No in-memory state** - All conversation context in database

### Quality Gates

Each phase MUST pass quality gates before proceeding:

- **Specification**: All requirements have acceptance criteria
- **Plan**: Architecture decisions documented, dependencies identified, MCP tool interfaces defined (for AI features)
- **Tasks**: Each task is testable, traceable to spec
- **Implementation**: All acceptance criteria verified, MCP tools tested in isolation, agent behavior validated

### Success Criteria

- [ ] Multi-user Todo application works end-to-end
- [ ] Authentication fully enforced on all endpoints (including AI chat)
- [ ] API behavior reproducible from specifications
- [ ] Database persistence verified in Neon PostgreSQL
- [ ] Frontend and backend independently verifiable
- [ ] Phase-wise evolution without breaking prior features
- [ ] AI chatbot correctly interprets and executes task operations via MCP tools
- [ ] Conversations persist across sessions and server restarts
- [ ] No cross-user data leakage in AI conversations
- [ ] Stateless backend verified (no in-memory state dependency)

## Governance

### Amendment Process

1. Proposed amendments MUST be documented with rationale
2. Amendments require explicit approval before implementation
3. All amendments MUST include migration plan for existing features
4. Version number MUST be incremented according to semantic versioning

### Versioning Policy

- **MAJOR**: Backward-incompatible principle changes or removals
- **MINOR**: New principles added or existing guidance materially expanded
- **PATCH**: Clarifications, wording improvements, non-semantic changes

### Compliance Verification

- All PRs/reviews MUST verify compliance with this constitution
- Security principles (II, III) are non-negotiable and cannot be waived
- Phase III governance (AI & MCP) principles are non-negotiable and cannot be waived
- Complexity additions MUST be justified in plan.md
- Constitution supersedes all other development practices

### Runtime Guidance

For day-to-day development guidance, refer to:
- `CLAUDE.md` for agent delegation and technology stack
- `specs/<feature>/plan.md` for feature-specific decisions
- `history/adr/` for architectural decision records

**Version**: 2.0.0 | **Ratified**: 2026-01-15 | **Last Amended**: 2026-02-07
