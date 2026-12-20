import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(PROJECT_DIR / ".env")
load_dotenv(BACKEND_DIR / ".env")

DATA_DIR = Path(os.environ.get("AVATAR_DATA_DIR", BACKEND_DIR / "database"))
SECURE_COOKIE = os.environ.get("AVATAR_SECURE_COOKIE", "").lower() in {"1", "true"}
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "").strip() or "openrouter/free"
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "").strip()
