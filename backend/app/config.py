import os
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


class Config:
    def __init__(self):
        load_dotenv(ROOT / ".env")
        self.database = os.getenv("DATABASE_URL") or f"sqlite:///{ROOT / 'data/clarity.db'}"
        self.timezone = os.getenv("APP_TIMEZONE", "Africa/Johannesburg")
        ZoneInfo(self.timezone)
        self.base_url = os.getenv("AZURE_AI_BASE_URL", "").rstrip("/")
        self.key = os.getenv("AZURE_AI_API_KEY", "")
        self.deployment = os.getenv("AZURE_AI_DEPLOYMENT", "")
        self.timeout = min(120, max(1, int(os.getenv("AI_TIMEOUT_SECONDS", "45"))))
        self.note_limit = min(20000, max(1, int(os.getenv("AI_MAX_NOTE_CHARS", "20000"))))
        self.token_limit = min(8000, max(256, int(os.getenv("AI_MAX_COMPLETION_TOKENS", "2000"))))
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
