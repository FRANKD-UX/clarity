import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


class Config:
    def __init__(self):
        load_dotenv(ROOT / ".env")
        mode = os.getenv("APP_ENV", "local")
        if mode not in {"local", "demo"} or (os.getenv("RENDER") == "true" and mode != "demo"):
            raise ValueError("Use APP_ENV=demo on Render.")
        self.demo = mode == "demo"
        self.origin = (os.getenv("DEMO_ORIGIN") or os.getenv("RENDER_EXTERNAL_URL", "")).rstrip("/")
        public_url = urlsplit(self.origin)
        self.host = public_url.hostname or ""
        loopback_preview = self.host == "localhost" and os.getenv("RENDER") != "true"
        if self.demo and (
            public_url.scheme != "https"
            or public_url.path
            or public_url.query
            or public_url.fragment
            or public_url.username
            or public_url.password
            or not (loopback_preview or re.fullmatch(r"[a-z0-9][a-z0-9.-]+\.[a-z0-9]+", self.host))
            or (not loopback_preview and self.origin != f"https://{self.host}")
        ):
            raise ValueError("DEMO_ORIGIN must be the exact public HTTPS origin.")
        self.database = os.getenv("DATABASE_URL") or f"sqlite:///{ROOT / 'data/clarity.db'}"
        self.timezone = os.getenv("APP_TIMEZONE", "Africa/Johannesburg")
        ZoneInfo(self.timezone)
        self.base_url = os.getenv("AZURE_AI_BASE_URL", "").rstrip("/")
        self.key = os.getenv("AZURE_AI_API_KEY", "")
        self.deployment = os.getenv("AZURE_AI_DEPLOYMENT", "")
        self.timeout = min(120, max(1, int(os.getenv("AI_TIMEOUT_SECONDS", "45"))))
        self.note_limit = min(20000, max(1, int(os.getenv("AI_MAX_NOTE_CHARS", "20000"))))
        self.token_limit = min(8000, max(256, int(os.getenv("AI_MAX_COMPLETION_TOKENS", "2000"))))
        if self.demo:
            self.note_limit = min(10_000, self.note_limit)
            self.token_limit = min(1200, self.token_limit)
            self.timeout = min(45, self.timeout)
        self.ai_enabled = os.getenv("AI_ENABLED", "false" if self.demo else "true") == "true"
        self.json_mode = os.getenv("AZURE_AI_JSON_MODE", "false") == "true"
        url = urlsplit(self.base_url)
        self.configured = bool(
            os.getenv("AI_PROVIDER", "azure") == "azure"
            and url.scheme == "https"
            and url.hostname
            and url.hostname.endswith(
                (".openai.azure.com", ".services.ai.azure.com", ".cognitiveservices.azure.com")
            )
            and not (url.username or url.password or url.query or url.fragment)
            and url.path.endswith("/openai/v1")
            and self.key
            and self.deployment
        )
