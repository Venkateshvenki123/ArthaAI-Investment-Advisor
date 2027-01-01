from fastapi import APIRouter, Query
from app.services.news_provider import fetch_market_news, fetch_stock_news
from app.services.stock_provider import get_market_indices

router = APIRouter(prefix="/api/intelligence", tags=["Market Intelligence"])


@router.get("/news")
def market_news(limit: int = Query(36, ge=5, le=80)):
    return fetch_market_news(limit=limit)


@router.get("/stock/{symbol}/news")
def stock_news(symbol: str, limit: int = Query(12, ge=3, le=30)):
    return fetch_stock_news(symbol=symbol, limit=limit)


@router.get("/overview")
def market_intelligence_overview():
    news = fetch_market_news(limit=24)
    indices = get_market_indices()
    macro_events = [a for a in news["articles"] if a.get("event_type") == "Macro / Policy / RBI"]
    earnings_events = [a for a in news["articles"] if a.get("event_type") == "Earnings / Corporate"]
    positive_events = [a for a in news["articles"] if a.get("sentiment") == "potentially_positive"]
    negative_events = [a for a in news["articles"] if a.get("sentiment") == "potentially_negative"]

    return {
        "indices": indices,
        "summary": news["summary"],
        "sources": news["sources"],
        "data_status": news["data_status"],
        "last_updated": news["last_updated"],
        "disclaimer": news["disclaimer"],
        "highlights": {
            "macro_and_rbi": macro_events[:6],
            "earnings_and_corporate": earnings_events[:6],
            "potentially_positive": positive_events[:6],
            "potentially_negative": negative_events[:6],
        },
        "all_articles": news["articles"],
    }
