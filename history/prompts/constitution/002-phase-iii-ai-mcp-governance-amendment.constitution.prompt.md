---
id: 002
title: Phase III AI MCP Governance Amendment
stage: constitution
date: 2026-02-07
surface: agent
model: claude-opus-4-6
feature: none
branch: main
user: CBM
command: /sp.constitution
labels: ["constitution", "phase-iii", "ai-agent", "mcp", "stateless", "governance"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - null
---

## Prompt

You are Claude Code using Spec-Kit Plus.

Task Type: CONSTITUTION UPDATE ONLY

Context:
This is an existing Todo application with Phase I & II already completed.
The project is now entering **Phase III: Todo AI Chatbot**.

Your responsibility in this step is to:
- UPDATE the existing `sp.constitution`
- Do NOT create any `sp.specify` files yet
- Do NOT generate implementation code
- Do NOT generate plans or task breakdowns

This constitution update must formally introduce and govern:
- AI agents
- MCP server architecture
- Stateless backend design
- Tool-based authority for task operations

---

### Phase III Architectural Principles (Must Be Codified)

Add or update constitution rules to enforce:

1. **Agent Authority**
   - AI agents may not directly access the database
   - All task mutations MUST occur via MCP tools
   - Agents must reason, select tools, and confirm actions

2. **MCP-First Design**
   - MCP Server is the only interface for task operations
   - MCP tools must be stateless
   - MCP tools persist state exclusively via the database

3. **Stateless Backend Rule**
   - FastAPI server must hold zero in-memory conversation state
   - All conversation context must be persisted and reloaded per request
   - Any request must be independently reproducible

4. **Conversation Persistence**
   - Conversations and messages must be stored in the database
   - Agents reconstruct context from stored history on every request

5. **Natural Language Contract**
   - User intent is inferred from free-form language
   - Agents must map intent → tool usage deterministically
   - Ambiguous intent must trigger clarification, not assumptions

6. **Error Handling Doctrine**
   - Tool errors must be surfaced politely to the user
   - Task-not-found, invalid input, and auth failures must be handled gracefully

7. **Security & Identity**
   - User identity must be validated before any tool invocation
   - Tools must be scoped per user
   - No cross-user data access is permitted

8. **Non-Negotiables**
   - No manual coding outside Claude Code
   - No direct DB writes outside MCP tools
   - No state stored in memory between requests
   - Constitution overrides all future specs

---

### Output Requirements

- Output ONLY the updated `sp.constitution`
- Use clear, authoritative language
- Structure it as a formal governing document
- Preserve existing rules unless they conflict, then override explicitly
- Add a dedicated **"Phase III: AI & MCP Governance"** section

Do not proceed to specs, plans, or tasks.

Begin now.

## Response snapshot

Updated constitution from v1.0.0 to v2.0.0 (MAJOR version bump) with the following changes:

**New section added: Phase III: AI & MCP Governance** containing 8 non-negotiable sub-sections:
1. Agent Authority - AI agents cannot access DB directly; all mutations via MCP tools
2. MCP-First Design - MCP server is sole interface for task operations; tools are stateless
3. Stateless Backend Rule - Zero in-memory state; all context persisted in DB
4. Conversation Persistence - Conversations/messages stored as DB entities
5. Natural Language Contract - Deterministic intent-to-tool mapping; clarification over assumption
6. Error Handling Doctrine - Graceful, user-friendly error surfacing
7. Security & Identity for AI Operations - JWT required for all AI operations; user-scoped tools
8. Phase III Non-Negotiables - Absolute rules that cannot be overridden

**Modified existing principles:**
- II. Security-First Design: Added zero-trust for AI agents and tool-mediated access rules
- III. JWT Authentication Protocol: Added AI chat endpoint JWT requirement
- IV. Clean Architecture: Added MCP Server and AI Agent layers
- VII. Typed Data Models: Added MCP tool schema typing requirement
- VIII. Production Readiness: Added AI chatbot readiness criteria

**Expanded Security Constitution:**
- Added AI Agent Security Requirements table
- Added AI-specific prohibited actions
- Added AI agent error response code

**Updated Development Workflow:**
- Added Phase III execution rules (no direct DB access by agents, no in-memory state)
- Expanded quality gates for MCP tool testing and agent behavior validation
- Added Phase III success criteria

Version: 2.0.0 | Ratified: 2026-01-15 | Last Amended: 2026-02-07

## Outcome

- ✅ Impact: Major constitution amendment establishing governance for Phase III AI chatbot, MCP server architecture, and stateless backend design
- 🧪 Tests: N/A - constitution document (governance artifact)
- 📁 Files: .specify/memory/constitution.md (updated v1.0.0 → v2.0.0)
- 🔁 Next prompts: /sp.specify for Phase III AI chatbot feature spec, then /sp.plan and /sp.tasks
- 🧠 Reflection: User provided comprehensive Phase III principles covering all critical areas; constitution preserves Phase I/II rules while adding non-negotiable AI/MCP governance

## Evaluation notes (flywheel)

- Failure modes observed: None - user input was comprehensive and well-structured
- Graders run and results (PASS/FAIL): Manual review PASS - all 8 Phase III principles codified, existing principles expanded, no placeholder tokens remain, version bump justified
- Prompt variant (if applicable): /sp.constitution invocation with explicit Phase III architectural principles
- Next experiment (smallest change to try): N/A - constitution amendment complete as specified
