"""Pydantic contracts for the public v1 API."""

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class ChatRequest(BaseModel):
    conversation_id: int | None = Field(default=None, ge=1)
    message: str = Field(min_length=1, max_length=4000)
    language: Literal["auto", "tn", "ar-TN", "ar", "fr-FR", "fr", "en-US", "en"] = "auto"


class Citation(BaseModel):
    document_id: str
    chunk_id: str
    title: str
    url: HttpUrl | None = None
    excerpt: str
    channel: Literal["lexical", "semantic", "hybrid"]
    score: float = Field(ge=0)


class FeedbackRequest(BaseModel):
    message_id: int = Field(ge=1)
    category: Literal[
        "helpful", "incorrect", "irrelevant", "missing_information",
        "broken_source", "language_problem"
    ]
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: str = Field(pattern=r"^(fr-FR|fr|ar-TN|ar)$")
