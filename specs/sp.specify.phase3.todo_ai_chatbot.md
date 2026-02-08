# Feature Specification: Phase III — Todo AI Chatbot

**Feature Branch**: `003-todo-ai-chatbot`
**Created**: 2026-02-07
**Status**: Draft
**Constitution**: v2.0.0 (Phase III: AI & MCP Governance applies)
**Input**: Natural-language todo management via conversational AI interface with MCP-based tool invocation and stateless backend architecture

## 1. Purpose & Scope

Phase III introduces a conversational AI chatbot that allows authenticated users to manage their todo tasks through natural language. Users type plain English messages — such as "add a task to buy groceries" or "show me my pending tasks" — and an AI agent interprets the intent, selects the appropriate MCP tool, executes the operation, and responds conversationally.

**In Scope**:
- Natural-language todo management (create, read, update, delete, complete tasks)
- Conversational AI interface embedded in the existing frontend
- Stateless backend architecture with database-persisted conversation history
- MCP-based tool invocation as the sole path for all task operations by the agent
- Conversation persistence across sessions and server restarts
- User-scoped data isolation for all chat and task operations

**Out of Scope**: See Section 11 (Non-Goals).

**Assumptions**:
- Phase I (Todo CRUD API) and Phase II (Authentication) are complete and operational
- The existing Task model, user authentication flow, and API infrastructure remain unchanged
- Users are already authenticated via Better Auth before accessing the chat interface

## Clarifications

### Session 2026-02-07

- Q: When loading conversation history for the agent context, should there be a limit on messages loaded? → A: Load last N messages (e.g., last 50) — bounded context, predictable cost and performance
- Q: Should users be able to list their past conversations to continue them? → A: Yes, add GET /api/{user_id}/conversations — list past conversations (id, created_at, updated_at)

## 2. Technology Stack

| Layer            | Technology                       |
|------------------|----------------------------------|
| Frontend         | OpenAI ChatKit                   |
| Backend          | FastAPI (Python)                 |
| AI Logic         | OpenAI Agents SDK                |
| Tool Layer       | Official MCP SDK                 |
| ORM              | SQLModel                         |
| Database         | Neon Serverless PostgreSQL       |
| Authentication   | Better Auth (JWT)                |

## 3. High-Level Architecture

The system follows a strict layered data flow where the AI agent can only act through MCP tools and the backend holds zero in-memory state.

**Data Flow**:

1. **ChatKit UI** — User types a natural language message in the chat interface
2. **Chat API Endpoint** — Frontend sends the message to `POST /api/{user_id}/chat` with JWT authorization
3. **Backend (FastAPI)** — Validates JWT, loads conversation history from database, stores the user message, then invokes the AI agent
4. **Agent + Runner (OpenAI Agents SDK)** — Agent receives the conversation history and user message, reasons about intent, and selects MCP tool(s) to invoke
5. **MCP Server** — Executes the selected tool(s) against the database, scoped to the authenticated user. Returns structured results to the agent
6. **Agent Response** — Agent formulates a natural language response based on tool results
7. **Backend Persistence** — Stores the assistant response message in the database
8. **Chat API Response** — Returns the assistant message to the frontend
9. **ChatKit UI** — Displays the response to the user

**Architectural Constraints** (per Constitution v2.0.0):
- The server is stateless: zero conversation context held in memory
- All state (conversations, messages, tasks) is stored exclusively in the database
- Agents can only act via MCP tools; no direct database access is permitted
- Every request independently reconstructs context from stored history
- Server restarts do not result in loss of conversation context

## 4. Database Models

### Task (existing — no changes)

Represents a single todo item owned by a user.

| Field       | Description                                         |
|-------------|-----------------------------------------------------|
| id          | Unique identifier for the task                      |
| user_id     | Owner of the task (foreign key to user)             |
| title       | Short descriptive name of the task                  |
| description | Optional longer description of the task             |
| completed   | Whether the task is marked complete (default false) |
| created_at  | Timestamp when the task was created                 |
| updated_at  | Timestamp when the task was last modified           |

### Conversation (new)

Represents a chat session between a user and the AI assistant.

