from sqlmodel import SQLModel, Field
from datetime import datetime
from uuid import UUID, uuid4


class Message(SQLModel, table=True):
    """
    Message entity representing a single message within a conversation.

    Constraints:
    - role must be "user" or "assistant"
    - Messages are ordered by created_at within a conversation
    - Both user and assistant messages are persisted
    - Messages are user-scoped; no cross-user access permitted
    """

    __tablename__ = "messages"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: str = Field(max_length=32, index=True, nullable=False)
    conversation_id: UUID = Field(index=True, nullable=False, foreign_key="conversations.id")
    role: str = Field(max_length=20, nullable=False)  # "user" or "assistant"
    content: str = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
