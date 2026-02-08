"""
Chat and conversation endpoints for Phase III AI Chatbot.

POST /api/{user_id}/chat — Stateless conversational AI endpoint
GET /api/{user_id}/conversations — List user's conversations

All endpoints require valid JWT authentication and enforce user-scoped data access.

Per Constitution v2.0.0:
- §3 Stateless Backend: Zero in-memory conversation state
- §4 Conversation Persistence: All messages stored in database
- §7 Security & Identity: JWT validated before any operation
"""

import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.auth import get_current_user, verify_user_access
from app.database import get_session
from app.models import Conversation, Message
from app.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationListResponse,
    ConversationResponse,
)
from app.agent.runner import run_agent

logger = logging.getLogger(__name__)

# Bounded context: load last N messages per spec clarification
MAX_CONTEXT_MESSAGES = 50

router = APIRouter(prefix="/api/{user_id}", tags=["chat"])


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user_id: str,
    current_user_id: Annotated[str, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    request: Request,
) -> ConversationListResponse:
    """
    List all conversations for the authenticated user.

    Returns conversations ordered by updated_at descending (most recently active first).
    """
    verify_user_access(
        current_user_id, user_id, request, f"GET /api/{user_id}/conversations"
    )

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    result = await session.execute(statement)
    conversations = result.scalars().all()

    return ConversationListResponse(
        conversations=[
            ConversationResponse.model_validate(c) for c in conversations
        ],
        count=len(conversations),
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    user_id: str,
    chat_request: ChatRequest,
    current_user_id: Annotated[str, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    request: Request,
) -> ChatResponse:
    """
    Process a chat message through the AI agent with MCP tools.

    Implements the stateless conversation flow:
    1. Authenticate and verify user access
    2. Resolve or create conversation
    3. Load last 50 messages from database
    4. Persist user message
    5. Run agent with conversation history + MCP tools
    6. Persist assistant response
    7. Return response + conversation_id
    """
    verify_user_access(
        current_user_id, user_id, request, f"POST /api/{user_id}/chat"
    )

    # Step 2: Resolve or create conversation
    if chat_request.conversation_id:
        conversation = await session.get(Conversation, chat_request.conversation_id)
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        if conversation.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
    else:
        conversation = Conversation(user_id=user_id)
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)

    # Step 3: Load last N messages for context (bounded)
    history_statement = (
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.desc())
        .limit(MAX_CONTEXT_MESSAGES)
    )
    result = await session.execute(history_statement)
    history_messages = list(reversed(result.scalars().all()))

    # Step 4: Persist user message
    user_message = Message(
        user_id=user_id,
        conversation_id=conversation.id,
        role="user",
        content=chat_request.message,
    )
    session.add(user_message)
    await session.commit()

    # Build conversation history for agent (including the new user message)
    messages = [
        {"role": msg.role, "content": msg.content} for msg in history_messages
    ]
    messages.append({"role": "user", "content": chat_request.message})

    # Step 5: Run agent with error handling for OpenAI API failures
    try:
        agent_response = await run_agent(user_id=user_id, messages=messages)
    except Exception as e:
        logger.error(f"Agent execution failed: {type(e).__name__}: {e}")
        agent_response = (
            "I'm having trouble processing your request right now. "
            "Please try again in a moment."
        )

    # Step 6: Persist assistant response
    assistant_message = Message(
        user_id=user_id,
        conversation_id=conversation.id,
        role="assistant",
        content=agent_response,
    )
    session.add(assistant_message)

    # Update conversation timestamp
    conversation.updated_at = datetime.utcnow()
    session.add(conversation)
    await session.commit()

    # Step 7: Return response
    return ChatResponse(
        response=agent_response,
        conversation_id=conversation.id,
    )
