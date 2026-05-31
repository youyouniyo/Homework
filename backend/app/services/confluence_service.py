from __future__ import annotations

from urllib.parse import urlparse, urlunparse

from backend.app.config import Settings
from backend.app.logger import get_logger


logger = get_logger(__name__)


class ConfluenceService:
    """Confluence integration boundary.

    초보자 가이드:
    - URL 변환 규칙이나 Confluence Python API Package 연동은 이 파일만 수정하세요.
    - 다른 파일에서 URL 문자열을 직접 바꾸지 않도록 합니다.
    """

    def __init__(self, settings: Settings):
        self.settings = settings

    def to_internal_url(self, input_url: str) -> str:
        try:
            source = urlparse(input_url)
            internal_base = urlparse(self.settings.confluence_internal_base_url)
            return urlunparse(
                (
                    internal_base.scheme,
                    internal_base.netloc,
                    source.path,
                    "",
                    source.query,
                    "",
                )
            )
        except Exception as exc:
            logger.exception("Failed to convert URL safely: %s", exc)
            return input_url

    def fetch_page(self, internal_url: str) -> dict[str, str]:
        try:
            # 실제 Confluence API 연동은 이 함수 안에서만 구현합니다.
            return {
                "title": "AI Friendly Document Agent 설계 문서",
                "url": internal_url,
                "html": """
                <h1>AI Friendly Document Agent 설계 문서</h1>
                <p>이 문서는 Confluence 문서를 AI-readable하게 평가하는 시스템의 설계 내용을 설명합니다.</p>
                <h2>평가 흐름</h2>
                <p>사용자가 URL을 입력하면 문서를 수집하고 여러 LLM 평가 결과를 통합합니다.</p>
                <table><tr><th>항목</th><th>설명</th></tr><tr><td>구조</td><td>문서 구조의 명확성</td></tr></table>
                """,
            }
        except Exception as exc:
            logger.exception("Failed to fetch Confluence page safely: %s", exc)
            return {"title": "조회 실패", "url": internal_url, "html": ""}

