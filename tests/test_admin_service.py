import unittest

from backend.app.config import Settings
from backend.app.repositories.admin_repository import AdminRepository
from backend.app.repositories.admin_user_repository import AdminUserRepository
from backend.app.repositories.job_repository import JobRepository
from backend.app.services.admin_service import AdminService


class AdminServiceTest(unittest.TestCase):
    def test_non_admin_user_is_denied(self):
        settings = self._settings(user_id="user01", user_name="사용자")
        service = AdminService(settings, AdminRepository(), JobRepository(), AdminUserRepository())

        ok, error = service.require_admin()

        self.assertFalse(ok)
        self.assertEqual(error["error"], "admin role required")

    def test_hyojina_kim_is_admin(self):
        settings = self._settings(user_id="hyojina.kim", user_name="김효진")
        service = AdminService(settings, AdminRepository(), JobRepository(), AdminUserRepository())

        ok, error = service.require_admin()

        self.assertTrue(ok)
        self.assertEqual(error, {})

    def test_admin_user_repository_returns_false_for_general_user(self):
        repository = AdminUserRepository()

        self.assertFalse(repository.is_admin("user01"))

    def test_admin_user_repository_returns_true_for_hyojina_kim(self):
        repository = AdminUserRepository()

        self.assertTrue(repository.is_admin("hyojina.kim"))

    def _settings(self, user_id: str, user_name: str) -> Settings:
        return Settings(
            app_host="127.0.0.1",
            app_port=8000,
            confluence_internal_base_url="http://mirror-confluence.com",
            current_user_id=user_id,
            current_user_name=user_name,
            llm_api_key="",
            llm_model_name="mock",
            save_raw_llm_response=False,
            chunk_max_tokens=6000,
        )


if __name__ == "__main__":
    unittest.main()
