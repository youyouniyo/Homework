from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from backend.app.logger import get_logger
from backend.app.schemas import AdminSettings, EvaluationCriterion, ModelConfig, PromptConfig


logger = get_logger(__name__)
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
ADMIN_FILE = DATA_DIR / "admin_config.json"


DEFAULT_ADMIN_DATA = {
    "settings": {
        "save_raw_llm_response": False,
        "raw_response_retention_days": 7,
        "chunk_max_tokens": 6000,
        "comparison_model": "gpt-4.1",
        "grade_boundaries": {"A": 85, "B": 70, "C": 55},
        "timeout_seconds": 90,
        "retry_count": 2,
    },
    "criteria": [
        {
            "criterion_id": "CR-001",
            "name": "구조 명확성",
            "weight": 30,
            "threshold": 70,
            "version": "v2026.05",
            "active": True,
        },
        {
            "criterion_id": "CR-002",
            "name": "검색 친화성",
            "weight": 25,
            "threshold": 70,
            "version": "v2026.05",
            "active": True,
        },
        {
            "criterion_id": "CR-003",
            "name": "표현 일관성",
            "weight": 25,
            "threshold": 70,
            "version": "v2026.05",
            "active": True,
        },
        {
            "criterion_id": "CR-004",
            "name": "표/목록 해석성",
            "weight": 20,
            "threshold": 65,
            "version": "v2026.05",
            "active": True,
        },
    ],
    "prompts": [
        {
            "prompt_id": "PR-001",
            "role": "Evaluator",
            "file_name": "evaluator.md",
            "version": "v2026.05",
            "active": True,
        },
        {
            "prompt_id": "PR-002",
            "role": "Aggregator",
            "file_name": "aggregator.md",
            "version": "v2026.05",
            "active": True,
        },
        {
            "prompt_id": "PR-003",
            "role": "Comparison",
            "file_name": "comparison.md",
            "version": "v2026.05",
            "active": True,
        },
    ],
    "models": [
        {
            "model_id": "MO-001",
            "role": "Evaluator",
            "provider": "internal",
            "model_name": "mock-evaluator",
            "active": True,
            "timeout_seconds": 90,
        },
        {
            "model_id": "MO-002",
            "role": "Aggregator",
            "provider": "internal",
            "model_name": "mock-aggregator",
            "active": True,
            "timeout_seconds": 90,
        },
        {
            "model_id": "MO-003",
            "role": "Comparison",
            "provider": "internal",
            "model_name": "gpt-4.1",
            "active": True,
            "timeout_seconds": 90,
        },
    ],
    "change_logs": [],
}


class AdminRepository:
    """Store Admin configuration in one JSON file.

    초보자 가이드:
    - Admin 설정 저장 방식을 DB로 바꾸고 싶으면 이 파일만 수정하세요.
    - 화면, API, 평가 로직은 이 저장 방식의 내부 구조를 직접 알 필요가 없습니다.
    """

    def __init__(self) -> None:
        DATA_DIR.mkdir(exist_ok=True)
        if not ADMIN_FILE.exists():
            self._write(DEFAULT_ADMIN_DATA)

    def get_settings(self) -> AdminSettings:
        return AdminSettings(**self._read()["settings"])

    def update_settings(self, updates: dict[str, Any]) -> AdminSettings:
        data = self._read()
        data["settings"].update(updates)
        self._append_change_log(data, "settings", updates)
        self._write(data)
        return AdminSettings(**data["settings"])

    def list_criteria(self) -> list[EvaluationCriterion]:
        return [EvaluationCriterion(**item) for item in self._read()["criteria"]]

    def update_criterion(self, criterion_id: str, updates: dict[str, Any]) -> EvaluationCriterion | None:
        data = self._read()
        for item in data["criteria"]:
            if item["criterion_id"] == criterion_id:
                item.update(updates)
                self._append_change_log(data, "criterion", {"criterion_id": criterion_id, **updates})
                self._write(data)
                return EvaluationCriterion(**item)
        return None

    def create_criterion(self, values: dict[str, Any]) -> EvaluationCriterion:
        data = self._read()
        criterion = {
            "criterion_id": self._next_criterion_id(data["criteria"]),
            "name": values.get("name", "New criterion"),
            "weight": int(values.get("weight", 0)),
            "threshold": int(values.get("threshold", 70)),
            "version": values.get("version", "draft"),
            "active": bool(values.get("active", False)),
        }
        data["criteria"].append(criterion)
        self._append_change_log(data, "criterion", {"action": "create", **criterion})
        self._write(data)
        return EvaluationCriterion(**criterion)

    def list_prompts(self) -> list[PromptConfig]:
        return [PromptConfig(**item) for item in self._read()["prompts"]]

    def update_prompt(self, prompt_id: str, updates: dict[str, Any]) -> PromptConfig | None:
        data = self._read()
        for item in data["prompts"]:
            if item["prompt_id"] == prompt_id:
                item.update(updates)
                self._append_change_log(data, "prompt", {"prompt_id": prompt_id, **updates})
                self._write(data)
                return PromptConfig(**item)
        return None

    def list_models(self) -> list[ModelConfig]:
        return [ModelConfig(**item) for item in self._read()["models"]]

    def update_model(self, model_id: str, updates: dict[str, Any]) -> ModelConfig | None:
        data = self._read()
        for item in data["models"]:
            if item["model_id"] == model_id:
                item.update(updates)
                self._append_change_log(data, "model", {"model_id": model_id, **updates})
                self._write(data)
                return ModelConfig(**item)
        return None

    def list_change_logs(self) -> list[dict[str, Any]]:
        return self._read().get("change_logs", [])

    def _read(self) -> dict[str, Any]:
        try:
            return json.loads(ADMIN_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.exception("Failed to read Admin config safely: %s", exc)
            return DEFAULT_ADMIN_DATA.copy()

    def _write(self, data: dict[str, Any]) -> None:
        try:
            ADMIN_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.exception("Failed to write Admin config safely: %s", exc)

    def _append_change_log(self, data: dict[str, Any], target: str, changes: dict[str, Any]) -> None:
        data.setdefault("change_logs", []).append({"target": target, "changes": changes})

    def _next_criterion_id(self, criteria: list[dict[str, Any]]) -> str:
        max_number = 0
        for item in criteria:
            raw_id = str(item.get("criterion_id", ""))
            if raw_id.startswith("CR-") and raw_id[3:].isdigit():
                max_number = max(max_number, int(raw_id[3:]))
        return f"CR-{max_number + 1:03d}"
