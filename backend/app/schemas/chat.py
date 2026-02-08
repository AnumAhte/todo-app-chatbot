from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional


class ChatRequest(BaseModel):
    """Schema for chat message request."""

    message: str = Field(
        ...,
        min_length=1,
        description="The user's natural language input"
    )
    conversation_id: Optional[UUID] = Field(
        None,
        description="Existing conversation to continue; omit to create a new one"
    )


class ChatResponse(BaseModel):
    """Schema for chat message response."""

    response: str = Field(
        ...,
        description="The assistant's natural language reply"
    )
    conversation_id: UUID = Field(
        ...,
        description="The conversation ID (new or existing)"
    )
