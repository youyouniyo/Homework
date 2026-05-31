from __future__ import annotations

import re

from backend.app.logger import get_logger


logger = get_logger(__name__)


class ChunkService:
    """Split a long document into safe chunks.

    초보자 가이드:
    - Chunk 길이 기준을 바꾸고 싶으면 이 파일만 수정하세요.
    - LLM 호출 파일이나 화면 파일을 수정할 필요가 없습니다.
    """

    def __init__(self, max_tokens: int):
        self.max_tokens = max_tokens

    def split(self, html: str) -> list[str]:
        try:
            plain_text = re.sub(r"<[^>]+>", " ", html)
            words = plain_text.split()
            if not words:
                return [""]

            # MVP에서는 토큰을 정확히 세지 않고 단어 수로 안전하게 근사합니다.
            max_words = max(200, self.max_tokens // 2)
            chunks = []
            for start in range(0, len(words), max_words):
                chunks.append(" ".join(words[start : start + max_words]))
            return chunks
        except Exception as exc:
            logger.exception("Failed to split chunks safely: %s", exc)
            return [html]

