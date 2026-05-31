from __future__ import annotations

from collections.abc import Callable
from typing import Any

from backend.app.logger import get_logger


logger = get_logger(__name__)


class ToolRunner:
    """Safe tool execution boundary.

    초보자 가이드:
    - Confluence 조회, HTML 정제, 외부 API 호출 같은 도구 실행은 이 파일을 거치게 만듭니다.
    - 도구 하나가 실패해도 전체 평가가 바로 죽지 않도록 try-except로 감쌉니다.
    """

    def run(self, tool_name: str, func: Callable[..., Any], **kwargs: Any) -> Any | None:
        try:
            logger.info("Running tool: %s", tool_name)
            return func(**kwargs)
        except Exception as exc:
            logger.exception("Tool failed safely: %s / %s", tool_name, exc)
            return None

