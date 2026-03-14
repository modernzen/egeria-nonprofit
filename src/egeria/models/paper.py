"""Research paper model."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Paper(BaseModel):
    """A research paper discovered from arXiv, Semantic Scholar, or OpenAlex."""

    id: str = Field(description="Internal ID (source:external_id)")
    title: str
    authors: list[str] = Field(default_factory=list)
    abstract: str = Field(default="")
    url: str = Field(default="")
    source: str = Field(description="arXiv, semantic_scholar, or openalex")
    external_id: str = Field(description="ID in the source system")
    published_date: datetime | None = None
    categories: list[str] = Field(default_factory=list)
    citation_count: int = Field(default=0)
    relevance_score: float = Field(default=0.0)
    summary: str = Field(default="", description="Agent-generated summary")
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
