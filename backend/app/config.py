from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"


def load_env_file(path: Path = ENV_FILE) -> None:
    """Load .env values without overwriting already defined environment variables.

    초보자 가이드:
    - API Key, 사내 URL, 사용자 ID 같은 값은 코드에 직접 쓰지 않습니다.
    - 값을 바꾸고 싶으면 `.env` 파일만 수정하세요.
    """
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Settings:
    app_host: str
    app_port: int
    confluence_internal_base_url: str
    current_user_id: str
    current_user_name: str
    llm_api_key: str
    llm_model_name: str
    save_raw_llm_response: bool
    chunk_max_tokens: int


def get_settings() -> Settings:
    load_env_file()
    return Settings(
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=int(os.getenv("APP_PORT", "8000")),
        confluence_internal_base_url=os.getenv(
            "CONFLUENCE_INTERNAL_BASE_URL",
            "http://mirror-confluence.com",
        ),
        current_user_id=os.getenv("CURRENT_USER_ID", "sample.user"),
        current_user_name=os.getenv("CURRENT_USER_NAME", "사용자"),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model_name=os.getenv("LLM_MODEL_NAME", "mock-evaluator"),
        save_raw_llm_response=os.getenv("SAVE_RAW_LLM_RESPONSE", "false").lower() == "true",
        chunk_max_tokens=int(os.getenv("CHUNK_MAX_TOKENS", "6000")),
    )
