import unittest

from backend.app.config import Settings
from backend.app.services.confluence_service import ConfluenceService


class ConfluenceServiceTest(unittest.TestCase):
    def test_confluence_url_is_converted_to_internal_host(self):
        settings = Settings(
            app_host="127.0.0.1",
            app_port=8000,
            confluence_internal_base_url="http://mirror-confluence.com",
            current_user_id="user01",
            current_user_name="사용자",
            llm_api_key="",
            llm_model_name="mock",
            save_raw_llm_response=False,
            chunk_max_tokens=6000,
        )
        service = ConfluenceService(settings)

        result = service.to_internal_url("http://confluence.com/space/page?view=true#comment")

        self.assertEqual(result, "http://mirror-confluence.com/space/page?view=true")


if __name__ == "__main__":
    unittest.main()
