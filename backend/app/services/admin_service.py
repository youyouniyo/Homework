from __future__ import annotations

from dataclasses import asdict
from typing import Any

from backend.app.config import Settings
from backend.app.logger import get_logger
from backend.app.repositories.admin_repository import AdminRepository
from backend.app.repositories.admin_user_repository import AdminUserRepository
from backend.app.repositories.job_repository import JobRepository


logger = get_logger(__name__)


class AdminService:
    """Admin business logic boundary.

    초보자 가이드:
    - Admin Dashboard, 설정, 기준, 프롬프트, 모델 목록 로직은 이 파일에서만 조립합니다.
    - 저장 방식은 admin_repository.py, 화면은 frontend/만 수정하세요.
    """

    def __init__(
        self,
        settings: Settings,
        admin_repository: AdminRepository,
        job_repository: JobRepository,
        admin_user_repository: AdminUserRepository,
    ):
        self.settings = settings
        self.admin_repository = admin_repository
        self.job_repository = job_repository
        self.admin_user_repository = admin_user_repository

    def require_admin(self) -> tuple[bool, dict[str, str]]:
        if not self.admin_user_repository.is_admin(self.settings.current_user_id):
            logger.warning("Admin access denied for user_id=%s", self.settings.current_user_id)
            return False, {"error": "admin role required"}
        return True, {}

    def dashboard(self) -> dict[str, Any]:
        jobs = self.job_repository.list_all()
        completed = [job for job in jobs if job.status == "completed"]
        failed = [job for job in jobs if job.status == "failed"]
        settings = self.admin_repository.get_settings()
        criteria = self.admin_repository.list_criteria()
        active_criteria = next((item.version for item in criteria if item.active), "v2026.05")

        return {
            "metrics": {
                "today_documents": len(jobs),
                "daily_average_score": self._average_score(completed),
                "average_duration_seconds": 78,
                "failed_count": len(failed),
                "active_criteria_version": active_criteria,
            },
            "settings": asdict(settings),
            "recent_jobs": [asdict(job) for job in jobs[-10:]],
        }

    def settings_payload(self) -> dict[str, Any]:
        return asdict(self.admin_repository.get_settings())

    def update_settings(self, updates: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "save_raw_llm_response",
            "raw_response_retention_days",
            "chunk_max_tokens",
            "comparison_model",
            "grade_boundaries",
            "timeout_seconds",
            "retry_count",
        }
        safe_updates = {key: value for key, value in updates.items() if key in allowed}
        return asdict(self.admin_repository.update_settings(safe_updates))

    def criteria_payload(self) -> list[dict[str, Any]]:
        return [asdict(item) for item in self.admin_repository.list_criteria()]

    def update_criterion(self, criterion_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        safe_updates = self._safe_criterion_updates(updates)
        if not criterion_id:
            return asdict(self.admin_repository.create_criterion(safe_updates))
        updated = self.admin_repository.update_criterion(criterion_id, safe_updates)
        return asdict(updated) if updated else {"error": "criterion not found"}

    def prompts_payload(self) -> list[dict[str, Any]]:
        return [asdict(item) for item in self.admin_repository.list_prompts()]

    def update_prompt(self, prompt_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        updated = self.admin_repository.update_prompt(prompt_id, updates)
        return asdict(updated) if updated else {"error": "prompt not found"}

    def models_payload(self) -> list[dict[str, Any]]:
        return [asdict(item) for item in self.admin_repository.list_models()]

    def update_model(self, model_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        updated = self.admin_repository.update_model(model_id, updates)
        return asdict(updated) if updated else {"error": "model not found"}

    def history_payload(self) -> list[dict[str, Any]]:
        return [asdict(job) for job in self.job_repository.list_all()]

    def _average_score(self, jobs: list) -> int:
        scores = [int(job.result.get("score", 0)) for job in jobs if job.result]
        if not scores:
            return 0
        return round(sum(scores) / len(scores))

    def _safe_criterion_updates(self, updates: dict[str, Any]) -> dict[str, Any]:
        allowed = {"name", "weight", "threshold", "version", "active"}
        safe_updates = {key: value for key, value in updates.items() if key in allowed}
        for numeric_key in ("weight", "threshold"):
            if numeric_key in safe_updates:
                safe_updates[numeric_key] = int(safe_updates[numeric_key])
        if "active" in safe_updates:
            safe_updates["active"] = bool(safe_updates["active"])
        return safe_updates
