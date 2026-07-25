import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
NEWSAPI_API_KEY = os.getenv("NEWSAPI_API_KEY", "")

FINNHUB_BASE = "https://finnhub.io/api/v1"
NEWSAPI_BASE = "https://newsapi.org/v2"

CACHE_DIR = PROJECT_ROOT / "cache"
REPORTS_DIR = PROJECT_ROOT / "reports"

CACHE_TTL_NEWS = int(os.getenv("CACHE_TTL_NEWS", "300"))
CACHE_TTL_STOCK = int(os.getenv("CACHE_TTL_STOCK", "900"))

RETRY_MAX = 3
RETRY_BASE_DELAY = 1

MAX_ARTICLES = 30

CACHE_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

if not FINNHUB_API_KEY:
    raise RuntimeError(
        "FINNHUB_API_KEY is required but not set.\n"
        "Please create a .env file with FINNHUB_API_KEY=your_key\n"
        "Get a free key at https://finnhub.io/register"
    )
