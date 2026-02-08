# Tasks: Phase III — Todo AI Chatbot

**Input**: Design documents from `specs/`
**Prerequisites**: sp.plan.phase3.todo_ai_chatbot.md (required), sp.specify.phase3.todo_ai_chatbot.md (required)

**Tests**: Not explicitly requested in the feature specification. Tests are omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. US1+US2 (both P1) are combined as the MVP since they share all infrastructure.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/app/`
- **Frontend**: `frontend/`

---

## Phase 1: Setup

**Purpose**: Add new dependencies and configuration for Phase III

- [x] T001 Add openai-agents and mcp SDK dependencies to backend/requirements.txt
- [x] T002 [P] Add OPENAI_API_KEY field to Settings class in backend/app/config.py
- [x] T003 [P] Add OPENAI_API_KEY placeholder to backend/.env.example

**Checkpoint**: Dependencies and configuration ready for Phase III development

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database models and Pydantic schemas that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 Add optional description field (max 2000 chars, nullable) to Task model in backend/app/models/task.py
- [x] T005 [P] Add description field to TaskCreate, TaskUpdate, and TaskResponse schemas in backend/app/schemas/task.py
- [x] T006 [P] Create Conversation SQLModel (id UUID PK, user_id str indexed, created_at, updated_at) in backend/app/models/conversation.py
- [x] T007 [P] Create Message SQLModel (id UUID PK, user_id str indexed, conversation_id UUID FK indexed, role str, content str, created_at) in backend/app/models/message.py
- [x] T008 Export Conversation and Message models from backend/app/models/__init__.py
- [x] T009 [P] Create ChatRequest (message str required, conversation_id UUID optional) and ChatResponse (response str, conversation_id UUID) Pydantic schemas in backend/app/schemas/chat.py
- [x] T010 [P] Create ConversationResponse and ConversationListResponse Pydantic schemas in backend/app/schemas/conversation.py
- [x] T011 Export new chat and conversation schemas from backend/app/schemas/__init__.py

**Checkpoint**: Foundation ready — all database models and schemas available for user story implementation

---

## Phase 3: User Stories 1+2 — Task Creation + Listing via Chat (Priority: P1) MVP

**Goal**: Users can create tasks and list tasks via natural language chat. This is the minimum viable product — the full pipeline from ChatKit UI through agent to MCP tools to database and back.

**Independent Test**: Send "Add a task to buy groceries" and verify task is created. Send "Show me my tasks" and verify the list is returned.

### Implementation for User Stories 1+2

#### Backend MCP Layer

- [x] T012 [P] [US1] Create MCP package init file at backend/app/mcp/__init__.py
- [x] T013 [P] [US1] Create agent package init file at backend/app/agent/__init__.py
- [x] T014 [US1] Implement MCP server framework with tool registration and user_id context passing in backend/app/mcp/server.py
- [x] T015 [US1] Implement add_task MCP tool function (user_id, title, description optional; creates task via SQLModel; returns task object with is_completed mapped to completed) in backend/app/mcp/tools.py
- [x] T016 [US2] Implement list_tasks MCP tool function (user_id, status optional filter for completed/pending/all; queries tasks filtered by user_id; returns list with is_completed mapped to completed) in backend/app/mcp/tools.py

#### Backend Agent Layer

- [x] T017 [US1] Implement agent runner with system prompt defining todo assistant role, MCP tool connection, conversation history intake (last 50 messages), agent execution loop, and response extraction in backend/app/agent/runner.py. System prompt must cover: task management, confirmation messaging, clarification on ambiguity, delete confirmation requirement, multi-tool chaining support, edge cases (empty input, off-topic), error handling behavior.

#### Backend Chat Router

- [x] T018 [US1] Create chat router with POST /api/{user_id}/chat endpoint implementing the full stateless conversation flow (JWT auth via get_current_user, verify_user_access, resolve/create conversation, load last 50 messages from DB, persist user message, run agent, persist assistant response, return response + conversation_id) in backend/app/routers/chat.py
- [x] T019 [US2] Add GET /api/{user_id}/conversations endpoint to chat router (JWT auth, verify_user_access, query conversations by user_id ordered by updated_at desc, return ConversationListResponse) in backend/app/routers/chat.py
- [x] T020 [US1] Register chat router in FastAPI app and update app title/version for Phase III in backend/app/main.py

#### Frontend Integration

- [x] T021 [US1] Add ChatRequest, ChatResponse, Conversation, and ConversationListResponse TypeScript interfaces to frontend/lib/types.ts
- [x] T022 [US1] Add sendChatMessage(message, conversationId?) and getConversations() API functions using existing fetchWithAuth pattern in frontend/lib/api.ts
- [x] T023 [US1] Create ChatWidget component with message input, message history display, conversation list sidebar, new conversation button, and conversation selection in frontend/components/ChatWidget.tsx
- [x] T024 [US1] Create chat page that renders ChatWidget under dashboard layout in frontend/app/(dashboard)/chat/page.tsx
- [x] T025 [US1] Add chat navigation link to dashboard header/layout in frontend/app/(dashboard)/layout.tsx

**Checkpoint**: MVP complete — users can create and list tasks via natural language chat. Conversations persist in database. Full pipeline operational.

---

## Phase 4: User Stories 3+4 — Task Completion + Update via Chat (Priority: P2)

**Goal**: Users can mark tasks complete/incomplete and update task titles/descriptions via chat.

**Independent Test**: Send "Mark buy groceries as done" and verify task status changes. Send "Rename buy groceries to buy groceries and snacks" and verify title updates.

### Implementation for User Stories 3+4

- [x] T026 [US3] Implement complete_task MCP tool function (user_id, task_id, completed bool optional defaulting to true; finds task by id and user_id, updates is_completed, returns updated task with field mapping) in backend/app/mcp/tools.py
- [x] T027 [US4] Implement update_task MCP tool function (user_id, task_id, title optional, description optional; finds task by id and user_id, updates provided fields, returns updated task with field mapping) in backend/app/mcp/tools.py

**Checkpoint**: Users can complete and update tasks via chat. Agent handles ambiguous task references by asking for clarification.

---

## Phase 5: User Story 5 — Task Deletion via Chat (Priority: P3)

**Goal**: Users can delete tasks via chat with confirmation before execution.

**Independent Test**: Send "Delete the groceries task", verify agent asks for confirmation, confirm with "Yes", verify task is removed.

### Implementation for User Story 5

- [x] T028 [US5] Implement delete_task MCP tool function (user_id, task_id; finds task by id and user_id, deletes task, returns confirmation with deleted task id and title) in backend/app/mcp/tools.py

**Checkpoint**: All 5 MCP tools complete. Agent requests confirmation before executing deletes via system prompt instructions (established in T017). Multi-tool chaining (US7) inherently supported by OpenAI Agents SDK. Conversation persistence (US6) inherently supported by stateless chat router design (established in T018).

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Error handling, edge cases, and regression verification

- [x] T029 Add comprehensive error handling for OpenAI API failures (timeout, rate limit, downtime) with graceful fallback message in backend/app/routers/chat.py
- [x] T030 [P] Add frontend error handling for chat API failures (network errors, 401 redirect, 500 display) in frontend/components/ChatWidget.tsx
- [x] T031 Verify all Phase I and Phase II features (task CRUD via REST API, authentication, session management) work without regression

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001 for dependencies) — BLOCKS all user stories
- **US1+US2 MVP (Phase 3)**: Depends on Foundational phase completion
- **US3+US4 (Phase 4)**: Depends on Phase 3 (MCP server + agent must exist)
- **US5 (Phase 5)**: Depends on Phase 3 (MCP server + agent must exist). Can run in parallel with Phase 4.
- **Polish (Phase 6)**: Depends on all user stories being complete

### User Story Dependencies

- **US1+US2 (P1)**: Requires full pipeline build — BLOCKS all other stories
- **US3 (P2)**: Requires Phase 3 complete. Independent of US4.
- **US4 (P2)**: Requires Phase 3 complete. Independent of US3.
- **US5 (P3)**: Requires Phase 3 complete. Independent of US3/US4.
- **US6 (P2)**: Built into Phase 3 infrastructure (T018 chat router). No separate tasks needed.
- **US7 (P3)**: Built into Phase 3 infrastructure (T017 agent runner). No separate tasks needed.

### Within Each Phase

- Models before schemas (T004 → T005)
- Schemas before routers (T009/T010 → T018)
- MCP tools before agent runner (T015/T016 → T017)
- Agent runner before chat router (T017 → T018)
- Backend before frontend (T018 → T021)
- Types before API functions (T021 → T022)
- API functions before components (T022 → T023)
- Components before pages (T023 → T024)

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (T002, T003)
- Foundational model creation is parallel (T006, T007)
- Foundational schema creation is parallel (T009, T010)
- MCP and agent package inits are parallel (T012, T013)
- US3 and US4 tool implementations are independent (T026 can run alongside T027 if coordinated for same file)
- US5 (Phase 5) can run in parallel with Phase 4
- Polish frontend (T030) can run in parallel with backend tasks

---

## Parallel Example: Phase 2 Foundational

```bash
# Launch parallel model creation:
Task: "Create Conversation SQLModel in backend/app/models/conversation.py"
Task: "Create Message SQLModel in backend/app/models/message.py"

