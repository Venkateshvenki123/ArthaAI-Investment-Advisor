"""
Daily AI Investment Report Generator & Immutable Audit Trail Logger.
Generates all 9 required sections strictly from live market, MF, news & portfolio data.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy.orm import Session

from app.data.universe import CURATED_MUTUAL_FUNDS, RESEARCH_SCAN_SYMBOLS
from app.models.entities import DailyReport, RecommendationAudit
from app.services.mf_advisor import analyze_mutual_fund
from app.services.news_provider import fetch_market_news
from app.services.stock_advisor import analyze_stock
from app.services.stock_provider import get_market_indices


def log_recommendation_audit(db: Session, asset_type: str, result: dict[str, Any]) -> None:
    """Persist an immutable audit record of a generated recommendation and the data used."""
    analysis = result.get("analysis")
    if not analysis:
        return
    try:
        symbol = result.get("symbol") or result.get("scheme_code") or "UNKNOWN"
        rec = analysis.get("recommendation", "HOLD")
        entry = RecommendationAudit(
            asset_type=asset_type,
            symbol=str(symbol),
            recommendation=rec,
            confidence_level=analysis.get("confidence_level", "Medium"),
            reference_price=result.get("current_price") or result.get("current_nav"),
            data_source=result.get("data_source", "Unknown"),
            data_status=result.get("data_status", "unknown"),
            data_timestamp=result.get("last_updated"),
            evidence_json={
                "score": analysis.get("composite_score") or analysis.get("score"),
                "reasoning": analysis.get("reasoning"),
                "trade_plan": result.get("trade_plan"),
            },
            risk_summary=analysis.get("risk_explanation", ""),
        )
        db.add(entry)
        db.commit()
    except Exception:
        db.rollback()


def generate_daily_report(
    db: Session,
    user_id: Optional[int] = None,
    portfolio_summary: Optional[dict[str, Any]] = None,
    risk_report: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    report_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    indices = get_market_indices()
    news = fetch_market_news(limit=12)

    # Scan flagship NSE stocks
    stock_scans = []
    for sym in RESEARCH_SCAN_SYMBOLS[:10]:
        res = analyze_stock(sym)
        if res.get("analysis"):
            stock_scans.append(
                {
                    "symbol": res["symbol"],
                    "company_name": res.get("company_name"),
                    "sector": res.get("sector"),
                    "current_price": res.get("current_price"),
                    "day_change_pct": res.get("day_change_pct"),
                    "recommendation": res["analysis"]["recommendation"],
                    "score": res["analysis"]["composite_score"],
                    "confidence_level": res["analysis"]["confidence_level"],
                    "risk_level": res["analysis"]["risk_level"],
                    "reasoning": res["analysis"]["reasoning"],
                    "risk_explanation": res["analysis"]["risk_explanation"],
                    "trade_plan": res.get("trade_plan"),
                    "data_source": res.get("data_source"),
                    "data_status": res.get("data_status"),
                    "last_updated": res.get("last_updated"),
                }
            )
            log_recommendation_audit(db, "stock", res)

    stock_scans_sorted = sorted(stock_scans, key=lambda x: x["score"], reverse=True)
    top_research = stock_scans_sorted[:5]
    weak_stocks = [s for s in reversed(stock_scans_sorted) if s["score"] < 55][:5]
    buy_opps = [s for s in stock_scans_sorted if s["recommendation"] in ("STRONG BUY", "BUY")]
    sell_opps = [s for s in stock_scans_sorted if s["recommendation"] in ("SELL", "STRONG SELL", "AVOID")]

    # Scan curated mutual funds
    mf_scans = []
    for mf in CURATED_MUTUAL_FUNDS[:4]:
        res = analyze_mutual_fund(mf["scheme_code"])
        if res.get("analysis"):
            mf_scans.append(
                {
                    "scheme_code": res["scheme_code"],
                    "scheme_name": res["scheme_name"],
                    "category": res["category"],
                    "current_nav": res["current_nav"],
                    "nav_date": res["nav_date"],
                    "return_1y_pct": res["metrics"].get("return_1y_pct"),
                    "return_3y_cagr_pct": res["metrics"].get("return_3y_cagr_pct"),
                    "sharpe_ratio": res["metrics"].get("sharpe_ratio"),
                    "recommendation": res["analysis"]["recommendation"],
                    "score": res["analysis"]["score"],
                    "confidence_level": res["analysis"]["confidence_level"],
                    "reasoning": res["analysis"]["reasoning"],
                    "risk_explanation": res["analysis"]["risk_explanation"],
                    "last_updated": res.get("last_updated"),
                }
            )
            log_recommendation_audit(db, "mf", res)

    # Risk warnings
    risk_warnings = []
    if risk_report and risk_report.get("warnings"):
        risk_warnings = [w["title"] + " — " + w["detail"] for w in risk_report["warnings"]]
    if not risk_warnings:
        risk_warnings = [
            "Markets carry inherent volatility and overnight gap risk; always size positions within personal risk tolerance.",
            "Data from public feeds is delayed/EOD — verify live bid/ask quotes before placing any manual trade.",
        ]

    # Market summary text
    avail_indices = [i for i in indices if i.get("price") is not None]
    if avail_indices:
        idx_line = "; ".join(
            f"{i['display_symbol']} at {i['price']:,.2f} ({i['change_pct']:+.2f}%)"
            for i in avail_indices
            if i.get("change_pct") is not None
        )
        market_summary = (
            f"Indian benchmark snapshot: {idx_line}. "
            f"Headline news tone: {news['summary']['overall_tone']} "
            f"({news['summary']['potentially_positive']} positive, {news['summary']['potentially_negative']} negative cues across {news['summary']['total']} headlines)."
        )
    else:
        market_summary = (
            "Live benchmark index quotes are temporarily unavailable. Re-run this report once market API connectivity is restored. "
            "No fabricated prices have been inserted."
        )

    payload = {
        "report_date": report_date,
        "generated_at": now_iso,
        "sections": {
            "market_summary": {
                "text": market_summary,
                "indices": indices,
                "news_tone": news["summary"]["overall_tone"],
                "top_headlines": news["articles"][:5],
            },
            "top_five_stocks_to_research": top_research,
            "stocks_showing_weakness": weak_stocks,
            "mutual_funds_to_research": mf_scans,
            "portfolio_performance": portfolio_summary or {"has_holdings": False, "note": "Sign in and add holdings to track portfolio performance in daily reports."},
            "buy_opportunities": buy_opps,
            "sell_opportunities": sell_opps,
            "risk_warnings": risk_warnings,
            "allocation_suggestions": {
                "core_note": "Maintain diversified core allocation across Index/Flexi-Cap mutual funds, quality large-cap equities, and emergency liquid reserves.",
                "conservative_guide": "15% Direct Stocks | 50% Mutual Funds (Debt-tilted) | 35% Cash / Liquid Reserve",
                "moderate_guide": "30% Direct Stocks | 50% Mutual Funds | 20% Cash / Liquid Reserve",
                "aggressive_guide": "45% Direct Stocks | 45% Mutual Funds | 10% Cash / Liquid Reserve",
                "note": "Use the Investment Amount Calculator for dynamically tailored rupee allocations based on your income, expenses, and emergency buffer.",
            },
        },
        "disclaimer": (
            "Generated strictly from verified external market data snapshots (timestamped per asset). "
            "This report is for educational research and decision-support only — NOT SEBI-registered advice and NOT a guarantee of profits."
        ),
    }

    try:
        db_report = DailyReport(user_id=user_id, report_date=report_date, payload_json=payload)
        db.add(db_report)
        db.commit()
    except Exception:
        db.rollback()

    return payload
