import asyncio
import json
import os
import unittest
from unittest.mock import patch

import httpx

from core.context import ClientContext
from main import build_app
from skills.groq_chat import DEFAULT_MODEL, GROQ_URL


class GroqChatTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.router = build_app()
        self.ctx = ClientContext("test-groq", "bedroom")
        self.calls = []
        self.response = httpx.Response(
            200,
            json={"choices": [{"message": {"content": "  Câu trả lời.\n"}}]},
        )
        self.delay = 0
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"GROQ_MODEL": ""}).start()
        patch("skills.groq_chat.get_groq_api_key", return_value="mock-key").start()

        async_client = httpx.AsyncClient

        async def handler(request):
            self.calls.append(request)
            await asyncio.sleep(self.delay)
            return self.response

        patch(
            "skills.groq_chat.httpx.AsyncClient",
            side_effect=lambda **kwargs: async_client(
                transport=httpx.MockTransport(handler), **kwargs
            ),
        ).start()

    async def test_explicit_question_keeps_original_text_and_never_dispatches_commands(self):
        question = "Vì sao câu “10 phút nữa tắt nhạc” dùng từ nữa?"
        result = await self.router.handle_text(f"HỎI AI: {question}", self.ctx)
        self.assertEqual([intent.name for intent in result["intents"]], ["chat.groq"])
        self.assertEqual(result["replies"], ["Câu trả lời."])
        self.assertEqual(result["data"], {})
        self.assertEqual(result["deferred"], [])
        request, = self.calls
        self.assertEqual(str(request.url), GROQ_URL)
        self.assertEqual(request.headers["Authorization"], "Bearer mock-key")
        body = json.loads(request.content)
        self.assertEqual(body["model"], DEFAULT_MODEL)
        self.assertEqual(body["messages"][-1], {"role": "user", "content": question})
        self.assertFalse(body["include_reasoning"])

    async def test_normal_and_unknown_utterances_do_not_call_groq(self):
        result = await self.router.handle_text("tăng âm lượng", self.ctx)
        self.assertEqual(result["data"]["command"], "volume_up")
        result = await self.router.handle_text("vì sao bầu trời có màu xanh", self.ctx)
        self.assertEqual(result["intent"].name, "unknown")
        self.assertEqual(self.calls, [])

    async def test_missing_question_and_missing_key(self):
        result = await self.router.handle_text("Hỏi Groq?", self.ctx)
        self.assertIn("muốn hỏi", result["reply"])
        with patch("skills.groq_chat.get_groq_api_key", return_value=""):
            result = await self.router.handle_text("Hỏi Groq: biển sâu bao nhiêu?", self.ctx)
        self.assertIn("khóa API Groq", result["reply"])
        self.assertEqual(self.calls, [])

    async def test_provider_errors_return_a_tts_reply(self):
        for response in (httpx.Response(429), httpx.Response(200, json={"choices": []})):
            self.response = response
            result = await self.router.handle_text("Hỏi AI: vì sao trời mưa?", self.ctx)
            self.assertFalse(result["steps"][0]["ok"])
            self.assertIn("Groq", result["reply"])
        self.assertEqual(len(self.calls), 2)

    async def test_request_timeout_does_not_wait_for_provider(self):
        self.delay = 1
        with patch("skills.groq_chat.TIMEOUT_SECONDS", 0.01):
            result = await self.router.handle_text("Hỏi AI: vì sao trời mưa?", self.ctx)
        self.assertFalse(result["steps"][0]["ok"])
        self.assertIn("Groq", result["reply"])
