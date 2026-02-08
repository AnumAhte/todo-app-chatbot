"""
MCP tool implementations for Phase III AI Chatbot.

Each tool reads USER_ID from the environment (injected by the agent runner)
to scope all database operations to the authenticated user.
Tools map between model field names (is_completed) and spec field names (completed).

Per Constitution v2.0.0:
- §1 Agent Authority: Tools are the sole path for agent data access
- §2 MCP-First Design: All task operations go through these tools
- §7 Security & Identity: Every tool validates and scopes by user_id
"""

import json
import os
from datetime import datetime
from typing import Optional

from sqlmodel import select

from app.database import async_session
from app.models import Task
from app.mcp.server import mcp_server


def _get_user_id() -> str:
    """Get the authenticated user_id from environment (injected by agent runner)."""
    user_id = os.environ.get("USER_ID", "")
    if not user_id:
        raise ValueError("USER_ID environment variable is not set")
    return user_id


def _task_to_dict(task: Task) -> dict:
    """Convert a Task model to a spec-compliant dict, mapping is_completed → completed."""
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "completed": task.is_completed,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


@mcp_server.tool()
async def add_task(title: str, description: Optional[str] = None) -> str:
    """Create a new task for the user.

    Args:
        title: The title of the new task
        description: Optional detailed description of the task
    """
    user_id = _get_user_id()
    async with async_session() as session:
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            is_completed=False,
        )
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return json.dumps(_task_to_dict(task))


@mcp_server.tool()
async def list_tasks(status: Optional[str] = "all") -> str:
    """Retrieve all tasks for the user, optionally filtered by completion status.

    Args:
        status: Filter by status - "completed", "pending", or "all" (default)
    """
    user_id = _get_user_id()
    async with async_session() as session:
        statement = select(Task).where(Task.user_id == user_id)

        if status == "completed":
            statement = statement.where(Task.is_completed == True)  # noqa: E712
        elif status == "pending":
            statement = statement.where(Task.is_completed == False)  # noqa: E712

        result = await session.execute(statement)
        tasks = result.scalars().all()
        return json.dumps([_task_to_dict(t) for t in tasks])


@mcp_server.tool()
async def complete_task(task_id: str, completed: bool = True) -> str:
    """Mark a task as completed or incomplete.

    Args:
        task_id: The ID of the task to complete or uncomplete
        completed: Set to true to complete (default), false to uncomplete
    """
    user_id = _get_user_id()
    async with async_session() as session:
        task = await session.get(Task, task_id)
        if not task or task.user_id != user_id:
            return json.dumps({"error": "Task not found"})

        task.is_completed = completed
        task.updated_at = datetime.utcnow()
        session.add(task)
        await session.commit()
        await session.refresh(task)
        return json.dumps(_task_to_dict(task))


@mcp_server.tool()
async def update_task(
    task_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
) -> str:
    """Update the title or description of an existing task.

    Args:
        task_id: The ID of the task to update
        title: New title for the task (if changing)
        description: New description for the task (if changing)
    """
    user_id = _get_user_id()
    async with async_session() as session:
        task = await session.get(Task, task_id)
        if not task or task.user_id != user_id:
            return json.dumps({"error": "Task not found"})

        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        task.updated_at = datetime.utcnow()

        session.add(task)
        await session.commit()
        await session.refresh(task)
        return json.dumps(_task_to_dict(task))


@mcp_server.tool()
async def delete_task(task_id: str) -> str:
    """Permanently delete a task. The agent should confirm with the user before calling this.

    Args:
        task_id: The ID of the task to delete
    """
    user_id = _get_user_id()
    async with async_session() as session:
        task = await session.get(Task, task_id)
        if not task or task.user_id != user_id:
            return json.dumps({"error": "Task not found"})

        task_title = task.title
        task_id_str = str(task.id)
        await session.delete(task)
        await session.commit()
        return json.dumps({"deleted": True, "id": task_id_str, "title": task_title})
