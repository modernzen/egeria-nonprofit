"""Event model."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Event(BaseModel):
    """An event managed through Lu.ma."""

    id: str
    luma_event_id: str = Field(default="")
    title: str
    description: str = Field(default="")
    start_time: datetime | None = None
    end_time: datetime | None = None
    location: str = Field(default="")
    url: str = Field(default="")
    cover_image_url: str = Field(default="")
    capacity: int | None = None
    rsvp_count: int = Field(default=0)
    donation_link: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
