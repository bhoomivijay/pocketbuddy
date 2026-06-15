"""
Pydantic schemas for Buddy Chat module.
"""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class ChatRole(str, Enum):
    user = "user"
    assistant = "assistant"


class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1)


class ChatMessageResponse(BaseModel):
    id: str
    user_id: str
    role: ChatRole
    content: str
    created_at: datetime


class ChatSuggestion(BaseModel):
    text: str
