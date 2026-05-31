from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.app.config import Settings
from backend.app.logger import get_logger


logger = get_logger(__name__)


@dataclass
class LLMResult:
    parsed: dict[str, Any]
    raw: str


class LLMClient:
    """LLM call boundary.

    초보자 가이드:
    - 실제 OpenAI/Azure/사내 LLM 호출로 바꾸고 싶으면 이 파일만 수정하세요.
    - 다른 서비스 파일은 `evaluate()` 메서드만 호출하므로 영향을 적게 받습니다.
    """

    def __init__(self, settings: Settings):
        self.settings = settings

    def evaluate(self, prompt: str, content: str, role: str) -> LLMResult:
        try:
            if not self.settings.llm_api_key:
                return self._mock_evaluate(content=content, role=role)

            # 실제 LLM 연동은 이 블록에만 구현합니다.
            # 예: requests/httpx로 사내 LLM API 호출 후 JSON을 파싱합니다.
            logger.info("LLM API key is set, but real provider call is not implemented yet.")
            return self._mock_evaluate(content=content, role=role)
        except Exception as exc:
            logger.exception("LLM evaluation failed safely: %s", exc)
            return LLMResult(
                parsed={
                    "score": 0,
                    "grade": "N/A",
                    "summary": "LLM 평가 중 오류가 발생했습니다.",
                    "suggestions": [],
                    "risks": ["LLM 호출 실패"],
                },
                raw=str(exc),
            )

    def _mock_evaluate(self, content: str, role: str) -> LLMResult:
        length_bonus = min(len(content) // 300, 10)
        base_score = 72 + length_bonus
        grade = "A" if base_score >= 85 else "B" if base_score >= 70 else "C"
        parsed = {
            "score": base_score,
            "grade": grade,
            "summary": f"{role} 기준으로 문서 구조와 표현을 점검했습니다.",
            "suggestions": [
                {
                    "id": "S-001",
                    "title": "핵심 결론을 문서 상단에 요약",
                    "risk": "AI가 긴 문서에서 목적을 늦게 파악할 수 있습니다.",
                    "before": "프로젝트 배경 설명 후 결론을 제시합니다.",
                    "after": "문서 상단에 목적, 결론, 후속 액션을 먼저 제시합니다.",
                },
                {
                    "id": "S-002",
                    "title": "표 제목과 컬럼 의미 보강",
                    "risk": "표의 의미가 불명확하면 검색/요약 품질이 낮아집니다.",
                    "before": "상태 / 담당 / 일정",
                    "after": "작업 상태 / 담당 부서 / 완료 예정일",
                },
            ],
            "risks": ["요약 위치가 늦음", "표 컬럼 의미가 일부 모호함"],
        }
        return LLMResult(parsed=parsed, raw=str(parsed))