# Launch parallel schema creation (after models):
Task: "Create ChatRequest/ChatResponse schemas in backend/app/schemas/chat.py"
Task: "Create ConversationResponse/ConversationListResponse schemas in backend/app/schemas/conversation.py"
```

---

## Implementation Strategy

### MVP First (US1+US2 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: US1+US2 (full pipeline: MCP → Agent → Router → Frontend)
4. **STOP and VALIDATE**: Test task creation and listing via chat independently
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add US1+US2 → Test independently → Deploy/Demo (MVP!)
3. Add US3+US4 → Test completion + update → Deploy/Demo
4. Add US5 → Test deletion with confirmation → Deploy/Demo
5. Polish → Final verification → Deploy/Demo

### Tool Addition Pattern (Phases 4-5)

After Phase 3 MVP is working, each new tool follows a simple pattern:
1. Add tool function to backend/app/mcp/tools.py
2. Register tool in MCP server (backend/app/mcp/server.py)
3. Test via chat interface (no frontend changes needed)

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- US6 (Conversation Persistence) and US7 (Multi-Tool Chaining) are architectural behaviors built into the Phase 3 infrastructure — no separate implementation tasks needed
- MCP tools map between model field `is_completed` and spec field `completed` in tool output
- Task description field is additive (nullable) — no destructive migration
- Agent system prompt (T017) is comprehensive from the start, covering all operations including those not yet implemented as tools
- The OpenAI Agents SDK handles multi-tool chaining automatically when multiple tools are registered
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