| Field      | Description                                          |
|------------|------------------------------------------------------|
| id         | Unique identifier for the conversation               |
| user_id    | Owner of the conversation (foreign key to user)      |
| created_at | Timestamp when the conversation was created          |
| updated_at | Timestamp of the most recent message in conversation |

- A user may have multiple conversations
- Conversations MUST be user-scoped; no cross-user access is permitted

### Message (new)

Represents a single message within a conversation.

| Field           | Description                                                 |
|-----------------|-------------------------------------------------------------|
| id              | Unique identifier for the message                           |
| user_id         | Owner of the message (foreign key to user)                  |
| conversation_id | The conversation this message belongs to                    |
| role            | The sender role: "user" or "assistant"                      |
| content         | The text content of the message                             |
| created_at      | Timestamp when the message was created                      |

- Messages MUST be ordered by created_at within a conversation
- Both user and assistant messages are persisted
- Messages MUST be user-scoped; no cross-user access is permitted

## 5. Chat API Endpoint

### GET /api/{user_id}/conversations

Retrieve a list of the authenticated user's past conversations.

**Response Fields**:

| Field           | Description                                                    |
|-----------------|----------------------------------------------------------------|
| conversations   | Array of conversation objects                                  |

Each conversation object contains:

| Field      | Description                                          |
|------------|------------------------------------------------------|
| id         | Unique identifier for the conversation               |
| created_at | Timestamp when the conversation was created          |
| updated_at | Timestamp of the most recent message in conversation |

- Returns only conversations belonging to the authenticated user
- Ordered by updated_at descending (most recently active first)
- If the user has no conversations, returns an empty array

### POST /api/{user_id}/chat

The primary endpoint for all conversational AI interactions.

**Request Fields**:

| Field           | Required | Description                                                    |
|-----------------|----------|----------------------------------------------------------------|
| message         | Yes      | The user's natural language input                              |
| conversation_id | No       | Existing conversation to continue; omit to create a new one   |

**Response Fields**:

| Field           | Description                                            |
|-----------------|--------------------------------------------------------|
| response        | The assistant's natural language reply                 |
| conversation_id | The conversation ID (new or existing)                  |

**Conversation Creation vs Reuse**:
- If `conversation_id` is provided and belongs to the authenticated user, the message is appended to that conversation
- If `conversation_id` is omitted, a new conversation is created for the user
- If `conversation_id` is provided but does not exist or belongs to another user, return 404

**Stateless Request Cycle**:
1. Authenticate the user via JWT; verify `user_id` in path matches token
2. Resolve or create conversation
3. Load the most recent N messages (e.g., last 50) from the database for context
4. Persist the incoming user message to the database
5. Construct the agent context from loaded history plus the new message
6. Run the agent with MCP tools available
7. Persist the assistant response message to the database
8. Return the response and conversation_id to the client

No conversation state is held in memory between requests. Every request reconstructs context from the database.

## 6. Conversation Flow (Stateless)

The following step-by-step flow governs every chat request. No step may be skipped.

1. **Receive user message** — The chat API endpoint receives the POST request with the user's message and optional conversation_id
2. **Authenticate** — JWT is validated; user_id from path is verified against the token
3. **Resolve conversation** — Load existing conversation or create a new one; verify user ownership
4. **Load conversation history** — Query the most recent N messages (e.g., last 50) for this conversation from the database, ordered by created_at. Older messages beyond the limit are not loaded into the agent context.
5. **Store user message** — Persist the new user message to the database with role "user"
6. **Run agent** — Pass conversation history and user message to the OpenAI Agents SDK agent. The agent reasons about intent, selects MCP tool(s), executes them, and generates a response
7. **Persist assistant response** — Store the agent's response in the database with role "assistant"
8. **Return response** — Send the assistant message and conversation_id back to the client

**No in-memory state is permitted.** The server does not retain any conversation context between requests. If the server restarts between step 7 and a subsequent request, the next request reconstructs full context from the database.

## 7. MCP Tool Specifications

All task operations performed by the AI agent MUST go through these MCP tools. Agents MUST NOT access the database directly. Each tool receives the authenticated user_id as context and scopes all operations to that user.

