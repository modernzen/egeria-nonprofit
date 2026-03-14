"""Policy brief model."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ReviewStatus(str, Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"


class PolicyBrief(BaseModel):
    """A policy recommendation drafted by the policy agent."""

    id: str
    title: str
    summary: str = Field(default="")
    body: str = Field(default="")
    source_paper_ids: list[str] = Field(default_factory=list)
    status: ReviewStatus = Field(default=ReviewStatus.DRAFT)
    reviewer_notes: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: datetime | None = None
    published_at: datetime | None = None
