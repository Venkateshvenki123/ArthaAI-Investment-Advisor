"""
Live Indian Mutual Fund data provider backed by AMFI via MFAPI.in (free, no API key required).
CRITICAL: Never fabricates NAVs or returns. Returns explicit data_status='unavailable' on network failure.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
import httpx

from app.core.cache import cache
from app.core.config import get_settings
from app.data.universe import lookup_mf_meta

logger = logging.getLogger(__name__)
settings = get_settings()


def _parse_mf_date(date_str: str) -> Optional[datetime]:
    """MFAPI returns dates in DD-MM-YYYY format."""
    try:
        return datetime.strptime(date_str.strip(), "%d-%m-%Y").replace(tzinfo=timezone.utc)
    except Exception:
        return None


def search_mutual_funds(query: str, limit: int = 20) -> dict[str, Any]:
    """Search official AMFI mutual fund schemes via MFAPI.in."""
    q = query.strip()
    if len(q) < 2:
        return {"results": [], "data_status": "ok", "source": "MFAPI.in (AMFI)"}

    cache_key = f"mf_search:{q.lower()}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    url = f"{settings.MFAPI_BASE_URL.rstrip('/')}/mf/search"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params={"q": q})
            resp.raise_for_status()
            data = resp.json()
            results = [
                {
                    "scheme_code": str(item.get("schemeCode")),
                    "scheme_name": item.get("schemeName"),
                }
                for item in (data[:limit] if isinstance(data, list) else [])
            ]
            out = {
                "results": results,
                "data_status": "ok",
                "source": "MFAPI.in (AMFI)",
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "error": None,
            }
            cache.set(cache_key, out, ttl_seconds=3600)
            return out
    except Exception as exc:
        logger.warning("MFAPI search failed for %s: %s", q, exc)
        return {
            "results": [],
            "data_status": "unavailable",
            "source": "MFAPI.in (AMFI)",
            "last_updated": None,
            "error": "Unable to reach MFAPI.in to search mutual funds. Check internet connectivity.",
        }


def get_mutual_fund_details(scheme_code: str) -> dict[str, Any]:
    """Fetch scheme metadata and full daily NAV history from MFAPI.in."""
    code = str(scheme_code).strip()
    cache_key = f"mf_detail:{code}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    static_meta = lookup_mf_meta(code)
    url = f"{settings.MFAPI_BASE_URL.rstrip('/')}/mf/{code}"
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        meta = payload.get("meta") or {}
        raw_data = payload.get("data") or []
        if not raw_data:
            raise ValueError("Empty NAV series returned by MFAPI.in")

        parsed = []
        for entry in raw_data:
            dt = _parse_mf_date(entry.get("date", ""))
            try:
                nav = float(entry.get("nav"))
            except Exception:
                continue
            if dt is not None and nav > 0:
                parsed.append({"date": dt.strftime("%Y-%m-%d"), "nav": round(nav, 4)})

        # Sort chronologically ascending
        parsed.sort(key=lambda x: x["date"])
        if not parsed:
            raise ValueError("No valid NAV points parsed")

        latest = parsed[-1]
        prev = parsed[-2] if len(parsed) >= 2 else latest
        nav_change = round(latest["nav"] - prev["nav"], 4)
        nav_change_pct = round((nav_change / prev["nav"]) * 100, 2) if prev["nav"] else 0.0

        result = {
            "scheme_code": code,
            "scheme_name": meta.get("scheme_name") or static_meta["short_name"],
            "fund_house": meta.get("fund_house"),
            "scheme_type": meta.get("scheme_type"),
            "scheme_category": meta.get("scheme_category") or static_meta["category"],
            "category": static_meta["category"],
            "benchmark_name": static_meta["benchmark_name"],
            "benchmark_symbol": static_meta["benchmark_symbol"],
            "typical_exit_load": static_meta["typical_exit_load"],
            "tax_type": static_meta["tax_type"],
            "lock_in": static_meta["lock_in"],
            "current_nav": latest["nav"],
            "previous_nav": prev["nav"],
            "nav_change": nav_change,
            "nav_change_pct": nav_change_pct,
            "nav_date": latest["date"],
            "nav_history": parsed,
            # Note: AMFI/MFAPI free tier does not publish AUM, expense ratio, holdings, or manager name.
            # We NEVER fabricate them — clearly returned as None with disclosure.
            "expense_ratio_pct": None,
            "aum_crore": None,
            "fund_manager": None,
            "portfolio_holdings": [],
            "metadata_disclosure": (
                "NAV & history are sourced live from AMFI via MFAPI.in. Expense ratio, AUM, fund manager, "
                "and underlying holdings require a licensed MF feed (e.g. Morningstar/ValueResearch/Kuvera) "
                "and are intentionally left blank rather than fabricated."
            ),
            "data_source": "AMFI via MFAPI.in",
            "data_status": "daily_eod",
            "last_updated": f"{latest['date']}T18:30:00+05:30",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "error": None,
        }
        cache.set(cache_key, result, ttl_seconds=settings.MF_CACHE_TTL)
        return result
    except Exception as exc:
        logger.warning("MFAPI detail failed for %s: %s", code, exc)
        stale = cache.get_stale(cache_key)
        if stale:
            stale_copy = dict(stale)
            stale_copy["data_status"] = "stale_cache"
            stale_copy["error"] = "MFAPI.in unreachable; showing last cached NAV snapshot."
            return stale_copy

        return {
            "scheme_code": code,
            "scheme_name": static_meta["short_name"],
            "fund_house": None,
            "scheme_type": None,
            "scheme_category": static_meta["category"],
            "category": static_meta["category"],
            "benchmark_name": static_meta["benchmark_name"],
            "benchmark_symbol": static_meta["benchmark_symbol"],
            "typical_exit_load": static_meta["typical_exit_load"],
            "tax_type": static_meta["tax_type"],
            "lock_in": static_meta["lock_in"],
            "current_nav": None,
            "previous_nav": None,
            "nav_change": None,
            "nav_change_pct": None,
            "nav_date": None,
            "nav_history": [],
            "expense_ratio_pct": None,
            "aum_crore": None,
            "fund_manager": None,
            "portfolio_holdings": [],
            "metadata_disclosure": None,
            "data_source": "Unavailable",
            "data_status": "unavailable",
            "last_updated": None,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "error": f"Could not fetch live NAV for scheme {code} from MFAPI.in.",
        }
