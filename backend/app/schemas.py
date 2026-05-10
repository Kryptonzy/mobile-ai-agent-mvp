from typing import Any, Literal

from pydantic import BaseModel, Field


Intent = Literal["phone", "task", "rag", "mixed", "unknown"]


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, Any]
    result: dict[str, Any]


class RagSource(BaseModel):
    title: str
    source: str
    chunk_id: str
    content: str
    score: float | None = None


class SelfCheckResult(BaseModel):
    passed: bool
    reason: str
    retry_query: str | None = None
    attempts: int = 0


class ChatResponse(BaseModel):
    answer: str
    intent: Intent
    route_trace: list[str]
    tool_calls: list[ToolCallRecord]
    rag_sources: list[RagSource]
    self_check: SelfCheckResult | None = None
    state_snapshot: dict[str, Any]


class ReindexResponse(BaseModel):
    document_count: int
    chunk_count: int
    collection_name: str
    mode: Literal["chroma", "keyword"]

