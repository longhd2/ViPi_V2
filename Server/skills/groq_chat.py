import asyncio
import logging
import os

import httpx

from config.secrets import get_groq_api_key
from .base import Skill, SkillResult


log = logging.getLogger("ViPiV2.Groq")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-20b"
TIMEOUT_SECONDS = 5.0
SYSTEM_PROMPT = (
    "Bạn là ViPi, trợ lý giọng nói tiếng Việt. "
    "Trả lời trực tiếp bằng tiếng Việt, tối đa ba câu ngắn, không dùng Markdown. "
    "Nếu chưa chắc, hãy nói rõ. Bạn chỉ trả lời bằng văn bản và không điều khiển thiết bị."
)


class GroqChatSkill(Skill):
    name = "groq_chat"

    async def handle(self, intent, ctx):
        question = intent.slots["question"].strip()
        if not question:
            return SkillResult(False, "Bạn muốn hỏi điều gì?")

        api_key = get_groq_api_key()
        if not api_key:
            return SkillResult(False, "ViPi chưa được cấu hình khóa API Groq.")

        model = os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            "max_completion_tokens": 256,
        }
        if model in {DEFAULT_MODEL, "openai/gpt-oss-120b"}:
            payload.update(reasoning_effort="low", include_reasoning=False)

        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                response = await asyncio.wait_for(
                    client.post(
                        GROQ_URL,
                        headers={"Authorization": f"Bearer {api_key}"},
                        json=payload,
                    ),
                    timeout=TIMEOUT_SECONDS,
                )
            response.raise_for_status()
            message = response.json()["choices"][0]["message"]["content"]
            if isinstance(message, str) and message.strip():
                return SkillResult(True, " ".join(message.split()))

        except httpx.HTTPStatusError as exc:
            log.warning("Groq HTTP status %d", exc.response.status_code)
        except (
            httpx.HTTPError,
            asyncio.TimeoutError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
        ) as exc:
            log.warning("Groq request failed (%s)", type(exc).__name__)

        return SkillResult(False, "ViPi chưa kết nối được với Groq hoặc chưa nhận được câu trả lời.")


MANIFEST = {
    "name": GroqChatSkill.name,
    "intents": {"chat.groq": {}},
}
