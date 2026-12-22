"""The production SPA and SQLite API with an injected test-only provider."""

import os
import tempfile

import uvicorn

from app.config import Config
from app.main import create_app
from tests.support import FixtureProvider


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="clarity-e2e-") as directory:
        config = Config()
        config.database = f"sqlite:///{directory}/workspace.db"
        uvicorn.run(
            create_app(config, FixtureProvider()),
            host="127.0.0.1",
            port=int(os.getenv("CLARITY_E2E_PORT", "8765")),
            access_log=False,
        )
