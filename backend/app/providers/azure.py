import asyncio
import json
import logging
import re
from dataclasses import asdict

import httpx

from ..errors import Problem
from ..services.extraction import bad_result
from ..services.prompts import SYSTEM_PROMPT

MAX_HTTP_BYTES = 256000
log = logging.getLogger("clarity.inference")


def note_payload(context):
    return json.dumps(asdict(context), default=str, ensure_ascii=False)


def input_reservation(context):
    # Byte-level upper bound for the visible prompt plus a chat framing allowance.
    return len(SYSTEM_PROMPT.encode("utf-8")) + len(note_payload(context).encode("utf-8")) + 256


class AzureProvider:
    label = "Azure AI Foundry"

    def __init__(self, config):
        self.config = config
        self.configured = config.configured
        self.model = config.deployment

    def analyze(self, context):
        if not self.configured:
            raise Problem(
                503,
                "AI_NOT_CONFIGURED",
                "AI is not configured. Your draft is saved. Add your authorised Azure settings, then retry.",
            )
        request = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": note_payload(context),
                },
            ],
            "max_completion_tokens": self.config.token_limit,
            "stream": False,
        }
        if self.config.json_mode:
            request["response_format"] = {"type": "json_object"}
        try:
            content = asyncio.run(self.fetch(request))
        except (TimeoutError, httpx.TimeoutException):
            raise Problem(
                504,
                "AI_TIMEOUT",
                "The AI took too long. Your note is saved; retry or shorten the note.",
                True,
            ) from None
        except httpx.HTTPError:
            raise Problem(
                502,
                "AI_UNAVAILABLE",
                "Could not reach Azure. Your note is saved; check connectivity and retry.",
                True,
            ) from None
        try:
            payload = json.loads(content)
            usage = payload.get("usage") or {}
            if (
                type(usage.get("prompt_tokens")) is int
                and type(usage.get("completion_tokens")) is int
            ):
                log.info(
                    "Azure token usage input=%d output=%d",
                    usage["prompt_tokens"],
                    usage["completion_tokens"],
                )
            choice = payload["choices"][0]
            if choice["finish_reason"] != "stop":
                raise bad_result(
                    "The AI did not finish a complete response. Your note is saved; retry or shorten the note."
                )
            answer = choice["message"]["content"]
            if not isinstance(answer, str):
                raise bad_result()
            return re.sub(r"^\s*<think>.*?</think>\s*", "", answer, count=1, flags=re.DOTALL)
        except (ValueError, IndexError, KeyError, TypeError, AttributeError):
            raise bad_result() from None

    async def fetch(self, request):
        async with asyncio.timeout(self.config.timeout):
            async with httpx.AsyncClient(timeout=self.config.timeout, trust_env=False) as client:
                async with client.stream(
                    "POST",
                    f"{self.config.base_url}/chat/completions",
                    headers={"api-key": self.config.key},
                    json=request,
                ) as response:
                    if response.status_code == 404:
                        raise Problem(
                            503,
                            "AI_DEPLOYMENT_NOT_FOUND",
                            "Azure could not find the configured deployment. Verify the exact deployment name and endpoint. Your draft is saved.",
                        )
                    if response.status_code in (400, 401, 403):
                        raise Problem(
                            503,
                            "AI_CONFIGURATION",
                            "Azure rejected the request. Check the endpoint, credential and deployment. Your draft is saved.",
                        )
                    if response.status_code == 429:
                        raise Problem(
                            503,
                            "AI_RATE_LIMIT",
                            "Azure is rate limiting requests. Your draft is saved; wait a moment before retrying.",
                            True,
                        )
                    if response.status_code != 200:
                        raise Problem(
                            502,
                            "AI_UNAVAILABLE",
                            "Azure could not process this note. Your draft is saved; try again.",
                            True,
                        )
                    content = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(content) + len(chunk) > MAX_HTTP_BYTES:
                            raise bad_result()
                        content.extend(chunk)
                    return content
