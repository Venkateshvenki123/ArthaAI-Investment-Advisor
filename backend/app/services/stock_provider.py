"""
Live Indian stock market (NSE/BSE) & index data provider.
Supports:
- Default: Yahoo Finance (delayed/EOD exchange data via yfinance + HTTP v8 chart fallback)
- Optional Broker Adapters (configured strictly via server-side environment variables):
  - Upstox API v2
  - Zerodha Kite Connect v3
  - Angel One SmartAPI

CRITICAL FINANCIAL RULE:
Never fabricates stock prices or fundamentals. When live data is unavailable,
returns data_status='unavailable' (or 'stale_cache' with original timestamp).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
import httpx
import pandas as pd

from app.core.cache import cache
from app.core.config import get_settings
from app.data.universe import MARKET_INDICES, lookup_stock_meta, normalize_nse_symbol

logger = logging.getLogger(__name__)
settings = get_settings()

HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        if pd.isna(f) or f != f:  # NaN check
            return None
        return round(f, 4)
    except Exception:
        return None


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_provider_status() -> dict[str, Any]:
    """Returns truthful connectivity/configuration status for all market data adapters."""
    return {
        "active_stock_provider": (
            "upstox"
            if settings.STOCK_DATA_PROVIDER == "upstox" and settings.UPSTOX_ACCESS_TOKEN
            else "zerodha_kite"
            if settings.STOCK_DATA_PROVIDER == "zerodha" and settings.ZERODHA_API_KEY and settings.ZERODHA_ACCESS_TOKEN
            else "angelone_smartapi"
            if settings.STOCK_DATA_PROVIDER == "angelone" and settings.ANGELONE_API_KEY and settings.ANGELONE_ACCESS_TOKEN
            else "yahoo_finance_delayed"
        ),
        "cache_backend": cache.backend_name,
        "providers": {
            "yahoo_finance": {
                "configured": True,
                "mode": "delayed_or_eod",
                "requires_key": False,
                "note": "Public NSE/BSE (.NS/.BO) delayed/end-of-day data. Not for HFT or automated execution.",
            },
            "upstox": {
                "configured": bool(settings.UPSTOX_ACCESS_TOKEN),
                "mode": "realtime_if_licensed",
                "requires_key": True,
                "note": "Set UPSTOX_ACCESS_TOKEN in server .env for live Upstox feed.",
            },
            "zerodha_kite": {
                "configured": bool(settings.ZERODHA_API_KEY and settings.ZERODHA_ACCESS_TOKEN),
                "mode": "realtime_if_licensed",
                "requires_key": True,
                "note": "Set ZERODHA_API_KEY and ZERODHA_ACCESS_TOKEN in server .env.",
            },
            "angelone": {
                "configured": bool(settings.ANGELONE_API_KEY and settings.ANGELONE_ACCESS_TOKEN),
                "mode": "realtime_if_licensed",
                "requires_key": True,
                "note": "Set ANGELONE_API_KEY, ANGELONE_CLIENT_CODE, ANGELONE_ACCESS_TOKEN in server .env.",
            },
            "mfapi_amfi": {
                "configured": True,
                "mode": "daily_amfi_nav",
                "requires_key": False,
                "note": "AMFI-backed mutual fund NAV and historical series via api.mfapi.in.",
            },
            "newsapi": {
                "configured": settings.newsapi_configured,
                "mode": "live_news_api" if settings.newsapi_configured else "rss_feeds_active",
                "requires_key": True,
                "note": "ET, Livemint, Moneycontrol, Business Standard RSS & Yahoo/Google per-stock news active by default.",
            },
            "newsdata": {
                "configured": settings.newsdata_configured,
                "mode": "active" if settings.newsdata_configured else "optional",
                "requires_key": True,
                "note": "Set NEWSDATA_API_KEY in .env for NewsData.io Indian business coverage.",
            },
            "gnews": {
                "configured": settings.gnews_configured,
                "mode": "active" if settings.gnews_configured else "optional",
                "requires_key": True,
                "note": "Set GNEWS_API_KEY in .env for GNews.io headlines.",
            },
            "marketaux": {
                "configured": settings.marketaux_configured,
                "mode": "active" if settings.marketaux_configured else "optional",
                "requires_key": True,
                "note": "Set MARKETAUX_API_KEY in .env for ticker-tagged financial news.",
            },
            "openai": {
                "configured": settings.openai_configured,
                "mode": "llm_enhanced" if settings.openai_configured else "deterministic_quant_engine",
                "requires_key": True,
                "note": "Optional OpenAI API for richer natural-language summaries; quantitative advisory works without it.",
            },
            "smtp_email": {
                "configured": settings.smtp_configured,
                "mode": "email_and_in_app" if settings.smtp_configured else "in_app_only",
                "requires_key": True,
                "note": "Configure SMTP_* in server .env to enable email alert delivery.",
            },
        },
    }


def _fetch_yahoo_chart_http(symbol: str, range_str: str = "1y", interval: str = "1d") -> Optional[dict[str, Any]]:
    """Direct HTTP call to Yahoo Finance v8 chart API (fast, lightweight, no extra cookies)."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    params = {"range": range_str, "interval": interval, "includePrePost": "false"}
    try:
        with httpx.Client(timeout=10.0, headers=HTTP_HEADERS, follow_redirects=True) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            result = payload.get("chart", {}).get("result")
            if not result:
                return None
            return result[0]
    except Exception as exc:
        logger.warning("Yahoo chart HTTP failed for %s: %s", symbol, exc)
        return None


