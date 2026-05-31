from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.logger import get_logger


logger = get_logger(__name__)
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
ADMIN_USER_FILE = DATA_DIR / "admin_users.json"


DEFAULT_ADMIN_USERS = {
    "admins": [
        {
            "user_id": "hyojina.kim",
            "name": "hyojina.kim",
            "active": True,
        }
    ]
}


class AdminUserRepository:
    """Manage Admin users in a local JSON DB.

    초보자 가이드:
    - Admin 권한은 AD role을 보지 않고 이 저장소의 사용자 목록으로 판단합니다.
    - 운영 DB로 바꾸고 싶으면 이 파일만 먼저 수정하세요.
    """

    def __init__(self) -> None:
        DATA_DIR.mkdir(exist_ok=True)
        if not ADMIN_USER_FILE.exists():
            self._write(DEFAULT_ADMIN_USERS)

    def is_admin(self, user_id: str) -> bool:
        try:
            normalized_user_id = user_id.strip().lower()
            return any(
                item.get("user_id", "").strip().lower() == normalized_user_id
                and item.get("active", False)
                for item in self._read().get("admins", [])
            )
        except Exception as exc:
            logger.exception("Failed to check Admin user safely: %s", exc)
            return False

    def list_admins(self) -> list[dict[str, Any]]:
        return self._read().get("admins", [])

    def _read(self) -> dict[str, Any]:
        try:
            return json.loads(ADMIN_USER_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.exception("Failed to read Admin users safely: %s", exc)
            return DEFAULT_ADMIN_USERS.copy()

    def _write(self, data: dict[str, Any]) -> None:
        try:
            ADMIN_USER_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.exception("Failed to write Admin users safely: %s", exc)
