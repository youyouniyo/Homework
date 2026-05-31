from __future__ import annotations

from pathlib import Path

from backend.app.logger import get_logger


logger = get_logger(__name__)
PROMPT_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(prompt_name: str) -> str:
    """Load one prompt markdown file.

    초보자 가이드:
    - LLM에게 줄 역할/평가 기준을 바꾸고 싶으면 Python 코드를 수정하지 마세요.
    - `backend/app/prompts/*.md` 파일만 수정하면 됩니다.
    """
    prompt_path = PROMPT_DIR / prompt_name
    try:
        return prompt_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.error("Prompt file not found: %s", prompt_path)
    except OSError as exc:
        logger.exception("Failed to read prompt file: %s", exc)
    return ""