### add_task

**Purpose**: Create a new task for the authenticated user.

**Parameters**:

| Parameter   | Required | Description                           |
|-------------|----------|---------------------------------------|
| user_id     | Yes      | The authenticated user's identifier   |
| title       | Yes      | The title of the new task             |
| description | No       | Optional detailed description         |

**Returns**: The created task object (id, title, description, completed, created_at, updated_at)

**Example Input**: `{ "user_id": "u123", "title": "Buy groceries", "description": "Milk, eggs, bread" }`

**Example Output**: `{ "id": "t456", "title": "Buy groceries", "description": "Milk, eggs, bread", "completed": false, "created_at": "2026-02-07T10:00:00Z", "updated_at": "2026-02-07T10:00:00Z" }`

---

### list_tasks

**Purpose**: Retrieve all tasks for the authenticated user, optionally filtered by completion status.

**Parameters**:

| Parameter | Required | Description                                                    |
|-----------|----------|----------------------------------------------------------------|
| user_id   | Yes      | The authenticated user's identifier                            |
| status    | No       | Filter by status: "completed", "pending", or "all" (default)  |

**Returns**: A list of task objects belonging to the user, matching the filter

**Example Input**: `{ "user_id": "u123", "status": "pending" }`

**Example Output**: `[ { "id": "t456", "title": "Buy groceries", "description": "Milk, eggs, bread", "completed": false, "created_at": "2026-02-07T10:00:00Z", "updated_at": "2026-02-07T10:00:00Z" } ]`

---

### update_task

**Purpose**: Update the title or description of an existing task owned by the authenticated user.

**Parameters**:

| Parameter   | Required | Description                              |
|-------------|----------|------------------------------------------|
| user_id     | Yes      | The authenticated user's identifier      |
| task_id     | Yes      | The ID of the task to update             |
| title       | No       | New title (if changing)                  |
| description | No       | New description (if changing)            |

**Returns**: The updated task object

**Example Input**: `{ "user_id": "u123", "task_id": "t456", "title": "Buy groceries and snacks" }`

**Example Output**: `{ "id": "t456", "title": "Buy groceries and snacks", "description": "Milk, eggs, bread", "completed": false, "created_at": "2026-02-07T10:00:00Z", "updated_at": "2026-02-07T10:30:00Z" }`

**Error**: If task_id does not exist or does not belong to user_id, return a "task not found" error.

---

### complete_task

**Purpose**: Mark an existing task as completed (or toggle back to incomplete) for the authenticated user.

**Parameters**:

| Parameter | Required | Description                                              |
|-----------|----------|----------------------------------------------------------|
| user_id   | Yes      | The authenticated user's identifier                      |
| task_id   | Yes      | The ID of the task to complete                           |
| completed | No       | Set to true (default) to complete, false to uncomplete   |

**Returns**: The updated task object with new completed status

**Example Input**: `{ "user_id": "u123", "task_id": "t456" }`

**Example Output**: `{ "id": "t456", "title": "Buy groceries", "description": "Milk, eggs, bread", "completed": true, "created_at": "2026-02-07T10:00:00Z", "updated_at": "2026-02-07T11:00:00Z" }`

**Error**: If task_id does not exist or does not belong to user_id, return a "task not found" error.

---

### delete_task

**Purpose**: Permanently delete a task owned by the authenticated user.

**Parameters**:

| Parameter | Required | Description                           |
|-----------|----------|---------------------------------------|
| user_id   | Yes      | The authenticated user's identifier   |
| task_id   | Yes      | The ID of the task to delete          |

**Returns**: Confirmation of deletion with the deleted task's id and title

**Example Input**: `{ "user_id": "u123", "task_id": "t456" }`

**Example Output**: `{ "deleted": true, "id": "t456", "title": "Buy groceries" }`

**Error**: If task_id does not exist or does not belong to user_id, return a "task not found" error.

---

**Constitutional Enforcement**:
- Agents MUST use these MCP tools for all task operations
- No direct database access by agents is permitted
- Every tool MUST receive and validate user_id
- Every tool MUST scope all queries to the authenticated user
- Tool errors MUST be returned as structured error objects, not raw exceptions

