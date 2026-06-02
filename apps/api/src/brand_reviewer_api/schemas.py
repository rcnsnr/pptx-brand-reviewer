from __future__ import annotations

from datetime import datetime
from typing import Literal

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


class Envelope[T](BaseModel):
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


class BoundingBoxEmu(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: int = Field(ge=0)
    y: int = Field(ge=0)
    cx: int = Field(ge=0)
    cy: int = Field(ge=0)


class TextBlockAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    block_id: str
    text: str
    paragraphs: list[str] = Field(default_factory=list)
    explicit_line_count: int = Field(ge=0)
    placeholder_type: str | None = None
    bbox_emu: BoundingBoxEmu | None = None


class TableCellAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    row_index: int = Field(ge=0)
    column_index: int = Field(ge=0)
    text: str


class TableRowAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    row_index: int = Field(ge=0)
    cells: list[TableCellAnalysis] = Field(default_factory=list)


class TableAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    table_index: int = Field(ge=0)
    rows: list[TableRowAnalysis] = Field(default_factory=list)


class ChartAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chart_index: int = Field(ge=0)
    relationship_id: str
    target: str | None = None


class SlideThumbnail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["rendered", "unavailable", "failed"]
    content_type: str | None = None
    width_px: int | None = Field(default=None, ge=1)
    height_px: int | None = Field(default=None, ge=1)
    data_url: str | None = None
    error_code: str | None = None


class SlideAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slide_number: int = Field(ge=1)
    title: str | None = None
    text_fragments: list[str] = Field(default_factory=list)
    text_blocks: list[TextBlockAnalysis] = Field(default_factory=list)
    tables: list[TableAnalysis] = Field(default_factory=list)
    charts: list[ChartAnalysis] = Field(default_factory=list)
    source_note_candidates: list[str] = Field(default_factory=list)
    thumbnail: SlideThumbnail | None = None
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
