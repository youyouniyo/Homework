from __future__ import annotations

import time
from pathlib import Path
import sys


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from backend.app.config import get_settings
from backend.app.logger import get_logger
from backend.app.repositories.job_repository import JobRepository
from backend.app.services.evaluation_service import EvaluationService


logger = get_logger(__name__)


def run_once() -> None:
    """Process one pending job.

    초보자 가이드:
    - Worker 개수를 늘리거나 Queue를 바꾸고 싶으면 이 파일에서 시작하세요.
    - 평가 상세 로직은 evaluation_service.py에 있으므로 여기서는 호출만 합니다.
    """
    settings = get_settings()
    repository = JobRepository()
    service = EvaluationService(settings, repository)
    job = repository.next_pending()
    if not job:
        logger.info("No pending job.")
        return
    service.run_job(job)


def run_loop(interval_seconds: int = 5) -> None:
    while True:
        try:
            run_once()
        except Exception as exc:
            logger.exception("Worker loop failed safely: %s", exc)
        time.sleep(interval_seconds)


if __name__ == "__main__":
    run_loop()