## 8. Agent Behavior Rules

### Intent Recognition

The agent MUST interpret the user's natural language message and map it to one or more MCP tool invocations. The agent receives the full conversation history for context.

### Tool Selection Rules

| User Intent                  | MCP Tool(s)      | Notes                                    |
|------------------------------|------------------|------------------------------------------|
| Create a new task            | add_task         | Extract title and optional description   |
| List or show tasks           | list_tasks       | Determine filter from context            |
| Update task title/desc       | update_task      | Identify task by name or context         |
| Mark task as done            | complete_task    | Identify task, set completed=true        |
| Mark task as not done        | complete_task    | Identify task, set completed=false       |
| Remove or delete a task      | delete_task      | Identify task, confirm before executing  |
| Query completed tasks        | list_tasks       | Use status="completed" filter            |
| Query pending/incomplete     | list_tasks       | Use status="pending" filter              |

### Multi-Tool Chaining

The agent MAY chain multiple tool calls within a single request when the user's intent requires it. Examples:
- "Add a task to buy groceries and show me all my tasks" → add_task then list_tasks
- "Complete the groceries task and delete the expired one" → complete_task then delete_task

### Confirmation Messaging

- After every tool invocation, the agent MUST confirm the result to the user in natural language
- For add_task: Confirm the task was created, repeat the title
- For list_tasks: Present the tasks in a readable format
- For update_task: Confirm what was changed
- For complete_task: Confirm the task was marked complete or incomplete
- For delete_task: The agent MUST ask the user to confirm BEFORE executing the deletion

### Error Handling

| Error Condition         | Agent Behavior                                                    |
|-------------------------|-------------------------------------------------------------------|
| Task not found          | Inform the user the task was not found; suggest listing tasks     |
| Invalid input           | Explain what was wrong and ask the user to rephrase               |
| Authentication failure  | Inform the user their session may have expired                    |
| Tool execution failure  | Apologize and suggest the user try again                          |
| Ambiguous task identity | Ask the user to clarify which task they mean                      |

### Clarification on Ambiguous Commands

When the agent cannot determine intent with confidence, it MUST ask for clarification:
- "Delete my task" when user has multiple tasks → "Which task would you like to delete? Here are your tasks: ..."
- "Update it" with no prior context → "Which task would you like to update, and what should I change?"
- Vague input like "do something with tasks" → "I can help you add, view, update, complete, or delete tasks. What would you like to do?"

## 9. Natural Language Coverage

The agent MUST recognize and correctly handle the following natural language patterns:

### Add / Create

- "Add a task to buy groceries"
- "Create a new task called finish report"
- "I need to remember to call the dentist"
- "New task: pick up dry cleaning"
- "Add buy milk with description get 2% from the store"

**Expected Tool**: add_task

### List / Show

- "Show me my tasks"
- "What do I need to do?"
- "List all my todos"
- "What's on my list?"
- "Show my pending tasks"
- "What have I completed?"

**Expected Tool**: list_tasks (with appropriate status filter)

### Complete / Finish

- "Mark buy groceries as done"
- "I finished the report task"
- "Complete the dentist task"
- "I'm done with picking up dry cleaning"
- "Actually, unmark buy groceries — I haven't done it yet"

**Expected Tool**: complete_task

### Delete / Remove

- "Delete the groceries task"
- "Remove buy milk from my list"
- "Get rid of the old task"

**Expected Tool**: delete_task (with confirmation before execution)

### Update / Change

- "Rename buy groceries to buy groceries and snacks"
- "Change the description of the report task to include Q1 data"
- "Update the dentist task title to call dentist on Monday"

**Expected Tool**: update_task

### Query / Filter

- "Show me what I've already finished"
- "What tasks are still pending?"
- "Do I have any completed tasks?"
- "How many tasks do I have?"

**Expected Tool**: list_tasks (with status filter)

## 10. Authentication Rules

All authentication follows the JWT protocol established in Constitution Principles II and III.