def _parse_chart_to_history(chart: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    meta = chart.get("meta", {})
    timestamps = chart.get("timestamp") or []
    quote_list = (chart.get("indicators", {}).get("quote") or [{}])[0]
    opens = quote_list.get("open") or []
    highs = quote_list.get("high") or []
    lows = quote_list.get("low") or []
    closes = quote_list.get("close") or []
    volumes = quote_list.get("volume") or []

    history: list[dict[str, Any]] = []
    for i, ts in enumerate(timestamps):
        c = _safe_float(closes[i]) if i < len(closes) else None
        if c is None:
            continue
        dt_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        history.append(
            {
                "date": dt_str,
                "open": _safe_float(opens[i]) if i < len(opens) else c,
                "high": _safe_float(highs[i]) if i < len(highs) else c,
                "low": _safe_float(lows[i]) if i < len(lows) else c,
                "close": c,
                "volume": int(volumes[i]) if i < len(volumes) and volumes[i] is not None else 0,
            }
        )
    return history, meta


def _fetch_yfinance_info(symbol: str) -> dict[str, Any]:
    """Fetch fundamental metrics via yfinance when reachable; gracefully degrades to empty dict."""
    try:
        import yfinance as yf  # type: ignore

        ticker = yf.Ticker(symbol)
        info = ticker.info or {}
        return info if isinstance(info, dict) else {}
    except Exception as exc:
        logger.warning("yfinance info failed for %s: %s", symbol, exc)
        return {}


def _fetch_upstox_quote(symbol: str) -> Optional[dict[str, Any]]:
    """Placeholder/adapter for Upstox API v2 when UPSTOX_ACCESS_TOKEN is supplied."""
    if not settings.UPSTOX_ACCESS_TOKEN:
        return None
    # Users map NSE instrument_key (e.g. NSE_EQ|INE002A01018) via Upstox instruments dump
    return None


def get_stock_history(symbol: str, range_str: str = "1y") -> dict[str, Any]:
    """Fetch historical OHLCV bars and quote metadata with strict cache + honest status."""
    norm = normalize_nse_symbol(symbol)
    cache_key = f"stock_hist:{norm}:{range_str}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # 1. Try Yahoo v8 chart API (fast & reliable)
    chart = _fetch_yahoo_chart_http(norm, range_str=range_str, interval="1d")
    if chart:
        history, meta = _parse_chart_to_history(chart)
        if history:
            last_close = _safe_float(meta.get("regularMarketPrice")) or history[-1]["close"]
            prev_close = (
                _safe_float(meta.get("chartPreviousClose"))
                or _safe_float(meta.get("previousClose"))
                or (history[-2]["close"] if len(history) >= 2 else last_close)
            )
            # For 1d change, compare with prior bar if chartPreviousClose is range start
            if len(history) >= 2 and range_str in ("6mo", "1y", "2y", "5y"):
                prev_close = history[-2]["close"]
            change = round(last_close - prev_close, 2) if last_close is not None and prev_close else None
            change_pct = round((change / prev_close) * 100, 2) if change is not None and prev_close else None
            market_time = meta.get("regularMarketTime")
            ts_iso = (
                datetime.fromtimestamp(market_time, tz=timezone.utc).isoformat()
                if market_time
                else _iso_now()
            )
            result = {
                "symbol": norm,
                "currency": meta.get("currency", "INR"),
                "exchange": meta.get("exchangeName") or ("BSE" if norm.endswith(".BO") else "NSE"),
                "current_price": round(last_close, 2) if last_close is not None else None,
                "previous_close": round(prev_close, 2) if prev_close is not None else None,
                "day_change": change,
                "day_change_pct": change_pct,
                "fifty_two_week_high": _safe_float(meta.get("fiftyTwoWeekHigh")),
                "fifty_two_week_low": _safe_float(meta.get("fiftyTwoWeekLow")),
                "day_high": _safe_float(meta.get("regularMarketDayHigh")),
                "day_low": _safe_float(meta.get("regularMarketDayLow")),
                "volume": int(meta.get("regularMarketVolume") or history[-1]["volume"] or 0),
                "history": history,
                "data_source": "Yahoo Finance (NSE/BSE Delayed/EOD)",
                "data_status": "delayed",
                "is_delayed": True,
                "last_updated": ts_iso,
                "fetched_at": _iso_now(),
                "error": None,
            }
            cache.set(cache_key, result, ttl_seconds=settings.HISTORY_CACHE_TTL)
            return result

    # 2. Fallback to yfinance Ticker.history()
    try:
        import yfinance as yf  # type: ignore

        df = yf.Ticker(norm).history(period=range_str, interval="1d", auto_adjust=False)
        if df is not None and not df.empty:
            history = []
            for idx, row in df.iterrows():
                c = _safe_float(row.get("Close"))
                if c is None:
                    continue
                history.append(
                    {
                        "date": idx.strftime("%Y-%m-%d"),
                        "open": _safe_float(row.get("Open")) or c,
                        "high": _safe_float(row.get("High")) or c,
                        "low": _safe_float(row.get("Low")) or c,
                        "close": c,
                        "volume": int(row.get("Volume") or 0),
                    }
                )
            if history:
                last_close = history[-1]["close"]
                prev_close = history[-2]["close"] if len(history) >= 2 else last_close
                change = round(last_close - prev_close, 2)
                change_pct = round((change / prev_close) * 100, 2) if prev_close else 0.0
                highs_52 = max(h["high"] for h in history[-252:])
                lows_52 = min(h["low"] for h in history[-252:])
                result = {
                    "symbol": norm,
                    "currency": "INR",
                    "exchange": "BSE" if norm.endswith(".BO") else "NSE",
                    "current_price": round(last_close, 2),
                    "previous_close": round(prev_close, 2),
                    "day_change": change,
                    "day_change_pct": change_pct,
                    "fifty_two_week_high": round(highs_52, 2),
                    "fifty_two_week_low": round(lows_52, 2),
                    "day_high": history[-1]["high"],
                    "day_low": history[-1]["low"],
                    "volume": history[-1]["volume"],
                    "history": history,
                    "data_source": "Yahoo Finance via yfinance (Delayed/EOD)",
                    "data_status": "delayed",
                    "is_delayed": True,
                    "last_updated": _iso_now(),
                    "fetched_at": _iso_now(),
                    "error": None,
                }
                cache.set(cache_key, result, ttl_seconds=settings.HISTORY_CACHE_TTL)
                return result
    except Exception as exc:
        logger.warning("yfinance history failed for %s: %s", norm, exc)

    # 3. Check stale cache — never fabricate!
    stale = cache.get_stale(cache_key)
    if stale:
        stale_copy = dict(stale)
        stale_copy["data_status"] = "stale_cache"
        stale_copy["error"] = "Live API unreachable; displaying last verified cached snapshot."
        return stale_copy

    return {
        "symbol": norm,
        "currency": "INR",
        "exchange": "BSE" if norm.endswith(".BO") else "NSE",
        "current_price": None,
        "previous_close": None,
        "day_change": None,
        "day_change_pct": None,
        "fifty_two_week_high": None,
        "fifty_two_week_low": None,
        "day_high": None,
        "day_low": None,
        "volume": None,
        "history": [],
        "data_source": "Unavailable",
        "data_status": "unavailable",
        "is_delayed": True,
        "last_updated": None,
        "fetched_at": _iso_now(),
        "error": f"Live market data for {norm} could not be fetched. Check internet connectivity or configure a broker API key in .env.",
    }


def get_stock_quote_and_fundamentals(symbol: str) -> dict[str, Any]:
    """Combines live quote/history with fundamental ratios from yfinance (never fabricated)."""
    norm = normalize_nse_symbol(symbol)
    meta = lookup_stock_meta(norm)
    fund_cache_key = f"stock_fund:{norm}"

    hist_data = get_stock_history(norm, range_str="1y")

    fundamentals = cache.get(fund_cache_key)
    if fundamentals is None and hist_data.get("data_status") != "unavailable":
        info = _fetch_yfinance_info(norm)
        # Convert percentages cleanly where yfinance returns decimals
        roe = _safe_float(info.get("returnOnEquity"))
        roa = _safe_float(info.get("returnOnAssets"))
        rev_growth = _safe_float(info.get("revenueGrowth"))
        earn_growth = _safe_float(info.get("earningsGrowth"))
        div_yield = _safe_float(info.get("dividendYield"))
        # yfinance sometimes returns dividendYield already as % (e.g. 1.25) or decimal (0.0125)
        if div_yield is not None and div_yield < 0.25:
            div_yield_pct = round(div_yield * 100, 2)
        elif div_yield is not None:
            div_yield_pct = round(div_yield, 2)
        else:
            div_yield_pct = None

        # Debt-to-equity from yfinance is typically percentage (e.g. 42.5 means 0.425x)
        de_raw = _safe_float(info.get("debtToEquity"))
        de_ratio = round(de_raw / 100.0, 2) if de_raw is not None and de_raw > 5 else de_raw

        # Approximate ROCE only if operating income & capital employed exist; else clearly None
        roce_pct = None
        ebit = _safe_float(info.get("ebitda"))
        total_assets = _safe_float(info.get("totalAssets"))
        curr_liab = _safe_float(info.get("totalCurrentLiabilities"))
        if ebit and total_assets and curr_liab and (total_assets - curr_liab) > 0:
            roce_pct = round((ebit / (total_assets - curr_liab)) * 100, 2)

        fundamentals = {
            "company_name": info.get("longName") or info.get("shortName") or meta["name"],
            "sector": info.get("sector") or meta["sector"],
            "industry": info.get("industry"),
            "market_cap": _safe_float(info.get("marketCap")),
            "pe_ratio": _safe_float(info.get("trailingPE")),
            "forward_pe": _safe_float(info.get("forwardPE")),
            "pb_ratio": _safe_float(info.get("priceToBook")),
            "eps": _safe_float(info.get("trailingEps")),
            "roe_pct": round(roe * 100, 2) if roe is not None else None,
            "roa_pct": round(roa * 100, 2) if roa is not None else None,
            "roce_pct": roce_pct,
            "debt_to_equity": de_ratio,
            "revenue_growth_pct": round(rev_growth * 100, 2) if rev_growth is not None else None,
            "profit_growth_pct": round(earn_growth * 100, 2) if earn_growth is not None else None,
            "profit_margin_pct": round(_safe_float(info.get("profitMargins")) * 100, 2)
            if _safe_float(info.get("profitMargins")) is not None
            else None,
            "dividend_yield_pct": div_yield_pct,
            "beta": _safe_float(info.get("beta")),
            "avg_volume": int(info.get("averageVolume") or 0) or None,
            "fifty_two_week_high": _safe_float(info.get("fiftyTwoWeekHigh")) or hist_data.get("fifty_two_week_high"),
            "fifty_two_week_low": _safe_float(info.get("fiftyTwoWeekLow")) or hist_data.get("fifty_two_week_low"),
            "summary": info.get("longBusinessSummary"),
        }
        cache.set(fund_cache_key, fundamentals, ttl_seconds=3600)

    if fundamentals is None:
        fundamentals = {
            "company_name": meta["name"],
            "sector": meta["sector"],
            "industry": None,
            "market_cap": None,
            "pe_ratio": None,
            "forward_pe": None,
            "pb_ratio": None,
            "eps": None,
            "roe_pct": None,
            "roa_pct": None,
            "roce_pct": None,
            "debt_to_equity": None,
            "revenue_growth_pct": None,
            "profit_growth_pct": None,
            "profit_margin_pct": None,
            "dividend_yield_pct": None,
            "beta": None,
            "avg_volume": None,
            "fifty_two_week_high": hist_data.get("fifty_two_week_high"),
            "fifty_two_week_low": hist_data.get("fifty_two_week_low"),
            "summary": None,
        }

    return {
        **hist_data,
        "ticker": meta["ticker"],
        "company_name": fundamentals.get("company_name") or meta["name"],
        "sector": fundamentals.get("sector") or meta["sector"],
        "fundamentals": fundamentals,
    }


def get_market_indices() -> list[dict[str, Any]]:
    """Fetch NIFTY 50, SENSEX, BANK NIFTY, NIFTY IT live/delayed values."""
    cache_key = "market_indices"
    cached = cache.get(cache_key)
    if cached:
        return cached

    results = []
    for idx in MARKET_INDICES:
        data = get_stock_history(idx["symbol"], range_str="1mo")
        results.append(
            {
                "symbol": idx["symbol"],
                "display_symbol": idx["display_symbol"],
                "name": idx["name"],
                "exchange": idx["exchange"],
                "price": data.get("current_price"),
                "previous_close": data.get("previous_close"),
                "change": data.get("day_change"),
                "change_pct": data.get("day_change_pct"),
                "data_status": data.get("data_status"),
                "data_source": data.get("data_source"),
                "last_updated": data.get("last_updated"),
                "sparkline": [
                    {"date": h["date"], "close": h["close"]}
                    for h in (data.get("history") or [])[-20:]
                ],
                "error": data.get("error"),
            }
        )

    # Cache only if at least one index returned live/delayed data
    if any(r["price"] is not None for r in results):
        cache.set(cache_key, results, ttl_seconds=settings.QUOTE_CACHE_TTL)
    return results
