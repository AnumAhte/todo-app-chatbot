from sqlmodel import SQLModel, Field
from datetime import datetime
from uuid import UUID, uuid4


class Conversation(SQLModel, table=True):
    """
    Conversation entity representing a chat session between a user and the AI assistant.

    Constraints:
    - user_id: Better Auth user ID (string format), indexed for fast lookups
    - A user may have multiple conversations
    - Conversations are user-scoped; no cross-user access permitted
    """

    __tablename__ = "conversations"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: str = Field(max_length=32, index=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
