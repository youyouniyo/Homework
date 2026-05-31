import unittest

from backend.app.services.chunk_service import ChunkService


class ChunkServiceTest(unittest.TestCase):
    def test_chunk_service_returns_at_least_one_chunk(self):
        service = ChunkService(max_tokens=6000)

        chunks = service.split("<h1>제목</h1><p>본문입니다.</p>")

        self.assertEqual(len(chunks), 1)
        self.assertIn("제목", chunks[0])


if __name__ == "__main__":
    unittest.main()
