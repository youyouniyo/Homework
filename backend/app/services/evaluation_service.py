from __future__ import annotations

import json
import uuid
from dataclasses import asdict

from backend.app.config import Settings
from backend.app.llm_client import LLMClient
from backend.app.logger import get_logger
from backend.app.prompt_loader import load_prompt
from backend.app.repositories.admin_repository import AdminRepository
from backend.app.repositories.job_repository import JobRepository
from backend.app.schemas import EvaluationJob, EvaluationRequest
from backend.app.services.chunk_service import ChunkService
from backend.app.services.confluence_service import ConfluenceService
from backend.app.tool_runner import ToolRunner


logger = get_logger(__name__)


class EvaluationService:
    """Main evaluation workflow.

    초보자 가이드:
    - 평가 순서를 바꾸고 싶으면 이 파일을 보세요.
    - 단, URL 변환은 confluence_service.py, LLM 호출은 llm_client.py, 프롬프트는 prompts/*.md에서 수정합니다.
    """

    def __init__(
        self,
        settings: Settings,
        repository: JobRepository,
        admin_repository: AdminRepository | None = None,
    ):
        self.settings = settings
        self.repository = repository
        self.admin_repository = admin_repository or AdminRepository()
        self.confluence = ConfluenceService(settings)
        self.chunker = ChunkService(settings.chunk_max_tokens)
        self.llm = LLMClient(settings)
        self.tools = ToolRunner()

    def create_job(self, request: EvaluationRequest) -> EvaluationJob:
        internal_url = self.confluence.to_internal_url(request.url)
        job = EvaluationJob(
            job_id=str(uuid.uuid4()),
            user_id=self.settings.current_user_id,
            user_name=self.settings.current_user_name,
            input_url=request.url,
            internal_url=internal_url,
            status="pending",
            progress=0,
        )
        self.repository.save(job)
        return job

    def run_job(self, job: EvaluationJob) -> EvaluationJob:
        try:
            job.status = "running"
            job.progress = 10
            self.repository.save(job)

            page = self.tools.run("fetch_confluence_page", self.confluence.fetch_page, internal_url=job.internal_url)
            if not page:
                raise RuntimeError("Confluence page fetch failed")

            job.progress = 30
            self.repository.save(job)

            chunks = self.chunker.split(page["html"])
            evaluator_prompt = self._build_evaluator_prompt()
            aggregator_prompt = load_prompt("aggregator.md")

            evaluator_results = []
            for index, chunk in enumerate(chunks):
                result = self.llm.evaluate(evaluator_prompt, chunk, role=f"Evaluator-{index + 1}")
                evaluator_results.append(result.parsed)

            job.progress = 70
            self.repository.save(job)

            aggregate_input = str(evaluator_results)
            aggregate = self.llm.evaluate(aggregator_prompt, aggregate_input, role="Aggregator")

            job.status = "completed"
            job.progress = 100
            job.result = {
                "page_title": page["title"],
                "page_url": page["url"],
                "summary": aggregate.parsed.get("summary", ""),
                "score": aggregate.parsed.get("score", 0),
                "grade": aggregate.parsed.get("grade", "N/A"),
                "suggestions": aggregate.parsed.get("suggestions", []),
                "risks": aggregate.parsed.get("risks", []),
            }
            self.repository.save(job)
            return job
        except Exception as exc:
            logger.exception("Evaluation job failed safely: %s", exc)
            job.status = "failed"
            job.error_message = str(exc)
            self.repository.save(job)
            return job

    def _build_evaluator_prompt(self) -> str:
        criteria = [
            asdict(item)
            for item in self.admin_repository.list_criteria()
            if item.active
        ]
        criteria_json = json.dumps(criteria, ensure_ascii=False, indent=2)
        return (
            f"{load_prompt('evaluator.md')}\n\n"
            "## Active Evaluation Criteria\n\n"
            "Use the following Admin-managed criteria as the scoring rubric. "
            "Respect each item's weight, threshold, version, and active state.\n\n"
            f"```json\n{criteria_json}\n```"
        )
