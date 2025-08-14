from pydantic import BaseModel, Field
from typing import Optional, Literal, Union


class BasePayload(BaseModel):
    doc_id: Optional[str] = Field(
        default=None, description="Custom document ID; auto-generated if missing"
    )


class TextPayload(BasePayload):
    kind: Literal["text"] = "text"
    text: str


class UrlPayload(BasePayload):
    kind: Literal["url"] = "url"
    url: str


IngestRequest = Union[TextPayload, UrlPayload]


class IngestResponse(BaseModel):
    doc_id: str
    chunks: int
    vectors: int
    duration_ms: int
