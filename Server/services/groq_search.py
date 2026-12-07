import asyncio
import logging
import re

import httpx

from config.secrets import get_groq_api_key


log = logging.getLogger("ViPiV2.GroqSearch")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TIMEOUT_SECONDS = 5.0
SYSTEM_PROMPT = (
    "Bạn là ViPi, trợ lý giọng nói tiếng Việt. Hãy dùng tìm kiếm web để trả lời câu hỏi. "
    "Chỉ viết phần trả lời cuối bằng tiếng Việt, tối đa ba câu ngắn để đọc thành tiếng. "
    "Không in trích đoạn nguồn, đường dẫn hay Markdown. Nếu nguồn không đủ, hãy nói rõ. "
    "Không xác nhận đã thực hiện hành động, truy cập dữ liệu riêng hay điều khiển thiết bị."
)


class GroqSearch:
    async def search(self, text):
        api_key = get_groq_api_key()
        if not api_key:
            return None

        payload = {
            "model": "openai/gpt-oss-20b",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            "tools": [{"type": "browser_search"}],
            "tool_choice": "required",
            "reasoning_effort": "low",
            "max_completion_tokens": 2048,
        }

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
            content = response.json()["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as exc:
            log.info("Groq search HTTP %d", exc.response.status_code)
            return None
        except (
            httpx.HTTPError,
            asyncio.TimeoutError,
            ValueError,
            TypeError,
            IndexError,
            KeyError,
        ) as exc:
            log.info("Groq search unavailable (%s)", type(exc).__name__)
            return None

        if not isinstance(content, str):
            return None

        spoken = " ".join(re.sub(r"〖[^〗]*〗", "", content).split())
        if len(spoken) > 600:
            spoken = spoken[:600].rsplit(" ", 1)[0].rstrip(",;:") + "…"
        return spoken or None
