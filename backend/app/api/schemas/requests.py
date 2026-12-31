from typing import Literal

from pydantic import BaseModel, Field


class ConnectRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1000)
    consent: bool


class OverrideRequest(BaseModel):
    domain: str = Field(min_length=3, max_length=253)
    category: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class GoalRequest(BaseModel):
    category: str
    direction: Literal["at_most", "at_least"]
    minutes_per_day: float = Field(gt=0, le=1440)


class PdfRequest(BaseModel):
    report: "ReportBody"
    mode: str = Field(max_length=200)


class ReportBody(BaseModel):
    summary: str
    problems: list[str]
    distractions: list[str]
    positives: list[str]
    recommendations: list[str]
    short_term_plan: list[str]
    long_term_plan: list[str]


PdfRequest.model_rebuild()
