"""Environment variable loading and validation."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class Config(BaseModel):
    """Application configuration loaded from environment variables."""

    anthropic_api_key: str = Field(default="")
    stripe_secret_key: str = Field(default="")
    luma_api_key: str = Field(default="")
    semantic_scholar_api_key: str = Field(default="")
    db_path: Path = Field(default=Path("./egeria.db"))

    # Email
    email_smtp_host: str = Field(default="")
    email_smtp_port: int = Field(default=587)
    email_address: str = Field(default="")
    email_password: str = Field(default="")

    @classmethod
    def from_env(cls) -> Config:
        return cls(
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            stripe_secret_key=os.getenv("STRIPE_SECRET_KEY", ""),
            luma_api_key=os.getenv("LUMA_API_KEY", ""),
            semantic_scholar_api_key=os.getenv("SEMANTIC_SCHOLAR_API_KEY", ""),
            db_path=Path(os.getenv("EGERIA_DB_PATH", "./egeria.db")),
            email_smtp_host=os.getenv("EMAIL_SMTP_HOST", ""),
            email_smtp_port=int(os.getenv("EMAIL_SMTP_PORT", "587")),
            email_address=os.getenv("EMAIL_ADDRESS", ""),
            email_password=os.getenv("EMAIL_PASSWORD", ""),
        )

    def validate_required(self, *keys: str) -> list[str]:
        """Return list of missing required config keys."""
        missing = []
        for key in keys:
            if not getattr(self, key, ""):
                missing.append(key)
        return missing


config = Config.from_env()
