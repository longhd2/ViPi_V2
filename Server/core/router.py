import logging
import time

from understanding.engine import Intent

log = logging.getLogger("ViPiV2.Router")


class Router:
    """
    One utterance
       -> Multi Intent Plan
       -> direct O(1) skill dispatch
       -> normal intents execute in spoken order
       -> media.play deferred until after TTS
       -> individual responses preserved

    Use web search only when the plan has no local intent.
    """

    DEFERRED_INTENTS = {
        "media.play",
    }

    def __init__(
        self,
        understanding,
        registry,
        search=None,
    ):
        self.understanding = understanding
        self.registry = registry
        self.search = search

    async def handle_text(
        self,
        text,
        ctx
    ):
        # VIPI_PERF_ROUTER_V1
        _perf_understanding_t0 = time.perf_counter()
        plan = self.understanding.resolve(
            text,
            ctx
        )
        _perf_understanding_ms = (time.perf_counter() - _perf_understanding_t0) * 1000.0
        log.info(
            "PERF UNDERSTANDING %.1fms intents=%d",
            _perf_understanding_ms,
            len(plan.intents),
        )

        if not plan.intents:
            reply = None
            if self.search and plan.normalized:
                reply = await self.search(plan.text.strip())
            intent = (
                Intent("search.groq", source="fallback")
                if reply
                else Intent("unknown", {"text": plan.normalized})
            )

            step = {
                "intent": intent,
                "ok": bool(reply),
                "reply": reply or "Tôi chưa hiểu yêu cầu đó.",
                "data": {},
                "deferred": False,
            }

            return {
                "plan": plan,
                "intents": [],
                "intent": intent,
                "reply": step["reply"],
                "replies": [step["reply"]],
                "data": {},
                "steps": [step],
                "deferred": [],
            }

        steps = []
        deferred = []
        replies = []
        all_data = []

        for intent in plan.intents:

            # media.play must not start before TTS finishes.
            if intent.name in self.DEFERRED_INTENTS:
                deferred.append(intent)

                steps.append(
                    {
                        "intent": intent,
                        "ok": True,
                        "reply": "",
                        "data": {},
                        "deferred": True,
                    }
                )

                log.info(
                    "DEFER %s until after TTS",
                    intent.name
                )

                continue

            _perf_skill_t0 = time.perf_counter()
            result = await self.registry.dispatch(
                intent,
                ctx
            )
            _perf_skill_ms = (time.perf_counter() - _perf_skill_t0) * 1000.0
            log.info(
                "PERF SKILL %s %.1fms",
                intent.name,
                _perf_skill_ms,
            )

            if result is None:
                steps.append(
                    {
                        "intent": intent,
                        "ok": False,
                        "reply": "",
                        "data": {},
                        "deferred": False,
                    }
                )
                continue

            ok = bool(
                getattr(
                    result,
                    "handled",
                    getattr(result, "ok", True)
                )
            )

            reply = (
                getattr(
                    result,
                    "reply",
                    ""
                )
                or ""
            ).strip()

            data = (
                getattr(
                    result,
                    "data",
                    {}
                )
                or {}
            )

            if reply:
                replies.append(reply)

            if data:
                all_data.append(data)

            steps.append(
                {
                    "intent": intent,
                    "ok": ok,
                    "reply": reply,
                    "data": data,
                    "deferred": False,
                }
            )

        # Compatibility only.
        # Runtime V2 uses "replies", not this aggregated string.
        final_reply = " ".join(replies).strip()

        return {
            "plan": plan,
            "intents": plan.intents,
            "intent": plan.intents[0],
            "reply": final_reply,
            "replies": replies,
            "data": (
                all_data[0]
                if len(all_data) == 1
                else {
                    "actions": all_data
                }
                if all_data
                else {}
            ),
            "steps": steps,
            "deferred": deferred,
        }

    async def dispatch_deferred(
        self,
        routed,
        ctx
    ):
        """
        Execute intents deliberately delayed until all TTS replies
        for the utterance have completed.
        """

        results = []

        for intent in routed.get("deferred", []):
            log.info(
                "DISPATCH DEFERRED %s",
                intent.name
            )

            result = await self.registry.dispatch(
                intent,
                ctx
            )

            results.append(
                {
                    "intent": intent,
                    "result": result,
                }
            )

        return results
