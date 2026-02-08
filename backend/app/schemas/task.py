from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import List, Optional


class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Task title text",
        examples=["Complete project documentation"]
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Optional detailed task description",
        examples=["Review and update all API endpoint docs"]
    )


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""

    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=500,
        description="Updated task title",
        examples=["Updated task title"]
    )
    description: Optional[str] = Field(
        None,
        max_length=2000,
        description="Updated task description"
    )
    is_completed: Optional[bool] = Field(
        None,
        description="Task completion status"
    )


class TaskResponse(BaseModel):
    """Schema for task response data."""

    id: UUID = Field(..., description="Unique task identifier")
    user_id: str = Field(..., description="Owner of the task (Better Auth user ID)")
    title: str = Field(..., description="Task title text")
    description: Optional[str] = Field(None, description="Task description")
    is_completed: bool = Field(..., description="Completion status")
    created_at: datetime = Field(..., description="Task creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    """Schema for paginated task list response."""

    tasks: List[TaskResponse] = Field(..., description="List of tasks")
    count: int = Field(..., description="Total number of tasks returned")
