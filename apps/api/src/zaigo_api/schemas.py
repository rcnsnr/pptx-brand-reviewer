from __future__ import annotations

from datetime import datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field


class APIErrorDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    reason: str


class APIError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: list[APIErrorDetail] = Field(default_factory=list)
    retryable: bool = False


class Meta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    timestamp: datetime


T = TypeVar("T")


class Envelope(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")

    data: T | None
    error: APIError | None
    meta: Meta


class HealthData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: str
    version: str


class BrandRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_key: str
    title: str
    category: str
    description: str
    severity: Literal["low", "medium", "high"]


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_id: str
    rule_key: str
    title: str
    summary: str
    severity: Literal["low", "medium", "high"]
    confidence: float = Field(ge=0.0, le=1.0)
    slide_number: int | None = None
    evidence: list[str] = Field(default_factory=list)
    brand_rule: BrandRule


class SlideAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slide_number: int = Field(ge=1)
    title: str | None = None
    text_fragments: list[str] = Field(default_factory=list)
    notes_present: bool = False
    shape_count: int = 0
    table_count: int = 0
    findings: list[Finding] = Field(default_factory=list)


class ReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_id: str
    decision: Literal["accepted", "rejected"]
    reviewer_comment: str | None = None
    reviewed_at: datetime | None = None


class DeckAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deck_id: str
    original_filename: str
    uploaded_at: datetime
    file_size_bytes: int
    slide_count: int
    analysis_status: Literal["received", "parsed", "analyzed", "failed"]
    slides: list[SlideAnalysis] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
