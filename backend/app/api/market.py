from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.data.universe import INDIAN_STOCK_UNIVERSE, RESEARCH_SCAN_SYMBOLS
from app.schemas.api_schemas import AIQuestionRequest, CompareStocksRequest
from app.services.ai_service import answer_investor_question
from app.services.report_service import log_recommendation_audit
from app.services.stock_advisor import analyze_stock
from app.services.stock_provider import get_market_indices, get_provider_status, get_stock_history

router = APIRouter(prefix="/api/market", tags=["Stocks & Market"])


@router.get("/status")
def market_provider_status():
    return get_provider_status()


@router.get("/indices")
def market_indices():
    return {"indices": get_market_indices()}


@router.get("/search")
def search_stocks(q: str = Query("", max_length=64), exchange: str = Query("ALL")):
    query = q.strip().lower()
    ex = exchange.strip().upper()
    results = []
    for item in INDIAN_STOCK_UNIVERSE:
        if ex in ("NSE", "BSE") and item["exchange"] != ex:
            continue
        if not query or query in item["symbol"].lower() or query in item["ticker"].lower() or query in item["name"].lower() or query in item["sector"].lower():
            results.append(item)
    return {"results": results[:40], "total": len(results)}


@router.get("/opportunities")
def upcoming_opportunities(limit: int = Query(6, ge=1, le=12)):
    """Scans flagship NSE stocks live and surfaces top data-backed research setups."""
    items = []
    for sym in RESEARCH_SCAN_SYMBOLS[:limit + 2]:
        res = analyze_stock(sym)
        if res.get("analysis"):
            items.append(
                {
                    "symbol": res["symbol"],
                    "ticker": res["ticker"],
                    "company_name": res["company_name"],
                    "sector": res["sector"],
                    "current_price": res["current_price"],
                    "day_change_pct": res["day_change_pct"],
                    "recommendation": res["analysis"]["recommendation"],
                    "composite_score": res["analysis"]["composite_score"],
                    "confidence_level": res["analysis"]["confidence_level"],
                    "risk_level": res["analysis"]["risk_level"],
                    "entry_range_low": res["trade_plan"]["entry_range_low"],
                    "entry_range_high": res["trade_plan"]["entry_range_high"],
                    "target_price": res["trade_plan"]["target_price"],
                    "stop_loss": res["trade_plan"]["stop_loss"],
                    "risk_to_reward_ratio": res["trade_plan"]["risk_to_reward_ratio"],
                    "potential_upside_pct": res["trade_plan"]["potential_upside_pct"],
                    "data_status": res["data_status"],
                    "data_source": res["data_source"],
                    "last_updated": res["last_updated"],
                }
            )
    items.sort(key=lambda x: x["composite_score"], reverse=True)
    return {
        "opportunities": items[:limit],
        "data_status": "delayed" if items else "unavailable",
        "note": "No fabricated prices. Items appear only when verified live/delayed exchange quotes are reachable.",
    }


@router.get("/stocks/{symbol}/analyze")
def analyze_single_stock(
    symbol: str,
    investment_amount: float = Query(10000.0, gt=0, le=100_000_000),
    db: Session = Depends(get_db),
):
    result = analyze_stock(symbol, investment_amount=investment_amount)
    if result.get("analysis"):
        log_recommendation_audit(db, "stock", result)
    return result


@router.get("/stocks/{symbol}/history")
def stock_history(symbol: str, range_str: str = Query("1y", pattern="^(1mo|3mo|6mo|1y|2y|5y)$")):
    return get_stock_history(symbol, range_str=range_str)


@router.post("/stocks/compare")
def compare_stocks(payload: CompareStocksRequest):
    compared = []
    for sym in payload.symbols:
        res = analyze_stock(sym)
        compared.append(
            {
                "symbol": res.get("symbol"),
                "company_name": res.get("company_name"),
                "sector": res.get("sector"),
                "current_price": res.get("current_price"),
                "day_change_pct": res.get("day_change_pct"),
                "data_status": res.get("data_status"),
                "last_updated": res.get("last_updated"),
                "fundamentals": res.get("fundamentals"),
                "indicators": (res.get("technicals") or {}).get("indicators"),
                "analysis": res.get("analysis"),
                "trade_plan": res.get("trade_plan"),
                "chart_series": (res.get("technicals") or {}).get("chart_series", [])[-90:],
            }
        )
    return {"stocks": compared}


@router.post("/ask-ai")
def ask_ai(payload: AIQuestionRequest):
    context = payload.context
    if payload.symbol and not context:
        context = analyze_stock(payload.symbol)
        # Trim chart series for token efficiency
        if isinstance(context, dict) and context.get("technicals"):
            context = dict(context)
            context["technicals"] = {
                k: v for k, v in context["technicals"].items() if k != "chart_series"
            }
            context.pop("history", None)
    return answer_investor_question(payload.question, context=context)
