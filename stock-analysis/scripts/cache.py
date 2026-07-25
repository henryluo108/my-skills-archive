import json
import time
from .config import CACHE_DIR


def _cache_path(key: str) -> str:
    return CACHE_DIR / f"{key}.json"


def get_cache(key: str, ttl: int) -> dict | None:
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        with open(path) as f:
            entry = json.load(f)
        age = time.time() - entry["timestamp"]
        if age > ttl:
            path.unlink(missing_ok=True)
            return None
        return entry["data"]
    except (json.JSONDecodeError, KeyError, OSError):
        path.unlink(missing_ok=True)
        return None


def set_cache(key: str, data: dict) -> None:
    path = _cache_path(key)
    entry = {"timestamp": time.time(), "data": data}
    with open(path, "w") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)
