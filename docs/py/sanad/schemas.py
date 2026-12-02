"""Typed schemas (from Day 2, Labs 2.1–2.3), corrected.

Changes from the lab version:
- `location` is optional. The extraction prompt says "use null when missing", but the lab schema
  required at least 5 characters, so every message without a location failed validation.
- `people_injured` and `immediate_danger` accept null. The prompt says "do not assume", but a plain
  bool forced the model to guess.
"""
import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field

EmergencyType = Literal["medical", "fire", "traffic_accident", "crime", "rescue", "gas_leak", "violence", "other"]
Severity = Literal["low", "medium", "high", "critical"]


class EmergencyMessage(BaseModel):
    emergency_type: EmergencyType
    location: str | None = Field(default=None, min_length=2, max_length=200)
    date: dt.date | None = None
    severity: Severity
    people_injured: bool | None = None
    immediate_danger: bool | None = None
    description: str | None = Field(default=None, max_length=500)


class EmergencyStatusArgs(BaseModel):
    """Arguments of the check_emergency_status tool (Lab 2.3)."""
    emergency_id: str = Field(pattern=r"^EMG-[0-9]{4}$")


class AskRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    received: str | None = Field(default=None, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


class Citation(BaseModel):
    ref: str
    title: str
    sources: list[dict]


class AskReply(BaseModel):
    kind: Literal["emergency_report", "info_question", "off_topic", "needs_human"]
    language: Literal["ar", "en"]
    answer: str
    call_now: list[dict]
    citations: list[Citation]
    abstained: bool
    flags: list[str]
    extraction: EmergencyMessage | None = None
    report_id: str | None = None
    mode: str
    disclosure: str
