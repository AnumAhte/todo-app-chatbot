from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from typing import List


class ConversationResponse(BaseModel):
    """Schema for a single conversation response."""

    id: UUID = Field(..., description="Unique conversation identifier")
    created_at: datetime = Field(..., description="Conversation creation timestamp")
    updated_at: datetime = Field(..., description="Most recent message timestamp")

    model_config = {"from_attributes": True}


class ConversationListResponse(BaseModel):
    """Schema for conversation list response."""

    conversations: List[ConversationResponse] = Field(
        ..., description="List of conversations"
    )
    count: int = Field(..., description="Total number of conversations returned")
