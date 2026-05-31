from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from backend.app.logger import get_logger
from backend.app.schemas import EvaluationJob


logger = get_logger(__name__)
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
JOB_FILE = DATA_DIR / "jobs.json"


class JobRepository:
    """Tiny JSON repository for MVP.

    초보자 가이드:
    - DB 저장 방식을 바꾸고 싶으면 이 파일만 수정하세요.
    - service/worker는 `save`, `get`, `list_all`만 사용합니다.
    """

    def __init__(self) -> None:
        DATA_DIR.mkdir(exist_ok=True)
        if not JOB_FILE.exists():
            JOB_FILE.write_text("[]", encoding="utf-8")

    def save(self, job: EvaluationJob) -> None:
        jobs = self.list_all()
        updated = False
        for index, existing in enumerate(jobs):
            if existing.job_id == job.job_id:
                jobs[index] = job
                updated = True
                break
        if not updated:
            jobs.append(job)
        self._write_jobs(jobs)

    def get(self, job_id: str) -> EvaluationJob | None:
        for job in self.list_all():
            if job.job_id == job_id:
                return job
        return None

    def list_all(self) -> list[EvaluationJob]:
        try:
            raw_jobs = json.loads(JOB_FILE.read_text(encoding="utf-8"))
            return [EvaluationJob(**item) for item in raw_jobs]
        except Exception as exc:
            logger.exception("Failed to read jobs safely: %s", exc)
            return []

    def list_by_user(self, user_id: str) -> list[EvaluationJob]:
        return [job for job in self.list_all() if job.user_id == user_id]

    def next_pending(self) -> EvaluationJob | None:
        for job in self.list_all():
            if job.status == "pending":
                return job
        return None

    def _write_jobs(self, jobs: list[EvaluationJob]) -> None:
        try:
            JOB_FILE.write_text(
                json.dumps([asdict(job) for job in jobs], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:
            logger.exception("Failed to write jobs safely: %s", exc)

