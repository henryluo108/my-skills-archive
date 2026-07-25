import time
import requests
from datetime import datetime, timedelta, timezone
from .config import FINNHUB_API_KEY, FINNHUB_BASE, NEWSAPI_API_KEY, NEWSAPI_BASE, RETRY_MAX, RETRY_BASE_DELAY
from .cache import get_cache, set_cache


def _request_with_retry(url: str, params: dict) -> dict | None:
    for attempt in range(RETRY_MAX):
        try:
            resp = requests.get(url, params=params, timeout=15)
            if resp.status_code == 429:
                delay = RETRY_BASE_DELAY * (2 ** attempt)
                time.sleep(delay)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt < RETRY_MAX - 1:
                delay = RETRY_BASE_DELAY * (2 ** attempt)
                time.sleep(delay)
            else:
                return None
    return None


def _deduplicate_articles(articles: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for a in articles:
        headline = (a.get("headline") or a.get("title") or "").strip().lower()
        if headline and headline not in seen:
            seen.add(headline)
            result.append(a)
    return result


def _normalize_article(raw: dict, source: str) -> dict:
    if source == "finnhub":
        ts = raw.get("datetime")
        if ts and isinstance(ts, (int, float)):
            dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        else:
            dt = datetime.now(timezone.utc)
        return {
            "headline": raw.get("headline", ""),
            "summary": raw.get("summary", ""),
            "source": raw.get("source", ""),
            "url": raw.get("url", ""),
            "datetime": dt.isoformat(),
        }
    elif source == "newsapi":
        dt_str = raw.get("publishedAt", "")
        try:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        except ValueError:
            dt = datetime.now(timezone.utc)
        return {
            "headline": raw.get("title", ""),
            "summary": raw.get("description", ""),
            "source": raw.get("source", {}).get("name", "") if isinstance(raw.get("source"), dict) else str(raw.get("source", "")),
            "url": raw.get("url", ""),
            "datetime": dt.isoformat(),
        }


def fetch_market_news(use_cache: bool = True) -> dict:
    today = datetime.now().strftime("%Y-%m-%d")
    cache_key = f"market_news_{today}"

    if use_cache:
        cached = get_cache(cache_key, 300)
        if cached is not None:
            return cached

    articles = _fetch_market_news_finnhub()
    if articles is None and NEWSAPI_API_KEY:
        articles = _fetch_market_news_newsapi()

    if articles is None:
        result = {"status": "error", "message": "Failed to fetch market news from all sources", "articles": [], "count": 0}
    else:
        articles = _deduplicate_articles(articles)[:30]
        result = {"status": "ok", "source": "finnhub" if _fetch_market_news_finnhub.__name__ else "newsapi", "articles": articles, "count": len(articles)}

    set_cache(cache_key, result)
    return result


def _fetch_market_news_finnhub() -> list[dict] | None:
    data = _request_with_retry(f"{FINNHUB_BASE}/news", {"category": "general", "token": FINNHUB_API_KEY})
    if data is None:
        return None
    normalized = []
    for item in data:
        article = _normalize_article(item, "finnhub")
        if article["headline"]:
            normalized.append(article)
    return normalized


def _fetch_market_news_newsapi() -> list[dict] | None:
    data = _request_with_retry(f"{NEWSAPI_BASE}/top-headlines", {"category": "business", "country": "us", "apiKey": NEWSAPI_API_KEY, "pageSize": 30})
    if data is None or data.get("status") != "ok":
        return None
    normalized = []
    for item in data.get("articles", []):
        article = _normalize_article(item, "newsapi")
        if article["headline"]:
            normalized.append(article)
    return normalized


def fetch_company_news(symbol: str, days: int = 7, use_cache: bool = True) -> dict:
    today = datetime.now().strftime("%Y-%m-%d")
    cache_key = f"company_news_{symbol}_{today}"

    if use_cache:
        cached = get_cache(cache_key, 600)
        if cached is not None:
            return cached

    articles = _fetch_company_news_finnhub(symbol, days)
    if articles is None and NEWSAPI_API_KEY:
        articles = _fetch_company_news_newsapi(symbol, days)

    if articles is None:
        result = {"status": "error", "message": f"Failed to fetch news for {symbol}", "articles": [], "count": 0}
    else:
        articles = _deduplicate_articles(articles)[:30]
        result = {"status": "ok", "symbol": symbol, "articles": articles, "count": len(articles)}

    set_cache(cache_key, result)
    return result


def _fetch_company_news_finnhub(symbol: str, days: int) -> list[dict] | None:
    end = datetime.now()
    start = end - timedelta(days=days)
    params = {
        "symbol": symbol.upper(),
        "from": start.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
        "token": FINNHUB_API_KEY,
    }
    data = _request_with_retry(f"{FINNHUB_BASE}/company-news", params)
    if data is None:
        return None
    normalized = []
    for item in data:
        article = _normalize_article(item, "finnhub")
        if article["headline"]:
            normalized.append(article)
    return normalized


def _fetch_company_news_newsapi(symbol: str, days: int) -> list[dict] | None:
    end = datetime.now()
    start = end - timedelta(days=days)
    params = {
        "q": symbol.upper(),
        "from": start.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
        "apiKey": NEWSAPI_API_KEY,
        "pageSize": 30,
        "language": "en",
    }
    data = _request_with_retry(f"{NEWSAPI_BASE}/everything", params)
    if data is None or data.get("status") != "ok":
        return None
    normalized = []
    for item in data.get("articles", []):
        article = _normalize_article(item, "newsapi")
        if article["headline"]:
            normalized.append(article)
    return normalized
