from __future__ import annotations

import json
import sys
from dataclasses import asdict
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from backend.app.config import get_settings
from backend.app.logger import get_logger
from backend.app.repositories.admin_repository import AdminRepository
from backend.app.repositories.admin_user_repository import AdminUserRepository
from backend.app.repositories.job_repository import JobRepository
from backend.app.schemas import EvaluationRequest
from backend.app.services.admin_service import AdminService
from backend.app.services.evaluation_service import EvaluationService


logger = get_logger(__name__)
FRONTEND_DIR = ROOT_DIR / "frontend"


settings = get_settings()
repository = JobRepository()
admin_repository = AdminRepository()
admin_user_repository = AdminUserRepository()
evaluation_service = EvaluationService(settings, repository, admin_repository)
admin_service = AdminService(settings, admin_repository, repository, admin_user_repository)


class AppHandler(SimpleHTTPRequestHandler):
    """Tiny HTTP server for beginner-friendly local development.

    초보자 가이드:
    - 화면 파일은 frontend/를 수정합니다.
    - API 주소를 추가해야 할 때만 이 파일의 do_GET/do_POST를 수정하세요.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def do_GET(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path == "/api/me":
                return self._json(
                    {
                        "user_id": settings.current_user_id,
                        "user_name": settings.current_user_name,
                        "is_admin": admin_user_repository.is_admin(settings.current_user_id),
                    }
                )
            if parsed.path == "/api/history":
                jobs = repository.list_by_user(settings.current_user_id)
                return self._json([asdict(job) for job in jobs])
            if parsed.path == "/api/job":
                job_id = parse_qs(parsed.query).get("job_id", [""])[0]
                job = repository.get(job_id)
                return self._json(asdict(job) if job else {"error": "job not found"}, status=200 if job else 404)
            if parsed.path.startswith("/api/admin"):
                return self._handle_admin_get(parsed.path)
            return super().do_GET()
        except Exception as exc:
            logger.exception("GET request failed safely: %s", exc)
            return self._json({"error": "server error"}, status=500)

    def do_POST(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path == "/api/evaluations":
                body = self._read_json()
                job = evaluation_service.create_job(EvaluationRequest(url=body.get("url", "")))
                return self._json(asdict(job), status=201)
            if parsed.path.startswith("/api/admin"):
                return self._handle_admin_post(parsed.path)
            return self._json({"error": "not found"}, status=404)
        except Exception as exc:
            logger.exception("POST request failed safely: %s", exc)
            return self._json({"error": "server error"}, status=500)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8") if length else "{}"
        return json.loads(raw_body)

    def _json(self, payload, status: int = 200) -> None:
        response = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def _handle_admin_get(self, path: str) -> None:
        ok, error = admin_service.require_admin()
        if not ok:
            return self._json(error, status=403)

        routes = {
            "/api/admin/dashboard": admin_service.dashboard,
            "/api/admin/settings": admin_service.settings_payload,
            "/api/admin/criteria": admin_service.criteria_payload,
            "/api/admin/prompts": admin_service.prompts_payload,
            "/api/admin/models": admin_service.models_payload,
            "/api/admin/history": admin_service.history_payload,
        }
        handler = routes.get(path)
        if not handler:
            return self._json({"error": "admin route not found"}, status=404)
        return self._json(handler())

    def _handle_admin_post(self, path: str) -> None:
        ok, error = admin_service.require_admin()
        if not ok:
            return self._json(error, status=403)

        body = self._read_json()
        if path == "/api/admin/settings":
            return self._json(admin_service.update_settings(body))
        if path == "/api/admin/criteria":
            return self._json(admin_service.update_criterion(body.get("criterion_id", ""), body))
        if path == "/api/admin/prompts":
            return self._json(admin_service.update_prompt(body.get("prompt_id", ""), body))
        if path == "/api/admin/models":
            return self._json(admin_service.update_model(body.get("model_id", ""), body))
        return self._json({"error": "admin route not found"}, status=404)


def run_server() -> None:
    server = ThreadingHTTPServer((settings.app_host, settings.app_port), AppHandler)
    logger.info("Server running at http://%s:%s", settings.app_host, settings.app_port)
    server.serve_forever()


if __name__ == "__main__":
    run_server()
