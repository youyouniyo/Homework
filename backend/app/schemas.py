from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvaluationRequest:
    url: str
    is_retry: bool = False
    source_job_id: str | None = None


@dataclass
class EvaluationJob:
    job_id: str
    user_id: str
    user_name: str
    input_url: str
    internal_url: str
    status: str
    progress: int = 0
    result: dict[str, Any] = field(default_factory=dict)
    error_message: str = ""


@dataclass
class AdminSettings:
    save_raw_llm_response: bool
    raw_response_retention_days: int
    chunk_max_tokens: int
    comparison_model: str
    grade_boundaries: dict[str, int]
    timeout_seconds: int
    retry_count: int


@dataclass
class EvaluationCriterion:
    criterion_id: str
    name: str
    weight: int
    threshold: int
    version: str
    active: bool


@dataclass
class PromptConfig:
    prompt_id: str
    role: str
    file_name: str
    version: str
    active: bool


@dataclass
class ModelConfig:
    model_id: str
    role: str
    provider: str
    model_name: str
    active: bool
    timeout_seconds: int