- User identity is established by Better Auth and conveyed as a JWT token
- The `user_id` in the API path MUST match the user_id decoded from the JWT token
- Every MCP tool invocation MUST include the authenticated user_id
- All database queries (tasks, conversations, messages) MUST be filtered by user_id
- No cross-user data access is permitted under any circumstances
- If the JWT is missing, invalid, or expired, return 401 Unauthorized
- If the JWT user_id does not match the path user_id, return 403 Forbidden
- AI chat endpoints are NOT exempt from authentication; they follow the same rules as all other endpoints

## 11. Non-Goals

The following capabilities are explicitly excluded from Phase III scope:

- **Reminders and scheduled notifications** — No time-based triggers or push notifications
- **Real-time notifications** — No WebSocket or server-sent event push to client
- **Voice input/output** — Text-only conversational interface
- **Background jobs or async processing** — All operations are synchronous within the request cycle
- **Analytics or usage dashboards** — No tracking of chat usage patterns or metrics
- **Multi-language support** — English only for natural language processing
- **File attachments** — No file upload or attachment capability in chat
- **Task sharing between users** — Tasks remain strictly user-scoped
- **Custom AI model training** — Uses off-the-shelf OpenAI Agents SDK capabilities

## User Scenarios & Testing

### User Story 1 — Chat-Based Task Creation (Priority: P1)

A logged-in user opens the chat interface and types a natural language message to create a new task. The AI agent interprets the message, invokes the add_task MCP tool, and confirms the task was created.

**Why this priority**: Task creation is the most fundamental operation. Without it, no other chat-based task management is possible.

**Independent Test**: Can be fully tested by sending a chat message like "Add a task to buy groceries" and verifying the task appears in the user's task list.

**Acceptance Scenarios**:

1. **Given** an authenticated user with an open chat, **When** the user types "Add a task to buy groceries", **Then** the agent creates the task via add_task and responds confirming "I've added 'Buy groceries' to your tasks."
2. **Given** an authenticated user, **When** the user types "Create a task called finish report with description include Q1 data", **Then** the agent creates the task with both title and description and confirms the creation.
3. **Given** an authenticated user, **When** the user sends a message without a conversation_id, **Then** a new conversation is created and the conversation_id is returned.
4. **Given** an authenticated user, **When** the user sends a message with an existing conversation_id, **Then** the message is appended to that conversation.

---

### User Story 2 — Chat-Based Task Listing and Filtering (Priority: P1)

A logged-in user asks the chatbot to show their tasks. The agent invokes list_tasks with appropriate filters and presents the results in a readable format.

**Why this priority**: Viewing tasks is essential for users to know what they have and to identify tasks for subsequent operations (complete, update, delete).

**Independent Test**: Can be fully tested by asking "Show me my tasks" and verifying the response lists all the user's tasks accurately.

**Acceptance Scenarios**:

1. **Given** a user with 3 tasks (2 pending, 1 completed), **When** the user types "Show me my tasks", **Then** the agent returns all 3 tasks in a readable list.
2. **Given** a user with tasks, **When** the user types "What have I completed?", **Then** the agent returns only completed tasks.
3. **Given** a user with tasks, **When** the user types "Show my pending tasks", **Then** the agent returns only pending (incomplete) tasks.
4. **Given** a user with no tasks, **When** the user types "Show me my tasks", **Then** the agent responds indicating the user has no tasks yet.

---

### User Story 3 — Chat-Based Task Completion (Priority: P2)

A logged-in user tells the chatbot to mark a task as done. The agent identifies the task, invokes complete_task, and confirms the status change.

**Why this priority**: Completing tasks is the core value loop — users add tasks and mark them done. This requires task listing (P1) to identify tasks by name.

**Independent Test**: Can be fully tested by completing a known task via chat and verifying its status changes in the database.

**Acceptance Scenarios**:

1. **Given** a user with a pending task "Buy groceries", **When** the user types "Mark buy groceries as done", **Then** the agent marks it complete via complete_task and confirms.
2. **Given** a user with a completed task "Buy groceries", **When** the user types "Actually, unmark buy groceries", **Then** the agent sets completed=false and confirms.
3. **Given** a user types "Complete my task" and has multiple tasks, **When** the agent cannot determine which task, **Then** the agent asks for clarification by listing available tasks.

