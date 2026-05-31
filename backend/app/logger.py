from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT_DIR / "logs"


class DailyAppFileHandler(logging.Handler):
    """Write logs to `logs/app_YYMMDD.log`.

    초보자 가이드:
    - 로그 파일명을 바꾸고 싶으면 `_current_log_path()`만 수정하세요.
    - 다른 모듈은 모두 `get_logger()`만 사용하므로 건드릴 필요가 없습니다.
    """

    def __init__(self) -> None:
        super().__init__()
        LOG_DIR.mkdir(exist_ok=True)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            log_path = self._current_log_path()
            with log_path.open("a", encoding="utf-8") as log_file:
                log_file.write(message + "\n")
        except Exception:
            self.handleError(record)

    def _current_log_path(self) -> Path:
        today = datetime.now().strftime("%y%m%d")
        return LOG_DIR / f"app_{today}.log"


def get_logger(name: str) -> logging.Logger:
    """Return a shared logger with a beginner-friendly default format.

    초보자 가이드:
    - 에러가 나도 프로그램이 갑자기 죽지 않게 하려면 각 모듈에서 이 logger를 사용하세요.
    - print보다 logger를 쓰면 나중에 파일 저장, 운영 모니터링으로 확장하기 쉽습니다.
    """
    logger = logging.getLogger(name)
    root_logger = logging.getLogger()

    if not root_logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
        )

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        file_handler = DailyAppFileHandler()
        file_handler.setFormatter(formatter)

        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(console_handler)
        root_logger.addHandler(file_handler)

    return logger
