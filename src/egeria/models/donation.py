"""Donation model."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DonationType(str, Enum):
    ONE_TIME = "one_time"
    RECURRING = "recurring"


class Donation(BaseModel):
    """A donation tracked through Stripe / Granite City Foundation."""

    id: str
    stripe_payment_link_id: str = Field(default="")
    stripe_session_id: str = Field(default="")
    amount_cents: int
    currency: str = Field(default="usd")
    donor_email: str = Field(default="")
    donor_name: str = Field(default="")
    donation_type: DonationType = Field(default=DonationType.ONE_TIME)
    campaign: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