---

### User Story 4 — Chat-Based Task Update (Priority: P2)

A logged-in user asks the chatbot to change a task's title or description. The agent identifies the task, invokes update_task, and confirms the changes.

**Why this priority**: Updating tasks is a secondary but important operation for correcting or refining task details.

**Independent Test**: Can be fully tested by updating a known task's title via chat and verifying the change persists.

**Acceptance Scenarios**:

1. **Given** a user with a task "Buy groceries", **When** the user types "Rename buy groceries to buy groceries and snacks", **Then** the agent updates the title and confirms.
2. **Given** a user with a task "Finish report", **When** the user types "Change the description of finish report to include Q1 and Q2 data", **Then** the agent updates the description and confirms.
3. **Given** a user types "Update it" without context, **When** the agent cannot determine the task, **Then** the agent asks which task to update and what to change.

---

### User Story 5 — Chat-Based Task Deletion (Priority: P3)

A logged-in user asks the chatbot to delete a task. The agent identifies the task, asks for confirmation, then invokes delete_task.

**Why this priority**: Deletion is a destructive action used less frequently than creation, listing, or completion.

**Independent Test**: Can be fully tested by requesting deletion of a known task, confirming, and verifying it is removed.

**Acceptance Scenarios**:

1. **Given** a user with a task "Buy groceries", **When** the user types "Delete the groceries task", **Then** the agent asks "Are you sure you want to delete 'Buy groceries'?" and waits for confirmation.
2. **Given** the agent has asked for delete confirmation, **When** the user confirms "Yes", **Then** the agent deletes the task via delete_task and confirms removal.
3. **Given** the agent has asked for delete confirmation, **When** the user says "No" or "Cancel", **Then** the agent does not delete the task and acknowledges the cancellation.
4. **Given** a user types "Delete my task" and has multiple tasks, **When** the agent cannot determine which task, **Then** the agent asks for clarification.

---

### User Story 6 — Conversation Persistence Across Sessions (Priority: P2)

A user has a chat conversation, closes the browser or the session ends, and later returns. The conversation history is fully preserved and the user can continue the same conversation.

**Why this priority**: Conversation persistence is a constitutional requirement (Phase III Governance, Section 4) and is critical for the stateless backend architecture.

**Independent Test**: Can be tested by creating a conversation, simulating a server restart, and verifying the conversation history is intact on the next request.

**Acceptance Scenarios**:

1. **Given** a user has an ongoing conversation with 5 messages, **When** the server restarts, **Then** the next request with the same conversation_id returns the agent response with full context awareness.
2. **Given** a user sends a message referencing a previous message in the conversation, **When** the agent processes it, **Then** the agent correctly uses the full conversation history from the database.
3. **Given** a user has multiple conversations, **When** the user sends a message to conversation A, **Then** only conversation A's history is loaded — not conversation B's.

---

### User Story 7 — Multi-Tool Chaining (Priority: P3)

A user issues a compound request that requires multiple tool invocations in a single turn. The agent chains the tools and reports the combined results.

**Why this priority**: Multi-tool chaining adds convenience but is not required for basic functionality.

**Independent Test**: Can be tested by sending "Add a task to call the dentist and show me all my tasks" and verifying both operations complete.

**Acceptance Scenarios**:

1. **Given** an authenticated user, **When** the user types "Add a task to call the dentist and show me all my tasks", **Then** the agent calls add_task followed by list_tasks and reports both results.
2. **Given** a user with tasks, **When** the user types "Complete buy groceries and delete the old task", **Then** the agent completes the first task and asks for delete confirmation on the second.

---

### Edge Cases

