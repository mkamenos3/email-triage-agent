"""Data models shared across the pipeline."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    NEEDS_ATTENTION = "needs_attention"
    GOOD_TO_NOTE = "good_to_note"
    MARKETING = "marketing"


class Email(BaseModel):
    id: str
    thread_id: str
    sender: str
    subject: str
    snippet: str
    received_at: str  # ISO 8601
    body: str = ""


class Triaged(BaseModel):
    """One email after triage. Returned by the classifier for every input email."""

    id: str = Field(description="The id of the email this triage result is for")
    category: Category
    summary: str = Field(description="One line, max ~15 words: who, what, and deadline if any")
    deadline: str | None = Field(default=None, description="ISO date if the email states a deadline, else null")


class TriageBatch(BaseModel):
    results: list[Triaged]
