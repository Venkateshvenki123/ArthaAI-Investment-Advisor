"""
Live Indian financial news & per-stock market intelligence provider.
Free active sources (no key required):
- Economic Times (Markets, Stocks, Economy), Livemint Markets, Moneycontrol, Business Standard RSS
- Per-stock news via Yahoo Finance ticker feed + Google News India RSS fallback

Optional API-key sources (configured strictly via server-side .env):
- NewsAPI.org (NEWS_API_KEY)
- NewsData.io (NEWSDATA_API_KEY)
- GNews.io (GNEWS_API_KEY)
- Marketaux (MARKETAUX_API_KEY)

CRITICAL: Always preserves original source name, link, and publication date.
Never treats automated keyword sentiment as verified financial facts.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote_plus
import feedparser
import httpx

from app.core.cache import cache
from app.core.config import get_settings
from app.data.universe import MARKET_NEWS_RSS_FEEDS, lookup_stock_meta, normalize_nse_symbol

logger = logging.getLogger(__name__)
settings = get_settings()

POSITIVE_KEYWORDS = [
    "rally", "surge", "jump", "gain", "profit", "beat", "growth", "upgrade", "buy",
    "bull", "record high", "expansion", "rate cut", "inflow", "dividend", "strong",
    "outperform", "order win", "boom", "recovery", "boost", "rise", "up ", "soar",
]

NEGATIVE_KEYWORDS = [
    "fall", "drop", "slump", "crash", "loss", "miss", "downgrade", "sell", "bear",
    "inflation", "rate hike", "outflow", "debt", "weak", "warning", "probe", "fraud",
    "penalty", "tariff", "decline", "plunge", "risk", "down ", "selloff", "tension",
]

MACRO_KEYWORDS = ["rbi", "repo", "inflation", "gdp", "budget", "gst", "policy", "fed", "rupee", "crude", "fiscal", "govt", "government", "sebi"]
EARNINGS_KEYWORDS = ["q1", "q2", "q3", "q4", "earnings", "results", "net profit", "revenue", "dividend", "ebitda", "margin", "guidance", "agm", "bonus", "split"]


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _classify_event(title: str, summary: str) -> dict[str, Any]:
    blob = f"{title} {summary}".lower()
    pos_hits = sum(1 for kw in POSITIVE_KEYWORDS if kw in blob)
    neg_hits = sum(1 for kw in NEGATIVE_KEYWORDS if kw in blob)

    if pos_hits > neg_hits:
        sentiment = "potentially_positive"
        score = min(1.0, round(0.25 + 0.18 * (pos_hits - neg_hits), 2))
    elif neg_hits > pos_hits:
        sentiment = "potentially_negative"
        score = -min(1.0, round(0.25 + 0.18 * (neg_hits - pos_hits), 2))
    else:
        sentiment = "neutral"
        score = 0.0

    event_type = "Market News"
    if any(kw in blob for kw in MACRO_KEYWORDS):
        event_type = "Macro / Policy / RBI"
    elif any(kw in blob for kw in EARNINGS_KEYWORDS):
        event_type = "Earnings / Corporate"

    return {"sentiment": sentiment, "sentiment_score": score, "event_type": event_type}


def _add_article(
    articles: list[dict[str, Any]],
    seen_titles: set[str],
    *,
    title: str,
    summary: str,
    source: str,
    url: str | None,
    published_at: str | None,
    category: str,
) -> bool:
    clean_title = _strip_html(title)
    if not clean_title:
        return False
    norm_key = re.sub(r"\W+", "", clean_title.lower())[:80]
    if not norm_key or norm_key in seen_titles:
        return False
    seen_titles.add(norm_key)
    clean_summary = _strip_html(summary)
    cls = _classify_event(clean_title, clean_summary)
    articles.append(
        {
            "title": clean_title,
            "summary": clean_summary[:320],
            "source": source or "Financial Press",
            "url": url,
            "published_at": published_at or datetime.now(timezone.utc).isoformat(),
            "category": category,
            **cls,
        }
    )
    return True


def _fetch_from_optional_apis(
    query_text: str,
    articles: list[dict[str, Any]],
    seen_titles: set[str],
    sources_used: list[str],
    max_per_provider: int = 12,
    symbol_hint: str | None = None,
) -> None:
    """Query any configured optional news APIs (server-side keys only)."""
    with httpx.Client(timeout=10.0) as client:
        # 1. NewsAPI.org
        if settings.newsapi_configured:
            try:
                resp = client.get(
                    "https://newsapi.org/v2/everything",
                    params={
                        "q": query_text,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": min(max_per_provider, 25),
                        "apiKey": settings.NEWS_API_KEY,
                    },
                )
                if resp.status_code == 200:
                    added = 0
                    for item in resp.json().get("articles", []):
                        if _add_article(
                            articles,
                            seen_titles,
                            title=item.get("title") or "",
                            summary=item.get("description") or "",
                            source=(item.get("source") or {}).get("name") or "NewsAPI",
                            url=item.get("url"),
                            published_at=item.get("publishedAt"),
                            category="NewsAPI",
                        ):
                            added += 1
                    if added:
                        sources_used.append("NewsAPI.org")
            except Exception as exc:
                logger.warning("NewsAPI fetch failed: %s", exc)

        # 2. NewsData.io
        if settings.newsdata_configured:
            try:
                resp = client.get(
                    "https://newsdata.io/api/1/latest",
                    params={
                        "apikey": settings.NEWSDATA_API_KEY,
                        "q": query_text,
                        "country": "in",
                        "language": "en",
                        "category": "business",
                    },
                )
                if resp.status_code == 200:
                    added = 0
                    for item in (resp.json().get("results") or [])[:max_per_provider]:
                        if _add_article(
                            articles,
                            seen_titles,
                            title=item.get("title") or "",
                            summary=item.get("description") or "",
                            source=item.get("source_name") or item.get("source_id") or "NewsData.io",
                            url=item.get("link"),
                            published_at=item.get("pubDate"),
                            category="NewsData.io",
                        ):
                            added += 1
                    if added:
                        sources_used.append("NewsData.io")
            except Exception as exc:
                logger.warning("NewsData.io fetch failed: %s", exc)

        # 3. GNews.io
        if settings.gnews_configured:
            try:
                resp = client.get(
                    "https://gnews.io/api/v4/search",
                    params={
                        "q": query_text,
                        "lang": "en",
                        "country": "in",
                        "max": min(max_per_provider, 10),
                        "apikey": settings.GNEWS_API_KEY,
                    },
                )
                if resp.status_code == 200:
                    added = 0
                    for item in resp.json().get("articles") or []:
                        if _add_article(
                            articles,
                            seen_titles,
                            title=item.get("title") or "",
                            summary=item.get("description") or "",
                            source=(item.get("source") or {}).get("name") or "GNews",
                            url=item.get("url"),
                            published_at=item.get("publishedAt"),
                            category="GNews",
                        ):
                            added += 1
                    if added:
                        sources_used.append("GNews.io")
            except Exception as exc:
                logger.warning("GNews fetch failed: %s", exc)

        # 4. Marketaux (ticker-tagged financial news)
        if settings.marketaux_configured:
            try:
                params: dict[str, Any] = {
                    "api_token": settings.MARKETAUX_API_KEY,
                    "language": "en",
                    "limit": min(max_per_provider, 10),
                    "filter_entities": "true",
                }
                if symbol_hint:
                    params["symbols"] = symbol_hint
                else:
                    params["countries"] = "in"
                resp = client.get("https://api.marketaux.com/v1/news/all", params=params)
                if resp.status_code == 200:
                    added = 0
                    for item in resp.json().get("data") or []:
                        if _add_article(
                            articles,
                            seen_titles,
                            title=item.get("title") or "",
                            summary=item.get("description") or item.get("snippet") or "",
                            source=item.get("source") or "Marketaux",
                            url=item.get("url"),
                            published_at=item.get("published_at"),
                            category="Marketaux",
                        ):
                            added += 1
                    if added:
                        sources_used.append("Marketaux")
            except Exception as exc:
                logger.warning("Marketaux fetch failed: %s", exc)


def _summarize_news(articles: list[dict[str, Any]], sources_used: list[str], extra_note: str | None = None) -> dict[str, Any]:
    pos_count = sum(1 for a in articles if a["sentiment"] == "potentially_positive")
    neg_count = sum(1 for a in articles if a["sentiment"] == "potentially_negative")
    neu_count = len(articles) - pos_count - neg_count

    overall_tone = "Mixed / Neutral"
    if len(articles) > 0:
        if pos_count >= neg_count + 2:
            overall_tone = "Constructive / Risk-On"
        elif neg_count >= pos_count + 2:
            overall_tone = "Cautious / Risk-Off"

    return {
        "articles": articles,
        "summary": {
            "total": len(articles),
            "potentially_positive": pos_count,
            "potentially_negative": neg_count,
            "neutral": neu_count,
            "overall_tone": overall_tone,
        },
        "sources": sorted(set(sources_used)),
        "data_status": "live" if articles else "unavailable",
        "last_updated": datetime.now(timezone.utc).isoformat() if articles else None,
        "disclaimer": (
            extra_note
            or "Headlines are pulled directly from original publishers. Sentiment labels are automated keyword "
            "indicators — NOT verified financial facts or investment advice. Always read the primary source."
        ),
        "error": None if articles else "Unable to fetch live financial news feeds right now.",
    }


def fetch_market_news(limit: int = 36) -> dict[str, Any]:
    """Fetch broad Indian financial news across configured APIs + public RSS feeds."""
    cache_key = f"market_news:{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    articles: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    sources_used: list[str] = []

    # 1. Optional paid/free-tier APIs (only called when key is set in .env)
    _fetch_from_optional_apis(
        query_text="(NIFTY OR SENSEX OR RBI OR NSE OR BSE OR Indian stock market)",
        articles=articles,
        seen_titles=seen_titles,
        sources_used=sources_used,
        max_per_provider=12,
    )

    # 2. Free public Indian financial RSS feeds
    for feed_info in MARKET_NEWS_RSS_FEEDS:
        try:
            with httpx.Client(timeout=8.0, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True) as client:
                resp = client.get(feed_info["url"])
                if resp.status_code != 200:
                    continue
                parsed = feedparser.parse(resp.text)
                added = 0
                for entry in parsed.entries[:10]:
                    if _add_article(
                        articles,
                        seen_titles,
                        title=getattr(entry, "title", ""),
                        summary=getattr(entry, "summary", "") or getattr(entry, "description", ""),
                        source=feed_info["name"],
                        url=getattr(entry, "link", None),
                        published_at=getattr(entry, "published", None),
                        category=feed_info["category"],
                    ):
                        added += 1
                if added:
                    sources_used.append(feed_info["name"])
        except Exception as exc:
            logger.warning("RSS fetch failed for %s: %s", feed_info["name"], exc)

    result = _summarize_news(articles[:limit], sources_used)
    if articles:
        cache.set(cache_key, result, ttl_seconds=settings.NEWS_CACHE_TTL)
    return result


def fetch_stock_news(symbol: str, limit: int = 12) -> dict[str, Any]:
    """
    Fetch real news specifically for an individual NSE/BSE stock.
    Combines optional APIs + Yahoo Finance ticker news + Google News India RSS.
    """
    norm = normalize_nse_symbol(symbol)
    meta = lookup_stock_meta(norm)
    company_name = meta.get("name") or meta.get("ticker") or norm
    clean_company = re.sub(r"\s+(Ltd|Limited|\(BSE\)|Co\s+Ltd|Corp).*$", "", company_name, flags=re.IGNORECASE).strip()

    cache_key = f"stock_news:{norm}:{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    articles: list[dict[str, Any]] = []
    seen_titles: set[str] = set()
    sources_used: list[str] = []

    # 1. Optional APIs (NewsAPI, NewsData.io, GNews, Marketaux)
    _fetch_from_optional_apis(
        query_text=f'"{clean_company}" OR "{meta["ticker"]}" NSE',
        articles=articles,
        seen_titles=seen_titles,
        sources_used=sources_used,
        max_per_provider=8,
        symbol_hint=norm,
    )

    # 2. Yahoo Finance ticker news (free, no key)
    try:
        import yfinance as yf  # type: ignore

        raw_news = yf.Ticker(norm).news or []
        added = 0
        for item in raw_news[:10]:
            # yfinance v1.x nests under item['content']
            content = item.get("content") if isinstance(item.get("content"), dict) else item
            title = content.get("title") or item.get("title") or ""
            summary = content.get("summary") or content.get("description") or ""
            provider_obj = content.get("provider") or {}
            source = provider_obj.get("displayName") or item.get("publisher") or "Yahoo Finance"
            canon = content.get("canonicalUrl") or content.get("clickThroughUrl") or {}
            url = (canon.get("url") if isinstance(canon, dict) else None) or item.get("link")
            pub_date = content.get("pubDate")
            if not pub_date and item.get("providerPublishTime"):
                pub_date = datetime.fromtimestamp(item["providerPublishTime"], tz=timezone.utc).isoformat()
            if _add_article(
                articles,
                seen_titles,
                title=title,
                summary=summary,
                source=source,
                url=url,
                published_at=pub_date,
                category="Company News",
            ):
                added += 1
        if added:
            sources_used.append("Yahoo Finance News")
    except Exception as exc:
        logger.warning("yfinance ticker news failed for %s: %s", norm, exc)

    # 3. Google News India RSS per-company (free, no key, picks up ET/Moneycontrol/Livemint/BS/Screener coverage)
    try:
        rss_query = quote_plus(f"{clean_company} share price OR results OR NSE")
        gnews_rss_url = f"https://news.google.com/rss/search?q={rss_query}&hl=en-IN&gl=IN&ceid=IN:en"
        with httpx.Client(timeout=8.0, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True) as client:
            resp = client.get(gnews_rss_url)
            if resp.status_code == 200:
                parsed = feedparser.parse(resp.text)
                added = 0
                for entry in parsed.entries[:10]:
                    raw_title = getattr(entry, "title", "")
                    source_name = getattr(getattr(entry, "source", None), "title", None) or "Google News India"
                    # Google News appends " - Publisher Name" to titles
                    if " - " in raw_title and source_name == "Google News India":
                        parts = raw_title.rsplit(" - ", 1)
                        raw_title, source_name = parts[0], parts[1]
                    if _add_article(
                        articles,
                        seen_titles,
                        title=raw_title,
                        summary=getattr(entry, "summary", ""),
                        source=source_name,
                        url=getattr(entry, "link", None),
                        published_at=getattr(entry, "published", None),
                        category="Company News",
                    ):
                        added += 1
                if added:
                    sources_used.append("Google News India RSS")
    except Exception as exc:
        logger.warning("Google News RSS failed for %s: %s", norm, exc)

    result = _summarize_news(
        articles[:limit],
        sources_used,
        extra_note=(
            f"Live headlines for {company_name} ({norm}) pulled directly from original publishers. "
            "Sentiment labels are automated keyword cues — NOT verified financial facts."
        ),
    )
    result["symbol"] = norm
    result["company_name"] = company_name
    if articles:
        cache.set(cache_key, result, ttl_seconds=settings.NEWS_CACHE_TTL)
    return result