- What happens when a user sends an empty message? The agent responds asking the user what they would like to do.
- What happens when a user sends a message that has nothing to do with task management? The agent politely explains it can only help with todo task management and lists available actions.
- What happens when a user references a task by a partial or ambiguous name that matches multiple tasks? The agent lists the matching tasks and asks the user to specify which one.
- What happens when the MCP tool returns an error? The agent translates the error into a polite, actionable message without exposing internal details.
- What happens when a user's JWT expires mid-conversation? The API returns 401 and the frontend should prompt re-authentication.
- What happens when a user provides a conversation_id that belongs to another user? The API returns 404 (not 403, to avoid confirming the conversation exists).

## Requirements

### Functional Requirements

- **FR-001**: System MUST provide a chat interface where users type natural language messages to manage tasks
- **FR-002**: System MUST interpret natural language input and map it to MCP tool invocations (add_task, list_tasks, update_task, complete_task, delete_task)
- **FR-003**: System MUST create, store, and retrieve conversations as user-scoped database entities
- **FR-004**: System MUST persist every message (user and assistant) with conversation_id, role, content, and timestamp
- **FR-005**: System MUST reconstruct conversation context from the most recent N messages (e.g., last 50) in the database on every request (no in-memory state). Older messages are preserved in the database but not loaded into agent context.
- **FR-006**: System MUST authenticate all chat requests via JWT and scope all operations to the authenticated user
- **FR-007**: System MUST confirm destructive actions (delete) before executing them
- **FR-008**: System MUST ask for clarification when user intent is ambiguous rather than assuming
- **FR-009**: System MUST handle tool errors gracefully and present user-friendly error messages
- **FR-010**: System MUST support creating new conversations and continuing existing ones via conversation_id
- **FR-015**: System MUST provide a read-only endpoint to list the authenticated user's past conversations, ordered by most recently active
- **FR-011**: System MUST NOT expose internal system details, stack traces, or database information in error messages
- **FR-012**: System MUST support filtering tasks by completion status via natural language ("show pending", "show completed")
- **FR-013**: System MUST support multi-tool chaining when a single user message requires multiple operations
- **FR-014**: All AI agent task operations MUST flow exclusively through MCP tools; no direct database access by agents is permitted

### Key Entities

- **Task**: A todo item owned by a user, with title, optional description, completion status, and timestamps. Existing entity from Phase I — no changes.
- **Conversation**: A chat session owned by a user, containing an ordered sequence of messages. New entity for Phase III.
- **Message**: A single message within a conversation, with a role (user or assistant), content, and timestamp. New entity for Phase III. Related to Conversation via conversation_id.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Users can create a task via chat in under 10 seconds from sending the message to receiving confirmation
- **SC-002**: Users can list, complete, update, and delete tasks entirely through natural language without using any non-chat UI
- **SC-003**: Conversation history is fully preserved across server restarts — no messages are lost
- **SC-004**: 100% of task operations by the AI agent flow through MCP tools with zero direct database access
- **SC-005**: All chat requests with missing or invalid JWT tokens are rejected with appropriate error responses
- **SC-006**: No user can access, view, or modify another user's tasks or conversations under any circumstance
- **SC-007**: Ambiguous user input results in a clarification prompt — never an incorrect assumption
- **SC-008**: Tool errors are presented to users in polite, actionable language with no internal detail leakage
- **SC-009**: The system supports at least 5 distinct natural language phrasings per operation type (add, list, complete, update, delete) being correctly interpreted
- **SC-010**: Multi-tool chaining works for compound requests involving 2 or more operations in a single message

## 12. Acceptance Criteria

Phase III is considered complete when all of the following are verified:

- [ ] Users can manage all todo operations (create, list, update, complete, delete) via natural language chat
- [ ] All task mutations by the AI agent flow exclusively through MCP tools
- [ ] Conversations and messages persist in the database across server restarts
- [ ] The backend server holds zero in-memory conversation state
- [ ] Errors from MCP tools are handled gracefully with user-friendly messages
- [ ] Destructive actions require explicit user confirmation before execution
- [ ] Ambiguous user input triggers clarification, not assumptions
- [ ] All chat endpoints enforce JWT authentication
- [ ] All data access is user-scoped with no cross-user leakage
- [ ] Multi-tool chaining works for compound natural language requests
- [ ] The chat interface renders correctly and integrates with the existing application
- [ ] All Phase I and Phase II features continue to work without regression
