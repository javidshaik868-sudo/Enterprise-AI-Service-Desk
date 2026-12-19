from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def load_app_environment() -> None:
    configured_env_file = os.environ.get("ENV_FILE")
    if not configured_env_file:
        load_dotenv()
        return

    env_file = Path(configured_env_file).expanduser()
    if not env_file.is_file():
        raise FileNotFoundError(f"Configured ENV_FILE does not exist: {env_file}")
    load_dotenv(env_file)
