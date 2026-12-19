from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TicketCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"

    @field_validator("subject", "description", mode="before")
    @classmethod
    def trim_required_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class TicketStatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"]


class TicketResponse(BaseModel):
    id: int
    subject: str
    description: str
    priority: Literal["low", "normal", "high", "urgent"]
    status: Literal["open", "in_progress", "resolved", "closed"]
