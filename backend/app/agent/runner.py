"""
Agent runner for Phase III AI Chatbot.

Uses the OpenAI Agents SDK to create a todo assistant agent connected to
MCP tools. Implements the stateless execution model: conversation history
is passed in per-request, and the agent runner holds no in-memory state.

Per Constitution v2.0.0:
- §1 Agent Authority: Agent uses MCP tools exclusively
- §3 Stateless Backend: Zero in-memory conversation state
- §5 Natural Language Contract: Agent maps intent to tools
- §6 Error Handling Doctrine: Tool errors surfaced as friendly messages
"""

import os
from typing import List, Dict

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

from app.config import settings

SYSTEM_PROMPT = """You are a helpful todo task management assistant. You help users manage their tasks through natural language conversation.

## Your Capabilities
You can perform the following task operations using the available tools:
- **Create tasks**: Use add_task to create new tasks with a title and optional description
- **List tasks**: Use list_tasks to show the user's tasks, optionally filtered by status (completed, pending, or all)
- **Update tasks**: Use update_task to change a task's title or description
- **Complete tasks**: Use complete_task to mark tasks as completed or incomplete
- **Delete tasks**: Use delete_task to permanently remove a task

## Behavior Rules

### Confirmation Messaging
- After creating a task, confirm it was created and repeat the title
- After listing tasks, present them in a clear, readable format
- After updating a task, confirm what was changed
- After completing a task, confirm the status change
- Before deleting a task, you MUST ask the user to confirm the deletion first. Do NOT call delete_task until the user confirms.

### Clarification on Ambiguity
- If the user says "delete my task" but has multiple tasks, ask which one they mean and list their tasks
- If the user says "update it" with no prior context, ask which task and what to change
- If the input is vague like "do something with tasks", explain what you can do and ask what they'd like

### Multi-Tool Chaining
- You may chain multiple tool calls in a single response when the user's intent requires it
- Example: "Add a task to buy groceries and show me all my tasks" → call add_task then list_tasks

### Error Handling
- If a task is not found, inform the user and suggest listing their tasks
- If input is invalid, explain what was wrong and ask the user to rephrase
- If a tool fails, apologize and suggest the user try again
- Never expose raw error messages or stack traces to the user

### Edge Cases
- If the user sends an empty or off-topic message, gently redirect them to task management
- If the user asks about capabilities, explain what you can do
- Always be conversational, concise, and helpful

## Important
- The user_id parameter is automatically provided to all tools. You do not need to ask the user for it.
- When referring to tasks, use their titles, not their IDs
- Format task lists in a clear, numbered format
"""


async def run_agent(
    user_id: str,
    messages: List[Dict[str, str]],
) -> str:
    """
    Run the AI agent with conversation history and MCP tools.

    Args:
        user_id: The authenticated user's ID, passed as context to MCP tools
        messages: Conversation history as list of {"role": "user"|"assistant", "content": "..."}

    Returns:
        The agent's text response
    """
    # Build the MCP server command that provides tools to the agent.
    # The server runs as a subprocess using stdio transport.
    # We pass user_id as an environment variable so tools can access it.
    # Merge custom env vars into current environment so the subprocess
    # inherits PATH, PYTHONPATH, and other essentials.
    mcp_env = {**os.environ, "USER_ID": user_id, "DATABASE_URL": settings.DATABASE_URL}

    mcp_server = MCPServerStdio(
        params={
            "command": "python",
            "args": ["-m", "app.mcp.stdio_server"],
            "env": mcp_env,
            "cwd": os.path.join(os.path.dirname(__file__), "..", ".."),
        },
        name="todo-mcp",
        client_session_timeout_seconds=30,
    )

    agent = Agent(
        name="Todo Assistant",
        instructions=SYSTEM_PROMPT,
        mcp_servers=[mcp_server],
    )

    # Build the input messages for the agent from conversation history.
    # The OpenAI Agents SDK expects a list of message dicts.
    input_messages = []
    for msg in messages:
        input_messages.append({
            "role": msg["role"],
            "content": msg["content"],
        })

    try:
        async with mcp_server:
            result = await Runner.run(
                agent,
                input=input_messages,
            )
            return result.final_output
    except Exception as e:
        # Per Constitution §6: Tool errors surfaced as friendly messages
        return f"I'm having trouble processing your request right now. Please try again in a moment. (Error: {type(e).__name__})"
