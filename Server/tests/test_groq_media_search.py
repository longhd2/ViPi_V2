import asyncio
import json
import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx

from media.manager import GROQ_SEARCH_URL, MediaManager


class GroqMediaSearchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.manager = MediaManager()
        self.query = "Nơi này có anh bản live của Sơn Tùng"
        self.requests = []
        self.response = httpx.Response(
            200,
            json={
                "choices": [{
                    "message": {"content": "https://youtube.com/watch?v=abcdEF12_34"}
                }]
            },
        )

    def mock_http(self, *, delay=0):
        async def handler(request):
            self.requests.append(request)
            await asyncio.sleep(delay)
            return self.response

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        return patch("media.manager.httpx.AsyncClient", return_value=client)

    def mock_ytdlp(self):
        process = Mock(
            returncode=0,
            communicate=AsyncMock(
                return_value=(b"https://www.youtube.com/watch?v=efghIJ56_78\n", b"")
            ),
        )
        return patch("media.manager.asyncio.create_subprocess_exec", return_value=process)

    async def test_groq_searches_the_requested_artist_and_version(self):
        with patch("media.manager.get_groq_api_key", return_value="test-key"):
            with self.mock_http(), self.mock_ytdlp() as ytdlp:
                result = await self.manager.search(self.query)
        self.assertEqual(result, "https://www.youtube.com/watch?v=abcdEF12_34")
        ytdlp.assert_not_called()
        request, = self.requests
        self.assertEqual(str(request.url), GROQ_SEARCH_URL)
        self.assertEqual(request.headers["Authorization"], "Bearer test-key")
        payload = json.loads(request.content)
        self.assertEqual(payload["tools"], [{"type": "browser_search"}])
        self.assertEqual(payload["tool_choice"], "required")
        self.assertEqual(payload["messages"][-1]["content"], self.query)

    async def test_search_without_key_uses_original_query(self):
        with patch("media.manager.get_groq_api_key", return_value=""):
            with self.mock_ytdlp() as ytdlp:
                result = await self.manager.search(self.query)
        self.assertEqual(result, "https://www.youtube.com/watch?v=efghIJ56_78")
        self.assertIn(f"ytsearch1:{self.query}", ytdlp.await_args.args)
        self.assertEqual(self.requests, [])

    async def test_invalid_link_http_error_and_missing_results_fall_back(self):
        responses = (
            httpx.Response(429),
            httpx.Response(200, json={"choices": []}),
            httpx.Response(
                200,
                json={
                    "choices": [{
                        "message": {
                            "content": "https://youtube.com.example/watch?v=abcdEF12_34"
                        }
                    }]
                },
            ),
        )
        for response in responses:
            with self.subTest(response=response):
                self.response = response
                with patch("media.manager.get_groq_api_key", return_value="test-key"):
                    with self.mock_http(), self.mock_ytdlp() as ytdlp:
                        result = await self.manager.search(self.query)
                self.assertEqual(result, "https://www.youtube.com/watch?v=efghIJ56_78")
                ytdlp.assert_awaited_once()

    async def test_slow_groq_falls_back(self):
        with patch("media.manager.get_groq_api_key", return_value="test-key"):
            with patch("media.manager.GROQ_SEARCH_TIMEOUT", 0.01):
                with self.mock_http(delay=1), self.mock_ytdlp() as ytdlp:
                    result = await self.manager.search(self.query)
        self.assertEqual(result, "https://www.youtube.com/watch?v=efghIJ56_78")
        ytdlp.assert_awaited_once()
