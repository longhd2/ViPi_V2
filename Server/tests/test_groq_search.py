import asyncio
import json
import unittest
from unittest.mock import patch

import httpx

from core.context import ClientContext
from main import build_app
from services.groq_search import GROQ_URL


class GroqSearchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.router = build_app()
        self.ctx = ClientContext("test", "bedroom")
        self.requests = []

    def mock_http(self, response, delay=0):
        async def handler(request):
            self.requests.append(request)
            await asyncio.sleep(delay)
            return response

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        return patch("services.groq_search.httpx.AsyncClient", return_value=client)

    async def test_unknown_question_uses_groq_and_returns_spoken_reply(self):
        question = "Vì sao bầu trời có màu xanh?"
        response = httpx.Response(200, json={
            "choices": [{"message": {"content": "Do tán xạ ánh sáng. 〖1†L1-L3〗"}}],
        })
        with patch("services.groq_search.get_groq_api_key", return_value="test-key"):
            with self.mock_http(response):
                routed = await self.router.handle_text(question, self.ctx)

        self.assertEqual(routed["intent"].name, "search.groq")
        self.assertEqual(routed["replies"], ["Do tán xạ ánh sáng."])
        self.assertEqual(routed["deferred"], [])
        request, = self.requests
        self.assertEqual(str(request.url), GROQ_URL)
        self.assertEqual(request.headers["Authorization"], "Bearer test-key")
        data = json.loads(request.content)
        self.assertEqual(data["messages"][-1], {"role": "user", "content": question})
        self.assertEqual(data["tools"], [{"type": "browser_search"}])
        self.assertEqual(data["tool_choice"], "required")

    async def test_skill_commands_and_empty_text_do_not_call_groq(self):
        with patch("services.groq_search.get_groq_api_key") as get_key:
            volume = await self.router.handle_text("tăng âm lượng", self.ctx)
            music = await self.router.handle_text("phát nhạc Hai Mùa Mưa", self.ctx)
            await self.router.handle_text(" ... ", self.ctx)

        self.assertEqual(volume["data"]["command"], "volume_up")
        self.assertEqual(music["deferred"][0].name, "media.play")
        get_key.assert_not_called()

    async def test_unconfigured_keeps_default_reply(self):
        with patch("services.groq_search.get_groq_api_key", return_value=""):
            with patch("services.groq_search.httpx.AsyncClient") as client:
                routed = await self.router.handle_text("Vì sao bầu trời có màu xanh?", self.ctx)

        self.assertEqual(routed["intent"].name, "unknown")
        self.assertEqual(routed["reply"], "Tôi chưa hiểu yêu cầu đó.")
        client.assert_not_called()

    async def test_http_and_response_errors_keep_default_reply(self):
        for response in (httpx.Response(429), httpx.Response(200, json={"choices": []})):
            with self.subTest(response=response):
                with patch("services.groq_search.get_groq_api_key", return_value="test-key"):
                    with self.mock_http(response):
                        routed = await self.router.handle_text("Vì sao bầu trời có màu xanh?", self.ctx)
                self.assertEqual(routed["reply"], "Tôi chưa hiểu yêu cầu đó.")

    async def test_timeout_keeps_default_reply(self):
        with patch("services.groq_search.get_groq_api_key", return_value="test-key"):
            with patch("services.groq_search.TIMEOUT_SECONDS", 0.01):
                with self.mock_http(httpx.Response(200), delay=1):
                    routed = await self.router.handle_text("Vì sao bầu trời có màu xanh?", self.ctx)
        self.assertEqual(routed["reply"], "Tôi chưa hiểu yêu cầu đó.")
