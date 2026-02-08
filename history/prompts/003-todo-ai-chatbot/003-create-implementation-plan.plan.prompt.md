---
id: 003
title: Create Phase III Implementation Plan
stage: plan
date: 2026-02-07
surface: agent
model: claude-opus-4-6
feature: 003-todo-ai-chatbot
branch: main
user: CBM
command: /sp.plan
labels: ["plan", "phase-iii", "architecture", "mcp", "openai-agents", "chatkit"]
links:
  spec: specs/sp.specify.phase3.todo_ai_chatbot.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/sp.plan.phase3.todo_ai_chatbot.md
tests:
  - null
---

## Prompt

Before creating sp.plan, REVIEW the existing project (frontend, backend, specs, DB models, auth flow). Then create: specs/sp.plan.phase3.todo_ai_chatbot.md. Use Spec-Kit Plus. Base the plan strictly on the current architecture and Phase III sp.specify. Identify gaps, reuse existing APIs/models where possible. Output only the completed sp.plan file.

## Response snapshot

Created implementation plan at specs/sp.plan.phase3.todo_ai_chatbot.md after thorough review of existing codebase:

**Existing architecture reviewed:**
- Backend: FastAPI main.py, config.py, database.py, Task model (SQLModel), auth dependencies (JWKS/EdDSA JWT), task CRUD router, schemas
- Frontend: Next.js 15, React 19, Better Auth with JWT plugin, fetchWithAuth API client, Task/Auth types, dashboard pages/components

**Key gaps identified:**
1. Task model lacks `description` field (additive migration needed)
2. Task uses `is_completed` not `completed` (MCP tools map between names)
3. No Conversation/Message models (new)
4. No chat endpoint, MCP server, agent runner, or ChatKit UI (all new)
5. No OPENAI_API_KEY in config (add to settings)

**Architecture decisions:**
- MCP server runs in-process (not separate service) — simplest deployment
- OpenAI Agents SDK for structured agent loop with tool calling
- Bounded conversation context: last 50 messages (per spec clarification)
- All existing auth/DB patterns reused without modification
- 6-step implementation order: DB models → MCP tools → Agent → Chat router → Frontend → Integration

**Constitution check:** All 16 principles verified PASS (8 core + 8 Phase III governance).

## Outcome

- ✅ Impact: Complete implementation plan with architecture design, gap analysis, dependency mapping, and implementation order
- 🧪 Tests: N/A - planning artifact
- 📁 Files: specs/sp.plan.phase3.todo_ai_chatbot.md (created)
- 🔁 Next prompts: /sp.tasks to generate task breakdown
- 🧠 Reflection: Thorough codebase review revealed critical gaps (missing description field, field naming mismatch) that would have caused implementation issues if not caught during planning

## Evaluation notes (flywheel)

- Failure modes observed: None - existing codebase was well-structured and consistent
- Graders run and results (PASS/FAIL): Manual review PASS - all constitution checks pass, gaps documented, architecture coherent with spec
- Prompt variant (if applicable): /sp.plan with explicit instruction to review existing project first
- Next experiment (smallest change to try): N/A - plan complete
